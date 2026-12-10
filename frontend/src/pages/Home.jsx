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
      <Card className="hero-card stack-sm">
        <span className="ui-eyebrow">No app download · Live turn updates</span>
        <h1 style={{ margin: 0, fontSize: "2.15rem" }}>WaitLess</h1>
        <p className="ui-hint" style={{ fontSize: "1.02rem" }}>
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
              Enter the short code printed below the QR poster at the counter.
            </p>
            {error && (
              <p
                id="queue-code-error"
                role="alert"
                style={{ margin: 0, color: "var(--color-danger)", fontWeight: 600 }}
              >
                {error}
              </p>
            )}
          </div>
          <Button type="submit" fullWidth>
            Open Queue
          </Button>
          <div className="row-between" style={{ paddingTop: "0.25rem" }}>
            <span className="ui-hint">Just exploring locally?</span>
            <Button
              variant="secondary"
              size="sm"
              onClick={() => navigate("/q/demo-clinic")}
            >
              Try demo-clinic
            </Button>
          </div>
        </form>
      </Card>

      <section className="steps-grid" aria-label="How WaitLess works">
        <div className="step-card">
          <span className="step-num">1</span>
          <strong>Join in seconds</strong>
          <p className="ui-hint">Scan a QR poster or type the queue code — no login needed.</p>
        </div>
        <div className="step-card">
          <span className="step-num">2</span>
          <strong>Wait anywhere</strong>
          <p className="ui-hint">See exact people ahead and realistic wait estimates live.</p>
        </div>
        <div className="step-card">
          <span className="step-num">3</span>
          <strong>Arrive on time</strong>
          <p className="ui-hint">Opt in to sound, vibration, or email nudges when near.</p>
        </div>
      </section>
    </div>
  );
}
