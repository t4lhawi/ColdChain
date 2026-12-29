import React from "react";
import { Clock3, Download } from "lucide-react";
import { ago, stamp } from "../utils/format";
export default function DashboardIntro({ latest, age, series }) {
  const csv = [
    "Date UTC,Temperature C,Humidite %",
    ...series.map((r) => [r.dt, r.temp, r.hum].join(",")),
  ].join("\n");

  return (
    <div className="intro">
      <div>
        <h1>Tableau de bord</h1>
        <div className="caption">
          <Clock3 />
          {latest?.dt
            ? "Dernière mesure le " + stamp(latest.dt) + " (" + ago(age) + ")"
            : "Suivi de la chaîne du froid"}
        </div>
      </div>
      <a
        download="coldchain.csv"
        aria-disabled={!latest}
        href={
          latest
            ? "data:text/csv;charset=utf-8," + encodeURIComponent(csv)
            : undefined
        }
      >
        <Download />
        Exporter CSV
      </a>
    </div>
  );
}
