import React, { useEffect, useRef } from "react";
import Chart from "chart.js/auto";
import { fmt, stamp } from "../utils/format";

export default function Trend({ rows, hum, low, high, dark, message }) {
  const ref = useRef();
  const chart = useRef();
  // Le graphique est créé une fois par grandeur, puis mis à jour sur place.
  useEffect(() => {
    const css = getComputedStyle(ref.current);
    const color = css.getPropertyValue(hum ? "--blue" : "--green").trim();
    const band = css.getPropertyValue("--band").trim();
    const muted = css.getPropertyValue("--muted").trim();
    const unit = hum ? " %" : " °C";
    const limit = (label) => ({
      label,
      data: [],
      borderColor: css.getPropertyValue("--boundary").trim(),
      borderDash: [6, 4],
      borderWidth: 1,
      pointRadius: 0,
    });
    chart.current = new Chart(ref.current, {
      type: "line",
      data: {
        labels: [],
        datasets: [
          {
            label: hum ? "Humidité" : "Température",
            data: [],
            borderColor: color,
            fill: true,
            backgroundColor: ({ chart }) => {
              const { ctx, chartArea } = chart;
              if (!chartArea) return "transparent";
              const gradient = ctx.createLinearGradient(
                0,
                chartArea.top,
                0,
                chartArea.bottom,
              );
              gradient.addColorStop(0, color + "28");
              gradient.addColorStop(1, color + "04");
              return gradient;
            },
            pointBackgroundColor: color,
            cubicInterpolationMode: "monotone",
            borderWidth: 3,
            pointBorderColor: css.getPropertyValue("--surface").trim(),
            pointBorderWidth: 2,
          },
          ...(hum
            ? []
            : [
                limit("Seuil bas"),
                { ...limit("Seuil haut"), fill: "-1", backgroundColor: band },
              ]),
        ],
      },
      options: {
        maintainAspectRatio: false,
        animation: false,
        interaction: { intersect: false, mode: "index" },
        plugins: {
          legend: { display: false },
          tooltip: {
            callbacks: {
              label: (c) => `${c.dataset.label} : ${fmt(c.parsed.y)}${unit}`,
            },
          },
        },
        scales: {
          y: {
            grace: "10%",
            border: { display: false },
            grid: { color: css.getPropertyValue("--line").trim() },
            ticks: {
              color: muted,
              maxTicksLimit: 6,
              callback: (v) => v + unit,
            },
          },
          x: {
            grid: { display: false },
            ticks: {
              color: muted,
              maxRotation: 0,
              autoSkipPadding: 24,
              padding: 8,
              maxTicksLimit: 6,
              callback(i) {
                return this.getLabelForValue(i)?.slice(-8);
              },
            },
          },
        },
      },
    });
    return () => chart.current.destroy();
  }, [hum, dark]);
  useEffect(() => {
    const c = chart.current;
    const [main, min, max] = c.data.datasets;
    c.data.labels = rows.length
      ? rows.map((r) => (r.dt ? stamp(r.dt) : "—"))
      : ["", ""];
    c.options.plugins.tooltip.enabled = !message;
    c.options.scales.y.max = message && hum ? 100 : undefined;
    c.options.scales.y.min = message && hum ? 0 : undefined;
    main.data = rows.map((r) => (hum ? r.hum : r.temp));
    main.pointRadius = rows.map((r, i) =>
      rows.length <= 15 ||
      i === rows.length - 1 ||
      (!hum && r.temp != null && (r.temp < low || r.temp > high))
        ? 5
        : 0,
    );
    if (min) {
      const cssWarning = getComputedStyle(ref.current)
        .getPropertyValue("--orange")
        .trim();
      min.data = c.data.labels.map(() => low ?? null);
      max.data = c.data.labels.map(() => high ?? null);
      main.pointBackgroundColor = rows.map((r) =>
        r.temp < low || r.temp > high ? cssWarning : main.borderColor,
      );
    }
    c.update();
  }, [rows, hum, low, high, dark, message]);
  return (
    <div className="plot">
      <canvas
        ref={ref}
        role="img"
        aria-label={hum ? "Courbe d’humidité" : "Courbe de température"}
      />
      {message && (
        <span className="plot-message" role="status">
          {message}
        </span>
      )}
    </div>
  );
}
