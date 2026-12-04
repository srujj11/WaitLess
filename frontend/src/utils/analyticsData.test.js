import { describe, expect, it } from "vitest";
import {
  mapDailyOutcomesData,
  mapDailyWaitData,
  mapHourlyChartData,
  tokensToCsv,
} from "./analyticsData";

describe("analyticsData mapping and CSV export", () => {
  const sampleAnalytics = {
    days: 2,
    peakHours: [10],
    hourly: Array.from({ length: 24 }, (_, hour) => ({
      hour,
      count: hour === 10 ? 7 : hour === 9 ? 4 : 0,
    })),
    daily: [
      {
        queueDate: "2026-05-01",
        served: 10,
        skipped: 2,
        cancelled: 1,
        waitStats: { avgMinutes: 8.5, p90Minutes: 14.0 },
      },
      {
        queueDate: "2026-05-02",
        served: 12,
        skipped: 1,
        cancelled: 0,
        waitStats: { avgMinutes: 6.0, p90Minutes: 11.5 },
      },
    ],
  };

  it("maps hourly, daily wait, and daily outcome series cleanly", () => {
    const hourly = mapHourlyChartData(sampleAnalytics);
    expect(hourly.length).toBe(11); // hours 8..18
    const peak = hourly.find((h) => h.hour === 10);
    expect(peak).toEqual({ hour: 10, label: "10:00", count: 7, isPeak: true });

    expect(mapDailyWaitData(sampleAnalytics)).toEqual([
      {
        queueDate: "2026-05-01",
        shortDate: "05-01",
        avgWaitMinutes: 8.5,
        p90WaitMinutes: 14.0,
      },
      {
        queueDate: "2026-05-02",
        shortDate: "05-02",
        avgWaitMinutes: 6.0,
        p90WaitMinutes: 11.5,
      },
    ]);

    expect(mapDailyOutcomesData(sampleAnalytics)).toEqual([
      {
        queueDate: "2026-05-01",
        shortDate: "05-01",
        served: 10,
        skipped: 2,
        cancelled: 1,
      },
      {
        queueDate: "2026-05-02",
        shortDate: "05-02",
        served: 12,
        skipped: 1,
        cancelled: 0,
      },
    ]);
  });

  it("generates CSV with token codes, times, and statuses without emails or names", () => {
    const csv = tokensToCsv([
      {
        displayCode: "A-001",
        queueDate: "2026-05-01",
        status: "COMPLETED",
        isPriority: true,
        createdAt: "2026-05-01T04:00:00+00:00",
        calledAt: "2026-05-01T04:05:00+00:00",
        startedAt: "2026-05-01T04:05:00+00:00",
        completedAt: "2026-05-01T04:09:00+00:00",
        waitMinutes: 5,
        serviceMinutes: 4,
        visitorEmail: "should-be-ignored@example.com",
        visitorName: "ShouldBeIgnored",
      },
    ]);

    const lines = csv.split("\n");
    expect(lines[0]).toBe(
      "Display Code,Date,Status,Priority,Created At,Called At,Started At,Completed At,Wait (min),Service (min)"
    );
    expect(lines[1]).toBe(
      "A-001,2026-05-01,COMPLETED,Yes,2026-05-01T04:00:00+00:00,2026-05-01T04:05:00+00:00,2026-05-01T04:05:00+00:00,2026-05-01T04:09:00+00:00,5,4"
    );
    expect(csv).not.toContain("should-be-ignored@example.com");
    expect(csv).not.toContain("ShouldBeIgnored");
  });
});
