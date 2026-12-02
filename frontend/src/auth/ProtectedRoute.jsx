import { Navigate, useLocation } from "react-router-dom";
import { Spinner } from "../components/Spinner";
import { useAuth } from "./AuthContext";

export function ProtectedRoute({ children }) {
  const { user, loading } = useAuth();
  const location = useLocation();

  if (loading) {
    return <Spinner label="Checking sign-in..." />;
  }

  if (!user) {
    return <Navigate to="/staff/login" state={{ from: location.pathname }} replace />;
  }

  return children;
}
