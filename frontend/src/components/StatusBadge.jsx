const STATUS_CONFIG = {
  WAITING: { label: "Waiting", icon: "⏳", tone: "info" },
  CALLED: { label: "Called — Go Now", icon: "🔔", tone: "success" },
  SERVING: { label: "Being Served", icon: "🩺", tone: "success" },
  COMPLETED: { label: "Completed", icon: "✓", tone: "neutral" },
  SKIPPED: { label: "Skipped", icon: "⚠", tone: "warn" },
  CANCELLED: { label: "Cancelled", icon: "✕", tone: "danger" },
  OPEN: { label: "Open", icon: "●", tone: "success" },
  PAUSED: { label: "Paused", icon: "❚❚", tone: "warn" },
  CLOSED: { label: "Closed", icon: "■", tone: "danger" },
};

export function StatusBadge({ status }) {
  const cfg = STATUS_CONFIG[status] || {
    label: status || "Unknown",
    icon: "•",
    tone: "neutral",
  };
  return (
    <span className={`ui-badge ui-badge--${cfg.tone}`}>
      <span aria-hidden="true">{cfg.icon}</span>
      <span>{cfg.label}</span>
    </span>
  );
}
