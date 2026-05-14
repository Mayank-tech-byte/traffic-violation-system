import React from 'react';
import { reportUrl } from '../api';

const formatViolationType = (type) => {
  if (!type) return 'N/A';
  return type.replace(/_/g, ' ').toUpperCase();
};

const LogsTable = ({ violations, onDelete, canDelete = false }) => {
  const formatDate = (timestamp) => (timestamp ? new Date(timestamp).toLocaleString() : 'N/A');

  if (!violations || violations.length === 0) {
    return (
      <div className="text-center py-12">
        <p className="text-slate-900 font-semibold">No violations recorded yet</p>
        <p className="text-slate-500 text-sm mt-1">Run detection to create evidence entries.</p>
      </div>
    );
  }

  return (
    <div className="overflow-x-auto">
      <table className="w-full">
        <thead>
          <tr className="sticky top-0 z-10 border-b border-slate-200 bg-white/85 backdrop-blur">
            <th className="px-6 py-4 text-left text-xs font-semibold text-slate-500 uppercase tracking-[0.24em]">ID</th>
            <th className="px-6 py-4 text-left text-xs font-semibold text-slate-500 uppercase tracking-[0.24em]">Type</th>
            <th className="px-6 py-4 text-left text-xs font-semibold text-slate-500 uppercase tracking-[0.24em]">Status</th>
            <th className="px-6 py-4 text-left text-xs font-semibold text-slate-500 uppercase tracking-[0.24em]">Timestamp</th>
            <th className="px-6 py-4 text-left text-xs font-semibold text-slate-500 uppercase tracking-[0.24em]">Plate</th>
            <th className="px-6 py-4 text-left text-xs font-semibold text-slate-500 uppercase tracking-[0.24em]">Fine</th>
            <th className="px-6 py-4 text-left text-xs font-semibold text-slate-500 uppercase tracking-[0.24em]">Actions</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-200">
          {violations.map((violation) => (
            <tr key={violation.id} className="hover:bg-slate-50 transition-colors">
              <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-slate-900">{violation.id}</td>
              <td className="px-6 py-4 whitespace-nowrap">
                <span
                  className={`px-2 py-1 rounded-full text-xs font-semibold ${
                    String(violation.type || '').startsWith('no_')
                      ? 'bg-rose-50 text-rose-700 border border-rose-200'
                      : 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                  }`}
                >
                  {formatViolationType(violation.type)}
                </span>
              </td>
              <td className="px-6 py-4 whitespace-nowrap">
                <span
                  className={`px-2 py-1 rounded-full text-xs font-semibold ${
                    (violation.status || 'pending') === 'approved'
                      ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                      : (violation.status || 'pending') === 'rejected'
                        ? 'bg-slate-100 text-slate-700 border border-slate-200'
                        : 'bg-amber-50 text-amber-700 border border-amber-200'
                  }`}
                >
                  {(violation.status || 'pending').toUpperCase()}
                </span>
              </td>
              <td className="px-6 py-4 whitespace-nowrap text-sm text-slate-500">{formatDate(violation.timestamp)}</td>
              <td className="px-6 py-4 whitespace-nowrap text-sm text-slate-700 font-mono">{violation.plate || 'N/A'}</td>
              <td className="px-6 py-4 whitespace-nowrap text-sm text-slate-700">
                Rs. {Number(violation.fine_amount || 0).toLocaleString()}
              </td>
              <td className="px-6 py-4 whitespace-nowrap text-sm">
                <div className="flex gap-2">
                  <a
                    href={reportUrl(violation.id)}
                    target="_blank"
                    rel="noreferrer"
                    className="px-3 py-1.5 bg-slate-900 text-white rounded-xl font-semibold ui-button"
                  >
                    Report
                  </a>
                  {canDelete && (
                    <button
                      onClick={() => onDelete(violation.id)}
                      className="px-3 py-1.5 bg-rose-50 text-rose-700 rounded-xl border border-rose-200 ui-button"
                    >
                      Delete
                    </button>
                  )}
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
};

export default LogsTable;
