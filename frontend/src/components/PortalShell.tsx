import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ChevronLeft, ChevronRight, LogOut, Menu, ShieldAlert, X } from "lucide-react";
import { CaremeshLogo } from "@/components/CaremeshLogo";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { BRAND_CONFIG } from "@/config/brand";
import { useAuth } from "@/context/AuthContext";
import { LanguageToggle, useLanguage } from "@/context/LanguageContext";
import { ThemeToggle } from "@/context/ThemeContext";
import { cn } from "@/lib/utils";

export interface SidebarNavItem {
  id: string;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
  badge?: number | string;
}

interface PortalShellProps {
  portalTitle: string;
  facilityBadge?: string;
  items: SidebarNavItem[];
  activeTab: string;
  onTabChange: (id: string) => void;
  children: React.ReactNode;
}

export const PortalShell: React.FC<PortalShellProps> = ({
  portalTitle,
  facilityBadge,
  items,
  activeTab,
  onTabChange,
  children,
}) => {
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const { user, logout } = useAuth();
  const { t } = useLanguage();
  const navigate = useNavigate();

  const handleLogout = async () => {
    await logout();
    navigate("/login");
  };

  const navContent = (
    <div className="flex h-full flex-col justify-between">
      <div>
        <div className="flex items-center justify-between gap-2 border-b border-[#e4edf3] px-3 py-4">
          <Link to="/" className="shrink-0">
            <CaremeshLogo compact={collapsed} size="sm" />
          </Link>
          <button
            type="button"
            onClick={() => setCollapsed((c) => !c)}
            aria-label="Toggle sidebar"
            className="hidden rounded-lg p-1.5 text-[#54697a] hover:bg-[#E8F2F8] lg:inline-flex"
          >
            {collapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
          </button>
        </div>

        <nav className="space-y-1 p-3" aria-label={portalTitle}>
          {items.map((item) => {
            const Icon = item.icon;
            const active = activeTab === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => {
                  onTabChange(item.id);
                  setMobileOpen(false);
                }}
                className={cn(
                  "flex w-full items-center justify-between rounded-lg px-3 py-2.5 text-sm font-medium transition-colors",
                  active
                    ? "bg-[#075E63] text-white shadow-sm"
                    : "text-[#203342] hover:bg-[#E8F2F8]"
                )}
              >
                <span className="flex items-center gap-3 min-w-0">
                  <Icon className="h-4 w-4 shrink-0" />
                  {!collapsed && <span className="truncate">{item.label}</span>}
                </span>
                {!collapsed && item.badge !== undefined && Number(item.badge) > 0 && (
                  <span
                    className={cn(
                      "rounded-full px-2 py-0.5 text-[11px] font-bold",
                      active ? "bg-white/20 text-white" : "bg-[#E7F5EE] text-[#075E63]"
                    )}
                  >
                    {item.badge}
                  </span>
                )}
              </button>
            );
          })}
        </nav>
      </div>

      <div className="border-t border-[#e4edf3] p-3">
        {!collapsed && user && (
          <div className="mb-3 rounded-lg bg-[#F4F8FA] p-2.5 text-xs">
            <div className="font-bold text-[#12344A] truncate">{user.full_name}</div>
            <div className="text-[#54697a] truncate">{user.email}</div>
          </div>
        )}
        <Button
          variant="outline"
          size="sm"
          onClick={handleLogout}
          className="w-full justify-center"
        >
          <LogOut className="h-4 w-4" />
          {!collapsed && <span>{t("signOut")}</span>}
        </Button>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen bg-[#F4F8FA] flex">
      {/* Desktop Sidebar */}
      <aside
        className={cn(
          "hidden lg:flex flex-col shrink-0 border-r border-[#dce6ee] bg-white transition-all duration-200",
          collapsed ? "w-20" : "w-72"
        )}
      >
        {navContent}
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="fixed inset-0 bg-[#12344A]/50" onClick={() => setMobileOpen(false)} />
          <aside className="relative z-10 w-72 bg-white shadow-xl">{navContent}</aside>
          <button
            type="button"
            aria-label="Close navigation"
            onClick={() => setMobileOpen(false)}
            className="absolute right-4 top-4 z-20 rounded-full bg-white p-2 text-[#12344A] shadow"
          >
            <X className="h-5 w-5" />
          </button>
        </div>
      )}

      {/* Main Content */}
      <div className="flex-1 min-w-0 flex flex-col">
        <header className="sticky top-0 z-30 border-b border-[#dce6ee] bg-white/95 backdrop-blur px-4 py-3 sm:px-6">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-3">
              <button
                type="button"
                aria-label="Open navigation menu"
                onClick={() => setMobileOpen(true)}
                className="rounded-lg border border-[#dce6ee] p-2 text-[#12344A] lg:hidden"
              >
                <Menu className="h-5 w-5" />
              </button>
              <Link to="/" className="shrink-0 lg:hidden" aria-label="PRANETRA Home">
                <CaremeshLogo compact />
              </Link>
              <div>
                <h1 className="text-lg font-extrabold text-[#12344A]">{portalTitle}</h1>
                {facilityBadge && (
                  <p className="text-xs font-medium text-[#075E63]">{facilityBadge}</p>
                )}
              </div>
            </div>
            <div className="flex items-center gap-2">
              <ThemeToggle />
              <LanguageToggle />
              <Badge variant="teal">{t("medigridActive")}</Badge>
              <Link to="/" className="text-xs font-semibold text-[#12344A] hover:text-[#0D9488] dark:text-[#e6f2f7]">
                {t("publicHome")}
              </Link>
            </div>
          </div>
        </header>

        <div className="bg-[#E8F2F8] border-b border-[#d4e5f0] px-4 py-1.5 text-[11px] text-[#12344A] flex items-center gap-2 sm:px-6 dark:bg-[#132939] dark:border-[#234053] dark:text-[#c7dfec]">
          <ShieldAlert className="h-3.5 w-3.5 shrink-0 text-[#075E63] dark:text-[#5eead4]" />
          <span>{t("prototypeNotice", BRAND_CONFIG.prototypeBanner)}</span>
        </div>

        <main className="flex-1 p-4 sm:p-6">{children}</main>
      </div>
    </div>
  );
};
