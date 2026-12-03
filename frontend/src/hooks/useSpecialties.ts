// ABOUTME: Custom React Query hook for fetching medical specialties
// ABOUTME: Provides loading state, error handling, and caching for specialty data

import { useQuery } from '@tanstack/react-query';
import { specialtiesApi } from '../api/specialties';

export const useSpecialties = () => {
  return useQuery({
    queryKey: ['specialties'],
    queryFn: specialtiesApi.getSpecialties,
    staleTime: 1000 * 60 * 10, // Consider data stale after 10 minutes
  });
};

export const useSpecialty = (specialtyId: string) => {
  return useQuery({
    queryKey: ['specialty', specialtyId],
    queryFn: () => specialtiesApi.getSpecialty(specialtyId),
    enabled: !!specialtyId,
  });
};