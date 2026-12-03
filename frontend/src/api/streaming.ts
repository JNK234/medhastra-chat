// ABOUTME: API service for real-time agent streaming via SSE
// ABOUTME: Handles session initialization, message sending, and SSE connections

import { apiClient } from './client';

interface InitializeSessionResponse {
  session_id: string;
  initialized: boolean;
  timestamp: string;
}

interface MessageResponse {
  session_id: string;
  messages: Array<{
    role: string;
    content: string;
    timestamp: string;
  }>;
  phase_completed?: boolean;
  current_phase?: string;
}

export const streamingService = {
  /**
   * Initialize agents for a training session
   */
  async initializeSession(sessionId: string): Promise<InitializeSessionResponse> {
    const response = await apiClient.post<InitializeSessionResponse>(
      `/stream/sessions/${sessionId}/initialize`
    );
    return response.data;
  },

  /**
   * Send a message to the agent system
   */
  async sendMessage(sessionId: string, message: string): Promise<MessageResponse> {
    const response = await apiClient.post<MessageResponse>(
      `/stream/sessions/${sessionId}/message`,
      { message }
    );
    return response.data;
  },

  /**
   * Create SSE connection for real-time streaming
   */
  createSSEConnection(
    sessionId: string,
    token: string,
    onMessage: (event: any) => void,
    onError?: (error: Error) => void
  ): EventSource {
    const baseURL = import.meta.env.VITE_API_URL || 'http://localhost:8000';
    const url = `${baseURL}/api/v1/stream/sessions/${sessionId}/sse`;

    // EventSource doesn't support custom headers, so we need to pass token as query param
    const eventSource = new EventSource(`${url}?token=${token}`);

    eventSource.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        onMessage(data);
      } catch (error) {
        console.error('Failed to parse SSE message:', error);
      }
    };

    eventSource.addEventListener('agent_response', (event: any) => {
      try {
        const data = JSON.parse(event.data);
        onMessage({ type: 'agent_response', ...data });
      } catch (error) {
        console.error('Failed to parse agent response:', error);
      }
    });

    eventSource.addEventListener('phase_complete', (event: any) => {
      try {
        const data = JSON.parse(event.data);
        onMessage({ type: 'phase_complete', ...data });
      } catch (error) {
        console.error('Failed to parse phase complete event:', error);
      }
    });

    eventSource.addEventListener('error', (event: any) => {
      if (onError) {
        const data = event.data ? JSON.parse(event.data) : { error: 'Connection error' };
        onError(new Error(data.error || 'SSE connection error'));
      }
    });

    eventSource.onerror = () => {
      if (onError) {
        onError(new Error('SSE connection lost'));
      }
      eventSource.close();
    };

    return eventSource;
  },

  /**
   * Get current agent state
   */
  async getAgentState(sessionId: string): Promise<any> {
    const response = await apiClient.get(`/stream/sessions/${sessionId}/state`);
    return response.data;
  },
};