
import os
import json
import time
import math
import argparse

from multi_ws281x import mPixelStrip, mRGBW
from button import Button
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
from iterator import PieIterator

from rpi_ws281x import PixelStrip, Color

class PieShowState(Enum):
    INITIALIZE = 0
    START_IDLE = 1
    UPDATE_IDLE = 2
    START_RAVE = 3
    UPDATE_RAVE = 4
    END_RAVE = 5
    ERROR = 6
    DEBUG = 7
    
class PieShowErrorState(Enum):
    NOT_SET = 0
    BUTTON_DEPRESSED_ON_START = 1

class RaveModeMachine:
    def __init__(self, cmd_args):
        self.config = None
        self.cmd_args = cmd_args
        self.estop_button = None
        self.LED_strip = None
        self.MQTT_client = None
        self.Z2M_bulbs = []
        self.Z2M_plugs = []
        self.renderer = None
        self.maps = None
        self.selected_map_path = None
        self.selected_map_info = None
        self.selected_map_image = None
        self.audio_player_process = None
        self.state = PieShowState.INITIALIZE
        self.err_num = PieShowErrorState.NOT_SET
        self.playlist_iterator = None
        self.previous_state = None
        self.settings = None
    #-------------------------------HELPER METHODS----------------------------------
    def log(self, msg):
        print("[" + self.state.name + "] " + msg)

    def load_config(self):
        self.log('Loading config.json')
        with open("config.json", "r") as file:
            self.config = json.load(file)

    def load_settings(self):
        self.log('Loading settings.json')
        with open("settings.json", "r") as file:
            self.settings = json.load(file)

    def create_playlist_iterator(self):
        self.playlist_iterator = PieIterator(self.settings['playlist'])

    def create_estop_button(self):
        self.estop_button = Button(self.config['startRaveListeningPin'], 10)

    def create_LEDTape(self):
        self.log('Initializing LEDTapes')
        ledTapeInfo = self.config['devices']['LEDTape']
        ledTapeChannels = ledTapeInfo['channels']
        if len(ledTapeChannels) != 2:
            raise Exception('Must have 2 channels. Count=', len(ledTapeChannels))
            #TODO: Support one channel led tapes
        self.LED_strip = LEDTape(ledTapeInfo['name'], ledTapeChannels[0]['GPIO'], ledTapeChannels[1]['GPIO'], ledTapeChannels[0]['pixels'], ledTapeChannels[1]['pixels'])

    def create_MQTT_client(self):
        self.log('Initializing MQTT client')
        self.MQTT_client = mqtt.Client(CallbackAPIVersion.VERSION2)
        self.MQTT_client.connect("localhost", 1883)
        self.MQTT_client.loop_start()

    def create_Z2M_bulbs(self):
        self.log('Initializing Z2M bulbs')
        for bulbInfo in self.config['devices']['Z2MBulbs']:
            self.Z2M_bulbs.append(Z2MBulb(bulbInfo['name'], bulbInfo['column'], bulbInfo['friendlyName'], bulbInfo['defaultStatePayload'], self.MQTT_client))

    def create_Z2M_plugs(self):
        self.log('Initializing Z2M plugs')
        for plugInfo in self.config['devices']['Z2MPlugs']:
            self.Z2M_plugs.append(Z2MPlug(plugInfo['name'], plugInfo['column'], plugInfo['friendlyName'], plugInfo['defaultStatePayload'], self.MQTT_client))

    # IDLE

    def display_animated_rainbow(self):
        length = 500
        speed = 20
        idx = math.floor((time.time() % (length / speed)) * speed)
        self.LED_strip.setAllRainbow(idx, 500,10)
        self.LED_strip.show()

    # RAVE MODE
    def ping_sonos(self):
        self.log('Pinging Sonos...')
        os.system("sudo XDG_RUNTIME_DIR=\"/run/user/1000\" pw-play --volume=0.015 -p /home/light/PieShow/60hz.mp3")

    def disable_all_smart_devices(self):
        for bulb in self.Z2M_bulbs:
            bulb.push(False)
        for plug in self.Z2M_plugs:
            plug.push(False)
    
    def default_all_smart_devices(self):
        for bulb in self.Z2M_bulbs:
            bulb.pushState(bulb.defaultStatePayload)
        for plug in self.Z2M_plugs:
            plug.pushState(plug.defaultStatePayload)
 
    def load_maps(self):
        map_files = os.listdir('maps')
        self.maps = []
        for map_file in map_files:
            map_file_abs_path = os.path.join('/home/light/PieShow/maps', map_file)
            with open(os.path.join(map_file_abs_path, "info.json"), "r") as file:
                self.maps.append((map_file_abs_path, json.load(file)))

    def load_selected_map(self):
        self.log("Loading map...")
        selected_map_name = self.playlist_iterator.next()
        for (map_file_abs_path, map_info) in self.maps:
            if map_info['name'] == selected_map_name:
                self.selected_map_path = map_file_abs_path
                self.selected_map_info = map_info
      #error catch if nothing found

        self.selected_map_image = Image.open(os.path.join(self.selected_map_path, self.selected_map_info['mapFileName']))
        if self.selected_map_image.mode != "RGB":
            self.selected_map_image = self.selected_map_image.convert("RGB")        

    def create_renderer(self):
        self.log("Instantiating PieShowRenderer...")
        self.renderer = PieShowRenderer()
        self.renderer.setup(self.selected_map_image, self.selected_map_info["FPS"], self.LED_strip, self.Z2M_bulbs, self.Z2M_plugs, self.config['devices']['LEDTape']['segments'])

    #start song
    def create_audio_player(self):
        self.log('Starting song...')
        songPath = os.path.join(self.selected_map_path, self.selected_map_info["songFileName"])
        songCommand = "pw-play '" + songPath + "'"
        audioEnv = os.environ.copy()
        audioEnv["XDG_RUNTIME_DIR"] = "/run/user/1000"
        self.audio_player_process = subprocess.Popen(shlex.split(songCommand), env=audioEnv)

    # TAPE UI
    def display_error_animation(self):
        if (time.time() % 2 > 1): self.LED_strip.setAll(mRGBW(10,0,0))
        else: self.LED_strip.setAll(mRGBW(0,0,0))
        
        for i in range(20,40):
            self.LED_strip.set(0, i, mRGBW(0,0,0))
        self.LED_strip.set(0, 20 + self.err_num.value, mRGBW(255,255,255))
        self.LED_strip.show()
    
    def any_true(self, obj):
        for v in obj.__dict__.values():
            if v: return True
    

    # -------------------------STATE METHODS-------------------------
    def state_initialize(self):
        self.load_config()
        self.create_estop_button()
        self.create_LEDTape()
        self.create_MQTT_client()
        self.create_Z2M_bulbs()
        self.create_Z2M_plugs()
        if self.any_true(self.cmd_args): return PieShowState.DEBUG
        return PieShowState.START_IDLE

    def state_start_idle(self):
