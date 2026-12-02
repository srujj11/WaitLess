import { useEffect } from "react";
import { Link, useParams } from "react-router-dom";
import { Card } from "../components/Card";
import { ErrorMessage } from "../components/ErrorMessage";
import { Spinner } from "../components/Spinner";
import { StatusBadge } from "../components/StatusBadge";
import { Toast } from "../components/Toast";
import { useTokenStatus } from "../hooks/useTokenStatus";
import {
  clearActiveTokenId,
  setActiveTokenId,
} from "../utils/activeTokenStorage";

const FINISHED_STATUSES = new Set(["COMPLETED", "CANCELLED"]);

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

  useEffect(() => {
    if (error?.status === 404) {
      clearActiveTokenId();
      return;
    }
    if (!data) return;
    if (FINISHED_STATUSES.has(data.status)) {
      clearActiveTokenId();
    } else {
      setActiveTokenId(data.tokenId);
    }
  }, [data, error]);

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

  return (
    <div className="stack-md">
      <Toast tone={banner.tone} title={banner.title} message={banner.message} />

      <Card className="token-hero">
        <p className="ui-hint" style={{ margin: 0 }}>
          {data.orgName} — {data.queueName}
        </p>
        <h1 className="token-code" aria-label={`Token ${data.displayCode}`}>
          {data.displayCode}
        </h1>
        <StatusBadge status={data.status} />
        <p className="ui-hint" style={{ margin: 0 }}>
          Joined at {formatJoinedTime(data.createdAt)} · Mode: {connectionMode}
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
