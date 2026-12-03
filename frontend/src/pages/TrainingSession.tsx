import React, { useState, useRef, useEffect } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import {
  ArrowLeft,
  Send,
  User,
  Bot,
  GraduationCap,
  CheckCircle,
  Circle,
  MessageSquare,
  Lightbulb,
  AlertCircle,
  Loader2,
  WifiOff,
  Wifi,
} from 'lucide-react';
import { Button } from '../components/ui/Button';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/Card';
import { useSession } from '../hooks/useSessions';
import { useCase } from '../hooks/useCases';
import { useAgentStreaming } from '../hooks/useAgentStreaming';
import { ChatMessage } from '../components/ChatMessage';
import type { TrainingPhase } from '../types/api';
import toast from 'react-hot-toast';

const allPhases: { id: TrainingPhase; name: string }[] = [
  { id: 'history_collection', name: 'History Collection' },
  { id: 'review_of_systems', name: 'Review of Systems' },
  { id: 'physical_examination', name: 'Physical Exam' },
  { id: 'differential_diagnosis', name: 'Differential Diagnosis' },
  { id: 'lab_imaging_orders', name: 'Lab & Imaging' },
  { id: 'assessment', name: 'Assessment' },
  { id: 'treatment_planning', name: 'Treatment Plan' },
];


