import React, { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  Snowflake,
  Thermometer,
  Droplets,
  ShieldCheck,
  TriangleAlert,
  Download,
  Radio,
} from "lucide-react";
import Chart from "chart.js/auto";
import "./style.css";

const stamp = (dt) => new Date(dt).toLocaleString("fr-FR");
const fmt = (n) =>
  n == null ? "—" : n.toLocaleString("fr-FR", { minimumFractionDigits: 1 });
function Trend({ rows, hum }) {
  const ref = useRef();
  useEffect(() => {
    const color = hum ? "#087fa3" : "#4a54df";
    const ctx = ref.current.getContext("2d");
    const gradient = ctx.createLinearGradient(0, 0, 0, 240);
    gradient.addColorStop(0, color + "40");
    gradient.addColorStop(1, color + "02");
    const chart = new Chart(ctx, {
      type: "line",
      data: {
        labels: rows.map((r) => stamp(r.dt)),
        datasets: [
          {
            data: rows.map((r) => (hum ? r.hum : r.temp)),
            label: hum ? "Humidité (%)" : "Température (°C)",
            borderColor: color,
            backgroundColor: gradient,
            fill: true,
            borderWidth: 2.5,
            pointRadius: rows.length > 60 ? 0 : 3,
            pointBackgroundColor: color,
          },
        ],
      },
      options: {
        maintainAspectRatio: false,
        animation: false,
        interaction: { intersect: false, mode: "index" },
        plugins: { legend: { display: false } },
        scales: {
          y: {
            grace: "10%",
            border: { display: false },
            grid: { color: "#edf0f6" },
            ticks: {
              maxTicksLimit: 6,
              callback: (v) => v + (hum ? " %" : " °C"),
            },
          },
          x: {
            grid: { display: false },
            ticks: {
              maxRotation: 0,
              maxTicksLimit: 6,
              callback: (i) => stamp(rows[i].dt).slice(-8),
            },
          },
        },
      },
    });
    return () => chart.destroy();
  }, [rows, hum]);
  return (
    <div className="plot">
      <canvas ref={ref} aria-label="Évolution des mesures" />
    </div>
  );
}
function App() {
  const [data, setData] = useState(null),
    [error, setError] = useState(false);
  const [limit, setLimit] = useState(50);
  const [hum, setHum] = useState(location.pathname === "/graph_hum/");
  useEffect(() => {
    let id,
      active = true;
    async function refresh() {
      try {
        const res = await fetch("/api/readings", {
          signal: AbortSignal.timeout(8000),
          cache: "no-store",
        });
        if (!res.ok) throw Error();
        const result = await res.json();
        setData(result);
        setError(false);
      } catch {
        setError(true);
      }
      if (active) id = setTimeout(refresh, 5000);
    }
    refresh();
    return () => {
      active = false;
      clearTimeout(id);
    };
  }, []);
  const { rows = [], low, high } = data || {};
  const latest = rows[0];
  const status = (t) =>
    t == null
      ? "Indisponible"
      : t < low
        ? "Trop basse"
        : t > high
          ? "Trop élevée"
          : "Normale";
  const ok = status(latest?.temp) === "Normale";
  const Icon = ok ? ShieldCheck : TriangleAlert;
  const series = rows.slice(0, limit).reverse();
  const csv = [
    "Date UTC,Temperature C,Humidite %",
    ...series.map((r) => [r.dt, r.temp, r.hum].join(",")),
  ].join("\n");
  return (
    <>
      <header>
        <nav>
          <strong>
            <Snowflake />
            ColdChain
          </strong>
          <span>
            <Radio size={17} />
            {error ? "Connexion perdue" : data ? "API connectée" : "Connexion…"}
          </span>
        </nav>
      </header>
      <main>
        <div className="bar">
          <div>
            <h1>Tableau de bord</h1>
            Dernière mesure · {latest ? stamp(latest.dt) : "—"}
          </div>
          {latest && (
            <a
              download="coldchain.csv"
              href={"data:text/csv;charset=utf-8," + encodeURIComponent(csv)}
            >
              <Download size={16} />
              Exporter CSV
            </a>
          )}
        </div>
        {error && (
          <p role="alert">
            Actualisation impossible. Les données affichées peuvent être
            anciennes. Nouvelle tentative automatique.
          </p>
        )}
        {!latest ? (
          <section>
            {data
              ? "En attente de la première mesure…"
              : error
                ? "Données indisponibles"
                : "Chargement…"}
          </section>
        ) : (
          <>
            <article>
              <section>
                <span>
                  <Thermometer />
                  Température
                </span>
                <b>{fmt(latest.temp)} °C</b>
              </section>
              <section>
                <span>
                  <Droplets />
                  Humidité relative
                </span>
                <b>{fmt(latest.hum)} %</b>
              </section>
              <section className={ok ? "ok" : "warn"}>
                <span>
                  <Icon />
                  État thermique
                </span>
                <b>{status(latest.temp)}</b>Plage cible · {low} à {high} °C
              </section>
            </article>
            <section>
              <div className="bar">
                <h2>Évolution</h2>
                <div className="filters">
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
                  <select
                    aria-label="Nombre de mesures"
                    value={limit}
                    onChange={(e) => setLimit(Number(e.target.value))}
                  >
                    {[10, 50, 100, 500].map((n) => (
                      <option key={n} value={n}>
                        {n} mesures
                      </option>
                    ))}
                  </select>
                </div>
              </div>
              <Trend rows={series} hum={hum} />
            </section>
            <section>
              <h2>Dernières mesures</h2>
              <div className="scroll">
                <table>
                  <thead>
                    <tr>
                      <th>Date et heure</th>
                      <th>Température</th>
                      <th>Humidité</th>
                      <th>État thermique</th>
                    </tr>
                  </thead>
                  <tbody>
                    {rows.slice(0, 10).map((r, i) => (
                      <tr key={i}>
                        <td>{stamp(r.dt)}</td>
                        <td>{fmt(r.temp)} °C</td>
                        <td>{fmt(r.hum)} %</td>
                        <td
                          className={
                            status(r.temp) === "Normale" ? "ok" : "warn"
                          }
                        >
                          {status(r.temp)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>
          </>
        )}
      </main>
    </>
  );
}
createRoot(document.getElementById("root")).render(<App />);
