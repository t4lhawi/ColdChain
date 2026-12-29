from django.db import models


class Dht11(models.Model):
    temp = models.FloatField(null=True)
    hum = models.FloatField(null=True)
    dt = models.DateTimeField(auto_now_add=True, null=True)

class Monitor(models.Model):
    last_id = models.BigIntegerField(default=0)
    state = models.CharField(max_length=8, default="NORMAL")


class Delivery(models.Model):
    channel = models.CharField(max_length=10)
    body = models.TextField()
    attempts = models.PositiveIntegerField(default=0)
    due = models.DateTimeField()
