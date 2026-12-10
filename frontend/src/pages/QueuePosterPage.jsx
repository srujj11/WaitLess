import { QRCodeCanvas } from "qrcode.react";
import { useEffect, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { getQueue } from "../api/visitorApi";
import { Button } from "../components/Button";
import { ErrorMessage } from "../components/ErrorMessage";
import { Spinner } from "../components/Spinner";

export function QueuePosterPage() {
  const { queueId } = useParams();
  const [queue, setQueue] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const qrWrapRef = useRef(null);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    getQueue(queueId)
      .then((data) => {
        if (!cancelled) setQueue(data);
      })
      .catch((err) => {
        if (!cancelled) setError(err);
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [queueId]);

  const origin =
    typeof window !== "undefined" ? window.location.origin : "https://waitless.app";
  const joinPath = `/q/${encodeURIComponent(queueId)}`;
  const joinUrl = `${origin}${joinPath}`;

  function handleDownloadPng() {
    const canvas = qrWrapRef.current?.querySelector("canvas");
    if (!canvas) return;
    try {
      const dataUrl = canvas.toDataURL("image/png");
      const link = document.createElement("a");
      link.href = dataUrl;
      link.download = `${queue?.queueId || queueId}-qr-poster.png`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
    } catch {
      // Ignore canvas export failures in unsupported environments
    }
  }

  if (loading && !queue) {
    return <Spinner label="Preparing QR poster..." />;
  }

  if (error && !queue) {
    return <ErrorMessage message={error.message} />;
  }

  return (
    <div className="stack-md">
      <div className="row-between no-print">
        <Link
          className="ui-btn ui-btn--secondary"
          to={`/staff/queues/${encodeURIComponent(queueId)}`}
        >
          Back to queue
        </Link>
        <div className="row-between">
          <Button variant="secondary" onClick={handleDownloadPng}>
            Download PNG
          </Button>
          <Button variant="primary" onClick={() => window.print()}>
            Print poster
          </Button>
        </div>
      </div>

      <article className="poster-sheet">
        <span className="ui-eyebrow">{queue.orgName}</span>
        <h1 style={{ margin: 0, fontSize: "2.35rem" }}>{queue.name}</h1>
        <p style={{ margin: 0, fontSize: "1.25rem", fontWeight: 600 }}>
          Scan to join the queue — no app needed
        </p>

        <div className="poster-steps" aria-label="How to scan">
          <span className="ui-badge ui-badge--neutral">1. Open phone camera</span>
          <span className="ui-badge ui-badge--neutral">2. Point at QR code</span>
          <span className="ui-badge ui-badge--info">3. Track live turn</span>
        </div>

        <div className="poster-qr-frame" ref={qrWrapRef}>
          <QRCodeCanvas
            value={joinUrl}
            size={260}
            level="M"
            includeMargin
            aria-label={`QR code to join ${queue.name}`}
          />
        </div>

        <div className="stack-sm" style={{ alignItems: "center" }}>
          <p className="ui-hint" style={{ margin: 0 }}>
            Or open this link on your phone (Queue code: <strong>{queue.queueId}</strong>):
          </p>
          <p className="poster-code">{joinUrl}</p>
        </div>
      </article>
    </div>
  );
}
