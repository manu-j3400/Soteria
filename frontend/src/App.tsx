import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { Component, ReactNode, Suspense, lazy } from 'react';
import Layout from './components/Layout';
import { AuthProvider } from './context/AuthContext';
import { ThemeProvider } from './context/ThemeContext';
import ProtectedRoute from './components/ProtectedRoute';
import AdminProtectedRoute from './components/AdminProtectedRoute';
import PublicRoute from './components/PublicRoute';

import { Analytics } from '@vercel/analytics/react';

// Each page is its own chunk, so the landing page doesn't download the scanner.
const DesktopHome = lazy(() => import('./pages/DesktopHome'));
const Scanner = lazy(() => import('./pages/Scanner'));
const About = lazy(() => import('./pages/About'));
const BatchScanner = lazy(() => import('./pages/BatchScanner'));
const Login = lazy(() => import('./pages/Login'));
const Signup = lazy(() => import('./pages/Signup'));
const LandingPage = lazy(() => import('./pages/LandingPage'));
const FeaturesPage = lazy(() => import('./pages/FeaturesPage'));
const HowItWorks = lazy(() => import('./pages/HowItWorks'));
const ForgotPassword = lazy(() => import('./pages/ForgotPassword'));
const GithubCallback = lazy(() => import('./pages/GithubCallback'));
const AdminLogin = lazy(() => import('./pages/AdminLogin'));
const AdminDashboard = lazy(() => import('./pages/AdminDashboard'));

class RouteErrorBoundary extends Component<{ children: ReactNode }, { error: Error | null }> {
  state = { error: null };
  static getDerivedStateFromError(error: Error) { return { error }; }
  render() {
    if (this.state.error) {
      return (
        <div className="min-h-screen bg-black flex items-center justify-center p-8">
          <div className="max-w-lg text-center space-y-4">
            <p className="text-xs font-mono text-red-400 uppercase tracking-widest">Page Error</p>
            <p className="text-neutral-400 text-sm font-mono">{(this.state.error as Error).message}</p>
            <button onClick={() => window.location.reload()} className="text-xs text-blue-400 underline">Reload</button>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}

function AuthenticatedLayout({ children }: { children: React.ReactNode }) {
  return (
    <Layout>
      {children}
    </Layout>
  );
}

function App() {
  return (
    <>
      <ThemeProvider>
      <AuthProvider>
            <Router>
              <RouteErrorBoundary>
              <Suspense fallback={<div className="min-h-screen bg-black" />}>
              <Routes>
                {/* PUBLIC ROUTES */}
                <Route path="/" element={<Navigate to="/home" replace />} />
                <Route path="/home" element={<PublicRoute><LandingPage /></PublicRoute>} />
                <Route path="/features" element={<FeaturesPage />} />
                <Route path="/how-it-works" element={<HowItWorks />} />
                <Route path="/login" element={<PublicRoute><Login /></PublicRoute>} />
                <Route path="/signup" element={<PublicRoute><Signup /></PublicRoute>} />
                <Route path="/forgot-password" element={<ForgotPassword />} />

                {/* PROTECTED ROUTES */}
                <Route path="/dashboard" element={
                  <ProtectedRoute>
                    <DesktopHome />
                  </ProtectedRoute>
                } />


                <Route path="/scanner" element={
                  <ProtectedRoute>
                    <AuthenticatedLayout>
                      <Scanner />
                    </AuthenticatedLayout>
                  </ProtectedRoute>
                } />



                <Route path="/about" element={<About />} />

                <Route path="/batch" element={
                  <ProtectedRoute>
                    <AuthenticatedLayout>
                      <BatchScanner />
                    </AuthenticatedLayout>
                  </ProtectedRoute>
                } />

                <Route path="/auth/github/callback" element={<GithubCallback />} />

                {/* ADMIN ROUTES */}
                <Route path="/admin/login" element={<AdminLogin />} />
                <Route path="/admin" element={
                  <AdminProtectedRoute>
                    <AdminDashboard />
                  </AdminProtectedRoute>
                } />

                {/* FALLBACK */}
                <Route path="*" element={<Navigate to="/home" replace />} />

              </Routes>
              </Suspense>
              </RouteErrorBoundary>
            </Router>
      </AuthProvider>
      </ThemeProvider>
      <Analytics />
    </>
  );
}

export default App;
