export function Toast({ tone = "info", title, message, action }) {
  return (
    <div className={`ui-banner ui-banner--${tone}`} role="status">
      <div className="row-between">
        <div className="stack-sm" style={{ gap: "0.15rem" }}>
          {title && <strong>{title}</strong>}
          {message && <p style={{ margin: 0, fontSize: "0.95rem" }}>{message}</p>}
        </div>
        {action}
      </div>
    </div>
  );
}
