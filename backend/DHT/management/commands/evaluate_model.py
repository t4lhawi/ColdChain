import json

from django.core.management.base import BaseCommand, CommandError

from DHT.models import Prediction
from machine_learning.predict import load


class Command(BaseCommand):
    help = "Afficher le test réservé et évaluer les prévisions dont la cible est arrivée."

    def add_arguments(self, parser):
        parser.add_argument("--source", choices=["tutorial", "sensor"], required=True)

    def handle(self, *args, **options):
        bundle = load(options["source"])
        if bundle is None:
            raise CommandError("Aucun modèle enregistré pour cette source.")
        report = bundle["metadata"].copy()
        if options["source"] == "sensor":
            from machine_learning.evaluation import evaluate
            rows = list(Prediction.objects.filter(
                version=report["version"], actual__isnull=False
            ).values_list("current", "actual", "predicted"))
            report["matched"] = len(rows)
            report["live"] = evaluate(*zip(*rows)) if rows else None
        self.stdout.write(json.dumps(report, indent=2))
