import { REQUEST_TIMEOUT_MS } from "../config";

export async function fetchReadings() {
  const response = await fetch("/api/readings", {
    signal: AbortSignal.timeout(REQUEST_TIMEOUT_MS),
    cache: "no-store",
  });
  if (!response.ok) throw new Error("Readings API returned " + response.status);
  return response.json();
}
