import paho.mqtt.publish as publish
import json

class Z2MPlug:
    
    def __init__(self, name, startColumn, friendlyName, mqttClient):
        self.name = name
        self.startColumn = startColumn
        self.friendlyName = friendlyName
        self.mqttClient = mqttClient
    
    def set(self, on):
        payload = {
            "state": "ON" if on else "OFF"
        }
        topic = "zigbee2mqtt/" + self.friendlyName + "/set"
        self.mqttClient.publish(topic=topic, payload=json.dumps(payload))



