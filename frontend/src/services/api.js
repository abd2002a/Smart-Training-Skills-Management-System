import axios from 'axios';

const api = axios.create({
  baseURL: 'http://127.0.0.1:8000',

   withCredentials: true

});

// Request interceptor
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// Response interceptor
api.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error.response?.status;

    // Normalize error message for UI
    let message = 'An unexpected error occurred.';
    const detail = error.response?.data?.detail;

    if (!error.response) {
      message = 'Cannot reach backend server. Please check that the API is running.';
    } else if (typeof detail === 'string') {
      message = detail;
    } else if (Array.isArray(detail)) {
      const msgs = detail
        .map((d) => (typeof d?.msg === 'string' ? d.msg : 'Validation error'))
        .join(' | ');
      if (msgs.trim()) message = msgs;
    } else if (detail && typeof detail === 'object' && typeof detail.msg === 'string') {
      message = detail.msg;
    } else if (status === 500) {
      message = 'Server error. Please try again later.';
    }

    // Dispatch a global event so any page can show an alert at the top
    if (status !== 401) {
      window.dispatchEvent(
        new CustomEvent('global-api-error', {
          detail: {
            type: 'error',
            message,
            status,
          },
        }),
      );
    }

    if (status === 401) {
      localStorage.removeItem('token');
      localStorage.removeItem('user');
      window.location.href = '/login';
    }

    return Promise.reject(error);
  },
);

// Auth API
export const authAPI = {
  login: async (email, password) => {
    const formData = new URLSearchParams();
    formData.append('username', email);
    formData.append('password', password);
    const response = await axios.post('http://127.0.0.1:8000/api/auth/login', formData, {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' }
    });
    return response.data;
  },
  register: (data) => api.post('/api/auth/register', data),
  getMe: () => api.get('/api/auth/me')
};

// Jobs API
export const jobsAPI = {
  getAll: () => api.get('/api/jobs'),
  get: (id) => api.get(`/api/jobs/${id}`),
  create: (data) => api.post('/api/jobs', data),
  update: (id, data) => api.put(`/api/jobs/${id}`, data),
  delete: (id) => api.delete(`/api/jobs/${id}`),
  addSkill: (jobId, data) => api.post(`/api/jobs/${jobId}/skills`, data),
  removeSkill: (jobId, skillId) => api.delete(`/api/jobs/${jobId}/skills/${skillId}`)
};

// Employees API
export const employeesAPI = {
  getAll: () => api.get('/api/employees'),
  get: (id) => api.get(`/api/employees/${id}`),
  getMe: () => api.get('/api/employees/me'),
  create: (data) => api.post('/api/employees', data),
  update: (id, data) => api.put(`/api/employees/${id}`, data),
  delete: (id) => api.delete(`/api/employees/${id}`),
  addSkill: (empId, data) => api.post(`/api/employees/${empId}/skills`, data),
  removeSkill: (empId, skillId) => api.delete(`/api/employees/${empId}/skills/${skillId}`)
};

// Trainings API
export const trainingsAPI = {
  getAll: () => api.get('/api/trainings'),
  getActive: () => api.get('/api/trainings/active'),
  get: (id) => api.get(`/api/trainings/${id}`),
  create: (data) => api.post('/api/trainings', data),
  update: (id, data) => api.put(`/api/trainings/${id}`, data),
  delete: (id) => api.delete(`/api/trainings/${id}`),
  addSkill: (trainingId, data) => api.post(`/api/trainings/${trainingId}/skills`, data),
  removeSkill: (trainingId, skillId) => api.delete(`/api/trainings/${trainingId}/skills/${skillId}`),
  
  // Training Requests
  getAllRequests: (status) => api.get('/api/trainings/requests/all', { params: { status_filter: status } }),
  getMyRequests: () => api.get('/api/trainings/requests/my'),
  createRequest: (trainingId) => api.post('/api/trainings/requests', { training_id: trainingId }),
  updateRequest: (id, data) => api.put(`/api/trainings/requests/${id}`, data),
  approveRequest: (id) => api.post(`/api/trainings/requests/${id}/approve`),
  rejectRequest: (id, notes) => api.post(`/api/trainings/requests/${id}/reject`, null, { params: { admin_notes: notes } })
};

// Analytics API
export const analyticsAPI = {
  getSkillGaps: (empId) => api.get(`/api/analytics/skill-gaps/${empId}`),
  getMySkillGaps: () => api.get('/api/analytics/skill-gaps/me'),
  getRecommendations: (empId) => api.get(`/api/analytics/training-recommendations/${empId}`),
  getOrgReport: () => api.get('/api/analytics/organization-report'),
  getDashboardStats: () => api.get('/api/analytics/dashboard-stats'),
  getTrainingMatches: (trainingId) => api.get(`/api/analytics/training-matches/${trainingId}`)
};

export default api;
