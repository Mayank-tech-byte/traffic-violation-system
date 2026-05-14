import React from 'react';
import { useAuth } from '../auth';

const Navbar = ({ title }) => {
  const { user } = useAuth();
  return (
    <header className="sticky top-0 z-20 px-4 pt-4">
      <div className="glass-panel rounded-[22px] px-5 py-4 flex items-center justify-between">
        <div>
          <p className="text-xs uppercase tracking-[0.3em] text-sky-600">Traffic Violation Console</p>
          <h2 className="text-2xl font-bold text-slate-900 mt-1 section-heading">{title}</h2>
        </div>
        <div className="flex items-center gap-4">
          <span className="text-sm text-slate-500 hidden md:inline">
            {new Date().toLocaleDateString('en-US', {
              weekday: 'long',
              year: 'numeric',
              month: 'long',
              day: 'numeric'
            })}
          </span>
          <div className="w-11 h-11 rounded-2xl bg-gradient-to-br from-sky-400 to-teal-400 flex items-center justify-center text-white font-extrabold shadow-lg shadow-sky-500/20">
            {user?.username?.slice(0, 1).toUpperCase() || 'U'}
          </div>
        </div>
      </div>
    </header>
  );
};

export default Navbar;
