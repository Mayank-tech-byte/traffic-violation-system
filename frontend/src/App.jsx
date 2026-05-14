import React from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import Sidebar from './components/Sidebar';
import Dashboard from './pages/Dashboard';
import Upload from './pages/Upload';
import Violations from './pages/Violations';
import Logs from './pages/Logs';
import TestImage from './pages/TestImage';
import Login from './pages/Login';
import { AuthProvider, useAuth } from './auth';

const Shell = () => {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center text-slate-900 bg-[#f3f7fb]">
        <div className="glass-panel rounded-2xl px-6 py-4">Loading interface</div>
      </div>
    );
  }

  if (!user) {
    return (
      <Routes>
        <Route path="*" element={<Login />} />
      </Routes>
    );
  }

  return (
    <div className="ui-shell">
      <div className="ui-content flex min-h-screen">
        <Sidebar />
        <main className="flex-1 min-h-screen px-4 py-4 lg:px-6 lg:py-6">
          <div className="glass-panel-strong min-h-[calc(100vh-2rem)] rounded-[28px] overflow-x-hidden overflow-y-visible">
            <Routes>
              <Route path="/" element={<Dashboard />} />
              <Route path="/upload" element={<Upload />} />
              <Route path="/violations" element={<Violations />} />
              <Route path="/logs" element={<Logs />} />
              <Route path="/test-image" element={<TestImage />} />
              <Route path="/login" element={<Login />} />
            </Routes>
          </div>
        </main>
      </div>
    </div>
  );
};

function App() {
  return (
    <AuthProvider>
      <Router>
        <Shell />
      </Router>
    </AuthProvider>
  );
}

export default App;
