import React, { useState } from 'react';
import Navbar from '../components/Navbar';
import { uploadImage, reportUrl, sendViolationEmail } from '../api';
import { canReview, useAuth } from '../auth';

const TestImage = () => {
  const [selectedImage, setSelectedImage] = useState(null);
  const [preview, setPreview] = useState(null);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [recipientEmail, setRecipientEmail] = useState('');
  const [emailStatus, setEmailStatus] = useState('');
  const [emailBusy, setEmailBusy] = useState(false);
  const { user } = useAuth();

  const handleImageSelect = (file) => {
    if (!file || !file.type.startsWith('image/')) return;
    setSelectedImage(file);
    setPreview(URL.createObjectURL(file));
    setResult(null);
    setError(null);
  };

  const handleSubmit = async () => {
    if (!selectedImage) return;
    setLoading(true);
    setError(null);

    try {
      const response = await uploadImage(selectedImage);
      setResult(response.data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Detection failed');
    } finally {
      setLoading(false);
    }
  };

  const compliantClass = 'helmet';
  const violationClass = 'no_helmet';
  const violationCount = result?.detections?.filter((det) => det.class_name === violationClass) || [];
  const compliantCount = result?.detections?.filter((det) => det.class_name === compliantClass) || [];

  const handleSendEmail = async () => {
    if (!result?.violation_id) return;
    if (!recipientEmail.trim()) {
      setEmailStatus('Enter a recipient email address.');
      return;
    }
    setEmailBusy(true);
    setEmailStatus('');
    try {
      const response = await sendViolationEmail(result.violation_id, recipientEmail.trim());
      setEmailStatus(response.data?.message || 'Email sent successfully.');
      setRecipientEmail('');
    } catch (err) {
      setEmailStatus(err.response?.data?.detail || err.response?.data?.message || 'Email failed.');
    } finally {
      setEmailBusy(false);
    }
  };

  return (
    <div className="pb-6">
      <Navbar title="Image Detection" />

      <div className="px-4 py-6 lg:px-6">
        <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
          <div className="xl:col-span-2 glass-panel rounded-[28px] p-5 lg:p-6">
            <div className="flex items-center justify-between mb-4">
              <div>
                <p className="text-xs uppercase tracking-[0.3em] text-sky-600">Inference view</p>
                <h2 className="mt-2 text-2xl font-extrabold text-slate-900 section-heading">Evidence preview</h2>
                <p className="text-sm text-slate-600 mt-2">Upload a traffic scene and run bike helmet detection.</p>
              </div>
              {selectedImage && (
                <button
                  onClick={handleSubmit}
                  disabled={loading}
                  className="ui-button px-5 py-2.5 bg-slate-900 text-white rounded-xl font-semibold disabled:opacity-60"
                >
                  {loading ? 'Detecting...' : 'Run Detection'}
                </button>
              )}
            </div>

            <div
              onDrop={(e) => {
                e.preventDefault();
                handleImageSelect(e.dataTransfer.files[0]);
              }}
              onDragOver={(e) => e.preventDefault()}
              onClick={() => document.getElementById('image-input').click()}
              className="border border-dashed border-slate-200 rounded-[26px] min-h-[420px] bg-slate-50 flex items-center justify-center cursor-pointer overflow-hidden"
            >
              <input
                id="image-input"
                type="file"
                accept="image/*"
                onChange={(e) => handleImageSelect(e.target.files[0])}
                className="hidden"
              />
              {result?.result_image_url ? (
                <img
                  src={`http://localhost:8000${result.result_image_url}`}
                  alt="Detection result"
                  className="w-full h-full object-contain"
                />
              ) : preview ? (
                <img src={preview} alt="Preview" className="w-full h-full object-contain" />
              ) : (
                <div className="text-center text-slate-500">
                  <p className="font-semibold">Click or drag an image here</p>
                  <p className="text-sm mt-1">JPG, PNG, BMP, and WebP are supported</p>
                </div>
              )}
            </div>
          </div>

          <div className="space-y-4">
            {error && (
              <div className="bg-rose-50 border border-rose-200 text-rose-700 rounded-2xl p-4">
                {error}
              </div>
            )}

            {result ? (
              <>
                <div className={`rounded-[26px] border p-5 ${result.violation_detected ? 'bg-rose-50 border-rose-200' : 'bg-emerald-50 border-emerald-200'}`}>
                  <p className="text-sm font-semibold uppercase tracking-[0.2em] text-slate-500">
                    {result.violation_detected ? 'Violation detected' : 'No violation detected'}
                  </p>
                  <h3 className="text-2xl font-bold mt-2 text-slate-900">
                    {result.violation_detected ? 'No Helmet found' : 'Helmet detected'}
                  </h3>
                  {result.violation_detected && (
                    <p className="text-sm mt-2 text-slate-700">
                      Fine Rs. {Number(result.fine_amount || 0).toLocaleString()} under {result.law_section}.
                    </p>
                  )}
                </div>

                <div className="glass-panel rounded-[26px] p-5">
                  <h3 className="font-semibold text-slate-900 mb-3 section-heading">Detection Summary</h3>
                  <div className="grid grid-cols-2 gap-3 text-sm">
                    <div className="bg-slate-50 rounded-2xl p-3 border border-slate-200">
                      <p className="text-slate-500">No Helmet</p>
                      <p className="text-2xl font-bold text-rose-600">{violationCount.length}</p>
                    </div>
                    <div className="bg-slate-50 rounded-2xl p-3 border border-slate-200">
                      <p className="text-slate-500">Helmet</p>
                      <p className="text-2xl font-bold text-emerald-700">{compliantCount.length}</p>
                    </div>
                    <div className="bg-slate-50 rounded-2xl p-3 col-span-2 border border-slate-200">
                      <p className="text-slate-500">Plate OCR</p>
                      <p className="font-mono font-bold text-slate-900">{result.plate || 'Not detected'}</p>
                    </div>
                  </div>
                </div>

                {result.violation_detected && (
                  <div className="glass-panel rounded-[26px] p-5">
                    <h3 className="font-semibold text-slate-900 mb-2 section-heading">Report Details</h3>
                    <p className="text-sm text-slate-600 mb-3">{result.law_description}</p>
                    {result.violation_id && (
                      <a
                        href={reportUrl(result.violation_id)}
                        target="_blank"
                        rel="noreferrer"
                        className="block text-center bg-slate-900 text-white rounded-xl py-2 font-semibold ui-button"
                        >
                          Open Exportable Report
                        </a>
                    )}
                    {result.violation_id && canReview(user?.role) && (
                      <div className="mt-4 space-y-2">
                        <div className="flex gap-2">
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
                            {emailBusy ? 'Sending...' : 'Send Email'}
                          </button>
                        </div>
                        {emailStatus && <p className="text-xs text-slate-500">{emailStatus}</p>}
                      </div>
                    )}
                  </div>
                )}

                <div className="glass-panel rounded-[26px] p-5">
                  <h3 className="font-semibold text-slate-900 mb-3 section-heading">All Boxes</h3>
                  <div className="space-y-2 max-h-64 overflow-auto">
                    {result.detections?.map((det, idx) => (
                      <div key={idx} className="flex items-center justify-between text-sm bg-slate-50 rounded-2xl p-3 border border-slate-200">
                        <span className={det.class_name === compliantClass ? 'text-emerald-700 font-semibold' : 'text-rose-700 font-semibold'}>
                          {det.class_name.replace('_', ' ').toUpperCase()}
                        </span>
                        <span className="text-slate-600">{(det.confidence * 100).toFixed(1)}%</span>
                      </div>
                    ))}
                  </div>
                </div>
              </>
          ) : (
              <div className="glass-panel rounded-[26px] p-5">
                <h3 className="font-semibold text-slate-900 mb-2 section-heading">Result Visualization</h3>
                <p className="text-sm text-slate-600">The result view will show annotated evidence, detection counts, OCR plate text, fine amount, and report actions after processing.</p>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default TestImage;
