/*
 * 5G N4 SENTINEL - ESP32 alert box for the NGN project
 * LEDs: 5 WS2812B tubes, 12 LEDs each, chained on GPIO5 (driven by Adafruit NeoPixel).
 *   - IDLE (no attack): green "metro train" running along all tubes (data roaming)
 *   - ATTACK (any type): ALL tubes blink red together
 * Also: per-attack BEEP patterns, OLED status, INA219 power, mute button.
 * Alerts arrive via MQTT (topic ngn/#) and/or UART (Serial2).
 * Libraries: FastLED (colour maths), Adafruit NeoPixel, Adafruit SSD1306, Adafruit GFX,
 *            Adafruit INA219, PubSubClient
 */
#include <WiFi.h>
#include <PubSubClient.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include <Adafruit_INA219.h>
#include <FastLED.h>            // used only for colour maths (CRGB, fill_solid...)
#include <Adafruit_NeoPixel.h>  // drives the LEDs (works on your board)

// ===================== CHANGE THESE =====================
const char* WIFI_SSID   = "YanethdeAlwis";
const char* WIFI_PASS   = "Abcd1234";
const char* MQTT_HOST   = "10.71.212.14";   // pi-traffic's Wi-Fi IP (run: hostname -I)
const uint16_t MQTT_PORT = 1883;
const char* MQTT_TOPIC  = "ngn/#";

#define USE_MQTT 1
#define USE_UART 1
#define UART_RX_PIN 16
#define UART_TX_PIN 17
#define UART_BAUD 115200

#define LED_DATA_PIN   5
#define LEDS_PER_TUBE  12
#define LED_BRIGHTNESS 100
#define LED_MAX_MA     3000

#define BUZZER_PIN 14
#define BUZZER_IS_PASSIVE 1
#define BUTTON_PIN 13   // GPIO the button is wired to (diagram = 13). GPIO15 is a boot strap pin.
#define OLED_ADDR 0x3C
// =======================================================

#define NUM_TUBES 5
#define NUM_LEDS  (NUM_TUBES * LEDS_PER_TUBE)   // 60
CRGB leds[NUM_TUBES][LEDS_PER_TUBE];
Adafruit_NeoPixel strip(NUM_LEDS, LED_DATA_PIN, NEO_GRB + NEO_KHZ800);

void ledsClear() { fill_solid(&leds[0][0], NUM_LEDS, CRGB::Black); }
void ledsShow() {
  CRGB* p = &leds[0][0];
  for (int i = 0; i < NUM_LEDS; i++) strip.setPixelColor(i, p[i].r, p[i].g, p[i].b);
  strip.show();
}

Adafruit_SSD1306 oled(128, 64, &Wire, -1);
Adafruit_INA219 ina219;
WiFiClient wifiClient;
PubSubClient mqtt(wifiClient);

enum AttackType { A_NONE, A_EST, A_DEL, A_DROP, A_DUPL, A_UNKNOWN, A_KNOWN, A_COUNT };
const char* TYPE_NAME[A_COUNT]  = {"-", "Establish DoS", "Deletion DoS", "Modify DROP",
                                   "Modify DUPL", "Unknown anomaly", "Known attack"};
const char* TYPE_SHORT[A_COUNT] = {"-", "EST", "DEL", "DRP", "DUP", "UNK", "ATK"};
uint16_t counts[A_COUNT] = {0};

void playPattern(AttackType t);
AttackType classify(const String& s);

enum Mode { M_BOOT, M_IDLE, M_LINKDOWN, M_ATTACK };
Mode mode = M_BOOT;
AttackType currentAttack = A_NONE, lastAttack = A_NONE;
char lastModel[14] = "-";
char lastConf[10]  = "";
uint32_t bootStart = 0, attackStart = 0, scanStart = 0, linkDownStart = 0;
uint32_t lastMsgMs = 0, alertScreenUntil = 0;
const uint32_t ATTACK_HOLD_MS = 7000;
bool linkUp = false, muted = false;
bool inaOk = false;
float busV = 0, currentmA = 0, powerW = 0;

