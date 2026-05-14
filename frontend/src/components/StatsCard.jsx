import React from 'react';

const StatsCard = ({ title, value, icon, color = 'primary', helper }) => {
  const colorClasses = {
    primary: 'from-sky-500/18 to-cyan-400/10 border-sky-200',
    danger: 'from-rose-500/18 to-pink-400/10 border-rose-200',
    success: 'from-emerald-500/18 to-teal-400/10 border-emerald-200',
    warning: 'from-amber-500/18 to-orange-400/10 border-amber-200',
    slate: 'from-white to-slate-50 border-slate-200',
  };

  return (
    <div className={`glass-panel rounded-[22px] p-5 bg-gradient-to-br ${colorClasses[color]} ui-button`}>
      <div className="flex items-start justify-between gap-4">
        <div>
          <p className="text-sm font-medium text-slate-500">{title}</p>
          <p className="text-3xl font-extrabold text-slate-900 mt-2 section-heading">{value}</p>
          {helper && <p className="text-xs text-slate-500 mt-2">{helper}</p>}
        </div>
        <div className="w-11 h-11 rounded-2xl bg-gradient-to-br from-white to-slate-50 border border-slate-200 flex items-center justify-center text-sm font-bold text-slate-900 shadow-[0_10px_28px_rgba(15,23,42,0.08)]">
          {icon}
        </div>
      </div>
    </div>
  );
};

export default StatsCard;
