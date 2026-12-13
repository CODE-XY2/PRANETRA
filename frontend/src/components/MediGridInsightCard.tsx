import React from "react";
import { BrainCircuit, Clock, ShieldCheck, UserCheck } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

interface MediGridInsightProps {
  title: string;
  capability: string;
  severity?: string;
  whatDetected: string;
  whyGenerated: string;
  dataFreshness: string;
  confidenceOrUncertainty: string;
  suggestedHumanAction: string;
  recordsAnalysed?: Record<string, unknown>;
}

export const MediGridInsightCard: React.FC<MediGridInsightProps> = ({
  title,
  capability,
  severity = "info",
  whatDetected,
  whyGenerated,
  dataFreshness,
  confidenceOrUncertainty,
  suggestedHumanAction,
  recordsAnalysed,
}) => {
  const badgeVariant =
    severity === "high" ? "danger" : severity === "warning" ? "warning" : "teal";

  return (
    <Card className="border-l-4 border-l-[#0D9488]">
      <CardHeader className="pb-2">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <BrainCircuit className="h-4 w-4 text-[#075E63]" />
            <span className="text-xs font-bold uppercase tracking-wider text-[#075E63]">
              {capability}
            </span>
          </div>
          <Badge variant={badgeVariant}>{severity.toUpperCase()}</Badge>
        </div>
        <CardTitle className="text-base">{title}</CardTitle>
      </CardHeader>
      <CardContent className="space-y-2.5 text-xs text-[#203342]">
        <p className="leading-relaxed font-medium text-[#12344A]">{whatDetected}</p>
        <div className="grid grid-cols-1 gap-2 rounded-lg bg-[#F4F8FA] p-3 md:grid-cols-2">
          <div>
            <span className="font-semibold text-[#075E63]">Why generated: </span>
            <span>{whyGenerated}</span>
          </div>
          <div className="flex items-start gap-1.5">
            <Clock className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#0D9488]" />
            <span>
              <strong className="text-[#075E63]">Freshness: </strong>
              {dataFreshness}
            </span>
          </div>
          <div className="flex items-start gap-1.5">
            <ShieldCheck className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#12344A]" />
            <span>
              <strong className="text-[#12344A]">Uncertainty / Limits: </strong>
              {confidenceOrUncertainty}
            </span>
          </div>
          <div className="flex items-start gap-1.5">
            <UserCheck className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#075E63]" />
            <span>
              <strong className="text-[#075E63]">Suggested human action: </strong>
              {suggestedHumanAction}
            </span>
          </div>
        </div>
        {recordsAnalysed && Object.keys(recordsAnalysed).length > 0 && (
          <div className="flex flex-wrap gap-1.5 pt-1">
            {Object.entries(recordsAnalysed).map(([k, v]) => (
              <span
                key={k}
                className="rounded-md border border-[#dce6ee] bg-white px-2 py-0.5 text-[11px] text-[#54697a]"
              >
                {k.replace(/_/g, " ")}: <strong className="text-[#12344A]">{String(v)}</strong>
              </span>
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  );
};
