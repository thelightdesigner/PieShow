
import RPi.GPIO as GPIO

class Button:
    def __init__(self, pinNum, samples):
        GPIO.setmode(GPIO.BOARD)
        GPIO.setup(pinNum, GPIO.IN)
        self.pin_num = pinNum
        self.num_samples_pressed = 0
        self.sample_size = samples

    def is_pressed(self):
        return self.num_samples_pressed > 0

    def poll(self):
        self.num_samples_pressed += 1 if GPIO.input(self.pin_num) else -1
        self.num_samples_pressed = max(-1 * self.sample_size, min(self.sample_size, self.num_samples_pressed))
