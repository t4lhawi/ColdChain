import React, { useEffect, useRef, useState } from "react";
import { BrainCircuit } from "lucide-react";
import Chart from "chart.js/auto";
import { fmt, stamp } from "../utils/format";

const labels = {
  normal: "Température normale",
  preventive_alert: "Alerte préventive : dépassement prévu",
  current_incident: "Incident en cours",
  unavailable: "Prédiction indisponible",
};
const degrees = (n) => n == null ? "—" : fmt(n) + " °C";

function ForecastChart({ series, predictions, dark }) {
  const canvas = useRef(null);
  useEffect(() => {
    const css = getComputedStyle(canvas.current);
    const color = (name) => css.getPropertyValue("--" + name).trim();
    const actual = series.filter(r => r.dt).map(r => ({ x: Date.parse(r.dt), y: r.temp }));
    if (!actual.length) return;
    const ids = new Set(actual.map(r => r.x));
    const future = predictions.filter(p => ids.has(Date.parse(p.timestamp)))
      .map(p => ({ x: Date.parse(p.target_timestamp), y: p.predicted_temperature }))
      .sort((a, b) => a.x - b.x);
    const start = actual[0].x;
    const end = Math.max(actual.at(-1).x, future.at(-1)?.x || 0);
    const line = (label, data, key, borderDash = []) => ({
      label, data, borderColor: color(key), backgroundColor: color(key),
      borderDash, borderWidth: 2, pointRadius: 3, pointHoverRadius: 5,
    });
    const chart = new Chart(canvas.current, {
      type: "line",
      data: { datasets: [
        line("Mesure", actual, "green"),
        ...(future.length ? [line("Prévision", future, "orange", [6, 4])] : []),
        ...[2, 8].map(y => ({
          ...line("Seuil " + y + " °C", [{x: start, y}, {x: end, y}], "boundary", [3, 4]),
          borderWidth: 1, pointRadius: 0,
        })),
      ] },
      options: {
        animation: false, maintainAspectRatio: false,
        interaction: { mode: "nearest", intersect: false },
        plugins: {
          legend: { labels: { color: color("muted"), boxHeight: 2, filter: i => i.datasetIndex < 2 } },
          tooltip: {
            filter: item => !item.dataset.label.startsWith("Seuil"),
            callbacks: {
              title: items => items.length ? stamp(items[0].parsed.x) : "",
              label: item => item.dataset.label + " · " + degrees(item.parsed.y),
            },
          },
        },
        scales: {
          x: { type: "linear", min: start, max: end > start ? end : start + 60000,
            grid: { display: false }, ticks: {
              color: color("muted"), maxTicksLimit: 5, maxRotation: 0,
              callback: value => new Date(value).toLocaleTimeString("fr-FR", {
                hour: "2-digit", minute: "2-digit",
                ...(end - start >= 86400000 ? {day: "2-digit", month: "2-digit"} : {}),
              }),
            } },
          y: { grace: "10%", grid: { color: color("line") },
            ticks: { color: color("muted"), callback: v => v + " °C" } },
        },
      },
    });
    return () => chart.destroy();
  }, [series, predictions, dark]);
  return <div className="plot"><canvas ref={canvas} role="img" aria-label="Températures mesurées et prévues aux heures cibles" /></div>;
}

export default function Intelligence({ series, dark, error }) {
  const [data, setData] = useState(null);
  const latest = series.at(-1);
  useEffect(() => {
    const controller = new AbortController();
    async function refresh() {
      try {
        const [current, history, metrics] = await Promise.all(["prediction", "history", "metrics"].map(async path => {
          const response = await fetch("/api/ai/" + path + "/", {
            signal: controller.signal, cache: "no-store",
          });
          if (!response.ok) throw Error(response.status);
          return response.json();
        }));
        if (!controller.signal.aborted) setData({ current, history: history.results, model: metrics.metadata });
      } catch {
        if (!controller.signal.aborted) setData(null);
      }
    }
    refresh();
    return () => controller.abort();
  }, [series]);
  const valid = !error && data && Date.parse(data.current.timestamp) === Date.parse(latest?.dt);
  const p = valid ? data.current : {};
  const t = latest?.temp;
  const status = t != null && (t < 2 || t > 8) ? "current_incident" : p.status || "unavailable";
  const predicted = p.predicted_temperature;
  const minutes = p.prediction_horizon_minutes;
  const delta = predicted == null ? null : predicted - t;
  const cards = [
    ["Température actuelle", degrees(t)],
    ["Température prédite", degrees(predicted)],
    ["Horizon de prédiction", minutes ? minutes + " min" : "—"],
    ["Variation prévue", (delta > 0 ? "+" : "") + degrees(delta)],
    ["Erreur moyenne (MAE)", p.mae == null ? "—" : p.mae.toLocaleString("fr-FR", {maximumFractionDigits: 3}) + " °C"],
  ];
  return (
    <section className="ai">
      <div className="bar">
        <h2><BrainCircuit />Intelligence Artificielle</h2>
        <span className={"ai-state " + status} role="status" aria-label="État prédictif">{labels[status]}</span>
      </div>
      {status === "preventive_alert" && <p role="alert">
        Alerte préventive : la température risque de {predicted > 8 ? "dépasser 8 °C" : "passer sous 2 °C"} dans {minutes} {minutes === 1 ? "minute" : "minutes"}.
      </p>}
      <div className="ai-grid">
        {cards.map(([name, value]) => <div key={name}>{name}<strong>{value}</strong></div>)}
        <div>Détection d’anomalies
          <strong className={p.is_anomaly ? "unusual" : ""}>{p.is_anomaly == null ? "Indisponible" : p.is_anomaly ? "Anomalie détectée" : "Comportement normal"}</strong>
          {p.detected_at && <small>Score {fmtScore(p.anomaly_score)} · {stamp(p.detected_at)}</small>}
        </div>
      </div>
      <p className="caption">{p.target_timestamp
        ? p.model + " · Cible du " + stamp(p.target_timestamp)
        : data?.model ? data.model.model + " · En attente de trois mesures récentes à la cadence du modèle."
        : "Prédiction indisponible. Un modèle compatible et des mesures régulières sont nécessaires."}</p>
      {data?.model?.pilot && <p className="caption">Modèle pilote · {data.model.examples} exemples. Les résultats restent provisoires.</p>}
      {p.is_anomaly && <p className="caption">Un écart statistique ne confirme pas une panne.</p>}
      {series.length > 0 && <ForecastChart series={series} predictions={data?.history || []} dark={dark} />}
    </section>
  );
}

function fmtScore(score) {
  return score.toLocaleString("fr-FR", { maximumFractionDigits: 4 });
}
