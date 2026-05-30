import axios from 'axios';

// Create Axios instances for the services based on Vite proxy configuration
const apiAuth = axios.create({
  baseURL: '/api/auth'
});

const apiInference = axios.create({
  baseURL: '/api'
});

// Configure interceptor to attach JWT token if present
const attachAuthToken = (config) => {
  const token = localStorage.getItem('token');
  if (token) {
    config.headers['Authorization'] = `Bearer ${token}`;
  }
  return config;
};

apiAuth.interceptors.request.use(attachAuthToken);
apiInference.interceptors.request.use(attachAuthToken);

export const api = {
  auth: {
    loginWithGoogle: async (idToken) => {
      try {
        const response = await apiAuth.post('/google', { idToken });
        const { token, user } = response.data;
        localStorage.setItem('token', token);
        localStorage.setItem('user', JSON.stringify(user));
        return response.data;
      } catch (error) {
        throw new Error(error.response?.data?.message || 'Authentication failed');
      }
    },
    
    getProfile: async () => {
      try {
        const response = await apiAuth.get('/me');
        return response.data;
      } catch (error) {
        throw new Error(error.response?.data?.message || 'Failed to fetch user profile');
      }
    },
    
    logout: () => {
      localStorage.removeItem('token');
      localStorage.removeItem('user');
    }
  },

  inference: {
    uploadScan: async (file, modelType = 'transunet') => {
      const formData = new FormData();
      formData.append('file', file);
      
      try {
        const response = await apiInference.post(`/inference/upload?model_type=${modelType}`, formData, {
          headers: {
            'Content-Type': 'multipart/form-data'
          }
        });
        return response.data;
      } catch (error) {
        throw new Error(error.response?.data?.detail || 'Clinical inference pipeline failed');
      }
    }
  },

  metrics: {
    getBenchmarks: async () => {
      try {
        const response = await apiInference.get('/metrics/benchmark');
        return response.data;
      } catch (error) {
        throw new Error(error.response?.data?.detail || 'Failed to retrieve model benchmarks');
      }
    },
    
    getHistory: async () => {
      try {
        const response = await apiInference.get('/metrics/history');
        return response.data;
      } catch (error) {
        throw new Error(error.response?.data?.detail || 'Failed to retrieve scan history');
      }
    }
  },

  diagnostics: {
    getReport: async () => {
      try {
        const response = await apiInference.get('/diagnostics/report');
        return response.data;
      } catch (error) {
        throw new Error(error.response?.data?.detail || 'Failed to load dataset diagnostics report');
      }
    }
  },

  config: {
    getConfidence: async () => {
      try {
        const response = await apiInference.get('/config/confidence');
        return response.data;
      } catch (error) {
        throw new Error(error.response?.data?.detail || 'Failed to fetch confidence configuration');
      }
    },
    
    updateConfidence: async (w1, w2, w3) => {
      try {
        const response = await apiInference.post('/config/confidence', { w1, w2, w3 });
        return response.data;
      } catch (error) {
        throw new Error(error.response?.data?.detail || 'Failed to save confidence configuration');
      }
    }
  }
};
