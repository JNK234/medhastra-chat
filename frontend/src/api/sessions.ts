// ABOUTME: API service for training session endpoints
// ABOUTME: Handles session creation, management, and interaction

import apiClient from './client';
import type { SessionResponse, CreateSessionRequest } from '../types/api';

export const sessionsApi = {
  /**
   * Create a new training session
   */
  async createSession(request: CreateSessionRequest): Promise<SessionResponse> {
    const response = await apiClient.post<SessionResponse>('/sessions', request);
    return response.data;
  },

  /**
   * Get session details
   */
  async getSession(sessionId: string): Promise<SessionResponse> {
    const response = await apiClient.get<SessionResponse>(`/sessions/${sessionId}`);
    return response.data;
  },

  /**
   * Get all sessions for current user
   */
  async getSessions(): Promise<SessionResponse[]> {
    const response = await apiClient.get<SessionResponse[]>('/sessions');
    return response.data;
  },

  /**
   * Update session (e.g., mark as abandoned)
   */
  async updateSession(sessionId: string, data: Partial<SessionResponse>): Promise<SessionResponse> {
    const response = await apiClient.patch<SessionResponse>(`/sessions/${sessionId}`, data);
    return response.data;
  },

  /**
   * Complete a session and get final score
   */
  async completeSession(sessionId: string): Promise<SessionResponse> {
    const response = await apiClient.post<SessionResponse>(`/sessions/${sessionId}/complete`);
    return response.data;
  },
};

export default sessionsApi;