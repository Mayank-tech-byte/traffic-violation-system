import axios from 'axios';

const API_BASE_URL = 'http://localhost:8000';

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('authToken');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export const login = (username, password) => api.post('/auth/login', { username, password });

export const getCurrentUser = () => api.get('/auth/me');

export const healthCheck = () => api.get('/health');

export const getStats = () => api.get('/stats');

export const getViolations = (limit = 100, offset = 0, type = null) => {
  const params = new URLSearchParams();
  params.append('limit', limit);
  params.append('offset', offset);
  if (type) params.append('violation_type', type);
  return api.get(`/violations?${params.toString()}`);
};

export const getViolation = (id) => api.get(`/violations/${id}`);

export const deleteViolation = (id) => api.delete(`/violations/${id}`);

export const uploadImage = async (file, onProgress) => {
  const formData = new FormData();
  formData.append('file', file);

  return api.post('/upload-image', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
    onUploadProgress: (progressEvent) => {
      if (onProgress && progressEvent.total) {
        const percentCompleted = Math.round((progressEvent.loaded * 100) / progressEvent.total);
        onProgress(percentCompleted);
      }
    },
  });
};

export const uploadVideo = async (file, onProgress) => {
  const formData = new FormData();
  formData.append('file', file);

  return api.post('/upload-video', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
    onUploadProgress: (progressEvent) => {
      if (onProgress && progressEvent.total) {
        const percentCompleted = Math.round((progressEvent.loaded * 100) / progressEvent.total);
        onProgress(percentCompleted);
      }
    },
  });
};

export const reviewViolation = (id, status, notes = '') =>
  api.patch(`/violations/${id}/review`, { status, notes });

export const sendViolationEmail = (violationId, email) =>
  api.post('/send-email', { violation_id: violationId, email });

export const reportUrl = (id) => `${API_BASE_URL}/reports/${id}`;

export const getModelInfo = () => api.get('/model-info');

export default api;
