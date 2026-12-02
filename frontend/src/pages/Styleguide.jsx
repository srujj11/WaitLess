import { Button } from "../components/Button";
import { Card } from "../components/Card";
import { ErrorMessage } from "../components/ErrorMessage";
import { Spinner } from "../components/Spinner";
import { StatusBadge } from "../components/StatusBadge";
import { Toast } from "../components/Toast";

export function Styleguide() {
  return (
    <div className="stack-md">
      <h1>WaitLess Styleguide</h1>
      <Card className="stack-sm">
        <h2>Buttons</h2>
        <div className="row-between">
          <Button variant="primary">Primary</Button>
          <Button variant="secondary">Secondary</Button>
          <Button variant="danger">Danger</Button>
          <Button loading>Loading</Button>
        </div>
      </Card>
      <Card className="stack-sm">
        <h2>Status Badges</h2>
        <div className="row-between">
          <StatusBadge status="WAITING" />
          <StatusBadge status="CALLED" />
          <StatusBadge status="SERVING" />
          <StatusBadge status="SKIPPED" />
          <StatusBadge status="COMPLETED" />
          <StatusBadge status="CANCELLED" />
          <StatusBadge status="OPEN" />
          <StatusBadge status="PAUSED" />
          <StatusBadge status="CLOSED" />
        </div>
      </Card>
      <Card className="stack-sm">
        <h2>Feedback</h2>
        <Spinner label="Fetching queue..." />
        <Toast tone="warn" title="Queue paused" message="Existing tokens continue." />
        <ErrorMessage message="Network unreachable" onRetry={() => {}} />
      </Card>
    </div>
  );
}
