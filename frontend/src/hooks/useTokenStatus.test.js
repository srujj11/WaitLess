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
});
