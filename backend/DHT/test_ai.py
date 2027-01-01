from datetime import timedelta
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase, override_settings
from django.utils import timezone
import numpy as np
import pandas as pd

from machine_learning.feature_engineering import features, supervised, split
from machine_learning.predict import status, forecast
from machine_learning.preprocessing import prepare
from machine_learning.synthetic import generate
from machine_learning.train import train_model, save
from .models import Dht11, Prediction, Incident
from .services.forecast import process


def history(interval=20, n=180):
    return pd.DataFrame({
        "Timestamp": pd.date_range("2025-01-01", periods=n, freq=f"{interval}min", tz="UTC"),
        "Temperature": 5 + np.sin(np.arange(n) / 4),
        "Humidity": 55 + np.cos(np.arange(n) / 2),
    })


class MethodTests(SimpleTestCase):
    def test_fast_sensor_targets(self):
        raw = history(n=60)
        raw["Timestamp"] = pd.date_range("2025-01-01", periods=60, freq="10s", tz="UTC")
        data, cadence = prepare(raw.drop(5), "sensor")
        self.assertEqual(cadence, 10 / 60)
        examples = supervised(data, "sensor", cadence)
        self.assertEqual(examples.iloc[0].target, raw.Temperature[8])
        self.assertNotIn(raw.Timestamp[6], examples.index)
        with self.assertRaises(ValueError):
            train_model(raw, "sensor", "small")
        self.assertTrue(train_model(raw, "sensor", "small", pilot=True)["metadata"]["pilot"])

    def test_alerts(self):
        for current, predicted, expected in [
            (5, 6, "normal"), (7, 8.5, "preventive_alert"), (3, 1.5, "preventive_alert"),
            (9, 6, "current_incident"), (1, 5, "current_incident"), (8, 8, "normal"),
            (5, None, "unavailable"), (9, None, "current_incident"),
        ]:
            self.assertEqual(status(current, predicted), expected)

    def test_tutorial(self):
        df, interval = prepare(generate(), "tutorial")
        train, test = split(supervised(df, "tutorial", interval))
        self.assertEqual(train.iloc[:, :-2].shape, (34521, 9))
        self.assertEqual(test.iloc[:, :-2].shape, (8634, 9))
        self.assertLess(train.target_at.max(), test.index.min())
        self.assertEqual(train.Temp_15min.iloc[0], df.Temperature.iloc[0])
        self.assertEqual(train.target.iloc[0], df.Temperature.iloc[30])

    def test_sensor_time(self):
        for interval, steps in [(1, 15), (20, 1)]:
            df, cadence = prepare(history(interval).iloc[::-1], "sensor")
            self.assertEqual(interval, cadence)
            x = features(df, "sensor", interval)
            self.assertEqual(x.temp_lag1.iloc[2], df.Temperature.iloc[1])
            self.assertEqual(supervised(df, "sensor", interval).target.iloc[0], df.Temperature.iloc[2+steps])
            pd.testing.assert_series_equal(x.iloc[2], features(df.head(3), "sensor", interval).iloc[-1])
            a, b = split(supervised(df, "sensor", interval))
            self.assertLess(a.target_at.max(), b.index.min())
            with self.assertRaises(ValueError):
                forecast({"metadata": {"features": list(x)[::-1]}}, x.tail(1), interval)

    def test_invalid(self):
        for raw in [history(3), history(n=1), pd.concat([history(), history()])]:
            with self.assertRaises(ValueError):
                prepare(raw, "sensor")
        with self.assertRaises(ValueError):
            train_model(history(n=8), "sensor", "tiny")
        raw = history().drop(10)
        raw.loc[20, "Humidity"] = np.nan
        df, interval = prepare(raw, "sensor")
        examples = supervised(df, "sensor", interval)
        for i in [9, 11, 12, 20, 21, 22]:
            self.assertNotIn(raw.loc[i, "Timestamp"], examples.index)


@override_settings(SENSOR_KEY="")
class IntegrationTests(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        ctx = self.settings(ML_DIR=tmp.name)
        ctx.enable()
        self.addCleanup(ctx.disable)
        self.start = timezone.now().replace(microsecond=0)
        self.user = get_user_model().objects.create_user("reader")

    def post(self, minute, temp):
        with patch("django.utils.timezone.now", return_value=self.start + timedelta(minutes=minute)):
            with self.captureOnCommitCallbacks(execute=True):
                response = self.client.post("/api/post", {"temp": temp, "hum": 55}, content_type="application/json")
                self.assertEqual(response.status_code, 201)

    def test_no_model_and_permissions(self):
        self.post(0, 5)
        for name in ["prediction", "metrics", "history", "anomalies"]:
            url = f"/api/ai/{name}/"
            self.assertIn(self.client.get(url).status_code, [401, 403])
            self.client.force_login(self.user)
            self.assertEqual(self.client.get(url).status_code, 200)
            self.client.logout()
        self.client.force_login(self.user)
        self.assertEqual(self.client.get("/api/ai/prediction/").json()["status"], "unavailable")
        self.assertFalse(Prediction.objects.exists())

    def test_failure_after_commit(self):
        with patch("DHT.services.forecast.load", side_effect=RuntimeError("model")):
            with self.assertLogs("django", level="ERROR"):
                self.post(0, 9)
        self.assertEqual(Dht11.objects.count(), 1)
        self.assertTrue(Incident.objects.get().en_cours)
        self.post(20, None)
        self.client.force_login(self.user)
        self.assertEqual(self.client.get("/api/ai/prediction/").json()["status"], "current_incident")
        self.post(40, 5)
        self.assertFalse(Incident.objects.get().en_cours)

    def test_ten_second_inference(self):
        raw = history()
        raw["Timestamp"] = pd.date_range("2025-01-01", periods=len(raw), freq="10s", tz="UTC")
        save(train_model(raw, "sensor", "test", True))
        for second in (0, 10, 20):
            self.post(second / 60, 5)
        p = Prediction.objects.get()
        self.assertEqual(p.interval, 10 / 60)
        self.assertEqual(p.target_at, self.start + timedelta(seconds=80))
        self.assertIsNotNone(p.score)
        self.post(80 / 60, 6)
        p.refresh_from_db()
        self.assertEqual(p.actual, 6)

    def test_inference(self):
        bundle = train_model(history(), "sensor", "test", True)
        save(bundle)
        self.post(0, 5)
        self.post(20, 5)
        self.assertFalse(Prediction.objects.exists())
        self.post(40, 14)
        process(Dht11.objects.latest("pk"))
        p = Prediction.objects.get()
        self.assertEqual(p.status, "current_incident")
        self.assertEqual(p.target_at, self.start + timedelta(minutes=60))
        self.assertIsNotNone(p.score)
        self.assertTrue(p.is_anomaly)
        self.client.force_login(self.user)
        self.assertEqual(len(self.client.get("/api/ai/anomalies/").json()["results"]), 1)
        self.assertTrue(self.client.get("/api/ai/metrics/").json()["available"])
        self.post(60, 6)
        p.refresh_from_db()
        self.assertEqual(p.actual, 6)
        self.assertFalse(Incident.objects.get().en_cours)
        self.post(80, None)
        self.post(100, 5)
        self.post(123, 5)
        self.assertEqual(Prediction.objects.count(), 2)
