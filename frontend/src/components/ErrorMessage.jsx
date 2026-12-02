import { Button } from "./Button";

export function ErrorMessage({
  title = "Something went wrong",
  message,
  onRetry,
}) {
  return (
    <div className="ui-banner ui-banner--danger" role="alert">
      <strong>{title}</strong>
      {message && <p style={{ margin: 0 }}>{message}</p>}
      {onRetry && (
        <div>
          <Button variant="secondary" onClick={onRetry}>
            Try again
          </Button>
        </div>
      )}
    </div>
  );
}
