// ABOUTME: Zustand store for managing authentication state
// ABOUTME: Handles user sessions, JWT tokens, and auth persistence

import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import type { AuthUser } from '../types/api';

interface AuthState {
  user: AuthUser | null;
  token: string | null;
  refreshToken: string | null;
  permissions: string[];
  isAuthenticated: boolean;

  // Actions
  setAuth: (data: {
    user: AuthUser;
    token: string;
    refreshToken: string;
    permissions: string[];
  }) => void;
  updateToken: (token: string) => void;
  logout: () => void;
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      user: null,
      token: null,
      refreshToken: null,
      permissions: [],
      isAuthenticated: false,

      setAuth: (data) =>
        set({
          user: data.user,
          token: data.token,
          refreshToken: data.refreshToken,
          permissions: data.permissions,
          isAuthenticated: true,
        }),

      updateToken: (token) =>
        set((state) => ({
          ...state,
          token,
        })),

      logout: () =>
        set({
          user: null,
          token: null,
          refreshToken: null,
          permissions: [],
          isAuthenticated: false,
        }),
    }),
    {
      name: 'auth-storage',
      partialize: (state) => ({
        user: state.user,
        token: state.token,
        refreshToken: state.refreshToken,
        permissions: state.permissions,
        isAuthenticated: state.isAuthenticated,
      }),
    }
  )
);