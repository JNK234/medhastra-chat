// ABOUTME: API client configuration for Medhastra frontend
// ABOUTME: Handles authentication, token refresh, and API communication

import axios, { AxiosError } from 'axios';
import type { AuthResponse, ApiError } from '../types/api';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Token management
let accessToken: string | null = null;
let refreshToken: string | null = null;

// Initialize tokens from auth store
const initializeTokens = () => {
  const authState = localStorage.getItem('auth-storage');
  if (authState) {
    try {
      const parsed = JSON.parse(authState);
      accessToken = parsed.state?.token || localStorage.getItem('access_token');
      refreshToken = parsed.state?.refreshToken || localStorage.getItem('refresh_token');
    } catch (e) {
      // Fall back to old keys
      accessToken = localStorage.getItem('access_token');
      refreshToken = localStorage.getItem('refresh_token');
    }
  } else {
    accessToken = localStorage.getItem('access_token');
    refreshToken = localStorage.getItem('refresh_token');
  }
};

initializeTokens();

export const setTokens = (tokens: { access_token: string; refresh_token: string }) => {
  accessToken = tokens.access_token;
  refreshToken = tokens.refresh_token;

  // Update auth-storage if it exists
  const authState = localStorage.getItem('auth-storage');
  if (authState) {
    try {
      const parsed = JSON.parse(authState);
      parsed.state.token = tokens.access_token;
      parsed.state.refreshToken = tokens.refresh_token;
      localStorage.setItem('auth-storage', JSON.stringify(parsed));
    } catch (e) {
      // Fall back to old keys
      localStorage.setItem('access_token', tokens.access_token);
      localStorage.setItem('refresh_token', tokens.refresh_token);
    }
  } else {
    localStorage.setItem('access_token', tokens.access_token);
    localStorage.setItem('refresh_token', tokens.refresh_token);
  }
};

export const clearTokens = () => {
  accessToken = null;
  refreshToken = null;
  localStorage.removeItem('access_token');
  localStorage.removeItem('refresh_token');
  localStorage.removeItem('user');
};

// Request interceptor to add auth token
apiClient.interceptors.request.use(
  (config) => {
    // Re-initialize tokens on each request to catch updates
    initializeTokens();

    if (accessToken) {
      config.headers.Authorization = `Bearer ${accessToken}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// Response interceptor for token refresh
apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;

    // MVP MODE: Don't redirect on auth errors
    if (error.response?.status === 401 && !originalRequest._retry && refreshToken) {
      originalRequest._retry = true;

      try {
        const response = await axios.post<AuthResponse>(`${API_BASE_URL}/auth/refresh`, {
          refresh_token: refreshToken,
        });

        setTokens(response.data);
        originalRequest.headers.Authorization = `Bearer ${response.data.access_token}`;
        return apiClient(originalRequest);
      } catch (refreshError) {
        // MVP MODE: Don't redirect to login for now
        // clearTokens();
        // window.location.href = '/login';
        return Promise.reject(refreshError);
      }
    }

    return Promise.reject(error);
  }
);

export default apiClient;