// ===================== BEEP ENGINE =====================
struct Note { uint16_t freq; uint16_t ms; };
#define MAX_NOTES 40
Note seq[MAX_NOTES];
uint8_t seqLen = 0, seqPos = 0;
uint32_t noteStart = 0;
bool playing = false;

void addNote(uint16_t f, uint16_t ms) { if (seqLen < MAX_NOTES) seq[seqLen++] = {f, ms}; }
void buzzerOn(uint16_t f) {
#if BUZZER_IS_PASSIVE
  tone(BUZZER_PIN, f);
#else
  digitalWrite(BUZZER_PIN, HIGH);
#endif
}
void buzzerOff() {
#if BUZZER_IS_PASSIVE
  noTone(BUZZER_PIN);
#endif
  digitalWrite(BUZZER_PIN, LOW);
}
void startSeq() {
  seqPos = 0; playing = (seqLen > 0) && !muted; noteStart = millis();
  if (playing) { if (seq[0].freq) buzzerOn(seq[0].freq); else buzzerOff(); }
}
void beepUpdate() {
  if (!playing) return;
  if (millis() - noteStart < seq[seqPos].ms) return;
  seqPos++;
  if (seqPos >= seqLen) { playing = false; buzzerOff(); return; }
  noteStart = millis();
  if (seq[seqPos].freq) buzzerOn(seq[seqPos].freq); else buzzerOff();
}
void playPattern(AttackType t) {
  seqLen = 0;
  switch (t) {
    case A_EST:      for (int i = 0; i < 10; i++) { addNote(2600, 45); addNote(0, 45); } break;
    case A_DEL:      for (int i = 0; i < 3; i++) { addNote(650, 350); addNote(0, 180); } break;
    case A_DROP:     for (int i = 0; i < 2; i++) { addNote(1600, 180); addNote(800, 300); addNote(0, 150); } break;
    case A_DUPL:     for (int i = 0; i < 2; i++) { addNote(2000, 80); addNote(0, 70); addNote(2000, 80); addNote(0, 320); } break;
    case A_UNKNOWN:  for (int r = 0; r < 2; r++) { for (int f = 600; f <= 1900; f += 130) addNote(f, 35); addNote(0, 120); } break;
    case A_KNOWN:    for (int i = 0; i < 3; i++) { addNote(1400, 150); addNote(1000, 150); } break;
    default: break;
  }
  startSeq();
}
void playLinkDown() { seqLen = 0; addNote(500, 250); addNote(0, 100); addNote(350, 700); startSeq(); }
void playLinkUp()   { seqLen = 0; addNote(1000, 70); addNote(0, 30); addNote(1500, 70); addNote(0, 30); addNote(2100, 120); startSeq(); }

