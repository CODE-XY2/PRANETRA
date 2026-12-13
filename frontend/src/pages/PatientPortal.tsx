import React, { useCallback, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  Activity,
  AlertTriangle,
  Bell,
  Building2,
  CheckCircle2,
  ClipboardList,
  Clock,
  HeartHandshake,
  Home,
  IndianRupee,
  LogOut,
  MapPin,
  MessageSquarePlus,
  Phone,
  Search,
  ShieldAlert,
  Siren,
  Sparkles,
  UserRound,
} from "lucide-react";
import { CaremeshLogo } from "@/components/CaremeshLogo";
import { FacilityMap, type MapFacilityItem } from "@/components/FacilityMap";
import { FreshnessBadge } from "@/components/FreshnessBadge";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Modal } from "@/components/ui/dialog";
import { Input, Select, Textarea } from "@/components/ui/input";
import { DashboardSkeleton } from "@/components/ui/skeleton";
import { BRAND_CONFIG } from "@/config/brand";
import { useAuth } from "@/context/AuthContext";
import { LanguageToggle, useLanguage } from "@/context/LanguageContext";
import { ThemeToggle } from "@/context/ThemeContext";
import { useToast } from "@/context/ToastContext";
import { api } from "@/lib/api";
import { formatCurrencyINR, formatDateTime } from "@/lib/utils";

type PatientTab = "home" | "find-care" | "sos" | "requests" | "profile";

