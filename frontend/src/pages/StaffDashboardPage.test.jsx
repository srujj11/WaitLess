import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import * as staffApi from "../api/staffApi";
import * as visitorApi from "../api/visitorApi";
import { AuthProvider } from "../auth/AuthContext";
import { StaffDashboardPage } from "./StaffDashboardPage";

describe("StaffDashboardPage", () => {
  beforeEach(() => {
    window.localStorage.setItem("waitless_dev_staff_user", "dev-staff-1");
  });

  afterEach(() => {
    window.localStorage.clear();
    vi.restoreAllMocks();
  });

  it("renders empty state when staff has no queues", async () => {
    vi.spyOn(staffApi, "listMyQueues").mockResolvedValueOnce({ queues: [] });

    render(
      <AuthProvider modeOverride="dev">
        <MemoryRouter>
          <StaffDashboardPage />
        </MemoryRouter>
      </AuthProvider>
    );

    expect(await screen.findByText("No queues yet")).toBeInTheDocument();
  });

  it("renders queue cards with status and waiting counts", async () => {
    vi.spyOn(staffApi, "listMyQueues").mockResolvedValueOnce({
      queues: [
        {
          queueId: "demo-clinic",
          name: "Dr. Rao",
          orgName: "City Clinic",
          prefix: "A",
          status: "OPEN",
        },
      ],
    });
    vi.spyOn(visitorApi, "getQueue").mockResolvedValueOnce({
      queueId: "demo-clinic",
      waitingCount: 4,
    });

    render(
      <AuthProvider modeOverride="dev">
        <MemoryRouter>
          <StaffDashboardPage />
        </MemoryRouter>
      </AuthProvider>
    );

    expect(await screen.findByText("Dr. Rao")).toBeInTheDocument();
    expect(screen.getByText("Open")).toBeInTheDocument();
    expect(screen.getByText("4")).toBeInTheDocument();
  });
});
