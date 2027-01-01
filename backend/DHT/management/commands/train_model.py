import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from DHT.models import Dht11


class Command(BaseCommand):
    help = "Comparer les prévisions puis enregistrer le modèle retenu."

    def add_arguments(self, parser):
        parser.add_argument("--source", choices=["tutorial", "sensor"], required=True)
        parser.add_argument("--csv", type=Path)
        parser.add_argument("--anomalies", action="store_true")
        parser.add_argument("--pilot", action="store_true", help="Essai à 10 s dès 32 exemples valides.")

    def handle(self, *args, **options):
        import pandas as pd
        from machine_learning.preprocessing import sensor_frame
        from machine_learning.train import train_model, save

        source = options["source"]
        try:
            if source == "sensor":
                if options["csv"]:
                    raise CommandError("La source sensor utilise uniquement Dht11.")
                raw = sensor_frame(Dht11.objects.order_by("dt").values_list("dt", "temp", "hum"))
                dataset = "Dht11"
            else:
                path = options["csv"] or Path("machine_learning/data/cold_chain.csv")
                raw = pd.read_csv(path)
                dataset = path.name
            bundle = train_model(raw, source, dataset, options["anomalies"], pilot=options["pilot"])
            save(bundle)
        except (ValueError, OSError) as exc:
            raise CommandError(str(exc)) from exc
        self.stdout.write(json.dumps(bundle["metadata"], indent=2))
