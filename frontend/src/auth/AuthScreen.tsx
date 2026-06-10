import { FormEvent, useState } from "react";
import { useAuth } from "./AuthContext";
import "./AuthScreen.css";

export default function AuthScreen() {
  const { login, register } = useAuth();
  const [mode, setMode] = useState<"login" | "register">("register");
  const [phone, setPhone] = useState("");
  const [password, setPassword] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      if (mode === "register") {
        await register(phone, password, displayName);
      } else {
        await login(phone, password);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="auth-screen">
      <div className="auth-card">
        <h1>WANAR Practice</h1>
        <p className="auth-tagline">
          Your guided tutor for Washington State caregiver certification
        </p>

        <div className="auth-tabs">
          <button
            type="button"
            className={mode === "register" ? "active" : ""}
            onClick={() => setMode("register")}
          >
            Create profile
          </button>
          <button
            type="button"
            className={mode === "login" ? "active" : ""}
            onClick={() => setMode("login")}
          >
            Sign in
          </button>
        </div>

        <form onSubmit={handleSubmit} className="auth-form">
          {mode === "register" && (
            <label>
              Your name
              <input
                value={displayName}
                onChange={(e) => setDisplayName(e.target.value)}
                placeholder="e.g. Maria"
                autoComplete="name"
              />
            </label>
          )}
          <label>
            Phone number
            <input
              value={phone}
              onChange={(e) => setPhone(e.target.value)}
              placeholder="(555) 123-4567"
              autoComplete="tel"
              required
            />
          </label>
          <label>
            Password
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="At least 4 characters"
              autoComplete={mode === "register" ? "new-password" : "current-password"}
              required
              minLength={4}
            />
          </label>

          {error && <p className="auth-error">{error}</p>}

          <button type="submit" disabled={submitting}>
            {submitting
              ? "Please wait…"
              : mode === "register"
                ? "Create profile & start learning"
                : "Sign in"}
          </button>
        </form>

        <ul className="auth-features">
          <li>11 guided lessons across 3 official books</li>
          <li>Personal tutor answers with page citations</li>
          <li>Track your progress lesson by lesson</li>
        </ul>
      </div>
    </div>
  );
}