// ===================== MESSAGE HANDLING =====================
AttackType classify(const String& s) {
  if (s.indexOf("normal") >= 0 && s.indexOf("abnormal") < 0) return A_NONE;
  if (s.indexOf("establish") >= 0) return A_EST;
  if (s.indexOf("delet") >= 0)     return A_DEL;
  if (s.indexOf("drop") >= 0)      return A_DROP;
  if (s.indexOf("dupl") >= 0)      return A_DUPL;
  if (s.indexOf("unknown") >= 0 || s.indexOf("anomal") >= 0 || s.indexOf("autoencoder") >= 0) return A_UNKNOWN;
  if (s.indexOf("attack") >= 0 || s.indexOf("xgb") >= 0 || s.indexOf("dos") >= 0) return A_KNOWN;
  return A_NONE;
}
void grabConfidence(const String& s) {
  lastConf[0] = 0;
  int i = s.indexOf("conf");
  if (i < 0) return;
  while (i < (int)s.length() && !(isdigit(s[i]) || s[i] == '.')) i++;
  int j = i;
  while (j < (int)s.length() && (isdigit(s[j]) || s[j] == '.')) j++;
  if (j > i) s.substring(i, min(j, i + 6)).toCharArray(lastConf, sizeof(lastConf));
}
void handleMessage(String msg, const char* source) {
  lastMsgMs = millis();
  String s = msg; s.toLowerCase();
  Serial.printf("[%s] %s\n", source, msg.c_str());
  AttackType t = classify(s);
  scanStart = millis();
  if (t == A_NONE) return;
  if (s.indexOf("xgb") >= 0 || s.indexOf("supervised") >= 0) strcpy(lastModel, "XGBoost");
  else if (s.indexOf("autoenc") >= 0 || s.indexOf("anomaly") >= 0) strcpy(lastModel, "Autoencoder");
  else strcpy(lastModel, "AI model");
  grabConfidence(s);
  counts[t]++;
  lastAttack = currentAttack = t;
  attackStart = millis();
  alertScreenUntil = millis() + 3000;
  mode = M_ATTACK;
  playPattern(t);
}
void mqttCallback(char* topic, byte* payload, unsigned int len) {
  String m; m.reserve(len + 1);
  for (unsigned int i = 0; i < len; i++) m += (char)payload[i];
  handleMessage(m, "MQTT");
}
String uartLine;
void uartUpdate() {
#if USE_UART
  while (Serial2.available()) {
    char c = Serial2.read();
    if (c == '\n' || c == '\r') { if (uartLine.length()) handleMessage(uartLine, "UART"); uartLine = ""; }
    else if (uartLine.length() < 300) uartLine += c;
  }
#endif
}
uint32_t lastConnTry = 0;
void netUpdate() {
#if USE_MQTT
  if (WiFi.status() == WL_CONNECTED && !mqtt.connected() && millis() - lastConnTry > 5000) {
    lastConnTry = millis();
    String id = "n4-sentinel-" + String((uint32_t)ESP.getEfuseMac(), HEX);
    if (mqtt.connect(id.c_str())) mqtt.subscribe(MQTT_TOPIC);
  }
  if (WiFi.status() != WL_CONNECTED && millis() - lastConnTry > 10000) {
    lastConnTry = millis(); WiFi.disconnect(); WiFi.begin(WIFI_SSID, WIFI_PASS);
  }
  mqtt.loop();
  bool nowUp = (WiFi.status() == WL_CONNECTED) && mqtt.connected();
#else
  bool nowUp = (millis() - lastMsgMs < 60000);
#endif
  if (mode == M_BOOT) { linkUp = nowUp; return; }

  // DEBOUNCE: ignore brief flaps so the tubes don't flicker green/red.
  // Must stay changed for: 1.5 s to go UP (green), 3 s to go DOWN (red).
  static bool pend = false; static uint32_t pendSince = 0;
  if (nowUp != linkUp) {
    if (nowUp != pend) { pend = nowUp; pendSince = millis(); }
    uint32_t need = nowUp ? 1500 : 3000;
    if (millis() - pendSince > need) {
      linkUp = nowUp;
      if (linkUp) { if (mode == M_LINKDOWN) mode = M_IDLE; playLinkUp(); }
      else { if (mode != M_ATTACK) { mode = M_LINKDOWN; linkDownStart = millis(); } playLinkDown(); }
    }
  } else { pend = nowUp; }
}

// ===================== LIGHT PATTERNS =====================
void fillTube(int t, CRGB c) { fill_solid(leds[t], LEDS_PER_TUBE, c); }

// Boot: each tube lights white alone, then a soft white fade
void drawBoot(uint32_t e) {
  ledsClear();
  if (e < 1500) { int t = e / 300; if (t < NUM_TUBES) fillTube(t, CRGB::White); }
  else if (e < 3200) { uint8_t b = beatsin8(40, 20, 160); for (int t = 0; t < NUM_TUBES; t++) fillTube(t, CRGB(b, b, b)); }
  else { mode = linkUp ? M_IDLE : M_LINKDOWN; linkDownStart = millis(); if (linkUp) playLinkUp(); }
}

// Each tube = one 5G connection (chain order): 0=Radio 1=N2 2=N4(monitored) 3=N3 4=N6
#define TUBE_N4 2
#define TUBE_N6 4

