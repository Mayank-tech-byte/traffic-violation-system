import React, { useRef, useState } from 'react';
import { uploadVideo } from '../api';

const UploadForm = () => {
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [status, setStatus] = useState(null);
  const fileInputRef = useRef(null);

  const setSelected = (selectedFile) => {
    if (!selectedFile) return;
    setFile(selectedFile);
    setPreview(URL.createObjectURL(selectedFile));
    setStatus(null);
    setProgress(0);
  };

  const handleUpload = async () => {
    if (!file) return;
    setUploading(true);
    setStatus(null);
    try {
      await uploadVideo(file, setProgress);
      setStatus({ type: 'success', message: 'Upload complete. Processing started in background.' });
      setFile(null);
      setPreview(null);
      setProgress(0);
    } catch (error) {
      setStatus({ type: 'error', message: error.response?.data?.detail || 'Upload failed' });
    } finally {
      setUploading(false);
    }
  };

  const handleReset = () => {
    setFile(null);
    setPreview(null);
    setProgress(0);
    setStatus(null);
    if (fileInputRef.current) fileInputRef.current.value = '';
  };

  return (
    <div className="max-w-4xl mx-auto">
      <div className="glass-panel rounded-[28px] p-6 lg:p-7">
        <div className="flex flex-col lg:flex-row lg:items-end lg:justify-between gap-4 mb-5">
          <div>
          <p className="text-xs uppercase tracking-[0.3em] text-sky-600">Evidence upload</p>
          <h2 className="mt-2 text-3xl font-extrabold text-slate-900 section-heading">Upload a traffic video</h2>
          <p className="text-sm text-slate-600 mt-2">The system samples frames, detects violations, and stores evidence automatically.</p>
        </div>
          {file && (
            <button
              onClick={handleUpload}
              disabled={uploading}
              className="ui-button px-5 py-2.5 bg-slate-900 text-white rounded-xl font-semibold disabled:opacity-60"
            >
              {uploading ? `Uploading... ${progress}%` : 'Upload & Process'}
            </button>
          )}
        </div>

        <div
          onDrop={(event) => {
            event.preventDefault();
            setSelected(event.dataTransfer.files?.[0]);
          }}
          onDragOver={(event) => event.preventDefault()}
          onClick={() => fileInputRef.current?.click()}
          className="group border border-dashed border-slate-200 rounded-[26px] p-8 text-center bg-slate-50 hover:bg-white transition-colors cursor-pointer"
        >
          <input
            ref={fileInputRef}
            type="file"
            accept="video/*"
            onChange={(event) => setSelected(event.target.files?.[0])}
            className="hidden"
          />

          {preview ? (
            <div className="space-y-4">
              <video src={preview} className="w-full max-h-96 rounded-2xl mx-auto border border-slate-200" controls muted />
              <p className="text-sm text-slate-600">{file?.name}</p>
            </div>
          ) : (
            <div className="py-10">
              <p className="text-lg font-semibold text-slate-900">Drop a video file here</p>
              <p className="text-sm text-slate-500 mt-2">or click to browse (MP4, AVI, MOV, MKV)</p>
            </div>
          )}
        </div>

        {uploading && (
          <div className="mt-5 w-full bg-slate-200 rounded-full h-2 overflow-hidden">
            <div className="bg-gradient-to-r from-sky-500 to-teal-500 h-2 rounded-full transition-all duration-300" style={{ width: `${progress}%` }} />
          </div>
        )}

        {status && (
          <div
          className={`mt-5 p-4 rounded-2xl border ${
            status.type === 'success'
                ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                : 'bg-rose-50 text-rose-700 border-rose-200'
            }`}
          >
            {status.message}
          </div>
        )}

        {file && (
          <div className="mt-5 flex gap-3">
            <button
              onClick={handleReset}
              disabled={uploading}
              className="ui-button px-5 py-2.5 bg-white text-slate-700 rounded-xl font-semibold border border-slate-200 disabled:opacity-60"
            >
              Reset
            </button>
          </div>
        )}
      </div>

      <div className="mt-6 glass-panel rounded-[28px] p-6">
        <h3 className="font-semibold text-slate-900 mb-2 section-heading">Processing flow</h3>
        <ol className="text-sm text-slate-600 space-y-1 list-decimal list-inside">
          <li>Upload a traffic video file</li>
          <li>Frames are sampled and analyzed</li>
          <li>Evidence images are saved for violations</li>
          <li>Review and export from Review Center and Logs</li>
        </ol>
      </div>
    </div>
  );
};

export default UploadForm;
