import paho.mqtt.publish as publish


class Z2MBulb:
    
    def __init__(self, name, startColumn, friendlyName):
        this.name = name
        this.startColumn = startColumn
        this.friendlyName = friendlyName
        this.state = {}
    
    def set(on, brightness, hue, sat, transition):
        state = {
            state: "ON" if on else "OFF",
            brightness: brightness,
            color: { hue: hue, sat: sat },
            transition: transition
        }
        publish.single(topic="zigbee2mqtt/" + friendlyName + "/set", payload=JSON.stringify(state))



