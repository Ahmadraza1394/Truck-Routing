export const LEVELS = ["Low", "Moderate", "High", "Severe", "No Travel"];

export const LEVEL_COLORS = {
  Low: "#2e9e5b",
  Moderate: "#e4b60a",
  High: "#e8730c",
  Severe: "#d92b2b",
  "No Travel": "#7a1fa2",
};

export function intensityColor(v) {
  // v in 0..1 -> green/yellow/orange/red/purple
  if (v >= 0.9) return "#7a1fa2";
  if (v >= 0.65) return "#d92b2b";
  if (v >= 0.4) return "#e8730c";
  if (v >= 0.2) return "#e4b60a";
  return "#2e9e5b";
}

export function formatEta(iso) {
  const d = new Date(iso);
  return d.toLocaleString([], {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function formatDuration(minutes) {
  const h = Math.floor(minutes / 60);
  const m = minutes % 60;
  return h > 0 ? `${h}h ${m}m` : `${m}m`;
}
