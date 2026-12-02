export function Spinner({ label = "Loading..." }) {
  return (
    <div className="ui-spinner-wrap" role="status" aria-live="polite">
      <span className="ui-spinner" aria-hidden="true" />
      <span>{label}</span>
    </div>
  );
}
