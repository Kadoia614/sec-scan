import React, { useState, useRef, useEffect } from "react";
import { Lock, Eye, EyeOff, AlertTriangle } from "lucide-react";
import { Button } from "components/ui/button";
import { Input } from "components/ui/input";
import { Label } from "components/ui/label";
import { useAuth } from "contexts/AuthContext";
import { useI18n } from "i18n";
import api from "lib/api";

/**
 * Modal that appears when the session expires, allowing the user to
 * re-authenticate without losing the current page state or form data.
 *
 * Flow: email → MFA (if required) → password → token renewed
 */
export default function SessionExpiredModal() {
  const { sessionExpired, reauthenticate, logout, user } = useAuth();
  const { t } = useI18n();
  // Start on "check": the pre-fill effect decides between "mfa" and "password"
  // once it knows whether MFA is required. Starting on "password" would briefly
  // flash the password field before that effect runs.
  const [step, setStep] = useState("check"); // "check" | "mfa" | "password"
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [mfaCode, setMfaCode] = useState(["", "", "", "", "", ""]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const passwordRef = useRef(null);
  const mfaRefs = useRef([]);

  // Pre-fill email from current user
  useEffect(() => {
    if (sessionExpired && user?.email) {
      setEmail(user.email);
      // Check if MFA is needed
      setStep("check");
      api.post("/api/auth/email/", { email: user.email })
        .then((res) => {
          if (res.data?.skip_mfa) {
            setStep("password");
            setTimeout(() => passwordRef.current?.focus(), 100);
          } else {
            setStep("mfa");
            setTimeout(() => mfaRefs.current[0]?.focus(), 100);
          }
        })
        .catch(() => {
          // The email step failed, so we cannot know whether MFA is required
          // and the backend session has no e-mail recorded. Surface an error
          // instead of silently dropping to the password step (which would
          // skip MFA); the password view still exposes the "Sign out" button
          // so the user can fall back to the full /login flow.
          setError(t("session.startError"));
          setStep("password");
          setTimeout(() => passwordRef.current?.focus(), 100);
        });
    }
  }, [sessionExpired, user?.email, t]);

  // Reset state when modal opens
  useEffect(() => {
    if (sessionExpired) {
      setPassword("");
      setMfaCode(["", "", "", "", "", ""]);
      setError("");
      setShowPassword(false);
    }
  }, [sessionExpired]);

  // With no user loaded there is no live session to renew — this happens when a
  // page is opened from scratch with an expired token in localStorage. The
  // modal cannot re-authenticate (the email step never ran, so the backend has
  // no session), and it would cover the login screen with only a password
  // field. Render nothing and let the normal /login flow (email → MFA →
  // password) take over.
  if (!sessionExpired || !user) return null;

  const handleMfaChange = (index, value) => {
    const digit = value.replace(/\D/g, "").slice(-1);
    const newCode = [...mfaCode];
    newCode[index] = digit;
    setMfaCode(newCode);

    if (digit && index < 5) {
      mfaRefs.current[index + 1]?.focus();
    }

    // Auto-submit when all 6 digits entered
    if (newCode.every((d) => d !== "")) {
      handleMfaSubmit(newCode.join(""));
    }
  };

  const handleMfaKeyDown = (index, e) => {
    if (e.key === "Backspace" && !mfaCode[index] && index > 0) {
      mfaRefs.current[index - 1]?.focus();
    }
  };

  const handleMfaPaste = (e) => {
    e.preventDefault();
    const text = e.clipboardData.getData("text").replace(/\D/g, "").slice(0, 6);
    const newCode = [...mfaCode];
    for (let i = 0; i < text.length; i++) newCode[i] = text[i];
    setMfaCode(newCode);
    if (newCode.every((d) => d !== "")) {
      handleMfaSubmit(newCode.join(""));
    }
  };

  const handleMfaSubmit = async (code) => {
    setLoading(true);
    setError("");
    try {
      await api.post("/api/auth/mfa/", { code });
      setStep("password");
      setTimeout(() => passwordRef.current?.focus(), 100);
    } catch (err) {
      setError(err.response?.data?.detail || t("session.mfaInvalid"));
      setMfaCode(["", "", "", "", "", ""]);
      setTimeout(() => mfaRefs.current[0]?.focus(), 100);
    } finally {
      setLoading(false);
    }
  };

  const handlePasswordSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      const res = await api.post("/api/auth/password/", { password });
      const newToken = res.data?.token;
      if (newToken) {
        await reauthenticate(newToken);
      } else {
        setError(t("session.renewError"));
      }
    } catch (err) {
      setError(err.response?.data?.detail || t("session.wrongPassword"));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-[100] flex items-center justify-center bg-black/60 backdrop-blur-sm">
      <div className="bg-card rounded-2xl shadow-2xl w-full max-w-sm mx-4 animate-fade-in border border-border overflow-hidden">
        {/* Header */}
        <div className="bg-amber-500/10 border-b border-amber-500/30 px-6 py-4 flex items-center gap-3">
          <div className="w-10 h-10 rounded-full bg-amber-500/20 flex items-center justify-center">
            <AlertTriangle className="h-5 w-5 text-amber-400" />
          </div>
          <div>
            <h2 className="text-lg font-semibold">{t("session.title")}</h2>
            <p className="text-xs text-muted-foreground">
              {t("session.subtitle")}
            </p>
          </div>
        </div>

        <div className="p-6">
          {/* Email display */}
          <div className="mb-4">
            <Label className="text-xs text-muted-foreground">{t("session.user")}</Label>
            <p className="text-sm font-medium mt-0.5">{email}</p>
          </div>

          {error && (
            <div className="mb-4 rounded-md bg-destructive/10 border border-destructive/20 text-destructive text-sm px-3 py-2">
              {error}
            </div>
          )}

          {/* MFA Step */}
          {step === "mfa" && (
            <div>
              <Label className="text-xs text-muted-foreground mb-2 block">{t("session.mfaCode")}</Label>
              <div className="flex gap-2 justify-center mb-4" onPaste={handleMfaPaste}>
                {mfaCode.map((digit, i) => (
                  <input
                    key={i}
                    ref={(el) => (mfaRefs.current[i] = el)}
                    type="text"
                    inputMode="numeric"
                    maxLength={1}
                    value={digit}
                    onChange={(e) => handleMfaChange(i, e.target.value)}
                    onKeyDown={(e) => handleMfaKeyDown(i, e)}
                    disabled={loading}
                    className="w-10 h-12 text-center text-lg font-bold rounded-md border border-input bg-background focus:outline-none focus:ring-2 focus:ring-ring"
                  />
                ))}
              </div>
            </div>
          )}

          {/* Password Step */}
          {step === "password" && (
            <form onSubmit={handlePasswordSubmit}>
              <Label className="text-xs text-muted-foreground mb-1.5 block">{t("common.password")}</Label>
              <div className="relative mb-4">
                <Input
                  ref={passwordRef}
                  type={showPassword ? "text" : "password"}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder={t("session.passwordPlaceholder")}
                  disabled={loading}
                  autoFocus
                />
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground"
                >
                  {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                </button>
              </div>
              <div className="flex gap-3">
                <Button
                  type="button"
                  variant="outline"
                  className="flex-1"
                  onClick={logout}
                  disabled={loading}
                >
                  {t("session.logout")}
                </Button>
                <Button
                  type="submit"
                  className="flex-1"
                  disabled={!password || loading}
                >
                  <Lock className="h-4 w-4 mr-2" />
                  {loading ? t("session.authenticating") : t("session.continue")}
                </Button>
              </div>
            </form>
          )}

          {/* Loading/Check step */}
          {step === "check" && (
            <div className="flex justify-center py-4">
              <div className="animate-spin rounded-full h-6 w-6 border-b-2 border-primary" />
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
