import { createContext, useContext, useState, useCallback, useEffect } from 'react';
import { api, setToken, clearToken, getAccessToken } from '../api/client';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  // Check for existing token on mount
  useEffect(() => {
    const token = getAccessToken();
    if (token) {
      // Decode JWT payload to get username
      try {
        const payload = JSON.parse(atob(token.split('.')[1]));
        setUser({ username: payload.username, sub: payload.sub });
      } catch {
        clearToken();
      }
    }
    setLoading(false);
  }, []);

  const login = useCallback(async (username, password) => {
    setError(null);
    try {
      const data = await api.login(username, password);
      setToken(data.access_token);
      const payload = JSON.parse(atob(data.access_token.split('.')[1]));
      setUser({ username: payload.username, sub: payload.sub });
      return true;
    } catch (err) {
      setError(err.message);
      return false;
    }
  }, []);

  const register = useCallback(async (username, email, password) => {
    setError(null);
    try {
      const data = await api.register(username, email, password);
      setToken(data.access_token);
      const payload = JSON.parse(atob(data.access_token.split('.')[1]));
      setUser({ username: payload.username, sub: payload.sub });
      return true;
    } catch (err) {
      setError(err.message);
      return false;
    }
  }, []);

  const logout = useCallback(() => {
    clearToken();
    setUser(null);
  }, []);

  const value = {
    user,
    loading,
    error,
    login,
    register,
    logout,
    isAuthenticated: !!user,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
}