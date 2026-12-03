// ABOUTME: API service for medical specialty endpoints
// ABOUTME: Handles fetching specialties and related operations

import apiClient from './client';
import type { SpecialtyResponse } from '../types/api';

export const specialtiesApi = {
  /**
   * Fetch all available medical specialties
   */
  async getSpecialties(): Promise<SpecialtyResponse[]> {
    const response = await apiClient.get<SpecialtyResponse[]>('/specialties');
    return response.data;
  },

  /**
   * Fetch a specific specialty by ID
   */
  async getSpecialty(specialtyId: string): Promise<SpecialtyResponse> {
    const response = await apiClient.get<SpecialtyResponse>(`/specialties/${specialtyId}`);
    return response.data;
  },
};

export default specialtiesApi;