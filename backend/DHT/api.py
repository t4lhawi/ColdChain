from .models import Dht11
from .serializers import DHT11serialize
from rest_framework.decorators import api_view, permission_classes
from rest_framework import generics
from rest_framework.response import Response
from django.conf import settings
from django.utils.crypto import constant_time_compare
from rest_framework.permissions import BasePermission, IsAuthenticated
from django.db import transaction
from .services import traiter_mesure
from .services.forecast import schedule


class SensorPermission(BasePermission):
    def has_permission(self, request, view):
        # Sans clé, seul le capteur simulé sur le serveur local est autorisé.
        if not settings.SENSOR_KEY:
            return request.META.get("REMOTE_ADDR") in ("127.0.0.1", "::1")
        return constant_time_compare(
            request.headers.get("X-Sensor-Key", ""), settings.SENSOR_KEY
        )


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def Dlist(request):
    all_data = Dht11.objects.all()
    data = DHT11serialize(all_data, many=True).data
    return Response({'data': data})


class Dhtviews(generics.CreateAPIView):
    permission_classes = [SensorPermission]

    queryset = Dht11.objects.all()
    serializer_class = DHT11serialize

    @transaction.atomic
    def perform_create(self, serializer):
        mesure = serializer.save()
        traiter_mesure(mesure)
        schedule(mesure)
