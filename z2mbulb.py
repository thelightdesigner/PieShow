import paho.mqtt.publish as publish
import paho.mqtt.subscribe as subscribe
import json
from threading import Lock

class Z2MBulb:
    
    def __init__(self, name, startColumn, friendlyName, defaultStatePayload, mqttClient):
        self.name = name
        self.startColumn = startColumn
        self.friendlyName = friendlyName
        self.mqttClient = mqttClient
        self.defaultStatePayload = defaultStatePayload
    
    def push(self, on, brightness=None, hue=None, sat=None, transition=None):
        payload = {
        }
        if on != None: payload['state'] = "ON" if on else "OFF"
        if brightness != None: payload['brightness'] = brightness
        if hue != None and sat != None: 
            payload['color'] = {'hue': hue, 'saturation': sat}
        if transition != None: payload['transition'] = transition
        print(self.friendlyName)
        self.pushState(payload)
        
        
    def pushState(self, statePayload):
        topic = "zigbee2mqtt/" + self.friendlyName + "/set"
        self.mqttClient.publish(topic=topic, payload=json.dumps(statePayload))
        
        



