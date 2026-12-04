import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { listMyQueues } from "../api/staffApi";
import { getQueue } from "../api/visitorApi";
import { useAuth } from "../auth/AuthContext";
import { Card } from "../components/Card";
import { ErrorMessage } from "../components/ErrorMessage";
import { Spinner } from "../components/Spinner";
import { StatusBadge } from "../components/StatusBadge";

export function StaffDashboardPage() {
  const { user, getAuthHeaders } = useAuth();
  const [queues, setQueues] = useState([]);
  const [waitingCounts, setWaitingCounts] = useState({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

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
        <div className="stack-md">
          {queues.map((q) => (
            <Card key={q.queueId} className="stack-sm">
              <div className="row-between">
                <div>
                  <p className="ui-hint">{q.orgName}</p>
                  <h2 style={{ margin: 0 }}>{q.name}</h2>
                </div>
                <StatusBadge status={q.status} />
              </div>
              <p className="ui-hint">
                Prefix: <strong>{q.prefix}</strong> · Waiting:{" "}
                <strong>
                  {waitingCounts[q.queueId] !== undefined
                    ? waitingCounts[q.queueId]
                    : "—"}
                </strong>
              </p>
              <div className="row-between">
                <Link
                  className="ui-btn ui-btn--primary"
                  to={`/staff/queues/${encodeURIComponent(q.queueId)}`}
                >
                  Open control panel
                </Link>
                <div className="row-between">
                  <Link
                    className="ui-btn ui-btn--secondary"
                    to={`/staff/queues/${encodeURIComponent(q.queueId)}/edit`}
                  >
                    Settings
                  </Link>
                  <Link
                    className="ui-btn ui-btn--secondary"
                    to={`/staff/queues/${encodeURIComponent(q.queueId)}/analytics`}
                  >
                    Analytics
                  </Link>
                  <Link
                    className="ui-btn ui-btn--secondary"
                    to={`/staff/queues/${encodeURIComponent(q.queueId)}/poster`}
                  >
                    QR Poster
                  </Link>
                  <Link
                    className="ui-btn ui-btn--secondary"
                    to={`/board/${encodeURIComponent(q.queueId)}`}
                  >
                    TV Board
                  </Link>
                  <Link
                    className="ui-btn ui-btn--secondary"
                    to={`/q/${encodeURIComponent(q.queueId)}`}
                  >
                    Join link
                  </Link>
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
