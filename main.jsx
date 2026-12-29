import React, { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  Snowflake,
  Thermometer,
  Droplets,
  ShieldCheck,
  TriangleAlert,
  Download,
  Clock3,
  Moon,
  Sun,
  Activity,
  History,
} from "lucide-react";
import Chart from "chart.js/auto";
import "@fontsource-variable/inter/index.css";
import "./style.css";

const demo = document.getElementById("root").dataset.demo === "true";
function sample() {
  const temps = [
    4.6, 4.9, 5.1, 4.8, 4.7, 4.3, 4.4, 4.2, 4.5, 5, 5.2, 5.6, 5.4, 5.5, 5, 4.8,
    4.4, 4.1, 4.3, 4, 3.9, 4.2, 4.6, 4.7, 4.5, 4.9, 5.4, 5.7, 5.5, 5.1, 5.2,
    4.8, 4.6, 4.2, 4.5, 4.7, 5, 4.8, 4.9, 4.5, 4.3, 4.1, 4.4, 4.8, 5.1, 5.3, 5,
    4.8, 4.5, 4.2,
  ];
  const now = Date.now();
  return {
    low: 2,
    high: 8,
    rows: Array.from({ length: 500 }, (_, i) => ({
      dt: new Date(now - i * 60000).toISOString(),
      temp: temps[49 - (i % 50)],
      hum:
        Math.round(684 + 27 * Math.sin(i * 0.55) + 13 * Math.sin(i * 1.34)) /
        10,
    })),
  };
}

function Spark({ rows, field }) {
  const values = rows
    .slice(0, 24)
    .reverse()
    .map((r) => r[field]);
  if (values.length < 2 || !values.every(Number.isFinite)) return null;
  const min = Math.min(...values),
    span = Math.max(...values) - min;
  const path = values
    .map(
      (v, i) =>
        (i ? "L" : "M") +
        (i * 118) / (values.length - 1) +
        " " +
        (span ? 40 - (34 * (v - min)) / span : 23),
    )
    .join(" ");
  return (
    <svg className="spark" viewBox="-2 0 122 52" aria-hidden="true">
      <defs>
        <linearGradient id={field} x2="0" y2="1">
          <stop stopColor="currentColor" stopOpacity=".22" />
          <stop offset="1" stopColor="currentColor" stopOpacity="0" />
        </linearGradient>
      </defs>
      <path d={path + " L118 52 H0 Z"} fill={"url(#" + field + ")"} />
      <path
        d={path}
        fill="none"
        stroke="currentColor"
        strokeWidth="2.3"
        strokeLinejoin="round"
        strokeLinecap="round"
      />
    </svg>
  );
}

const stamp = (dt) => new Date(dt).toLocaleString("fr-FR");
const fmt = (n) =>
  n == null ? "—" : n.toLocaleString("fr-FR", { minimumFractionDigits: 1 });
function Trend({ rows, hum, dark }) {
  const ref = useRef();
  useEffect(() => {
    const color = hum ? "#0eb6ac" : dark ? "#67aaff" : "#2575f7";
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
            cubicInterpolationMode: "monotone",
            pointRadius: (c) =>
              c.dataIndex === rows.length - 1 ? 5 : rows.length <= 10 ? 3 : 0,
            pointBorderColor: "#fff",
            pointBorderWidth: 2,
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
            border: { display: false, dash: [4, 4] },
            grid: { color: dark ? "#334359" : "#dee5ef" },
            ticks: {
              color: dark ? "#afbed2" : "#64748b",
              padding: 8,
              maxTicksLimit: 6,
              callback: (v) => v + (hum ? " %" : " °C"),
            },
          },
          x: {
            border: { display: false },
            grid: { display: false },
            ticks: {
              color: dark ? "#afbed2" : "#64748b",
              padding: 8,
              maxRotation: 0,
              maxTicksLimit: 6,
              callback: (i) => stamp(rows[i].dt).slice(-8, -3),
            },
          },
        },
      },
    });
    return () => chart.destroy();
  }, [rows, hum, dark]);
  return (
    <div className="plot">
      <canvas ref={ref} aria-label="Évolution des mesures" />
    </div>
  );
}
function App() {
  const [data, setData] = useState(demo ? sample : null),
    [error, setError] = useState(false);
  const [dark, setDark] = useState(false);
  const [limit, setLimit] = useState(50);
  const [hum, setHum] = useState(location.pathname === "/graph_hum/");
  useEffect(() => {
    if (demo) return;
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
    <div className={dark ? "app dark" : "app"}>
      <header>
        <nav>
          <strong>
            <Snowflake size={30} />
            ColdChain
          </strong>
          <span role="status" className={error ? "offline" : ""}>
            {demo
              ? "Mode démo"
              : error
                ? "Connexion perdue"
                : data
                  ? "API connectée"
                  : "Connexion…"}
          </span>
          <button
            aria-label="Mode sombre"
            aria-pressed={dark}
            onClick={() => setDark(!dark)}
          >
            {dark ? <Sun size={19} /> : <Moon size={19} />}
          </button>
        </nav>
      </header>
      <main>
        <div className="bar intro">
          <div>
            <h1>Tableau de bord</h1>
            <span>
              <Clock3 size={15} />
              Dernière mesure · {latest ? stamp(latest.dt) : "—"}
            </span>
          </div>
          {latest && (
            <a
              download={demo ? "coldchain-demo.csv" : "coldchain.csv"}
              href={"data:text/csv;charset=utf-8," + encodeURIComponent(csv)}
            >
              <Download size={17} />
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
                <b>
                  {fmt(latest.temp)} <small>°C</small>
                </b>
                <Spark rows={rows} field="temp" />
              </section>
              <section>
                <span>
                  <Droplets />
                  Humidité relative
                </span>
                <b>
                  {fmt(latest.hum)} <small>%</small>
                </b>
                <Spark rows={rows} field="hum" />
              </section>
              <section className={ok ? "ok" : "warn"}>
                <span>
                  <Icon />
                  État thermique
                </span>
                <b>{status(latest.temp)}</b>
                <div>
                  Plage cible · {low} à {high} °C
                </div>
              </section>
            </article>
            <section>
              <div className="bar">
                <h2>
                  <Activity />
                  Évolution des mesures
                </h2>
                <div className="controls">
                  <div className="filters">
                    {["Température", "Humidité"].map((s, i) => (
                      <button
                        key={s}
                        aria-pressed={hum === !!i}
                        onClick={() => {
                          setHum(!!i);
                          if (!demo)
                            history.replaceState(
                              null,
                              "",
                              i ? "/graph_hum/" : "/graph_temp/",
                            );
                        }}
                      >
                        {i ? <Droplets size={16} /> : <Thermometer size={16} />}
                        {s}
                      </button>
                    ))}
                  </div>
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
              <Trend dark={dark} rows={series} hum={hum} />
            </section>
            <section>
              <h2>
                <History />
                Dernières mesures
              </h2>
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
                          <em>{status(r.temp)}</em>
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
    </div>
  );
}
createRoot(document.getElementById("root")).render(<App />);
