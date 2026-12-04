import { fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import * as visitorApi from "../api/visitorApi";
import { QueuePosterPage } from "./QueuePosterPage";

describe("QueuePosterPage", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("renders printable poster details, print action, and PNG download", async () => {
    vi.spyOn(visitorApi, "getQueue").mockResolvedValueOnce({
      queueId: "demo-clinic",
      name: "Dr. Rao OPD",
      orgName: "City Health Clinic",
      prefix: "A",
      status: "OPEN",
    });

    render(
      <MemoryRouter initialEntries={["/staff/queues/demo-clinic/poster"]}>
        <Routes>
          <Route
            path="/staff/queues/:queueId/poster"
            element={<QueuePosterPage />}
          />
        </Routes>
      </MemoryRouter>
    );

    expect(
      await screen.findByRole("heading", { name: "Dr. Rao OPD" })
    ).toBeInTheDocument();
    expect(screen.getByText("City Health Clinic")).toBeInTheDocument();
    expect(
      screen.getByText("Scan to join the queue — no app needed")
    ).toBeInTheDocument();
    expect(screen.getByText(/\/q\/demo-clinic$/i)).toBeInTheDocument();

    const printSpy = vi.spyOn(window, "print").mockImplementation(() => {});
    fireEvent.click(screen.getByRole("button", { name: /print poster/i }));
    expect(printSpy).toHaveBeenCalledTimes(1);

    const canvas = document.querySelector("canvas");
    expect(canvas).not.toBeNull();
    vi.spyOn(canvas, "toDataURL").mockReturnValue("data:image/png;base64,AAA=");
    const clickSpy = vi
      .spyOn(HTMLAnchorElement.prototype, "click")
      .mockImplementation(() => {});

    fireEvent.click(screen.getByRole("button", { name: /download png/i }));
    expect(clickSpy).toHaveBeenCalledTimes(1);
  });
});
