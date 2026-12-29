export function temperatureStatus(t, low, high) {
  return t == null
    ? "Indisponible"
    : t < low
      ? "Trop basse"
      : t > high
        ? "Trop élevée"
        : "Normale";
}
