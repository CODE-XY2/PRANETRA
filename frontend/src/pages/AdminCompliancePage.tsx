import React, { useCallback, useEffect, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  ClipboardCheck,
  RefreshCw,
  Scale,
  Settings,
  ShieldAlert,
} from "lucide-react";
import { FreshnessBadge } from "@/components/FreshnessBadge";
import { PortalShell, type SidebarNavItem } from "@/components/PortalShell";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { ConfirmDialog } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { DashboardSkeleton } from "@/components/ui/skeleton";
import { useLanguage } from "@/context/LanguageContext";
import { useToast } from "@/context/ToastContext";
import { api } from "@/lib/api";
import { formatCurrencyINR, formatDateTime } from "@/lib/utils";

export const AdminCompliancePage: React.FC = () => {
  const { showToast } = useToast();
  const { t } = useLanguage();
  const [activeTab, setActiveTab] = useState("overview");
  const [loading, setLoading] = useState(true);
  const [runningCheck, setRunningCheck] = useState(false);
  const [data, setData] = useState<any>(null);

  const [decisionNotes, setDecisionNotes] = useState<Record<string, string>>({});
  const [confirmDecision, setConfirmDecision] = useState<{
    penalty: any;
    status: "approved" | "waived" | "dismissed";
  } | null>(null);

  const [policyForms, setPolicyForms] = useState<Record<string, any>>({});

  const loadOverview = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.get<any>("/api/compliance/admin-overview");
      setData(res);
      const map: Record<string, any> = {};
      for (const p of res.policies || []) {
        map[p.facility_type] = { ...p };
      }
      setPolicyForms(map);
    } catch (err: any) {
      showToast("Failed to load compliance overview", err.message, "error");
    } finally {
      setLoading(false);
    }
  }, [showToast]);

  useEffect(() => {
    loadOverview();
  }, [loadOverview]);

  const handleRunCheckNow = async () => {
    setRunningCheck(true);
    try {
      const res = await api.post<any>("/api/compliance/run-check", {});
      showToast(
        "Compliance Check Executed",
        `Checked ${res.facilities_checked} facilities (${res.notifications_sent} new notification(s))`,
        "success"
      );
      await loadOverview();
    } catch (err: any) {
      showToast("Check failed", err.message, "error");
    } finally {
      setRunningCheck(false);
    }
  };

  const handleConfirmPenaltyDecision = async () => {
    if (!confirmDecision) return;
    const { penalty, status } = confirmDecision;
    const note =
      decisionNotes[penalty.id]?.trim() ||
      `Administrative decision '${status}' recorded by compliance administrator.`;
    try {
      const res = await api.patch<any>(`/api/compliance/penalties/${penalty.id}/decide`, {
        status,
        admin_decision_note: note,
      });
      showToast("Penalty Decision Saved", res.message, "success");
      setConfirmDecision(null);
      await loadOverview();
    } catch (err: any) {
      showToast("Decision error", err.message, "error");
    }
  };

  const handleSavePolicy = async (facilityType: string) => {
    const form = policyForms[facilityType];
    if (!form) return;
    try {
      const res = await api.put<any>(`/api/compliance/policies/${facilityType}`, {
        verification_threshold_hours: Number(form.verification_threshold_hours),
        second_warning_grace_hours: Number(form.second_warning_grace_hours),
        final_warning_grace_hours: Number(form.final_warning_grace_hours),
        proposed_penalty_amount_inr: Number(form.proposed_penalty_amount_inr),
        auto_notifications_enabled: Boolean(form.auto_notifications_enabled),
      });
      showToast("Policy Updated", res.message, "success");
      await loadOverview();
    } catch (err: any) {
      showToast("Policy update error", err.message, "error");
    }
  };

  const navItems: SidebarNavItem[] = [
    { id: "overview", label: "Compliance Overview", icon: ClipboardCheck },
    {
      id: "penalties",
      label: "Penalty Approvals",
      icon: Scale,
      badge: (data?.penalties || []).filter(
        (p: any) => p.status === "pending_approval" || p.status === "disputed"
      ).length,
    },
    { id: "warnings", label: "Warning & Disputes", icon: AlertTriangle },
    { id: "policies", label: "Escalation Policies", icon: Settings },
  ];

  return (
    <PortalShell
      portalTitle={t("adminPortalTitle")}
      facilityBadge="48h Hospital / 30d Dispensary Accountability"
      items={navItems}
      activeTab={activeTab}
      onTabChange={setActiveTab}
    >
      {loading ? (
        <DashboardSkeleton />
      ) : (
        <div className="space-y-6">
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#cde0ec] bg-white p-4">
            <div className="text-xs text-[#203342]">
              <strong className="text-[#12344A]">Simulated Administrative Governance:</strong> Penalties require explicit administrator approval, support facility disputes, and never execute real financial deductions.
            </div>
            <Button onClick={handleRunCheckNow} disabled={runningCheck}>
              <RefreshCw className={`h-4 w-4 ${runningCheck ? "animate-spin" : ""}`} />
              {runningCheck ? "Evaluating..." : "Run Scheduled Check Now"}
            </Button>
          </div>

          {activeTab === "overview" && (
            <>
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
                {[
                  { label: "Overdue Hospitals (>48h)", val: data?.overdue_hospitals?.length ?? 0 },
                  { label: "Overdue Dispensaries (>30d)", val: data?.overdue_dispensaries?.length ?? 0 },
                  {
                    label: "Active Warning Cases",
                    val: (data?.cases || []).filter((c: any) => c.escalation_stage !== "resolved").length,
                  },
                  {
                    label: "Pending / Disputed Penalties",
                    val: (data?.penalties || []).filter(
                      (p: any) => p.status === "pending_approval" || p.status === "disputed"
                    ).length,
                  },
                ].map((k) => (
                  <Card key={k.label}>
                    <CardContent className="p-4">
                      <div className="text-xs font-medium text-[#54697a]">{k.label}</div>
                      <div className="mt-1 text-2xl font-extrabold text-[#12344A]">{k.val}</div>
                    </CardContent>
                  </Card>
                ))}
              </div>

              <Card>
                <CardHeader>
                  <CardTitle>All Registered Facilities Compliance & Freshness</CardTitle>
                  <CardDescription>Live UTC timestamps across Hospitals (48h) and Dispensaries (30d)</CardDescription>
                </CardHeader>
                <CardContent>
                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-xs">
                      <thead className="border-b bg-[#F4F8FA] text-[#12344A]">
                        <tr>
                          <th className="p-2.5">Facility</th>
                          <th className="p-2.5">Type</th>
                          <th className="p-2.5">Freshness Indicator</th>
                          <th className="p-2.5">Elapsed / Limit</th>
                          <th className="p-2.5">Last Verified</th>
                        </tr>
                      </thead>
                      <tbody>
                        {(data?.facility_statuses || []).map((f: any) => (
                          <tr key={f.facility_id} className="border-b">
                            <td className="p-2.5 font-bold text-[#12344A]">
                              {f.name} <span className="font-mono text-[11px] text-[#54697a]">({f.code})</span>
                            </td>
                            <td className="p-2.5 uppercase font-semibold">{f.facility_type}</td>
                            <td className="p-2.5">
                              <FreshnessBadge freshness={f.freshness} />
                            </td>
                            <td className="p-2.5">
                              {f.freshness?.elapsed_hours ?? "—"}h / {f.freshness?.threshold_hours}h
                            </td>
                            <td className="p-2.5 text-[#54697a]">
                              {f.freshness?.last_verified_at ? formatDateTime(f.freshness.last_verified_at) : "Never"}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </CardContent>
              </Card>
            </>
          )}

          {activeTab === "penalties" && (
            <Card>
              <CardHeader>
                <CardTitle>Proposed & Historical Simulated Administrative Penalties</CardTitle>
                <CardDescription>
                  Review facility disputes and approve, waive, or dismiss simulated penalty records.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4 text-xs">
                {(data?.penalties || []).length === 0 ? (
                  <div className="flex items-center gap-2 rounded-lg bg-[#E7F5EE] p-4 text-emerald-900">
                    <CheckCircle2 className="h-4 w-4" />
                    <span>No simulated penalties proposed yet.</span>
                  </div>
                ) : (
                  data.penalties.map((p: any) => (
                    <div key={p.id} className="rounded-xl border bg-[#F4F8FA] p-4 space-y-3">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div>
                          <span className="font-mono font-bold text-[#075E63]">{p.penalty_code}</span> •{" "}
                          <strong className="text-sm text-[#12344A]">{p.facility_name}</strong>
                        </div>
                        <div className="flex items-center gap-2">
                          <Badge variant="outline">Simulated: {formatCurrencyINR(p.proposed_amount_inr)}</Badge>
                          <Badge
                            variant={
                              p.status === "approved"
                                ? "danger"
                                : p.status === "waived" || p.status === "dismissed"
                                ? "teal"
                                : "warning"
                            }
                          >
                            {p.status.replace(/_/g, " ").toUpperCase()}
                          </Badge>
                        </div>
                      </div>
                      <p>{p.reason}</p>
                      {p.facility_dispute_note && (
                        <div className="rounded-lg bg-amber-50 border border-amber-200 p-2.5">
                          <strong>Facility Dispute:</strong> {p.facility_dispute_note}
                        </div>
                      )}
                      {p.admin_decision_note && (
                        <div className="rounded-lg bg-white border p-2.5">
                          <strong>Admin Decision ({formatDateTime(p.decided_at)}):</strong> {p.admin_decision_note}
                        </div>
                      )}
                      {(p.status === "pending_approval" || p.status === "disputed") && (
                        <div className="flex flex-col gap-2 sm:flex-row">
                          <Input
                            placeholder="Administrator decision note (required)..."
                            value={decisionNotes[p.id] || ""}
                            onChange={(e) => setDecisionNotes({ ...decisionNotes, [p.id]: e.target.value })}
                          />
                          <div className="flex gap-2 shrink-0">
                            <Button
                              size="sm"
                              variant="danger"
                              onClick={() => setConfirmDecision({ penalty: p, status: "approved" })}
                            >
                              Approve Penalty
                            </Button>
                            <Button
                              size="sm"
                              onClick={() => setConfirmDecision({ penalty: p, status: "waived" })}
                            >
                              Waive
                            </Button>
                            <Button
                              size="sm"
                              variant="outline"
                              onClick={() => setConfirmDecision({ penalty: p, status: "dismissed" })}
                            >
                              Dismiss
                            </Button>
                          </div>
                        </div>
                      )}
                    </div>
                  ))
                )}
              </CardContent>
            </Card>
          )}

          {activeTab === "warnings" && (
            <Card>
              <CardHeader>
                <CardTitle>Warning History, Escalations & Facility Explanations</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 text-xs">
                {(data?.cases || []).length === 0 ? (
                  <p className="text-[#54697a]">No compliance cases recorded.</p>
                ) : (
                  data.cases.map((c: any) => (
                    <div key={c.id} className="rounded-xl border bg-[#F4F8FA] p-4 space-y-1.5">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="font-bold text-[#12344A]">
                          {c.case_code} • {c.facility_name} ({c.facility_type})
                        </span>
                        <Badge variant={c.escalation_stage === "resolved" ? "success" : "warning"}>
                          {c.escalation_stage.replace(/_/g, " ").toUpperCase()} ({c.overdue_hours}h)
                        </Badge>
                      </div>
                      <p className="text-[#54697a]">
                        Last notified stage: {c.last_notified_stage || "None"} • {formatDateTime(c.last_notified_at)}
                      </p>
                      {c.facility_explanation && (
                        <div className="rounded bg-white border p-2.5">
                          <strong>Facility Explanation:</strong> {c.facility_explanation}
                        </div>
                      )}
                    </div>
                  ))
                )}
              </CardContent>
            </Card>
          )}

          {activeTab === "policies" && (
            <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
              {["hospital", "dispensary"].map((ft) => {
                const form = policyForms[ft];
                if (!form) return null;
                return (
                  <Card key={ft}>
                    <CardHeader>
                      <CardTitle className="capitalize">{ft} Verification Policy</CardTitle>
                      <CardDescription>
                        Configure freshness limits, escalation grace periods, and simulated penalty amounts.
                      </CardDescription>
                    </CardHeader>
                    <CardContent className="space-y-3 text-xs">
                      <div className="grid grid-cols-2 gap-3">
                        <div>
                          <label className="mb-1 block font-semibold">Required Verification (hours)</label>
                          <Input
                            type="number"
                            value={form.verification_threshold_hours}
                            onChange={(e) =>
                              setPolicyForms({
                                ...policyForms,
                                [ft]: { ...form, verification_threshold_hours: e.target.value },
                              })
                            }
                          />
                        </div>
                        <div>
                          <label className="mb-1 block font-semibold">Proposed Penalty (INR, Simulated)</label>
                          <Input
                            type="number"
                            value={form.proposed_penalty_amount_inr}
                            onChange={(e) =>
                              setPolicyForms({
                                ...policyForms,
                                [ft]: { ...form, proposed_penalty_amount_inr: e.target.value },
                              })
                            }
                          />
                        </div>
                        <div>
                          <label className="mb-1 block font-semibold">2nd Warning Grace (hours)</label>
                          <Input
                            type="number"
                            value={form.second_warning_grace_hours}
                            onChange={(e) =>
                              setPolicyForms({
                                ...policyForms,
                                [ft]: { ...form, second_warning_grace_hours: e.target.value },
                              })
                            }
                          />
                        </div>
                        <div>
                          <label className="mb-1 block font-semibold">Final Warning Grace (hours)</label>
                          <Input
                            type="number"
                            value={form.final_warning_grace_hours}
                            onChange={(e) =>
                              setPolicyForms({
                                ...policyForms,
                                [ft]: { ...form, final_warning_grace_hours: e.target.value },
                              })
                            }
                          />
                        </div>
                      </div>
                      <label className="flex items-center gap-2 font-medium">
                        <input
                          type="checkbox"
                          checked={Boolean(form.auto_notifications_enabled)}
                          onChange={(e) =>
                            setPolicyForms({
                              ...policyForms,
                              [ft]: { ...form, auto_notifications_enabled: e.target.checked },
                            })
                          }
                        />
                        Enable automated compliance reminders
                      </label>
                      <Button onClick={() => handleSavePolicy(ft)}>Save {ft} Policy</Button>
                    </CardContent>
                  </Card>
                );
              })}
            </div>
          )}
        </div>
      )}

      <ConfirmDialog
        open={Boolean(confirmDecision)}
        title={`Confirm Penalty Decision (${confirmDecision?.status?.toUpperCase()})`}
        message={`Record administrative decision '${confirmDecision?.status}' for ${confirmDecision?.penalty?.penalty_code} (${confirmDecision?.penalty?.facility_name})? This logs a simulated governance decision and audit trail entry without charging real funds.`}
        confirmLabel="Confirm Decision"
        variant={confirmDecision?.status === "approved" ? "danger" : "default"}
        onCancel={() => setConfirmDecision(null)}
        onConfirm={handleConfirmPenaltyDecision}
      />
    </PortalShell>
  );
};
