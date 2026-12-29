import numpy as np
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score


def evaluate(current, actual, predicted):
    current, actual, predicted = map(np.asarray, (current, actual, predicted))
    eligible = (current >= 2) & (current <= 8)
    risk = eligible & ((actual < 2) | (actual > 8))
    alert = eligible & ((predicted < 2) | (predicted > 8))
    hits = int((risk & alert).sum())
    return {
        "mae": float(mean_absolute_error(actual, predicted)),
        "rmse": float(np.sqrt(mean_squared_error(actual, predicted))),
        "r2": float(r2_score(actual, predicted)) if np.ptp(actual) else None,
        "precision": hits / int(alert.sum()) if alert.any() else None,
        "recall": hits / int(risk.sum()) if risk.any() else None,
        "false_alarms": int((alert & ~risk).sum()),
        "events": int(risk.sum()), "eligible": int(eligible.sum()),
    }
