#!/usr/bin/env python3

# NeoPixel library strandtest example
# Author: Tony DiCola (tony@tonydicola.com)
#
# Direct port of the Arduino NeoPixel library strandtest example.  Showcases
# various animations on a strip of NeoPixels.

import random
import colorsys
import math
import os
from time import sleep
from multi_ws281x import mPixelStrip, mRGBW
from PIL import Image
import argparse
import sys
import numpy as np
import time
from utils import tuple_difference, tuple_norm
from iterator import PieIterator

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
        for bulb in self.z2mbulbs: 
            self.smart_bulb_plan.append((bulb, PieIterator(PieShowRenderer.create_smart_bulb_plan(bulb.startColumn, self.pixels, self.height, self.fps))))
        #PieShowRenderer.create_smart_bulb_plan(self.z2mbulbs[0].startColumn, self.pixels, self.height, self.fps)
        #for plug in self.z2mplugs: 
        #    self.smart_plug_plan.append((bulb, PieShowRenderer.create_smart_bulb_plan(self.pixels)))
        print(self.smart_bulb_plan)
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
        for (bulb,plan_iterator) in self.smart_bulb_plan:
            while (plan_iterator.has_next() and plan_iterator.peak_next()['frame_idx'] <= self.currentFrameIdx):
                plan = plan_iterator.next()
                bulb.pushState(plan['payload'])
                print('pushing ', plan['payload'])
        
        
        self.frameCount += 1
        self.currentFrameIdx += 1

        self.strip.show()
        return True
    
    @staticmethod
    def create_smart_bulb_plan(column, image_pixels, numFrames, fps):

        time_payloads = []
        def current_bulb_color_rgb():
            for i in reversed(range(len(time_payloads))):
                if time_payloads[i]['rgb'] >= (5,5,5): return time_payloads[i]['rgb']
            return (0,0,0)

        def current_bulb_on():
            if len(time_payloads) == 0: return False
            return time_payloads[len(time_payloads) - 1]['rgb'] >= (5,5,5)
        # want data structure: [(time, payload), (time, payload), (time, payload)...] sorted by time
        
        # Start by creating a list of all pixels in the column for this bulb which represent the difference between the current frame and the next frame
        derivative_column_rgb = []
        for row in range(0, numFrames):
            (r,g,b) = image_pixels[column, row]
            (last_r, last_g, last_b) = (0,0,0)
            if (row - 1 >= 0): (last_r, last_g, last_b) = image_pixels[column, row - 1]
            derivative_column_rgb.append((r - last_r, g - last_g, b - last_b))
        derivative_column_rgb.append((0,0,0))
#        for i in range(0, len(derivative_column_rgb)): print(i, ": ", derivative_column_rgb[i])
        
        (current_delta_r, current_delta_g, current_delta_b) = (0,0,0)
        current_frame_start = None
        
        #scan through derivative column to find all segments of constant slope
        for i in range(0, len(derivative_column_rgb)):
            if current_frame_start != None and tuple_norm(tuple_difference(derivative_column_rgb[i], (current_delta_r, current_delta_g, current_delta_b))) > 5:
                #change detected, now add time payload for the current scan then set all to null
                (start_r, start_g, start_b) = image_pixels[column, current_frame_start - 1]

#                print("bulb on: ", current_bulb_on())
                (end_r, end_g, end_b) = image_pixels[column, i - 1]
                (end_h, end_s, end_v) = colorsys.rgb_to_hsv(end_r / 255, end_g / 255, end_b / 255)
                end_h = round(end_h * 360)
                end_s = round(end_s * 100)
                end_v = round(end_v * 254)
                
 #               print((start_h, start_s, start_v), (end_h, end_s, end_v), current_frame_start - 1, i - 1)
                payload = {}

                #conditions for plan addition
                change_in_derivative = tuple_norm(tuple_difference((start_r, start_g, start_b),(end_r, end_g, end_b))) > 5
#                change_from_current_bulb_color = tuple_norm(tuple_difference((end_r, end_g, end_b), current_bulb_color_rgb())) > 5
                if change_in_derivative: #and change_from_current_bulb_color:
                    if end_v <= 5 and current_bulb_on(): payload['state'] = "OFF"
                    elif end_v > 5 and tuple_norm(tuple_difference(current_bulb_color_rgb(), (end_r, end_g, end_b))) > 5:
                        payload['color'] = {
                            "hue": end_h,
                            "saturation": end_s
                        }
                        payload['brightness'] = max(2, round(end_v))
                    elif end_v > 5 and not current_bulb_on(): payload['state'] = "ON"
                    transition = ((i - 1) - current_frame_start) / fps
                    if transition > 0.5: payload['transition'] = transition - 0.25
                    
                    if len(payload.keys()) > 0:
                        time_payloads.append({
                            "frame_idx": current_frame_start, 
                            "payload": payload, 
                            "rgb": (end_r, end_g, end_b)
                        })
                        print(time_payloads[len(time_payloads) -1])
                
                #set current scan to null
                (current_delta_r, current_delta_g, current_delta_b) = (None,None,None)
                current_frame_start = None
                
            if current_frame_start == None:
                current_frame_start = i
                (current_delta_r, current_delta_g, current_delta_b) = derivative_column_rgb[current_frame_start]
        
        return time_payloads


