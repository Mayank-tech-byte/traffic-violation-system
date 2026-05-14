import React from 'react';
import { Link, useLocation } from 'react-router-dom';
import { useAuth } from '../auth';

const Sidebar = () => {
  const location = useLocation();
  const { user, logout } = useAuth();

  const navItems = [
    { path: '/', label: 'Dashboard' },
    { path: '/upload', label: 'Upload Video' },
    { path: '/test-image', label: 'Image Detection' },
    { path: '/violations', label: 'Review Center' },
    { path: '/logs', label: 'Logs' },
  ];

  return (
    <aside className="w-72 min-h-screen p-4 lg:p-5 flex flex-col">
      <div className="glass-panel-strong rounded-[26px] h-full flex flex-col px-4 py-5">
        <div className="mb-8">
          <p className="text-xs uppercase tracking-[0.32em] text-sky-600">Traffic Monitor</p>
          <h1 className="mt-2 text-2xl font-extrabold text-slate-900 section-heading">Enforcement OS</h1>
          <p className="text-sm text-slate-500 mt-2">AI violation review and reporting</p>
        </div>

        <nav className="space-y-2 flex-1">
          {navItems.map((item) => {
            const active = location.pathname === item.path;
            return (
              <Link
                key={item.path}
                to={item.path}
                className={`group flex items-center gap-3 px-4 py-3 rounded-2xl border ui-button ${
                  active
                    ? 'bg-sky-500/10 border-sky-300/20 text-slate-900 shadow-[0_12px_40px_rgba(14,165,233,0.12)]'
                    : 'bg-white/70 border-slate-200 text-slate-600 hover:bg-white hover:text-slate-900'
                }`}
              >
                <span className="w-8 h-8 rounded-xl text-xs flex items-center justify-center border bg-slate-100 border-slate-200 text-slate-600">
                  {item.label.slice(0, 2).toUpperCase()}
                </span>
                <span className="font-medium">{item.label}</span>
              </Link>
            );
          })}
        </nav>

        <div className="mt-6 rounded-2xl border border-slate-200 bg-white/80 p-4">
          <h3 className="text-sm font-semibold text-slate-900 mb-1">{user?.username}</h3>
          <p className="text-xs uppercase tracking-[0.24em] text-sky-600 mb-3">{user?.role}</p>
          <div className="flex items-center gap-2">
            <span className="w-2.5 h-2.5 bg-emerald-400 rounded-full shadow-[0_0_16px_rgba(52,211,153,0.65)]" />
            <span className="text-sm text-slate-500">System active</span>
          </div>
          <button onClick={logout} className="ui-button mt-4 w-full text-sm bg-slate-100 border border-slate-200 rounded-xl py-2.5 text-slate-900 hover:bg-white">
            Sign out
          </button>
        </div>
      </div>
    </aside>
  );
};

export default Sidebar;
