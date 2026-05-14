import React, { useEffect, useMemo, useState } from 'react';
import Navbar from '../components/Navbar';
import StatsCard from '../components/StatsCard';
import ViolationCard from '../components/ViolationCard';
import { deleteViolation, getStats, getViolations } from '../api';
import { useAuth, canAdmin } from '../auth';

const Dashboard = () => {
  const { user } = useAuth();
  const [stats, setStats] = useState({
    total_violations: 0,
    helmet_detections: 0,
    no_helmet_detections: 0,
    total_fines: 0,
    pending: 0,
    approved: 0,
    rejected: 0,
  });
  const [recentViolations, setRecentViolations] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      const [statsRes, violationsRes] = await Promise.all([getStats(), getViolations(8, 0)]);
      setStats(statsRes.data);
      setRecentViolations(violationsRes.data.violations || []);
    } finally {
      setLoading(false);
    }
  };

  const reviewRate = useMemo(() => {
    const approved = Number(stats.approved || 0);
    const rejected = Number(stats.rejected || 0);
    const reviewed = approved + rejected;
    if (!Number(stats.total_violations)) return 0;
    return Math.round((reviewed / stats.total_violations) * 100);
  }, [stats]);

  const handleDelete = async (id) => {
    if (!canAdmin(user?.role)) return;
    if (window.confirm('Delete this violation record?')) {
      await deleteViolation(id);
      fetchData();
    }
  };

  return (
    <div className="pb-6">
      <Navbar title="Dashboard" />

      <div className="px-4 py-6 lg:px-6 space-y-6">
        {loading ? (
          <div className="flex items-center justify-center h-[55vh]">
            <div className="glass-panel rounded-2xl px-5 py-4 text-slate-700">Loading dashboard</div>
          </div>
        ) : (
          <>
            <section className="glass-panel rounded-[30px] p-6 lg:p-8 relative overflow-hidden">
              <div className="absolute inset-x-0 top-0 h-1 bg-gradient-to-r from-sky-400 via-teal-400 to-emerald-400" />
              <div className="flex flex-col xl:flex-row xl:items-end xl:justify-between gap-6">
                <div className="max-w-3xl">
                  <p className="text-xs uppercase tracking-[0.3em] text-sky-600">Live operations</p>
                  <h2 className="mt-2 text-3xl lg:text-5xl font-extrabold text-slate-900 section-heading">
                    Violation dashboard
                  </h2>
                  <p className="text-sm lg:text-base text-slate-600 mt-3">
                    Overview of the current helmet enforcement status and recent detections.
                  </p>
                </div>
                <div className="flex items-center gap-3 text-sm">
                  <span className="px-3 py-1.5 rounded-full bg-sky-50 border border-sky-100 text-sky-700">{user?.username}</span>
                  <span className="px-3 py-1.5 rounded-full bg-emerald-50 border border-emerald-100 text-emerald-700 uppercase tracking-[0.18em] text-xs">{user?.role}</span>
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-5 gap-4 mt-7">
                <StatsCard title="Total Violations" value={stats.total_violations} icon="TV" color="primary" helper={`${stats.pending} pending`} />
                <StatsCard title="Bike Helmet Violations" value={stats.no_helmet_detections} icon="HB" color="danger" helper="No helmet detected" />
                <StatsCard title="Fine Value" value={Number(stats.total_fines || 0)} icon="INR" color="warning" helper="Estimated total" />
                <StatsCard title="Review Rate" value={`${reviewRate}%`} icon="RV" color="success" helper={`${stats.approved} approved`} />
              </div>
            </section>

            <section className="glass-panel rounded-[30px] p-5 lg:p-6 relative overflow-hidden">
              <div className="absolute inset-x-0 top-0 h-1 bg-gradient-to-r from-sky-400 via-cyan-400 to-teal-400" />
              <div className="flex items-center justify-between gap-3 mb-5">
                <div>
                  <h3 className="text-xl font-bold text-slate-900 section-heading">Recent evidence</h3>
                  <p className="text-sm text-slate-600 mt-1">Latest saved cases.</p>
                </div>
                <span className="hidden md:inline text-xs uppercase tracking-[0.24em] text-slate-500">Latest 8</span>
              </div>

              {recentViolations.length > 0 ? (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {recentViolations.map((violation) => (
                    <ViolationCard key={violation.id} violation={violation} onDelete={handleDelete} onUpdated={fetchData} />
                  ))}
                </div>
              ) : (
                <div className="rounded-3xl border border-dashed border-slate-300 bg-slate-50 p-10 text-center text-slate-500">
                  No violations saved yet.
                </div>
              )}
            </section>

            <section className="glass-panel rounded-[30px] p-5 lg:p-6 relative overflow-hidden">
              <div className="absolute inset-x-0 top-0 h-1 bg-gradient-to-r from-emerald-400 via-teal-400 to-sky-400" />
              <h3 className="text-xl font-bold text-slate-900 section-heading">System snapshot</h3>
              <div className="mt-4 grid grid-cols-2 md:grid-cols-4 gap-3 text-sm">
                <div className="rounded-2xl bg-sky-50 border border-sky-100 p-3">
                  <p className="text-sky-700 text-xs uppercase tracking-[0.18em]">Pending</p>
                  <p className="text-2xl font-extrabold text-slate-900 mt-1">{stats.pending}</p>
                </div>
                <div className="rounded-2xl bg-emerald-50 border border-emerald-100 p-3">
                  <p className="text-emerald-700 text-xs uppercase tracking-[0.18em]">Approved</p>
                  <p className="text-2xl font-extrabold text-slate-900 mt-1">{stats.approved}</p>
                </div>
                <div className="rounded-2xl bg-rose-50 border border-rose-100 p-3">
                  <p className="text-rose-700 text-xs uppercase tracking-[0.18em]">Rejected</p>
                  <p className="text-2xl font-extrabold text-slate-900 mt-1">{stats.rejected}</p>
                </div>
                <div className="rounded-2xl bg-amber-50 border border-amber-100 p-3">
                  <p className="text-amber-700 text-xs uppercase tracking-[0.18em]">Review</p>
                  <p className="text-2xl font-extrabold text-slate-900 mt-1">{reviewRate}%</p>
                </div>
              </div>
            </section>
          </>
        )}
      </div>
    </div>
  );
};

export default Dashboard;
