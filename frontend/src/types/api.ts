// ABOUTME: TypeScript type definitions for Medhastra API responses
// ABOUTME: Defines interfaces matching backend Pydantic models for type-safe API integration

// Specialty Types
export interface SpecialtyResponse {
  id: string;
  name: string;
  description: string;
  difficulty_level: DifficultyLevel;
  case_count: number;
  average_session_duration: number | null;
}

// Case Types
export interface CaseResponse {
  id: string;
  title: string;
  description: string;
  specialty_id: string;
  specialty_name: string;
  difficulty_level: DifficultyLevel;
  estimated_duration_minutes: number;
  learning_objectives: string[];
  is_completed: boolean;
  patient_age?: number;
  patient_gender?: 'male' | 'female' | 'other';
  completion_rate?: number;
}

// Session Types
export interface SessionResponse {
  id: string;
  student_id: string;
  case_id: string;
  current_phase: TrainingPhase;
  is_completed: boolean;
  started_at: string;
  completed_at?: string;
  score?: number;
  progress?: number;
}

export interface CreateSessionRequest {
  case_id: string;
  config?: SessionConfig;
}

export interface SessionConfig {
  difficulty_override?: DifficultyLevel;
  time_limit_minutes?: number;
  hints_enabled?: boolean;
}

// Enum Types
export type DifficultyLevel = 'beginner' | 'intermediate' | 'advanced';

export type TrainingPhase =
  | 'history_collection'
  | 'review_of_systems'
  | 'physical_examination'
  | 'differential_diagnosis'
  | 'lab_imaging_orders'
  | 'assessment'
  | 'treatment_planning';

// Pagination Types
export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  limit: number;
  has_next: boolean;
  has_previous: boolean;
}

// Error Types
export interface ApiError {
  status: number;
  message: string;
  error_code?: string;
  details?: Record<string, unknown>;
}

// Filter Types
export interface CaseFilters {
  specialty?: string;
  difficulty?: DifficultyLevel;
  completed?: boolean;
  page?: number;
  limit?: number;
}

// Auth Types
export interface AuthUser {
  id: string;
  email: string;
  name: string;
  institution_id: string;
  role: 'student' | 'trainer' | 'admin';
}

export interface AuthResponse {
  access_token: string;
  refresh_token: string;
  user: AuthUser;
  expires_at: string;
  permissions: string[];
}