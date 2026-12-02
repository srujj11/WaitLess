export function Toast({ tone = "info", title, message, action }) {
  return (
    <div className={`ui-banner ui-banner--${tone}`} role="status">
      {title && <strong>{title}</strong>}
      {message && <p style={{ margin: 0 }}>{message}</p>}
      {action}
    </div>
  );
}