export const TrainingSession: React.FC = () => {
  const navigate = useNavigate();
  const { sessionId } = useParams<{ sessionId: string }>();
  const { data: session, isLoading: sessionLoading } = useSession(sessionId || '');
  const { data: caseData, isLoading: caseLoading } = useCase(session?.case_id || '');

  const [inputValue, setInputValue] = useState('');
  const messagesEndRef = useRef<HTMLDivElement>(null);

  // Real-time streaming hook
  const {
    messages,
    isConnected,
    isInitialized,
    currentPhase,
    isTyping,
    sendMessage,
    reconnect,
  } = useAgentStreaming({
    sessionId: sessionId || '',
    onPhaseComplete: (phase) => {
      toast.success(`Moving to phase: ${phase}`);
    },
    onError: (error) => {
      console.error('Streaming error:', error);
      toast.error('Connection error. Please refresh the page.');
    },
  });

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleSend = async () => {
    if (!inputValue.trim() || !isConnected) return;

    const message = inputValue.trim();
    setInputValue('');

    // Send message through streaming service
    await sendMessage(message);
  };


  const getPhaseStatus = (phaseId: TrainingPhase) => {
    const phaseToUse = currentPhase || session?.current_phase;
    if (!phaseToUse) return { completed: false, current: false };
    const currentIndex = allPhases.findIndex(p => p.id === phaseToUse);
    const phaseIndex = allPhases.findIndex(p => p.id === phaseId);

    return {
      completed: phaseIndex < currentIndex,
      current: phaseIndex === currentIndex,
    };
  };

  if (sessionLoading || caseLoading) {
    return (
      <div className="h-screen flex items-center justify-center bg-slate-50">
        <div className="text-center">
          <Loader2 className="w-8 h-8 text-blue-500 animate-spin mx-auto mb-4" />
          <p className="text-gray-600">Loading session...</p>
        </div>
      </div>
    );
  }

  if (!session || !caseData) {
    return (
      <div className="h-screen flex items-center justify-center bg-slate-50">
        <div className="text-center">
          <AlertCircle className="w-12 h-12 text-red-500 mx-auto mb-4" />
          <h2 className="text-xl font-semibold text-gray-900 mb-2">Session Not Found</h2>
          <p className="text-gray-600 mb-4">The training session could not be loaded.</p>
          <Button onClick={() => navigate('/specialties')}>
            Back to Specialties
          </Button>
        </div>
      </div>
    );
  }

  return (
    <div className="h-screen flex bg-slate-50">
      {/* Sidebar */}
      <div className="w-80 bg-white border-r border-slate-200 flex flex-col">
        <div className="p-4 border-b border-slate-200">
          <Button
            variant="ghost"
            size="sm"
            onClick={() => navigate('/dashboard')}
            className="mb-4"
          >
            <ArrowLeft className="w-4 h-4 mr-2" />
            Exit Session
          </Button>
          <h2 className="font-semibold text-slate-900">Case Information</h2>
          <p className="text-sm text-slate-600 mt-1">{caseData.title}</p>
          <p className="text-xs text-slate-500">
            {caseData.specialty_name} - {caseData.difficulty_level}
          </p>
        </div>

        <div className="flex-1 overflow-y-auto p-4">
          <h3 className="font-medium text-slate-900 mb-3">Training Phases</h3>
          <div className="space-y-2">
            {allPhases.map((phase) => {
              const status = getPhaseStatus(phase.id);
              return (
                <div
                  key={phase.id}
                  className={`flex items-center space-x-3 p-2 rounded-lg ${
                    status.current ? 'bg-sky-50 border border-sky-200' : ''
                  }`}
                >
                  {status.completed ? (
                    <CheckCircle className="w-5 h-5 text-green-500" />
                  ) : (
                    <Circle className="w-5 h-5 text-slate-400" />
                  )}
                  <span
                    className={`text-sm ${
                      status.current ? 'font-medium text-sky-700' : 'text-slate-600'
                    }`}
                  >
                    {phase.name}
                  </span>
                </div>
              );
            })}
          </div>

          <div className="mt-6 space-y-3">
            <Card>
              <CardContent className="p-3">
                <div className="flex items-center space-x-2 text-amber-600">
                  <Lightbulb className="w-4 h-4" />
                  <span className="text-sm font-medium">Hint Available</span>
                </div>
                <p className="text-xs text-slate-600 mt-1">
                  Consider asking about risk factors
                </p>
              </CardContent>
            </Card>

            <Card>
              <CardContent className="p-3">
                <div className="flex items-center justify-between">
                  <span className="text-sm text-slate-600">Connection</span>
                  <div className="flex items-center gap-2">
                    {isConnected ? (
                      <>
                        <Wifi className="w-4 h-4 text-green-500" />
                        <span className="text-sm text-green-600">Connected</span>
                      </>
                    ) : (
                      <>
                        <WifiOff className="w-4 h-4 text-red-500" />
                        <span className="text-sm text-red-600">Disconnected</span>
                      </>
                    )}
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>
        </div>

        <div className="p-4 border-t border-slate-200">
          {!isConnected ? (
            <Button className="w-full" onClick={reconnect}>
              Reconnect to Session
            </Button>
          ) : (
            <Button className="w-full" variant="outline">
              Request Trainer Help
            </Button>
          )}
        </div>
      </div>

      {/* Chat Area */}
      <div className="flex-1 flex flex-col">
        <div className="bg-white border-b border-slate-200 p-4">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-xl font-semibold text-slate-900">Medical Training Session</h1>
              <p className="text-sm text-slate-600">
                Phase: {allPhases.find(p => p.id === (currentPhase || session.current_phase))?.name || 'Unknown'}
              </p>
            </div>
            <div className="flex items-center space-x-2">
              <span className="text-sm text-slate-500">Session Time:</span>
              <span className="text-sm font-medium text-slate-900">12:34</span>
            </div>
          </div>
        </div>

        {/* Messages */}
        <div className="flex-1 overflow-y-auto p-6">
          {messages.length === 0 && isInitialized && (
            <div className="text-center py-12">
              <MessageSquare className="w-12 h-12 text-slate-300 mx-auto mb-4" />
              <p className="text-slate-500">
                Start the conversation by asking the patient about their symptoms.
              </p>
            </div>
          )}
          {messages.map((message) => (
            <ChatMessage
              key={message.id}
              message={message}
              isCurrentUser={message.role === 'student'}
            />
          ))}
          {isTyping && (
            <div className="flex justify-start">
              <div className="flex items-center space-x-2 p-3 bg-white border border-slate-200 rounded-lg">
                <div className="flex space-x-1">
                  <div className="w-2 h-2 bg-slate-400 rounded-full animate-bounce" />
                  <div className="w-2 h-2 bg-slate-400 rounded-full animate-bounce" style={{ animationDelay: '0.1s' }} />
                  <div className="w-2 h-2 bg-slate-400 rounded-full animate-bounce" style={{ animationDelay: '0.2s' }} />
                </div>
              </div>
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>

        {/* Input Area */}
        <div className="bg-white border-t border-slate-200 p-4">
          <div className="flex space-x-2">
            <input
              type="text"
              value={inputValue}
              onChange={(e) => setInputValue(e.target.value)}
              onKeyPress={(e) => e.key === 'Enter' && handleSend()}
              placeholder="Type your medical question or examination finding..."
              className="flex-1 px-4 py-2 border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-sky-500"
            />
            <Button
              onClick={handleSend}
              disabled={!inputValue.trim() || !isConnected || isTyping}
            >
              {isTyping ? (
                <Loader2 className="w-4 h-4 animate-spin" />
              ) : (
                <Send className="w-4 h-4" />
              )}
            </Button>
          </div>
          <p className="text-xs text-slate-500 mt-2">
            {!isConnected
              ? 'Connection lost. Please reconnect to continue.'
              : isInitialized
              ? 'Remember to be thorough in your examination and consider all relevant symptoms'
              : 'Initializing training session...'}
          </p>
        </div>
      </div>
    </div>
  );
};