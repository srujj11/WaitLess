import { Link, useParams } from "react-router-dom";
import { Card } from "../components/Card";
import { ErrorMessage } from "../components/ErrorMessage";
import { Spinner } from "../components/Spinner";
import { StatusBadge } from "../components/StatusBadge";
import { useTokenStatus } from "../hooks/useTokenStatus";

function formatJoinedTime(iso) {
  if (!iso) return "—";
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "—";
  return date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

export function TokenPage() {
  const { tokenId } = useParams();
  const { data, error, loading, connectionMode, refresh } =
    useTokenStatus(tokenId);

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
          <Link className="ui-btn ui-btn--secondary" to="/">
            Back to home
          </Link>
        </Card>
      );
    }
    return <ErrorMessage message={error.message} onRetry={refresh} />;
  }

  const peopleAhead = data.position > 0 ? data.position - 1 : 0;

  return (
    <div className="stack-md">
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
    </div>
  );
}
