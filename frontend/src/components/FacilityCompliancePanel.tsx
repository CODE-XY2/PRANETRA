import React, { useCallback, useEffect, useState } from "react";
import { AlertTriangle, CheckCircle2, Clock, ShieldCheck } from "lucide-react";
import { FreshnessBadge } from "@/components/FreshnessBadge";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { ConfirmDialog } from "@/components/ui/dialog";
import { Textarea } from "@/components/ui/input";
import { useToast } from "@/context/ToastContext";
import { api } from "@/lib/api";
import { formatCurrencyINR, formatDateTime } from "@/lib/utils";

export const FacilityCompliancePanel: React.FC<{ onVerified?: () => Promise<void> | void }> = ({
  onVerified,
}) => {
  const { showToast } = useToast();
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [confirmVerifyOpen, setConfirmVerifyOpen] = useState(false);
  const [explainMap, setExplainMap] = useState<Record<string, string>>({});
  const [disputeMap, setDisputeMap] = useState<Record<string, string>>({});

  const loadCompliance = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.get<any>("/api/compliance/my-facility");
      setData(res);
    } catch (err: any) {
      showToast("Compliance fetch error", err.message, "error");
    } finally {
      setLoading(false);
    }
  }, [showToast]);

  useEffect(() => {
    loadCompliance();
  }, [loadCompliance]);

  const handleConfirmVerify = async () => {
    try {
      const res = await api.post<any>("/api/compliance/verify-my-facility");
      showToast("Verification Confirmed", res.message, "success");
      setConfirmVerifyOpen(false);
      await loadCompliance();
      await onVerified?.();
    } catch (err: any) {
      showToast("Verification failed", err.message, "error");
    }
  };

  const handleSubmitExplanation = async (caseId: string) => {
    const text = explainMap[caseId];
    if (!text || text.trim().length < 5) {
      showToast("Enter explanation", "Please enter at least 5 characters.", "error");
      return;
    }
    try {
      const res = await api.post<any>(`/api/compliance/cases/${caseId}/explain`, {
        explanation: text,
      });
      showToast("Explanation Submitted", res.message, "success");
      await loadCompliance();
    } catch (err: any) {
      showToast("Failed", err.message, "error");
    }
  };

  const handleSubmitDispute = async (penaltyId: string) => {
    const text = disputeMap[penaltyId];
    if (!text || text.trim().length < 5) {
      showToast("Enter dispute reason", "Please enter at least 5 characters.", "error");
      return;
    }
    try {
      const res = await api.post<any>(`/api/compliance/penalties/${penaltyId}/dispute`, {
        dispute_note: text,
      });
      showToast("Dispute Recorded", res.message, "success");
      await loadCompliance();
    } catch (err: any) {
      showToast("Failed", err.message, "error");
    }
  };

  if (loading || !data) {
    return <Card><CardContent className="p-6 text-xs text-[#54697a]">Loading compliance status...</CardContent></Card>;
  }

  const fr = data.freshness;
  const thresholdDesc =
    data.facility?.facility_type === "hospital"
      ? `Every ${data.policy.verification_threshold_hours} hours (Bed Availability)`
      : `Every ${Math.round(data.policy.verification_threshold_hours / 24)} days (Medicine Inventory)`;

  return (
    <div className="space-y-6">
      <Card className={fr?.is_overdue ? "border-amber-300 bg-amber-50/40" : "border-emerald-200"}>
        <CardHeader className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <div className="flex items-center gap-2">
              <CardTitle>Facility Freshness & Accountability Status</CardTitle>
              <FreshnessBadge freshness={fr} />
            </div>
            <CardDescription className="mt-1">
              Required verification cadence: <strong>{thresholdDesc}</strong> • Viewing dashboards never resets your freshness timer.
            </CardDescription>
          </div>
          <Button onClick={() => setConfirmVerifyOpen(true)}>
            <ShieldCheck className="h-4 w-4" />
            Confirm Verified Data Update
          </Button>
        </CardHeader>
        <CardContent className="grid grid-cols-1 gap-3 sm:grid-cols-3 text-xs">
          <div className="rounded-lg bg-white p-3 border">
            <div className="text-[#54697a]">Last Verified Timestamp (UTC)</div>
            <div className="mt-1 font-bold text-[#12344A] flex items-center gap-1.5">
              <Clock className="h-3.5 w-3.5 text-[#0D9488]" />
              {fr?.last_verified_at ? formatDateTime(fr.last_verified_at) : "Never verified"}
            </div>
          </div>
          <div className="rounded-lg bg-white p-3 border">
            <div className="text-[#54697a]">Elapsed Since Verification</div>
            <div className="mt-1 font-bold text-[#12344A]">
              {fr?.elapsed_hours !== null && fr?.elapsed_hours !== undefined
                ? `${fr.elapsed_hours} hours`
                : "Unknown"}
            </div>
          </div>
          <div className="rounded-lg bg-white p-3 border">
            <div className="text-[#54697a]">Patient-Facing Availability</div>
            <div className="mt-1 font-bold text-[#12344A]">
              {fr?.is_overdue ? "Flagged as Potentially Outdated" : "Confirmed Active & Fresh"}
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Warning & Escalation History */}
      <Card>
        <CardHeader>
          <CardTitle>Compliance Warnings & Escalation History</CardTitle>
          <CardDescription>
            Submit an operational explanation if verification was delayed. Warnings resolve automatically once data is verified.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          {(data.cases || []).length === 0 ? (
            <div className="flex items-center gap-2 text-xs text-emerald-800 bg-[#E7F5EE] p-3 rounded-lg">
              <CheckCircle2 className="h-4 w-4" />
              <span>No overdue compliance warnings recorded for this facility.</span>
            </div>
          ) : (
            data.cases.map((c: any) => (
              <div key={c.id} className="rounded-xl border bg-[#F4F8FA] p-4 space-y-2.5 text-xs">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-mono font-bold text-[#075E63]">{c.case_code}</span>
                  <Badge variant={c.escalation_stage === "resolved" ? "success" : "warning"}>
                    {c.escalation_stage.replace(/_/g, " ").toUpperCase()} ({c.overdue_hours}h overdue)
                  </Badge>
                </div>
                {c.facility_explanation && (
                  <div className="rounded-lg bg-white border p-2.5">
                    <strong>Submitted Explanation:</strong> {c.facility_explanation}
                  </div>
                )}
                {c.escalation_stage !== "resolved" && (
                  <div className="space-y-2 pt-1">
                    <Textarea
                      placeholder="Provide an operational explanation for the administrator..."
                      value={explainMap[c.id] || ""}
                      onChange={(e) => setExplainMap({ ...explainMap, [c.id]: e.target.value })}
                    />
                    <Button size="sm" variant="outline" onClick={() => handleSubmitExplanation(c.id)}>
                      Submit Explanation
                    </Button>
                  </div>
                )}
              </div>
            ))
          )}
        </CardContent>
      </Card>

      {/* Simulated Administrative Penalties */}
      <Card>
        <CardHeader>
          <CardTitle>Proposed Administrative Penalties (Simulated Prototype Records)</CardTitle>
          <CardDescription>
            Penalties are never charged automatically and always require administrator approval. Facilities may submit a dispute below.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-3 text-xs">
          {(data.penalties || []).length === 0 ? (
            <p className="text-[#54697a]">No penalty proposals on record.</p>
          ) : (
            data.penalties.map((p: any) => (
              <div key={p.id} className="rounded-xl border border-red-200 bg-red-50/30 p-4 space-y-2">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-bold text-[#12344A]">
                    {p.penalty_code} • Proposed Simulated Amount: {formatCurrencyINR(p.proposed_amount_inr)}
                  </span>
                  <Badge variant={p.status === "waived" || p.status === "dismissed" ? "teal" : "danger"}>
                    {p.status.replace(/_/g, " ").toUpperCase()}
                  </Badge>
                </div>
                <p>{p.reason}</p>
                {p.facility_dispute_note && (
                  <p className="bg-white border rounded p-2">
                    <strong>Facility Dispute:</strong> {p.facility_dispute_note}
                  </p>
                )}
                {p.admin_decision_note && (
                  <p className="bg-[#E8F2F8] border rounded p-2">
                    <strong>Admin Decision:</strong> {p.admin_decision_note}
                  </p>
                )}
                {(p.status === "pending_approval" || p.status === "disputed") && (
                  <div className="space-y-2 pt-1">
                    <Textarea
                      placeholder="Explain why this penalty should be waived or reviewed..."
                      value={disputeMap[p.id] || ""}
                      onChange={(e) => setDisputeMap({ ...disputeMap, [p.id]: e.target.value })}
                    />
                    <Button size="sm" variant="outline" onClick={() => handleSubmitDispute(p.id)}>
                      <AlertTriangle className="h-3.5 w-3.5 mr-1 text-amber-600" />
                      Submit Dispute for Admin Review
                    </Button>
                  </div>
                )}
              </div>
            ))
          )}
        </CardContent>
      </Card>

      <ConfirmDialog
        open={confirmVerifyOpen}
        title="Confirm Verified Facility Availability?"
        message="Confirm that you have reviewed and verified current bed/inventory figures. This records a new UTC verification timestamp and clears active freshness reminders."
        confirmLabel="Confirm Verified"
        onCancel={() => setConfirmVerifyOpen(false)}
        onConfirm={handleConfirmVerify}
      />
    </div>
  );
};
