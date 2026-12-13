import React, { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { Building2, KeyRound, PackageCheck, ShieldCheck, UserPlus, UserRound } from "lucide-react";
import { CaremeshLogo } from "@/components/CaremeshLogo";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Select } from "@/components/ui/input";
import { BRAND_CONFIG } from "@/config/brand";
import { useAuth } from "@/context/AuthContext";
import { LanguageToggle, useLanguage } from "@/context/LanguageContext";
import { ThemeToggle } from "@/context/ThemeContext";
import { useToast } from "@/context/ToastContext";

export const AuthPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const [mode, setMode] = useState<"login" | "register">(
    searchParams.get("mode") === "register" ? "register" : "login"
  );
  const [submitting, setSubmitting] = useState(false);

  // Login form state
  const [loginEmail, setLoginEmail] = useState("");
  const [loginPassword, setLoginPassword] = useState("");

  // Registration form state
  const [fullName, setFullName] = useState("");
  const [regEmail, setRegEmail] = useState("");
  const [mobile, setMobile] = useState("");
  const [regPassword, setRegPassword] = useState("");
  const [cityLocation, setCityLocation] = useState("");
  const [regMode, setRegMode] = useState<"digital" | "assisted">("digital");
  const [consentTerms, setConsentTerms] = useState(true);
  const [consentSharing, setConsentSharing] = useState(true);

  const { login, demoLogin, registerPatient } = useAuth();
  const { showToast } = useToast();
  const { t } = useLanguage();
  const navigate = useNavigate();

  const handleLoginSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      const user = await login(loginEmail, loginPassword);
      showToast("Signed in", `Welcome back, ${user.full_name}`, "success");
      navigate(`/${user.role}`);
    } catch (err: any) {
      showToast("Sign-in failed", err.message, "error");
    } finally {
      setSubmitting(false);
    }
  };

  const handleRegisterSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!consentTerms) {
      showToast("Consent required", "Please accept the prototype coordination terms.", "error");
      return;
    }
    setSubmitting(true);
    try {
      const user = await registerPatient({
        full_name: fullName,
        email: regEmail,
        mobile_number: mobile,
        password: regPassword,
        city_location: cityLocation,
        registration_mode: regMode,
        consent_platform_terms: consentTerms,
        consent_coordination_sharing: consentSharing,
        consent_emergency_location: true,
      });
      showToast(
        "Account Created",
        `Your PRANETRA Health ID is ${user.patient_profile?.caremesh_id || "assigned"}`,
        "success"
      );
      navigate("/patient");
    } catch (err: any) {
      showToast("Registration failed", err.message, "error");
    } finally {
      setSubmitting(false);
    }
  };

  const handleDemoClick = async (role: "patient" | "hospital" | "dispensary" | "admin") => {
    setSubmitting(true);
    try {
      const user = await demoLogin(role);
      showToast(`Demo ${role} session active`, user.full_name, "success");
      navigate(`/${role}`);
    } catch (err: any) {
      showToast("Demo login failed", err.message, "error");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#F4F8FA] flex flex-col">
      <header className="border-b border-[#dce6ee] bg-white px-4 py-3.5 sm:px-6">
        <div className="mx-auto flex max-w-6xl items-center justify-between">
          <Link to="/">
            <CaremeshLogo />
          </Link>
          <div className="flex items-center gap-2.5">
            <ThemeToggle />
            <LanguageToggle />
            <Link to="/" className="text-xs font-semibold text-[#075E63] hover:underline">
              {t("backToHome")}
            </Link>
          </div>
        </div>
      </header>

      <main className="mx-auto grid w-full max-w-6xl flex-1 grid-cols-1 gap-8 px-4 py-10 sm:px-6 lg:grid-cols-12">
        {/* Auth Forms */}
        <div className="lg:col-span-7">
          <Card>
            <CardHeader className="border-b border-[#eef3f7]">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <CardTitle className="text-xl">
                    {mode === "login" ? t("signInTitle") : t("registerTitle")}
                  </CardTitle>
                  <CardDescription className="mt-1">
                    {mode === "login" ? t("signInDesc") : t("registerDesc")}
                  </CardDescription>
                </div>
                <div className="inline-flex rounded-lg bg-[#F4F8FA] p-1 border border-[#dce6ee]">
                  <button
                    type="button"
                    onClick={() => setMode("login")}
                    className={`rounded-md px-3 py-1.5 text-xs font-semibold transition ${
                      mode === "login" ? "bg-[#075E63] text-white" : "text-[#203342]"
                    }`}
                  >
                    {t("signIn")}
                  </button>
                  <button
                    type="button"
                    onClick={() => setMode("register")}
                    className={`rounded-md px-3 py-1.5 text-xs font-semibold transition ${
                      mode === "register" ? "bg-[#075E63] text-white" : "text-[#203342]"
                    }`}
                  >
                    {t("registerTitle")}
                  </button>
                </div>
              </div>
            </CardHeader>

            <CardContent className="p-6">
              {mode === "login" ? (
                <form onSubmit={handleLoginSubmit} className="space-y-4">
                  <div>
                    <label className="mb-1.5 block text-xs font-semibold text-[#12344A]">
                      {t("emailLabel")}
                    </label>
                    <Input
                      type="email"
                      required
                      placeholder="name@example.com"
                      value={loginEmail}
                      onChange={(e) => setLoginEmail(e.target.value)}
                    />
                  </div>
                  <div>
                    <label className="mb-1.5 block text-xs font-semibold text-[#12344A]">
                      {t("passwordLabel")}
                    </label>
                    <Input
                      type="password"
                      required
                      placeholder="••••••••"
                      value={loginPassword}
                      onChange={(e) => setLoginPassword(e.target.value)}
                    />
                  </div>
                  <Button type="submit" className="w-full" size="lg" disabled={submitting}>
                    <KeyRound className="h-4 w-4" />
                    {submitting ? t("processingText") : t("signIn")}
                  </Button>
                </form>
              ) : (
                <form onSubmit={handleRegisterSubmit} className="space-y-4">
                  <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                    <div>
                      <label className="mb-1.5 block text-xs font-semibold text-[#12344A]">
                        {t("fullNameLabel")}
                      </label>
                      <Input
                        required
                        placeholder="e.g. Aarav Verma"
                        value={fullName}
                        onChange={(e) => setFullName(e.target.value)}
                      />
                    </div>
                    <div>
                      <label className="mb-1.5 block text-xs font-semibold text-[#12344A]">
                        {t("mobileLabel")}
                      </label>
                      <Input
                        required
                        placeholder="+91-98000-00000"
                        value={mobile}
                        onChange={(e) => setMobile(e.target.value)}
                      />
                    </div>
                  </div>
                  <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                    <div>
                      <label className="mb-1.5 block text-xs font-semibold text-[#12344A]">
                        {t("emailLabel")}
                      </label>
                      <Input
                        type="email"
                        required
                        placeholder="patient@example.com"
                        value={regEmail}
                        onChange={(e) => setRegEmail(e.target.value)}
                      />
                    </div>
                    <div>
                      <label className="mb-1.5 block text-xs font-semibold text-[#12344A]">
                        {t("cityLabel")}
                      </label>
                      <Input
                        required
                        placeholder="e.g. Indiranagar, Bengaluru"
                        value={cityLocation}
                        onChange={(e) => setCityLocation(e.target.value)}
                      />
                    </div>
                  </div>
                  <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                    <div>
                      <label className="mb-1.5 block text-xs font-semibold text-[#12344A]">
                        {t("passwordLabel")}
                      </label>
                      <Input
                        type="password"
                        required
                        minLength={8}
                        placeholder="••••••••"
                        value={regPassword}
                        onChange={(e) => setRegPassword(e.target.value)}
                      />
                    </div>
                    <div>
                      <label className="mb-1.5 block text-xs font-semibold text-[#12344A]">
                        {t("regModeLabel")}
                      </label>
                      <Select
                        value={regMode}
                        onChange={(e) => setRegMode(e.target.value as "digital" | "assisted")}
                      >
                        <option value="digital">{t("regDigital")}</option>
                        <option value="assisted">{t("regAssisted")}</option>
                      </Select>
                    </div>
                  </div>

                  <div className="space-y-2 rounded-lg bg-[#F4F8FA] p-3.5 text-xs">
                    <label className="flex items-start gap-2 cursor-pointer">
                      <input
                        type="checkbox"
                        checked={consentTerms}
                        onChange={(e) => setConsentTerms(e.target.checked)}
                        className="mt-0.5 rounded border-[#cbd9e3] text-[#0D9488]"
                      />
                      <span>{t("prototypeNotice", BRAND_CONFIG.prototypeBanner)}</span>
                    </label>
                    <label className="flex items-start gap-2 cursor-pointer">
                      <input
                        type="checkbox"
                        checked={consentSharing}
                        onChange={(e) => setConsentSharing(e.target.checked)}
                        className="mt-0.5 rounded border-[#cbd9e3] text-[#0D9488]"
                      />
                      <span>{t("signInDesc")}</span>
                    </label>
                  </div>

                  <Button type="submit" className="w-full" size="lg" disabled={submitting}>
                    <UserPlus className="h-4 w-4" />
                    {submitting ? t("processingText") : t("registerBtn")}
                  </Button>
                </form>
              )}
            </CardContent>
          </Card>
        </div>

        {/* One-Click Demo Interface */}
        <div className="lg:col-span-5 space-y-4">
          <Card className="border-[#b7ddd6] bg-white">
            <CardHeader>
              <div className="flex items-center justify-between">
                <Badge variant="teal">{t("quickDemoBadge")}</Badge>
                <ShieldCheck className="h-5 w-5 text-[#075E63]" />
              </div>
              <CardTitle className="mt-2">{t("quickDemoTitle")}</CardTitle>
              <CardDescription>
                {t("livePreviewSub")}
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="rounded-xl border border-[#dce6ee] bg-[#F4F8FA] p-4">
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-2.5">
                    <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-[#E7F5EE] text-[#075E63]">
                      <UserRound className="h-5 w-5" />
                    </div>
                    <div>
                      <div className="text-sm font-bold text-[#12344A]">{t("patientPortal")}</div>
                      <div className="text-[11px] text-[#54697a]">Ananya Sharma • CM-248910</div>
                    </div>
                  </div>
                  <Button size="sm" onClick={() => handleDemoClick("patient")} disabled={submitting}>
                    {t("enter")}
                  </Button>
                </div>
              </div>

              <div className="rounded-xl border border-[#dce6ee] bg-[#F4F8FA] p-4">
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-2.5">
                    <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-[#E8F2F8] text-[#12344A]">
                      <Building2 className="h-5 w-5" />
                    </div>
                    <div>
                      <div className="text-sm font-bold text-[#12344A]">{t("hospitalPortal")}</div>
                      <div className="text-[11px] text-[#54697a]">Asha Community General Hospital</div>
                    </div>
                  </div>
                  <Button
                    size="sm"
                    variant="navy"
                    onClick={() => handleDemoClick("hospital")}
                    disabled={submitting}
                  >
                    {t("enter")}
                  </Button>
                </div>
              </div>

              <div className="rounded-xl border border-[#dce6ee] bg-[#F4F8FA] p-4">
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-2.5">
                    <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-[#E7F5EE] text-[#075E63]">
                      <PackageCheck className="h-5 w-5" />
                    </div>
                    <div>
                      <div className="text-sm font-bold text-[#12344A]">{t("dispensaryPortal")}</div>
                      <div className="text-[11px] text-[#54697a]">CareMesh Central Jan Aushadhi</div>
                    </div>
                  </div>
                  <Button size="sm" onClick={() => handleDemoClick("dispensary")} disabled={submitting}>
                    {t("enter")}
                  </Button>
                </div>
              </div>

              <div className="rounded-xl border border-[#dce6ee] bg-[#E8F2F8]/60 p-3.5">
                <div className="flex items-center justify-between gap-2">
                  <div>
                    <div className="text-xs font-bold text-[#12344A]">{t("adminCompliance")}</div>
                    <div className="text-[11px] text-[#54697a]">48h/30d Accountability & Penalty Review</div>
                  </div>
                  <Button size="sm" variant="outline" onClick={() => handleDemoClick("admin")} disabled={submitting}>
                    {t("enter")}
                  </Button>
                </div>
              </div>

              <p className="pt-1 text-[11px] text-[#54697a]">
                Tip: Open Patient in one tab (or log out/switch) and submit a Bed Request or SOS, then switch to Demo Hospital to approve it live.
              </p>
            </CardContent>
          </Card>
        </div>
      </main>
    </div>
  );
};
