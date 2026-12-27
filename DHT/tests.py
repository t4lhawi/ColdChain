import json
from unittest.mock import patch
from django.core import mail
from django.test import TestCase, override_settings
from .management.commands.alerts import process, dispatch
from .models import Delivery, Dht11


@override_settings(SENSOR_KEY="test", TEMP_MIN=2, TEMP_MAX=8,
                   EMAIL_TO="test@example.org", TELEGRAM_CHAT_ID="1")
class Alerts(TestCase):
    def test_http(self):
        data = {"temp": 4, "hum": 64}
        self.assertEqual(self.client.post("/api/post", data).status_code, 403)
        for hum, code in [(110, 400), (50, 201)]:
            data["hum"] = hum
            response = self.client.post("/api/post", data, HTTP_X_SENSOR_KEY="test")
            self.assertEqual(response.status_code, code)

    @patch("DHT.management.commands.alerts.urlopen")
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

    @patch("DHT.management.commands.alerts.urlopen", side_effect=TimeoutError)
    def test_retry(self, telegram):
        Dht11.objects.create(temp=9, hum=40)
        process()
        dispatch()
        self.assertEqual(Delivery.objects.get().attempts, 1)
        self.assertEqual(len(mail.outbox), 1)
