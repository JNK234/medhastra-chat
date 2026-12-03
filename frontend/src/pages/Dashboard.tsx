import React from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Activity,
  Award,
  BookOpen,
  Brain,
  Calendar,
  ChevronRight,
  Clock,
  Heart,
  TrendingUp,
  User,
  LogOut,
  Stethoscope,
} from 'lucide-react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/Card';
import { Button } from '../components/ui/Button';

export const Dashboard: React.FC = () => {
  const navigate = useNavigate();

  const stats = [
    { label: 'Cases Completed', value: '24', icon: BookOpen, color: 'text-blue-500' },
    { label: 'Average Score', value: '87%', icon: TrendingUp, color: 'text-green-500' },
    { label: 'Current Streak', value: '5 days', icon: Activity, color: 'text-orange-500' },
    { label: 'Total Hours', value: '48.5', icon: Clock, color: 'text-purple-500' },
  ];

  const recentSessions = [
    { id: 1, case: 'Chest Pain Evaluation', specialty: 'Cardiology', score: 92, date: '2 hours ago', status: 'completed' },
    { id: 2, case: 'Diabetes Management', specialty: 'Internal Medicine', score: 88, date: 'Yesterday', status: 'completed' },
    { id: 3, case: 'Acute Appendicitis', specialty: 'Surgery', score: 0, date: '2 days ago', status: 'in-progress' },
  ];

  const achievements = [
    { id: 1, name: 'First Case', icon: '🏆', description: 'Completed your first case' },
    { id: 2, name: 'High Scorer', icon: '⭐', description: 'Score above 90% in 5 cases' },
    { id: 3, name: 'Consistent', icon: '🔥', description: '5 day training streak' },
  ];

  const handleLogout = () => {
    localStorage.clear();
    navigate('/login');
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 to-slate-100">
      {/* Header */}
      <header className="bg-white border-b border-slate-200 sticky top-0 z-10">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center h-16">
            <div className="flex items-center">
              <Brain className="w-8 h-8 text-sky-500 mr-3" />
              <span className="font-bold text-xl text-slate-900">Medhastra</span>
            </div>
            <div className="flex items-center space-x-4">
              <button className="flex items-center space-x-2 text-slate-600 hover:text-slate-900">
                <User className="w-5 h-5" />
                <span>Profile</span>
              </button>
              <Button variant="ghost" size="sm" onClick={handleLogout}>
                <LogOut className="w-4 h-4 mr-2" />
                Logout
              </Button>
            </div>
          </div>
        </div>
      </header>

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Welcome Section */}
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-slate-900">Welcome back, Dr. Smith!</h1>
          <p className="text-slate-600 mt-1">Ready to continue your medical training journey?</p>
        </div>

        {/* Quick Actions */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-8">
          <Button
            onClick={() => navigate('/specialties')}
            className="h-auto p-6 flex flex-col items-center justify-center space-y-2 bg-gradient-to-r from-sky-500 to-cyan-600 hover:from-sky-600 hover:to-cyan-700"
          >
            <Stethoscope className="w-8 h-8" />
            <span className="text-lg font-semibold">Start New Session</span>
            <span className="text-sm opacity-90">Choose a specialty and case</span>
          </Button>

          <Button
            variant="secondary"
            className="h-auto p-6 flex flex-col items-center justify-center space-y-2"
          >
            <BookOpen className="w-8 h-8 text-slate-700" />
            <span className="text-lg font-semibold text-slate-700">Continue Learning</span>
            <span className="text-sm text-slate-500">Resume last session</span>
          </Button>

          <Button
            variant="secondary"
            className="h-auto p-6 flex flex-col items-center justify-center space-y-2"
          >
            <Award className="w-8 h-8 text-slate-700" />
            <span className="text-lg font-semibold text-slate-700">View Reports</span>
            <span className="text-sm text-slate-500">Track your progress</span>
          </Button>
        </div>

        {/* Stats Grid */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-8">
          {stats.map((stat) => {
            const Icon = stat.icon;
            return (
              <Card key={stat.label}>
                <CardContent className="p-6">
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="text-sm text-slate-600">{stat.label}</p>
                      <p className="text-2xl font-bold text-slate-900">{stat.value}</p>
                    </div>
                    <Icon className={`w-8 h-8 ${stat.color}`} />
                  </div>
                </CardContent>
              </Card>
            );
          })}
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          {/* Recent Sessions */}
          <div className="lg:col-span-2">
            <Card>
              <CardHeader>
                <CardTitle>Recent Training Sessions</CardTitle>
                <CardDescription>Your latest medical case practices</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  {recentSessions.map((session) => (
                    <div key={session.id} className="flex items-center justify-between p-4 border rounded-lg hover:bg-slate-50">
                      <div className="flex-1">
                        <h4 className="font-medium text-slate-900">{session.case}</h4>
                        <div className="flex items-center space-x-4 mt-1">
                          <span className="text-sm text-slate-500">{session.specialty}</span>
                          <span className="text-sm text-slate-500">{session.date}</span>
                        </div>
                      </div>
                      <div className="flex items-center space-x-3">
                        {session.status === 'completed' ? (
                          <span className="text-2xl font-bold text-green-600">{session.score}%</span>
                        ) : (
                          <span className="text-sm text-orange-600 font-medium">In Progress</span>
                        )}
                        <ChevronRight className="w-5 h-5 text-slate-400" />
                      </div>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          </div>

          {/* Achievements */}
          <div>
            <Card>
              <CardHeader>
                <CardTitle>Recent Achievements</CardTitle>
                <CardDescription>Your medical training milestones</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  {achievements.map((achievement) => (
                    <div key={achievement.id} className="flex items-start space-x-3">
                      <span className="text-2xl">{achievement.icon}</span>
                      <div>
                        <h4 className="font-medium text-slate-900">{achievement.name}</h4>
                        <p className="text-sm text-slate-600">{achievement.description}</p>
                      </div>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>

            {/* Upcoming */}
            <Card className="mt-4">
              <CardHeader>
                <CardTitle>Recommended Next</CardTitle>
                <CardDescription>Based on your performance</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  <div className="flex items-center space-x-3">
                    <Heart className="w-5 h-5 text-red-500" />
                    <div>
                      <p className="font-medium text-slate-900">Myocardial Infarction</p>
                      <p className="text-sm text-slate-600">Cardiology - Advanced</p>
                    </div>
                  </div>
                  <div className="flex items-center space-x-3">
                    <Brain className="w-5 h-5 text-purple-500" />
                    <div>
                      <p className="font-medium text-slate-900">Stroke Management</p>
                      <p className="text-sm text-slate-600">Neurology - Intermediate</p>
                    </div>
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>
        </div>
      </div>
    </div>
  );
};