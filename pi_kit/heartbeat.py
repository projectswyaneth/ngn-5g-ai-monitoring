from gpiozero import LED
from time import sleep
hb = LED(17)          # GPIO17 = physical pin 11  -> ESP32 G27
while True:
    hb.toggle()
    sleep(1)
