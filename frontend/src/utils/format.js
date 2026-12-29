export const stamp = (dt) => new Date(dt).toLocaleString("fr-FR");
export const fmt = (n) =>
  n == null ? "—" : n.toLocaleString("fr-FR", { minimumFractionDigits: 1 });
export const ago = (ms) => {
  const m = Math.floor(ms / 60000);
  if (m < 1) return "à l’instant";
  if (m < 60) return `il y a ${m} min`;
  const h = Math.floor(m / 60);
  return h < 24 ? `il y a ${h} h` : `il y a ${Math.floor(h / 24)} j`;
};
