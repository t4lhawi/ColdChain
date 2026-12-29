"""Simulateur pédagogique indépendant. Aucune connexion à Django."""
from pathlib import Path
import numpy as np
import pandas as pd


def generate():
    rng = np.random.default_rng(42)
    n = 30 * 1440
    minute = np.arange(n)
    ambient = 23 + 4 * np.sin(2 * np.pi * minute / 1440) + rng.normal(0, .3, n)
    door = np.convolve(rng.random(n) < .008, np.ones(4), mode="full")[:n] > 0
    power = (minute % 4100 < 550) | (minute % 4100 >= 620)
    t, h, motor = 5., 60., False
    rows = []
    for i in minute:
        motor = bool(power[i] and (t >= 6 or (motor and t > 3.6)))
        rows.append((t, h, ambient[i], int(door[i]), int(motor), int(power[i])))
        t += (.005 + .04 * door[i]) * (ambient[i] - t) - .32 * motor + rng.normal(0, .055)
        h += .08 * (60 - h) + 1.4 * door[i] - .2 * motor + rng.normal(0, .6)
    frame = pd.DataFrame(rows, columns=["Temperature", "Humidity", "Ambient_Temp",
                                        "Door_Status", "Compressor", "Power_Status"])
    frame = frame.round(3)
    frame.insert(0, "Timestamp", pd.date_range("2025-01-01", periods=n, freq="min"))
    return frame


if __name__ == "__main__":
    path = Path(__file__).parent / "data" / "synthetic_cold_chain.csv"
    generate().to_csv(path, index=False)
    print("Simulation uniquement :", path)
