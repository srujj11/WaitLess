import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import App from "../App";

describe("Home page", () => {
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
});
