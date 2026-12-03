import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Brain,
  Heart,
  Baby,
  Bone,
  Eye,
  Stethoscope,
  Activity,
  Pill,
  Users,
  ArrowLeft,
  AlertCircle,
  Loader2,
} from 'lucide-react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { useSpecialties } from '../hooks/useSpecialties';
import { SpecialtyCard } from '../components/SpecialtyCard';
import type { SpecialtyResponse } from '../types/api';

export const Specialties: React.FC = () => {
  const navigate = useNavigate();
  const { data: specialties, isLoading, error } = useSpecialties();
  const [selectedSpecialty, setSelectedSpecialty] = useState<SpecialtyResponse | null>(null);

  const handleSpecialtySelect = (specialty: SpecialtyResponse) => {
    setSelectedSpecialty(specialty);
    // Navigate to cases page with specialty ID
    navigate(`/cases?specialty=${specialty.id}`);
  };

  if (isLoading) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-slate-50 to-slate-100 flex items-center justify-center">
        <div className="text-center">
          <Loader2 className="w-8 h-8 text-blue-500 animate-spin mx-auto mb-4" />
          <p className="text-gray-600">Loading specialties...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-slate-50 to-slate-100 flex items-center justify-center">
        <div className="text-center">
          <AlertCircle className="w-12 h-12 text-red-500 mx-auto mb-4" />
          <h2 className="text-xl font-semibold text-gray-900 mb-2">Failed to Load Specialties</h2>
          <p className="text-gray-600">Please try refreshing the page.</p>
          <Button
            onClick={() => window.location.reload()}
            className="mt-4"
          >
            Refresh Page
          </Button>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 to-slate-100">
      {/* Header */}
      <header className="bg-white border-b border-slate-200 sticky top-0 z-10">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center h-16">
            <Button
              variant="ghost"
              size="sm"
              onClick={() => navigate('/dashboard')}
              className="mr-4"
            >
              <ArrowLeft className="w-4 h-4 mr-2" />
              Back
            </Button>
            <div className="flex items-center">
              <Brain className="w-8 h-8 text-sky-500 mr-3" />
              <span className="font-bold text-xl text-slate-900">Select Specialty</span>
            </div>
          </div>
        </div>
      </header>

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Page Title */}
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-slate-900">Medical Specialties</h1>
          <p className="text-slate-600 mt-1">Choose a specialty to begin your training session</p>
        </div>

        {/* Specialties Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {specialties?.map((specialty) => (
            <SpecialtyCard
              key={specialty.id}
              specialty={specialty}
              isSelected={selectedSpecialty?.id === specialty.id}
              onSelect={handleSpecialtySelect}
            />
          ))}
        </div>

        {/* Stats Summary - only show if we have data */}
        {specialties && specialties.length > 0 && (
          <Card className="mt-8">
            <CardContent className="p-6">
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-center">
                <div>
                  <p className="text-2xl font-bold text-slate-900">
                    {specialties.length}
                  </p>
                  <p className="text-sm text-slate-600">Available Specialties</p>
                </div>
                <div>
                  <p className="text-2xl font-bold text-blue-600">
                    {specialties.reduce((sum, s) => sum + s.case_count, 0)}
                  </p>
                  <p className="text-sm text-slate-600">Total Cases</p>
                </div>
                <div>
                  <p className="text-2xl font-bold text-green-600">
                    {Math.round(
                      specialties.reduce((sum, s) => sum + (s.average_session_duration || 0), 0) /
                      specialties.filter(s => s.average_session_duration).length
                    ) || 0} mins
                  </p>
                  <p className="text-sm text-slate-600">Avg. Session Duration</p>
                </div>
              </div>
            </CardContent>
          </Card>
        )}
      </div>
    </div>
  );
};