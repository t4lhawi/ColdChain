import math
from rest_framework import serializers
from .models import Dht11


class DHT11serialize(serializers.ModelSerializer):
    temp = serializers.FloatField(allow_null=True)
    hum = serializers.FloatField(min_value=0, max_value=100)

    def validate(self, attrs):
        if not all(value is None or math.isfinite(value) for value in attrs.values()):
            raise serializers.ValidationError("Expected finite readings")
        return attrs

    class Meta:
        model = Dht11
        fields = '__all__'