import React, { useState } from 'react';
import { Navigate } from 'react-router-dom';
import { useAuth } from '../auth';

const Login = () => {
  const { user, login } = useAuth();
  const [username, setUsername] = useState('admin');
  const [password, setPassword] = useState('admin123');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  if (user) return <Navigate to="/" replace />;

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');
    try {
      await login(username, password);
    } catch (err) {
      setError(err.response?.data?.detail || 'Login failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center px-4">
      <div className="w-full max-w-md glass-panel rounded-[30px] p-8">
        <div className="mb-8">
          <p className="text-xs uppercase tracking-[0.3em] text-sky-600">Traffic Violation System</p>
          <h1 className="text-3xl font-extrabold text-slate-900 mt-2 section-heading">Admin sign in</h1>
          <p className="text-sm text-slate-600 mt-2">Use role-based access for review, exports, and notifications.</p>
        </div>
        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="text-sm font-medium text-slate-700">Username</label>
            <input
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              className="mt-1 w-full ui-input rounded-xl px-3 py-2"
            />
          </div>
          <div>
            <label className="text-sm font-medium text-slate-700">Password</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="mt-1 w-full ui-input rounded-xl px-3 py-2"
            />
          </div>
          {error && <p className="text-sm text-rose-600">{error}</p>}
          <button
            disabled={loading}
            className="ui-button w-full bg-slate-900 text-white rounded-xl py-2.5 font-semibold disabled:opacity-60"
          >
            {loading ? 'Signing in...' : 'Sign in'}
          </button>
        </form>
      </div>
    </div>
  );
};

export default Login;
