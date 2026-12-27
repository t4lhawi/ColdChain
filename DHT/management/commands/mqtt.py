import json
import os

import paho.mqtt.client as mqtt
from django.core.management.base import BaseCommand
from django.db import close_old_connections

from DHT.serializers import DHT11serialize


def receive(client, topic, message):
    if message.retain or len(message.payload) > 4096:
        return
    try:
        data = json.loads(message.payload)
        reading = DHT11serialize(data=data)
        if reading.is_valid():
            close_old_connections()
            reading.save()
            return
    except (ValueError, RecursionError, OverflowError):
        pass
    print("Rejected invalid MQTT reading")


def connected(client, topic, flags, reason, properties):
    if reason.is_failure:
        print("Connection failed:", reason)
        return
    client.subscribe(topic, qos=1)


class Command(BaseCommand):
    def handle(self, **options):
        topic = os.getenv("MQTT_TOPIC", "coldchain/readings")
        client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, userdata=topic)
        client.username_pw_set("sensor", os.environ["MQTT_PASSWORD"])
        client.on_connect = connected
        client.on_message = receive
        client.connect_async("broker", 1883)
        client.loop_forever(retry_first_connection=True)
