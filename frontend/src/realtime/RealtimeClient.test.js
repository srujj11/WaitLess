import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import {
  RealtimeClient,
  buildWsUrl,
  computeReconnectDelayMs,
  connectionLabel,
} from "./RealtimeClient";

class FakeWebSocket {
  static instances = [];

  constructor(url) {
    this.url = url;
    this.readyState = 0;
    this.sent = [];
    this.closed = false;
    FakeWebSocket.instances.push(this);
  }

  send(data) {
    this.sent.push(JSON.parse(data));
  }

  close() {
    this.closed = true;
    this.readyState = 3;
    this.onclose?.();
  }

  triggerOpen() {
    this.readyState = 1;
    this.onopen?.();
  }

  triggerMessage(payload) {
    this.onmessage?.({ data: JSON.stringify(payload) });
  }

  triggerClose() {
    this.readyState = 3;
    this.onclose?.();
  }
}

describe("RealtimeClient", () => {
  beforeEach(() => {
    FakeWebSocket.instances = [];
    vi.useFakeTimers();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it("connects, subscribes, forwards queue updates, and sends 30s pings", () => {
    const events = [];
    const statuses = [];
    const client = new RealtimeClient({
      url: "wss://ws.example.com/dev",
      queueId: "q_1",
      tokenId: "tok_9",
      onEvent: (e) => events.push(e),
      onStatusChange: (s) => statuses.push(s),
      WebSocketImpl: FakeWebSocket,
    });

    client.connect();
    expect(FakeWebSocket.instances).toHaveLength(1);
    const ws = FakeWebSocket.instances[0];
    expect(ws.url).toBe(
      "wss://ws.example.com/dev?queueId=q_1&tokenId=tok_9"
    );

    ws.triggerOpen();
    expect(ws.sent).toEqual([
      { action: "subscribe", queueId: "q_1", tokenId: "tok_9" },
    ]);

    ws.triggerMessage({ type: "queue_updated", queueId: "q_1", reason: "token_called" });
    expect(events).toEqual([
      { type: "queue_updated", queueId: "q_1", reason: "token_called" },
    ]);

    vi.advanceTimersByTime(30000);
    expect(ws.sent).toEqual([
      { action: "subscribe", queueId: "q_1", tokenId: "tok_9" },
      { action: "ping" },
    ]);
    expect(statuses).toEqual(["connecting", "open"]);

    client.close();
    expect(statuses[statuses.length - 1]).toBe("closed");
  });

  it("reconnects with exponential backoff and stops after close()", () => {
    const statuses = [];
    const client = new RealtimeClient({
      url: "wss://ws.example.com/dev",
      queueId: "q_1",
      onStatusChange: (s) => statuses.push(s),
      WebSocketImpl: FakeWebSocket,
      randomFn: () => 0.5, // jitterFactor = 1.0
    });

    client.connect();
    FakeWebSocket.instances[0].triggerClose();
    expect(statuses).toContain("reconnecting");

    // Attempt 0 -> 1000ms
    vi.advanceTimersByTime(999);
    expect(FakeWebSocket.instances).toHaveLength(1);
    vi.advanceTimersByTime(1);
    expect(FakeWebSocket.instances).toHaveLength(2);

    // Attempt 1 -> 2000ms
    FakeWebSocket.instances[1].triggerClose();
    vi.advanceTimersByTime(1999);
    expect(FakeWebSocket.instances).toHaveLength(2);
    vi.advanceTimersByTime(1);
    expect(FakeWebSocket.instances).toHaveLength(3);

    // Opening resets backoff; manual close does not reconnect
    FakeWebSocket.instances[2].triggerOpen();
    client.close();
    vi.advanceTimersByTime(60000);
    expect(FakeWebSocket.instances).toHaveLength(3);
  });

  it("caps reconnect delay and formats connection labels", () => {
    expect(computeReconnectDelayMs(10, () => 0.5)).toBe(30000);
    expect(buildWsUrl("wss://ws.example.com/dev", { queueId: "q_1" })).toBe(
      "wss://ws.example.com/dev?queueId=q_1"
    );
    expect(connectionLabel("live")).toBe("● Live");
    expect(connectionLabel("reconnecting")).toBe("○ Reconnecting");
    expect(connectionLabel("polling")).toBe("○ Polling");
  });
});
