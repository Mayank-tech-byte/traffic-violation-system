import React, { useEffect, useState } from 'react';
import Navbar from '../components/Navbar';
import ViolationCard from '../components/ViolationCard';
import { deleteViolation, getViolations } from '../api';
import { canAdmin, useAuth } from '../auth';

const Violations = () => {
  const { user } = useAuth();
  const [violations, setViolations] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchViolations();
  }, []);

  const fetchViolations = async () => {
    setLoading(true);
    try {
      const response = await getViolations(200, 0);
      setViolations(response.data.violations || []);
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (id) => {
    if (!canAdmin(user?.role)) return;
    if (window.confirm('Delete this violation?')) {
      await deleteViolation(id);
      fetchViolations();
    }
  };

  return (
    <div className="pb-6">
      <Navbar title="Review Center" />

      <div className="px-4 py-6 lg:px-6 space-y-6">
        <div className="glass-panel rounded-[28px] p-6">
          <p className="text-xs uppercase tracking-[0.3em] text-sky-600">Review pipeline</p>
          <h2 className="mt-2 text-3xl font-extrabold text-slate-900 section-heading">Evidence review</h2>
          <p className="text-sm text-slate-600 mt-2">Approve, reject, and delete violation records.</p>
        </div>

        {loading ? (
          <div className="flex items-center justify-center h-64">
            <div className="glass-panel rounded-2xl px-5 py-4 text-slate-700">Loading review queue</div>
          </div>
        ) : violations.length > 0 ? (
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-4 gap-5">
            {violations.map((violation) => (
              <ViolationCard
                key={violation.id}
                violation={violation}
                onDelete={handleDelete}
                onUpdated={fetchViolations}
              />
            ))}
          </div>
        ) : (
          <div className="glass-panel rounded-[28px] p-12 text-center text-slate-500">
            No violations recorded yet.
          </div>
        )}
      </div>
    </div>
  );
};

export default Violations;
