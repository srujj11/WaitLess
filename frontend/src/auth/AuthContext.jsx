import { createContext, useCallback, useContext, useMemo, useState } from "react";

const DEV_USER_STORAGE_KEY = "waitless_dev_staff_user";

const AuthContext = createContext(null);

function getConfiguredAuthMode() {
  const mode = (import.meta.env.VITE_AUTH_MODE || "dev").trim().toLowerCase();
  return mode === "cognito" ? "cognito" : "dev";
}

function readStoredDevUser() {
  try {
    const raw = window.localStorage.getItem(DEV_USER_STORAGE_KEY);
    return raw ? { id: raw, name: raw } : null;
  } catch {
    return null;
  }
}

export function AuthProvider({ children, modeOverride }) {
  const authMode = modeOverride || getConfiguredAuthMode();
  const [user, setUser] = useState(() =>
    authMode === "dev" ? readStoredDevUser() : null
  );
  const [loading] = useState(false);

  const login = useCallback(
    async ({ username }) => {
      if (authMode === "cognito") {
        throw new Error(
          "Cognito authentication will be connected in Phase 5."
        );
      }
      const cleanId = (username || "").trim();
      if (!cleanId) {
        throw new Error("Please enter a staff ID (for example: dev-staff-1).");
      }
      try {
        window.localStorage.setItem(DEV_USER_STORAGE_KEY, cleanId);
      } catch {
        // Ignore storage errors
      }
      const nextUser = { id: cleanId, name: cleanId };
      setUser(nextUser);
      return nextUser;
    },
    [authMode]
  );

  const logout = useCallback(() => {
    if (authMode === "dev") {
      try {
        window.localStorage.removeItem(DEV_USER_STORAGE_KEY);
      } catch {
        // Ignore storage errors
      }
    }
    setUser(null);
  }, [authMode]);

  const getAuthHeaders = useCallback(() => {
    if (!user) {
      return {};
    }
    if (authMode === "dev") {
      return { "X-Dev-User": user.id };
    }
    return {};
  }, [authMode, user]);

  const value = useMemo(
    () => ({
      user,
      authMode,
      loading,
      login,
      logout,
      getAuthHeaders,
    }),
    [user, authMode, loading, login, logout, getAuthHeaders]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

// eslint-disable-next-line react-refresh/only-export-components
export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside an AuthProvider");
  }
  return ctx;
}
