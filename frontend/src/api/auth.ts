// ABOUTME: Authentication service for handling login, registration, and token management
// ABOUTME: Provides methods for user authentication and session management

import axios from 'axios';
import type { AuthResponse } from '../types/api';

const baseURL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

// Create a separate axios instance for auth to avoid circular dependencies
const authClient = axios.create({
  baseURL: `${baseURL}/api/v1`,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const authService = {
  /**
   * Login with username/email and password
   */
  async login(username: string, password: string): Promise<AuthResponse> {
    const response = await authClient.post<AuthResponse>('/auth/login', {
      username,
      password,
    });
    return response.data;
  },

  /**
   * Register a new user
   */
  async register(data: {
    email: string;
    password: string;
    first_name: string;
    last_name: string;
    role?: string;
  }): Promise<AuthResponse> {
    const response = await authClient.post<AuthResponse>('/auth/register', data);
    return response.data;
  },

  /**
   * Refresh access token using refresh token
   */
  async refreshToken(refreshToken: string): Promise<AuthResponse> {
    const response = await authClient.post<AuthResponse>('/auth/refresh', {
      refresh_token: refreshToken,
    });
    return response.data;
  },

  /**
   * Logout user
   */
  async logout(token: string): Promise<void> {
    await authClient.post(
      '/auth/logout',
      {},
      {
        headers: {
          Authorization: `Bearer ${token}`,
        },
      }
    );
  },

  /**
   * Get current user info
   */
  async getCurrentUser(token: string): Promise<AuthResponse['user']> {
    const response = await authClient.get<AuthResponse['user']>('/auth/me', {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    });
    return response.data;
  },
};