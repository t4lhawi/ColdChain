import numpy as np
import pandas as pd

BASE = ["Temperature", "Humidity"]
TEN_SECONDS = 10 / 60  # Cadences exprimées en minutes.
FLAGS = ["Door_Status", "Compressor", "Power_Status"]
TUTORIAL = BASE + ["Ambient_Temp"] + FLAGS


def prepare(raw, source):
    columns = TUTORIAL if source == "tutorial" else BASE
    if not set(["Timestamp", *columns]).issubset(raw):
        raise ValueError("Colonnes requises : Timestamp, " + ", ".join(columns))
    data = raw[["Timestamp", *columns]].copy()
    data["Timestamp"] = pd.to_datetime(data.Timestamp, utc=True, errors="coerce")
    data[columns] = data[columns].apply(pd.to_numeric, errors="coerce")
    data.replace([np.inf, -np.inf], np.nan, inplace=True)
    data.sort_values("Timestamp", inplace=True)
    data.set_index("Timestamp", inplace=True)
    if data.index.hasnans or data.index.has_duplicates:
        raise ValueError("Horodatages manquants, invalides ou dupliqués.")
    if not data.Humidity.dropna().between(0, 100).all():
        raise ValueError("Humidité hors de 0–100 %.")
    seconds = data.index.to_series().diff().dropna().dt.total_seconds()
    if source == "tutorial":
        if len(data) != 43200 or data.isna().any().any() or not seconds.eq(60).all():
            raise ValueError("Le tutoriel exige 43 200 lignes complètes espacées de 60 secondes.")
        if not data[FLAGS].isin([0, 1]).all().all():
            raise ValueError("Les états doivent valoir 0 ou 1.")
        return data, 1

    # Estimer la cadence récente sans transformer les trous en observations.
    recent = seconds.tail(60)
    for interval in (TEN_SECONDS, 1, 20):
        if len(recent) and (abs(recent - interval * 60) <= tolerance(interval)).mean() >= .8:
            return data, interval
    raise ValueError("Cadence irrégulière ou historique insuffisant (10 s, 1 ou 20 min).")


def tolerance(interval):
    if interval == TEN_SECONDS:
        return 2
    return 5 if interval == 1 else 60


def sensor_frame(rows):
    return pd.DataFrame.from_records(rows, columns=["Timestamp", *BASE])
