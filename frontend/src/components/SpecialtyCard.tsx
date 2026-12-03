// ABOUTME: Reusable card component for displaying medical specialty information
// ABOUTME: Shows specialty details with interactive selection capability

import React from 'react';
import { BookOpen, Clock, TrendingUp } from 'lucide-react';
import type { SpecialtyResponse } from '../types/api';

interface SpecialtyCardProps {
  specialty: SpecialtyResponse;
  isSelected?: boolean;
  onSelect: (specialty: SpecialtyResponse) => void;
}

export const SpecialtyCard: React.FC<SpecialtyCardProps> = ({
  specialty,
  isSelected = false,
  onSelect,
}) => {
  const getDifficultyColor = (level: string) => {
    switch (level) {
      case 'beginner':
        return 'text-green-600 bg-green-50';
      case 'intermediate':
        return 'text-yellow-600 bg-yellow-50';
      case 'advanced':
        return 'text-red-600 bg-red-50';
      default:
        return 'text-gray-600 bg-gray-50';
    }
  };

  return (
    <div
      className={`rounded-lg border-2 p-6 cursor-pointer transition-all hover:shadow-lg ${
        isSelected
          ? 'border-blue-500 bg-blue-50'
          : 'border-gray-200 bg-white hover:border-blue-300'
      }`}
      onClick={() => onSelect(specialty)}
    >
      <div className="mb-4">
        <h3 className="text-xl font-semibold text-gray-900">{specialty.name}</h3>
        <p className="mt-2 text-sm text-gray-600">{specialty.description}</p>
      </div>

      <div className="space-y-2">
        <div className="flex items-center text-sm text-gray-500">
          <BookOpen className="mr-2 h-4 w-4" />
          <span>{specialty.case_count} cases available</span>
        </div>

        {specialty.average_session_duration && (
          <div className="flex items-center text-sm text-gray-500">
            <Clock className="mr-2 h-4 w-4" />
            <span>Avg. {specialty.average_session_duration} mins</span>
          </div>
        )}

        <div className="flex items-center">
          <TrendingUp className="mr-2 h-4 w-4 text-gray-500" />
          <span
            className={`text-xs font-medium px-2 py-1 rounded-full ${getDifficultyColor(
              specialty.difficulty_level
            )}`}
          >
            {specialty.difficulty_level.charAt(0).toUpperCase() +
              specialty.difficulty_level.slice(1)}
          </span>
        </div>
      </div>
    </div>
  );
};