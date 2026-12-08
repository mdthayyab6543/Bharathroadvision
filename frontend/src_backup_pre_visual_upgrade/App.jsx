// frontend/src/App.jsx
// Root component with React Router navigation & Phase 9 Administrator Routes.

import { BrowserRouter, Routes, Route } from 'react-router-dom';
import NavBar from './components/NavBar';
import Footer from './components/Footer';

import Home from './pages/Home';
import Dashboard from './pages/Dashboard';
import Upload from './pages/Upload';
import Detections from './pages/Detections';
import MapView from './pages/MapView';
import About from './pages/About';
import AdminLogin from './pages/admin/AdminLogin';
import AdminLayout from './pages/admin/AdminLayout';
import AdminOverview from './pages/admin/AdminOverview';
import AdminImages from './pages/admin/AdminImages';
import AdminMaintenance from './pages/admin/AdminMaintenance';
import AdminAuditLogs from './pages/admin/AdminAuditLogs';
import ProtectedRoute from './components/ProtectedRoute';
import { AuthProvider } from './context/AuthContext';
import './App.css';

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <NavBar />

        <main className="main-content">
          <Routes>
            {/* Public Routes */}
            <Route path="/" element={<Home />} />
            <Route path="/dashboard" element={<Dashboard />} />
            <Route path="/upload" element={<Upload />} />
            <Route path="/detections" element={<Detections />} />
            <Route path="/records" element={<Detections />} />
            <Route path="/map" element={<MapView />} />
            <Route path="/about" element={<About />} />

            {/* Admin Login */}
            <Route path="/admin/login" element={<AdminLogin />} />

            {/* Protected Admin Routes */}
            <Route path="/admin" element={<ProtectedRoute />}>
              <Route element={<AdminLayout />}>
                <Route path="overview" element={<AdminOverview />} />
                <Route path="images" element={<AdminImages />} />
                <Route path="maintenance" element={<AdminMaintenance />} />
                <Route path="audit-logs" element={<AdminAuditLogs />} />
              </Route>
            </Route>
          </Routes>
        </main>

        <Footer />
      </BrowserRouter>
    </AuthProvider>
  );
}
