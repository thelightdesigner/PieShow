
import os
import json
import time
import math
import argparse

from multi_ws281x import mPixelStrip, mRGBW
from PIL import Image
from ledstrip import LEDTape
from render import PieShowRenderer
import RPi.GPIO as GPIO
from z2mbulb import Z2MBulb
from z2mplug import Z2MPlug
import paho.mqtt.client as mqtt
from paho.mqtt.enums import CallbackAPIVersion
from time import sleep
#import thread
import subprocess
import shlex

from rpi_ws281x import PixelStrip, Color

LEDStrip = None
MQTTClient = None
Z2MBulbs = []
Z2MPlugs = []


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
GPIO.setmode(GPIO.BOARD)
GPIO.setup(config["startRaveListeningPin"], GPIO.IN)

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

# SMART PLUGS
for plugInfo in config['devices']['Z2MPlugs']:
    Z2MPlugs.append(Z2MPlug(plugInfo['name'], plugInfo['startColumn'], plugInfo['friendlyName'], MQTTClient))

Renderer = PieShowRenderer()

# ---------Handle Args--------------
if args.standby:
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
    for plug in Z2MPlugs:
        plug.set(False)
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

while (GPIO.input(config['startRaveListeningPin']) == False):
    print('waiting')
    sleep(0.25)

print('Button pressed!')

print('Pinging Sonos...')
os.system("sudo XDG_RUNTIME_DIR=\"/run/user/1000\" pw-play --volume=0.015 -p /home/light/PieShow/60hz.mp3")

sleep(0.5)

print('Set all lights off...')
LEDStrip.setAll(mRGBW(0,0,0))
LEDStrip.show()
for bulb in Z2MBulbs:
    bulb.set(False)
for plug in Z2MPlugs:
    plug.set(False)

sleep(0.5)


print('Reading maps...')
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

print('Rendering show...')


#config renderer
Renderer.setup(pieShowImage, mapInfo["FPS"], time.time(), LEDStrip, Z2MBulbs, Z2MPlugs)

#start song
print("song path: ", os.path.join(mapPath, mapInfo["songFileName"]))
songPath = os.path.join(mapPath, mapInfo["songFileName"])
songCommand = "pw-play " + os.path.join(mapPath, mapInfo["songFileName"])

audioEnv = os.environ.copy()
audioEnv["XDG_RUNTIME_DIR"] = "/run/user/1000"
subprocess.Popen(shlex.split(songCommand), env=audioEnv)

#loop until renderer finished
sleep(2.1)
#TODO: what causes this to not be exactly 2.000?
Renderer.start()

rendering = True
while (rendering):
    rendering = Renderer.update()

LEDStrip.setAll(mRGB(0,0,0))
LEDStrip.show()

