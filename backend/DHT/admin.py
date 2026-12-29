from django.contrib import admin

from .models import Dht11, Incident, Operateur

admin.site.register(Dht11)


@admin.register(Incident)
class IncidentAdmin(admin.ModelAdmin):
    list_display = ("id", "debut", "fin", "en_cours", "temperature_min", "temperature_max",
                    "duree", "ack1", "ack2", "ack3")


@admin.register(Operateur)
class OperateurAdmin(admin.ModelAdmin):
    list_display = ("user", "role", "telephone")
