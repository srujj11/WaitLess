import { useEffect, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { Button } from "../components/Button";
import { ErrorMessage } from "../components/ErrorMessage";
import { Spinner } from "../components/Spinner";
import { StatusBadge } from "../components/StatusBadge";
import { useBoardStatus } from "../hooks/useBoardStatus";
import { connectionLabel } from "../realtime/RealtimeClient";

function playChime() {
  try {
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    if (!AudioCtx) return;
    const ctx = new AudioCtx();
    const now = ctx.currentTime;

    [587.33, 880].forEach((freq, idx) => {
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = "sine";
      osc.frequency.setValueAtTime(freq, now + idx * 0.14);
      gain.gain.setValueAtTime(0.18, now + idx * 0.14);
      gain.gain.exponentialRampToValueAtTime(0.001, now + idx * 0.14 + 0.35);
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start(now + idx * 0.14);
      osc.stop(now + idx * 0.14 + 0.35);
    });
  } catch {
    // Ignore audio failures in unsupported environments
  }
}

export function DisplayBoardPage() {
  const { queueId } = useParams();
  const { queue, loading, error, connectionMode, refresh } =
    useBoardStatus(queueId);

  const [soundEnabled, setSoundEnabled] = useState(false);
  const [isFullscreen, setIsFullscreen] = useState(false);
  const prevServingRef = useRef(null);

  useEffect(() => {
    const current = queue?.nowServing || null;
    if (
      soundEnabled &&
      current &&
      prevServingRef.current !== null &&
      current !== prevServingRef.current
    ) {
      playChime();
    }
    if (queue) {
      prevServingRef.current = current;
    }
  }, [queue, soundEnabled]);

  useEffect(() => {
    function onFsChange() {
      setIsFullscreen(Boolean(document.fullscreenElement));
    }
    document.addEventListener("fullscreenchange", onFsChange);
    return () => document.removeEventListener("fullscreenchange", onFsChange);
  }, []);

  async function toggleFullscreen() {
    try {
      if (!document.fullscreenElement) {
        await document.documentElement.requestFullscreen?.();
      } else {
        await document.exitFullscreen?.();
      }
    } catch {
      // Ignore fullscreen denial
    }
  }

  if (loading && !queue) {
    return (
      <div className="board-shell">
        <Spinner label="Loading display board..." />
      </div>
    );
  }

  if (error && !queue) {
    return (
      <div className="board-shell" style={{ padding: "2rem" }}>
        <ErrorMessage message={error.message} onRetry={refresh} />
        <div>
          <Link className="ui-btn ui-btn--secondary" to="/">
            Back home
          </Link>
        </div>
      </div>
    );
  }

  const nextUp = (queue.nextUp || []).slice(0, 3);

  return (
    <div className="board-shell">
      <header className="board-header">
        <div>
          <p className="board-org">{queue.orgName}</p>
          <h1 className="board-title">{queue.name}</h1>
        </div>
        <div className="row-wrap">
          <span className="ui-badge ui-badge--neutral">{connectionLabel(connectionMode)}</span>
          <StatusBadge status={queue.status} />
          <Button
            variant="secondary"
            size="sm"
            aria-pressed={soundEnabled}
            onClick={() => setSoundEnabled((prev) => !prev)}
          >
            {soundEnabled ? "Mute chime" : "Enable chime"}
          </Button>
          <Button variant="secondary" size="sm" onClick={toggleFullscreen}>
            {isFullscreen ? "Exit fullscreen" : "Fullscreen"}
          </Button>
        </div>
      </header>

      <main className="board-main">
        <section className="board-serving" aria-label="Now serving">
          <p className="board-kicker">NOW SERVING</p>
          <p className="board-now-code">{queue.nowServing || "—"}</p>
          <p className="board-waiting-note">
            Waiting in line: <strong>{queue.waitingCount}</strong>
          </p>
        </section>

        <aside className="board-next" aria-label="Next up">
          <h2 className="board-next-heading">NEXT UP</h2>
          {nextUp.length === 0 ? (
            <p className="board-empty">No tokens waiting</p>
          ) : (
            <ul className="board-next-list">
              {nextUp.map((code, idx) => (
                <li key={code} className="board-next-item">
                  <span className="board-next-rank">#{idx + 1}</span>
                  <span>{code}</span>
                </li>
              ))}
            </ul>
          )}
        </aside>
      </main>
    </div>
  );
}
