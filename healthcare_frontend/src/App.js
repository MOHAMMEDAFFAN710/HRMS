import React, { useContext } from "react";
import { useLocation } from "react-router-dom";

import {
  BrowserRouter as Router,
  Routes,
  Route,
  Navigate,
} from "react-router-dom";

import AppointmentList from "./components/AppointmentList";
import AppointmentDetails from "./pages/AppointmentDetails";
import Telemedicine from "./pages/Telemedicine";
import VideoConsult from "./pages/VideoConsult";
import ChatConsult from "./pages/ChatConsult";
import Login from "./pages/Login";
import Register from "./pages/Register";
import ExperienceLanding from "./components/ExperienceLanding";
import Profile from "./pages/Profile";
import Dataset from "./pages/Dataset";
import MLDashboard from "./pages/MLDashboard";
import Analytics from "./pages/Analytics";
import HealthAwareness from "./pages/HealthAwareness";
import CarelinePageHeader from "./components/CarelinePageHeader";
import GlobalPhotoBackdrop from "./components/GlobalPhotoBackdrop";
import GlobalTranslationLayer from "./components/GlobalTranslationLayer";
import { AuthContext, AuthProvider } from "./contexts/AuthContext";
import { LanguageProvider } from "./contexts/LanguageContext";
import "./App.css";

const ProtectedRoute = ({ children }) => {
  const { user, loading } = useContext(AuthContext);
  const location = useLocation();

  if (loading) return <div className="loading-spinner">Loading...</div>;
  if (!user) return <Navigate to="/login" replace state={{ from: `${location.pathname}${location.search}` }} />;
  return children;
};

const DoctorOnlyRoute = ({ children }) => {
  const { user, loading } = useContext(AuthContext);

  if (loading) return <div className="loading-spinner">Loading...</div>;
  if (user?.role !== "doctor") return <Navigate to="/appointments" replace />;
  return children;
};

function App() {
  return (
    <div className="app-container">
      <GlobalTranslationLayer />
      <GlobalPhotoBackdrop />
      <div className="main-content">
        <Routes>
          <Route path="/" element={<ExperienceLanding />} />
          <Route path="/health-awareness" element={<HealthAwareness />} />

          <Route
            path="/appointments"
            element={
              <ProtectedRoute>
                <>
                  <CarelinePageHeader />
                  <AppointmentList />
                </>
              </ProtectedRoute>
            }
          />

          <Route
            path="/appointments/:appointmentId"
            element={
              <ProtectedRoute>
                <>
                  <CarelinePageHeader />
                  <AppointmentDetails />
                </>
              </ProtectedRoute>
            }
          />

          <Route
            path="/profile"
            element={
              <ProtectedRoute>
                <>
                  <CarelinePageHeader />
                  <Profile />
                </>
              </ProtectedRoute>
            }
          />

          <Route
            path="/analytics"
            element={
              <ProtectedRoute>
                <>
                  <CarelinePageHeader />
                  <Analytics />
                </>
              </ProtectedRoute>
            }
          />

          <Route
            path="/dataset"
            element={
              <ProtectedRoute>
                <DoctorOnlyRoute>
                  <>
                    <CarelinePageHeader />
                    <Dataset />
                  </>
                </DoctorOnlyRoute>
              </ProtectedRoute>
            }
          />

          <Route
            path="/model-insights"
            element={
              <ProtectedRoute>
                <DoctorOnlyRoute>
                  <>
                    <CarelinePageHeader />
                    <MLDashboard />
                  </>
                </DoctorOnlyRoute>
              </ProtectedRoute>
            }
          />

          <Route
            path="/telemedicine"
            element={
              <ProtectedRoute>
                <Telemedicine />
              </ProtectedRoute>
            }
          />

          {/* VideoConsult reads ?appointment=<id> from this dedicated route. */}
          <Route
            path="/video-consult"
            element={
              <ProtectedRoute>
                <VideoConsult />
              </ProtectedRoute>
            }
          />

          <Route
            path="/chat-consult"
            element={
              <ProtectedRoute>
                <ChatConsult />
              </ProtectedRoute>
            }
          />

          <Route path="/login" element={<Login role="patient" />} />
          <Route path="/doctor-login" element={<Login role="doctor" />} />
          <Route path="/register" element={<Register />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </div>
    </div>
  );
}

const RootApp = () => (
  <Router>
    <LanguageProvider>
      <AuthProvider>
        <App />
      </AuthProvider>
    </LanguageProvider>
  </Router>
);

export default RootApp;
