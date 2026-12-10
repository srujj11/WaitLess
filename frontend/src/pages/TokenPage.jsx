import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { cancelToken } from "../api/visitorApi";
import { Button } from "../components/Button";
import { Card } from "../components/Card";
import { ErrorMessage } from "../components/ErrorMessage";
import { Spinner } from "../components/Spinner";
import { StatusBadge } from "../components/StatusBadge";
import { Toast } from "../components/Toast";
import { useTokenStatus } from "../hooks/useTokenStatus";
import { useTurnAlerts } from "../hooks/useTurnAlerts";
import { connectionLabel } from "../realtime/RealtimeClient";
import {
  clearActiveTokenId,
  setActiveTokenId,
} from "../utils/activeTokenStorage";

const FINISHED_STATUSES = new Set(["COMPLETED", "CANCELLED"]);
const CANCELLABLE_STATUSES = new Set(["WAITING", "CALLED"]);

function formatJoinedTime(iso) {
  if (!iso) return "—";
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "—";
  return date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

function getStateBanner(data) {
  switch (data.status) {
    case "CALLED":
      return {
        tone: "success",
        title: "It's your turn!",
        message: "Please go to the counter now.",
      };
    case "SERVING":
      return {
        tone: "success",
        title: "Being served",
        message: "You are currently at the counter.",
      };
    case "COMPLETED":
      return {
        tone: "info",
        title: "Thank you",
        message: "Your visit is complete.",
      };
    case "SKIPPED":
      return {
        tone: "warn",
        title: "You were skipped",
        message: "You were skipped — ask at the desk or rejoin.",
      };
    case "CANCELLED":
      return {
        tone: "danger",
        title: "Token cancelled",
        message: "You have left this queue.",
      };
    case "WAITING":
    default:
      if (data.position === 1) {
        return {
          tone: "info",
          title: "You're next",
          message: "Please get ready — you will be called next.",
        };
      }
      return {
        tone: "info",
        title: "In line",
        message: "Wait comfortably — this page updates automatically.",
      };
  }
}

export function TokenPage() {
  const { tokenId } = useParams();
  const { data, error, loading, connectionMode, refresh } =
    useTokenStatus(tokenId);
  const alerts = useTurnAlerts(data);

  const [confirmLeave, setConfirmLeave] = useState(false);
  const [cancelling, setCancelling] = useState(false);
  const [cancelError, setCancelError] = useState("");
  const [isBrowserOffline, setIsBrowserOffline] = useState(
    typeof navigator !== "undefined" ? navigator.onLine === false : false
  );

  useEffect(() => {
    function handleOffline() {
      setIsBrowserOffline(true);
    }
    function handleOnline() {
      setIsBrowserOffline(false);
      refresh();
    }
    window.addEventListener("offline", handleOffline);
    window.addEventListener("online", handleOnline);
    return () => {
      window.removeEventListener("offline", handleOffline);
      window.removeEventListener("online", handleOnline);
    };
  }, [refresh]);

  useEffect(() => {
    if (error?.status === 404) {
      clearActiveTokenId();
      return;
    }
    if (!data) return;
    document.title =
      data.status === "CALLED"
        ? `IT'S YOUR TURN (${data.displayCode}) — WaitLess`
        : `${data.displayCode} (${data.status}) — WaitLess`;
    if (FINISHED_STATUSES.has(data.status)) {
      clearActiveTokenId();
    } else {
      setActiveTokenId(data.tokenId);
    }
    return () => {
      document.title = "WaitLess — Virtual Queue & Token System";
    };
  }, [data, error]);

  async function handleConfirmCancel() {
    setCancelling(true);
    setCancelError("");
    try {
      await cancelToken(tokenId);
      setConfirmLeave(false);
      await refresh();
    } catch (err) {
      setCancelError(err?.message || "Could not cancel your token.");
    } finally {
      setCancelling(false);
    }
  }

  if (loading && !data) {
    return <Spinner label="Loading your token..." />;
  }

  if (error && !data) {
    if (error.status === 404) {
      return (
        <Card className="stack-md">
          <h1>Token not found</h1>
          <p className="ui-hint">
            This token link may be invalid or expired.
          </p>
          <Link className="ui-btn ui-btn--secondary" to="/?stay=1">
            Back to home
          </Link>
        </Card>
      );
    }
    return <ErrorMessage message={error.message} onRetry={refresh} />;
  }

  const peopleAhead = data.position > 0 ? data.position - 1 : 0;
  const banner = getStateBanner(data);
  const isFinished = FINISHED_STATUSES.has(data.status);
  const canCancel = CANCELLABLE_STATUSES.has(data.status);
  const showReconnecting = isBrowserOffline || Boolean(error);
  const isCalled = data.status === "CALLED";
  const progressPercent =
    isCalled || data.status === "SERVING" || data.status === "COMPLETED"
      ? 100
      : data.position > 0
        ? Math.max(12, Math.min(92, Math.round(100 / Math.max(1, data.position))))
        : 0;

  const liveAnnouncement =
    data.status === "CALLED"
      ? `Token ${data.displayCode} called. Go to counter.`
      : `Token ${data.displayCode} status ${data.status}, ${peopleAhead} ahead.`;

  return (
    <div className="stack-md">
      <div className="sr-only" role="status" aria-live="polite" aria-atomic="true">
        {liveAnnouncement}
      </div>
      {showReconnecting && (
        <Toast
          tone="warn"
          title="Reconnecting…"
          message="Showing your last known token status until connection returns."
          action={
            <div>
              <Button variant="secondary" onClick={refresh}>
                Retry now
              </Button>
            </div>
          }
        />
      )}

      {data.queueStatus === "PAUSED" && data.status === "WAITING" && (
        <Toast
          tone="info"
          title="Queue paused"
          message="New joins are paused, but existing tokens will still be served."
        />
      )}

      <Toast tone={banner.tone} title={banner.title} message={banner.message} />

      {alerts.fallbackAlert && (
        <Toast
          tone="warn"
          title={alerts.fallbackAlert.title}
          message={alerts.fallbackAlert.message}
        />
      )}

      <Card className={`token-hero ${isCalled ? "token-hero--called" : ""}`}>
        <span className="ui-eyebrow">
          {data.orgName} — {data.queueName}
        </span>
        <h1 className="token-code" aria-label={`Token ${data.displayCode}`}>
          {data.displayCode}
        </h1>
        <StatusBadge status={data.status} />
        {!isFinished && data.status !== "SKIPPED" && (
          <div className="token-progress-track" aria-hidden="true">
            <div
              className="token-progress-fill"
              style={{ width: `${progressPercent}%` }}
            />
          </div>
        )}
        <div className="token-divider" aria-hidden="true" />
        <p className="ui-hint" style={{ margin: 0 }}>
          Joined at {formatJoinedTime(data.createdAt)} ·{" "}
          {connectionLabel(connectionMode)}
        </p>
      </Card>

      {!isFinished && (
        <div className="stats-grid">
          <div className="stat-box">
            <p className="stat-value">{peopleAhead}</p>
            <p className="stat-label">People ahead</p>
          </div>
          <div className="stat-box">
            <p className="stat-value">
              {data.position > 0 ? `~${data.estimatedWaitMinutes} min` : "Now"}
            </p>
            <p className="stat-label">Estimated wait</p>
          </div>
        </div>
      )}

      {!isFinished && (
        <Card className="stack-sm">
          <div className="row-between">
            <div>
              <strong>Turn alerts</strong>
              <p className="ui-hint" style={{ margin: 0 }}>
                Chime, vibrate & notify when near (while tab is open).
              </p>
            </div>
            <Button
              variant={alerts.enabled ? "primary" : "secondary"}
              aria-pressed={alerts.enabled}
              onClick={alerts.toggleAlerts}
            >
              {alerts.enabled ? "Alerts on" : "Alert me"}
            </Button>
          </div>
          {alerts.enabled && (
            <label className="row-between" style={{ fontSize: "0.875rem", paddingTop: "0.35rem" }}>
              <span>Warn me when people ahead &le;</span>
              <select
                aria-label="Alert threshold"
                className="ui-input"
                style={{ width: "auto", minHeight: "36px" }}
                value={alerts.threshold}
                onChange={(e) => alerts.setThreshold(Number(e.target.value))}
              >
                <option value={1}>1 person</option>
                <option value={3}>3 people</option>
                <option value={5}>5 people</option>
              </select>
            </label>
          )}
        </Card>
      )}

      {canCancel && !confirmLeave && (
        <Button
          variant="secondary"
          fullWidth
          onClick={() => setConfirmLeave(true)}
        >
          Leave the queue
        </Button>
      )}

      {canCancel && confirmLeave && (
        <Card className="stack-sm">
          <p style={{ margin: 0, fontWeight: 600 }}>
            Are you sure you want to leave the queue?
          </p>
          <p className="ui-hint">You will lose your current spot.</p>
          {cancelError && <ErrorMessage message={cancelError} />}
          <div className="row-between">
            <Button
              variant="secondary"
              onClick={() => {
                setConfirmLeave(false);
                setCancelError("");
              }}
            >
              Keep my spot
            </Button>
            <Button
              variant="danger"
              loading={cancelling}
              onClick={handleConfirmCancel}
            >
              Yes, leave queue
            </Button>
          </div>
        </Card>
      )}

      {data.status === "SKIPPED" && (
        <Link
          className="ui-btn ui-btn--primary ui-btn--full"
          to={`/q/${encodeURIComponent(data.queueId)}`}
        >
          Rejoin queue
        </Link>
      )}

      {isFinished && (
        <Link className="ui-btn ui-btn--secondary ui-btn--full" to="/?stay=1">
          Back to home
        </Link>
      )}
    </div>
  );
}
