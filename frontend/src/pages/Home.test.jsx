import { fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import App from "../App";
import { Home } from "./Home";

describe("Home page", () => {
  beforeEach(() => {
    window.localStorage.clear();
  });

  it("renders the WaitLess heading and description", () => {
    render(
      <MemoryRouter initialEntries={["/"]}>
        <App />
      </MemoryRouter>
    );

    expect(
      screen.getByRole("heading", { name: "WaitLess" })
    ).toBeInTheDocument();
    expect(screen.getByText(/skip the physical line/i)).toBeInTheDocument();
  });

  it("validates empty queue code and navigates when submitted", () => {
    render(
      <MemoryRouter initialEntries={["/"]}>
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/q/:queueId" element={<div>Queue target</div>} />
        </Routes>
      </MemoryRouter>
    );

    fireEvent.click(screen.getByRole("button", { name: "Open Queue" }));
    expect(screen.getByRole("alert")).toHaveTextContent(/enter a queue code/i);

    fireEvent.change(screen.getByLabelText("Enter queue code"), {
      target: { value: "demo-clinic" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Open Queue" }));
    expect(screen.getByText("Queue target")).toBeInTheDocument();
  });
});
