import paho.mqtt.publish as publish
import json

class Z2MBulb:
    
    def __init__(self, name, startColumn, friendlyName, mqttClient):
        self.name = name
        self.startColumn = startColumn
        self.friendlyName = friendlyName
        self.mqttClient = mqttClient
    
    def set(self, on, brightness=None, hue=None, sat=None, transition=None):
        payload = {
        }
        if on != None: payload['state'] = "ON" if on else "OFF"
        if brightness != None: payload['brightness'] = brightness
        if hue != None and sat != None: 
            payload['color'] = {'hue': hue, 'saturation': sat}
        if transition != None: payload['transition'] = transition
        print(self.friendlyName)
        topic = "zigbee2mqtt/" + self.friendlyName + "/set"
        self.mqttClient.publish(topic=topic, payload=json.dumps(payload))



