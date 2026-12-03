// ABOUTME: Page component for displaying and selecting medical cases
// ABOUTME: Shows cases filtered by specialty with search and difficulty filters

import React, { useState, useEffect } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { ArrowLeft, Loader2, AlertCircle, Filter, Search } from 'lucide-react';
import { Button } from '../components/ui/Button';
import { Card, CardContent } from '../components/ui/Card';
import { CaseCard } from '../components/CaseCard';
import { useCasesBySpecialty } from '../hooks/useCases';
import { useSpecialty } from '../hooks/useSpecialties';
import { useCreateSession } from '../hooks/useSessions';
import type { CaseResponse, DifficultyLevel } from '../types/api';
import toast from 'react-hot-toast';

export const Cases: React.FC = () => {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const specialtyId = searchParams.get('specialty') || '';

  const [selectedCase, setSelectedCase] = useState<CaseResponse | null>(null);
  const [difficultyFilter, setDifficultyFilter] = useState<DifficultyLevel | undefined>(undefined);
  const [showCompletedOnly, setShowCompletedOnly] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');

  const { data: specialty, isLoading: specialtyLoading } = useSpecialty(specialtyId);
  const { data: cases, isLoading: casesLoading, error } = useCasesBySpecialty(
    specialtyId,
    difficultyFilter,
    showCompletedOnly
  );
  const createSession = useCreateSession();

  const isLoading = specialtyLoading || casesLoading;

  // Filter cases based on search query
  const filteredCases = cases?.filter(c =>
    c.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
    c.description.toLowerCase().includes(searchQuery.toLowerCase())
  );

  const handleCaseSelect = (medicalCase: CaseResponse) => {
    setSelectedCase(medicalCase);
  };

  const handleStartSession = async () => {
    if (!selectedCase) {
      toast.error('Please select a case first');
      return;
    }

    try {
      const session = await createSession.mutateAsync({
        case_id: selectedCase.id,
      });

      // Navigate to training session
      navigate(`/training/${session.id}`);
    } catch (error) {
      console.error('Failed to create session:', error);
    }
  };

  if (!specialtyId) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-slate-50 to-slate-100 flex items-center justify-center">
        <div className="text-center">
          <AlertCircle className="w-12 h-12 text-red-500 mx-auto mb-4" />
          <h2 className="text-xl font-semibold text-gray-900 mb-2">No Specialty Selected</h2>
          <p className="text-gray-600 mb-4">Please select a specialty first.</p>
          <Button onClick={() => navigate('/specialties')}>
            Select Specialty
          </Button>
        </div>
      </div>
    );
  }

  if (isLoading) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-slate-50 to-slate-100 flex items-center justify-center">
        <div className="text-center">
          <Loader2 className="w-8 h-8 text-blue-500 animate-spin mx-auto mb-4" />
          <p className="text-gray-600">Loading cases...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-slate-50 to-slate-100 flex items-center justify-center">
        <div className="text-center">
          <AlertCircle className="w-12 h-12 text-red-500 mx-auto mb-4" />
          <h2 className="text-xl font-semibold text-gray-900 mb-2">Failed to Load Cases</h2>
          <p className="text-gray-600">Please try refreshing the page.</p>
          <Button onClick={() => window.location.reload()} className="mt-4">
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
          <div className="flex items-center justify-between h-16">
            <div className="flex items-center">
              <Button
                variant="ghost"
                size="sm"
                onClick={() => navigate('/specialties')}
                className="mr-4"
              >
                <ArrowLeft className="w-4 h-4 mr-2" />
                Back
              </Button>
              <div>
                <h1 className="text-xl font-bold text-slate-900">
                  {specialty?.name} Cases
                </h1>
              </div>
            </div>
            {selectedCase && (
              <Button
                onClick={handleStartSession}
                disabled={createSession.isPending}
                className="bg-blue-600 hover:bg-blue-700"
              >
                {createSession.isPending ? (
                  <>
                    <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                    Creating Session...
                  </>
                ) : (
                  'Start Training'
                )}
              </Button>
            )}
          </div>
        </div>
      </header>

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Filters */}
        <Card className="mb-6">
          <CardContent className="p-4">
            <div className="flex flex-col sm:flex-row gap-4">
              {/* Search */}
              <div className="flex-1">
                <div className="relative">
                  <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400 w-4 h-4" />
                  <input
                    type="text"
                    placeholder="Search cases..."
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    className="w-full pl-10 pr-4 py-2 border border-gray-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                </div>
              </div>

              {/* Difficulty Filter */}
              <div className="flex items-center gap-2">
                <Filter className="w-4 h-4 text-gray-500" />
                <select
                  value={difficultyFilter || ''}
                  onChange={(e) => setDifficultyFilter(e.target.value as DifficultyLevel || undefined)}
                  className="px-3 py-2 border border-gray-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                >
                  <option value="">All Difficulties</option>
                  <option value="beginner">Beginner</option>
                  <option value="intermediate">Intermediate</option>
                  <option value="advanced">Advanced</option>
                </select>
              </div>

              {/* Completed Filter */}
              <div className="flex items-center">
                <label className="flex items-center cursor-pointer">
                  <input
                    type="checkbox"
                    checked={showCompletedOnly}
                    onChange={(e) => setShowCompletedOnly(e.target.checked)}
                    className="mr-2 rounded border-gray-300 focus:ring-blue-500"
                  />
                  <span className="text-sm text-gray-700">Completed Only</span>
                </label>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Selected Case Info */}
        {selectedCase && (
          <Card className="mb-6 border-blue-500 bg-blue-50">
            <CardContent className="p-4">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm text-blue-700 font-medium">Selected Case</p>
                  <h3 className="text-lg font-semibold text-gray-900">{selectedCase.title}</h3>
                  <p className="text-sm text-gray-600 mt-1">
                    Duration: {selectedCase.estimated_duration_minutes} minutes •
                    Difficulty: {selectedCase.difficulty_level}
                  </p>
                </div>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => setSelectedCase(null)}
                >
                  Change Selection
                </Button>
              </div>
            </CardContent>
          </Card>
        )}

        {/* Cases Grid */}
        {filteredCases && filteredCases.length > 0 ? (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {filteredCases.map((medicalCase) => (
              <CaseCard
                key={medicalCase.id}
                medicalCase={medicalCase}
                isSelected={selectedCase?.id === medicalCase.id}
                onSelect={handleCaseSelect}
              />
            ))}
          </div>
        ) : (
          <Card>
            <CardContent className="p-12 text-center">
              <AlertCircle className="w-12 h-12 text-gray-400 mx-auto mb-4" />
              <h3 className="text-lg font-semibold text-gray-900 mb-2">No Cases Found</h3>
              <p className="text-gray-600">
                {searchQuery
                  ? 'Try adjusting your search criteria'
                  : 'No cases available for the selected filters'}
              </p>
            </CardContent>
          </Card>
        )}

        {/* Case Stats */}
        {cases && cases.length > 0 && (
          <Card className="mt-8">
            <CardContent className="p-6">
              <div className="grid grid-cols-1 md:grid-cols-4 gap-4 text-center">
                <div>
                  <p className="text-2xl font-bold text-slate-900">{cases.length}</p>
                  <p className="text-sm text-slate-600">Total Cases</p>
                </div>
                <div>
                  <p className="text-2xl font-bold text-green-600">
                    {cases.filter(c => c.is_completed).length}
                  </p>
                  <p className="text-sm text-slate-600">Completed</p>
                </div>
                <div>
                  <p className="text-2xl font-bold text-orange-600">
                    {cases.filter(c => !c.is_completed).length}
                  </p>
                  <p className="text-sm text-slate-600">Remaining</p>
                </div>
                <div>
                  <p className="text-2xl font-bold text-blue-600">
                    {Math.round(
                      (cases.filter(c => c.is_completed).length / cases.length) * 100
                    )}%
                  </p>
                  <p className="text-sm text-slate-600">Progress</p>
                </div>
              </div>
            </CardContent>
          </Card>
        )}
      </div>
    </div>
  );
};