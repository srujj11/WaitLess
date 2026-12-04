export function formatHourLabel(hour) {
  return `${String(hour).padStart(2, "0")}:00`;
}

export function formatShortDate(isoDate) {
  if (!isoDate || isoDate.length < 10) return isoDate || "";
  return isoDate.slice(5); // MM-DD
}

export function mapHourlyChartData(analytics) {
  const hourly = analytics?.hourly || [];
  const peakSet = new Set(analytics?.peakHours || []);
  const activeHours = hourly.filter((h) => h.count > 0).map((h) => h.hour);
  const startHour =
    activeHours.length > 0 ? Math.min(8, ...activeHours) : 8;
  const endHour =
    activeHours.length > 0 ? Math.max(18, ...activeHours) : 18;

  return hourly
    .filter((b) => b.hour >= startHour && b.hour <= endHour)
    .map((b) => ({
      hour: b.hour,
      label: formatHourLabel(b.hour),
      count: b.count,
      isPeak: peakSet.has(b.hour),
    }));
}

export function mapDailyWaitData(analytics) {
  return (analytics?.daily || []).map((day) => ({
    queueDate: day.queueDate,
    shortDate: formatShortDate(day.queueDate),
    avgWaitMinutes: day.waitStats?.avgMinutes ?? 0,
    p90WaitMinutes: day.waitStats?.p90Minutes ?? 0,
  }));
}

export function mapDailyOutcomesData(analytics) {
  return (analytics?.daily || []).map((day) => ({
    queueDate: day.queueDate,
    shortDate: formatShortDate(day.queueDate),
    served: day.served ?? 0,
    skipped: day.skipped ?? 0,
    cancelled: day.cancelled ?? 0,
  }));
}

function csvCell(value) {
  const text = value === null || value === undefined ? "" : String(value);
  if (/[",\n\r]/.test(text)) {
    return `"${text.replace(/"/g, '""')}"`;
  }
  return text;
}

export function tokensToCsv(tokens = []) {
  const headers = [
    "Display Code",
    "Date",
    "Status",
    "Priority",
    "Created At",
    "Called At",
    "Started At",
    "Completed At",
    "Wait (min)",
    "Service (min)",
  ];
  const rows = tokens.map((tok) =>
    [
      tok.displayCode,
      tok.queueDate,
      tok.status,
      tok.isPriority ? "Yes" : "No",
      tok.createdAt || "",
      tok.calledAt || "",
      tok.startedAt || "",
      tok.completedAt || "",
      tok.waitMinutes ?? "",
      tok.serviceMinutes ?? "",
    ]
      .map(csvCell)
      .join(",")
  );
  return [headers.join(","), ...rows].join("\n");
}

export function downloadAnalyticsCsv(queueId, days, tokens) {
  const csv = tokensToCsv(tokens);
  const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = `${queueId}-analytics-${days}d.csv`;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
}
