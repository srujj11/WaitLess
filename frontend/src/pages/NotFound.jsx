import { Link } from "react-router-dom";
import { Card } from "../components/Card";

export function NotFound() {
  return (
    <Card className="stack-md" style={{ textAlign: "center", alignItems: "center" }}>
      <span className="ui-eyebrow">404</span>
      <h1 style={{ margin: 0 }}>Page not found</h1>
      <p className="ui-hint">We could not find that page or queue link.</p>
      <Link className="ui-btn ui-btn--primary" to="/?stay=1">
        Go back home
      </Link>
    </Card>
  );
}
