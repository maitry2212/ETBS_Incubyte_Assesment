import { createContext, useContext, useState, type ReactNode } from "react";
import { loginApi, registerApi } from "./api";
import type { User } from "./types";

interface AuthContextValue {
  user: User | null;
  token: string | null;
  login: (email: string, password: string) => Promise<User>;
  register: (name: string, email: string, password: string) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

function readStoredUser(): User | null {
  try {
    const raw = localStorage.getItem("etbs_user");
    return raw ? (JSON.parse(raw) as User) : null;
  } catch {
    return null;
  }
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [token, setToken] = useState<string | null>(() => localStorage.getItem("etbs_token"));
  const [user, setUser] = useState<User | null>(() => readStoredUser());

  const login = async (email: string, password: string) => {
    const res = await loginApi(email, password);
    localStorage.setItem("etbs_token", res.token);
    localStorage.setItem("etbs_user", JSON.stringify(res.user));
    setToken(res.token);
    setUser(res.user);
    return res.user;
  };

  const register = async (name: string, email: string, password: string) => {
    await registerApi(name, email, password);
    await login(email, password);
  };

  const logout = () => {
    localStorage.removeItem("etbs_token");
    localStorage.removeItem("etbs_user");
    setToken(null);
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, token, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
