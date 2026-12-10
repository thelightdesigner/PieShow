#!/usr/bin/env python3

# NeoPixel library strandtest example
# Author: Tony DiCola (tony@tonydicola.com)
#
# Direct port of the Arduino NeoPixel library strandtest example.  Showcases
# various animations on a strip of NeoPixels.

import random
import colorsys
import os
import time
import math
from multi_ws281x import mPixelStrip, mRGBW
from PIL import Image
import argparse

class PieShowRenderer:

    def setup(self, img, fps, starttime, strip, smartbulbs):
        self.pixels = img.load()
        self.width, self.height = img.size
        self.strip = strip
        self.smartbulbs = smartbulbs
        self.fps = fps

        print('Pixel Count: ', self.width)
        print('Frames: ', self.height)
        print('FPS: ', self.fps)
        print('Pixels: ', self.pixels[0,0])
        
        self.durationSeconds = self.height/self.fps

        self.startTimeSeconds = starttime
        self.frameCount = 0
    
    def update(self):
        now = time.time() - self.startTimeSeconds
        
        if (now >= self.durationSeconds):
            return False
        elif (now < 0):
            return True             #early return if not ready to start yet
            
        y = math.floor(now * self.fps)
        for x in range(self.width):
            (r,g,b) = self.pixels[x,y]
            c = mRGBW(r,g,b)
            if (x < self.strip.C1_LEN):
                self.strip.set(0, x, c)
            elif (x < self.strip.C1_LEN + self.strip.C2_LEN):
                self.strip.set(1, x - self.strip.C1_LEN, c)
            

        self.strip.show()
        self.frameCount += 1
        print("[ Frame ", self.frameCount, ", FPS: ", (self.frameCount / now) if now > 0.5 else 0, " DeltaT: ", (time.time() - self.startTimeSeconds) - (self.frameCount / self.fps))

        now = time.time() - self.startTimeSeconds
        return True