// one smooth green comet flowing along a single tube = data on that connection
void flowTube(int t, uint32_t ms, uint16_t speed) {
  CRGB* b = leds[t];
  for (int i = 0; i < LEDS_PER_TUBE; i++) b[i].nscale8(200);   // soft fading trail
  int head = (ms / speed) % LEDS_PER_TUBE;
  b[head] += CRGB(0, 255, 60);
  b[(head + 1) % LEDS_PER_TUBE] += CRGB(0, 120, 30);
}

// IDLE (no attack): every connection (tube) flows green = data roaming across the 5G path
void drawIdle(uint32_t ms) {
  for (int t = 0; t < NUM_TUBES; t++) flowTube(t, ms + t * 300, 45);   // staggered flow
}

void drawLinkDown(uint32_t ms) {
  uint32_t e = ms - linkDownStart;
  ledsClear();
  if (e < 1500) { int off = e / 300; for (int t = off; t < NUM_TUBES; t++) fillTube(t, CRGB(255, 60, 0)); }
  else { uint16_t pz = (ms % 1200); uint8_t b = (pz < 120) ? 120 : (pz > 240 && pz < 360) ? 90 : 8;
         for (int t = 0; t < NUM_TUBES; t++) fillTube(t, CRGB(b, 0, 0)); }
}

// ATTACK: the N4 tube turns RED (attacked control link); the user-data tube (N6) goes
// choppy (data disrupted); the other connections keep flowing green.
void drawAttack(uint32_t ms) {
  uint32_t e = ms - attackStart;
  flowTube(0, ms,       45);   // Tube 1 = Radio  (keeps flowing)
  flowTube(1, ms + 300, 45);   // Tube 2 = N2     (keeps flowing)
  flowTube(3, ms + 600, 45);   // Tube 4 = N3     (keeps flowing)
  bool on = ((ms / 250) % 2) == 0;                 // Tube 3 = N4 -> blink RED
  fillTube(TUBE_N4, on ? CRGB::Red : CRGB::Black);
  for (int i = 0; i < LEDS_PER_TUBE; i++)          // Tube 5 = N6 -> choppy green
    leds[TUBE_N6][i] = (random(100) < 45) ? CRGB::Black : CRGB(0, 180, 40);
  if (e > ATTACK_HOLD_MS) {
    mode = linkUp ? M_IDLE : M_LINKDOWN; linkDownStart = millis(); currentAttack = A_NONE;
  }
}

void ledUpdate() {
  static uint32_t last = 0;
  uint32_t ms = millis();
  if (ms - last < 16) return;               // ~60 fps
  last = ms;
  switch (mode) {
    case M_BOOT:     drawBoot(ms - bootStart); break;
    case M_IDLE:     drawIdle(ms); break;
    case M_LINKDOWN: drawLinkDown(ms); break;
    case M_ATTACK:   drawAttack(ms); break;
  }
  ledsShow();
}

