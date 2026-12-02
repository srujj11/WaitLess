export function formatMinutesSince(isoString, nowMs = Date.now()) {
  if (!isoString) return "0m";
  const thenMs = new Date(isoString).getTime();
  if (Number.isNaN(thenMs)) return "0m";
  const diffMins = Math.max(0, Math.floor((nowMs - thenMs) / 60000));
  if (diffMins < 1) return "<1m";
  if (diffMins < 60) return `${diffMins}m`;
  const hours = Math.floor(diffMins / 60);
  const rem = diffMins % 60;
  return rem > 0 ? `${hours}h ${rem}m` : `${hours}h`;
}
