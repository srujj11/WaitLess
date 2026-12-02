export function SummaryStrip({ summary }) {
  if (!summary) {
    return null;
  }

  const avgDisplay = Number(summary.averageServiceMinutes || 0).toFixed(1);
  const items = [
    { label: "Served today", value: summary.served },
    { label: "Waiting now", value: summary.waiting },
    { label: "Skipped", value: summary.skipped },
    { label: "Cancelled", value: summary.cancelled },
    { label: "Avg service", value: `${avgDisplay}m` },
  ];

  return (
    <section className="summary-strip" aria-label="Today summary">
      {items.map((item) => (
        <div key={item.label} className="stat-box">
          <p className="stat-value">{item.value}</p>
          <p className="stat-label">{item.label}</p>
        </div>
      ))}
    </section>
  );
}
