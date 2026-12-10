import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { generateIdempotencyKey, getQueue, joinQueue } from "../api/visitorApi";
import { Button } from "../components/Button";
import { Card } from "../components/Card";
import { ErrorMessage } from "../components/ErrorMessage";
import { Spinner } from "../components/Spinner";
import { StatusBadge } from "../components/StatusBadge";
import { Toast } from "../components/Toast";

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export function QueueJoinPage() {
  const { queueId } = useParams();
  const navigate = useNavigate();

  const [queue, setQueue] = useState(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState(null);

  const [visitorName, setVisitorName] = useState("");
  const [visitorEmail, setVisitorEmail] = useState("");
  const [isPriority, setIsPriority] = useState(false);
  const [formError, setFormError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const idemKeyRef = useRef(generateIdempotencyKey());

  const loadQueue = useCallback(async () => {
    setLoading(true);
    setLoadError(null);
    try {
      const data = await getQueue(queueId);
      setQueue(data);
    } catch (err) {
      setLoadError(err);
    } finally {
      setLoading(false);
    }
  }, [queueId]);

  useEffect(() => {
    idemKeyRef.current = generateIdempotencyKey();
    loadQueue();
  }, [loadQueue]);

  async function handleJoin(event) {
    event.preventDefault();
    const cleanName = visitorName.trim();
    const cleanEmail = visitorEmail.trim();

    if (!cleanName || cleanName.length > 60) {
      setFormError("Please enter your name (1 to 60 characters).");
      return;
    }
    if (cleanEmail && !EMAIL_PATTERN.test(cleanEmail)) {
      setFormError("Please enter a valid email address or leave it blank.");
      return;
    }

    setFormError("");
    setSubmitting(true);
    try {
      const token = await joinQueue(queueId, {
        visitorName: cleanName,
        visitorEmail: cleanEmail || undefined,
        isPriority,
        idempotencyKey: idemKeyRef.current,
      });
      navigate(`/t/${encodeURIComponent(token.tokenId)}`);
    } catch (err) {
      setFormError(err?.message || "Could not join the queue. Please try again.");
      if (err?.status === 409 || err?.status === 429) {
        loadQueue();
      }
    } finally {
      setSubmitting(false);
    }
  }

  if (loading) {
    return <Spinner label="Loading queue details..." />;
  }

  if (loadError) {
    if (loadError.status === 404) {
      return (
        <Card className="stack-md">
          <h1>Queue not found</h1>
          <p className="ui-hint">
            Please check the queue code or scan the QR poster again.
          </p>
          <Link className="ui-btn ui-btn--secondary" to="/">
            Back to home
          </Link>
        </Card>
      );
    }
    return <ErrorMessage message={loadError.message} onRetry={loadQueue} />;
  }

  const isPaused = queue.status === "PAUSED";
  const isClosed = queue.status === "CLOSED";

  return (
    <div className="stack-md">
      <Card className="hero-card stack-md">
        <div className="row-between">
          <div className="stack-sm" style={{ gap: "0.25rem" }}>
            <span className="ui-eyebrow">{queue.orgName}</span>
            <h1 style={{ margin: 0 }}>{queue.name}</h1>
          </div>
          <StatusBadge status={queue.status} />
        </div>

        <div className="stats-grid">
          <div className="stat-box stat-box--subtle">
            <p className="stat-value">{queue.waitingCount}</p>
            <p className="stat-label">Waiting now</p>
          </div>
          <div className="stat-box stat-box--subtle">
            <p className="stat-value">~{queue.estimatedWaitMinutes} min</p>
            <p className="stat-label">Estimated wait</p>
          </div>
        </div>

        <div className="row-between">
          <span className="ui-hint">Token prefix: {queue.prefix}</span>
          <Link
            className="ui-btn ui-btn--ghost ui-btn--sm"
            to={`/board/${encodeURIComponent(queueId)}`}
          >
            View TV display
          </Link>
        </div>
      </Card>

      {isPaused && (
        <Toast
          tone="warn"
          title="Queue is paused"
          message="New joins are temporarily paused while staff catch up. Please check back shortly."
        />
      )}

      {isClosed && (
        <Toast
          tone="danger"
          title="Queue is closed"
          message="This queue is closed for the day and is no longer accepting new visitors."
        />
      )}

      {!isPaused && !isClosed && (
        <Card>
          <form className="stack-md" onSubmit={handleJoin} noValidate>
            <h2 style={{ margin: 0 }}>Join this queue</h2>

            <div className="ui-field">
              <label className="ui-label" htmlFor="visitor-name">
                Your name *
              </label>
              <input
                id="visitor-name"
                className="ui-input"
                type="text"
                maxLength={60}
                value={visitorName}
                onChange={(e) => setVisitorName(e.target.value)}
                placeholder="e.g. Asha"
                autoComplete="name"
                required
              />
            </div>

            <div className="ui-field">
              <label className="ui-label" htmlFor="visitor-email">
                Email (optional)
              </label>
              <input
                id="visitor-email"
                className="ui-input"
                type="email"
                value={visitorEmail}
                onChange={(e) => setVisitorEmail(e.target.value)}
                placeholder="you@example.com"
                autoComplete="email"
                aria-describedby="visitor-email-hint"
              />
              <p id="visitor-email-hint" className="ui-hint">
                Only used to tell you when it&apos;s your turn.
              </p>
            </div>

            <label className="ui-checkbox-row" htmlFor="priority-checkbox">
              <input
                id="priority-checkbox"
                type="checkbox"
                checked={isPriority}
                onChange={(e) => setIsPriority(e.target.checked)}
              />
              <span>I need priority assistance (staff may check)</span>
            </label>

            {formError && <ErrorMessage title="Cannot join queue" message={formError} />}

            <Button type="submit" fullWidth loading={submitting}>
              Get my token
            </Button>
          </form>
        </Card>
      )}
    </div>
  );
}
