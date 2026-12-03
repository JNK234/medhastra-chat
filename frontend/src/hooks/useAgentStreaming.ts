// ABOUTME: Custom hook for managing real-time agent streaming via SSE
// ABOUTME: Handles connection lifecycle, message queuing, and state management

import { useState, useEffect, useRef, useCallback } from 'react';
import { streamingService } from '../api/streaming';
import { useAuthStore } from '../store/authStore';
import toast from 'react-hot-toast';

export interface ChatMessage {
  id: string;
  role: 'patient' | 'trainer' | 'student' | 'system';
  content: string;
  timestamp: string;
  metadata?: {
    phase?: string;
    action_type?: string;
    confidence?: number;
  };
}

interface UseAgentStreamingOptions {
  sessionId: string;
  onPhaseComplete?: (phase: string) => void;
  onError?: (error: Error) => void;
}

export const useAgentStreaming = ({
  sessionId,
  onPhaseComplete,
  onError
}: UseAgentStreamingOptions) => {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [isConnected, setIsConnected] = useState(false);
  const [isInitialized, setIsInitialized] = useState(false);
  const [currentPhase, setCurrentPhase] = useState<string>('history_collection');
  const [isTyping, setIsTyping] = useState(false);

  const eventSourceRef = useRef<EventSource | null>(null);
  const { token } = useAuthStore();

  // Initialize agents when hook mounts
  useEffect(() => {
    const initializeAgents = async () => {
      if (!sessionId || isInitialized) return;

      try {
        await streamingService.initializeSession(sessionId);
        setIsInitialized(true);
      } catch (error) {
        console.error('Failed to initialize agents:', error);
        toast.error('Failed to initialize training session');
        onError?.(error as Error);
      }
    };

    initializeAgents();
  }, [sessionId, isInitialized, onError]);

  // Establish SSE connection
  useEffect(() => {
    if (!isInitialized || !token || isConnected) return;

    const connect = () => {
      try {
        const eventSource = streamingService.createSSEConnection(
          sessionId,
          token,
          (event) => {
            if (event.type === 'agent_response') {
              const message: ChatMessage = {
                id: event.message_id || Date.now().toString(),
                role: event.agent_type || 'system',
                content: event.content,
                timestamp: event.timestamp || new Date().toISOString(),
                metadata: {
                  phase: event.phase,
                  action_type: event.action_type,
                  confidence: event.confidence,
                },
              };
              setMessages((prev) => [...prev, message]);
              setIsTyping(false);
            } else if (event.type === 'phase_complete') {
              setCurrentPhase(event.new_phase);
              onPhaseComplete?.(event.new_phase);
              toast.success(`Phase completed: ${event.completed_phase}`);
            } else if (event.type === 'typing') {
              setIsTyping(true);
            }
          },
          (error) => {
            console.error('SSE connection error:', error);
            setIsConnected(false);
            toast.error('Connection to training session lost');
            onError?.(error);
          }
        );

        eventSourceRef.current = eventSource;
        setIsConnected(true);
      } catch (error) {
        console.error('Failed to establish SSE connection:', error);
        onError?.(error as Error);
      }
    };

    connect();

    // Cleanup
    return () => {
      if (eventSourceRef.current) {
        eventSourceRef.current.close();
        eventSourceRef.current = null;
        setIsConnected(false);
      }
    };
  }, [isInitialized, sessionId, token, isConnected, onPhaseComplete, onError]);

  // Send message to agents
  const sendMessage = useCallback(async (content: string) => {
    if (!isInitialized || !content.trim()) return;

    // Add student message to chat immediately
    const studentMessage: ChatMessage = {
      id: Date.now().toString(),
      role: 'student',
      content,
      timestamp: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, studentMessage]);
    setIsTyping(true);

    try {
      // Send to backend - responses will come through SSE
      await streamingService.sendMessage(sessionId, content);
    } catch (error) {
      console.error('Failed to send message:', error);
      toast.error('Failed to send message');
      setIsTyping(false);
      onError?.(error as Error);
    }
  }, [isInitialized, sessionId, onError]);

  // Get current agent state
  const getAgentState = useCallback(async () => {
    try {
      const state = await streamingService.getAgentState(sessionId);
      return state;
    } catch (error) {
      console.error('Failed to get agent state:', error);
      return null;
    }
  }, [sessionId]);

  // Clear messages
  const clearMessages = useCallback(() => {
    setMessages([]);
  }, []);

  // Reconnect to SSE
  const reconnect = useCallback(() => {
    if (eventSourceRef.current) {
      eventSourceRef.current.close();
      eventSourceRef.current = null;
    }
    setIsConnected(false);
    // Will trigger reconnection via useEffect
  }, []);

  return {
    messages,
    isConnected,
    isInitialized,
    currentPhase,
    isTyping,
    sendMessage,
    getAgentState,
    clearMessages,
    reconnect,
  };
};