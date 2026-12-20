
import os
import json
import time
import math
import argparse

from multi_ws281x import mPixelStrip, mRGBW
from PIL import Image
from ledstrip import LEDTape
from render import PieShowRenderer
from gpiozero import Button
from z2mbulb import Z2MBulb
import paho.mqtt.client as mqtt
from paho.mqtt.enums import CallbackAPIVersion

from rpi_ws281x import PixelStrip, Color

LEDStrip = None
MQTTClient = None
Z2MBulbs = []
EStopButton = None

Renderer = None

parser = argparse.ArgumentParser()
parser.add_argument('-c', '--clear', action='store_true', help='clear the display on exit')
parser.add_argument('-i', '--index', action='store_true', help='')
parser.add_argument('-r', '--rainbow', action='store_true', help='')
parser.add_argument('-s', '--standby', action='store_true', help='')
args = parser.parse_args()

# ---------SETUP----------
print('Loading config.json')

config = {}
with open("config.json", "r") as file:
    config = json.load(file)

print(config)

# ESTOP BUTTON
if ('startRaveListeningPin' in config): 
    print('Initializing EStopButton')
    EStopButton = Button(config['startRaveListeningPin'])

# LED TAPE
print('Initializing LEDTapes')

ledTapeInfo = config['devices']['LEDTape']
ledTapeChannels = config['devices']['LEDTape']['channels']
if len(ledTapeChannels) != 2:
    raise Exception('Must have 2 channels. Count=', len(ledTapeChannels))
    #TODO: Support one channel led tapes

LEDStrip = LEDTape(ledTapeInfo['name'], ledTapeInfo['startColumn'], ledTapeChannels[0]['GPIO'], ledTapeChannels[1]['GPIO'], ledTapeChannels[0]['pixels'], ledTapeChannels[1]['pixels'])

# MQTT CLIENT
MQTTClient = mqtt.Client(CallbackAPIVersion.VERSION2)
MQTTClient.connect("localhost", 1883)

# SMART BULBS
for bulbInfo in config['devices']['Z2MBulbs']:
    Z2MBulbs.append(Z2MBulb(bulbInfo['name'], bulbInfo['startColumn'], bulbInfo['friendlyName'], MQTTClient))

Renderer = PieShowRenderer()

if args.standby:
   # LEDStrip.christmasLight()
    LEDStrip.setAll(mRGBW(27, 16, 4))
    LEDStrip.show()
    exit()
elif args.index:
    idx = 0
    ch = 0
    while True:
        print("idx=", idx, "ch=", ch)
        _in = input()
        LEDStrip.setAll(mRGBW(0,0,0))
        LEDStrip.set(ch, idx, mRGBW(100,100,100))
        LEDStrip.show()
        idx += 1
        if (idx >= ledTapeChannels[0]['pixels']):
            idx = 0
            ch = 1
        elif (idx >= ledTapeChannels[1]['pixels']):
           idx = 0
           ch = 0
elif args.clear:
    LEDStrip.setAll(mRGBW(0,0,0))
    LEDStrip.show()
    for bulb in Z2MBulbs:
        bulb.set(False)
    exit()
elif args.rainbow:
    idx = 0
    scale = 500
    while True:
        #TODO: improve efficiency of setAllRainbow
        LEDStrip.setAllRainbow(idx, scale,10)
        LEDStrip.show()
        idx += 2 #TODO: 
        if (idx >= scale): 
            idx = 0

print('Reading maps')
mapFiles = os.listdir('maps')
print('Map files: ', mapFiles)

mapIdx = 0
mapPath = os.path.join('/home/light/PieShow/maps', mapFiles[mapIdx])

print('Loading map ', mapPath)
mapInfo = {}
with open(os.path.join(mapPath, "info.json"), "r") as file:
    mapInfo = json.load(file)

print(mapInfo)
pieShowImagePath = os.path.join(mapPath, mapInfo["mapFileName"])

print('Reading PieShow image... ['+pieShowImagePath+']')

pieShowImage = Image.open(pieShowImagePath)
if pieShowImage.mode != "RGB":
    pieShowImage = pieShowImage.convert("RGB")

print('Image Obj = ', pieShowImage)
print('Rendering show...')
#config renderer
Renderer.setup(pieShowImage, mapInfo["FPS"], time.time(), LEDStrip, SmartBulbs)

#loop until renderer finished
rendering = True
while (rendering):
    rendering = Renderer.update()

LEDStrip.setAll(mRGB(0,0,0))
LEDStrip.show()
