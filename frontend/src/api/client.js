// frontend/src/api/client.js
// Axios instance pointing at the FastAPI backend.
// All pages import functions from here — not axios directly.
//
// In development, Vite proxies /api → http://localhost:8000 (see vite.config.js),
// so we can use a relative base URL. This avoids CORS issues in the browser.

import axios from 'axios';

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '', // Vite dev proxy locally; VITE_API_BASE_URL in production
  timeout: 120000,   // 2 minutes — YOLO inference on CPU can be slow
});

// ----- Health ---------------------------------------------------------------
export const fetchHealth = () => api.get('/api/health');

// ----- Upload ---------------------------------------------------------------
export const uploadImage = (formData) => api.post('/api/upload', formData);

export const uploadBatchImages = (formData) =>
  api.post('/api/upload/batch', formData, { timeout: 300000 });

export const uploadVideo = (formData) =>
  api.post('/api/upload/video', formData, { timeout: 300000 });

// ----- Detections -----------------------------------------------------------
export const fetchDetections = (page = 1, pageSize = 50, severity = null) => {
  const params = { page, page_size: pageSize };
  if (severity) params.severity = severity;
  return api.get('/api/detections', { params });
};

export const fetchDetection = (id) => api.get(`/api/detections/${id}`);
export const deleteDetection = (id) => api.delete(`/api/detections/${id}`);
export const upvoteDetection = (id) => api.post(`/api/detections/${id}/upvote`);
export const submitRepairFeedback = (id, rating, reopened = false) =>
  api.post(`/api/detections/${id}/feedback`, null, { params: { rating, reopened } });

// ----- Geospatial -----------------------------------------------------------
export const fetchGeoJSON = () => api.get('/api/geospatial/geojson');
export const fetchClusters = () => api.get('/api/clusters');

// ----- Dashboard ------------------------------------------------------------
export const fetchDashboardStats = () => api.get('/api/dashboard/stats');
export const fetchWardLeaderboard = () => api.get('/api/dashboard/ward-leaderboard');
export const fetchDeteriorationForecast = () => api.get('/api/dashboard/forecast');

// ----- Phase 9 Administrator APIs (HttpOnly cookies with credentials: include) --
const adminApi = axios.create({
  baseURL: '',
  withCredentials: true, // Crucial for sending & receiving HttpOnly admin_session cookie
  timeout: 30000,
});

export const adminLogin = (secret, role = 'commissioner') =>
  adminApi.post('/api/admin/login', { secret, role });
export const adminGetSession = () => adminApi.get('/api/admin/session');
export const adminLogout = () => adminApi.post('/api/admin/logout');

export const fetchAdminOverview = () => adminApi.get('/api/admin/overview');

export const fetchAdminImages = (page = 1, pageSize = 20, reviewStatus = 'ALL', search = '', includeDeleted = false) => {
  const params = { page, page_size: pageSize };
  if (reviewStatus && reviewStatus !== 'ALL') params.review_status = reviewStatus;
  if (search) params.search = search;
  if (includeDeleted) params.include_deleted = true;
  return adminApi.get('/api/admin/images', { params });
};

export const fetchAdminImageDetails = (imageId) => adminApi.get(`/api/admin/images/${imageId}`);
export const approveAdminImage = (imageId) => adminApi.post(`/api/admin/images/${imageId}/approve`);
export const rejectAdminImage = (imageId, rejectionReason) =>
  adminApi.post(`/api/admin/images/${imageId}/reject`, { rejection_reason: rejectionReason });
export const deleteAdminImage = (imageId) => adminApi.delete(`/api/admin/images/${imageId}`);

export const fetchAdminMaintenance = (page = 1, pageSize = 25, maintenanceStatus = 'ALL', severity = 'ALL', hasGps = null) => {
  const params = { page, page_size: pageSize };
  if (maintenanceStatus && maintenanceStatus !== 'ALL') params.maintenance_status = maintenanceStatus;
  if (severity && severity !== 'ALL') params.severity = severity;
  if (hasGps !== null) params.has_gps = hasGps;
  return adminApi.get('/api/admin/maintenance', { params });
};

export const updateAdminMaintenance = (recordId, maintenanceStatus, maintenanceNote = null, assignedCrew = null, wardName = null) =>
  adminApi.patch(`/api/admin/maintenance/${recordId}`, {
    maintenance_status: maintenanceStatus,
    maintenance_note: maintenanceNote,
    assigned_crew: assignedCrew,
    ward_name: wardName,
  });

export const uploadRepairPhoto = (recordId, formData) =>
  adminApi.post(`/api/admin/maintenance/${recordId}/repair-photo`, formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });

export const fetchAdminDigest = (period = 'daily') =>
  adminApi.get('/api/admin/maintenance/digest', { params: { period } });

export const fetchContractorScorecard = () =>
  adminApi.get('/api/admin/maintenance/scorecard');

export const sendWebhookAlert = (webhookUrl, message) =>
  adminApi.post('/api/admin/maintenance/webhook-alert', {
    webhook_url: webhookUrl,
    message,
  });

export const bulkAssignMaintenance = (recordIds, assignedCrew, wardName = null) =>
  adminApi.post('/api/admin/maintenance/bulk-assign', {
    record_ids: recordIds,
    assigned_crew: assignedCrew,
    ward_name: wardName,
  });

export const fetchAdminAuditLogs = (page = 1, pageSize = 25, action = null) => {
  const params = { page, page_size: pageSize };
  if (action && action !== 'ALL') params.action = action;
  return adminApi.get('/api/admin/audit-logs', { params });
};

// ----- Error Formatter Helper -----------------------------------------------
export function formatApiError(error) {
  if (error.response) {
    const detail = error.response.data?.detail;
    if (detail) {
      if (typeof detail === 'string') return detail;
      if (Array.isArray(detail)) return detail.map((d) => d.msg || JSON.stringify(d)).join('; ');
      return JSON.stringify(detail);
    }
    if (error.response.status === 503) {
      return 'The backend model is still loading or unavailable (HTTP 503). Please wait a moment and retry.';
    }
    if (error.response.status === 404) {
      return 'Requested resource was not found (HTTP 404).';
    }
    return `Server error (${error.response.status}): ${error.response.statusText || 'Unknown error'}`;
  } else if (error.request) {
    return 'Cannot reach the backend server. Please verify that FastAPI is running on http://localhost:8000.';
  } else {
    return error.message || 'An unexpected error occurred.';
  }
}