// ===================== OLED =====================
void oledUpdate() {
  static uint32_t last = 0;
  if (millis() - last < 200) return;
  last = millis();
  oled.clearDisplay();
  if (mode == M_BOOT) {
    uint32_t e = millis() - bootStart;
    oled.setTextSize(1); oled.setCursor(0, 0); oled.print("5G N4 SENTINEL");
    oled.setTextSize(2); oled.setCursor(0, 22);
    if (e < 1500) { oled.print("TUBE "); oled.print(e / 300 + 1); } else oled.print("STARTING");
    oled.display(); return;
  }
  if (millis() < alertScreenUntil && lastAttack != A_NONE) {
    bool inv = (millis() / 250) % 2;
    oled.fillRect(0, 0, 128, 64, inv ? SSD1306_WHITE : SSD1306_BLACK);
    oled.setTextColor(inv ? SSD1306_BLACK : SSD1306_WHITE);
    oled.setTextSize(2); oled.setCursor(0, 0);
    oled.print(lastAttack == A_UNKNOWN ? "ANOMALY!" : "ATTACK!");
    oled.setTextSize(1); oled.setCursor(0, 22); oled.print(TYPE_NAME[lastAttack]);
    oled.setCursor(0, 36); oled.print("by "); oled.print(lastModel);
    if (lastConf[0]) { oled.setCursor(0, 48); oled.print("conf "); oled.print(lastConf); }
    oled.setTextColor(SSD1306_WHITE);
    oled.display(); return;
  }
  oled.setTextSize(1);
  oled.setCursor(0, 0);  oled.print("5G N4 SENTINEL "); oled.print(linkUp ? "NET OK" : "DOWN");
  oled.setCursor(0, 9);
  oled.print("Pi:"); oled.print(millis() - lastMsgMs < 30000 && lastMsgMs ? "OK " : "-- ");
  oled.print(" RSSI:"); oled.print(WiFi.status() == WL_CONNECTED ? WiFi.RSSI() : 0);
  if (muted) oled.print(" M");
  oled.setCursor(0, 18);
  if (inaOk) oled.printf("%.2fV %4.0fmA %.1fW", busV, currentmA, powerW);
  else oled.print("Pwr: INA219 not found");
  oled.drawLine(0, 28, 127, 28, SSD1306_WHITE);
  oled.setCursor(0, 32); oled.print("Last:"); oled.print(TYPE_NAME[lastAttack]);
  oled.setCursor(0, 44);
  oled.printf("EST%-3u DEL%-3u DRP%-3u", counts[A_EST], counts[A_DEL], counts[A_DROP]);
  oled.setCursor(0, 54);
  oled.printf("DUP%-3u UNK%-3u ATK%-3u", counts[A_DUPL], counts[A_UNKNOWN], counts[A_KNOWN]);
  oled.display();
}

void inaUpdate() {
  static uint32_t last = 0;
  if (!inaOk || millis() - last < 1000) return;
  last = millis();
  busV = ina219.getBusVoltage_V() + ina219.getShuntVoltage_mV() / 1000.0;
  currentmA = ina219.getCurrent_mA();
  powerW = ina219.getPower_mW() / 1000.0;
}

void buttonUpdate() {
  static bool lastState = HIGH; static uint32_t lastChange = 0;
  bool s = digitalRead(BUTTON_PIN);
  if (s != lastState && millis() - lastChange > 40) {
    lastChange = millis(); lastState = s;
    if (s == LOW) {
      muted = !muted;
      if (muted) { playing = false; buzzerOff(); }
      else { seqLen = 0; addNote(1800, 60); startSeq(); }
    }
  }
}

// ===================== SETUP / LOOP =====================
void setup() {
  Serial.begin(115200);
  pinMode(BUZZER_PIN, OUTPUT); digitalWrite(BUZZER_PIN, LOW);
  pinMode(BUTTON_PIN, INPUT_PULLUP);
  strip.begin(); strip.setBrightness(LED_BRIGHTNESS); ledsClear(); ledsShow();
  Wire.begin(21, 22);
  if (!oled.begin(SSD1306_SWITCHCAPVCC, OLED_ADDR)) Serial.println("OLED not found");
  oled.setTextColor(SSD1306_WHITE);
  inaOk = ina219.begin();
  Serial.println(inaOk ? "INA219 OK" : "INA219 NOT FOUND");
#if USE_UART
  Serial2.begin(UART_BAUD, SERIAL_8N1, UART_RX_PIN, UART_TX_PIN);
#endif
#if USE_MQTT
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  mqtt.setServer(MQTT_HOST, MQTT_PORT);
  mqtt.setCallback(mqttCallback);
  mqtt.setBufferSize(1024);
#endif
  seqLen = 0; addNote(1200, 80); addNote(0, 40); addNote(1800, 80); startSeq();
  bootStart = millis();
  mode = M_BOOT;
}

void loop() {
  netUpdate();
  uartUpdate();
  buttonUpdate();
  beepUpdate();
  inaUpdate();
  ledUpdate();
  oledUpdate();
  if (Serial.available()) {
    String s = Serial.readStringUntil('\n'); s.trim();
    if (s.length()) handleMessage(s, "TEST");
  }
}
