import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { listMyQueues } from "../api/staffApi";
import { getQueue } from "../api/visitorApi";
import { useAuth } from "../auth/AuthContext";
import { Button } from "../components/Button";
import { Card } from "../components/Card";
import { ErrorMessage } from "../components/ErrorMessage";
import { Spinner } from "../components/Spinner";
import { StatusBadge } from "../components/StatusBadge";

export function StaffDashboardPage() {
  const { user, getAuthHeaders } = useAuth();
  const [queues, setQueues] = useState([]);
  const [waitingCounts, setWaitingCounts] = useState({});
  const [copiedId, setCopiedId] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  function handleCopyLink(queueId) {
    const url = `${window.location.origin}/q/${encodeURIComponent(queueId)}`;
    navigator.clipboard?.writeText(url).catch(() => {});
    setCopiedId(queueId);
    setTimeout(() => {
      setCopiedId((prev) => (prev === queueId ? "" : prev));
    }, 2000);
  }

  const loadQueues = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await listMyQueues(getAuthHeaders());
      const items = data.queues || [];
      setQueues(items);

      const statuses = await Promise.allSettled(
        items.map((q) => getQueue(q.queueId))
      );
      const nextCounts = {};
      items.forEach((q, idx) => {
        if (statuses[idx]?.status === "fulfilled") {
          nextCounts[q.queueId] = statuses[idx].value.waitingCount;
        }
      });
      setWaitingCounts(nextCounts);
    } catch (err) {
      setError(err);
    } finally {
      setLoading(false);
    }
  }, [getAuthHeaders]);

  useEffect(() => {
    loadQueues();
  }, [loadQueues]);

  if (loading) {
    return <Spinner label="Loading your queues..." />;
  }

  if (error) {
    return <ErrorMessage message={error.message} onRetry={loadQueues} />;
  }

  return (
    <div className="stack-md">
      <div className="row-between">
        <div>
          <h1 style={{ margin: 0 }}>My Queues</h1>
          <p className="ui-hint">Signed in as {user?.id}</p>
        </div>
        <Link className="ui-btn ui-btn--primary" to="/staff/queues/new">
          Create queue
        </Link>
      </div>

      {queues.length === 0 ? (
        <Card className="stack-sm">
          <h2 style={{ margin: 0 }}>No queues yet</h2>
          <p className="ui-hint">
            Create your first queue to start issuing digital tokens to visitors.
          </p>
          <div>
            <Link className="ui-btn ui-btn--primary" to="/staff/queues/new">
              Create your first queue
            </Link>
          </div>
        </Card>
      ) : (
        <div className="queue-grid">
          {queues.map((q) => (
            <Card key={q.queueId} className="stack-md queue-card">
              <div className="queue-card-header">
                <div className="stack-sm" style={{ gap: "0.2rem", minWidth: 0 }}>
                  <span className="ui-eyebrow">{q.orgName}</span>
                  <h2 style={{ margin: 0 }}>{q.name}</h2>
                </div>
                <StatusBadge status={q.status} />
              </div>
              <div className="stack-md">
              <div className="stats-grid">
                <div className="stat-box stat-box--subtle">
                  <p className="stat-value">
                    {waitingCounts[q.queueId] !== undefined
                      ? waitingCounts[q.queueId]
                      : "—"}
                  </p>
                  <p className="stat-label">Waiting now</p>
                </div>
                <div className="stat-box stat-box--subtle">
                  <p className="stat-value">{q.prefix}</p>
                  <p className="stat-label">Token prefix</p>
                </div>
              </div>
              <div className="stack-sm">
                <Link
                  className="ui-btn ui-btn--primary ui-btn--full"
                  to={`/staff/queues/${encodeURIComponent(q.queueId)}`}
                >
                  Open control panel
                </Link>
                <div className="row-wrap">
                  <Link
                    className="ui-btn ui-btn--secondary ui-btn--sm"
                    to={`/staff/queues/${encodeURIComponent(q.queueId)}/analytics`}
                  >
                    Analytics
                  </Link>
                  <Link
                    className="ui-btn ui-btn--secondary ui-btn--sm"
                    to={`/staff/queues/${encodeURIComponent(q.queueId)}/poster`}
                  >
                    QR Poster
                  </Link>
                  <Link
                    className="ui-btn ui-btn--secondary ui-btn--sm"
                    to={`/board/${encodeURIComponent(q.queueId)}`}
                  >
                    TV Board
                  </Link>
                  <Link
                    className="ui-btn ui-btn--secondary ui-btn--sm"
                    to={`/staff/queues/${encodeURIComponent(q.queueId)}/edit`}
                  >
                    Settings
                  </Link>
                  <Link
                    className="ui-btn ui-btn--ghost ui-btn--sm"
                    to={`/q/${encodeURIComponent(q.queueId)}`}
                  >
                    Join link
                  </Link>
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => handleCopyLink(q.queueId)}
                  >
                    {copiedId === q.queueId ? "Copied!" : "Copy URL"}
                  </Button>
                </div>
              </div>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
