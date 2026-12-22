#!/usr/bin/env python3

# NeoPixel library strandtest example
# Author: Tony DiCola (tony@tonydicola.com)
#
# Direct port of the Arduino NeoPixel library strandtest example.  Showcases
# various animations on a strip of NeoPixels.

import random
import colorsys
import os
from time import sleep
import math
from multi_ws281x import mPixelStrip, mRGBW
from PIL import Image
import argparse
import sys
import numpy as np
import time

class PieShowRenderer:

    def setup(self, img, fps, strip, z2mbulbs, z2mplugs, tape_segment_maps):
        self.pixels = img.load()
        self.width, self.height = img.size
        self.strip = strip
        self.z2mbulbs = z2mbulbs
        self.z2mplugs = z2mplugs
        self.fps = fps
        self.spf = 1 / fps
        self.tape_segment_maps = tape_segment_maps
    #    print(self.tape_segment_maps)
        print('Pixel Count: ', self.width)
        print('Frames: ', self.height)
        print('FPS: ', self.fps)
        print('Pixels: ', self.pixels[0,0])

        self.durationSeconds = self.height/self.fps
        self.startTimeSeconds = None
        self.frameCount = 0

       #TODO add validation for image dimensions

    def start(self):
        self.startTimeSeconds = time.time()
        self.startFrameCount = time.time()
        self.currentFrameIdx = 0


    def update(self):
        now = time.time() - self.startTimeSeconds
        

        # VSync Implementation: use PID controller to add delay or skip ahead proportional to how behind we are
        frameDisplayTime = self.currentFrameIdx / self.fps
        timeNudge = (frameDisplayTime - now) * 0.9
        if timeNudge > 0:
            sleep(timeNudge)
        else:
            self.currentFrameIdx += math.floor(-1 * timeNudge * self.fps)

        if (self.currentFrameIdx >= self.height):
            return False
        y = self.currentFrameIdx
        # LED Tape
        for segment in self.tape_segment_maps:
            for x in range(segment['startColumn'], segment['startColumn'] + segment['pixels']):
                (r,g,b) = self.pixels[x,y]
                c = (0 << 24) | (r << 16) | (g << 8) | b
                self.strip.set(segment['channel'], segment['startPixel'] + x - segment['startColumn'], c)
        
        if (self.frameCount > 20):
            print("FPS: ", self.frameCount / (time.time() - self.startFrameCount))
            print("Time: ", now)
            print("Duration: ", self.durationSeconds)
            self.frameCount = 0
            self.startFrameCount = time.time()
        self.frameCount += 1
        self.currentFrameIdx += 1

        self.strip.show()
        return True


