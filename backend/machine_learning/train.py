from datetime import datetime, timezone
from uuid import uuid4

import joblib
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression

from .evaluation import evaluate
from .feature_engineering import horizon, split, supervised
from .predict import path_for
from .preprocessing import prepare, TEN_SECONDS


def compare(train, test, columns):
    models = {
        "Persistence": None,
        "LinearRegression": LinearRegression(),
        "RandomForestRegressor": RandomForestRegressor(
            n_estimators=30, max_depth=12, random_state=42, n_jobs=-1),
    }
    scores = {}
    for name, model in models.items():
        if model is None:
            predicted = test.Temperature
        else:
            model.fit(train[columns], train.target)
            predicted = model.predict(test[columns])
        scores[name] = evaluate(test.Temperature, test.target, predicted)
    return models, scores


def train_model(raw, source, dataset, anomalies=False, pilot=False):
    data, interval = prepare(raw, source)
    if source == 'sensor' and data.Temperature.nunique() < 2:
        raise ValueError('Historique sans variation de température.')
    examples = supervised(data, source, interval)
    if pilot and (source != "sensor" or interval != TEN_SECONDS):
        raise ValueError("Le mode pilote exige des mesures à 10 secondes.")
    minimum = 32 if pilot else 100
    if len(examples) < minimum:
        raise ValueError(f"{len(examples)} exemples valides. Minimum requis : {minimum}.")
    columns = list(examples.columns[:-2])
    train, test = split(examples)
    inner, validation = split(train)
    _, scores = compare(inner, validation, columns)
    # Figer le choix avant de mesurer les performances sur les dernières dates.
    winner = min(scores, key=lambda key: scores[key]["mae"])
    models, metrics = compare(train, test, columns)
    meta = dict(source=source, dataset=dataset, model=winner, version=uuid4().hex,
                trained_at=datetime.now(timezone.utc).isoformat(), features=columns,
                interval_minutes=interval, horizon_minutes=horizon(interval),
                training_shape=[len(train), len(columns)], test_shape=[len(test), len(columns)],
                test_start=test.index[0].isoformat(), validation=scores, metrics=metrics,
                rows=len(data), examples=len(examples), pilot=len(examples) < 100,
                missing=int(data.isna().sum().sum()))
    bundle = {"metadata": meta, "model": models[winner]}
    if anomalies:
        from .anomaly_detection import fit_detector
        bundle["detector"], meta["scenarios"] = fit_detector(data, train.index, test.index)
    return bundle


def save(bundle):
    meta = bundle["metadata"]
    path = path_for(meta["source"])
    path.parent.mkdir(exist_ok=True, parents=True)
    # Les processus web et MQTT ne lisent qu'un fichier complètement écrit.
    tmp = path.with_suffix("." + meta["version"] + ".tmp")
    joblib.dump(bundle, tmp, compress=3)
    tmp.replace(path)
