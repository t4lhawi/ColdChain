
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.views.decorators.http import require_POST
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404, redirect, render
from django.http import JsonResponse
from .models import Dht11, Incident, Operateur


@login_required
def dashboard(request):
    # Rend juste la page; les données sont chargées via JS
    return render(request, "dashboard.html")


@login_required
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


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def readings(request):
    from django.conf import settings
    rows = Dht11.objects.order_by("-pk").values("temp", "hum", "dt")[:500]
    return JsonResponse({"rows": list(rows), "low": settings.TEMP_MIN, "high": settings.TEMP_MAX})


ACK_ROLES = {"TECH": 1, "MANAGER": 2, "CEO": 3}


def profil_requis(user):
    profil = Operateur.objects.filter(user=user).first()
    if not profil or profil.role not in ACK_ROLES:
        raise PermissionDenied
    return profil


@login_required
def incidents(request):
    profil = profil_requis(request.user)
    historique = Incident.objects.order_by("-debut", "-pk")
    ouverts = historique.filter(en_cours=True).count()
    fermes = historique.filter(en_cours=False).count()
    for incident in historique:
        incident.acquitte = getattr(incident, f"ack{ACK_ROLES[profil.role]}")
    return render(request, "incidents.html", {
        "incidents": historique, "profil": profil, "ouverts": ouverts, "fermes": fermes,
    })


@login_required
@require_POST
def acquitter(request, pk):
    profil = profil_requis(request.user)
    incident = get_object_or_404(Incident, pk=pk)
    # Seul le profil en base détermine les deux colonnes modifiables.
    n = ACK_ROLES[profil.role]
    ack = f"ack{n}"
    changements = {ack: True, f"message{n}": request.POST.get("message", "")}
    if not Incident.objects.filter(pk=incident.pk, **{ack: False}).update(**changements):
        raise PermissionDenied
    return redirect("incidents")
