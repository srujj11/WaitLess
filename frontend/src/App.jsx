import { Route, Routes } from "react-router-dom";
import { AuthProvider } from "./auth/AuthContext";
import { ProtectedRoute } from "./auth/ProtectedRoute";
import { Layout } from "./components/Layout";
import { DisplayBoardPage } from "./pages/DisplayBoardPage";
import { Home } from "./pages/Home";
import { NotFound } from "./pages/NotFound";
import { QueueAnalyticsPage } from "./pages/QueueAnalyticsPage";
import { QueueFormPage } from "./pages/QueueFormPage";
import { QueueJoinPage } from "./pages/QueueJoinPage";
import { QueuePosterPage } from "./pages/QueuePosterPage";
import { StaffControlPanelPage } from "./pages/StaffControlPanelPage";
import { StaffDashboardPage } from "./pages/StaffDashboardPage";
import { StaffLoginPage } from "./pages/StaffLoginPage";
import { Styleguide } from "./pages/Styleguide";
import { TokenPage } from "./pages/TokenPage";

function AppShell() {
  return (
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
              <StaffDashboardPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/staff/queues/new"
          element={
            <ProtectedRoute>
              <QueueFormPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/staff/queues/:queueId"
          element={
            <ProtectedRoute>
              <StaffControlPanelPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/staff/queues/:queueId/edit"
          element={
            <ProtectedRoute>
              <QueueFormPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/staff/queues/:queueId/poster"
          element={
            <ProtectedRoute>
              <QueuePosterPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/staff/queues/:queueId/analytics"
          element={
            <ProtectedRoute>
              <QueueAnalyticsPage />
            </ProtectedRoute>
          }
        />
        {import.meta.env.DEV && (
          <Route path="/styleguide" element={<Styleguide />} />
        )}
        <Route path="*" element={<NotFound />} />
      </Routes>
    </Layout>
  );
}

export function App() {
  return (
    <AuthProvider>
      <Routes>
        <Route path="/board/:queueId" element={<DisplayBoardPage />} />
        <Route path="*" element={<AppShell />} />
      </Routes>
    </AuthProvider>
  );
}

export default App;
