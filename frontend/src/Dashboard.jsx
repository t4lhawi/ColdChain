import Alpine from "./components/Alpine";
import React, { useEffect, useState } from "react";
import { Thermometer, Droplets } from "lucide-react";
import Header from "./components/Header";
import DashboardIntro from "./components/DashboardIntro";
import Metric from "./components/Metric";
import ThermalStatus from "./components/ThermalStatus";
import ReadingHistory from "./components/ReadingHistory";
import Intelligence from "./components/Intelligence";
import RecentReadings from "./components/RecentReadings";
import useReadings from "./hooks/useReadings";
import { DEFAULT_LIMIT, STALE_AFTER_MS } from "./config";

export default function Dashboard() {
  const { data, error, now } = useReadings();
  const [limit, setLimit] = useState(DEFAULT_LIMIT);
  const [dark, setDark] = useState(
    () => localStorage.getItem("theme") === "dark",
  );
  useEffect(() => {
    document.body.classList.toggle("dark", dark);
  }, [dark]);

  const { rows = [], low, high } = data || {};
  const latest = rows[0];
  const age = latest?.dt ? now - Date.parse(latest.dt) : Infinity;
  const stale = age > STALE_AFTER_MS;
  const emptyText = error
    ? "Données indisponibles"
    : data
      ? "En attente de la première mesure"
      : "Chargement des mesures…";
  const series = rows.slice(0, limit).reverse();

  return (
    <div className={dark ? "app dark" : "app"}>
      <Header dark={dark} setDark={setDark} error={error} data={data} />
      <main>
        <DashboardIntro latest={latest} age={age} series={series} />
        {error && (
          <p role="alert">
            Connexion perdue. Les mesures peuvent être anciennes. Nouvelle
            tentative automatique.
          </p>
        )}
        {latest && stale && (
          <p role="alert">
            Mesure ancienne. Vérifiez le capteur et sa connexion.
          </p>
        )}
        <article>
          <Alpine />
          <Metric
            title="Température"
            icon={Thermometer}
            value={latest?.temp}
            unit="°C"
          />
          <Metric
            title="Humidité relative"
            icon={Droplets}
            value={latest?.hum}
            unit="%"
          />
          <ThermalStatus
            latest={latest}
            low={low}
            high={high}
            stale={stale}
            error={error}
          />
        </article>
        <ReadingHistory
          series={series}
          low={low}
          high={high}
          dark={dark}
          limit={limit}
          setLimit={setLimit}
          emptyText={emptyText}
        />
        <Intelligence series={series} dark={dark} error={error} />
        <RecentReadings
          rows={rows}
          low={low}
          high={high}
          emptyText={emptyText}
        />
      </main>
    </div>
  );
}
