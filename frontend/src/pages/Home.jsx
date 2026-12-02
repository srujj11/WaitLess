import { useState } from "react";
import { Navigate, useNavigate, useSearchParams } from "react-router-dom";
import { Button } from "../components/Button";
import { Card } from "../components/Card";
import { getActiveTokenId } from "../utils/activeTokenStorage";

export function Home() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const [queueCode, setQueueCode] = useState("");
  const [error, setError] = useState("");

  const activeTokenId = getActiveTokenId();
  if (activeTokenId && searchParams.get("stay") !== "1") {
    return <Navigate to={`/t/${encodeURIComponent(activeTokenId)}`} replace />;
  }

  function handleSubmit(event) {
    event.preventDefault();
    const trimmed = queueCode.trim();
    if (!trimmed) {
      setError("Please enter a queue code (for example: demo-clinic).");
      return;
    }
    setError("");
    navigate(`/q/${encodeURIComponent(trimmed)}`);
  }

  return (
    <div className="stack-md">
      <Card className="stack-sm">
        <h1>WaitLess</h1>
        <p className="ui-hint">
          Skip the physical line. Join a clinic, bank, or office queue from your
          phone and watch your turn live.
        </p>
      </Card>

      <Card>
        <form className="stack-md" onSubmit={handleSubmit} noValidate>
          <div className="ui-field">
            <label className="ui-label" htmlFor="queue-code-input">
              Enter queue code
            </label>
            <input
              id="queue-code-input"
              className="ui-input"
              type="text"
              value={queueCode}
              onChange={(e) => setQueueCode(e.target.value)}
              placeholder="e.g. demo-clinic"
              autoComplete="off"
              aria-describedby={error ? "queue-code-error" : "queue-code-hint"}
            />
            <p id="queue-code-hint" className="ui-hint">
              Usually scanned from the QR poster at the counter.
            </p>
            {error && (
              <p
                id="queue-code-error"
                role="alert"
                style={{ margin: 0, color: "var(--color-danger)" }}
              >
                {error}
              </p>
            )}
          </div>
          <Button type="submit" fullWidth>
            Open Queue
          </Button>
        </form>
      </Card>
    </div>
  );
}
