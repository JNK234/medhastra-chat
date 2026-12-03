import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Heart, Brain, Stethoscope } from 'lucide-react';
import { Button } from '../components/ui/Button';
import { Input } from '../components/ui/Input';
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from '../components/ui/Card';
import { authService } from '../api/auth';
import { useAuthStore } from '../store/authStore';
import toast from 'react-hot-toast';

export const Login: React.FC = () => {
  const navigate = useNavigate();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState('');

  const setAuth = useAuthStore((state) => state.setAuth);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsLoading(true);
    setError('');

    try {
      // Try real auth first
      const response = await authService.login(email, password);

      // Store auth data
      setAuth({
        user: response.user,
        token: response.access_token,
        refreshToken: response.refresh_token,
        permissions: response.permissions,
      });

      // Store in localStorage for the old auth check
      localStorage.setItem('user', JSON.stringify(response.user));

      toast.success('Login successful!');
      navigate('/dashboard');
    } catch (error) {
      console.error('Login failed:', error);

      // Fall back to demo mode for testing
      if (email === 'demo@example.com' && password === 'demo123') {
        const demoUser = {
          id: 'demo-user',
          email: email,
          first_name: 'Demo',
          last_name: 'User',
          role: 'student',
          is_active: true,
          created_at: new Date().toISOString(),
        };

        setAuth({
          user: demoUser,
          token: 'demo-token',
          refreshToken: 'demo-rtok',
          permissions: ['student'],
        });

        localStorage.setItem('user', JSON.stringify(demoUser));
        toast.success('Demo mode activated!');
        navigate('/dashboard');
      } else {
        setError('Invalid credentials. Try demo@example.com / demo123');
      }
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-sky-50 to-cyan-100 flex items-center justify-center p-4">
      <div className="w-full max-w-md">
        <div className="text-center mb-8">
          <div className="flex justify-center mb-4">
            <div className="relative">
              <Heart className="w-12 h-12 text-red-500 absolute -left-4 top-0 animate-pulse" />
              <Brain className="w-16 h-16 text-sky-500 z-10 relative" />
              <Stethoscope className="w-12 h-12 text-teal-500 absolute -right-4 top-0" />
            </div>
          </div>
          <h1 className="text-3xl font-bold text-slate-900">Medhastra</h1>
          <p className="text-slate-600 mt-2">AI-Powered Medical Training Platform</p>
        </div>

        <Card>
          <CardHeader>
            <CardTitle>Welcome Back</CardTitle>
            <CardDescription>Enter your credentials to continue your medical training</CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit} className="space-y-4">
              <Input
                label="Email"
                type="email"
                placeholder="student.medical@example.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
              <Input
                label="Password"
                type="password"
                placeholder="••••••••"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
              />
              {error && (
                <div className="bg-red-50 text-red-600 p-3 rounded-md text-sm">
                  {error}
                </div>
              )}
              <Button
                type="submit"
                className="w-full"
                disabled={isLoading}
              >
                {isLoading ? (
                  <span className="flex items-center">
                    <svg className="animate-spin -ml-1 mr-3 h-5 w-5 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                      <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                      <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                    </svg>
                    Signing in...
                  </span>
                ) : (
                  'Sign In'
                )}
              </Button>
            </form>
          </CardContent>
          <CardFooter className="flex justify-center">
            <p className="text-sm text-slate-600">
              Don't have an account?{' '}
              <button
                onClick={() => navigate('/register')}
                className="text-sky-600 hover:text-sky-700 font-medium"
              >
                Register
              </button>
            </p>
          </CardFooter>
        </Card>

        <div className="mt-6 text-center">
          <p className="text-xs text-slate-500">
            Demo credentials: demo@example.com / demo123
          </p>
        </div>
      </div>
    </div>
  );
};