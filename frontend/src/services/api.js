import axios from 'axios';

// API Base URL (defaults to current origin via Vite proxy, or direct backend)
const API_BASE_URL = (typeof import.meta !== 'undefined' && import.meta.env?.VITE_API_BASE_URL) || '';

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 60000, // 60s timeout for video processing
});

// Interceptor for error handling
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    const errorMsg =
      error.response?.data?.detail ||
      error.response?.data?.message ||
      error.message ||
      'An unexpected network or server error occurred.';
    return Promise.reject(new Error(errorMsg));
  }
);

// -------------------------------------------------------------
// System Health
// -------------------------------------------------------------
export const getHealth = async () => {
  const response = await apiClient.get('/health');
  return response.data;
};

// -------------------------------------------------------------
// Products API (CRUD)
// -------------------------------------------------------------
export const getProducts = async (params = {}) => {
  const response = await apiClient.get('/products', { params });
  return response.data;
};

export const getProduct = async (id) => {
  const response = await apiClient.get(`/products/${id}`);
  return response.data;
};

export const createProduct = async (productData) => {
  const response = await apiClient.post('/products', productData);
  return response.data;
};

export const updateProduct = async (id, productData) => {
  const response = await apiClient.put(`/products/${id}`, productData);
  return response.data;
};

export const deleteProduct = async (id) => {
  const response = await apiClient.delete(`/products/${id}`);
  return response.data;
};

// -------------------------------------------------------------
// Inventory API
// -------------------------------------------------------------
export const getInventory = async (params = {}) => {
  const response = await apiClient.get('/inventory', { params });
  return response.data;
};

export const getInventorySummary = async () => {
  const response = await apiClient.get('/inventory/summary');
  return response.data;
};

export const auditInventory = async (inventoryIdOrData, maybeData) => {
  if (maybeData !== undefined && (typeof inventoryIdOrData === 'number' || typeof inventoryIdOrData === 'string')) {
    const response = await apiClient.post(`/inventory/${inventoryIdOrData}/audit`, maybeData);
    return response.data;
  }
  const response = await apiClient.post('/inventory/audit', inventoryIdOrData);
  return response.data;
};

// -------------------------------------------------------------
// Stock Alerts API
// -------------------------------------------------------------
export const getAlerts = async (params = {}) => {
  const response = await apiClient.get('/alerts', { params });
  return response.data;
};

export const getAlertsSummary = async () => {
  const response = await apiClient.get('/alerts/summary');
  return response.data;
};

export const acknowledgeAlert = async (id) => {
  const response = await apiClient.post(`/alerts/${id}/acknowledge`);
  return response.data;
};

export const resolveAlert = async (id) => {
  const response = await apiClient.post(`/alerts/${id}/resolve`);
  return response.data;
};

export const acknowledgeAllAlerts = async () => {
  const response = await apiClient.post('/alerts/acknowledge-all');
  return response.data;
};

export const resolveAllAlerts = async () => {
  const response = await apiClient.post('/alerts/resolve-all');
  return response.data;
};

// -------------------------------------------------------------
// AI Detection API (Image & Video)
// -------------------------------------------------------------
export const getModelInfo = async (mode = 'retail') => {
  const response = await apiClient.get('/detect/model-info', { params: { mode } });
  return response.data;
};

export const detectImage = async (formData) => {
  const response = await apiClient.post('/detect/image', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  });
  return response.data;
};

export const detectVideo = async (formData) => {
  const response = await apiClient.post('/detect/video', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  });
  return response.data;
};

// -------------------------------------------------------------
// Detection History API
// -------------------------------------------------------------
export const getDetectionHistory = async (params = {}) => {
  const response = await apiClient.get('/history', { params });
  return response.data;
};

export const getHistoryItem = async (id) => {
  const response = await apiClient.get(`/history/${id}`);
  return response.data;
};

export default {
  getHealth,
  getProducts,
  getProduct,
  createProduct,
  updateProduct,
  deleteProduct,
  getInventory,
  getInventorySummary,
  auditInventory,
  getAlerts,
  getAlertsSummary,
  acknowledgeAlert,
  resolveAlert,
  acknowledgeAllAlerts,
  resolveAllAlerts,
  detectImage,
  detectVideo,
  getModelInfo,
  getDetectionHistory,
  getHistoryItem,
};
