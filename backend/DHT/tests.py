import json
from datetime import timedelta
from django.utils import timezone
from types import SimpleNamespace
from unittest.mock import patch
from django.core.management import call_command
from django.core import mail
from django.test import TestCase, override_settings
from .services.alerts import process, dispatch
from .services.mqtt import receive
from .models import Delivery, Dht11, Monitor


@override_settings(SENSOR_KEY="test", TEMP_MIN=2, TEMP_MAX=8,
                   EMAIL_TO="test@example.org", TELEGRAM_CHAT_ID="1")
class Alerts(TestCase):
    def test_reminders_and_recovery(self):
        start = timezone.now()
        for seconds, temp, count in [(0, 10, 2), (9.8, 11, 2), (10, None, 4),
                                     (11, 1, 6), (21, 1, 8), (22, 5, 10),
                                     (32, 5, 10)]:
            with patch("django.utils.timezone.now", return_value=start + timedelta(seconds=seconds)):
                if temp is not None:
                    Dht11.objects.create(temp=temp, hum=50)
                process()
                process()
                self.assertEqual(Delivery.objects.count(), count)
        for state in ("HIGH", "LOW"):
            reminders = Delivery.objects.filter(body__contains=f"{state} reminder")
            self.assertCountEqual(reminders.values_list("channel", flat=True), ["email", "telegram"])

    def test_existing_high_waits_for_fresh_reading(self):
        Monitor.objects.create(pk=1, state="HIGH")
        with patch("django.utils.timezone.now", return_value=timezone.now() - timedelta(hours=1)):
            Dht11.objects.create(temp=13)
        process()
        self.assertFalse(Delivery.objects.exists())
        Dht11.objects.create(temp=14)
        process()
        self.assertEqual(Delivery.objects.filter(body__contains="HIGH reminder").count(), 2)

    def test_http(self):
        data = {"temp": 4, "hum": 64}
        self.assertEqual(self.client.post("/api/post", data).status_code, 403)
        for hum, code in [(110, 400), (50, 201)]:
            data["hum"] = hum
            response = self.client.post("/api/post", data, HTTP_X_SENSOR_KEY="test")
            self.assertEqual(response.status_code, code)

    @patch("DHT.services.alerts.urlopen")
    def test_transitions(self, telegram):
        telegram.return_value.__enter__.return_value.read.return_value = b'{"ok":true}'
        for temp in [2, 8, 9, 11, 1, 2]:
            Dht11.objects.create(temp=temp, hum=45)
        process()
        process()
        self.assertEqual(Delivery.objects.count(), 6)
        for state in ["HIGH", "LOW", "NORMAL"]:
            dispatch()
            self.assertIn(state, mail.outbox[-1].subject)
            self.assertIn(state, json.loads(telegram.call_args.args[0].data)["text"])
        self.assertFalse(Delivery.objects.exists())

    @patch("DHT.services.alerts.urlopen", side_effect=TimeoutError)
    def test_retry(self, telegram):
        Dht11.objects.create(temp=9, hum=40)
        process()
        dispatch()
        self.assertEqual(Delivery.objects.get().attempts, 1)
        self.assertEqual(len(mail.outbox), 1)


class MQTTTests(TestCase):
    @patch("DHT.services.mqtt.mqtt.Client")
    @patch.dict("os.environ", MQTT_TOPIC="test/readings")
    def test_anonymous_subscription(self, factory):
        call_command("mqtt")
        client = factory.return_value
        client.username_pw_set.assert_not_called()
        client.connect_async.assert_called_once_with("broker", 1883)
        client.on_connect(client, factory.call_args.kwargs["userdata"], None,
                          SimpleNamespace(is_failure=False), None)
        client.subscribe.assert_called_once_with("test/readings", qos=1)

    def test_only_valid_live_readings_are_saved(self):
        payload = b'{"temp": 5, "hum": 70}'
        for body, retained in [(payload, True), (b"invalid", False), (payload, False)]:
            receive(None, None, SimpleNamespace(retain=retained, payload=body))
        reading = Dht11.objects.get()
        self.assertEqual((reading.temp, reading.hum), (5, 70))
