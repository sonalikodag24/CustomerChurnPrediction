import { createContext, useContext, useEffect, useState } from "react";
import { api, clearStoredToken, getStoredToken, storeToken } from "../services/api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const handleUnauthorized = () => setUser(null);
    window.addEventListener("churnshield:unauthorized", handleUnauthorized);
    return () => window.removeEventListener("churnshield:unauthorized", handleUnauthorized);
  }, []);

  useEffect(() => {
    const token = getStoredToken();
    if (!token) {
      setLoading(false);
      return;
    }
    api.get("/api/auth/me")
      .then(({ data }) => setUser(data))
      .catch((error) => {
        if (error.response?.status === 401) clearStoredToken();
        setUser(null);
      })
      .finally(() => setLoading(false));
  }, []);

  const login = async (email, password, rememberMe = true) => {
    clearStoredToken();
    const { data } = await api.post("/api/auth/login", { email, password });
    storeToken(data.access_token, rememberMe);
    try {
      const me = await api.get("/api/auth/me");
      setUser(me.data);
    } catch (error) {
      clearStoredToken();
      throw error;
    }
  };

  const logout = () => {
    clearStoredToken();
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, login, logout, loading }}>
      {children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => useContext(AuthContext);
