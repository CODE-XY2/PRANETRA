import React from "react";
import { BRAND_CONFIG } from "@/config/brand";
import { useLanguage } from "@/context/LanguageContext";

interface CaremeshLogoProps {
  className?: string;
  compact?: boolean;
  lightText?: boolean;
  size?: "sm" | "md" | "lg";
}

export const CaremeshLogo: React.FC<CaremeshLogoProps> = ({
  className = "",
  compact = false,
  lightText = false,
  size = "md",
}) => {
  const { t } = useLanguage();
  const imgHeightClass = compact
    ? "h-8"
    : size === "lg"
      ? "h-12 sm:h-14"
      : size === "sm"
        ? "h-8"
        : "h-10 sm:h-11";

  const titleSizeClass = size === "sm" ? "text-sm" : "text-sm sm:text-base";
  const taglineSizeClass =
    size === "sm"
      ? "text-[8.5px] tracking-[0.06em]"
      : "text-[9px] sm:text-[9.5px] tracking-[0.1em]";

  return (
    <div className={`inline-flex shrink-0 items-center gap-2 select-none ${className}`}>
      <span
        className="inline-flex shrink-0 items-center justify-center overflow-hidden rounded-lg border border-[#dce6ee] dark:border-[#2c4a5e] px-1 py-0.5 shadow-sm"
        style={{ backgroundColor: "#FFFFFF" }}
      >
        <img
          src={BRAND_CONFIG.logoPath}
          alt={BRAND_CONFIG.logoAlt}
          width={1024}
          height={675}
          className={`${imgHeightClass} w-auto object-contain block`}
        />
      </span>

      {!compact && (
        <div className="leading-tight shrink-0">
          <div
            className={`${titleSizeClass} font-extrabold tracking-tight whitespace-nowrap ${
              lightText ? "text-white" : "text-[#12344A] dark:text-[#e6f2f7]"
            }`}
          >
            {BRAND_CONFIG.appName}
          </div>
          <div
            className={`${taglineSizeClass} font-semibold whitespace-nowrap ${
              lightText ? "text-[#E8F2F8]" : "text-[#075E63] dark:text-[#5eead4]"
            }`}
          >
            {t("brandTagline", BRAND_CONFIG.tagline)}
          </div>
        </div>
      )}
    </div>
  );
};
