from django.conf import settings
from django.db import models


class Dht11(models.Model):
    temp = models.FloatField(null=True)
    hum = models.FloatField(null=True)
    dt = models.DateTimeField(auto_now_add=True, null=True)


class Monitor(models.Model):
    last_id = models.BigIntegerField(default=0)
    state = models.CharField(max_length=8, default="NORMAL")
    last_alert_at = models.DateTimeField(null=True)


class Delivery(models.Model):
    channel = models.CharField(max_length=10)
    body = models.TextField()
    attempts = models.PositiveIntegerField(default=0)
    due = models.DateTimeField()


class Incident(models.Model):
    debut = models.DateTimeField()
    fin = models.DateTimeField(null=True, blank=True)
    en_cours = models.BooleanField(default=True)
    temperature_min = models.FloatField()
    temperature_max = models.FloatField()
    ack1 = models.BooleanField(default=False)
    ack2 = models.BooleanField(default=False)
    ack3 = models.BooleanField(default=False)
    message1 = models.TextField(blank=True)
    message2 = models.TextField(blank=True)
    message3 = models.TextField(blank=True)
    duree = models.DurationField(null=True, blank=True)

    def cloturer(self, instant):
        if not self.en_cours:
            return
        self.fin = instant
        self.duree = instant - self.debut
        self.en_cours = False
        self.save(update_fields=["fin", "duree", "en_cours"])


class Operateur(models.Model):
    class Role(models.TextChoices):
        TECH = "TECH", "Technical Fridge Manager"
        MANAGER = "MANAGER", "Fridge Manager"
        CEO = "CEO", "CEO"

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    role = models.CharField(max_length=10, choices=Role.choices, unique=True)
    telephone = models.CharField(max_length=25)
    token_telegram = models.CharField(max_length=200, blank=True)
    chat_id_telegram = models.CharField(max_length=50, blank=True)

    @property
    def role_fr(self):
        return {"TECH": "Responsable technique", "MANAGER": "Responsable du réfrigérateur",
                "CEO": "Direction générale"}[self.role]

    def __str__(self):
        return self.user.username


class Prediction(models.Model):
    measurement = models.ForeignKey(Dht11, related_name="predictions", on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    target_at = models.DateTimeField(db_index=True)
    current = models.FloatField()
    predicted = models.FloatField()
    interval = models.FloatField()  # Minutes, including sub-minute sensor cadences.
    horizon = models.PositiveSmallIntegerField()
    model = models.CharField(max_length=64)
    version = models.CharField(max_length=32)
    status = models.CharField(max_length=24)
    mae = models.FloatField()
    actual = models.FloatField(null=True)
    actual_at = models.DateTimeField(null=True)
    score = models.FloatField(null=True)
    is_anomaly = models.BooleanField(null=True)
    detected_at = models.DateTimeField(null=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["measurement", "version"], name="unique_measurement_model")
        ]
