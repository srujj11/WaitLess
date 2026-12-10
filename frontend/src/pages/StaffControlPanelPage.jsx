import { useCallback, useEffect, useRef, useState } from "react";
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
import { SummaryStrip } from "../components/SummaryStrip";
import { useStaffQueue } from "../hooks/useStaffQueue";
import { connectionLabel } from "../realtime/RealtimeClient";
import { formatMinutesSince } from "../utils/timeFormat";

function isTypingTarget(target) {
  const tag = target?.tagName?.toUpperCase();
  return (
    tag === "INPUT" ||
    tag === "TEXTAREA" ||
    tag === "SELECT" ||
    Boolean(target?.isContentEditable)
  );
}

export function StaffControlPanelPage() {
  const { queueId } = useParams();
  const { getAuthHeaders } = useAuth();
  const {
    queue,
    tokens,
    waitingOrder,
    summary,
    loading,
    error,
    connectionMode,
    refresh,
  } = useStaffQueue(queueId);

  const [actionBusy, setActionBusy] = useState(false);
  const [actionError, setActionError] = useState("");

  const tokenById = new Map(tokens.map((t) => [t.tokenId, t]));
  const orderedWaiting = waitingOrder
    .map((id) => tokenById.get(id))
    .filter(Boolean);
  const activeToken =
    tokens.find((t) => t.status === "CALLED" || t.status === "SERVING") || null;
  const skippedTokens = tokens.filter((t) => t.status === "SKIPPED");

  const canCallNext = !actionBusy && !activeToken && orderedWaiting.length > 0;
  const canStart = !actionBusy && activeToken?.status === "CALLED";
  const canComplete = !actionBusy && activeToken?.status === "SERVING";
  const canSkip = !actionBusy && activeToken?.status === "CALLED";

  const runAction = useCallback(
    async (fn) => {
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
    },
    [refresh]
  );

  const shortcutRef = useRef({
    canCallNext: false,
    canComplete: false,
    activeToken: null,
    runAction: null,
    queueId,
    getAuthHeaders,
  });
  shortcutRef.current = {
    canCallNext,
    canComplete,
    activeToken,
    runAction,
    queueId,
    getAuthHeaders,
  };

  useEffect(() => {
    function handleKeyDown(event) {
      if (event.ctrlKey || event.metaKey || event.altKey) return;
      if (isTypingTarget(event.target)) return;
      const current = shortcutRef.current;
      const key = event.key.toLowerCase();
      if (key === "n" && current.canCallNext) {
        event.preventDefault();
        current.runAction(() =>
          callNextToken(current.queueId, current.getAuthHeaders())
        );
      } else if (key === "c" && current.canComplete && current.activeToken) {
        event.preventDefault();
        const tid = current.activeToken.tokenId;
        current.runAction(() => completeToken(tid, current.getAuthHeaders()));
      }
    }
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, []);

  if (loading && !queue) {
    return <Spinner label="Loading control panel..." />;
  }

  if (error && !queue) {
    return <ErrorMessage message={error.message} onRetry={refresh} />;
  }

  const stateTimestamp =
    activeToken?.status === "SERVING"
      ? activeToken.startedAt
      : activeToken?.calledAt;

  return (
    <div className="stack-md">
      <div className="row-between">
        <div className="stack-sm" style={{ gap: "0.2rem" }}>
          <span className="ui-eyebrow">{queue.orgName}</span>
          <h1 style={{ margin: 0 }}>{queue.name}</h1>
        </div>
        <div className="row-wrap">
          <StatusBadge status={queue.status} />
          <Link
            className="ui-btn ui-btn--secondary ui-btn--sm"
            to={`/staff/queues/${encodeURIComponent(queueId)}/analytics`}
          >
            Analytics
          </Link>
          <Link
            className="ui-btn ui-btn--secondary ui-btn--sm"
            to={`/staff/queues/${encodeURIComponent(queueId)}/poster`}
          >
            QR Poster
          </Link>
          <Link
            className="ui-btn ui-btn--secondary ui-btn--sm"
            to={`/board/${encodeURIComponent(queueId)}`}
          >
            TV Board
          </Link>
          <Link
            className="ui-btn ui-btn--secondary ui-btn--sm"
            to={`/staff/queues/${encodeURIComponent(queueId)}/edit`}
          >
            Settings
          </Link>
          <Link className="ui-btn ui-btn--ghost ui-btn--sm" to="/staff">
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

      <SummaryStrip summary={summary} />

      <div className="staff-workspace-grid">
        <Card className="stack-md ui-card--accent">
          <div className="row-between">
            <strong>Now serving</strong>
            <span className="ui-hint">{connectionLabel(connectionMode)}</span>
          </div>

          {activeToken ? (
            <div className="row-between">
              <div>
                <p className="token-code" style={{ fontSize: "2.75rem" }}>
                  {activeToken.displayCode}
                </p>
                <p style={{ margin: 0, fontWeight: 700, fontSize: "1.15rem" }}>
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
          ) : (
            <div className="stat-box stat-box--subtle" style={{ textAlign: "left" }}>
              <p className="ui-hint" style={{ margin: 0 }}>
                No active token right now.{" "}
                {orderedWaiting.length > 0
                  ? "Click Call next to bring up the next visitor."
                  : "Nobody is waiting yet."}
              </p>
            </div>
          )}

          <div className="action-grid">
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

          <p className="ui-hint">
            Shortcuts: <kbd>N</kbd> Call next · <kbd>C</kbd> Complete
          </p>
        </Card>

        <div className="stack-md">
          <Card className="stack-sm">
            <div className="row-between">
              <h2 style={{ margin: 0 }}>Waiting list ({orderedWaiting.length})</h2>
              <Link
                className="ui-btn ui-btn--ghost ui-btn--sm"
                to={`/q/${encodeURIComponent(queueId)}`}
              >
                + Add walk-in
              </Link>
            </div>
            {orderedWaiting.length === 0 ? (
              <p className="ui-hint">No visitors waiting right now.</p>
            ) : (
              <ul className="waiting-list">
                {orderedWaiting.map((tok, index) => (
                  <li
                    key={tok.tokenId}
                    className={`waiting-row ${index === 0 ? "waiting-row--next" : ""}`}
                  >
                    <div className="row-between" style={{ flexWrap: "nowrap" }}>
                      <div className="row-wrap" style={{ minWidth: 0 }}>
                        <span className="rank-pill">#{index + 1}</span>
                        <strong>{tok.displayCode}</strong>
                        <span>{tok.visitorName}</span>
                        {tok.isPriority && (
                          <span className="ui-badge ui-badge--warn">★ Priority</span>
                        )}
                      </div>
                      <span className="ui-hint" style={{ whiteSpace: "nowrap", flexShrink: 0 }}>
                        Waiting {formatMinutesSince(tok.createdAt)}
                      </span>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </Card>

          {skippedTokens.length > 0 && (
            <Card className="stack-sm">
              <h2 style={{ margin: 0 }}>Skipped ({skippedTokens.length})</h2>
              {skippedTokens.map((tok) => (
                <div key={tok.tokenId} className="waiting-row row-between">
                  <span>
                    <strong>{tok.displayCode}</strong> — {tok.visitorName}
                  </span>
                  <Button
                    variant="secondary"
                    size="sm"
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
      </div>
    </div>
  );
}
