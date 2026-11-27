import cv2
import numpy as np
from time import sleep, time
from picamera2 import Picamera2
from basic_colormath import get_delta_e
import RPi.GPIO as GPIO
from RpiMotorLib import RpiMotorLib
from adafruit_servokit import ServoKit

mode = 'collect'

dir = 18
step = 17

motor = RpiMotorLib.A4988Nema(dir, step, [0, 0, 0], 'A4988')
kit = ServoKit(channels=16)

last_time = time()

def servo_go(num):
    kit.servo[num].angle = 60
    motor.motor_go(False, 'Full', 500, 0.0075, False, 0.05)
    kit.servo[num].angle = 0
    
def get_rgb(frame, rp=0.15):
    h, w = frame.shape[:2]
    cx, cy = w // 2, h // 2
    r = int(min(h, w) * rp)

    roi = frame[cy - r:cy + r, cx - r:cx + r].reshape(-1, 3)

    rgb = np.median(roi, axis=0).astype(int)
    return tuple(rgb)

def diff(color, colors):
    diffs = []
    for col in colors:
        diffs.append(get_delta_e(color, col))

    return(diffs.index(min(diffs)), diffs)

colors = []

picam2 = Picamera2()
config = picam2.create_preview_configuration(main={"size": (480, 360), "format": "RGB888"})
picam2.configure(config)
picam2.start()
sleep(2) 

while True:
    frame = picam2.capture_array()
    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

    h, w = frame.shape[:2]
    r = int(min(h, w) * 0.15)
    cx, cy = w // 2, h // 2
    cv2.rectangle(frame, (cx - r, cy - r), (cx + r, cy + r), (255, 255, 0), 1)

    cv2.imshow('Original', frame)

    now_time = time()
	
    if now_time - last_time >= 10 and mode == 'sort':
        if len(colors) > 0:
            color = get_rgb(frame_rgb)
            num, diffs = diff(color, colors)
            print(color)
            print(num, diffs)
            servo_go(num)
        else:
            print('Нет цветов для сравнения')
        last_time = now_time

    key = cv2.waitKey(1) & 0xFF

    if key == ord('x') and mode == 'collect':
        color = get_rgb(frame_rgb)
        if len(colors) == 0:
            colors.append(color)
        else:
            if min(diff(color, colors)[1]) > 10:
                colors.append(color)
            else:
                print('Этот цвет уже есть в списке')
        print(f"Цветов: {len(colors)}")
        
    elif key == ord('c') and mode == 'collect':
        mode = 'sort'
        
    elif key == ord('q'):
        break

cv2.destroyAllWindows()
picam2.stop()
GPIO.cleanup()
