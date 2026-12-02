import { fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import * as visitorApi from "../api/visitorApi";
import { DisplayBoardPage } from "./DisplayBoardPage";

describe("DisplayBoardPage", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("displays NOW SERVING and Next up codes only, with chime muted by default", async () => {
    vi.spyOn(visitorApi, "getQueue").mockResolvedValue({
      queueId: "demo-clinic",
      name: "Dr. Rao",
      orgName: "City Clinic",
      status: "OPEN",
      nowServing: "A-003",
      nextUp: ["A-004", "A-005", "A-006", "A-007"],
      waitingCount: 4,
    });

    render(
      <MemoryRouter initialEntries={["/board/demo-clinic"]}>
        <Routes>
          <Route path="/board/:queueId" element={<DisplayBoardPage />} />
        </Routes>
      </MemoryRouter>
    );

    expect(await screen.findByText("A-003")).toBeInTheDocument();
    expect(screen.getByText("NOW SERVING")).toBeInTheDocument();
    expect(screen.getByText("A-004")).toBeInTheDocument();
    expect(screen.getByText("A-005")).toBeInTheDocument();
    expect(screen.getByText("A-006")).toBeInTheDocument();
    expect(screen.queryByText("A-007")).not.toBeInTheDocument();

    const soundBtn = screen.getByRole("button", { name: "Enable chime" });
    expect(soundBtn).toHaveAttribute("aria-pressed", "false");
    fireEvent.click(soundBtn);
    expect(
      screen.getByRole("button", { name: "Mute chime" })
    ).toHaveAttribute("aria-pressed", "true");
  });
});
