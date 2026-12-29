import React from "react";
import { CircleCheck, TriangleAlert, Radio } from "lucide-react";
import { temperatureStatus } from "../utils/temperature";

export default function ThermalStatus({ latest, low, high, stale, error }) {
  const state = temperatureStatus(latest?.temp, low, high);
  const normal = state === "Normale";
  const safe = normal && !stale && !error;
  const Icon = !latest ? Radio : safe ? CircleCheck : TriangleAlert;
  const label = !latest
    ? error
      ? "Indisponible"
      : "En attente"
    : normal && !safe
      ? "À vérifier"
      : "Température " + state.toLowerCase();
  return (
    <div className="thermal">
      <span className={!latest ? "pending" : safe ? "ok" : "warn"}>
        <Icon />
        {label}
      </span>
      {Number.isFinite(low) && Number.isFinite(high) && (
        <span>
          Plage cible de {low} à {high} °C
        </span>
      )}
    </div>
  );
}
