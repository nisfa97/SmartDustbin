'''
Encapsulates physical pin setup, servo angle mapping, LED control, and 
ultrasonic distance measurement.
'''

import time
from machine import Pin, PWM, time_pulse_us

import settings

class DustbinHardware:
    def __init__(self):
        self.trig = Pin(settings.TRIG_PIN, Pin.OUT)
        self.echo = Pin(settings.ECHO_PIN, Pin.IN)
        self.led = Pin(settings.LED_PIN, Pin.OUT)
        self.servo = PWM(Pin(settings.SERVO_PIN), freq=settings.SERVO_FREQ)

        self.trig.value(0)
        self.led.value(0)
        self.set_angle(settings.CLOSED_ANGLE)

    def set_angle(self, angle):
        clamped = max(0, min(180, angle))
        duty = int(
            settings.MIN_DUTY
            + (clamped / 180) * (settings.MAX_DUTY - settings.MIN_DUTY)
        )
        self.servo.duty_u16(duty)

    def set_led(self, state):
        self.led.value(1 if state else 0)

    def measure_dist_cm(self):
        self.trig.value(0)
        time.sleep_us(2)

        self.trig.value(1)
        time.sleep_us(10)
        self.trig.value(0)

        duration = time_pulse_us(self.echo, 1, 30000)
        if duration <= 0:
            return None

        distance = (duration * 0.0343) / 2
        if not (
            settings.MIN_VALID_DISTANCE_CM
            <= distance
            <= settings.MAX_VALID_DISTANCE_CM
        ):
            return None

        return distance

    def deinit(self):
        self.servo.deinit()
