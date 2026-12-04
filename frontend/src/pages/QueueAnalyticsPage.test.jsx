import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import * as staffApi from "../api/staffApi";
import * as visitorApi from "../api/visitorApi";
import { AuthProvider } from "../auth/AuthContext";
import { QueueAnalyticsPage } from "./QueueAnalyticsPage";

function renderAnalytics(initialEntry = "/staff/queues/demo-clinic/analytics") {
  window.localStorage.setItem(
    "waitless_dev_user",
    JSON.stringify({ userId: "dev-staff-1", label: "Demo Staff" })
  );
  return render(
    <AuthProvider>
      <MemoryRouter initialEntries={[initialEntry]}>
        <Routes>
          <Route
            path="/staff/queues/:queueId/analytics"
            element={<QueueAnalyticsPage />}
          />
        </Routes>
      </MemoryRouter>
    </AuthProvider>
  );
}

describe("QueueAnalyticsPage", () => {
  beforeEach(() => {
    window.localStorage.clear();
    if (!globalThis.ResizeObserver) {
      globalThis.ResizeObserver = class {
        observe() {}
        unobserve() {}
        disconnect() {}
      };
    }
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("renders KPI cards, accessible tables, range selector, and CSV download", async () => {
    vi.spyOn(visitorApi, "getQueue").mockResolvedValue({
      queueId: "demo-clinic",
      name: "Dr. Rao [DEMO DATA]",
      orgName: "City Clinic",
      status: "OPEN",
    });
    const analyticsSpy = vi
      .spyOn(staffApi, "getQueueAnalytics")
      .mockResolvedValue({
        days: 7,
        timezone: "Asia/Kolkata",
        peakHours: [10],
        totals: {
          queueDate: "TOTAL",
          total: 20,
          served: 17,
          skipped: 2,
          cancelled: 1,
          noShowRate: 10.0,
          waitStats: { count: 19, avgMinutes: 8.5, medianMinutes: 8.0, p90Minutes: 15.2 },
          serviceStats: { count: 17, avgMinutes: 4.5, medianMinutes: 4.0, p90Minutes: 7.0 },
        },
        daily: [
          {
            queueDate: "2026-05-01",
            total: 20,
            served: 17,
            skipped: 2,
            cancelled: 1,
            noShowRate: 10.0,
            waitStats: { count: 19, avgMinutes: 8.5, medianMinutes: 8.0, p90Minutes: 15.2 },
            serviceStats: { count: 17, avgMinutes: 4.5, medianMinutes: 4.0, p90Minutes: 7.0 },
          },
        ],
        hourly: Array.from({ length: 24 }, (_, hour) => ({
          hour,
          count: hour === 10 ? 9 : 0,
        })),
        tokens: [
          {
            tokenId: "tok_1",
            queueDate: "2026-05-01",
            displayCode: "A-001",
            status: "COMPLETED",
            isPriority: false,
            createdAt: "2026-05-01T04:30:00+00:00",
            calledAt: "2026-05-01T04:38:00+00:00",
            startedAt: "2026-05-01T04:38:00+00:00",
            completedAt: "2026-05-01T04:42:00+00:00",
            waitMinutes: 8,
            serviceMinutes: 4,
          },
        ],
      });

    renderAnalytics();

    expect(
      await screen.findByRole("heading", { name: "Dr. Rao [DEMO DATA]" })
    ).toBeInTheDocument();
    expect(screen.getByText(/SYNTHETIC DEMO DATA/i)).toBeInTheDocument();
    expect(screen.getByText("8.5 min")).toBeInTheDocument();
    expect(screen.getByText("15.2 min")).toBeInTheDocument();
    expect(screen.getByText("4.5 min")).toBeInTheDocument();
    expect(screen.getByText("10%")).toBeInTheDocument();
    expect(screen.getByText(/Peak hour\(s\): 10:00/i)).toBeInTheDocument();

    // CSV download without errors
    const originalCreateObjectURL = URL.createObjectURL;
    const originalRevokeObjectURL = URL.revokeObjectURL;
    URL.createObjectURL = vi.fn().mockReturnValue("blob:csv-test");
    URL.revokeObjectURL = vi.fn();
    const clickSpy = vi
      .spyOn(HTMLAnchorElement.prototype, "click")
      .mockImplementation(() => {});

    fireEvent.click(screen.getByRole("button", { name: /download csv/i }));
    expect(URL.createObjectURL).toHaveBeenCalledTimes(1);
    expect(clickSpy).toHaveBeenCalledTimes(1);
    expect(URL.revokeObjectURL).toHaveBeenCalledTimes(1);
    URL.createObjectURL = originalCreateObjectURL;
    URL.revokeObjectURL = originalRevokeObjectURL;

    // Switch range to 3 days
    fireEvent.click(screen.getByRole("button", { name: "3 days" }));
    await waitFor(() => {
      expect(analyticsSpy).toHaveBeenLastCalledWith(
        "demo-clinic",
        3,
        expect.any(Object)
      );
    });
  });

  it("shows empty state when no tokens exist in range", async () => {
    vi.spyOn(visitorApi, "getQueue").mockResolvedValue({
      queueId: "demo-clinic",
      name: "Quiet Desk",
      orgName: "City Clinic",
      status: "OPEN",
    });
    vi.spyOn(staffApi, "getQueueAnalytics").mockResolvedValue({
      days: 7,
      timezone: "Asia/Kolkata",
      peakHours: [],
      totals: {
        queueDate: "TOTAL",
        total: 0,
        served: 0,
        skipped: 0,
        cancelled: 0,
        noShowRate: 0,
        waitStats: { count: 0, avgMinutes: 0, medianMinutes: 0, p90Minutes: 0 },
        serviceStats: { count: 0, avgMinutes: 0, medianMinutes: 0, p90Minutes: 0 },
      },
      daily: [],
      hourly: [],
      tokens: [],
    });

    renderAnalytics();

    expect(
      await screen.findByRole("heading", { name: "Not enough data yet" })
    ).toBeInTheDocument();
  });
});
