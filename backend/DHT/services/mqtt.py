import json
import os

import paho.mqtt.client as mqtt
from django.db import close_old_connections, transaction

from DHT.serializers import DHT11serialize
from .incidents import traiter_mesure
from .forecast import schedule


def receive(client, topic, message):
    if message.retain or len(message.payload) > 4096:
        return
    try:
        data = json.loads(message.payload)
        reading = DHT11serialize(data=data)
        if reading.is_valid():
            close_old_connections()
            with transaction.atomic():
                mesure = reading.save()
                traiter_mesure(mesure)
                schedule(mesure)
            return
    except (ValueError, RecursionError, OverflowError):
        pass
    print("Rejected invalid MQTT reading")


def connected(client, topic, flags, reason, properties):
    if reason.is_failure:
        print("Connection failed:", reason)
        return
    client.subscribe(topic, qos=1)


def listen():
    topic = os.getenv("MQTT_TOPIC", "coldchain/readings")
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, userdata=topic)
    client.on_connect = connected
    client.on_message = receive
    client.connect_async("broker", 1883)
    client.loop_forever(retry_first_connection=True)
