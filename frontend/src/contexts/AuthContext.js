import React, { createContext, useContext, useState, useEffect, useCallback, useRef } from "react";
import { useNavigate } from "react-router-dom";
import api, { setToken, clearToken, getToken, SESSION_EXPIRED_EVENT } from "lib/api";
import { useI18n } from "i18n";

const AuthContext = createContext(null);

// Idioma a adotar a partir do /api/auth/me/: a preferência explícita do
// usuário, ou o idioma efetivo já resolvido pelo backend (usuário -> empresa
// -> padrão do sistema).
const userLanguage = (data) => data?.language || data?.effective_language;

// Renew token every 4 minutes (token lasts 20 min — generous buffer)
const RENEW_INTERVAL_MS = 4 * 60 * 1000;

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [sessionExpired, setSessionExpired] = useState(false);
  const [appVersion, setAppVersion] = useState("");
  const navigate = useNavigate();
  const renewTimer = useRef(null);
  // Mirror of `user` for event handlers, which capture state at mount time.
  const userRef = useRef(null);
  // O idioma da sessão segue a preferência do usuário / empresa (fallback no
  // provider). resetLanguage volta ao idioma pré-login no logout.
  const { setLanguage, resetLanguage } = useI18n();

  useEffect(() => {
    userRef.current = user;
  }, [user]);

  const stopRenewal = useCallback(() => {
    if (renewTimer.current) {
      clearInterval(renewTimer.current);
      renewTimer.current = null;
    }
  }, []);

  const renewToken = useCallback(async () => {
    if (!getToken()) return;
    try {
      const res = await api.post("/api/auth/refresh/");
      if (res.data?.token) {
        setToken(res.data.token);
      }
    } catch {
      // Refresh failed — the interceptor will emit SESSION_EXPIRED_EVENT
      // Don't force logout here, let the modal handle it
      stopRenewal();
    }
  }, [stopRenewal]);

  const startRenewal = useCallback(() => {
    stopRenewal();
    renewTimer.current = setInterval(renewToken, RENEW_INTERVAL_MS);
  }, [renewToken, stopRenewal]);

  const fetchUser = useCallback(async () => {
    if (!getToken()) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const res = await api.get("/api/auth/me/");
      setUser(res.data);
      setLanguage(userLanguage(res.data));
      if (res.data.app_version) setAppVersion(res.data.app_version);
      startRenewal();
    } catch {
      setUser(null);
      clearToken();
    } finally {
      setLoading(false);
    }
  }, [startRenewal, setLanguage]);

  useEffect(() => {
    fetchUser();
    return stopRenewal;
  }, [fetchUser, stopRenewal]);

  // Renew token immediately when the tab becomes visible again
  useEffect(() => {
    const handleVisibility = () => {
      if (document.visibilityState === "visible" && getToken()) {
        renewToken();
      }
    };
    document.addEventListener("visibilitychange", handleVisibility);
    return () => document.removeEventListener("visibilitychange", handleVisibility);
  }, [renewToken]);

  // Listen for session-expired events from the API interceptor
  useEffect(() => {
    const handleExpired = () => {
      stopRenewal();
      // With no established session (e.g. a page opened from scratch with an
      // expired token still in localStorage), there is nothing for the re-auth
      // modal to renew: the email step never ran, so the backend has no
      // session. Drop the stale token and let the normal /login flow take over
      // instead of opening a modal that cannot succeed.
      if (!userRef.current) {
        clearToken();
        return;
      }
      setSessionExpired(true);
    };
    window.addEventListener(SESSION_EXPIRED_EVENT, handleExpired);
    return () => window.removeEventListener(SESSION_EXPIRED_EVENT, handleExpired);
  }, [stopRenewal]);

  const loginUser = useCallback(async (userData, newToken) => {
    setToken(newToken);
    setUser(userData);
    setSessionExpired(false);
    startRenewal();
    try {
      const res = await api.get("/api/auth/me/");
      setUser(res.data);
      setLanguage(userLanguage(res.data));
      if (res.data.app_version) setAppVersion(res.data.app_version);
    } catch {
      // keep userData from login if fetch fails
    }
  }, [startRenewal, setLanguage]);

  // Re-authenticate: called from the session modal after successful login
  const reauthenticate = useCallback(async (newToken) => {
    setToken(newToken);
    setSessionExpired(false);
    startRenewal();
    try {
      const res = await api.get("/api/auth/me/");
      setUser(res.data);
      setLanguage(userLanguage(res.data));
      if (res.data.app_version) setAppVersion(res.data.app_version);
    } catch {
      // keep existing user
    }
  }, [startRenewal, setLanguage]);

  const logout = useCallback(() => {
    stopRenewal();
    clearToken();
    setUser(null);
    setSessionExpired(false);
    resetLanguage();
    navigate("/login");
  }, [navigate, stopRenewal, resetLanguage]);

  return (
    <AuthContext.Provider value={{
      user, loading, loginUser, logout, fetchUser,
      sessionExpired, reauthenticate, appVersion,
    }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
