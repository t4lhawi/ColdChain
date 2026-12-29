import { useEffect, useState } from "react";
import { fetchReadings } from "../api/readings";
import { POLL_INTERVAL_MS } from "../config";

export default function useReadings() {
  const [data, setData] = useState(null);
  const [error, setError] = useState(false);
  const [now, setNow] = useState(Date.now);

  useEffect(() => {
    let timer;
    let active = true;

    async function refresh() {
      setNow(Date.now());
      try {
        const result = await fetchReadings();
        if (!active) return;
        setData(result);
        if (result === null) return;
        setError(false);
      } catch {
        if (active) setError(true);
      }
      if (active) timer = setTimeout(refresh, POLL_INTERVAL_MS);
    }

    refresh();
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, []);

  return { data, error, now };
}
