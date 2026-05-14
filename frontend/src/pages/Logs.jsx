import React, { useEffect, useState } from 'react';
import Navbar from '../components/Navbar';
import LogsTable from '../components/LogsTable';
import { deleteViolation, getViolations } from '../api';
import { canAdmin, useAuth } from '../auth';

const Logs = () => {
  const { user } = useAuth();
  const [violations, setViolations] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchViolations();
  }, []);

  const fetchViolations = async () => {
    setLoading(true);
    try {
      const response = await getViolations(500, 0);
      setViolations(response.data.violations || []);
    } catch (error) {
      console.error('Failed to fetch violations:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (id) => {
    if (!canAdmin(user?.role)) return;
    if (window.confirm('Are you sure you want to delete this violation record?')) {
      try {
        await deleteViolation(id);
        fetchViolations();
      } catch (error) {
        console.error('Failed to delete:', error);
      }
    }
  };

  return (
    <div className="pb-6">
      <Navbar title="Violation Logs" />

      <div className="px-4 py-6 lg:px-6 space-y-6">
        <div className="glass-panel rounded-[28px] p-6">
          <p className="text-xs uppercase tracking-[0.3em] text-sky-600">Archive</p>
          <h2 className="mt-2 text-3xl font-extrabold text-slate-900 section-heading">Logs</h2>
          <p className="text-sm text-slate-600 mt-2">Review stored violation records.</p>
        </div>

        {loading ? (
          <div className="flex items-center justify-center h-64">
            <div className="glass-panel rounded-2xl px-5 py-4 text-slate-700">Loading logs</div>
          </div>
        ) : (
          <div className="glass-panel rounded-[28px] overflow-hidden">
            <LogsTable violations={violations} onDelete={handleDelete} canDelete={canAdmin(user?.role)} />
          </div>
        )}
      </div>
    </div>
  );
};

export default Logs;
