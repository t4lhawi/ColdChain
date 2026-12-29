import numpy as np
import pandas as pd

from .preprocessing import BASE, TUTORIAL, tolerance


def horizon(interval):
    return 15 if interval == 1 else 20


def features(df, source, interval):
    t = df.Temperature
    if source == "tutorial":
        x = df[TUTORIAL].copy()
        for k in (5, 10, 15):
            x[f"Temp_{k}min"] = t.shift(k)
        return x

    # Trois observations consécutives, incluant t. Aucun remplissage des trous.
    x = df[BASE].copy()
    for k in (1, 2):
        x[f"temp_lag{k}"] = t.shift(k)
        x[f"hum_lag{k}"] = df.Humidity.shift(k)
    x["mean"] = t.rolling(3).mean()
    x["std"] = t.rolling(3).std()
    x["delta"] = t.diff()
    elapsed = df.index.to_series().diff(2).dt.total_seconds() / 60
    x["trend_per_minute"] = t.diff(2) / elapsed
    gaps = df.index.to_series().diff().dt.total_seconds()
    regular = (gaps - interval * 60).abs() <= tolerance(interval)
    return x.where(regular & regular.shift(1, fill_value=False), np.nan)


def supervised(df, source, interval):
    x = features(df, source, interval)
    steps = horizon(interval) // interval
    times = df.index.to_series()
    future = times.shift(-steps)
    # Vérifier aussi le temps écoulé jusqu'à la cible, même avec une horloge variable.
    valid = ((future - times).dt.total_seconds() - horizon(interval) * 60).abs() <= tolerance(interval)
    if source == "sensor":
        gaps = (times.diff().dt.total_seconds() - interval * 60).abs()
        valid &= gaps.rolling(steps).max().shift(-steps) <= tolerance(interval)
    examples = x.assign(target=df.Temperature.shift(-steps), target_at=future)
    return examples.loc[valid].dropna()


def split(examples):
    if len(examples) < 10:
        raise ValueError("Historique régulier insuffisant.")
    test = examples.iloc[int(.8 * len(examples)):]
    train = examples.loc[examples.target_at < test.index[0]]
    if len(train) < 10:
        raise ValueError("Historique insuffisant après exclusion des cibles futures.")
    return train, test
