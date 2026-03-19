import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || "";

// Create axios instance
const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor to add auth token
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('authToken');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Response interceptor for error handling
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      // Token expired or invalid
      localStorage.removeItem('authToken');
      localStorage.removeItem('username');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

// Auth API
export const authAPI = {
  login: async (username, password) => {
    const response = await api.post('/api/auth/login', { username, password });
    return response.data;
  },

  register: async (username, email, password, cvd_type) => {
    const response = await api.post('/api/auth/register', {
      username,
      email,
      password,
      cvd_type,
    });
    return response.data;
  },

  getProfile: async () => {
    const response = await api.get('/api/auth/me');
    return response.data;
  },

  updateProfile: async (profileData) => {
    const response = await api.put('/api/auth/profile', profileData);
    return response.data;
  },
};

// Service APIs
export const serviceAPI = {
  analyzeOutfit: async (
    file,
    city = null,
    mode = 'image',
    duration_seconds = 10,
    interval_seconds = 5,
    max_samples = 5,
    sample_every_n_frames = 30,
    cvd_type = null
  ) => {
    const formData = new FormData();
    formData.append('mode', mode);
    if (file) formData.append('file', file);
    if (city) formData.append('city', city);
    if (cvd_type) formData.append('cvd_type', cvd_type);
    
    // Add mode-specific parameters
    if (mode === 'realtime') {
      formData.append('duration_seconds', duration_seconds.toString());
      formData.append('interval_seconds', interval_seconds.toString());
    } else if (mode === 'video') {
      formData.append('max_samples', max_samples.toString());
      formData.append('sample_every_n_frames', sample_every_n_frames.toString());
    }

    const response = await api.post('/api/outfit/analyze', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  },

  analyzeChart: async (
    file,
    mode = 'image',
    duration_seconds = 10,
    interval_seconds = 5,
    max_samples = 5,
    sample_every_n_frames = 30
  ) => {
    const formData = new FormData();
    formData.append('mode', mode);
    if (file) formData.append('file', file);
    
    if (mode === 'realtime') {
      formData.append('duration_seconds', duration_seconds.toString());
      formData.append('interval_seconds', interval_seconds.toString());
    } else if (mode === 'video') {
      formData.append('max_samples', max_samples.toString());
      formData.append('sample_every_n_frames', sample_every_n_frames.toString());
    }

    const response = await api.post('/api/charts/analyze', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  },

  analyzeTraffic: async (
    file,
    mode = 'image',
    duration_seconds = 10,
    interval_seconds = 5,
    max_samples = 5,
    sample_every_n_frames = 30
  ) => {
    const formData = new FormData();
    formData.append('mode', mode);
    if (file) formData.append('file', file);
    
    if (mode === 'realtime') {
      formData.append('duration_seconds', duration_seconds.toString());
      formData.append('interval_seconds', interval_seconds.toString());
    } else if (mode === 'video') {
      formData.append('max_samples', max_samples.toString());
      formData.append('sample_every_n_frames', sample_every_n_frames.toString());
    }

    const response = await api.post('/api/traffic/analyze', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  },

  analyzeFood: async (
    file,
    item_type = 'generic',
    mode = 'image',
    duration_seconds = 10,
    interval_seconds = 5,
    max_samples = 5,
    sample_every_n_frames = 30
  ) => {
    const formData = new FormData();
    formData.append('mode', mode);
    if (file) formData.append('file', file);
    formData.append('item_type', item_type);
    
    if (mode === 'realtime') {
      formData.append('duration_seconds', duration_seconds.toString());
      formData.append('interval_seconds', interval_seconds.toString());
    } else if (mode === 'video') {
      formData.append('max_samples', max_samples.toString());
      formData.append('sample_every_n_frames', sample_every_n_frames.toString());
    }

    const response = await api.post('/api/food/analyze', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  },

  analyzeColor: async (
    file,
    mode = 'image',
    duration_seconds = 10,
    interval_seconds = 5,
    max_samples = 5,
    sample_every_n_frames = 30
  ) => {
    const formData = new FormData();
    formData.append('mode', mode);
    if (file) formData.append('file', file);
    
    if (mode === 'realtime') {
      formData.append('duration_seconds', duration_seconds.toString());
      formData.append('interval_seconds', interval_seconds.toString());
    } else if (mode === 'video') {
      formData.append('max_samples', max_samples.toString());
      formData.append('sample_every_n_frames', sample_every_n_frames.toString());
    }

    const response = await api.post('/api/colorshade/analyze', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  },

  simulateColorblind: async (file, cvd_type = 'protanopia') => {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('cvd_type', cvd_type);

    const response = await api.post('/api/colorshade/simulate', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  },
};

export default api;

