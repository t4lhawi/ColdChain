"""Le score positif indique une observation atypique, sans diagnostic de panne."""
from sklearn.ensemble import IsolationForest

from .preprocessing import BASE


def inputs(data):
    x = data[BASE].copy()
    x["dt"] = data.Temperature.diff()
    x["dh"] = data.Humidity.diff()
    x["mean"] = data.Temperature.rolling(3).mean()
    x["std"] = data.Temperature.rolling(3).std()
    return x


def detect(detector, data):
    score = -float(detector.decision_function(inputs(data).tail(1))[0])
    return score, score > 0


def fit_detector(data, training, test):
    detector = IsolationForest(n_estimators=100, contamination=.02, random_state=42)
    detector.fit(inputs(data).loc[training])
    # Modifier uniquement la dernière observation d'une fenêtre de test.
    end = data.index.get_loc(test[0])
    window = data.iloc[end-2:end+1]
    scenarios = {}
    for name, dt, dh in [("control", 0, 0), ("rise", 10, 0), ("fall", -10, 0),
                         ("humidity", 0, 30), ("combined", 6, -25)]:
        sample = window.copy()
        sample.loc[test[0], "Temperature"] += dt
        sample.loc[test[0], "Humidity"] = max(0, min(100, sample.Humidity.iloc[-1] + dh))
        score, flag = detect(detector, sample)
        scenarios[name] = {"score": score, "flag": flag}
    return detector, scenarios
