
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
import json
import shlex
from enum import Enum

from rpi_ws281x import PixelStrip, Color

class PieShowState(Enum):
    INITIALIZE = 0
    START_IDLE = 1
    UPDATE_IDLE = 2
    START_RAVE = 3
    UPDATE_RAVE = 4
    END_RAVE = 5
    ERROR = 6
    
class PieShowErrorState(Enum):
    NOT_SET = 0
    BUTTON_DEPRESSED_ON_START = 1

class RaveModeMachine:

    # --------STATE VARIABLES------------
    config = None
    LED_strip = None
    MQTT_client = None
    Z2M_bulbs = []
    Z2M_plugs = []
    renderer = None
    errNum = PieShowErrorState.NOT_SET
    mapFiles = None
    selectedMapPath = None
    selectedMapInfo = None
    selectedMapImage = None
    preRaveLightState = None
    audioPlayerProcess = None
    state = PieShowState.INITIALIZE


    def log(self, msg):
        print("[" + state.name + "] " + msg)
        
    # --------------PIESHOW FUNCTIONS (can modify state variables but NOT state)---------------------
    # SETUP
    def load_config(self):
        c = None
        with open("config.json", "r") as file:
            c = json.load(file)
        return c

    def setup_gpio_input_pin(self, pin):
        GPIO.setmode(GPIO.BOARD)
        GPIO.setup(pin, GPIO.IN)

    def create_LEDTape(self, ledTapeInfo):
        ledTapeChannels = ledTapeInfo['channels']
        if len(ledTapeChannels) != 2:
            raise Exception('Must have 2 channels. Count=', len(ledTapeChannels))
            #TODO: Support one channel led tapes
        return LEDTape(ledTapeInfo['name'], ledTapeInfo['startColumn'], ledTapeChannels[0]['GPIO'], ledTapeChannels[1]['GPIO'], ledTapeChannels[0]['pixels'], ledTapeChannels[1]['pixels'])

    def create_MQTT_client(self):
        client = mqtt.Client(CallbackAPIVersion.VERSION2)
        client.connect("localhost", 1883)
        return client

    def create_Z2M_bulbs(self, z2mBulbInfos):
        bulbList = []
        for bulbInfo in z2mBulbInfos:
            bulbList.append(Z2MBulb(bulbInfo['name'], bulbInfo['startColumn'], bulbInfo['friendlyName'], MQTT_client))
        return bulbList

    def create_Z2M_plugs(self, z2mPlugInfos):
        plugList = []
        for plugInfo in z2mPlugInfos:
            plugList.append(Z2MPlug(plugInfo['name'], plugInfo['startColumn'], plugInfo['friendlyName'], MQTT_client))
        return plugList

    # IDLE
    def button_pressed(self, startRaveListeningPin):
        return GPIO.input(startRaveListeningPin)

    def display_animated_rainbow(self):
        idx = math.floor(time.time()) #TODO make this work
        LED_strip.setAllRainbow(idx, 500,10)
        LED_strip.show()

    # RAVE MODE
    def ping_sonos(self):
        os.system("sudo XDG_RUNTIME_DIR=\"/run/user/1000\" pw-play --volume=0.015 -p /home/light/PieShow/60hz.mp3")

    def disable_all_smart_devices(self):
        for bulb in Z2MBulbs:
            bulb.set(False)
        for plug in Z2MPlugs:
            plug.set(False)

    def load_map_info(self):
        info = None
        with open(os.path.join(selectedMapInfo, "info.json"), "r") as file:
            info = json.load(file)
        return info

    def load_map_image(self, imagePath):
        img = Image.open(imagePath)
        if img.mode != "RGB":
            img = pieShowImage.convert("RGB")
        return img

    #start song
    def create_audio_player(self, songPath):
        songCommand = "pw-play " + songPath
        audioEnv = os.environ.copy()
        audioEnv["XDG_RUNTIME_DIR"] = "/run/user/1000"
        return subprocess.Popen(shlex.split(songCommand), env=audioEnv)

    # TAPE UI
    def display_error_animation(self):
        if (time.time() % 2 > 1): LED_strip.setALl(mRGBW(10,0,0))
        else: LED_strip.setALl(mRGBW(0,0,0))
        
        for i in range(20,40):
            LED_strip.set(0, i, mRGBW(0,0,0))
        LED_strip.set(0, 20 + errNum, mRGBW(255,255,255))
        LED_strip.show()

    # -------------------------STATES-------------------------
    state = PieShowState.INITIALIZE

    def state_initialize(self):
        log('Loading config.json')
        config = load_config()
        print(config)

        log('Initializing GPIO')
        setup_gpio_input_pin(config["startRaveListeningPin"])
        print(config)    
        log('Initializing LEDTapes')
        LED_strip = create_LEDTape(config['devices']['LEDTape'])
        print(config)    
        
        log('Initializing MQTT client')
        print(config)    

        MQTT_client = create_MQTT_client()
        print(config)    

        Z2M_bulbs = create_Z2M_bulbs(config['devices']['Z2MBulbs'])
        print(config)    

        Z2M_plugs = create_Z2M_plugs(config['devices']['Z2MPlugs'])  
        print(config)    
      
        return PieShowState.START_IDLE

    def state_start_idle(self):
        log("")
        #check if estop button pressed
        
        print(config)
        if button_pressed(config['startRaveListeningPin']):
            errNum = PieShowErrorState.BUTTON_DEPRESSED_ON_START
            return PieShowState.ERROR
        
        return PieShowState.UPDATE_IDLE

    def state_update_idle(self):
        # check estop button pressed
        if button_pressed(config['startRaveListeningPin']):
            return PieShowState.START_RAVE

        # TODO: check connection to smart devices periodically
        
        # display ambient led pattern
        display_animated_rainbow()
        return PieShowState.IDLE

    def state_start_rave(self):
        log("Starting rave!")
        
        log('Pinging Sonos...')
        ping_sonos()
        disable_all_smart_devices()
        sleep(0.5)
        
        log("Loading map...")
        mapFiles = os.listdir('maps')
        selectedMapPath = os.path.join('/home/light/PieShow/maps', mapFiles[0])
        selectedMapInfo = load_map_info()
        selectedMapImage = load_map_image(os.path.join(selectedMapPath, selectedMapInfo['mapFileName']))

        log("Instantiating PieShowRenderer...")
        renderer = PieShowRenderer()
        renderer.setup(selectedMapImage, selectedMapPath["FPS"], LED_strip, Z2M_bulbs, Z2M_plugs)

        log('Starting song...')
        audioPlayerProcess = create_audio_player(os.path.join(selectedMapPath, selectedMapInfo["songFileName"]))

        log('Syncing...')
        sleep(2)
        
        log('Starting show...')
        renderer.start()
        return PieShowState.UPDATE_RAVE

    def state_update_rave(self):
        if button_pressed(config['startRaveListeningPin']) == False:
            return PieShowState.END_RAVE

        renderer.update()
        return PieShowState.UPDATE_RAVE

    def state_end_rave(self):
        log('Terminate audio process')
        # kill audio stream
        audioPlayerProcess.terminate()
        
        # set all leds to black
        log('Set tape black')
        LED_strip.setAll(mRGBW(0,0,0))
        LED_strip.show()
        
        # TODO return z2ms to state before rave started
        log('Restore smart devices TODO')
        
        sleep(1)
        return PieShowState.START_IDLE
        
    def state_error(self):
        #handle error and exit
        log(errNum)
        display_error_animation()
        
        #else stay in error
        return PieShowState.ERROR

    # ---------------STATE EXECUTER-------------------
    def main(self):
        print(state)
        while True:
        #    state = handle_commands()
            match state:
                case PieShowState.INITIALIZE: state = state_initialize()
                case PieShowState.START_IDLE: state = state_start_idle()
                case PieShowState.UPDATE_IDLE: state = state_update_idle()
                case PieShowState.START_RAVE: state = state_start_rave()
                case PieShowState.UPDATE_RAVE: state = state_update_rave()
                case PieShowState.END_RAVE: state = state_end_rave()
                case PieShowState.ERROR: state = state_error()

if __name__ == "__main__":
    RaveModeMachine().main()


    
