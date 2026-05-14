import React, { useState } from 'react';
import { reportUrl, reviewViolation, sendViolationEmail } from '../api';
import { canAdmin, canReview, useAuth } from '../auth';

const formatDate = (timestamp) => (timestamp ? new Date(timestamp).toLocaleString() : 'N/A');
const formatViolationType = (type) => (type ? type.replace(/_/g, ' ').toUpperCase() : 'UNKNOWN');
const isViolationType = (type) => String(type || '').startsWith('no_');
const fallbackLawSection = (type) => {
  if (type === 'no_helmet') return 'Motor Vehicles Act, 1988 - Sections 129 and 194D';
  return 'N/A';
};
const fallbackLawDescription = (type) => {
  if (type === 'no_helmet') return 'Protective headgear violation.';
  return 'Compliance record.';
};

const statusClass = {
  pending: 'bg-amber-50 text-amber-700 border border-amber-200',
  approved: 'bg-emerald-50 text-emerald-700 border border-emerald-200',
  rejected: 'bg-slate-100 text-slate-700 border border-slate-200',
};

const ViolationCard = ({ violation, onDelete, onUpdated }) => {
  const { user } = useAuth();
  const [busy, setBusy] = useState(false);
  const [recipientEmail, setRecipientEmail] = useState('');
  const [emailStatus, setEmailStatus] = useState('');
  const [emailBusy, setEmailBusy] = useState(false);

  const updateReview = async (status) => {
    setBusy(true);
    try {
      await reviewViolation(violation.id, status);
      onUpdated?.();
    } finally {
      setBusy(false);
    }
  };

  const handleSendEmail = async () => {
    if (!recipientEmail.trim()) {
      setEmailStatus('Enter a recipient email address.');
      return;
    }
    setEmailBusy(true);
    setEmailStatus('');
    try {
      const response = await sendViolationEmail(violation.id, recipientEmail.trim());
      setEmailStatus(response.data?.message || 'Email sent successfully.');
      setRecipientEmail('');
    } catch (error) {
      setEmailStatus(error.response?.data?.detail || error.response?.data?.message || 'Email failed.');
    } finally {
      setEmailBusy(false);
    }
  };

  return (
    <div className="glass-panel rounded-[24px] overflow-hidden ui-button">
        <div className="relative h-48 bg-white">
          {violation.image_path ? (
            <img
              src={`http://localhost:8000/images/${violation.id}`}
              alt="Violation evidence"
            className="w-full h-full object-cover transition-transform duration-700 hover:scale-[1.03]"
          />
          ) : (
            <div className="w-full h-full flex items-center justify-center text-slate-400">No image</div>
          )}
        <span className={`absolute top-3 left-3 px-2.5 py-1 rounded-full text-[11px] font-semibold backdrop-blur ${
          isViolationType(violation.type)
            ? 'bg-rose-500 text-white'
            : 'bg-emerald-500 text-white'
        }`}>
          {formatViolationType(violation.type)}
        </span>
        <span className={`absolute top-3 right-3 px-2.5 py-1 rounded-full text-[11px] font-semibold backdrop-blur ${statusClass[violation.status || 'pending']}`}>
          {(violation.status || 'pending').toUpperCase()}
        </span>
        <div className="absolute inset-x-0 bottom-0 h-24 bg-gradient-to-t from-white via-white/40 to-transparent" />
      </div>

      <div className="p-4">
        <div className="grid grid-cols-2 gap-3 text-sm mb-4">
          <div>
            <p className="text-slate-500">Confidence</p>
            <p className="font-semibold text-slate-900">{violation.confidence ? `${(violation.confidence * 100).toFixed(1)}%` : 'N/A'}</p>
          </div>
          <div>
            <p className="text-slate-500">Fine</p>
            <p className="font-semibold text-slate-900">Rs. {Number(violation.fine_amount || 0).toLocaleString()}</p>
          </div>
          <div>
            <p className="text-slate-500">Plate OCR</p>
            <p className="font-mono font-semibold text-slate-900">{violation.plate || 'Not detected'}</p>
          </div>
          <div>
            <p className="text-slate-500">Date</p>
            <p className="font-semibold text-slate-900">{formatDate(violation.timestamp)}</p>
          </div>
        </div>

        <div className="text-xs text-slate-600 bg-sky-50 rounded-2xl p-3 mb-4 border border-sky-100">
          <p className="font-semibold text-slate-900">{violation.law_section || fallbackLawSection(violation.type)}</p>
          <p className="mt-1 text-slate-500">{violation.law_description || fallbackLawDescription(violation.type)}</p>
        </div>

        <div className="flex gap-2 mb-3">
          <a
            href={reportUrl(violation.id)}
            target="_blank"
            rel="noreferrer"
            className="flex-1 text-center px-3 py-2 bg-slate-900 text-white rounded-xl text-sm font-semibold ui-button"
          >
            Report
          </a>
          {canReview(user?.role) && (
            <button
              onClick={handleSendEmail}
              disabled={emailBusy}
              className="px-3 py-2 bg-sky-50 text-sky-700 border border-sky-200 rounded-xl text-sm ui-button disabled:opacity-60"
            >
              {emailBusy ? 'Sending...' : 'Email'}
            </button>
          )}
          {canReview(user?.role) && (
            <button
              onClick={() => updateReview('approved')}
              disabled={busy}
              className="flex-1 text-sm rounded-xl py-2 bg-emerald-500/10 text-emerald-700 border border-emerald-200 ui-button disabled:opacity-50"
            >
              Approve
            </button>
          )}
          {canReview(user?.role) && (
            <button
              onClick={() => updateReview('rejected')}
              disabled={busy}
              className="flex-1 text-sm rounded-xl py-2 bg-slate-100 text-slate-700 border border-slate-200 ui-button disabled:opacity-50"
            >
              Reject
            </button>
          )}
          {canAdmin(user?.role) && (
            <button onClick={() => onDelete?.(violation.id)} className="px-3 py-2 bg-rose-500/10 text-rose-700 border border-rose-200 rounded-xl text-sm ui-button">
              Delete
            </button>
          )}
        </div>

        {canReview(user?.role) && (
          <>
            <div className="flex gap-2 mb-3">
              <input
                type="email"
                value={recipientEmail}
                onChange={(event) => setRecipientEmail(event.target.value)}
                placeholder="recipient@example.com"
                className="min-w-0 flex-1 ui-input rounded-xl px-3 py-2 text-sm"
              />
              <button
                onClick={handleSendEmail}
                disabled={emailBusy || !recipientEmail.trim()}
                className="px-3 py-2 bg-slate-900 text-white rounded-xl text-sm font-semibold ui-button disabled:opacity-60"
              >
                {emailBusy ? 'Sending...' : 'Send'}
              </button>
            </div>
            {emailStatus && <p className="text-xs text-slate-500 mb-3">{emailStatus}</p>}
          </>
        )}
      </div>
    </div>
  );
};

export default ViolationCard;
