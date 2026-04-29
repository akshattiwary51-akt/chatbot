import { createContext, useContext, useEffect, useState, useCallback } from "react";
import client, { formatErr } from "../lib/api";

const AuthCtx = createContext(null);
export const useAuth = () => useContext(AuthCtx);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(undefined); // undefined = checking
  const [token, setToken] = useState(localStorage.getItem("hd_token") || null);

  const restore = useCallback(async () => {
    if (!localStorage.getItem("hd_token")) {
      setUser(null);
      return;
    }
    try {
      const { data } = await client.get("/auth/me");
      setUser(data);
    } catch {
      setUser(null);
    }
  }, []);

  useEffect(() => {
    restore();
  }, [restore]);

  const login = async (email, password) => {
    const { data } = await client.post("/auth/login", { email, password });
    localStorage.setItem("hd_token", data.token);
    localStorage.setItem("hd_user", JSON.stringify(data.user));
    setToken(data.token);
    setUser(data.user);
    return data.user;
  };

  const register = async (name, email, password) => {
    const { data } = await client.post("/auth/register", { name, email, password });
    localStorage.setItem("hd_token", data.token);
    localStorage.setItem("hd_user", JSON.stringify(data.user));
    setToken(data.token);
    setUser(data.user);
    return data.user;
  };

  const logout = () => {
    localStorage.removeItem("hd_token");
    localStorage.removeItem("hd_user");
    setToken(null);
    setUser(null);
  };

  return (
    <AuthCtx.Provider value={{ user, token, login, register, logout, formatErr }}>
      {children}
    </AuthCtx.Provider>
  );
}
