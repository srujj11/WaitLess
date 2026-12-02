import { Route, Routes } from "react-router-dom";
import { AuthProvider } from "./auth/AuthContext";
import { ProtectedRoute } from "./auth/ProtectedRoute";
import { Layout } from "./components/Layout";
import { Home } from "./pages/Home";
import { NotFound } from "./pages/NotFound";
import { QueueJoinPage } from "./pages/QueueJoinPage";
import { StaffLoginPage } from "./pages/StaffLoginPage";
import { Styleguide } from "./pages/Styleguide";
import { TokenPage } from "./pages/TokenPage";

function StaffDashboardPlaceholder() {
  return <h1>Staff Dashboard</h1>;
}

export function App() {
  return (
    <AuthProvider>
      <Layout>
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/q/:queueId" element={<QueueJoinPage />} />
          <Route path="/t/:tokenId" element={<TokenPage />} />
          <Route path="/staff/login" element={<StaffLoginPage />} />
          <Route
            path="/staff"
            element={
              <ProtectedRoute>
                <StaffDashboardPlaceholder />
              </ProtectedRoute>
            }
          />
          {import.meta.env.DEV && (
            <Route path="/styleguide" element={<Styleguide />} />
          )}
          <Route path="*" element={<NotFound />} />
        </Routes>
      </Layout>
    </AuthProvider>
  );
}

export default App;
