import React, { useCallback, useEffect, useState } from "react";
import {
  Activity,
  ArrowLeftRight,
  BedDouble,
  BrainCircuit,
  Building2,
  ClipboardCheck,
  LayoutDashboard,
  MessageSquareText,
  PackageOpen,
  Pill,
  Settings,
  ShieldAlert,
  Siren,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { FacilityCompliancePanel } from "@/components/FacilityCompliancePanel";
import { MediGridInsightCard } from "@/components/MediGridInsightCard";
import { PortalShell, type SidebarNavItem } from "@/components/PortalShell";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Select, Textarea } from "@/components/ui/input";
import { DashboardSkeleton } from "@/components/ui/skeleton";
import { useLanguage } from "@/context/LanguageContext";
import { useToast } from "@/context/ToastContext";
import { api } from "@/lib/api";
import { formatCurrencyINR, formatDateTime } from "@/lib/utils";

export const HospitalPortal: React.FC = () => {
  const { showToast } = useToast();
  const { t } = useLanguage();
  const [activeTab, setActiveTab] = useState("dashboard");
  const [loading, setLoading] = useState(true);

  const [dash, setDash] = useState<any>(null);
  const [facilityDetail, setFacilityDetail] = useState<any>(null);
  const [allHospitals, setAllHospitals] = useState<any[]>([]);
  const [bedRequests, setBedRequests] = useState<any[]>([]);
  const [sosRequests, setSosRequests] = useState<any[]>([]);
  const [referrals, setReferrals] = useState<any[]>([]);
  const [supplyRequests, setSupplyRequests] = useState<any[]>([]);
  const [dispensaryStock, setDispensaryStock] = useState<any[]>([]);
  const [medigrid, setMedigrid] = useState<any>(null);

  // Bed management form
  const [bedForm, setBedForm] = useState({
    total_general_beds: 0,
    occupied_general_beds: 0,
    available_general_beds: 0,
    total_icu_beds: 0,
    occupied_icu_beds: 0,
    available_icu_beds: 0,
    ventilator_total: 0,
    ventilator_available: 0,
    verification_status: "verified",
  });

  // Department & Service forms
  const [deptName, setDeptName] = useState("");
  const [deptHead, setDeptHead] = useState("");
  const [deptSchedule, setDeptSchedule] = useState("Mon-Sat 09:00-17:00");
  const [deptWait, setDeptWait] = useState("20");
  const [svcName, setSvcName] = useState("");
  const [svcCat, setSvcCat] = useState("General");
  const [svcCost, setSvcCost] = useState("500");

  // Request review notes
  const [reviewNotes, setReviewNotes] = useState<Record<string, string>>({});
  const [sosNotes, setSosNotes] = useState<Record<string, string>>({});

  // Referral create form
  const [refToHosp, setRefToHosp] = useState("");
  const [refPatientLabel, setRefPatientLabel] = useState("CM-248910 (Patient Case)");
  const [refDept, setRefDept] = useState("Cardiology");
  const [refUrgency, setRefUrgency] = useState("priority");
  const [refReason, setRefReason] = useState("");

  // Supply request form (Workflow C)
  const [supMed, setSupMed] = useState("Ringer Lactate IV 500ml");
  const [supCat, setSupCat] = useState("IV Fluids");
  const [supQty, setSupQty] = useState("50");
  const [supSeverity, setSupSeverity] = useState("high");
  const [supNotes, setSupNotes] = useState("");

  // Settings form
  const [setPhone, setSetPhone] = useState("");
  const [setAddr, setSetAddr] = useState("");
  const [setEmg, setSetEmg] = useState(true);
  const [setVerify, setSetVerify] = useState("verified");

  const loadAll = useCallback(async () => {
    setLoading(true);
    try {
      const [dRes, hRes, bedRes, sosRes, refRes, supRes, invRes, mgRes] = await Promise.all([
        api.get<any>("/api/dashboard/hospital"),
        api.get<any>("/api/hospitals"),
        api.get<any>("/api/bed-requests"),
        api.get<any>("/api/emergency-requests"),
        api.get<any>("/api/referrals"),
        api.get<any>("/api/supply-requests"),
        api.get<any>("/api/inventory"),
        api.get<any>("/api/medigrid/overview"),
      ]);
      setDash(dRes);
      setAllHospitals(hRes.hospitals || []);
      setBedRequests(bedRes.bed_requests || []);
      setSosRequests(sosRes.emergency_requests || []);
      setReferrals(refRes.referrals || []);
      setSupplyRequests(supRes.supply_requests || []);
      setDispensaryStock(invRes.items || []);
      setMedigrid(mgRes);

      if (dRes?.facility?.id) {
        const detail = await api.get<any>(`/api/facilities/${dRes.facility.id}`);
        setFacilityDetail(detail);
        if (detail.bed_capacity) {
          setBedForm({
            total_general_beds: detail.bed_capacity.total_general_beds,
            occupied_general_beds: detail.bed_capacity.occupied_general_beds,
            available_general_beds: detail.bed_capacity.available_general_beds,
            total_icu_beds: detail.bed_capacity.total_icu_beds,
            occupied_icu_beds: detail.bed_capacity.occupied_icu_beds,
            available_icu_beds: detail.bed_capacity.available_icu_beds,
            ventilator_total: detail.bed_capacity.ventilator_total,
            ventilator_available: detail.bed_capacity.ventilator_available,
            verification_status: detail.bed_capacity.verification_status,
          });
        }
        setSetPhone(detail.phone || "");
        setSetAddr(detail.address || "");
        setSetEmg(Boolean(detail.emergency_capable));
        setSetVerify(detail.verification_status || "verified");
      }

      const otherHosp = (hRes.hospitals || []).find((h: any) => h.id !== dRes?.facility?.id);
      if (otherHosp && !refToHosp) setRefToHosp(otherHosp.id);
    } catch (err: any) {
      showToast("Error loading hospital dashboard", err.message, "error");
    } finally {
      setLoading(false);
    }
  }, [refToHosp, showToast]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const navItems: SidebarNavItem[] = [
    { id: "dashboard", label: t("dashboardTab"), icon: LayoutDashboard },
    { id: "beds", label: t("bedManagementTab"), icon: BedDouble },
    { id: "departments", label: t("departmentsTab"), icon: Building2 },
    {
      id: "requests",
      label: t("patientRequestsTab"),
      icon: ClipboardCheck,
      badge: dash?.kpis?.pending_bed_requests,
    },
    {
      id: "emergency",
      label: t("emergencyCoordTab"),
      icon: Siren,
      badge: dash?.kpis?.emergency_requests_active,
    },
    { id: "referrals", label: t("referralsTab"), icon: ArrowLeftRight },
    { id: "resources", label: t("resourceMgmtTab"), icon: PackageOpen },
    {
      id: "medicine-requests",
      label: t("medicineReqTab"),
      icon: Pill,
      badge: dash?.kpis?.open_supply_requests,
    },
    { id: "medigrid", label: t("medigridInsights"), icon: BrainCircuit },
    { id: "feedback", label: t("feedbackTab"), icon: MessageSquareText },
    {
      id: "compliance",
      label: t("complianceTab"),
      icon: ShieldAlert,
      badge: dash?.compliance?.active_warnings_count,
    },
    { id: "settings", label: t("settingsTab"), icon: Settings },
  ];

  const handleSaveBeds = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const res = await api.put<any>("/api/hospitals/my-facility/beds", bedForm);
      showToast("Bed Capacity Updated", res.message, "success");
      await loadAll();
    } catch (err: any) {
      showToast("Validation Error", err.message, "error");
    }
  };

  const handleSaveDept = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post("/api/hospitals/my-facility/departments", {
        name: deptName,
        head_name: deptHead,
        opd_schedule: deptSchedule,
        is_available: true,
        wait_time_minutes: Number(deptWait) || 20,
      });
      showToast("Department Saved", `${deptName} updated`, "success");
      setDeptName("");
      await loadAll();
    } catch (err: any) {
      showToast("Department Error", err.message, "error");
    }
  };

  const handleSaveService = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post("/api/hospitals/my-facility/services", {
        service_name: svcName,
        category: svcCat,
        indicative_cost_inr: Number(svcCost),
        is_available: true,
      });
      showToast("Service Tariff Saved", `${svcName} updated`, "success");
      setSvcName("");
      await loadAll();
    } catch (err: any) {
      showToast("Service Error", err.message, "error");
    }
  };

  const handleReviewBedReq = async (id: string, status: "under_review" | "confirmed" | "rejected") => {
    try {
      const res = await api.patch<any>(`/api/bed-requests/${id}/review`, {
        status,
        hospital_response_notes: reviewNotes[id] || `Marked ${status} by hospital operator.`,
      });
      showToast("Request Updated", res.message, "success");
      await loadAll();
    } catch (err: any) {
      showToast("Review Failed", err.message, "error");
    }
  };

  const handleSosStatus = async (id: string, status: string) => {
    try {
      const res = await api.patch<any>(`/api/emergency-requests/${id}/status`, {
        status,
        operator_notes: sosNotes[id] || `Coordination status set to ${status}.`,
      });
      showToast("SOS Updated", res.message, "success");
      await loadAll();
    } catch (err: any) {
      showToast("SOS Update Failed", err.message, "error");
    }
  };

  const handleCreateReferral = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const res = await api.post<any>("/api/referrals", {
        to_facility_id: refToHosp,
        patient_reference_label: refPatientLabel,
        department_needed: refDept,
        urgency_label: refUrgency,
        reason: refReason,
      });
      showToast("Referral Created", res.message, "success");
      setRefReason("");
      await loadAll();
    } catch (err: any) {
      showToast("Referral Error", err.message, "error");
    }
  };

  const handleReferralStatus = async (id: string, status: string) => {
    try {
      await api.patch(`/api/referrals/${id}/status`, {
        status,
        receiving_notes: `Status set to ${status}`,
      });
      showToast("Referral Updated", `Marked ${status}`, "success");
      await loadAll();
    } catch (err: any) {
      showToast("Referral Update Error", err.message, "error");
    }
  };

  const handleCreateSupplyReq = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const res = await api.post<any>("/api/supply-requests", {
        medicine_name: supMed,
        category: supCat,
        requested_quantity: Number(supQty),
        shortage_severity: supSeverity,
        hospital_notes: supNotes,
      });
      showToast("Shortage Request Routed", res.message, "success");
      setSupNotes("");
      await loadAll();
      setActiveTab("medicine-requests");
    } catch (err: any) {
      showToast("Supply Request Error", err.message, "error");
    }
  };

  const handleSaveSettings = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.patch("/api/hospitals/my-facility/settings", {
        phone: setPhone,
        address: setAddr,
        emergency_capable: setEmg,
        verification_status: setVerify,
      });
      showToast("Settings Saved", "Facility profile updated in PostgreSQL.", "success");
      await loadAll();
    } catch (err: any) {
      showToast("Settings Error", err.message, "error");
    }
  };

  return (
    <PortalShell
      portalTitle={t("hospitalOpsTitle")}
      facilityBadge={
        dash?.facility
          ? `${dash.facility.name} (${dash.facility.code}) • Updated ${dash.facility.data_freshness}`
          : undefined
      }
      items={navItems}
      activeTab={activeTab}
      onTabChange={setActiveTab}
    >
      {loading ? (
        <DashboardSkeleton />
      ) : (
        <div className="space-y-6">
          {dash?.compliance?.freshness?.is_overdue && (
            <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-amber-300 bg-amber-50 p-4 text-xs text-amber-950">
              <div className="flex items-center gap-2.5">
                <ShieldAlert className="h-5 w-5 shrink-0 text-amber-700" />
                <span>
                  <strong>48-Hour Bed Verification Overdue:</strong> Your hospital bed availability has not been verified within the last 48 hours ({dash.compliance.freshness.elapsed_hours}h elapsed). Patient-facing availability is flagged as potentially outdated.
                </span>
              </div>
              <Button size="sm" onClick={() => setActiveTab("beds")}>
                Update & Verify Beds
              </Button>
            </div>
          )}
          {/* 1. DASHBOARD */}
          {activeTab === "dashboard" && (
            <>
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
                {[
                  { label: "Total Beds", val: dash?.kpis?.total_beds ?? 0 },
                  { label: "Occupied Beds", val: dash?.kpis?.occupied_beds ?? 0 },
                  { label: "Available Beds", val: dash?.kpis?.available_beds ?? 0 },
                  {
                    label: "ICU Open / Total",
                    val: `${dash?.kpis?.icu_available ?? 0} / ${dash?.kpis?.icu_total ?? 0}`,
                  },
                  { label: "Pending Bed Req", val: dash?.kpis?.pending_bed_requests ?? 0 },
                  { label: "Active SOS", val: dash?.kpis?.emergency_requests_active ?? 0 },
                ].map((k) => (
                  <Card key={k.label}>
                    <CardContent className="p-4">
                      <div className="text-xs font-medium text-[#54697a]">{k.label}</div>
                      <div className="mt-1 text-2xl font-extrabold text-[#12344A]">{k.val}</div>
                    </CardContent>
                  </Card>
                ))}
              </div>

              <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
                <Card>
                  <CardHeader>
                    <CardTitle>Bed & Ventilator Capacity Distribution</CardTitle>
                    <CardDescription>Live PostgreSQL census counts</CardDescription>
                  </CardHeader>
                  <CardContent className="h-64">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={dash?.bed_breakdown || []}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#e2ecf3" />
                        <XAxis dataKey="category" tick={{ fontSize: 11 }} />
                        <YAxis tick={{ fontSize: 11 }} />
                        <Tooltip />
                        <Legend />
                        <Bar dataKey="occupied" name="Occupied" fill="#12344A" radius={[4, 4, 0, 0]} />
                        <Bar dataKey="available" name="Available" fill="#0D9488" radius={[4, 4, 0, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader>
                    <CardTitle>Demand History & 7-Day MediGrid Baseline</CardTitle>
                    <CardDescription>Synthetic occupancy % trajectory + moving average baseline</CardDescription>
                  </CardHeader>
                  <CardContent className="h-64">
                    <ResponsiveContainer width="100%" height="100%">
                      <LineChart data={dash?.demand_trend || []}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#e2ecf3" />
                        <XAxis dataKey="date" tick={{ fontSize: 10 }} />
                        <YAxis tick={{ fontSize: 11 }} />
                        <Tooltip />
                        <Legend />
                        <Line
                          type="monotone"
                          dataKey="observed_value"
                          name="Observed %"
                          stroke="#12344A"
                          strokeWidth={2}
                          dot={false}
                        />
                        <Line
                          type="monotone"
                          dataKey="moving_avg_7d"
                          name="7-Day Moving Avg"
                          stroke="#0D9488"
                          strokeWidth={2}
                          dot={false}
                        />
                        <Line
                          type="monotone"
                          dataKey="forecast_value"
                          name="7-Day Baseline Forecast"
                          stroke="#ea580c"
                          strokeDasharray="4 4"
                          strokeWidth={2}
                        />
                      </LineChart>
                    </ResponsiveContainer>
                  </CardContent>
                </Card>
              </div>

              <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
                <Card>
                  <CardHeader>
                    <CardTitle>Department OPD Wait Times (min)</CardTitle>
                  </CardHeader>
                  <CardContent className="h-56">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={dash?.department_utilization || []} layout="vertical">
                        <CartesianGrid strokeDasharray="3 3" stroke="#e2ecf3" />
                        <XAxis type="number" tick={{ fontSize: 11 }} />
                        <YAxis dataKey="department" type="category" width={125} tick={{ fontSize: 11 }} />
                        <Tooltip />
                        <Bar dataKey="wait_time_minutes" name="Avg Wait (min)" fill="#075E63" radius={[0, 4, 4, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader className="flex flex-row items-center justify-between">
                    <div>
                      <CardTitle>Incoming Coordination Queue</CardTitle>
                      <CardDescription>Recent Bed & SOS requests requiring attention</CardDescription>
                    </div>
                    <Button size="sm" variant="outline" onClick={() => setActiveTab("requests")}>
                      Review All
                    </Button>
                  </CardHeader>
                  <CardContent className="space-y-2.5 text-xs">
                    {bedRequests.slice(0, 3).map((b) => (
                      <div key={b.id} className="flex items-center justify-between rounded-lg bg-[#F4F8FA] p-2.5 border">
                        <div>
                          <span className="font-mono font-bold text-[#075E63]">{b.request_code}</span> •{" "}
                          <strong>{b.patient_name}</strong> ({b.requested_bed_type.toUpperCase()})
                        </div>
                        <Badge variant={b.is_confirmed ? "success" : "warning"}>{b.status}</Badge>
                      </div>
                    ))}
                    {sosRequests.slice(0, 2).map((s) => (
                      <div key={s.id} className="flex items-center justify-between rounded-lg bg-red-50 p-2.5 border border-red-200">
                        <div>
                          <span className="font-mono font-bold text-red-700">{s.sos_code}</span> •{" "}
                          {s.patient_location_text}
                        </div>
                        <Badge variant="danger">{s.status}</Badge>
                      </div>
                    ))}
                  </CardContent>
                </Card>
              </div>
            </>
          )}

          {/* 2. BED MANAGEMENT */}
          {activeTab === "beds" && (
            <Card>
              <CardHeader>
                <CardTitle>Bed & Critical Capacity Management</CardTitle>
                <CardDescription>
                  Updates persist in PostgreSQL with operator timestamps and immediately reflect in Patient discovery.
                </CardDescription>
              </CardHeader>
              <CardContent>
                <form onSubmit={handleSaveBeds} className="grid grid-cols-1 gap-4 sm:grid-cols-3">
                  <div>
                    <label className="mb-1 block text-xs font-semibold">Total General Beds</label>
                    <Input
                      type="number"
                      value={bedForm.total_general_beds}
                      onChange={(e) => setBedForm({ ...bedForm, total_general_beds: Number(e.target.value) })}
                    />
                  </div>
                  <div>
                    <label className="mb-1 block text-xs font-semibold">Occupied General Beds</label>
                    <Input
                      type="number"
                      value={bedForm.occupied_general_beds}
                      onChange={(e) => setBedForm({ ...bedForm, occupied_general_beds: Number(e.target.value) })}
                    />
                  </div>
                  <div>
                    <label className="mb-1 block text-xs font-semibold">Available General Beds</label>
                    <Input
                      type="number"
                      value={bedForm.available_general_beds}
                      onChange={(e) => setBedForm({ ...bedForm, available_general_beds: Number(e.target.value) })}
                    />
                  </div>
                  <div>
                    <label className="mb-1 block text-xs font-semibold">Total ICU Beds</label>
                    <Input
                      type="number"
                      value={bedForm.total_icu_beds}
                      onChange={(e) => setBedForm({ ...bedForm, total_icu_beds: Number(e.target.value) })}
                    />
                  </div>
                  <div>
                    <label className="mb-1 block text-xs font-semibold">Occupied ICU Beds</label>
                    <Input
                      type="number"
                      value={bedForm.occupied_icu_beds}
                      onChange={(e) => setBedForm({ ...bedForm, occupied_icu_beds: Number(e.target.value) })}
                    />
                  </div>
                  <div>
                    <label className="mb-1 block text-xs font-semibold">Available ICU Beds</label>
                    <Input
                      type="number"
                      value={bedForm.available_icu_beds}
                      onChange={(e) => setBedForm({ ...bedForm, available_icu_beds: Number(e.target.value) })}
                    />
                  </div>
                  <div>
                    <label className="mb-1 block text-xs font-semibold">Ventilators Total</label>
                    <Input
                      type="number"
                      value={bedForm.ventilator_total}
                      onChange={(e) => setBedForm({ ...bedForm, ventilator_total: Number(e.target.value) })}
                    />
                  </div>
                  <div>
                    <label className="mb-1 block text-xs font-semibold">Ventilators Available</label>
                    <Input
                      type="number"
                      value={bedForm.ventilator_available}
                      onChange={(e) => setBedForm({ ...bedForm, ventilator_available: Number(e.target.value) })}
                    />
                  </div>
                  <div>
                    <label className="mb-1 block text-xs font-semibold">Verification Status</label>
                    <Select
                      value={bedForm.verification_status}
                      onChange={(e) => setBedForm({ ...bedForm, verification_status: e.target.value })}
                    >
                      <option value="verified">Verified</option>
                      <option value="self_reported">Self Reported</option>
                      <option value="pending_review">Pending Review</option>
                    </Select>
                  </div>
                  <div className="sm:col-span-3">
                    <Button type="submit">Save & Timestamp Bed Census</Button>
                  </div>
                </form>
              </CardContent>
            </Card>
          )}

          {/* 3. DEPARTMENTS & OPD */}
          {activeTab === "departments" && (
            <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
              <Card>
                <CardHeader>
                  <CardTitle>Departments & OPD Schedules</CardTitle>
                </CardHeader>
                <CardContent className="space-y-4">
                  <form onSubmit={handleSaveDept} className="grid grid-cols-1 gap-2.5 rounded-lg bg-[#F4F8FA] p-3.5 border">
                    <Input required placeholder="Department Name" value={deptName} onChange={(e) => setDeptName(e.target.value)} />
                    <div className="grid grid-cols-2 gap-2">
                      <Input placeholder="Lead Doctor" value={deptHead} onChange={(e) => setDeptHead(e.target.value)} />
                      <Input type="number" placeholder="Wait min" value={deptWait} onChange={(e) => setDeptWait(e.target.value)} />
                    </div>
                    <Input required placeholder="OPD Schedule" value={deptSchedule} onChange={(e) => setDeptSchedule(e.target.value)} />
                    <Button type="submit" size="sm">Add / Update Department</Button>
                  </form>

                  <div className="space-y-2 text-xs">
                    {(facilityDetail?.departments || []).map((d: any) => (
                      <div key={d.id} className="rounded-lg border p-3 flex justify-between items-center">
                        <div>
                          <div className="font-bold text-[#12344A]">{d.name}</div>
                          <div className="text-[#54697a]">{d.head_name} • {d.opd_schedule}</div>
                        </div>
                        <Badge variant={d.is_available ? "teal" : "warning"}>{d.wait_time_minutes} min</Badge>
                      </div>
                    ))}
                  </div>
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle>Services & Indicative Costs (INR)</CardTitle>
                </CardHeader>
                <CardContent className="space-y-4">
                  <form onSubmit={handleSaveService} className="grid grid-cols-1 gap-2.5 rounded-lg bg-[#F4F8FA] p-3.5 border">
                    <Input required placeholder="Service Name" value={svcName} onChange={(e) => setSvcName(e.target.value)} />
                    <div className="grid grid-cols-2 gap-2">
                      <Input required placeholder="Category" value={svcCat} onChange={(e) => setSvcCat(e.target.value)} />
                      <Input required type="number" placeholder="Indicative INR" value={svcCost} onChange={(e) => setSvcCost(e.target.value)} />
                    </div>
                    <Button type="submit" size="sm" variant="navy">Add / Update Service Tariff</Button>
                  </form>

                  <div className="space-y-2 text-xs">
                    {(facilityDetail?.services || []).map((s: any) => (
                      <div key={s.id} className="rounded-lg border p-3 flex justify-between items-center">
                        <div>
                          <div className="font-bold text-[#12344A]">{s.service_name}</div>
                          <div className="text-[#54697a]">{s.category} • {s.cost_source}</div>
                        </div>
                        <Badge variant="default">{formatCurrencyINR(s.indicative_cost_inr)}</Badge>
                      </div>
                    ))}
                  </div>
                </CardContent>
              </Card>
            </div>
          )}

          {/* 4. PATIENT REQUESTS (Workflow B) */}
          {activeTab === "requests" && (
            <Card>
              <CardHeader>
                <CardTitle>Incoming Patient Bed Requests</CardTitle>
                <CardDescription>
                  Confirming a bed request atomically updates open bed counts and reflects immediately in the Patient Portal.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                {bedRequests.length === 0 ? (
                  <p className="text-sm text-[#54697a]">No bed requests for this hospital.</p>
                ) : (
                  bedRequests.map((req) => (
                    <div key={req.id} className="rounded-xl border border-[#dce6ee] bg-[#F4F8FA] p-4 space-y-3">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div>
                          <span className="font-mono text-xs font-bold text-[#075E63]">{req.request_code}</span>
                          <h4 className="font-bold text-[#12344A]">
                            {req.patient_name} ({req.patient_caremesh_id})
                          </h4>
                          <p className="text-xs text-[#54697a]">
                            Bed: <strong className="uppercase">{req.requested_bed_type}</strong> • Service:{" "}
                            {req.required_service} • Budget: {formatCurrencyINR(req.budget_inr)}
                          </p>
                        </div>
                        <Badge
                          variant={
                            req.is_confirmed
                              ? "success"
                              : req.status === "rejected"
                              ? "danger"
                              : "warning"
                          }
                        >
                          {req.status.replace("_", " ").toUpperCase()}
                        </Badge>
                      </div>
                      {req.patient_notes && (
                        <p className="text-xs bg-white rounded-lg p-2.5 border">{req.patient_notes}</p>
                      )}
                      <div className="flex flex-col gap-2 sm:flex-row">
                        <Input
                          placeholder="Hospital response note for patient..."
                          value={reviewNotes[req.id] || ""}
                          onChange={(e) => setReviewNotes({ ...reviewNotes, [req.id]: e.target.value })}
                        />
                        <div className="flex gap-2 shrink-0">
                          <Button size="sm" variant="outline" onClick={() => handleReviewBedReq(req.id, "under_review")}>
                            Mark Reviewing
                          </Button>
                          <Button size="sm" onClick={() => handleReviewBedReq(req.id, "confirmed")}>
                            Confirm Bed
                          </Button>
                          <Button size="sm" variant="danger" onClick={() => handleReviewBedReq(req.id, "rejected")}>
                            Reject
                          </Button>
                        </div>
                      </div>
                    </div>
                  ))
                )}
              </CardContent>
            </Card>
          )}

          {/* 5. EMERGENCY COORDINATION (Workflow A) */}
          {activeTab === "emergency" && (
            <Card>
              <CardHeader>
                <CardTitle>Emergency SOS Coordination Queue</CardTitle>
                <CardDescription>
                  Simulated hackathon coordination: review patient-submitted location & MediGrid suggestions, then acknowledge. Does not dispatch real ambulances.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                {sosRequests.length === 0 ? (
                  <p className="text-sm text-[#54697a]">No emergency coordination alerts right now.</p>
                ) : (
                  sosRequests.map((sos) => (
                    <div key={sos.id} className="rounded-xl border border-red-200 bg-red-50/40 p-4 space-y-3">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div>
                          <span className="font-mono text-xs font-bold text-red-700">{sos.sos_code}</span>
                          <h4 className="font-bold text-[#12344A]">
                            {sos.patient_name} ({sos.patient_caremesh_id}) • {sos.contact_phone}
                          </h4>
                          <p className="text-xs text-[#54697a]">Location: {sos.patient_location_text}</p>
                        </div>
                        <Badge variant={sos.status === "acknowledged" ? "success" : "danger"}>
                          {sos.status.replace(/_/g, " ").toUpperCase()}
                        </Badge>
                      </div>
                      <p className="text-xs text-[#203342] bg-white rounded-lg p-3 border">{sos.emergency_summary}</p>
                      {(sos.recommended_facilities || []).length > 0 && (
                        <div className="rounded-lg bg-white p-2.5 border text-[11px] space-y-1">
                          <div className="font-bold text-[#075E63]">MediGrid Recommended Receiving Facilities:</div>
                          {sos.recommended_facilities.map((rf: any, idx: number) => (
                            <div key={idx}>
                              #{idx + 1} {rf.facility_name} — {rf.reason}
                            </div>
                          ))}
                        </div>
                      )}
                      <div className="flex flex-col gap-2 sm:flex-row">
                        <Input
                          placeholder="Operator acknowledgement note..."
                          value={sosNotes[sos.id] || ""}
                          onChange={(e) => setSosNotes({ ...sosNotes, [sos.id]: e.target.value })}
                        />
                        <div className="flex gap-2 shrink-0">
                          <Button size="sm" variant="outline" onClick={() => handleSosStatus(sos.id, "facility_reviewing")}>
                            Reviewing
                          </Button>
                          <Button size="sm" onClick={() => handleSosStatus(sos.id, "acknowledged")}>
                            Acknowledge SOS
                          </Button>
                          <Button size="sm" variant="navy" onClick={() => handleSosStatus(sos.id, "closed")}>
                            Close
                          </Button>
                        </div>
                      </div>
                    </div>
                  ))
                )}
              </CardContent>
            </Card>
          )}

          {/* 6. REFERRALS */}
          {activeTab === "referrals" && (
            <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
              <Card className="lg:col-span-5">
                <CardHeader>
                  <CardTitle>Initiate Inter-Hospital Referral</CardTitle>
                </CardHeader>
                <CardContent>
                  <form onSubmit={handleCreateReferral} className="space-y-3">
                    <div>
                      <label className="mb-1 block text-xs font-semibold">Receiving Hospital</label>
                      <Select value={refToHosp} onChange={(e) => setRefToHosp(e.target.value)}>
                        {allHospitals
                          .filter((h) => h.id !== dash?.facility?.id)
                          .map((h) => (
                            <option key={h.id} value={h.id}>
                              {h.name} ({h.available_general_beds} open)
                            </option>
                          ))}
                      </Select>
                    </div>
                    <Input
                      required
                      placeholder="Patient Reference (e.g. CM-248910)"
                      value={refPatientLabel}
                      onChange={(e) => setRefPatientLabel(e.target.value)}
                    />
                    <div className="grid grid-cols-2 gap-2">
                      <Input required placeholder="Department Needed" value={refDept} onChange={(e) => setRefDept(e.target.value)} />
                      <Select value={refUrgency} onChange={(e) => setRefUrgency(e.target.value)}>
                        <option value="routine">Routine</option>
                        <option value="priority">Priority</option>
                        <option value="urgent_coordination">Urgent Coordination</option>
                      </Select>
                    </div>
                    <Textarea
                      required
                      placeholder="Clinical coordination reason & transfer notes..."
                      value={refReason}
                      onChange={(e) => setRefReason(e.target.value)}
                    />
                    <Button type="submit" className="w-full">Send Referral</Button>
                  </form>
                </CardContent>
              </Card>

              <Card className="lg:col-span-7">
                <CardHeader>
                  <CardTitle>Active Referrals</CardTitle>
                </CardHeader>
                <CardContent className="space-y-3">
                  {referrals.map((r) => (
                    <div key={r.id} className="rounded-xl border p-3.5 text-xs space-y-2 bg-[#F4F8FA]">
                      <div className="flex justify-between items-center">
                        <span className="font-bold text-[#12344A]">
                          {r.referral_code}: {r.from_facility_name} → {r.to_facility_name}
                        </span>
                        <Badge variant="teal">{r.status}</Badge>
                      </div>
                      <p>{r.patient_reference_label} • Dept: {r.department_needed} • {r.reason}</p>
                      <div className="flex gap-2">
                        <Button size="sm" variant="outline" onClick={() => handleReferralStatus(r.id, "acknowledged")}>Acknowledge</Button>
                        <Button size="sm" onClick={() => handleReferralStatus(r.id, "accepted")}>Accept</Button>
                        <Button size="sm" variant="navy" onClick={() => handleReferralStatus(r.id, "completed")}>Complete</Button>
                      </div>
                    </div>
                  ))}
                </CardContent>
              </Card>
            </div>
          )}

          {/* 7. RESOURCE MANAGEMENT */}
          {activeTab === "resources" && (
            <Card>
              <CardHeader className="flex flex-row items-center justify-between">
                <div>
                  <CardTitle>Network Dispensary Non-Expired Supply Visibility</CardTitle>
                  <CardDescription>
                    MediGrid excludes expired lots. Batch lot numbers remain gated until dispensary pharmacist review.
                  </CardDescription>
                </div>
                <Button size="sm" onClick={() => setActiveTab("medicine-requests")}>
                  Request Medicine Supply
                </Button>
              </CardHeader>
              <CardContent>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead className="border-b bg-[#F4F8FA] text-[#12344A]">
                      <tr>
                        <th className="p-2.5">Medicine</th>
                        <th className="p-2.5">Dispensary</th>
                        <th className="p-2.5">Available Qty</th>
                        <th className="p-2.5">Expiry Status</th>
                        <th className="p-2.5">Freshness</th>
                      </tr>
                    </thead>
                    <tbody>
                      {dispensaryStock.map((item) => (
                        <tr key={item.id} className="border-b">
                          <td className="p-2.5 font-semibold text-[#12344A]">{item.medicine_name}</td>
                          <td className="p-2.5">{item.facility_name}</td>
                          <td className="p-2.5">{item.quantity} {item.unit}</td>
                          <td className="p-2.5">
                            <Badge variant={item.expiry_status === "expiring_soon" ? "warning" : "teal"}>
                              {item.expiry_status.replace("_", " ")}
                            </Badge>
                          </td>
                          <td className="p-2.5 text-[#54697a]">{item.freshness}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </CardContent>
            </Card>
          )}

          {/* 8. MEDICINE REQUESTS (Workflow C) */}
          {activeTab === "medicine-requests" && (
            <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
              <Card className="lg:col-span-5">
                <CardHeader>
                  <CardTitle>Report Shortage & Request Supply</CardTitle>
                  <CardDescription>
                    MediGrid automatically finds non-expired dispensary stock and alerts the matched dispensary for operator verification.
                  </CardDescription>
                </CardHeader>
                <CardContent>
                  <form onSubmit={handleCreateSupplyReq} className="space-y-3">
                    <div>
                      <label className="mb-1 block text-xs font-semibold">Medicine Name</label>
                      <Input required value={supMed} onChange={(e) => setSupMed(e.target.value)} />
                    </div>
                    <div className="grid grid-cols-2 gap-2">
                      <div>
                        <label className="mb-1 block text-xs font-semibold">Category</label>
                        <Input required value={supCat} onChange={(e) => setSupCat(e.target.value)} />
                      </div>
                      <div>
                        <label className="mb-1 block text-xs font-semibold">Quantity Needed</label>
                        <Input required type="number" min={1} value={supQty} onChange={(e) => setSupQty(e.target.value)} />
                      </div>
                    </div>
                    <div>
                      <label className="mb-1 block text-xs font-semibold">Shortage Severity</label>
                      <Select value={supSeverity} onChange={(e) => setSupSeverity(e.target.value)}>
                        <option value="moderate">Moderate</option>
                        <option value="high">High</option>
                        <option value="critical">Critical</option>
                      </Select>
                    </div>
                    <Textarea
                      placeholder="Ward demand & storage notes..."
                      value={supNotes}
                      onChange={(e) => setSupNotes(e.target.value)}
                    />
                    <Button type="submit" className="w-full">Submit Supply Coordination Request</Button>
                  </form>
                </CardContent>
              </Card>

              <Card className="lg:col-span-7">
                <CardHeader>
                  <CardTitle>Supply Requests & Dispensary Verification Status</CardTitle>
                </CardHeader>
                <CardContent className="space-y-3">
                  {supplyRequests.map((sr) => (
                    <div key={sr.id} className="rounded-xl border bg-[#F4F8FA] p-3.5 text-xs space-y-1.5">
                      <div className="flex items-center justify-between">
                        <span className="font-bold text-[#12344A]">
                          {sr.request_code}: {sr.medicine_name} ({sr.requested_quantity} units)
                        </span>
                        <Badge variant={sr.status === "fulfilled" || sr.status === "approved" ? "success" : "warning"}>
                          {sr.status.toUpperCase()}
                        </Badge>
                      </div>
                      <p className="text-[#54697a]">
                        Dispensary: {sr.dispensary_name || "Pending Match"} • Severity: {sr.shortage_severity}
                      </p>
                      {sr.verified_batch_lot && (
                        <p className="text-[#075E63] font-semibold">
                          Verified Batch: {sr.verified_batch_lot} • Approved Qty: {sr.approved_quantity}
                        </p>
                      )}
                      {sr.dispensary_notes && <p className="text-[#203342]">Note: {sr.dispensary_notes}</p>}
                    </div>
                  ))}
                </CardContent>
              </Card>
            </div>
          )}

          {/* 9. MEDIGRID INSIGHTS */}
          {activeTab === "medigrid" && medigrid && (
            <div className="space-y-4">
              <div className="rounded-xl bg-[#12344A] p-4 text-white text-xs">
                <strong className="text-sm">MediGrid Explainable Operational Intelligence</strong> — Every insight lists detected data, records analysed, freshness, limitations, and human action required.
              </div>
              {(medigrid.capacity_gaps?.alerts || []).map((a: any, i: number) => (
                <MediGridInsightCard
                  key={`cap-${i}`}
                  title={a.facility_name}
                  capability={a.capability}
                  severity={a.severity}
                  whatDetected={a.what_detected}
                  whyGenerated={a.why_generated}
                  dataFreshness={a.data_freshness}
                  confidenceOrUncertainty={a.confidence_or_uncertainty}
                  suggestedHumanAction={a.suggested_human_action}
                  recordsAnalysed={a.records_analysed}
                />
              ))}
              {(medigrid.supply_gaps?.recommendations || []).map((s: any, i: number) => (
                <MediGridInsightCard
                  key={`sup-${i}`}
                  title={`${s.medicine_name} (${s.request_code})`}
                  capability={s.capability}
                  severity={s.severity}
                  whatDetected={s.what_detected}
                  whyGenerated={s.why_generated}
                  dataFreshness={s.data_freshness}
                  confidenceOrUncertainty={s.confidence_or_uncertainty}
                  suggestedHumanAction={s.suggested_human_action}
                  recordsAnalysed={s.records_analysed}
                />
              ))}
              {(medigrid.accessibility_gaps?.alerts || []).map((ac: any, i: number) => (
                <MediGridInsightCard
                  key={`acc-${i}`}
                  title={ac.facility_name}
                  capability={ac.capability}
                  severity={ac.severity}
                  whatDetected={ac.what_detected}
                  whyGenerated={ac.why_generated}
                  dataFreshness={ac.data_freshness}
                  confidenceOrUncertainty={ac.confidence_or_uncertainty}
                  suggestedHumanAction={ac.suggested_human_action}
                  recordsAnalysed={ac.records_analysed}
                />
              ))}
              {medigrid.demand_forecast?.explanation && (
                <MediGridInsightCard
                  title="7-Day Demand-Supply Statistical Baseline"
                  capability={medigrid.demand_forecast.capability}
                  severity="info"
                  whatDetected={medigrid.demand_forecast.explanation.what_detected}
                  whyGenerated={medigrid.demand_forecast.explanation.why_generated}
                  dataFreshness={medigrid.demand_forecast.explanation.data_freshness}
                  confidenceOrUncertainty={medigrid.demand_forecast.explanation.confidence_or_uncertainty}
                  suggestedHumanAction={medigrid.demand_forecast.explanation.suggested_human_action}
                  recordsAnalysed={medigrid.demand_forecast.explanation.records_analysed}
                />
              )}
              {medigrid.medicine_shortage_predictions?.alerts?.length > 0 && (
                <Card>
                  <CardHeader>
                    <CardTitle>Medicine Shortage & Expiry Risk Predictions (Next 7 Days)</CardTitle>
                    <CardDescription>{medigrid.medicine_shortage_predictions.limitations}</CardDescription>
                  </CardHeader>
                  <CardContent className="space-y-2 text-xs">
                    {medigrid.medicine_shortage_predictions.alerts.slice(0, 6).map((al: any, idx: number) => (
                      <div key={idx} className="rounded-lg border bg-[#F4F8FA] p-3 flex flex-wrap justify-between items-center gap-2">
                        <div>
                          <strong className="text-[#12344A]">{al.medicine_name}</strong> ({al.facility_name})
                          <div className="text-[#54697a]">{al.basis}</div>
                        </div>
                        <Badge variant={al.severity === "high" ? "danger" : "warning"}>
                          {al.expiry_status === "expired" ? "EXPIRED" : "LOW / AT RISK"}
                        </Badge>
                      </div>
                    ))}
                  </CardContent>
                </Card>
              )}
              {medigrid.emergency_recommendations?.recommendations?.length > 0 && (
                <Card>
                  <CardHeader>
                    <CardTitle>Emergency Coordination Readiness Ranking</CardTitle>
                    <CardDescription>{medigrid.emergency_recommendations.disclaimer}</CardDescription>
                  </CardHeader>
                  <CardContent className="space-y-2 text-xs">
                    {medigrid.emergency_recommendations.recommendations.slice(0, 4).map((er: any, idx: number) => (
                      <div key={idx} className="rounded-lg border p-2.5 flex justify-between items-center">
                        <span><strong>#{idx + 1} {er.facility_name}</strong> — {er.reason}</span>
                        <Badge variant="teal">Score {er.score}</Badge>
                      </div>
                    ))}
                  </CardContent>
                </Card>
              )}
              {medigrid.compliance_status && (
                <Card>
                  <CardHeader>
                    <CardTitle>Network Facility Compliance Status</CardTitle>
                    <CardDescription>
                      {medigrid.compliance_status.overdue_count} of {medigrid.compliance_status.total_facilities} facilities currently overdue for verification
                    </CardDescription>
                  </CardHeader>
                </Card>
              )}
            </div>
          )}

          {/* 10.5 COMPLIANCE & ACCOUNTABILITY */}
          {activeTab === "compliance" && (
            <FacilityCompliancePanel onVerified={loadAll} />
          )}

          {/* 10. FEEDBACK */}
          {activeTab === "feedback" && (
            <div className="space-y-4">
              {dash?.feedback_summary?.explanation && (
                <MediGridInsightCard
                  title="Patient Feedback Theme Clustering"
                  capability="Feedback Intelligence"
                  severity="info"
                  whatDetected={dash.feedback_summary.explanation.what_detected}
                  whyGenerated={dash.feedback_summary.explanation.why_generated}
                  dataFreshness={dash.feedback_summary.explanation.data_freshness}
                  confidenceOrUncertainty={dash.feedback_summary.explanation.confidence_or_uncertainty}
                  suggestedHumanAction={dash.feedback_summary.explanation.suggested_human_action}
                  recordsAnalysed={dash.feedback_summary.explanation.records_analysed}
                />
              )}
              <Card>
                <CardHeader>
                  <CardTitle>Recent Facility Feedback</CardTitle>
                </CardHeader>
                <CardContent className="space-y-3">
                  {(dash?.feedback_summary?.recent_entries || []).map((fb: any) => (
                    <div key={fb.id} className="rounded-lg border p-3 text-xs space-y-1">
                      <div className="flex justify-between">
                        <span className="font-bold text-[#12344A]">Rating: {fb.rating}/5 • {fb.category}</span>
                        <span className="text-[#54697a]">{formatDateTime(fb.created_at)}</span>
                      </div>
                      <p>{fb.comment}</p>
                      <div className="flex flex-wrap gap-1 pt-1">
                        {(fb.themes || []).map((t: string) => (
                          <Badge key={t} variant="teal">{t}</Badge>
                        ))}
                      </div>
                    </div>
                  ))}
                </CardContent>
              </Card>
            </div>
          )}

          {/* 11. SETTINGS */}
          {activeTab === "settings" && (
            <Card className="max-w-2xl">
              <CardHeader>
                <CardTitle>Hospital Profile & Verification Settings</CardTitle>
              </CardHeader>
              <CardContent>
                <form onSubmit={handleSaveSettings} className="space-y-4">
                  <div>
                    <label className="mb-1 block text-xs font-semibold">Contact Phone</label>
                    <Input value={setPhone} onChange={(e) => setSetPhone(e.target.value)} />
                  </div>
                  <div>
                    <label className="mb-1 block text-xs font-semibold">Address</label>
                    <Input value={setAddr} onChange={(e) => setSetAddr(e.target.value)} />
                  </div>
                  <div>
                    <label className="mb-1 block text-xs font-semibold">Verification Status</label>
                    <Select value={setVerify} onChange={(e) => setSetVerify(e.target.value)}>
                      <option value="verified">Verified</option>
                      <option value="self_reported">Self Reported</option>
                      <option value="pending_review">Pending Review</option>
                    </Select>
                  </div>
                  <label className="flex items-center gap-2 text-xs font-medium">
                    <input type="checkbox" checked={setEmg} onChange={(e) => setSetEmg(e.target.checked)} />
                    24x7 Emergency Coordination Capable
                  </label>
                  <Button type="submit">Update Facility Settings</Button>
                </form>
              </CardContent>
            </Card>
          )}
        </div>
      )}
    </PortalShell>
  );
};
