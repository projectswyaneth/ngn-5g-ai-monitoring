from gpiozero import Button
from signal import pause
import os
btn = Button(23, pull_up=True, bounce_time=0.1)   # GPIO23 = physical pin 16  <- ESP32 G26
btn.when_pressed = lambda: os.system("sudo reboot")
pause()
