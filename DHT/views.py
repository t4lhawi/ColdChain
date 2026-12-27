
# views.py
from django.shortcuts import render
from django.http import JsonResponse
from .models import Dht11

def dashboard(request):
    # Rend juste la page; les données sont chargées via JS
    return render(request, "dashboard.html")

def latest_json(request):
    # Fournit la dernière mesure en JSON (sans passer par api.py)
    last = Dht11.objects.order_by('-dt').values('temp', 'hum', 'dt').first()
    if not last:
        return JsonResponse({"detail": "no data"}, status=404)
    return JsonResponse({
        "temperature": last["temp"],
        "humidity":    last["hum"],
        "timestamp":   last["dt"].isoformat()
    })


def readings(request):
    from django.conf import settings
    rows = Dht11.objects.order_by("-pk").values("temp", "hum", "dt")[:500]
    return JsonResponse({"rows": list(rows), "low": settings.TEMP_MIN, "high": settings.TEMP_MAX})
