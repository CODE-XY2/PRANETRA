import React, { useCallback, useEffect, useState } from "react";
import {
  AlertTriangle,
  BarChart3,
  BrainCircuit,
  CalendarClock,
  ClipboardList,
  History,
  LayoutDashboard,
  Package,
  Plus,
  Search,
  Settings,
  ShieldAlert,
  ShieldCheck,
  Trash2,
  TrendingUp,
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
import { ConfirmDialog, Modal } from "@/components/ui/dialog";
import { Input, Select } from "@/components/ui/input";
import { DashboardSkeleton } from "@/components/ui/skeleton";
import { useLanguage } from "@/context/LanguageContext";
import { useToast } from "@/context/ToastContext";
import { api } from "@/lib/api";
import { formatDateTime } from "@/lib/utils";

export const DispensaryPortal: React.FC = () => {
  const { showToast } = useToast();
  const { t } = useLanguage();
  const [activeTab, setActiveTab] = useState("dashboard");
  const [loading, setLoading] = useState(true);

  const [dash, setDash] = useState<any>(null);
  const [items, setItems] = useState<any[]>([]);
  const [movements, setMovements] = useState<any[]>([]);
  const [supplyRequests, setSupplyRequests] = useState<any[]>([]);
  const [supplyGaps, setSupplyGaps] = useState<any>(null);

  // Inventory filters
  const [searchInv, setSearchInv] = useState("");
  const [expiryFilter, setExpiryFilter] = useState("");
  const [stockFilter, setStockFilter] = useState("");

  // Add / Edit modal
  const [addModalOpen, setAddModalOpen] = useState(false);
  const [newMed, setNewMed] = useState({
    medicine_name: "",
    generic_name: "",
    category: "Antibiotics",
    batch_lot_number: "",
    quantity: "100",
    unit: "strips",
    reorder_threshold: "25",
    expiry_date: "2027-06-30",
  });
  const [editQtyMap, setEditQtyMap] = useState<Record<string, string>>({});
  const [deleteTarget, setDeleteTarget] = useState<any | null>(null);

  // Supply request review state (Workflow C)
  const [humanCheckMap, setHumanCheckMap] = useState<Record<string, boolean>>({});
  const [lotMap, setLotMap] = useState<Record<string, string>>({});
  const [dispNotesMap, setDispNotesMap] = useState<Record<string, string>>({});
  const [approveQtyMap, setApproveQtyMap] = useState<Record<string, string>>({});

  // Settings
  const [setPhone, setSetPhone] = useState("");
  const [setAddr, setSetAddr] = useState("");
  const [setVerify, setSetVerify] = useState("verified");

  const loadAll = useCallback(async () => {
    setLoading(true);
    try {
      const [dRes, invRes, movRes, supRes, sgRes] = await Promise.all([
        api.get<any>("/api/dashboard/dispensary"),
        api.get<any>("/api/inventory"),
        api.get<any>("/api/inventory/movements"),
        api.get<any>("/api/supply-requests"),
        api.get<any>("/api/medigrid/supply-gaps"),
      ]);
      setDash(dRes);
      setItems(invRes.items || []);
      setMovements(movRes.movements || []);
      setSupplyRequests(supRes.supply_requests || []);
      setSupplyGaps(sgRes);

      if (dRes?.facility) {
        setSetPhone(dRes.facility.phone || "");
        setSetAddr(dRes.facility.address || "");
        setSetVerify(dRes.facility.verification_status || "verified");
      }
    } catch (err: any) {
      showToast("Error loading dispensary portal", err.message, "error");
    } finally {
      setLoading(false);
    }
  }, [showToast]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const navItems: SidebarNavItem[] = [
    { id: "dashboard", label: t("dashboardTab"), icon: LayoutDashboard },
    { id: "inventory", label: t("inventoryTab"), icon: Package },
    {
      id: "expiry",
      label: t("expiryTab"),
      icon: CalendarClock,
      badge: (dash?.kpis?.expiring_soon_items ?? 0) + (dash?.kpis?.expired_quarantined_items ?? 0),
    },
    { id: "stock-updates", label: t("stockUpdatesTab"), icon: History },
    { id: "demand", label: t("demandMonitoringTab"), icon: TrendingUp },
    {
      id: "hospital-requests",
      label: t("hospitalReqTab"),
      icon: ClipboardList,
      badge: dash?.kpis?.pending_hospital_requests,
    },
    { id: "supply-coordination", label: t("supplyCoordTab"), icon: BrainCircuit },
    { id: "analytics", label: t("analyticsTab"), icon: BarChart3 },
    {
      id: "compliance",
      label: t("complianceTab"),
      icon: ShieldAlert,
      badge: dash?.compliance?.active_warnings_count,
    },
    { id: "settings", label: t("settingsTab"), icon: Settings },
  ];

  const handleAddMedicine = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const res = await api.post<any>("/api/inventory", {
        ...newMed,
        quantity: Number(newMed.quantity),
        reorder_threshold: Number(newMed.reorder_threshold),
      });
      showToast("Medicine Added", res.message, "success");
      setAddModalOpen(false);
      setNewMed({
        medicine_name: "",
        generic_name: "",
        category: "Antibiotics",
        batch_lot_number: "",
        quantity: "100",
        unit: "strips",
        reorder_threshold: "25",
        expiry_date: "2027-06-30",
      });
      await loadAll();
    } catch (err: any) {
      showToast("Add Failed", err.message, "error");
    }
  };

  const handleUpdateQty = async (item: any) => {
    const raw = editQtyMap[item.id];
    if (raw === undefined || raw === "") return;
    try {
      const res = await api.patch<any>(`/api/inventory/${item.id}`, {
        quantity: Number(raw),
        adjustment_reason: "Updated from Dispensary Stock Updates view",
      });
      showToast("Stock Updated", res.message, "success");
      await loadAll();
    } catch (err: any) {
      showToast("Stock Update Failed", err.message, "error");
    }
  };

  const handleConfirmDelete = async () => {
    if (!deleteTarget) return;
    try {
      const res = await api.del<any>(`/api/inventory/${deleteTarget.id}`);
      showToast("Batch Deleted", res.message, "success");
      setDeleteTarget(null);
      await loadAll();
    } catch (err: any) {
      showToast("Delete Error", err.message, "error");
    }
  };

  const handleReviewSupply = async (req: any, status: "under_review" | "approved" | "fulfilled" | "rejected") => {
    try {
      const res = await api.patch<any>(`/api/supply-requests/${req.id}/review`, {
        status,
        approved_quantity: approveQtyMap[req.id] ? Number(approveQtyMap[req.id]) : req.requested_quantity,
        dispensary_notes: dispNotesMap[req.id] || `Processed as ${status} by dispensary pharmacist.`,
        human_verification_checked: Boolean(humanCheckMap[req.id]),
        verified_batch_lot: lotMap[req.id] || undefined,
      });
      showToast("Supply Request Updated", res.message, "success");
      await loadAll();
    } catch (err: any) {
      showToast("Verification / Transfer Blocked", err.message, "error");
    }
  };

  const handleSaveSettings = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.patch("/api/hospitals/my-facility/settings", {
        phone: setPhone,
        address: setAddr,
        verification_status: setVerify,
      });
      showToast("Dispensary Settings Saved", "Updated in PostgreSQL.", "success");
      await loadAll();
    } catch (err: any) {
      showToast("Settings Error", err.message, "error");
    }
  };

  const filteredItems = items.filter((i) => {
    if (
      searchInv &&
      !i.medicine_name.toLowerCase().includes(searchInv.toLowerCase()) &&
      !i.batch_lot_number.toLowerCase().includes(searchInv.toLowerCase())
    ) {
      return false;
    }
    if (expiryFilter && i.expiry_status !== expiryFilter) return false;
    if (stockFilter && i.stock_status !== stockFilter) return false;
    return true;
  });

  return (
    <PortalShell
      portalTitle={t("dispensaryOpsTitle")}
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
                  <strong>30-Day Inventory Verification Overdue:</strong> Dispensary stock has not been verified within 30 days. Outdated stock is withheld from confirmed availability until verified.
                </span>
              </div>
              <Button size="sm" onClick={() => setActiveTab("compliance")}>
                Verify Inventory Status
              </Button>
            </div>
          )}
          {/* 1. DASHBOARD */}
          {activeTab === "dashboard" && (
            <>
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
                {[
                  { label: "Total Batches", val: dash?.kpis?.total_batches ?? 0 },
                  { label: "Available Batches", val: dash?.kpis?.available_batches ?? 0 },
                  { label: "Low Stock", val: dash?.kpis?.low_stock_items ?? 0 },
                  { label: "Out of Stock", val: dash?.kpis?.out_of_stock_items ?? 0 },
                  { label: "Expiring Soon", val: dash?.kpis?.expiring_soon_items ?? 0 },
                  { label: "Pending Hospital Req", val: dash?.kpis?.pending_hospital_requests ?? 0 },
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
                    <CardTitle>Stock Units by Medicine Category</CardTitle>
                  </CardHeader>
                  <CardContent className="h-64">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={dash?.category_distribution || []}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#e2ecf3" />
                        <XAxis dataKey="category" tick={{ fontSize: 11 }} />
                        <YAxis tick={{ fontSize: 11 }} />
                        <Tooltip />
                        <Bar dataKey="units" name="Units" fill="#0D9488" radius={[4, 4, 0, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader className="flex flex-row items-center justify-between">
                    <div>
                      <CardTitle>Incoming Hospital Supply Queue</CardTitle>
                      <CardDescription>Requires human lot & expiry verification</CardDescription>
                    </div>
                    <Button size="sm" onClick={() => setActiveTab("hospital-requests")}>
                      Review Queue
                    </Button>
                  </CardHeader>
                  <CardContent className="space-y-3 text-xs">
                    {supplyRequests.slice(0, 4).map((sr) => (
                      <div key={sr.id} className="rounded-lg border bg-[#F4F8FA] p-3 flex justify-between items-center">
                        <div>
                          <div className="font-bold text-[#12344A]">
                            {sr.request_code} • {sr.medicine_name} ({sr.requested_quantity})
                          </div>
                          <div className="text-[#54697a]">{sr.requesting_hospital_name}</div>
                        </div>
                        <Badge variant={sr.status === "fulfilled" ? "success" : "warning"}>{sr.status}</Badge>
                      </div>
                    ))}
                  </CardContent>
                </Card>
              </div>
            </>
          )}

          {/* 2. MEDICINE INVENTORY */}
          {activeTab === "inventory" && (
            <Card>
              <CardHeader className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                <div>
                  <CardTitle>Medicine Inventory Ledger</CardTitle>
                  <CardDescription>Add, search, update stock, or remove expired/closed lots</CardDescription>
                </div>
                <Button onClick={() => setAddModalOpen(true)}>
                  <Plus className="h-4 w-4" />
                  Add Medicine Batch
                </Button>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
                  <div className="relative">
                    <Search className="absolute left-3 top-3 h-4 w-4 text-[#7c8f9e]" />
                    <Input
                      className="pl-9"
                      placeholder="Search medicine or batch lot..."
                      value={searchInv}
                      onChange={(e) => setSearchInv(e.target.value)}
                    />
                  </div>
                  <Select value={stockFilter} onChange={(e) => setStockFilter(e.target.value)}>
                    <option value="">All Stock Statuses</option>
                    <option value="available">Available</option>
                    <option value="low_stock">Low Stock</option>
                    <option value="out_of_stock">Out of Stock</option>
                  </Select>
                  <Select value={expiryFilter} onChange={(e) => setExpiryFilter(e.target.value)}>
                    <option value="">All Expiry States</option>
                    <option value="normal">Normal</option>
                    <option value="expiring_soon">Expiring Soon</option>
                    <option value="expired">Expired (Quarantined)</option>
                  </Select>
                </div>

                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead className="border-b bg-[#F4F8FA] text-[#12344A]">
                      <tr>
                        <th className="p-2.5">Medicine / Category</th>
                        <th className="p-2.5">Batch / Lot</th>
                        <th className="p-2.5">Quantity</th>
                        <th className="p-2.5">Expiry Date</th>
                        <th className="p-2.5">Status Badges</th>
                        <th className="p-2.5">Actions</th>
                      </tr>
                    </thead>
                    <tbody>
                      {filteredItems.map((item) => (
                        <tr key={item.id} className="border-b hover:bg-[#F4F8FA]/60">
                          <td className="p-2.5">
                            <div className="font-bold text-[#12344A]">{item.medicine_name}</div>
                            <div className="text-[11px] text-[#54697a]">{item.category} • {item.generic_name}</div>
                          </td>
                          <td className="p-2.5 font-mono font-semibold">{item.batch_lot_number}</td>
                          <td className="p-2.5 font-bold">
                            {item.quantity} {item.unit}
                          </td>
                          <td className="p-2.5">{item.expiry_date}</td>
                          <td className="p-2.5 space-x-1">
                            <Badge
                              variant={
                                item.stock_status === "available"
                                  ? "success"
                                  : item.stock_status === "low_stock"
                                  ? "warning"
                                  : "danger"
                              }
                            >
                              {item.stock_status.replace("_", " ")}
                            </Badge>
                            <Badge
                              variant={
                                item.expiry_status === "normal"
                                  ? "teal"
                                  : item.expiry_status === "expiring_soon"
                                  ? "warning"
                                  : "danger"
                              }
                            >
                              {item.expiry_status.replace("_", " ")}
                            </Badge>
                          </td>
                          <td className="p-2.5 flex items-center gap-2">
                            <Input
                              type="number"
                              className="h-8 w-20 text-xs"
                              placeholder={String(item.quantity)}
                              value={editQtyMap[item.id] ?? ""}
                              onChange={(e) => setEditQtyMap({ ...editQtyMap, [item.id]: e.target.value })}
                            />
                            <Button size="sm" variant="outline" onClick={() => handleUpdateQty(item)}>
                              Save
                            </Button>
                            <Button
                              size="sm"
                              variant="ghost"
                              aria-label="Delete batch"
                              onClick={() => setDeleteTarget(item)}
                            >
                              <Trash2 className="h-4 w-4 text-red-600" />
                            </Button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </CardContent>
            </Card>
          )}

          {/* 3. EXPIRY TRACKING */}
          {activeTab === "expiry" && (
            <div className="space-y-4">
              <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-xs text-red-900 flex items-center gap-2.5">
                <AlertTriangle className="h-5 w-5 shrink-0 text-red-600" />
                <span>
                  <strong>Safety Enforcement:</strong> Expired batches are quarantined automatically and are <strong>NEVER</strong> eligible for hospital supply transfer recommendations.
                </span>
              </div>
              <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
                {[
                  { key: "expired", title: "Expired (Quarantined)", variant: "danger" as const },
                  { key: "expiring_soon", title: "Expiring Within 30 Days", variant: "warning" as const },
                  { key: "normal", title: "Normal Shelf Life", variant: "teal" as const },
                ].map((group) => {
                  const groupItems = items.filter((i) => i.expiry_status === group.key);
                  return (
                    <Card key={group.key}>
                      <CardHeader>
                        <div className="flex items-center justify-between">
                          <CardTitle className="text-sm">{group.title}</CardTitle>
                          <Badge variant={group.variant}>{groupItems.length}</Badge>
                        </div>
                      </CardHeader>
                      <CardContent className="space-y-2 text-xs">
                        {groupItems.length === 0 ? (
                          <p className="text-[#54697a]">No items in this category.</p>
                        ) : (
                          groupItems.map((it) => (
                            <div key={it.id} className="rounded-lg border p-2.5 bg-[#F4F8FA]">
                              <div className="font-bold text-[#12344A]">{it.medicine_name}</div>
                              <div className="text-[#54697a]">
                                Lot {it.batch_lot_number} • Qty {it.quantity} • Exp {it.expiry_date}
                              </div>
                            </div>
                          ))
                        )}
                      </CardContent>
                    </Card>
                  );
                })}
              </div>
            </div>
          )}

          {/* 4. STOCK UPDATES */}
          {activeTab === "stock-updates" && (
            <Card>
              <CardHeader>
                <CardTitle>Stock Movement Audit Ledger</CardTitle>
                <CardDescription>Immutable log of restocks, adjustments, quarantines, and verified hospital transfers</CardDescription>
              </CardHeader>
              <CardContent className="space-y-2 text-xs">
                {movements.map((m) => (
                  <div key={m.id} className="flex flex-wrap justify-between items-center rounded-lg border p-3 bg-[#F4F8FA]">
                    <div>
                      <span className="font-bold text-[#12344A]">{m.medicine_name}</span> ({m.batch_lot_number})
                      <p className="text-[#54697a]">{m.notes}</p>
                    </div>
                    <div className="text-right">
                      <Badge variant={m.quantity_delta >= 0 ? "teal" : "warning"}>
                        {m.movement_type.replace("_", " ")}: {m.quantity_delta >= 0 ? `+${m.quantity_delta}` : m.quantity_delta} (After: {m.quantity_after})
                      </Badge>
                      <div className="mt-1 text-[10px] text-[#54697a]">{formatDateTime(m.created_at)}</div>
                    </div>
                  </div>
                ))}
              </CardContent>
            </Card>
          )}

          {/* 5. DEMAND MONITORING */}
          {activeTab === "demand" && dash?.medicine_demand_forecast && (
            <div className="space-y-4">
              <Card>
                <CardHeader>
                  <CardTitle>Medicine Demand Monitoring (Moving Average Baseline)</CardTitle>
                  <CardDescription>Historical synthetic dispensing demand & 7-day statistical projection</CardDescription>
                </CardHeader>
                <CardContent className="h-72">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart
                      data={[
                        ...(dash.medicine_demand_forecast.historical || []),
                        ...(dash.medicine_demand_forecast.forecast || []).map((f: any) => ({
                          date: f.date,
                          forecast_value: f.forecast_value,
                        })),
                      ]}
                    >
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2ecf3" />
                      <XAxis dataKey="date" tick={{ fontSize: 10 }} />
                      <YAxis tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Legend />
                      <Line type="monotone" dataKey="observed_value" name="Observed Units" stroke="#12344A" strokeWidth={2} />
                      <Line type="monotone" dataKey="moving_avg_7d" name="7-Day Moving Avg" stroke="#0D9488" strokeWidth={2} />
                      <Line type="monotone" dataKey="forecast_value" name="Forecast Baseline" stroke="#ea580c" strokeDasharray="4 4" />
                    </LineChart>
                  </ResponsiveContainer>
                </CardContent>
              </Card>
              {dash.medicine_demand_forecast.explanation && (
                <MediGridInsightCard
                  title="Medicine Demand Forecast Explanation"
                  capability="Demand-Supply Prediction"
                  whatDetected={dash.medicine_demand_forecast.explanation.what_detected}
                  whyGenerated={dash.medicine_demand_forecast.explanation.why_generated}
                  dataFreshness={dash.medicine_demand_forecast.explanation.data_freshness}
                  confidenceOrUncertainty={dash.medicine_demand_forecast.explanation.confidence_or_uncertainty}
                  suggestedHumanAction={dash.medicine_demand_forecast.explanation.suggested_human_action}
                />
              )}
            </div>
          )}

          {/* 6. HOSPITAL REQUESTS (Workflow C) */}
          {activeTab === "hospital-requests" && (
            <Card>
              <CardHeader>
                <CardTitle>Hospital Supply Requests — Human Verification Gate</CardTitle>
                <CardDescription>
                  No medicine transfer is executed automatically. Pharmacist must verify valid non-expired batch suitability before approval.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                {supplyRequests.map((req) => {
                  const eligibleBatches = items.filter(
                    (i) =>
                      i.expiry_status !== "expired" &&
                      i.quantity > 0 &&
                      i.medicine_name.toLowerCase().includes(req.medicine_name.toLowerCase())
                  );
                  const finalized = req.status === "fulfilled" || req.status === "rejected";
                  return (
                    <div key={req.id} className="rounded-xl border border-[#dce6ee] bg-[#F4F8FA] p-4 space-y-3">
                      <div className="flex flex-wrap justify-between items-center gap-2">
                        <div>
                          <span className="font-mono text-xs font-bold text-[#075E63]">{req.request_code}</span>
                          <h4 className="font-bold text-[#12344A]">
                            {req.requesting_hospital_name} requests {req.requested_quantity} units of{" "}
                            {req.medicine_name}
                          </h4>
                          <p className="text-xs text-[#54697a]">
                            Severity: <strong>{req.shortage_severity}</strong> • {req.hospital_notes || "No extra notes"}
                          </p>
                        </div>
                        <Badge variant={req.status === "fulfilled" ? "success" : req.status === "rejected" ? "danger" : "warning"}>
                          {req.status.toUpperCase()}
                        </Badge>
                      </div>

                      {!finalized ? (
                        <div className="rounded-lg bg-white p-3.5 border space-y-3 text-xs">
                          <div className="grid grid-cols-1 gap-2 sm:grid-cols-3">
                            <div>
                              <label className="mb-1 block font-semibold">Valid Non-Expired Batch</label>
                              <Select
                                value={lotMap[req.id] || eligibleBatches[0]?.batch_lot_number || ""}
                                onChange={(e) => setLotMap({ ...lotMap, [req.id]: e.target.value })}
                              >
                                {eligibleBatches.length === 0 ? (
                                  <option value="">No eligible non-expired batch</option>
                                ) : (
                                  eligibleBatches.map((b) => (
                                    <option key={b.id} value={b.batch_lot_number}>
                                      {b.batch_lot_number} (Qty {b.quantity}, Exp {b.expiry_date})
                                    </option>
                                  ))
                                )}
                              </Select>
                            </div>
                            <div>
                              <label className="mb-1 block font-semibold">Approved Qty</label>
                              <Input
                                type="number"
                                min={1}
                                value={approveQtyMap[req.id] ?? String(req.requested_quantity)}
                                onChange={(e) => setApproveQtyMap({ ...approveQtyMap, [req.id]: e.target.value })}
                              />
                            </div>
                            <div>
                              <label className="mb-1 block font-semibold">Pharmacist Notes</label>
                              <Input
                                placeholder="Verification & cold-chain notes..."
                                value={dispNotesMap[req.id] || ""}
                                onChange={(e) => setDispNotesMap({ ...dispNotesMap, [req.id]: e.target.value })}
                              />
                            </div>
                          </div>

                          <label className="flex items-center gap-2 font-semibold text-[#075E63] cursor-pointer">
                            <input
                              type="checkbox"
                              checked={Boolean(humanCheckMap[req.id])}
                              onChange={(e) => setHumanCheckMap({ ...humanCheckMap, [req.id]: e.target.checked })}
                            />
                            I confirm physical lot, expiry date, storage integrity, and quantity match before approving transfer.
                          </label>

                          <div className="flex flex-wrap gap-2">
                            <Button size="sm" variant="outline" onClick={() => handleReviewSupply(req, "under_review")}>
                              Mark Under Review
                            </Button>
                            <Button size="sm" onClick={() => handleReviewSupply(req, "fulfilled")}>
                              <ShieldCheck className="h-4 w-4" />
                              Verify & Fulfill Transfer
                            </Button>
                            <Button size="sm" variant="danger" onClick={() => handleReviewSupply(req, "rejected")}>
                              Reject
                            </Button>
                          </div>
                        </div>
                      ) : (
                        <div className="text-xs text-[#075E63] font-medium">
                          Completed ({req.status}) {req.verified_batch_lot ? `• Verified Lot: ${req.verified_batch_lot}` : ""}
                        </div>
                      )}
                    </div>
                  );
                })}
              </CardContent>
            </Card>
          )}

          {/* 7. SUPPLY COORDINATION (MediGrid Supply Gap Engine) */}
          {activeTab === "supply-coordination" && supplyGaps && (
            <div className="space-y-4">
              <div className="rounded-xl bg-[#12344A] p-4 text-white text-xs">
                <strong>MediGrid Supply Coordination:</strong> Analysed open hospital shortages across dispensaries.{" "}
                <strong>{supplyGaps.expired_batches_strictly_excluded}</strong> expired batch(es) strictly excluded from recommendations.
              </div>
              {(supplyGaps.recommendations || []).map((rec: any, i: number) => (
                <div key={i} className="space-y-2">
                  <MediGridInsightCard
                    title={`${rec.hospital_name} — ${rec.medicine_name} (${rec.request_code})`}
                    capability={rec.capability}
                    severity={rec.severity}
                    whatDetected={rec.what_detected}
                    whyGenerated={rec.why_generated}
                    dataFreshness={rec.data_freshness}
                    confidenceOrUncertainty={rec.confidence_or_uncertainty}
                    suggestedHumanAction={rec.suggested_human_action}
                    recordsAnalysed={rec.records_analysed}
                  />
                </div>
              ))}
            </div>
          )}

          {/* 8. ANALYTICS */}
          {activeTab === "analytics" && (
            <Card>
              <CardHeader>
                <CardTitle>Dispensary Inventory Health Summary</CardTitle>
              </CardHeader>
              <CardContent className="grid grid-cols-1 gap-4 sm:grid-cols-3 text-xs">
                <div className="rounded-xl border p-4 bg-[#E7F5EE]">
                  <div className="font-bold text-[#075E63]">Total Stocked Units</div>
                  <div className="mt-1 text-2xl font-extrabold text-[#12344A]">{dash?.kpis?.total_units ?? 0}</div>
                </div>
                <div className="rounded-xl border p-4 bg-[#E8F2F8]">
                  <div className="font-bold text-[#12344A]">Stock Movement Events</div>
                  <div className="mt-1 text-2xl font-extrabold text-[#12344A]">{movements.length}</div>
                </div>
                <div className="rounded-xl border p-4 bg-amber-50">
                  <div className="font-bold text-amber-800">Quarantined Expired Lots</div>
                  <div className="mt-1 text-2xl font-extrabold text-amber-900">
                    {dash?.kpis?.expired_quarantined_items ?? 0}
                  </div>
                </div>
              </CardContent>
            </Card>
          )}

          {/* 8.5 COMPLIANCE & ACCOUNTABILITY */}
          {activeTab === "compliance" && (
            <FacilityCompliancePanel onVerified={loadAll} />
          )}

          {/* 9. SETTINGS */}
          {activeTab === "settings" && (
            <Card className="max-w-2xl">
              <CardHeader>
                <CardTitle>Dispensary Settings</CardTitle>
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
                    </Select>
                  </div>
                  <Button type="submit">Save Dispensary Settings</Button>
                </form>
              </CardContent>
            </Card>
          )}
        </div>
      )}

      {/* Add Medicine Modal */}
      <Modal
        open={addModalOpen}
        onClose={() => setAddModalOpen(false)}
        title="Add New Medicine Batch"
        description="Automatically classifies stock & expiry status upon save."
      >
        <form onSubmit={handleAddMedicine} className="space-y-3">
          <Input
            required
            placeholder="Medicine Name (e.g. Amoxicillin 500mg)"
            value={newMed.medicine_name}
            onChange={(e) => setNewMed({ ...newMed, medicine_name: e.target.value })}
          />
          <div className="grid grid-cols-2 gap-2">
            <Input
              required
              placeholder="Generic Name"
              value={newMed.generic_name}
              onChange={(e) => setNewMed({ ...newMed, generic_name: e.target.value })}
            />
            <Input
              required
              placeholder="Category"
              value={newMed.category}
              onChange={(e) => setNewMed({ ...newMed, category: e.target.value })}
            />
          </div>
          <div className="grid grid-cols-3 gap-2">
            <Input
              required
              placeholder="Batch/Lot #"
              value={newMed.batch_lot_number}
              onChange={(e) => setNewMed({ ...newMed, batch_lot_number: e.target.value })}
            />
            <Input
              required
              type="number"
              min={0}
              placeholder="Quantity"
              value={newMed.quantity}
              onChange={(e) => setNewMed({ ...newMed, quantity: e.target.value })}
            />
            <Input
              required
              placeholder="Unit (strips)"
              value={newMed.unit}
              onChange={(e) => setNewMed({ ...newMed, unit: e.target.value })}
            />
          </div>
          <div className="grid grid-cols-2 gap-2">
            <div>
              <label className="mb-1 block text-xs font-semibold">Reorder Threshold</label>
              <Input
                required
                type="number"
                value={newMed.reorder_threshold}
                onChange={(e) => setNewMed({ ...newMed, reorder_threshold: e.target.value })}
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold">Expiry Date</label>
              <Input
                required
                type="date"
                value={newMed.expiry_date}
                onChange={(e) => setNewMed({ ...newMed, expiry_date: e.target.value })}
              />
            </div>
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => setAddModalOpen(false)}>
              Cancel
            </Button>
            <Button type="submit">Add Batch</Button>
          </div>
        </form>
      </Modal>

      {/* Delete Confirmation Dialog */}
      <ConfirmDialog
        open={Boolean(deleteTarget)}
        title="Delete Inventory Batch?"
        message={`Are you sure you want to delete ${deleteTarget?.medicine_name} (${deleteTarget?.batch_lot_number})? This action removes the batch record from PostgreSQL.`}
        confirmLabel="Delete Batch"
        variant="danger"
        onCancel={() => setDeleteTarget(null)}
        onConfirm={handleConfirmDelete}
      />
    </PortalShell>
  );
};
