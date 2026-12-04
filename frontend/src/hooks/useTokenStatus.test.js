import { act, renderHook } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import * as visitorApi from "../api/visitorApi";
import { useTokenStatus } from "./useTokenStatus";

describe("useTokenStatus", () => {
  beforeEach(() => {
    vi.useFakeTimers();
    Object.defineProperty(document, "visibilityState", {
      configurable: true,
      value: "visible",
    });
  });

  afterEach(() => {
    vi.useRealTimers();
    vi.restoreAllMocks();
  });

  it("polls every 5 seconds and stops when token completes", async () => {
    const getTokenSpy = vi
      .spyOn(visitorApi, "getToken")
      .mockResolvedValueOnce({ tokenId: "tok_1", status: "WAITING", position: 2 })
      .mockResolvedValueOnce({ tokenId: "tok_1", status: "CALLED", position: 0 })
      .mockResolvedValueOnce({ tokenId: "tok_1", status: "COMPLETED", position: 0 });

    const { result } = renderHook(() => useTokenStatus("tok_1"));

    await act(async () => {
      await Promise.resolve();
    });
    expect(result.current.loading).toBe(false);
    expect(result.current.connectionMode).toBe("polling");
    expect(result.current.data.status).toBe("WAITING");

    await act(async () => {
      await vi.advanceTimersByTimeAsync(5000);
    });
    expect(result.current.data.status).toBe("CALLED");

    await act(async () => {
      await vi.advanceTimersByTimeAsync(5000);
    });
    expect(result.current.data.status).toBe("COMPLETED");
    expect(getTokenSpy).toHaveBeenCalledTimes(3);

    // No further polls once COMPLETED
    await act(async () => {
      await vi.advanceTimersByTimeAsync(15000);
    });
    expect(getTokenSpy).toHaveBeenCalledTimes(3);
  });

  it("pauses polling while tab is hidden and refreshes when visible again", async () => {
    const getTokenSpy = vi
      .spyOn(visitorApi, "getToken")
      .mockResolvedValue({ tokenId: "tok_1", status: "WAITING", position: 1 });

    renderHook(() => useTokenStatus("tok_1"));
    await act(async () => {
      await Promise.resolve();
    });
    expect(getTokenSpy).toHaveBeenCalledTimes(1);

    Object.defineProperty(document, "visibilityState", {
      configurable: true,
      value: "hidden",
    });
    act(() => {
      document.dispatchEvent(new Event("visibilitychange"));
    });

    await act(async () => {
      await vi.advanceTimersByTimeAsync(15000);
    });
    expect(getTokenSpy).toHaveBeenCalledTimes(1);

    Object.defineProperty(document, "visibilityState", {
      configurable: true,
      value: "visible",
    });
    await act(async () => {
      document.dispatchEvent(new Event("visibilitychange"));
      await Promise.resolve();
    });
    expect(getTokenSpy).toHaveBeenCalledTimes(2);
  });

  it("uses WebSocket live updates with 60s safety poll when wsUrl is provided", async () => {
    const sockets = [];
    class MockWs {
      constructor(url) {
        this.url = url;
        this.readyState = 0;
        sockets.push(this);
      }
      send() {}
      close() {
        this.readyState = 3;
        this.onclose?.();
      }
      open() {
        this.readyState = 1;
        this.onopen?.();
      }
      push(payload) {
        this.onmessage?.({ data: JSON.stringify(payload) });
      }
    }

    const getTokenSpy = vi
      .spyOn(visitorApi, "getToken")
      .mockResolvedValue({
        tokenId: "tok_1",
        queueId: "q_1",
        status: "WAITING",
        position: 2,
      });

    const { result } = renderHook(() =>
      useTokenStatus("tok_1", {
        wsUrl: "wss://ws.example.com/dev",
        WebSocketImpl: MockWs,
      })
    );

    await act(async () => {
      await Promise.resolve();
    });
    expect(sockets).toHaveLength(1);
    expect(result.current.connectionMode).toBe("reconnecting");

    act(() => {
      sockets[0].open();
    });
    expect(result.current.connectionMode).toBe("live");

    // 5 seconds should NOT poll while socket is open (uses 60s safety interval)
    await act(async () => {
      await vi.advanceTimersByTimeAsync(10000);
    });
    expect(getTokenSpy).toHaveBeenCalledTimes(1);

    // Server push refreshes immediately
    await act(async () => {
      sockets[0].push({ type: "queue_updated", queueId: "q_1", reason: "token_called" });
      await Promise.resolve();
    });
    expect(getTokenSpy).toHaveBeenCalledTimes(2);

    // 60 seconds safety poll still runs
    await act(async () => {
      await vi.advanceTimersByTimeAsync(60000);
    });
    expect(getTokenSpy).toHaveBeenCalledTimes(3);
  });
});
