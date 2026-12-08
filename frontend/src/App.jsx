// frontend/src/App.jsx
// Root component with React Router 7 navigation & Phase 9 Administrator Routes.
// Optimized with React.lazy and Suspense for performant code-splitting.

import { lazy, Suspense } from 'react';
import { BrowserRouter, Routes, Route } from 'react-router-dom';
import NavBar from './components/NavBar';
import Footer from './components/Footer';
import ProtectedRoute from './components/ProtectedRoute';
import { AuthProvider } from './context/AuthContext';
import './App.css';
import './theme.css';

// Lazy-loaded route components for optimized bundle chunks
const Home = lazy(() => import('./pages/Home'));
const Dashboard = lazy(() => import('./pages/Dashboard'));
const Upload = lazy(() => import('./pages/Upload'));
const Detections = lazy(() => import('./pages/Detections'));
const TrackRepair = lazy(() => import('./pages/TrackRepair'));
const MapView = lazy(() => import('./pages/MapView'));
const About = lazy(() => import('./pages/About'));
const AdminLogin = lazy(() => import('./pages/admin/AdminLogin'));
const AdminLayout = lazy(() => import('./pages/admin/AdminLayout'));
const AdminOverview = lazy(() => import('./pages/admin/AdminOverview'));
const AdminImages = lazy(() => import('./pages/admin/AdminImages'));
const AdminMaintenance = lazy(() => import('./pages/admin/AdminMaintenance'));
const AdminAuditLogs = lazy(() => import('./pages/admin/AdminAuditLogs'));

function RouteLoadingFallback() {
  return (
    <div className="page-container" style={{ textAlign: 'center', padding: '5rem 1rem' }}>
      <div className="state-box state-loading" style={{ display: 'inline-flex', margin: '0 auto' }}>
        <span>Loading Bharat Road Vision module…</span>
      </div>
    </div>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <div className="app-container">
          <NavBar />

          <main className="main-content">
            <Suspense fallback={<RouteLoadingFallback />}>
              <Routes>
                {/* Public Routes */}
                <Route path="/" element={<Home />} />
                <Route path="/dashboard" element={<Dashboard />} />
                <Route path="/upload" element={<Upload />} />
                <Route path="/detections" element={<Detections />} />
                <Route path="/records" element={<Detections />} />
                <Route path="/track" element={<TrackRepair />} />
                <Route path="/map" element={<MapView />} />
                <Route path="/about" element={<About />} />

                {/* Admin Authentication */}
                <Route path="/admin/login" element={<AdminLogin />} />

                {/* Protected Admin Console Routes */}
                <Route path="/admin" element={<ProtectedRoute />}>
                  <Route element={<AdminLayout />}>
                    <Route path="overview" element={<AdminOverview />} />
                    <Route path="images" element={<AdminImages />} />
                    <Route path="maintenance" element={<AdminMaintenance />} />
                    <Route path="records" element={<Detections />} />
                    <Route path="audit-logs" element={<AdminAuditLogs />} />
                  </Route>
                </Route>
              </Routes>
            </Suspense>
          </main>

          <Footer />
        </div>
      </BrowserRouter>
    </AuthProvider>
  );
}
