import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider } from './contexts/AuthContext';
import { ToastProvider } from './contexts/ToastContext';
import { SettingsProvider } from './contexts/SettingsContext';
import Navbar from './components/layout/Navbar';
import Home from './pages/Home';
import Services from './pages/Services';
import Login from './components/auth/Login';
import Register from './components/auth/Register';
import Profile from './pages/Profile';
import OutfitBuddy from './components/services/OutfitBuddy';
import ChartsBuddy from './components/services/ChartsBuddy';
import TrafficBuddy from './components/services/TrafficBuddy';
import FoodBuddy from './components/services/FoodBuddy';
import ColorShade from './components/services/ColorShade';
import ProtectedRoute from './components/ProtectedRoute';
import './App.css';

const AppContent = () => {
  return (
    <>
      <Navbar />
      <main>
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
          <Route
            path="/profile"
            element={
              <ProtectedRoute>
                <Profile />
              </ProtectedRoute>
            }
          />
          <Route
            path="/services"
            element={
              <ProtectedRoute>
                <Services />
              </ProtectedRoute>
            }
          />
          <Route
            path="/services/outfit"
            element={
              <ProtectedRoute>
                <OutfitBuddy />
              </ProtectedRoute>
            }
          />
          <Route
            path="/services/charts"
            element={
              <ProtectedRoute>
                <ChartsBuddy />
              </ProtectedRoute>
            }
          />
          <Route
            path="/services/traffic"
            element={
              <ProtectedRoute>
                <TrafficBuddy />
              </ProtectedRoute>
            }
          />
          <Route
            path="/services/food"
            element={
              <ProtectedRoute>
                <FoodBuddy />
              </ProtectedRoute>
            }
          />
          <Route
            path="/services/color"
            element={
              <ProtectedRoute>
                <ColorShade />
              </ProtectedRoute>
            }
          />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
    </>
  );
};

const App = () => {
  return (
    <Router>
      <ToastProvider>
        <SettingsProvider>
          <AuthProvider>
            <AppContent />
          </AuthProvider>
        </SettingsProvider>
      </ToastProvider>
    </Router>
  );
};

export default App;
