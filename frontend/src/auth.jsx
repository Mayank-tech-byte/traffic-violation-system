import React, { createContext, useContext, useEffect, useState } from 'react';
import { getCurrentUser, login as loginRequest } from './api';

const AuthContext = createContext(null);

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const token = localStorage.getItem('authToken');
    if (!token) {
      setLoading(false);
      return;
    }
    getCurrentUser()
      .then((res) => setUser(res.data.user))
      .catch(() => localStorage.removeItem('authToken'))
      .finally(() => setLoading(false));
  }, []);

  const login = async (username, password) => {
    const response = await loginRequest(username, password);
    localStorage.setItem('authToken', response.data.token);
    localStorage.setItem('traffic-ui-started', '1');
    setUser(response.data.user);
  };

  const logout = () => {
    localStorage.removeItem('authToken');
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => useContext(AuthContext);

export const canReview = (role) => role === 'reviewer' || role === 'admin';
export const canAdmin = (role) => role === 'admin';
