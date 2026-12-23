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
        self.smart_bulb_plan = []
        #self.smart_plug_plan = []
      #  for bulb in self.z2mbulbs: 
   #         self.smart_bulb_plan.append((bulb, PieShowRenderer.create_smart_bulb_plan(bulb.startColumn, self.pixels)))
        PieShowRenderer.create_smart_bulb_plan(self.z2mbulbs[0].startColumn, self.pixels)
        #for plug in self.z2mplugs: 
        #    self.smart_plug_plan.append((bulb, PieShowRenderer.create_smart_bulb_plan(self.pixels)))
        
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
            
        # Smart Bulbs
        # if its time, get the next smartbulbpayload and push it
        
        
        
        
        self.frameCount += 1
        self.currentFrameIdx += 1

        self.strip.show()
        return True
    
    @staticmethod
    def create_smart_bulb_plan(self, column, image_pixels):
        time_payloads = []
        # want data structure: [(time, payload), (time, payload), (time, payload)...] sorted by time
        
        # Start by creating a list of all pixels in the column for this bulb which represent the difference between the current frame and the next frame
        derivative_column_rgb = []
        for row in range(0, self.height - 1):
            (r,g,b) = self.pixels[column, row]
            (next_r, next_g, next_b) = self.pixels[column, row + 1]
            derivative_column_rgb.append((next_r - r, next_g - g, next_b - b))
        
        print(derivative_column_rgb)
        exit()
        
        (current_delta_r, current_delta_g, current_delta_b) = (None,None,None)
        current_frame_start = None
        gradient_
        #scan through derivative column to find all segments of constant slope
        for i in range(0, len(derivative_column_rgb))
            if current_frame_start != None and derivative_column_rgb[i] != (current_delta_r, current_delta_g, current_delta_b):
                #change detected, now add time payload for the current scan then set all to null
                
                (start_r, start_g, start_b) = image_pixels[column, current_frame_start]
                (end_r, end_g, end_b) = image_pixels[column, i - 1]
                
                (start_h, start_s, start_v) = colorsys.rgb_to_hsv(start_r / 255, start_g / 255, start_b / 255)
                start_h *= 360
                start_s *= 100
                start_v *= 100
                
                (end_h, end_s, end_v) = colorsys.rgb_to_hsv(start_r / 255, start_g / 255, start_b / 255)
                end_h *= 360
                end_s *= 100
                end_v *= 100
                
                payload = {}
                
                if (current_frame_start == i - 1):
                    #instantaneous transition
                    payload['color'] = {
                        "hue": end_h
                        "saturation": end_s
                    }
                    payload['brightness'] = end_v
                else:
                    payload['color'] = {
                        "hue": end_h
                        "saturation": end_s
                    }
                    payload['brightness'] = end_v
                    payload['transition'] = ((i - 1) - current_frame_start) / self.fps
                    #gradient/long duration constant color: check if start color == end color
                
                
                time_payload.append((current_frame_start, payload))
                
                #set current scan to null
                (current_delta_r, current_delta_g, current_delta_b) = (None,None,None)
                current_frame_start = None
                
            if current_frame_start == None:
                current_frame_start = i
                (current_delta_r, current_delta_g, current_delta_b) = derivative_column_rgb[i]
            
        return time_payloads
    


