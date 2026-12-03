// ABOUTME: Chat message component for displaying agent messages
// ABOUTME: Handles different message types with appropriate styling and icons

import React from 'react';
import { User, Bot, GraduationCap, AlertCircle } from 'lucide-react';
import type { ChatMessage } from '../hooks/useAgentStreaming';

interface ChatMessageProps {
  message: ChatMessage;
  isCurrentUser?: boolean;
}

export const ChatMessage: React.FC<ChatMessageProps> = ({ message, isCurrentUser = false }) => {
  const getRoleIcon = () => {
    switch (message.role) {
      case 'patient':
        return <User className="w-5 h-5" />;
      case 'trainer':
        return <GraduationCap className="w-5 h-5" />;
      case 'student':
        return null; // No icon for student messages
      case 'system':
        return <AlertCircle className="w-5 h-5" />;
      default:
        return <Bot className="w-5 h-5" />;
    }
  };

  const getRoleColor = () => {
    switch (message.role) {
      case 'patient':
        return 'bg-blue-100 text-blue-900';
      case 'trainer':
        return 'bg-green-100 text-green-900';
      case 'student':
        return '';
      case 'system':
        return 'bg-yellow-100 text-yellow-900';
      default:
        return 'bg-gray-100 text-gray-900';
    }
  };

  const getRoleLabel = () => {
    switch (message.role) {
      case 'patient':
        return 'Patient';
      case 'trainer':
        return 'Trainer';
      case 'student':
        return 'You';
      case 'system':
        return 'System';
      default:
        return 'Unknown';
    }
  };

  const formatTimestamp = (timestamp: string) => {
    return new Date(timestamp).toLocaleTimeString('en-US', {
      hour: '2-digit',
      minute: '2-digit',
    });
  };

  return (
    <div
      className={`flex ${
        message.role === 'student' ? 'justify-end' : 'justify-start'
      } mb-4`}
    >
      <div
        className={`max-w-2xl ${
          message.role === 'student' ? 'order-2' : 'order-1'
        }`}
      >
        <div className="flex items-start space-x-2">
          {message.role !== 'student' && (
            <div className={`p-2 rounded-full ${getRoleColor()}`}>
              {getRoleIcon()}
            </div>
          )}
          <div className="flex-1">
            <div className="flex items-center space-x-2 mb-1">
              <span className="text-xs font-medium text-slate-600">
                {getRoleLabel()}
              </span>
              <span className="text-xs text-slate-400">
                {formatTimestamp(message.timestamp)}
              </span>
              {message.metadata?.phase && (
                <span className="text-xs px-2 py-0.5 bg-slate-100 text-slate-600 rounded-full">
                  {message.metadata.phase}
                </span>
              )}
              {message.metadata?.confidence !== undefined && (
                <span className="text-xs text-slate-500">
                  Confidence: {Math.round(message.metadata.confidence * 100)}%
                </span>
              )}
            </div>
            <div
              className={`p-3 rounded-lg ${
                message.role === 'student'
                  ? 'bg-sky-500 text-white'
                  : message.role === 'trainer'
                  ? 'bg-green-50 text-green-900 border border-green-200'
                  : message.role === 'system'
                  ? 'bg-yellow-50 text-yellow-900 border border-yellow-200'
                  : 'bg-white border border-slate-200'
              }`}
            >
              <p className="text-sm whitespace-pre-wrap">{message.content}</p>
              {message.metadata?.action_type && (
                <div className="mt-2 text-xs opacity-75">
                  Action: {message.metadata.action_type}
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};