// ABOUTME: TypeScript type definitions for Medhastra frontend
// ABOUTME: Matches backend Pydantic models for type safety

export interface User {
  id: string;
  email: string;
  full_name: string;
  role: 'student' | 'trainer' | 'admin';
  institution_id: string;
  created_at: string;
}

export interface AuthResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_at: string;
  user: User;
}

export interface MedicalSpecialty {
  id: string;
  name: string;
  description: string;
  icon_name: string;
  case_count: number;
  completion_percentage?: number;
}

export interface MedicalCase {
  id: string;
  specialty_id: string;
  title: string;
  patient_demographics: {
    age: number;
    gender: string;
    ethnicity?: string;
  };
  chief_complaint: string;
  difficulty_level: 'Beginner' | 'Intermediate' | 'Advanced';
  estimated_duration_minutes: number;
  learning_objectives: string[];
  is_completed?: boolean;
  score?: number;
  locked?: boolean;
}

export interface TrainingSession {
  id: string;
  student_id: string;
  case_id: string;
  current_phase: TrainingPhase;
  phase_progress: PhaseProgress;
  score: number;
  started_at: string;
  completed_at?: string;
  status: 'active' | 'completed' | 'abandoned';
}

export type TrainingPhase =
  | 'history_collection'
  | 'review_of_systems'
  | 'physical_examination'
  | 'differential_diagnosis'
  | 'lab_imaging_orders'
  | 'assessment'
  | 'treatment_planning';

export interface PhaseProgress {
  history_collection: boolean;
  review_of_systems: boolean;
  physical_examination: boolean;
  differential_diagnosis: boolean;
  lab_imaging_orders: boolean;
  assessment: boolean;
  treatment_planning: boolean;
}

export interface ChatMessage {
  id: string;
  role: 'patient' | 'trainer' | 'student';
  content: string;
  timestamp: string;
  metadata?: {
    phase?: TrainingPhase;
    score_update?: number;
    hint?: string;
  };
}

export interface PerformanceReport {
  id: string;
  session_id: string;
  student_id: string;
  overall_score: number;
  phase_scores: Record<TrainingPhase, number>;
  strengths: string[];
  areas_for_improvement: string[];
  trainer_feedback: string;
  generated_at: string;
}

export interface StudentProgress {
  total_cases_completed: number;
  average_score: number;
  current_streak: number;
  specialty_progress: Record<string, number>;
  recent_sessions: TrainingSession[];
  achievements: Achievement[];
}

export interface Achievement {
  id: string;
  name: string;
  description: string;
  icon: string;
  earned_at: string;
}