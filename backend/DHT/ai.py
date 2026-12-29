import logging

from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from machine_learning.predict import load, status
from .models import Dht11, Incident, Prediction


def serialize(p):
    return dict(measurement_id=p.measurement_id, timestamp=p.measurement.dt,
                prediction_timestamp=p.created_at, target_timestamp=p.target_at,
                current_temperature=p.current, predicted_temperature=p.predicted,
                prediction_horizon_minutes=p.horizon, model=p.model, version=p.version,
                status=p.status, actual_temperature=p.actual, actual_timestamp=p.actual_at,
                is_anomaly=p.is_anomaly, anomaly_score=p.score, detected_at=p.detected_at,
                mae=p.mae)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def prediction(request):
    row = Dht11.objects.order_by("-pk").first()
    current = row.temp if row else None
    p = row.predictions.order_by("-pk").first() if row else None
    if p and p.target_at > timezone.now():
        result = serialize(p)
    else:
        result = dict(measurement_id=row.pk if row else None, timestamp=row.dt if row else None,
                      current_temperature=current, predicted_temperature=None,
                      prediction_horizon_minutes=None, model=None, status=status(current),
                      is_anomaly=None, anomaly_score=None, detected_at=None, mae=None,
                      prediction_timestamp=None, target_timestamp=None)
    if Incident.objects.filter(en_cours=True).exists():
        result["status"] = "current_incident"
    return Response(result)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def history(request, anomalies=False):
    records = Prediction.objects.select_related("measurement").order_by("-target_at", "-pk")
    if anomalies:
        records = records.filter(is_anomaly=True)
    return Response({"results": [serialize(p) for p in records[:500]]})


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def metrics(request):
    try:
        bundle = load("sensor")
    except Exception:
        logging.getLogger(__name__).exception("Modèle illisible")
        bundle = None
    return Response({"available": bool(bundle), "metadata": bundle["metadata"] if bundle else None})