#        if self.estop_button.is_pressed():
#            self.err_num = PieShowErrorState.BUTTON_DEPRESSED_ON_START
#            return PieShowState.ERROR
        self.LED_strip.setAll(mRGBW(0,0,0))
        self.LED_strip.show()
        self.log('Loading maps and settings...')
        self.load_maps()
        self.load_settings()
        self.create_playlist_iterator()
        return PieShowState.UPDATE_IDLE

    def state_update_idle(self):
        if self.estop_button.is_pressed(): return PieShowState.START_RAVE
        if self.settings['idlePattern'] == "RAINBOW": self.display_animated_rainbow()
        sleep(0.025)
        return PieShowState.UPDATE_IDLE

    def state_start_rave(self):
      #  self.ping_sonos()
        self.LED_strip.setAll(mRGBW(0,0,0))
        self.LED_strip.show()
       # self.disable_all_smart_devices()
        sleep(0.75)
        self.load_selected_map()
        self.create_renderer()
        exit()
        self.create_audio_player()
        self.log("Syncing...")
        sleep(2.15)
        self.log("Starting renderer...")
        self.renderer.start()
        return PieShowState.UPDATE_RAVE

    def state_update_rave(self):
        if self.estop_button.is_pressed() == False:
            return PieShowState.END_RAVE
        if self.renderer.update() == False:
            return PieShowState.END_RAVE
        return PieShowState.UPDATE_RAVE

    def state_end_rave(self):
        self.log('Terminate audio process')
        self.audio_player_process.terminate()
        self.log('Set tape black')
        self.LED_strip.setAll(mRGBW(0,0,0))
        self.LED_strip.show()

        if self.playlist_iterator.has_next() and self.estop_button.is_pressed():
            return PieShowState.START_RAVE

        self.log('Restore smart devices')
        self.default_all_smart_devices()
        sleep(1.5)
        return PieShowState.START_IDLE

    def state_error(self):
        #self.log(self.err_num.name)
        self.display_error_animation()
        if self.err_num == PieShowErrorState.BUTTON_DEPRESSED_ON_START and self.estop_button.is_pressed() == False: return PieShowState.START_IDLE
        sleep(0.025)
        return PieShowState.ERROR
        
    def state_debug(self):
        if self.cmd_args.index:
            idx = 0
            ch = 0
            while True:
                self.LED_strip.setAll(mRGBW(0,0,0))
                self.LED_strip.set(ch, idx, mRGBW(100,100,100))
                self.LED_strip.show()
                print("idx=", idx, "ch=", ch)
                _in = input()
                idx += 1
                if (idx >= self.config['devices']['LEDTape']['channels'][ch]['pixels']):
                    idx = 0
                    ch += 1
                ch = ch % 2
        if self.cmd_args.clear:
            self.LED_strip.setAll(mRGBW(0,0,0))
            self.LED_strip.show()
        if self.cmd_args.test:
            while True:
             #   self.LED_strip.setAll(mRGBW(255,0,0))
             #   self.LED_strip.show()
                self.Z2M_bulbs[8].push(True)
                self.Z2M_bulbs[0].push(False)
                sleep(0.125)
            #    self.LED_strip.setAll(mRGBW(0,0,0))
            #    self.LED_strip.show()
                self.Z2M_bulbs[8].push(False)
                self.Z2M_bulbs[0].push(True)
                sleep(0.125)
        exit()


    def periodic(self):
        if self.state != self.previous_state: 
            self.log('Entered')
            self.previous_state = self.state
        self.estop_button.poll()

    # ---------------STATE EXECUTER-------------------
    def main(self):
        while True:
            match self.state:
                case PieShowState.INITIALIZE: self.state = self.state_initialize()
                case PieShowState.START_IDLE:  self.state = self.state_start_idle()
                case PieShowState.UPDATE_IDLE:  self.state = self.state_update_idle()
                case PieShowState.START_RAVE:  self.state = self.state_start_rave()
                case PieShowState.UPDATE_RAVE:  self.state = self.state_update_rave()
                case PieShowState.END_RAVE:  self.state = self.state_end_rave()
                case PieShowState.ERROR:  self.state = self.state_error()
                case PieShowState.DEBUG:  self.state = self.state_debug()
            self.periodic()

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('-c', '--clear', action='store_true', help='clear the display on exit')
    parser.add_argument('-i', '--index', action='store_true', help='')
    parser.add_argument('-r', '--test', action='store_true', help='')
    args = parser.parse_args()
    
    RaveModeMachine(args).main()
