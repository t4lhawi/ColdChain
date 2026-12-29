import React from "react";
import { History } from "lucide-react";
import { fmt, stamp } from "../utils/format";
import { temperatureStatus } from "../utils/temperature";
import { RECENT_COUNT } from "../config";

export default function RecentReadings({ rows, low, high, emptyText }) {
  const status = (temp) => temperatureStatus(temp, low, high);
  return (
    <section className="recent">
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
            {!rows.length && (
              <tr>
                <td className="empty" colSpan={4}>
                  {emptyText}
                </td>
              </tr>
            )}
            {rows.slice(0, RECENT_COUNT).map((r, i) => (
              <tr key={i}>
                <td>{r.dt ? stamp(r.dt) : "—"}</td>
                <td>{fmt(r.temp)} °C</td>
                <td>{fmt(r.hum)} %</td>
                <td>
                  <span
                    className={status(r.temp) === "Normale" ? "ok" : "warn"}
                  >
                    {status(r.temp)}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
