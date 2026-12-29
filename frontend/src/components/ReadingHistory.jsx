import React, { useState } from "react";
import { Activity, Minus } from "lucide-react";
import { fmt } from "../utils/format";
import { HISTORY_LIMITS } from "../config";
import Trend from "./Trend";

export default function ReadingHistory({
  series,
  low,
  high,
  dark,
  limit,
  setLimit,
  emptyText,
}) {
  const [hum, setHum] = useState(location.pathname === "/graph_hum/");
  const thresholds = Number.isFinite(low) && Number.isFinite(high);
  const values = series
    .map((r) => (hum ? r.hum : r.temp))
    .filter(Number.isFinite);
  const average = values.length
    ? Math.round((values.reduce((a, b) => a + b, 0) / values.length) * 10) / 10
    : null;
  const outside = values.filter((t) => t < low || t > high).length;
  const unit = hum ? " %" : " °C";

  return (
    <section className="history">
      <div className="bar">
        <h2>
          <Activity />
          Évolution des mesures
        </h2>
        <div className="filters">
          <div className="switch">
            {["Température", "Humidité"].map((s, i) => (
              <button
                key={s}
                aria-pressed={hum === !!i}
                onClick={() => {
                  setHum(!!i);
                  history.replaceState(
                    null,
                    "",
                    i ? "/graph_hum/" : "/graph_temp/",
                  );
                }}
              >
                {s}
              </button>
            ))}
          </div>
          <select
            aria-label="Nombre de mesures"
            value={limit}
            onChange={(e) => setLimit(Number(e.target.value))}
          >
            {HISTORY_LIMITS.map((n) => (
              <option key={n} value={n}>
                {n} mesures
              </option>
            ))}
          </select>
        </div>
      </div>
      <div className={"legend " + (hum ? "hum" : "temp")}>
        <Minus />
        {hum ? "Humidité" : "Température"}
        {!hum && thresholds && (
          <>
            <i />
            Plage cible ({low} à {high} °C)
          </>
        )}
      </div>
      <div className="chart-body">
        <Trend
          rows={series}
          hum={hum}
          low={low}
          high={high}
          dark={dark}
          message={
            !series.length
              ? emptyText
              : !values.length
                ? "Aucune valeur disponible"
                : null
          }
        />
        <dl>
          <div>
            <dt>Minimum</dt>
            <dd>
              {fmt(values.length ? Math.min(...values) : null)}
              {unit}
            </dd>
          </div>
          <div>
            <dt>Moyenne</dt>
            <dd>
              {fmt(average)}
              {unit}
            </dd>
          </div>
          <div>
            <dt>Maximum</dt>
            <dd>
              {fmt(values.length ? Math.max(...values) : null)}
              {unit}
            </dd>
          </div>
          {!hum && (
            <div className={!values.length ? "" : outside ? "warn" : "ok"}>
              <dt>Hors plage</dt>
              <dd>{values.length ? `${outside} sur ${values.length}` : "—"}</dd>
            </div>
          )}
        </dl>
      </div>
    </section>
  );
}
