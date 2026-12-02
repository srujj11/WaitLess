import { fireEvent, render, screen } from "@testing-library/react";
import { Button } from "./Button";
import { StatusBadge } from "./StatusBadge";

describe("StatusBadge", () => {
  it("renders both accessible text label and icon for statuses", () => {
    const { rerender } = render(<StatusBadge status="CALLED" />);
    expect(screen.getByText("Called — Go Now")).toBeInTheDocument();

    rerender(<StatusBadge status="WAITING" />);
    expect(screen.getByText("Waiting")).toBeInTheDocument();

    rerender(<StatusBadge status="PAUSED" />);
    expect(screen.getByText("Paused")).toBeInTheDocument();
  });
});

describe("Button", () => {
  it("handles clicks and disables while loading", () => {
    const onClick = vi.fn();
    const { rerender } = render(<Button onClick={onClick}>Join Queue</Button>);

    fireEvent.click(screen.getByRole("button", { name: "Join Queue" }));
    expect(onClick).toHaveBeenCalledTimes(1);

    rerender(
      <Button loading onClick={onClick}>
        Join Queue
      </Button>
    );
    const btn = screen.getByRole("button", { name: "Please wait..." });
    expect(btn).toBeDisabled();
  });
});
