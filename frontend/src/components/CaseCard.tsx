// ABOUTME: Reusable card component for displaying medical case information
// ABOUTME: Shows case details with difficulty, objectives, and selection capability

import React from 'react';
import { Clock, Target, User, TrendingUp, CheckCircle } from 'lucide-react';
import type { CaseResponse } from '../types/api';

interface CaseCardProps {
  medicalCase: CaseResponse;
  isSelected?: boolean;
  onSelect: (medicalCase: CaseResponse) => void;
}

export const CaseCard: React.FC<CaseCardProps> = ({
  medicalCase,
  isSelected = false,
  onSelect,
}) => {
  const getDifficultyColor = (level: string) => {
    switch (level) {
      case 'beginner':
        return 'text-green-600 bg-green-50 border-green-200';
      case 'intermediate':
        return 'text-yellow-600 bg-yellow-50 border-yellow-200';
      case 'advanced':
        return 'text-red-600 bg-red-50 border-red-200';
      default:
        return 'text-gray-600 bg-gray-50 border-gray-200';
    }
  };

  return (
    <div
      className={`rounded-lg border-2 p-6 cursor-pointer transition-all hover:shadow-lg ${
        isSelected
          ? 'border-blue-500 bg-blue-50'
          : 'border-gray-200 bg-white hover:border-blue-300'
      }`}
      onClick={() => onSelect(medicalCase)}
    >
      <div className="flex justify-between items-start mb-4">
        <div className="flex-1">
          <h3 className="text-lg font-semibold text-gray-900">{medicalCase.title}</h3>
          <p className="text-sm text-gray-600 mt-1">{medicalCase.specialty_name}</p>
        </div>
        {medicalCase.is_completed && (
          <CheckCircle className="w-5 h-5 text-green-500 ml-2" />
        )}
      </div>

      <p className="text-sm text-gray-700 mb-4 line-clamp-2">
        {medicalCase.description}
      </p>

      {medicalCase.patient_age && medicalCase.patient_gender && (
        <div className="flex items-center text-sm text-gray-600 mb-3">
          <User className="mr-2 h-4 w-4" />
          <span>
            {medicalCase.patient_age} years, {medicalCase.patient_gender}
          </span>
        </div>
      )}

      <div className="space-y-2">
        <div className="flex items-center justify-between">
          <div className="flex items-center text-sm text-gray-600">
            <Clock className="mr-2 h-4 w-4" />
            <span>{medicalCase.estimated_duration_minutes} minutes</span>
          </div>
          <span
            className={`text-xs font-medium px-2 py-1 rounded-full border ${getDifficultyColor(
              medicalCase.difficulty_level
            )}`}
          >
            {medicalCase.difficulty_level.charAt(0).toUpperCase() +
              medicalCase.difficulty_level.slice(1)}
          </span>
        </div>

        {medicalCase.learning_objectives && medicalCase.learning_objectives.length > 0 && (
          <div className="mt-3">
            <div className="flex items-center text-xs text-gray-600 mb-1">
              <Target className="mr-1 h-3 w-3" />
              <span className="font-medium">Learning Objectives:</span>
            </div>
            <ul className="text-xs text-gray-600 ml-4 space-y-1">
              {medicalCase.learning_objectives.slice(0, 2).map((objective, index) => (
                <li key={index} className="list-disc">
                  {objective}
                </li>
              ))}
              {medicalCase.learning_objectives.length > 2 && (
                <li className="list-disc text-gray-500">
                  +{medicalCase.learning_objectives.length - 2} more
                </li>
              )}
            </ul>
          </div>
        )}

        {medicalCase.completion_rate !== undefined && (
          <div className="mt-3">
            <div className="flex justify-between text-xs mb-1">
              <span className="text-gray-600">Completion Rate</span>
              <span className="font-medium text-gray-900">
                {medicalCase.completion_rate}%
              </span>
            </div>
            <div className="w-full bg-gray-200 rounded-full h-1.5">
              <div
                className="bg-gradient-to-r from-blue-500 to-cyan-600 h-1.5 rounded-full"
                style={{ width: `${medicalCase.completion_rate}%` }}
              />
            </div>
          </div>
        )}
      </div>

      <button
        className={`w-full mt-4 py-2 px-4 rounded-md font-medium transition-colors ${
          isSelected
            ? 'bg-blue-600 text-white hover:bg-blue-700'
            : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
        }`}
        onClick={(e) => {
          e.stopPropagation();
          onSelect(medicalCase);
        }}
      >
        {isSelected ? 'Selected' : 'Select Case'}
      </button>
    </div>
  );
};