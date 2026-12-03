// ABOUTME: API service for medical case endpoints
// ABOUTME: Handles fetching cases with filtering and pagination

import apiClient from './client';
import type { CaseResponse, PaginatedResponse, CaseFilters, DifficultyLevel } from '../types/api';

export const casesApi = {
  /**
   * Fetch cases with optional filters
   */
  async getCases(filters?: CaseFilters): Promise<PaginatedResponse<CaseResponse>> {
    const params = new URLSearchParams();

    if (filters?.specialty) params.append('specialty', filters.specialty);
    if (filters?.difficulty) params.append('difficulty', filters.difficulty);
    if (filters?.completed !== undefined) params.append('completed', String(filters.completed));
    if (filters?.page) params.append('page', String(filters.page));
    if (filters?.limit) params.append('limit', String(filters.limit));

    const response = await apiClient.get<PaginatedResponse<CaseResponse>>(`/cases?${params.toString()}`);
    return response.data;
  },

  /**
   * Fetch cases for a specific specialty
   */
  async getCasesBySpecialty(
    specialtyId: string,
    difficulty?: DifficultyLevel,
    completed?: boolean
  ): Promise<CaseResponse[]> {
    const params = new URLSearchParams();
    params.append('specialty_id', specialtyId);

    if (difficulty) params.append('difficulty', difficulty);
    if (completed !== undefined) params.append('completed', String(completed));

    const response = await apiClient.get<CaseResponse[]>(`/cases?${params.toString()}`);
    return response.data;
  },

  /**
   * Fetch a specific case by ID
   */
  async getCase(caseId: string): Promise<CaseResponse> {
    const response = await apiClient.get<CaseResponse>(`/cases/${caseId}`);
    return response.data;
  },

  /**
   * Fetch recommended cases for the current user
   */
  async getRecommendedCases(): Promise<CaseResponse[]> {
    const response = await apiClient.get<CaseResponse[]>('/cases/recommended');
    return response.data;
  },
};

export default casesApi;