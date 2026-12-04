const HEARTBEAT_MS = 30000;
const BASE_RETRY_MS = 1000;
const MAX_RETRY_MS = 30000;

export function getWsBaseUrl() {
  return (import.meta.env.VITE_WS_URL || "").trim();
}

export function connectionLabel(connectionMode) {
  if (connectionMode === "live") {
    return "● Live";
  }
  if (connectionMode === "reconnecting") {
    return "○ Reconnecting";
  }
  return "○ Polling";
}

export function buildWsUrl(baseUrl, { queueId, tokenId } = {}) {
  const url = new URL(baseUrl);
  if (queueId) {
    url.searchParams.set("queueId", queueId);
  }
  if (tokenId) {
    url.searchParams.set("tokenId", tokenId);
  }
  return url.toString();
}

export function computeReconnectDelayMs(attempt, randomFn = Math.random) {
  const exponential = Math.min(MAX_RETRY_MS, BASE_RETRY_MS * 2 ** attempt);
  const jitterFactor = 0.8 + randomFn() * 0.4;
  return Math.round(exponential * jitterFactor);
}

export class RealtimeClient {
  constructor({
    url,
    queueId,
    tokenId = null,
    onEvent = () => {},
    onStatusChange = () => {},
    WebSocketImpl = globalThis.WebSocket,
    randomFn = Math.random,
  }) {
    this.url = url;
    this.queueId = queueId;
    this.tokenId = tokenId;
    this.onEvent = onEvent;
    this.onStatusChange = onStatusChange;
    this.WebSocketImpl = WebSocketImpl;
    this.randomFn = randomFn;

    this.socket = null;
    this.attempt = 0;
    this.closed = false;
    this.heartbeatTimer = null;
    this.reconnectTimer = null;
  }

  connect() {
    if (!this.url || !this.WebSocketImpl || this.closed) {
      return;
    }
    this._clearReconnectTimer();
    this._clearHeartbeat();
    this.onStatusChange("connecting");

    const ws = new this.WebSocketImpl(
      buildWsUrl(this.url, { queueId: this.queueId, tokenId: this.tokenId })
    );
    this.socket = ws;

    ws.onopen = () => {
      if (this.closed || this.socket !== ws) {
        return;
      }
      this.attempt = 0;
      this.onStatusChange("open");
      this._send({
        action: "subscribe",
        queueId: this.queueId,
        ...(this.tokenId ? { tokenId: this.tokenId } : {}),
      });
      this.heartbeatTimer = setInterval(() => {
        this._send({ action: "ping" });
      }, HEARTBEAT_MS);
    };

    ws.onmessage = (event) => {
      if (this.closed || this.socket !== ws) {
        return;
      }
      try {
        const parsed = JSON.parse(event.data);
        this.onEvent(parsed);
      } catch {
        // Ignore malformed frames
      }
    };

    ws.onerror = () => {
      // onclose handles reconnect scheduling
    };

    ws.onclose = () => {
      if (this.socket === ws) {
        this.socket = null;
      }
      this._clearHeartbeat();
      if (this.closed) {
        this.onStatusChange("closed");
        return;
      }
      const delayMs = computeReconnectDelayMs(this.attempt, this.randomFn);
      this.attempt += 1;
      this.onStatusChange("reconnecting");
      this.reconnectTimer = setTimeout(() => {
        this.connect();
      }, delayMs);
    };
  }

  close() {
    this.closed = true;
    this._clearHeartbeat();
    this._clearReconnectTimer();
    if (this.socket) {
      try {
        this.socket.close();
      } catch {
        // Ignore close errors
      }
      this.socket = null;
    }
    this.onStatusChange("closed");
  }

  _send(payload) {
    if (this.socket && this.socket.readyState === 1) {
      this.socket.send(JSON.stringify(payload));
    }
  }

  _clearHeartbeat() {
    if (this.heartbeatTimer !== null) {
      clearInterval(this.heartbeatTimer);
      this.heartbeatTimer = null;
    }
  }

  _clearReconnectTimer() {
    if (this.reconnectTimer !== null) {
      clearTimeout(this.reconnectTimer);
      this.reconnectTimer = null;
    }
  }
}
