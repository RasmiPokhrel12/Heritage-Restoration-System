import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import { api, tokenStore } from '../api/client.js';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [token, setToken] = useState(tokenStore.get());

  const login = useCallback(async (username, password) => {
    const t = await api.login(username, password);
    tokenStore.set(t);
    setToken(t);
  }, []);
  const logout = useCallback(() => { tokenStore.clear(); setToken(null); }, []);

  useEffect(() => {
    window.addEventListener('hv:logout', logout);
    return () => window.removeEventListener('hv:logout', logout);
  }, [logout]);

  const value = useMemo(() => ({ isAdmin: !!token, login, logout }), [token, login, logout]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export const useAuth = () => useContext(AuthContext);