export const PatientPortal: React.FC = () => {
  const { user, logout, refreshUser } = useAuth();
  const { showToast } = useToast();
  const { t } = useLanguage();
  const navigate = useNavigate();

  const [tab, setTab] = useState<PatientTab>("home");
  const [loading, setLoading] = useState(true);

  const [dashboard, setDashboard] = useState<any>(null);
  const [facilities, setFacilities] = useState<any[]>([]);
  const [notifications, setNotifications] = useState<any[]>([]);
  const [bedRequests, setBedRequests] = useState<any[]>([]);
  const [sosRequests, setSosRequests] = useState<any[]>([]);
  const [referrals, setReferrals] = useState<any[]>([]);

  // Find Care filters (supports both Hospitals and Dispensaries)
  const [facilityTypeFilter, setFacilityTypeFilter] = useState<"" | "hospital" | "dispensary">("");
  const [searchText, setSearchText] = useState("");
  const [cityFilter, setCityFilter] = useState("");
  const [deptFilter, setDeptFilter] = useState("");
  const [serviceFilter, setServiceFilter] = useState("");
  const [emergencyOnly, setEmergencyOnly] = useState(false);

  // Affordable Matching form (Workflow B)
  const [matchService, setMatchService] = useState("General Ward Care");
  const [matchLocation, setMatchLocation] = useState("Bengaluru");
  const [matchBudget, setMatchBudget] = useState("1500");
  const [matchVerifiedOnly, setMatchVerifiedOnly] = useState(false);
  const [matchResults, setMatchResults] = useState<any | null>(null);
  const [matchingBusy, setMatchingBusy] = useState(false);

  // Bed request modal
  const [bedModalFacility, setBedModalFacility] = useState<any | null>(null);
  const [bedType, setBedType] = useState<"general" | "icu">("general");
  const [bedService, setBedService] = useState("General Ward Care (Per Day)");
  const [bedBudget, setBedBudget] = useState("1500");
  const [bedNotes, setBedNotes] = useState("");
  const [submittingBed, setSubmittingBed] = useState(false);

  // SOS form (Workflow A)
  const [sosLocation, setSosLocation] = useState("Indiranagar, Bengaluru");
  const [sosSummary, setSosSummary] = useState("");
  const [sosPhone, setSosPhone] = useState("");
  const [submittingSos, setSubmittingSos] = useState(false);

  // Feedback form
  const [fbFacilityId, setFbFacilityId] = useState("");
  const [fbRating, setFbRating] = useState("5");
  const [fbCategory, setFbCategory] = useState("general_experience");
  const [fbComment, setFbComment] = useState("");
  const [submittingFb, setSubmittingFb] = useState(false);

  // Profile edit
  const [profileCity, setProfileCity] = useState("");
  const [profileLang, setProfileLang] = useState("English");
  const [profileEmgName, setProfileEmgName] = useState("");
  const [profileEmgPhone, setProfileEmgPhone] = useState("");

  const loadAll = useCallback(async () => {
    setLoading(true);
    try {
      const [dashRes, facRes, notifRes, bedRes, sosRes, refRes, profRes] = await Promise.all([
        api.get<any>("/api/dashboard/patient"),
        api.get<any>("/api/facilities"),
        api.get<any>("/api/notifications"),
        api.get<any>("/api/bed-requests"),
        api.get<any>("/api/emergency-requests"),
        api.get<any>("/api/referrals"),
        api.get<any>("/api/patients/profile"),
      ]);
      setDashboard(dashRes);
      setFacilities(facRes.facilities || []);
      setNotifications(notifRes.notifications || []);
      setBedRequests(bedRes.bed_requests || []);
      setSosRequests(sosRes.emergency_requests || []);
      setReferrals(refRes.referrals || []);

      if (facRes.facilities?.length > 0 && !fbFacilityId) {
        setFbFacilityId(facRes.facilities[0].id);
      }
      if (profRes?.profile) {
        setProfileCity(profRes.profile.city_location || "");
        setProfileLang(profRes.profile.preferred_language || "English");
        setProfileEmgName(profRes.profile.emergency_contact_name || "");
        setProfileEmgPhone(profRes.profile.emergency_contact_phone || "");
        setSosLocation(profRes.profile.city_location || "Bengaluru");
      }
      if (profRes?.user?.mobile_number) {
        setSosPhone(profRes.user.mobile_number);
      }
    } catch (err: any) {
      showToast("Failed to load patient data", err.message, "error");
    } finally {
      setLoading(false);
    }
  }, [fbFacilityId, showToast]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const handleFilterSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    const params = new URLSearchParams();
    if (facilityTypeFilter) params.set("facility_type", facilityTypeFilter);
    if (cityFilter.trim()) params.set("city", cityFilter.trim());
    if (searchText.trim()) params.set("search", searchText.trim());
    if (deptFilter.trim()) params.set("department", deptFilter.trim());
    if (serviceFilter.trim()) params.set("service", serviceFilter.trim());
    if (emergencyOnly) params.set("emergency_only", "true");
    try {
      const res = await api.get<any>(`/api/facilities?${params.toString()}`);
      setFacilities(res.facilities || []);
    } catch (err: any) {
      showToast("Search error", err.message, "error");
    }
  };

  const handleRunMatch = async (e: React.FormEvent) => {
    e.preventDefault();
    setMatchingBusy(true);
    try {
      const res = await api.post<any>("/api/patients/affordable-match", {
        required_service: matchService,
        patient_location: matchLocation,
        budget_inr: Number(matchBudget) || 1000,
        prefer_verified_only: matchVerifiedOnly,
      });
      setMatchResults(res);
      showToast("MediGrid Matching Complete", `${res.recommendations.length} hospitals ranked`);
    } catch (err: any) {
      showToast("Matching failed", err.message, "error");
    } finally {
      setMatchingBusy(false);
    }
  };

  const handleSubmitBedRequest = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!bedModalFacility) return;
    setSubmittingBed(true);
    try {
      const res = await api.post<any>("/api/bed-requests", {
        facility_id: bedModalFacility.id || bedModalFacility.facility_id,
        requested_bed_type: bedType,
        required_service: bedService,
        budget_inr: bedBudget ? Number(bedBudget) : null,
        patient_notes: bedNotes,
      });
      showToast("Bed Request Submitted", res.message, "success");
      setBedModalFacility(null);
      setBedNotes("");
      await loadAll();
      setTab("requests");
    } catch (err: any) {
      showToast("Bed request error", err.message, "error");
    } finally {
      setSubmittingBed(false);
    }
  };

  const handleSubmitSos = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmittingSos(true);
    try {
      const res = await api.post<any>("/api/emergency-requests", {
        patient_location_text: sosLocation,
        emergency_summary: sosSummary,
        contact_phone: sosPhone,
      });
      showToast("SOS Coordination Initiated", res.message, "success");
      setSosSummary("");
      await loadAll();
    } catch (err: any) {
      showToast("SOS submission failed", err.message, "error");
    } finally {
      setSubmittingSos(false);
    }
  };

  const handleSubmitFeedback = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmittingFb(true);
    try {
      await api.post("/api/feedback", {
        facility_id: fbFacilityId,
        rating: Number(fbRating),
        category: fbCategory,
        comment: fbComment,
      });
      showToast("Feedback Saved", "Stored in PostgreSQL for MediGrid Feedback Intelligence.", "success");
      setFbComment("");
    } catch (err: any) {
      showToast("Feedback error", err.message, "error");
    } finally {
      setSubmittingFb(false);
    }
  };

  const handleSaveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.patch("/api/patients/profile", {
        city_location: profileCity,
        preferred_language: profileLang,
        emergency_contact_name: profileEmgName,
        emergency_contact_phone: profileEmgPhone,
      });
      showToast("Profile updated", "Saved to PostgreSQL.", "success");
      await refreshUser();
      await loadAll();
    } catch (err: any) {
      showToast("Profile error", err.message, "error");
    }
  };

  const handleMarkNotifRead = async (id: string) => {
    await api.patch(`/api/notifications/${id}/read`);
    setNotifications((prev) => prev.map((n) => (n.id === id ? { ...n, is_read: true } : n)));
  };

  const sosSteps = [
    "submitted",
    "coordination_initiated",
    "facility_reviewing",
    "acknowledged",
    "closed",
  ];

  return (
    <div className="min-h-screen bg-[#F4F8FA] pb-20 md:pb-8">
      {/* Top Header */}
      <header className="sticky top-0 z-30 border-b border-[#dce6ee] bg-white/95 backdrop-blur">
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-3 px-4 py-3 sm:px-6">
          <div className="flex items-center gap-3 shrink-0">
            <Link to="/" className="shrink-0">
              <CaremeshLogo size="sm" />
            </Link>
            <Badge variant="teal" className="hidden xl:inline-flex shrink-0 whitespace-nowrap">{t("patientPortal")}</Badge>
          </div>

          <nav className="hidden items-center gap-1 md:flex" aria-label="Patient Portal Navigation">
            {[
              { id: "home" as const, label: t("home"), icon: Home },
              { id: "find-care" as const, label: t("findCare"), icon: Search },
              { id: "sos" as const, label: t("sos"), icon: Siren },
              { id: "requests" as const, label: t("myRequests"), icon: ClipboardList },
              { id: "profile" as const, label: t("profileFeedback"), icon: UserRound },
            ].map((item) => {
              const Icon = item.icon;
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => setTab(item.id)}
                  className={`inline-flex items-center gap-1.5 whitespace-nowrap rounded-lg px-3 py-2 text-xs font-semibold transition ${
                    tab === item.id
                      ? item.id === "sos"
                        ? "bg-red-600 text-white"
                        : "bg-[#075E63] text-white"
                      : "text-[#203342] hover:bg-[#E8F2F8]"
                  }`}
                >
                  <Icon className="h-4 w-4" />
                  {item.label}
                </button>
              );
            })}
          </nav>

          <div className="flex items-center gap-2 shrink-0">
            <ThemeToggle />
            <LanguageToggle />
            {user?.patient_profile?.caremesh_id && (
              <Badge variant="outline" className="font-mono whitespace-nowrap shrink-0 text-[#075E63] border-[#0D9488]">
                {user.patient_profile.caremesh_id}
              </Badge>
            )}
            <Button
              variant="outline"
              size="sm"
              className="whitespace-nowrap shrink-0"
              onClick={async () => {
                await logout();
                navigate("/login");
              }}
            >
              <LogOut className="h-3.5 w-3.5" />
              <span className="hidden sm:inline">{t("signOut")}</span>
            </Button>
          </div>
        </div>

        <div className="bg-[#E8F2F8] border-t border-[#d4e5f0] px-4 py-1 text-[11px] text-[#12344A] flex items-center gap-2 sm:px-6 dark:bg-[#132939] dark:border-[#234053] dark:text-[#c7dfec]">
          <ShieldAlert className="h-3.5 w-3.5 shrink-0 text-[#075E63] dark:text-[#5eead4]" />
          <span>{t("prototypeNotice", BRAND_CONFIG.prototypeBanner)}</span>
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6">
        {loading ? (
          <DashboardSkeleton />
        ) : (
          <>
            {/* HOME TAB */}
            {tab === "home" && (
              <div className="space-y-6">
                <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
                  <Card className="lg:col-span-8 bg-gradient-to-br from-[#075E63] to-[#12344A] text-white border-0">
                    <CardContent className="p-6 flex flex-col justify-between gap-5 sm:flex-row sm:items-center">
                      <div className="space-y-2">
                        <Badge className="bg-white/15 text-white border-0">
                          Health ID: {dashboard?.caremesh_id || user?.patient_profile?.caremesh_id}
                        </Badge>
                        <h2 className="text-2xl font-extrabold">
                          {t("helloPrefix")}, {user?.full_name}!
                        </h2>
                        <p className="text-xs text-[#E8F2F8] max-w-lg">
                          {t("cityLabel")}: {dashboard?.city_location}
                        </p>
                        <div className="flex flex-wrap gap-2.5 pt-2">
                          <Button
                            onClick={() => setTab("find-care")}
                            className="bg-white text-[#075E63] hover:bg-[#E8F2F8] dark:bg-white dark:text-[#075E63]"
                          >
                            <Search className="h-4 w-4" />
                            {t("findAffordableCare")}
                          </Button>
                          <Button
                            variant="outline"
                            onClick={() => setTab("requests")}
                            className="border-white/30 bg-transparent text-white hover:bg-white/10"
                          >
                            {t("viewMyRequests")}
                          </Button>
                        </div>
                      </div>

                      <button
                        type="button"
                        onClick={() => setTab("sos")}
                        className="sos-pulse flex flex-col items-center justify-center rounded-2xl bg-red-600 px-6 py-5 text-white shadow-lg hover:bg-red-700 transition shrink-0"
                      >
                        <Siren className="h-8 w-8 mb-1.5" />
                        <span className="text-base font-extrabold">{t("sosHelp")}</span>
                        <span className="text-[11px] text-red-100">{t("coordinateCare")}</span>
                      </button>
                    </CardContent>
                  </Card>

                  <Card className="lg:col-span-4">
                    <CardHeader className="pb-2">
                      <CardTitle className="flex items-center gap-2 text-sm">
                        <Bell className="h-4 w-4 text-[#0D9488]" />
                        {t("recentNotifications")}
                      </CardTitle>
                    </CardHeader>
                    <CardContent className="space-y-2.5 max-h-56 overflow-y-auto">
                      {notifications.length === 0 ? (
                        <p className="text-xs text-[#54697a]">{t("noNotifications")}</p>
                      ) : (
                        notifications.slice(0, 5).map((n) => (
                          <div
                            key={n.id}
                            className={`rounded-lg border p-2.5 text-xs ${
                              n.is_read ? "bg-white border-[#e4edf3]" : "bg-[#E7F5EE] border-[#b7e2ce]"
                            }`}
                          >
                            <div className="flex items-start justify-between gap-2">
                              <span className="font-bold text-[#12344A]">{n.title}</span>
                              {!n.is_read && (
                                <button
                                  type="button"
                                  onClick={() => handleMarkNotifRead(n.id)}
                                  className="text-[10px] font-bold text-[#075E63] hover:underline"
                                >
                                  {t("markRead")}
                                </button>
                              )}
                            </div>
                            <p className="mt-0.5 text-[#425767]">{n.message}</p>
                          </div>
                        ))
                      )}
                    </CardContent>
                  </Card>
                </div>

                {/* Summary KPIs */}
                <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
                  {[
                    { label: t("networkHospitals"), value: dashboard?.stats?.participating_hospitals ?? 0, icon: Building2 },
                    { label: t("totalBedRequests"), value: dashboard?.stats?.bed_requests_total ?? 0, icon: ClipboardList },
                    { label: t("confirmedBeds"), value: dashboard?.stats?.confirmed_beds ?? 0, icon: CheckCircle2 },
                    { label: t("activeSosAlerts"), value: dashboard?.stats?.active_sos ?? 0, icon: Activity },
                  ].map((stat) => {
                    const Icon = stat.icon;
                    return (
                      <Card key={stat.label}>
                        <CardContent className="p-4 flex items-center justify-between">
                          <div>
                            <div className="text-xs font-medium text-[#54697a]">{stat.label}</div>
                            <div className="mt-1 text-2xl font-extrabold text-[#12344A]">{stat.value}</div>
                          </div>
                          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#E8F2F8] text-[#075E63]">
                            <Icon className="h-5 w-5" />
                          </div>
                        </CardContent>
                      </Card>
                    );
                  })}
                </div>

                {/* Nearby Participating Hospitals */}
                <Card>
                  <CardHeader className="flex flex-row items-center justify-between">
                    <div>
                      <CardTitle>Participating Hospitals Overview</CardTitle>
                      <CardDescription>Reported availability with freshness timestamps & verification badges</CardDescription>
                    </div>
                    <Button size="sm" variant="outline" onClick={() => setTab("find-care")}>
                      Open Map & Matcher
                    </Button>
                  </CardHeader>
                  <CardContent className="grid grid-cols-1 gap-4 md:grid-cols-2">
                    {(dashboard?.nearby_highlights || []).map((h: any) => (
                      <div
                        key={h.id}
                        className="rounded-xl border border-[#dce6ee] bg-[#F4F8FA] p-4 flex flex-col justify-between gap-3"
                      >
                        <div>
                          <div className="flex items-start justify-between gap-2">
                            <h4 className="font-bold text-[#12344A] text-sm">{h.name}</h4>
                            <Badge variant={h.verification_status === "verified" ? "teal" : "warning"}>
                              {h.verification_status.replace("_", " ")}
                            </Badge>
                          </div>
                          <p className="text-xs text-[#54697a] mt-0.5">{h.city} • Updated {h.freshness}</p>
                        </div>
                        <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                          <span className="font-semibold text-[#075E63]">
                            {h.available_general_beds} General • {h.available_icu_beds} ICU open
                          </span>
                          <span className="font-bold text-[#12344A]">
                            From {formatCurrencyINR(h.min_cost_inr)}
                          </span>
                        </div>
                      </div>
                    ))}
                  </CardContent>
                </Card>
              </div>
            )}

            {/* FIND CARE & AFFORDABLE MATCHING TAB */}
            {tab === "find-care" && (
              <div className="space-y-6">
                {/* Affordable Healthcare Matching (Workflow B) */}
                <Card className="border-[#b7ddd6]">
                  <CardHeader>
                    <div className="flex items-center gap-2">
                      <Sparkles className="h-5 w-5 text-[#0D9488]" />
                      <CardTitle>{t("affordableMatchingTitle")}</CardTitle>
                    </div>
                  </CardHeader>
                  <CardContent className="space-y-5">
                    <form onSubmit={handleRunMatch} className="grid grid-cols-1 gap-3 md:grid-cols-5">
                      <div className="md:col-span-2">
                        <label className="mb-1 block text-xs font-semibold">{t("requiredService")}</label>
                        <Input
                          value={matchService}
                          onChange={(e) => setMatchService(e.target.value)}
                          placeholder="e.g. Fever, Cardiac Screening, Delivery, Ward"
                          required
                        />
                      </div>
                      <div>
                        <label className="mb-1 block text-xs font-semibold">{t("cityLabel")}</label>
                        <Input
                          value={matchLocation}
                          onChange={(e) => setMatchLocation(e.target.value)}
                          placeholder="Bengaluru"
                        />
                      </div>
                      <div>
                        <label className="mb-1 block text-xs font-semibold">{t("budgetInr")}</label>
                        <Input
                          type="number"
                          min={100}
                          value={matchBudget}
                          onChange={(e) => setMatchBudget(e.target.value)}
                          required
                        />
                      </div>
                      <div className="flex items-end">
                        <Button type="submit" className="w-full" disabled={matchingBusy}>
                          {matchingBusy ? t("processingText") : t("matchHospitalsBtn")}
                        </Button>
                      </div>
                      <label className="md:col-span-5 flex items-center gap-2 text-xs text-[#54697a] cursor-pointer">
                        <input
                          type="checkbox"
                          checked={matchVerifiedOnly}
                          onChange={(e) => setMatchVerifiedOnly(e.target.checked)}
                        />
                        {t("verifiedOnlyLabel")}
                      </label>
                    </form>

                    {matchResults && (
                      <div className="space-y-3">
                        <div className="rounded-lg bg-[#E8F2F8] px-3.5 py-2 text-xs text-[#12344A]">
                          {matchResults.disclaimer}
                        </div>
                        <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
                          {matchResults.recommendations.map((rec: any, idx: number) => (
                            <Card key={rec.facility_id} className="border-l-4 border-l-[#0D9488]">
                              <CardContent className="p-4 space-y-3">
                                <div className="flex items-start justify-between gap-2">
                                  <div>
                                    <span className="text-[11px] font-bold uppercase text-[#075E63]">
                                      Rank #{idx + 1} • Score {rec.match_score}/100
                                    </span>
                                    <h4 className="font-bold text-[#12344A]">{rec.facility_name}</h4>
                                    <p className="text-xs text-[#54697a]">
                                      {rec.distance_km} km away • {rec.matched_service}
                                    </p>
                                  </div>
                                  <Badge
                                    variant={
                                      rec.budget_status === "Within Budget"
                                        ? "success"
                                        : rec.budget_status === "Slightly Above Budget"
                                        ? "warning"
                                        : "danger"
                                    }
                                  >
                                    {formatCurrencyINR(rec.indicative_cost_inr)} ({rec.budget_status})
                                  </Badge>
                                </div>
                                <p className="text-xs text-[#203342] bg-[#F4F8FA] rounded-lg p-2.5 leading-relaxed">
                                  {rec.explanation}
                                </p>
                                <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                                  <span className="text-[#54697a]">
                                    Open: <strong>{rec.available_general_beds} General</strong> /{" "}
                                    <strong>{rec.available_icu_beds} ICU</strong> ({rec.data_freshness})
                                  </span>
                                  <Button
                                    size="sm"
                                    onClick={() => {
                                      setBedModalFacility(rec);
                                      setBedService(rec.matched_service);
                                      setBedBudget(String(Math.round(rec.indicative_cost_inr)));
                                    }}
                                  >
                                    Request Bed
                                  </Button>
                                </div>
                              </CardContent>
                            </Card>
                          ))}
                        </div>
                      </div>
                    )}
                  </CardContent>
                </Card>

                {/* Live Healthcare Resource Discovery + OSM Map */}
                <Card>
                  <CardHeader>
                    <CardTitle>{t("findCare")} — Hospitals & Dispensaries</CardTitle>
                    <CardDescription>
                      Filter by facility type, location, department, service, or medicine availability with live Green/Amber/Red freshness badges
                    </CardDescription>
                  </CardHeader>
                  <CardContent className="space-y-5">
                    <form onSubmit={handleFilterSearch} className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-6">
                      <Select
                        value={facilityTypeFilter}
                        onChange={(e) => setFacilityTypeFilter(e.target.value as "" | "hospital" | "dispensary")}
                      >
                        <option value="">{t("allFacilities")}</option>
                        <option value="hospital">{t("hospitalsOnly")}</option>
                        <option value="dispensary">{t("dispensariesOnly")}</option>
                      </Select>
                      <Input
                        placeholder="City / area (e.g. Bengaluru)..."
                        value={cityFilter}
                        onChange={(e) => setCityFilter(e.target.value)}
                      />
                      <Input
                        placeholder="Facility, medicine, or name..."
                        value={searchText}
                        onChange={(e) => setSearchText(e.target.value)}
                      />
                      <Input
                        placeholder="Department (e.g. Cardiology)"
                        value={deptFilter}
                        onChange={(e) => setDeptFilter(e.target.value)}
                      />
                      <Input
                        placeholder="Service or Medicine..."
                        value={serviceFilter}
                        onChange={(e) => setServiceFilter(e.target.value)}
                      />
                      <div className="flex items-center gap-2">
                        <label className="flex items-center gap-1.5 text-[11px] font-medium whitespace-nowrap">
                          <input
                            type="checkbox"
                            checked={emergencyOnly}
                            onChange={(e) => setEmergencyOnly(e.target.checked)}
                          />
                          Emergency
                        </label>
                        <Button type="submit" variant="navy" className="w-full">
                          <Search className="h-4 w-4" />
                          {t("searchFacilities")}
                        </Button>
                      </div>
                    </form>

                    <FacilityMap facilities={facilities as MapFacilityItem[]} />

                    <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                      {facilities.map((fac) => (
                        <Card key={fac.id} className="bg-[#F4F8FA]">
                          <CardContent className="p-4 space-y-3">
                            <div className="flex items-start justify-between gap-2">
                              <div>
                                <div className="flex items-center gap-2">
                                  <Badge variant={fac.facility_type === "dispensary" ? "default" : "teal"}>
                                    {fac.facility_type.toUpperCase()}
                                  </Badge>
                                  <h4 className="font-bold text-[#12344A]">{fac.name}</h4>
                                </div>
                                <p className="text-xs text-[#54697a] flex items-center gap-1 mt-1">
                                  <MapPin className="h-3.5 w-3.5 text-[#0D9488]" />
                                  {fac.address}
                                </p>
                              </div>
                              <FreshnessBadge freshness={fac.freshness_indicator} />
                            </div>

                            {fac.facility_type === "hospital" ? (
                              <>
                                <div className="flex flex-wrap gap-3 text-xs">
                                  <span className="font-semibold text-[#075E63]">
                                    General Open: {fac.bed_capacity?.available_general_beds ?? 0}/
                                    {fac.bed_capacity?.total_general_beds ?? 0}
                                  </span>
                                  <span className="font-semibold text-[#12344A]">
                                    ICU Open: {fac.bed_capacity?.available_icu_beds ?? 0}/
                                    {fac.bed_capacity?.total_icu_beds ?? 0}
                                  </span>
                                  <span className="text-[#54697a] flex items-center gap-1">
                                    <Clock className="h-3 w-3" /> {fac.data_freshness}
                                  </span>
                                </div>

                                <div className="space-y-1">
                                  <div className="text-[11px] font-bold uppercase text-[#54697a]">
                                    Indicative Services
                                  </div>
                                  <div className="flex flex-wrap gap-1.5">
                                    {(fac.services || []).slice(0, 3).map((s: any) => (
                                      <span
                                        key={s.id}
                                        className="rounded-md bg-white border border-[#dce6ee] px-2 py-0.5 text-[11px]"
                                      >
                                        {s.service_name}: <strong>{formatCurrencyINR(s.indicative_cost_inr)}</strong>
                                      </span>
                                    ))}
                                  </div>
                                </div>
                              </>
                            ) : (
                              <div className="space-y-1.5 text-xs">
                                {fac.stock_notice ? (
                                  <div className="rounded-lg border border-amber-300 bg-amber-50 p-2.5 text-amber-900 font-medium">
                                    {fac.stock_notice}
                                  </div>
                                ) : (
                                  <>
                                    <div className="text-[11px] font-bold uppercase text-[#54697a]">
                                      Verified Available Medicines
                                    </div>
                                    <div className="flex flex-wrap gap-1.5">
                                      {(fac.medicine_summary || []).slice(0, 4).map((m: any) => (
                                        <span
                                          key={m.id}
                                          className="rounded-md bg-white border border-[#dce6ee] px-2 py-0.5 text-[11px]"
                                        >
                                          {m.medicine_name}: <strong>{m.available_units} {m.unit}</strong>
                                        </span>
                                      ))}
                                    </div>
                                  </>
                                )}
                              </div>
                            )}

                            <div className="flex items-center justify-between pt-1">
                              <span className="text-xs text-[#54697a] flex items-center gap-1">
                                <Phone className="h-3.5 w-3.5" /> {fac.phone}
                              </span>
                              {fac.facility_type === "hospital" && (
                                <Button
                                  size="sm"
                                  onClick={() => {
                                    setBedModalFacility(fac);
                                    setBedService(fac.services?.[0]?.service_name || "General Consultation");
                                  }}
                                >
                                  Request Bed
                                </Button>
                              )}
                            </div>
                          </CardContent>
                        </Card>
                      ))}
                    </div>
                  </CardContent>
                </Card>
              </div>
            )}

            {/* SOS EMERGENCY COORDINATION TAB (Workflow A) */}
            {tab === "sos" && (
              <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
                <Card className="lg:col-span-5 border-red-200">
                  <CardHeader className="bg-red-50/70 border-b border-red-100">
                    <div className="flex items-center gap-2 text-red-700">
                      <Siren className="h-5 w-5" />
                      <CardTitle className="text-red-900">{t("sosTitle")}</CardTitle>
                    </div>
                    <CardDescription className="text-red-800/80">
                      Simulated hackathon coordination system: alerts participating hospitals and displays MediGrid capacity matches. Does NOT dispatch real ambulances—call 108/112 for real emergencies.
                    </CardDescription>
                  </CardHeader>
                  <CardContent className="p-5">
                    <form onSubmit={handleSubmitSos} className="space-y-4">
                      <div>
                        <label className="mb-1 block text-xs font-semibold">Current Location / Landmark</label>
                        <Input
                          required
                          value={sosLocation}
                          onChange={(e) => setSosLocation(e.target.value)}
                          placeholder="Street, area, or nearest landmark"
                        />
                      </div>
                      <div>
                        <label className="mb-1 block text-xs font-semibold">Contact Phone</label>
                        <Input
                          required
                          value={sosPhone}
                          onChange={(e) => setSosPhone(e.target.value)}
                          placeholder="+91-..."
                        />
                      </div>
                      <div>
                        <label className="mb-1 block text-xs font-semibold">Situation Summary</label>
                        <Textarea
                          required
                          value={sosSummary}
                          onChange={(e) => setSosSummary(e.target.value)}
                          placeholder="Describe urgent need (e.g. chest discomfort, fracture injury, oxygen support needed)..."
                        />
                      </div>
                      <Button type="submit" variant="danger" size="lg" className="w-full" disabled={submittingSos}>
                        <Siren className="h-4 w-4" />
                        {submittingSos ? t("processingText") : t("sosSubmitBtn")}
                      </Button>
                    </form>
                  </CardContent>
                </Card>

                <Card className="lg:col-span-7">
                  <CardHeader>
                    <CardTitle>{t("sosTrackerTitle")}</CardTitle>
                    <CardDescription>Real-time status synchronized from hospital operator acknowledgements</CardDescription>
                  </CardHeader>
                  <CardContent className="space-y-4">
                    {sosRequests.length === 0 ? (
                      <p className="text-sm text-[#54697a]">No SOS coordination requests submitted yet.</p>
                    ) : (
                      sosRequests.map((sos) => {
                        const activeIdx = Math.max(0, sosSteps.indexOf(sos.status));
                        return (
                          <div key={sos.id} className="rounded-xl border border-[#dce6ee] bg-[#F4F8FA] p-4 space-y-3">
                            <div className="flex flex-wrap items-center justify-between gap-2">
                              <div>
                                <span className="font-mono text-xs font-bold text-red-700">{sos.sos_code}</span>
                                <h4 className="font-bold text-[#12344A] text-sm">
                                  Assigned: {sos.assigned_facility_name || "Evaluating Participating Hospitals"}
                                </h4>
                              </div>
                              <Badge variant={sos.status === "acknowledged" ? "success" : "danger"}>
                                {sos.status.replace(/_/g, " ").toUpperCase()}
                              </Badge>
                            </div>
                            <p className="text-xs text-[#203342]">{sos.emergency_summary}</p>
                            <p className="text-xs text-[#54697a]">
                              Location: {sos.patient_location_text} • Submitted {formatDateTime(sos.created_at)}
                            </p>
                            {sos.operator_notes && (
                              <div className="rounded-lg bg-[#E7F5EE] p-2.5 text-xs text-[#075E63]">
                                <strong>Hospital Note:</strong> {sos.operator_notes}
                              </div>
                            )}
                            {/* 5-step milestone tracker */}
                            <div className="grid grid-cols-5 gap-1 pt-1">
                              {sosSteps.map((st, idx) => (
                                <div key={st} className="text-center">
                                  <div
                                    className={`h-1.5 rounded-full ${
                                      idx <= activeIdx ? "bg-[#0D9488]" : "bg-[#d4e0e9]"
                                    }`}
                                  />
                                  <div className="mt-1 text-[10px] font-medium capitalize text-[#54697a]">
                                    {st.replace("_", " ")}
                                  </div>
                                </div>
                              ))}
                            </div>
                          </div>
                        );
                      })
                    )}
                  </CardContent>
                </Card>
              </div>
            )}

            {/* MY REQUESTS TAB */}
            {tab === "requests" && (
              <div className="space-y-6">
                <Card>
                  <CardHeader>
                    <CardTitle>{t("bedRequestsHistory")}</CardTitle>
                    <CardDescription>
                      Requests remain pending until explicitly approved by an authorized hospital operator.
                    </CardDescription>
                  </CardHeader>
                  <CardContent className="space-y-3">
                    {bedRequests.length === 0 ? (
                      <p className="text-sm text-[#54697a]">No bed requests yet. Use Find Care to request a bed.</p>
                    ) : (
                      bedRequests.map((req) => (
                        <div
                          key={req.id}
                          className="flex flex-col justify-between gap-3 rounded-xl border border-[#dce6ee] bg-[#F4F8FA] p-4 sm:flex-row sm:items-center"
                        >
                          <div className="space-y-1">
                            <div className="flex flex-wrap items-center gap-2">
                              <span className="font-mono text-xs font-bold text-[#075E63]">{req.request_code}</span>
                              <span className="font-bold text-sm text-[#12344A]">{req.facility_name}</span>
                              <Badge
                                variant={
                                  req.is_confirmed
                                    ? "success"
                                    : req.status === "rejected"
                                    ? "danger"
                                    : "warning"
                                }
                              >
                                {req.confirmation_label}
                              </Badge>
                            </div>
                            <p className="text-xs text-[#425767]">
                              Bed Type: <strong className="uppercase">{req.requested_bed_type}</strong> • Service:{" "}
                              {req.required_service} • Budget: {formatCurrencyINR(req.budget_inr)}
                            </p>
                            {req.hospital_response_notes && (
                              <p className="text-xs text-[#075E63]">
                                <strong>Hospital Response:</strong> {req.hospital_response_notes}
                              </p>
                            )}
                          </div>
                          <div className="text-[11px] text-[#54697a] shrink-0">
                            {formatDateTime(req.created_at)}
                          </div>
                        </div>
                      ))
                    )}
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader>
                    <CardTitle>{t("referralsLinked")}</CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-3">
                    {referrals.length === 0 ? (
                      <p className="text-sm text-[#54697a]">No referrals recorded.</p>
                    ) : (
                      referrals.map((ref) => (
                        <div key={ref.id} className="rounded-xl border border-[#dce6ee] p-4 text-xs space-y-1">
                          <div className="flex items-center justify-between">
                            <span className="font-bold text-[#12344A]">
                              {ref.referral_code}: {ref.from_facility_name} → {ref.to_facility_name}
                            </span>
                            <Badge variant="teal">{ref.status}</Badge>
                          </div>
                          <p className="text-[#54697a]">
                            Department: {ref.department_needed} • {ref.reason}
                          </p>
                        </div>
                      ))
                    )}
                  </CardContent>
                </Card>
              </div>
            )}

            {/* PROFILE & FEEDBACK TAB */}
            {tab === "profile" && (
              <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
                <Card>
                  <CardHeader>
                    <CardTitle>{t("patientProfileTitle")}</CardTitle>
                    <CardDescription>PRANETRA Health ID {user?.patient_profile?.caremesh_id} (non-Aadhaar private ID)</CardDescription>
                  </CardHeader>
                  <CardContent>
                    <form onSubmit={handleSaveProfile} className="space-y-4">
                      <div>
                        <label className="mb-1 block text-xs font-semibold">City / Neighborhood</label>
                        <Input value={profileCity} onChange={(e) => setProfileCity(e.target.value)} />
                      </div>
                      <div>
                        <label className="mb-1 block text-xs font-semibold">Preferred Language</label>
                        <Input value={profileLang} onChange={(e) => setProfileLang(e.target.value)} />
                      </div>
                      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                        <div>
                          <label className="mb-1 block text-xs font-semibold">Emergency Contact Name</label>
                          <Input value={profileEmgName} onChange={(e) => setProfileEmgName(e.target.value)} />
                        </div>
                        <div>
                          <label className="mb-1 block text-xs font-semibold">Emergency Contact Phone</label>
                          <Input value={profileEmgPhone} onChange={(e) => setProfileEmgPhone(e.target.value)} />
                        </div>
                      </div>
                      <Button type="submit">Save Profile Changes</Button>
                    </form>
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader>
                    <div className="flex items-center gap-2">
                      <MessageSquarePlus className="h-5 w-5 text-[#0D9488]" />
                      <CardTitle>{t("submitFeedbackTitle")}</CardTitle>
                    </div>
                    <CardDescription>Stored in PostgreSQL and analysed by MediGrid Feedback Intelligence</CardDescription>
                  </CardHeader>
                  <CardContent>
                    <form onSubmit={handleSubmitFeedback} className="space-y-4">
                      <div>
                        <label className="mb-1 block text-xs font-semibold">Facility</label>
                        <Select value={fbFacilityId} onChange={(e) => setFbFacilityId(e.target.value)}>
                          {facilities.map((f) => (
                            <option key={f.id} value={f.id}>
                              {f.name}
                            </option>
                          ))}
                        </Select>
                      </div>
                      <div className="grid grid-cols-2 gap-3">
                        <div>
                          <label className="mb-1 block text-xs font-semibold">Experience Rating</label>
                          <Select value={fbRating} onChange={(e) => setFbRating(e.target.value)}>
                            <option value="5">5 - Excellent</option>
                            <option value="4">4 - Good</option>
                            <option value="3">3 - Fair</option>
                            <option value="2">2 - Needs Improvement</option>
                            <option value="1">1 - Critical Issue</option>
                          </Select>
                        </div>
                        <div>
                          <label className="mb-1 block text-xs font-semibold">Topic</label>
                          <Select value={fbCategory} onChange={(e) => setFbCategory(e.target.value)}>
                            <option value="general_experience">General Experience</option>
                            <option value="wait_time">Waiting Time</option>
                            <option value="medicine_availability">Medicine Availability</option>
                            <option value="affordability">Affordability & Cost</option>
                            <option value="missing_service">Missing Service</option>
                            <option value="access_difficulty">Access Difficulty</option>
                          </Select>
                        </div>
                      </div>
                      <div>
                        <label className="mb-1 block text-xs font-semibold">Your Comments</label>
                        <Textarea
                          required
                          value={fbComment}
                          onChange={(e) => setFbComment(e.target.value)}
                          placeholder="Share wait time, cost clarity, medicine stock, or staff support notes..."
                        />
                      </div>
                      <Button type="submit" disabled={submittingFb}>
                        {submittingFb ? "Submitting..." : "Submit Feedback"}
                      </Button>
                    </form>
                  </CardContent>
                </Card>
              </div>
            )}
          </>
        )}
      </main>

      {/* Mobile Bottom Navigation */}
      <nav
        aria-label="Mobile Navigation"
        className="fixed bottom-0 inset-x-0 z-40 grid grid-cols-5 border-t border-[#dce6ee] bg-white py-2 md:hidden"
      >
        {[
          { id: "home" as const, label: t("home"), icon: Home },
          { id: "find-care" as const, label: t("findCare"), icon: Search },
          { id: "sos" as const, label: t("sos"), icon: Siren },
          { id: "requests" as const, label: t("myRequests"), icon: ClipboardList },
          { id: "profile" as const, label: t("profileFeedback"), icon: UserRound },
        ].map((item) => {
          const Icon = item.icon;
          return (
            <button
              key={item.id}
              type="button"
              onClick={() => setTab(item.id)}
              className={`flex flex-col items-center gap-0.5 text-[10px] font-semibold ${
                tab === item.id ? "text-[#075E63]" : "text-[#54697a]"
              }`}
            >
              <Icon className={`h-4 w-4 ${item.id === "sos" ? "text-red-600" : ""}`} />
              <span>{item.label}</span>
            </button>
          );
        })}
      </nav>

      {/* Bed Request Modal */}
      <Modal
        open={Boolean(bedModalFacility)}
        onClose={() => setBedModalFacility(null)}
        title={`Submit Bed Request — ${bedModalFacility?.facility_name || bedModalFacility?.name || ""}`}
        description="Requests are submitted for hospital review and are NOT confirmed until approved by hospital staff."
      >
        <form onSubmit={handleSubmitBedRequest} className="space-y-4">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="mb-1 block text-xs font-semibold">Bed Category</label>
              <Select value={bedType} onChange={(e) => setBedType(e.target.value as "general" | "icu")}>
                <option value="general">General Ward Bed</option>
                <option value="icu">ICU Bed</option>
              </Select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold">Indicative Budget (INR)</label>
              <Input
                type="number"
                value={bedBudget}
                onChange={(e) => setBedBudget(e.target.value)}
              />
            </div>
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold">Required Service</label>
            <Input
              required
              value={bedService}
              onChange={(e) => setBedService(e.target.value)}
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold">Patient Notes / Assistance Needed</label>
            <Textarea
              value={bedNotes}
              onChange={(e) => setBedNotes(e.target.value)}
              placeholder="Optional accessibility or admission notes..."
            />
          </div>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="outline" onClick={() => setBedModalFacility(null)}>
              Cancel
            </Button>
            <Button type="submit" disabled={submittingBed}>
              {submittingBed ? "Submitting..." : "Submit Bed Request"}
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
};
