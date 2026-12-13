import React from "react";
import { AlertTriangle, CheckCircle2, ShieldAlert } from "lucide-react";
import { useLanguage } from "@/context/LanguageContext";

export interface FreshnessIndicatorData {
  color: "green" | "amber" | "red";
  status_key: string;
  label: string;
  label_hi?: string;
  elapsed_hours?: number | null;
  threshold_hours?: number;
  is_overdue: boolean;
  is_stock_confirmed_available?: boolean;
}

export const FreshnessBadge: React.FC<{ freshness?: FreshnessIndicatorData | null }> = ({
  freshness,
}) => {
  const { lang } = useLanguage();
  if (!freshness) return null;

  const styles =
    freshness.color === "green"
      ? "bg-emerald-100 text-emerald-900 border-emerald-300"
      : freshness.color === "amber"
      ? "bg-amber-100 text-amber-900 border-amber-300"
      : "bg-red-100 text-red-900 border-red-300";

  const Icon =
    freshness.color === "green"
      ? CheckCircle2
      : freshness.color === "amber"
      ? AlertTriangle
      : ShieldAlert;

  const text = lang === "hi" && freshness.label_hi ? freshness.label_hi : freshness.label;

  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-[11px] font-bold ${styles}`}
    >
      <Icon className="h-3 w-3 shrink-0" />
      <span>{text}</span>
    </span>
  );
};
