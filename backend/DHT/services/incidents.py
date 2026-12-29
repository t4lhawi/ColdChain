from DHT.models import Incident


def traiter_mesure(mesure):
    t = mesure.temp
    if t is None:
        return

    # Un seul réfrigérateur, avec des mesures reçues successivement.
    incident = Incident.objects.filter(en_cours=True).first()
    if 2 <= t <= 8:
        # La mesure de retour à la normale ne compte pas dans les extrêmes.
        if incident:
            incident.cloturer(mesure.dt)
    elif incident is None:
        Incident.objects.create(debut=mesure.dt, temperature_min=t, temperature_max=t)
    else:
        incident.temperature_min = min(incident.temperature_min, t)
        incident.temperature_max = max(incident.temperature_max, t)
        incident.save(update_fields=["temperature_min", "temperature_max"])
