import { act, renderHook } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { useTurnAlerts } from "./useTurnAlerts";

function makeFakeNotification(initialPerm = "granted") {
  const instances = [];
  class FakeNotification {
    static permission = initialPerm;
    static requestPermission = vi.fn(async () => {
      FakeNotification.permission = initialPerm === "default" ? "granted" : initialPerm;
      return FakeNotification.permission;
    });

    constructor(title, options) {
      this.title = title;
      this.options = options;
      instances.push(this);
    }
  }
  return { FakeNotification, instances };
}

describe("useTurnAlerts", () => {
  beforeEach(() => {
    window.localStorage.clear();
    document.title = "A-004 (WAITING) — WaitLess";
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("never requests notification permission on mount and asks only on user toggle", async () => {
    const { FakeNotification } = makeFakeNotification("default");
    const { result } = renderHook(() =>
      useTurnAlerts(
        { tokenId: "tok_1", displayCode: "A-004", status: "WAITING", position: 6 },
        { NotificationImpl: FakeNotification, vibrateFn: vi.fn(), chimeFn: vi.fn() }
      )
    );

    expect(FakeNotification.requestPermission).not.toHaveBeenCalled();
    expect(result.current.enabled).toBe(false);

    await act(async () => {
      await result.current.toggleAlerts();
    });

    expect(FakeNotification.requestPermission).toHaveBeenCalledTimes(1);
    expect(result.current.enabled).toBe(true);
    expect(JSON.parse(window.localStorage.getItem("waitless_turn_alerts_prefs"))).toEqual({
      enabled: true,
      threshold: 3,
    });
  });

  it("fires near-turn alert once when reaching threshold and fires called alert once", async () => {
    window.localStorage.setItem(
      "waitless_turn_alerts_prefs",
      JSON.stringify({ enabled: true, threshold: 3 })
    );
    const { FakeNotification, instances } = makeFakeNotification("granted");
    const vibrateFn = vi.fn();
    const chimeFn = vi.fn();

    const { rerender } = renderHook(
      ({ token }) =>
        useTurnAlerts(token, {
          NotificationImpl: FakeNotification,
          vibrateFn,
          chimeFn,
        }),
      {
        initialProps: {
          token: {
            tokenId: "tok_1",
            displayCode: "A-004",
            queueName: "Dr. Rao",
            status: "WAITING",
            position: 6, // 5 ahead -> above threshold
          },
        },
      }
    );

    expect(instances).toHaveLength(0);

    // Position drops to 4 -> 3 people ahead -> triggers near-turn alert once
    rerender({
      token: {
        tokenId: "tok_1",
        displayCode: "A-004",
        queueName: "Dr. Rao",
        status: "WAITING",
        position: 4,
      },
    });
    expect(instances).toHaveLength(1);
    expect(instances[0].title).toContain("Almost your turn");
    expect(chimeFn).toHaveBeenCalledTimes(1);
    expect(vibrateFn).toHaveBeenCalledTimes(1);

    // Further refreshes while still WAITING do NOT re-fire near-turn alert
    rerender({
      token: {
        tokenId: "tok_1",
        displayCode: "A-004",
        queueName: "Dr. Rao",
        status: "WAITING",
        position: 2,
      },
    });
    expect(instances).toHaveLength(1);

    // Transition to CALLED fires called alert once
    rerender({
      token: {
        tokenId: "tok_1",
        displayCode: "A-004",
        queueName: "Dr. Rao",
        status: "CALLED",
        position: 0,
      },
    });
    expect(instances).toHaveLength(2);
    expect(instances[1].title).toContain("It's your turn");

    // Polling refresh while still CALLED does not re-fire
    rerender({
      token: {
        tokenId: "tok_1",
        displayCode: "A-004",
        queueName: "Dr. Rao",
        status: "CALLED",
        position: 0,
      },
    });
    expect(instances).toHaveLength(2);
  });

  it("falls back to on-screen banner when Notification permission is denied", () => {
    window.localStorage.setItem(
      "waitless_turn_alerts_prefs",
      JSON.stringify({ enabled: true, threshold: 2 })
    );
    const { FakeNotification } = makeFakeNotification("denied");

    const { result } = renderHook(() =>
      useTurnAlerts(
        {
          tokenId: "tok_2",
          displayCode: "A-005",
          queueName: "Dental",
          status: "WAITING",
          position: 2,
        },
        { NotificationImpl: FakeNotification, vibrateFn: vi.fn(), chimeFn: vi.fn() }
      )
    );

    expect(result.current.fallbackAlert).toEqual({
      title: "Almost your turn (A-005)",
      message: "1 person ahead of you.",
    });
  });
});
