from datetime import timedelta
import logging

from django.db import transaction
from django.utils import timezone

from DHT.models import Dht11, Prediction
from machine_learning.predict import forecast, load, status

logger = logging.getLogger(__name__)


def schedule(measurement):
    # Un échec de l'IA ne doit jamais annuler la mesure ni l'incident.
    transaction.on_commit(lambda: process(measurement), robust=True)


def process(row):
    if row.temp is None or row.dt is None:
        return
    # Associer la première mesure proche de l'échéance sans interpoler.
    from machine_learning.preprocessing import TEN_SECONDS, tolerance
    for interval in (TEN_SECONDS, 1, 20):
        margin = timedelta(seconds=tolerance(interval))
        Prediction.objects.filter(
            interval=interval, actual__isnull=True, target_at__range=(row.dt-margin, row.dt+margin)
        ).update(actual=row.temp, actual_at=row.dt)
    bundle = load("sensor")
    if bundle is None or row.hum is None:
        return

    from machine_learning.preprocessing import prepare, sensor_frame
    from machine_learning.feature_engineering import features, horizon

    rows = Dht11.objects.filter(dt__lte=row.dt, pk__lte=row.pk).order_by("-dt", "-pk")
    recent = list(rows.values_list("dt", "temp", "hum")[:3])
    if len(recent) < 3:
        return
    meta = bundle["metadata"]
    try:
        data, interval = prepare(sensor_frame(recent), "sensor")
        x = features(data, "sensor", interval).tail(1)
        if meta["horizon_minutes"] != horizon(interval):
            return
        value = forecast(bundle, x, interval)
    except ValueError:
        return
    result = dict(current=row.temp, predicted=value, interval=interval, horizon=horizon(interval),
                  target_at=row.dt + timedelta(minutes=horizon(interval)), model=meta["model"],
                  status=status(row.temp, value), mae=meta["metrics"][meta["model"]]["mae"])
    if "detector" in bundle:
        try:
            from machine_learning.anomaly_detection import detect
            score, unusual = detect(bundle["detector"], data)
            result.update(score=score, is_anomaly=unusual, detected_at=timezone.now())
        except Exception:
            logger.exception("Analyse des anomalies indisponible")
    Prediction.objects.get_or_create(measurement=row, version=meta["version"], defaults=result)
