import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api } from "@/lib/api";

export interface AuthUser {
  id: string;
  email: string;
  full_name: string;
  mobile_number: string;
  role: "patient" | "hospital" | "dispensary" | "admin";
  facility_id?: string | null;
  is_demo: boolean;
  patient_profile?: {
    id: string;
    caremesh_id: string;
    city_location: string;
    preferred_language: string;
    emergency_contact_name?: string | null;
    emergency_contact_phone?: string | null;
    accessibility_notes?: string | null;
    registration_mode: string;
  } | null;
  facility?: {
    id: string;
    code: string;
    name: string;
    facility_type: string;
    city: string;
    verification_status: string;
  } | null;
}

interface AuthContextValue {
  user: AuthUser | null;
  loading: boolean;
  refreshUser: () => Promise<AuthUser | null>;
  login: (email: string, password: string) => Promise<AuthUser>;
  demoLogin: (role: "patient" | "hospital" | "dispensary" | "admin") => Promise<AuthUser>;
  registerPatient: (payload: Record<string, unknown>) => Promise<AuthUser>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [loading, setLoading] = useState<boolean>(true);

  const refreshUser = useCallback(async () => {
    try {
      const me = await api.get<AuthUser>("/api/auth/me");
      setUser(me);
      return me;
    } catch {
      setUser(null);
      return null;
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshUser();
  }, [refreshUser]);

  const login = async (email: string, password: string) => {
    const res = await api.post<{ user: AuthUser }>("/api/auth/login", { email, password });
    setUser(res.user);
    return res.user;
  };

  const demoLogin = async (role: "patient" | "hospital" | "dispensary" | "admin") => {
    const res = await api.post<{ user: AuthUser }>("/api/auth/demo-login", { role });
    setUser(res.user);
    return res.user;
  };

  const registerPatient = async (payload: Record<string, unknown>) => {
    const res = await api.post<{ user: AuthUser }>("/api/auth/register", payload);
    setUser(res.user);
    return res.user;
  };

  const logout = async () => {
    try {
      await api.post("/api/auth/logout");
    } finally {
      setUser(null);
    }
  };

  return (
    <AuthContext.Provider
      value={{ user, loading, refreshUser, login, demoLogin, registerPatient, logout }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
