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
        this.pixels = img.load()
        this.width, this.height = img.size
        this.strip = strip
        this.smartbulbs = smartbulbs
        
        print('Pixel Count: ', this.width)
        print('Frames: ', this.height)
        print('FPS: ', this.fps)
        
        this.durationSeconds = height/fps

        this.startTimeSeconds = starttime
        this.frameCount = 0
    
    def update():
        now = time.time() - startTimeSeconds
        
        if (now >= durationSeconds):
            return false
        elif (now < 0):
            return true             #early return if not ready to start yet
            
        y = math.floor(now * fps)
        for x in range(this.width):
            (r,g,b) = pixels[x,y]
            c = mRGBW(r,g,b)
            if (x < self.C1_LEN):
                self.strip.setPixelColor(0, x, c)
            else if (x < self.C1_LEN + self.C2_LEN):
                self.strip.setPixelColor(1, x - self.C1_LEN, c)
            

        self.strip.show()
        frameCount += 1
        print("[", self.name, "] Frame ", frame, ", FPS: ", (frameCount / now) if now > 0.5 else 0, " DeltaT: ", (time.time() - startTimeSeconds) - (frame / fps))

        now = time.time() - startTimeSeconds
        return true


