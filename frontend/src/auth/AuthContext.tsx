import {
  createContext,
  ReactNode,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
} from "react";
import {
  completeOnboarding,
  fetchMe,
  Learner,
  login as apiLogin,
  register as apiRegister,
} from "../api";

const TOKEN_KEY = "wanar_token";

type AuthContextValue = {
  token: string | null;
  learner: Learner | null;
  loading: boolean;
  login: (phone: string, password: string) => Promise<void>;
  register: (phone: string, password: string, displayName: string) => Promise<void>;
  logout: () => void;
  finishOnboarding: () => Promise<void>;
  refreshLearner: () => Promise<void>;
};

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [token, setToken] = useState<string | null>(() => localStorage.getItem(TOKEN_KEY));
  const [learner, setLearner] = useState<Learner | null>(null);
  const [loading, setLoading] = useState(true);

  const persistToken = useCallback((value: string | null) => {
    if (value) {
      localStorage.setItem(TOKEN_KEY, value);
    } else {
      localStorage.removeItem(TOKEN_KEY);
    }
    setToken(value);
  }, []);

  const refreshLearner = useCallback(async () => {
    if (!token) {
      setLearner(null);
      return;
    }
    const data = await fetchMe(token);
    setLearner(data.learner);
  }, [token]);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      if (!token) {
        setLearner(null);
        setLoading(false);
        return;
      }
      try {
        const data = await fetchMe(token);
        if (!cancelled) setLearner(data.learner);
      } catch {
        if (!cancelled) persistToken(null);
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [token, persistToken]);

  const login = useCallback(
    async (phone: string, password: string) => {
      const data = await apiLogin(phone, password);
      persistToken(data.token);
      setLearner(data.learner);
    },
    [persistToken],
  );

  const register = useCallback(
    async (phone: string, password: string, displayName: string) => {
      const data = await apiRegister(phone, password, displayName);
      persistToken(data.token);
      setLearner(data.learner);
    },
    [persistToken],
  );

  const logout = useCallback(() => {
    persistToken(null);
    setLearner(null);
  }, [persistToken]);

  const finishOnboarding = useCallback(async () => {
    if (!token) return;
    const data = await completeOnboarding(token);
    setLearner(data.learner);
  }, [token]);

  const value = useMemo(
    () => ({
      token,
      learner,
      loading,
      login,
      register,
      logout,
      finishOnboarding,
      refreshLearner,
    }),
    [token, learner, loading, login, register, logout, finishOnboarding, refreshLearner],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}

export function getStoredToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}
