import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { DashboardSkeleton } from "@/components/ui/skeleton";
import { AuthProvider, useAuth } from "@/context/AuthContext";
import { LanguageProvider } from "@/context/LanguageContext";
import { ThemeProvider } from "@/context/ThemeContext";
import { ToastProvider } from "@/context/ToastContext";
import { AdminCompliancePage } from "@/pages/AdminCompliancePage";
import { AuthPage } from "@/pages/AuthPage";
import { DispensaryPortal } from "@/pages/DispensaryPortal";
import { HospitalPortal } from "@/pages/HospitalPortal";
import { LandingPage } from "@/pages/LandingPage";
import { PatientPortal } from "@/pages/PatientPortal";
import { PrivacyPolicyPage } from "@/pages/PrivacyPolicyPage";

const RoleGuard: React.FC<{
  allowedRole: "patient" | "hospital" | "dispensary" | "admin";
  children: React.ReactNode;
}> = ({ allowedRole, children }) => {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <div className="mx-auto max-w-6xl p-8">
        <DashboardSkeleton />
      </div>
    );
  }
  if (!user) {
    return <Navigate to="/login" replace />;
  }
  if (user.role !== allowedRole) {
    return <Navigate to={`/${user.role}`} replace />;
  }
  return <>{children}</>;
};

export const App: React.FC = () => {
  return (
    <ThemeProvider>
      <LanguageProvider>
        <ToastProvider>
        <AuthProvider>
          <BrowserRouter>
            <Routes>
              <Route path="/" element={<LandingPage />} />
              <Route path="/login" element={<AuthPage />} />
              <Route path="/privacy" element={<PrivacyPolicyPage />} />
              <Route
                path="/patient"
                element={
                  <RoleGuard allowedRole="patient">
                    <PatientPortal />
                  </RoleGuard>
                }
              />
              <Route
                path="/hospital"
                element={
                  <RoleGuard allowedRole="hospital">
                    <HospitalPortal />
                  </RoleGuard>
                }
              />
              <Route
                path="/dispensary"
                element={
                  <RoleGuard allowedRole="dispensary">
                    <DispensaryPortal />
                  </RoleGuard>
                }
              />
              <Route
                path="/admin"
                element={
                  <RoleGuard allowedRole="admin">
                    <AdminCompliancePage />
                  </RoleGuard>
                }
              />
              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </BrowserRouter>
        </AuthProvider>
      </ToastProvider>
      </LanguageProvider>
    </ThemeProvider>
  );
};

export default App;
