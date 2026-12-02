import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  callNextToken,
  completeToken,
  recallToken,
  skipToken,
  startToken,
} from "../api/staffApi";
import { useAuth } from "../auth/AuthContext";
import { Button } from "../components/Button";
import { Card } from "../components/Card";
import { ErrorMessage } from "../components/ErrorMessage";
import { Spinner } from "../components/Spinner";
import { StatusBadge } from "../components/StatusBadge";
import { useStaffQueue } from "../hooks/useStaffQueue";
import { formatMinutesSince } from "../utils/timeFormat";

export function StaffControlPanelPage() {
  const { queueId } = useParams();
  const { getAuthHeaders } = useAuth();
  const {
    queue,
    tokens,
    waitingOrder,
    loading,
    error,
    connectionMode,
    refresh,
  } = useStaffQueue(queueId);

  const [actionBusy, setActionBusy] = useState(false);
  const [actionError, setActionError] = useState("");

  if (loading && !queue) {
    return <Spinner label="Loading control panel..." />;
  }

  if (error && !queue) {
    return <ErrorMessage message={error.message} onRetry={refresh} />;
  }

  const activeToken =
    tokens.find((t) => t.status === "CALLED" || t.status === "SERVING") || null;
  const skippedTokens = tokens.filter((t) => t.status === "SKIPPED");
  const waitingCount = waitingOrder.length;

  const canCallNext = !actionBusy && !activeToken && waitingCount > 0;
  const canStart = !actionBusy && activeToken?.status === "CALLED";
  const canComplete = !actionBusy && activeToken?.status === "SERVING";
  const canSkip = !actionBusy && activeToken?.status === "CALLED";

  async function runAction(fn) {
    setActionError("");
    setActionBusy(true);
    try {
      await fn();
    } catch (err) {
      setActionError(err?.message || "Action failed. Refreshing queue state.");
    } finally {
      await refresh();
      setActionBusy(false);
    }
  }

  const stateTimestamp =
    activeToken?.status === "SERVING"
      ? activeToken.startedAt
      : activeToken?.calledAt;

  return (
    <div className="stack-md">
      <div className="row-between">
        <div>
          <p className="ui-hint">{queue.orgName}</p>
          <h1 style={{ margin: 0 }}>{queue.name}</h1>
        </div>
        <div className="row-between">
          <StatusBadge status={queue.status} />
          <Link
            className="ui-btn ui-btn--secondary"
            to={`/board/${encodeURIComponent(queueId)}`}
          >
            TV Board
          </Link>
          <Link className="ui-btn ui-btn--secondary" to="/staff">
            All queues
          </Link>
        </div>
      </div>

      {actionError && (
        <ErrorMessage title="Could not update token" message={actionError} />
      )}
      {error && queue && (
        <ErrorMessage
          title="Connection issue"
          message={error.message}
          onRetry={refresh}
        />
      )}

      <Card className="stack-md">
        <div className="row-between">
          <strong>Now serving</strong>
          <span className="ui-hint">Mode: {connectionMode}</span>
        </div>

        {activeToken ? (
          <div className="stack-sm">
            <div className="row-between">
              <div>
                <p className="token-code" style={{ fontSize: "2.5rem" }}>
                  {activeToken.displayCode}
                </p>
                <p style={{ margin: 0, fontWeight: 700, fontSize: "1.125rem" }}>
                  {activeToken.visitorName}
                </p>
              </div>
              <div className="stack-sm" style={{ alignItems: "flex-end" }}>
                <StatusBadge status={activeToken.status} />
                <span className="ui-hint">
                  In state {formatMinutesSince(stateTimestamp)}
                </span>
              </div>
            </div>
          </div>
        ) : (
          <p className="ui-hint">
            No active token right now.{" "}
            {waitingCount > 0
              ? "Click Call next to bring up the next visitor."
              : "Nobody is waiting yet."}
          </p>
        )}

        <div className="row-between">
          <Button
            variant="primary"
            disabled={!canCallNext}
            onClick={() => runAction(() => callNextToken(queueId, getAuthHeaders()))}
          >
            Call next
          </Button>
          <Button
            variant="secondary"
            disabled={!canStart}
            onClick={() =>
              runAction(() => startToken(activeToken.tokenId, getAuthHeaders()))
            }
          >
            Start
          </Button>
          <Button
            variant="primary"
            disabled={!canComplete}
            onClick={() =>
              runAction(() =>
                completeToken(activeToken.tokenId, getAuthHeaders())
              )
            }
          >
            Complete
          </Button>
          <Button
            variant="danger"
            disabled={!canSkip}
            onClick={() =>
              runAction(() => skipToken(activeToken.tokenId, getAuthHeaders()))
            }
          >
            Skip
          </Button>
        </div>
      </Card>

      {skippedTokens.length > 0 && (
        <Card className="stack-sm">
          <h2 style={{ margin: 0 }}>Skipped ({skippedTokens.length})</h2>
          {skippedTokens.map((tok) => (
            <div key={tok.tokenId} className="row-between">
              <span>
                <strong>{tok.displayCode}</strong> — {tok.visitorName}
              </span>
              <Button
                variant="secondary"
                disabled={actionBusy || Boolean(activeToken)}
                onClick={() =>
                  runAction(() => recallToken(tok.tokenId, getAuthHeaders()))
                }
              >
                Recall
              </Button>
            </div>
          ))}
        </Card>
      )}
    </div>
  );
}
