from .models import Dht11
from .serializers import DHT11serialize
from rest_framework.decorators import api_view
from rest_framework import status, generics
from rest_framework.response import Response
from django.conf import settings
from django.utils.crypto import constant_time_compare
from rest_framework.permissions import BasePermission


class SensorPermission(BasePermission):
    def has_permission(self, request, view):
        return bool(settings.SENSOR_KEY) and constant_time_compare(
            request.headers.get("X-Sensor-Key", ""), settings.SENSOR_KEY
        )


@api_view(['GET'])
def Dlist(request):
    all_data = Dht11.objects.all()
    data = DHT11serialize(all_data, many=True).data
    return Response({'data': data})

class Dhtviews(generics.CreateAPIView):
    permission_classes = [SensorPermission]

    queryset = Dht11.objects.all()
    serializer_class = DHT11serialize