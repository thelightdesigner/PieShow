import random
import colorsys
import os
import time
import math
from multi_ws281x import mPixelStrip, mRGBW
from PIL import Image
import argparse

class LEDTape:
    
    def __init__(self, lightID, name, C1_GPIO, C2_GPIO, C1_LEN, C2_LEN):
        self.lightID = lightID
        self.name = name
        self.C1_GPIO = C1_GPIO
        self.C2_GPIO = C2_GPIO
        self.C1_LEN = C1_LEN
        self.C2_LEN = C2_LEN
        self.strip = mPixelStrip(C1_GPIO, C2_GPIO, C1_LEN, C2_LEN)
        self.strip.begin()
        
    def setAll(self, color):
        for i in range(self.C1_LEN):
            self.strip.setPixelColor(0, i, color)
        for i in range(self.C2_LEN):
            self.strip.setPixelColor(1, i, color)


    def set(self, ch, led, color):
        self.strip.setPixelColor(ch, led, color)
    
    def setAllRainbow(self, index, scale, brightness):
        print('rinaobw')
        for i in range(self.C1_LEN):
            (r,g,b) = self.hsv2rgb(((i + index) / scale) % 1, 1,brightness / 255)
            color = mRGBW(r,g,b)
            self.strip.setPixelColor(0, i, color)
        for i in range(self.C2_LEN):
            (r,g,b) = self.hsv2rgb(((i + index) / scale) % 1, 1,brightness / 255)
            color = mRGBW(r,g,b)
            self.strip.setPixelColor(1, i, color)

    def christmasLight(self):
        for i in range(self.C1_LEN):
            self.set(0, i, mRGBW(27, 14, 4) if random.random() > 0.8 else mRGBW(0,0,0))
        for i in range(self.C2_LEN):
            self.set(1, i, mRGBW(27, 14, 4) if random.random() > 0.8 else mRGBW(0,0,0))
        self.strip.show()


    def show(self):
        self.strip.show()
        
    def hsv2rgb(self, h,s,v):
        return tuple(round(i * 255) for i in colorsys.hsv_to_rgb(h,s,v))
