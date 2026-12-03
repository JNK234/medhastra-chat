// ABOUTME: Custom React Query hooks for fetching medical cases
// ABOUTME: Provides filtering, pagination, and caching for case data

import { useQuery } from '@tanstack/react-query';
import { casesApi } from '../api/cases';
import type { CaseFilters, DifficultyLevel } from '../types/api';

export const useCases = (filters?: CaseFilters) => {
  return useQuery({
    queryKey: ['cases', filters],
    queryFn: () => casesApi.getCases(filters),
  });
};

export const useCasesBySpecialty = (
  specialtyId: string,
  difficulty?: DifficultyLevel,
  completed?: boolean
) => {
  return useQuery({
    queryKey: ['cases', 'specialty', specialtyId, difficulty, completed],
    queryFn: () => casesApi.getCasesBySpecialty(specialtyId, difficulty, completed),
    enabled: !!specialtyId,
  });
};

export const useCase = (caseId: string) => {
  return useQuery({
    queryKey: ['case', caseId],
    queryFn: () => casesApi.getCase(caseId),
    enabled: !!caseId,
  });
};

export const useRecommendedCases = () => {
  return useQuery({
    queryKey: ['cases', 'recommended'],
    queryFn: casesApi.getRecommendedCases,
  });
};