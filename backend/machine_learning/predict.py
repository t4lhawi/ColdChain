from functools import lru_cache
from pathlib import Path
import math

from django.conf import settings


def status(current, predicted=None):
    if current is not None and not 2 <= current <= 8:
        return "current_incident"
    if current is None or predicted is None:
        return "unavailable"
    return "normal" if 2 <= predicted <= 8 else "preventive_alert"


def path_for(source):
    return Path(settings.ML_DIR) / (source + ".joblib")


@lru_cache(maxsize=2)
def _load(path, modified):
    import joblib
    return joblib.load(path)


def load(source):
    path = path_for(source)
    if not path.is_file():
        return None
    bundle = _load(path, path.stat().st_mtime_ns)
    if bundle["metadata"]["source"] != source:
        raise ValueError("Modèle incompatible avec la source.")
    return bundle


def forecast(bundle, x, interval):
    meta = bundle["metadata"]
    if list(x) != meta["features"] or interval != meta["interval_minutes"] or x.isna().any().any():
        raise ValueError("Entrées incompatibles.")
    model = bundle["model"]
    value = float(x.Temperature.iloc[0] if model is None else model.predict(x)[0])
    if not math.isfinite(value):
        raise ValueError("Prédiction non finie.")
    return value
