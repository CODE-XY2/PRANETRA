import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  Activity,
  ArrowRight,
  Building2,
  CheckCircle2,
  HeartPulse,
  IndianRupee,
  MessageSquareText,
  PackageSearch,
  ShieldCheck,
  Siren,
  TrendingUp,
  UserRound,
} from "lucide-react";
import { CaremeshLogo } from "@/components/CaremeshLogo";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { BRAND_CONFIG } from "@/config/brand";
import { LanguageToggle, useLanguage } from "@/context/LanguageContext";
import { ThemeToggle } from "@/context/ThemeContext";
import { useAuth } from "@/context/AuthContext";
import { useToast } from "@/context/ToastContext";

export const LandingPage: React.FC = () => {
  const [demoLoading, setDemoLoading] = useState<string | null>(null);
  const { user, demoLogin } = useAuth();
  const { showToast } = useToast();
  const { lang, t } = useLanguage();
  const navigate = useNavigate();

  const handleQuickDemo = async (role: "patient" | "hospital" | "dispensary") => {
    setDemoLoading(role);
    try {
      await demoLogin(role);
      showToast(t("openPortal"), role.toUpperCase(), "success");
      navigate(`/${role}`);
    } catch (err: any) {
      showToast("Demo login failed", err.message, "error");
    } finally {
      setDemoLoading(null);
    }
  };

  const challenges = [
    { title: t("ch1Title"), desc: t("ch1Desc"), icon: UserRound },
    { title: t("ch2Title"), desc: t("ch2Desc"), icon: IndianRupee },
    { title: t("ch3Title"), desc: t("ch3Desc"), icon: Building2 },
    { title: t("ch4Title"), desc: t("ch4Desc"), icon: PackageSearch },
    { title: t("ch5Title"), desc: t("ch5Desc"), icon: Siren },
  ];

  const capabilities = [
    { title: t("cap1Title"), desc: t("cap1Desc"), icon: Activity, accent: "border-t-[#0D9488]" },
    { title: t("cap2Title"), desc: t("cap2Desc"), icon: PackageSearch, accent: "border-t-[#12344A]" },
    { title: t("cap3Title"), desc: t("cap3Desc"), icon: HeartPulse, accent: "border-t-[#075E63]" },
    { title: t("cap4Title"), desc: t("cap4Desc"), icon: TrendingUp, accent: "border-t-[#0D9488]" },
    { title: t("cap5Title"), desc: t("cap5Desc"), icon: Siren, accent: "border-t-red-600" },
    { title: t("cap6Title"), desc: t("cap6Desc"), icon: MessageSquareText, accent: "border-t-[#12344A]" },
  ];

  const workflows =
    lang === "hi"
      ? [
          {
            tag: "प्रक्रिया A",
            title: "SOS आपातकालीन समन्वय",
            steps: [
              "रोगी स्थान और विवरण के साथ SOS भेजता है",
              "मेडीग्रिड क्षमता के आधार पर नजदीकी अस्पताल सुझाता है",
              "अस्पताल ऑपरेटर अनुरोध की पुष्टि और अद्यतन करता है",
              "रोगी पोर्टल पर लाइव स्थिति अपडेट दिखता है",
            ],
            note: "सिमुलेटेड समन्वय प्रणाली (वास्तविक एम्बुलेंस डिस्पैच नहीं)।",
          },
          {
            tag: "प्रक्रिया B",
            title: "किफायती स्वास्थ्य सेवा मिलान",
            steps: [
              "रोगी आवश्यक सेवा, स्थान और बजट (रुपये में) दर्ज करता है",
              "मेडीग्रिड दूरी, शुल्क, उपलब्धता और ताजगी के अनुसार क्रम दिखाता है",
              "रोगी बेड अनुरोध भेजता है (प्रारंभ में अपुष्ट)",
              "अस्पताल पुष्टि करता है और उपलब्ध बेड संख्या अपडेट होती है",
            ],
            note: "अस्पताल ऑपरेटर की स्वीकृति के बिना भर्ती पक्की नहीं मानी जाती।",
          },
          {
            tag: "प्रक्रिया C",
            title: "क्रॉस-सुविधा दवा आपूर्ति समन्वय",
            steps: [
              "अस्पताल आवश्यक दवा की कमी की सूचना देता है",
              "मेडीग्रिड वैध दवाखानों से मिलान करता है (समाप्त बैच बाहर)",
              "दवाखाना फार्मासिस्ट बैच व समाप्ति जांच कर अनुमोदन करता है",
              "स्टॉक लेजर अद्यतन होता है और अस्पताल को सूचना मिलती है",
            ],
            note: "मानवीय फार्मासिस्ट सत्यापन अनिवार्य है।",
          },
        ]
      : [
          {
            tag: "Workflow A",
            title: "SOS Emergency Coordination",
            steps: [
              "Patient initiates SOS with location and summary",
              "MediGrid ranks participating emergency-capable hospitals",
              "Hospital operator reviews and acknowledges coordination",
              "Patient portal reflects live coordination milestones",
            ],
            note: "Simulated coordination prototype (no real ambulance dispatch).",
          },
          {
            tag: "Workflow B",
            title: "Affordable Healthcare Matching",
            steps: [
              "Patient enters required service, location, and INR budget",
              "MediGrid scores service match, distance, cost, and freshness",
              "Patient submits Bed Request (pending confirmation)",
              "Hospital approves request and bed counts update atomically",
            ],
            note: "Admissions require explicit hospital operator confirmation.",
          },
          {
            tag: "Workflow C",
            title: "Cross-Facility Supply Coordination",
            steps: [
              "Hospital reports essential medicine shortage",
              "MediGrid scans dispensaries while excluding expired lots",
              "Dispensary pharmacist inspects lot and checks verification",
              "Inventory ledger updates atomically and notifies hospital",
            ],
            note: "Explicit human verification strictly required before transfer.",
          },
        ];

  return (
    <div className="min-h-screen bg-[#F4F8FA] text-[#203342] flex flex-col">
      {/* Minimal Full-Width Header — PRANETRA Branding at Extreme Left, No Anchor Nav */}
      <header className="sticky top-0 z-40 w-full border-b border-[#dce6ee] bg-white/95 backdrop-blur">
        <div className="flex w-full items-center justify-between gap-3 px-4 py-3 sm:px-6">
          <a href="#top" aria-label="PRANETRA Home" className="shrink-0">
            <CaremeshLogo />
          </a>

          <div className="flex flex-wrap items-center gap-2 sm:gap-2.5">
            <ThemeToggle />
            <LanguageToggle />
            {user ? (
              <Button size="sm" onClick={() => navigate(`/${user.role}`)}>
                {t("openPortal")}
                <ArrowRight className="h-4 w-4" />
              </Button>
            ) : (
              <>
                <Button size="sm" variant="outline" onClick={() => navigate("/login")}>
                  {t("signInDemo")}
                </Button>
                <Button size="sm" onClick={() => navigate("/login?mode=register")}>
                  {t("getStarted")}
                  <ArrowRight className="h-4 w-4" />
                </Button>
              </>
            )}
          </div>
        </div>
      </header>

      {/* Hero Section — Strong Visual Hierarchy & Left-Aligned Brand Identity */}
      <section
        id="top"
        className="relative overflow-hidden border-b border-[#dce6ee] bg-gradient-to-br from-[#FFFFFF] via-[#F4F8FA] to-[#E8F2F8] dark:from-[#0c1822] dark:via-[#0b151d] dark:to-[#112635]"
      >
        <div className="pointer-events-none absolute -top-24 -right-24 h-80 w-80 rounded-full bg-[#0D9488]/10 blur-3xl" />
        <div className="pointer-events-none absolute -bottom-24 -left-24 h-80 w-80 rounded-full bg-[#12344A]/10 blur-3xl" />

        <div className="relative mx-auto grid max-w-7xl grid-cols-1 items-center gap-12 px-4 py-14 sm:px-6 lg:grid-cols-12 lg:py-20">
          {/* Left Side: Branding + Headline + CTAs */}
          <div className="lg:col-span-7 flex flex-col items-start text-left space-y-6">
            <div className="inline-flex items-center rounded-2xl border border-[#cde0ec] bg-white/95 px-4 py-2 shadow-sm">
              <CaremeshLogo size="lg" />
            </div>

            <h1 className="text-4xl font-extrabold leading-[1.08] tracking-tight text-[#12344A] sm:text-5xl lg:text-[3.25rem]">
              {t("heroHeadline")}
            </h1>

            <p className="max-w-2xl text-base leading-relaxed text-[#425767] sm:text-lg">
              {t("heroDescription")}
            </p>

            <div className="flex flex-wrap gap-3.5 pt-1">
              <Button size="lg" className="shadow-md hover:shadow-lg transition-all" onClick={() => navigate("/login?mode=register")}>
                {t("getStarted")}
                <ArrowRight className="h-4 w-4" />
              </Button>
              <a
                href="#solution"
                className="inline-flex h-12 items-center justify-center rounded-lg border border-[#cbd9e3] bg-white px-6 text-base font-semibold text-[#12344A] hover:bg-[#E8F2F8] dark:border-[#2a4a60] dark:bg-[#152836] dark:text-[#e6f2f7] dark:hover:bg-[#1e3749] transition-all shadow-sm"
              >
                {t("explorePlatform")}
              </a>
            </div>

            <div className="flex flex-wrap items-center gap-5 pt-2 text-xs font-semibold text-[#54697a]">
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="h-4 w-4 text-[#0D9488]" /> {t("humanInLoop")}
              </span>
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="h-4 w-4 text-[#0D9488]" /> {t("nonAadhaarId")}
              </span>
              <span className="inline-flex items-center gap-1.5">
                <ShieldCheck className="h-4 w-4 text-[#0D9488]" />
                {lang === "hi" ? "48h / 30d डेटा ताजगी निगरानी" : "48h / 30d Verified Freshness"}
              </span>
            </div>
          </div>

          {/* Right Side: Interactive Connected Portals Card */}
          <div className="lg:col-span-5">
            <Card className="overflow-hidden border-[#cde0ec] shadow-xl rounded-2xl">
              <div className="bg-gradient-to-r from-[#075E63] via-[#0a6f75] to-[#12344A] px-6 py-5 text-white">
                <span className="text-xs font-bold uppercase tracking-widest text-[#a7f3d0]">
                  {t("livePreviewTitle")}
                </span>
                <p className="mt-1 text-sm font-medium text-[#E8F2F8]">{t("livePreviewSub")}</p>
              </div>
              <CardContent className="space-y-3 p-5 bg-white">
                {[
                  {
                    role: "patient" as const,
                    title: t("patientPortal"),
                    sub:
                      lang === "hi"
                        ? "किफायती अस्पताल खोजें, मानचित्र देखें, बेड व SOS अनुरोध भेजें"
                        : "Find affordable care, view map, request beds & submit SOS",
                    pill: "CM-248910",
                  },
                  {
                    role: "hospital" as const,
                    title: t("hospitalPortal"),
                    sub:
                      lang === "hi"
                        ? "बेड और ओपीडी अपडेट करें, अनुरोध स्वीकारें और आपूर्ति मांगें"
                        : "Manage beds & OPD, confirm requests, coordinate SOS & stock",
                    pill: "HOSP-ASH-01",
                  },
                  {
                    role: "dispensary" as const,
                    title: t("dispensaryPortal"),
                    sub:
                      lang === "hi"
                        ? "दवा बैच स्टॉक, समाप्ति निगरानी और अस्पताल आपूर्ति सत्यापित करें"
                        : "Track batch stock, expiry dates & verify hospital supplies",
                    pill: "DISP-CEN-01",
                  },
                ].map((item) => (
                  <div
                    key={item.role}
                    className="flex items-center justify-between gap-3 rounded-xl border border-[#dce6ee] bg-[#F4F8FA] p-4 hover:border-[#0D9488] hover:-translate-y-0.5 transition-all duration-150"
                  >
                    <div className="min-w-0">
                      <div className="flex items-center gap-2">
                        <span className="text-sm font-bold text-[#12344A]">{item.title}</span>
                        <Badge variant="teal">{item.pill}</Badge>
                      </div>
                      <p className="mt-0.5 text-xs text-[#54697a]">{item.sub}</p>
                    </div>
                    <Button
                      size="sm"
                      onClick={() => handleQuickDemo(item.role)}
                      disabled={demoLoading !== null}
                    >
                      {demoLoading === item.role ? t("openingText") : t("tryDemo")}
                    </Button>
                  </div>
                ))}
              </CardContent>
            </Card>
          </div>
        </div>
      </section>

      {/* Healthcare Challenges */}
      <section id="challenges" className="mx-auto w-full max-w-7xl px-4 py-16 sm:px-6">
        <div className="max-w-2xl">
          <Badge variant="teal">{t("challengesBadge")}</Badge>
          <h2 className="mt-2.5 text-2xl font-extrabold text-[#12344A] sm:text-3xl">
            {t("challengesTitle")}
          </h2>
          <p className="mt-2 text-sm leading-relaxed text-[#54697a]">{t("challengesSub")}</p>
        </div>
        <div className="mt-8 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-5">
          {challenges.map((c) => {
            const Icon = c.icon;
            return (
              <Card
                key={c.title}
                className="h-full rounded-2xl hover:-translate-y-0.5 hover:shadow-md transition-all duration-150"
              >
                <CardHeader className="pb-2">
                  <div className="mb-2 inline-flex h-10 w-10 items-center justify-center rounded-xl bg-[#E8F2F8] text-[#075E63]">
                    <Icon className="h-5 w-5" />
                  </div>
                  <CardTitle className="text-sm">{c.title}</CardTitle>
                </CardHeader>
                <CardContent className="text-xs leading-relaxed text-[#54697a]">
                  {c.desc}
                </CardContent>
              </Card>
            );
          })}
        </div>
      </section>

      {/* Three Connected Portals */}
      <section id="solution" className="border-y border-[#dce6ee] bg-white py-16">
        <div className="mx-auto max-w-7xl px-4 sm:px-6">
          <div className="flex flex-col justify-between gap-4 md:flex-row md:items-end">
            <div className="max-w-2xl">
              <Badge>{t("solutionBadge")}</Badge>
              <h2 className="mt-2.5 text-2xl font-extrabold text-[#12344A] sm:text-3xl">
                {t("solutionTitle")}
              </h2>
              <p className="mt-2 text-sm leading-relaxed text-[#54697a]">{t("solutionSub")}</p>
            </div>
            <Link to="/login">
              <Button variant="outline">{t("signIn")}</Button>
            </Link>
          </div>

          <div className="mt-8 grid grid-cols-1 gap-6 lg:grid-cols-3">
            <Card className="rounded-2xl border-t-4 border-t-[#0D9488] bg-[#F4F8FA] hover:-translate-y-0.5 hover:shadow-md transition-all duration-150">
              <CardHeader>
                <div className="flex items-center justify-between">
                  <Badge variant="teal" className="w-fit">/patient</Badge>
                  <UserRound className="h-5 w-5 text-[#0D9488]" />
                </div>
                <CardTitle className="mt-2 text-lg">{t("patientPortal")}</CardTitle>
              </CardHeader>
              <CardContent className="space-y-2 text-xs text-[#425767]">
                <p>
                  {lang === "hi"
                    ? "सत्यापित अस्पताल, दवाखाने और किफायती देखभाल खोजने के लिए सरल इंटरफ़ेस।"
                    : "Accessible portal to discover verified hospitals, dispensaries, and budget-friendly care."}
                </p>
                <ul className="space-y-1.5 pt-2">
                  <li>• {lang === "hi" ? "अद्वितीय निजी स्वास्थ्य आईडी (CM-XXXXXX)" : "Unique private Health ID (CM-XXXXXX)"}</li>
                  <li>• {lang === "hi" ? "लाइव मानचित्र और ताजगी संकेतक" : "Interactive resource map & freshness badges"}</li>
                  <li>• {lang === "hi" ? "बजट-आधारित अस्पताल रैंकिंग" : "Budget-aware hospital ranking in INR"}</li>
                  <li>• {lang === "hi" ? "SOS आपातकालीन समन्वय ट्रैकर" : "SOS coordination request & live tracker"}</li>
                </ul>
              </CardContent>
            </Card>

            <Card className="rounded-2xl border-t-4 border-t-[#12344A] bg-[#F4F8FA] hover:-translate-y-0.5 hover:shadow-md transition-all duration-150">
              <CardHeader>
                <div className="flex items-center justify-between">
                  <Badge className="w-fit">/hospital</Badge>
                  <Building2 className="h-5 w-5 text-[#12344A]" />
                </div>
                <CardTitle className="mt-2 text-lg">{t("hospitalPortal")}</CardTitle>
              </CardHeader>
              <CardContent className="space-y-2 text-xs text-[#425767]">
                <p>
                  {lang === "hi"
                    ? "बेड, ओपीडी समय, रोगी अनुरोध और आपातकालीन समन्वय के लिए संचालन केंद्र।"
                    : "Operational hub for ward/ICU capacity, OPD schedules, requests, and accountability."}
                </p>
                <ul className="space-y-1.5 pt-2">
                  <li>• {lang === "hi" ? "48-घंटे सत्यापित बेड और आईसीयू प्रबंधन" : "Verified bed & ICU census with 48h reminders"}</li>
                  <li>• {lang === "hi" ? "रोगी अनुरोध और SOS प्रतिक्रिया" : "Approve bed requests & acknowledge SOS alerts"}</li>
                  <li>• {lang === "hi" ? "रेफरल और दवा कमी अनुरोध" : "Inter-hospital referrals & shortage reporting"}</li>
                  <li>• {lang === "hi" ? "मांग और उपयोग चार्ट" : "Demand forecast & department wait charts"}</li>
                </ul>
              </CardContent>
            </Card>

            <Card className="rounded-2xl border-t-4 border-t-[#075E63] bg-[#F4F8FA] hover:-translate-y-0.5 hover:shadow-md transition-all duration-150">
              <CardHeader>
                <div className="flex items-center justify-between">
                  <Badge variant="teal" className="w-fit">/dispensary</Badge>
                  <PackageSearch className="h-5 w-5 text-[#075E63]" />
                </div>
                <CardTitle className="mt-2 text-lg">{t("dispensaryPortal")}</CardTitle>
              </CardHeader>
              <CardContent className="space-y-2 text-xs text-[#425767]">
                <p>
                  {lang === "hi"
                    ? "सुरक्षित और सत्यापित दवा आपूर्ति के लिए बैच और समाप्ति तिथि प्रबंधन।"
                    : "Batch inventory and expiry tracking ensuring safe, verified medicine supply."}
                </p>
                <ul className="space-y-1.5 pt-2">
                  <li>• {lang === "hi" ? "बैच/लॉट इन्वेंटरी और मूवमेंट लॉग" : "Batch inventory CRUD & audit movement log"}</li>
                  <li>• {lang === "hi" ? "30-दिन सत्यापन निगरानी" : "30-day inventory freshness accountability"}</li>
                  <li>• {lang === "hi" ? "समाप्त दवाएं स्वचालित रूप से अलग" : "Expired batches excluded from transfers"}</li>
                  <li>• {lang === "hi" ? "मानवीय फार्मासिस्ट सत्यापन आवश्यक" : "Pharmacist verification gate before transfer"}</li>
                </ul>
              </CardContent>
            </Card>
          </div>
        </div>
      </section>

      {/* Six MediGrid Capabilities */}
      <section id="capabilities" className="mx-auto w-full max-w-7xl px-4 py-16 sm:px-6">
        <div className="max-w-2xl">
          <Badge variant="teal">{t("aiBadge")}</Badge>
          <h2 className="mt-2.5 text-2xl font-extrabold text-[#12344A] sm:text-3xl">{t("aiTitle")}</h2>
          <p className="mt-2 text-sm leading-relaxed text-[#54697a]">{t("aiSub")}</p>
        </div>
        <div className="mt-8 grid grid-cols-1 gap-5 md:grid-cols-2 lg:grid-cols-3">
          {capabilities.map((cap) => {
            const Icon = cap.icon;
            return (
              <Card
                key={cap.title}
                className={`rounded-2xl border-t-4 ${cap.accent} hover:-translate-y-0.5 hover:shadow-md transition-all duration-150`}
              >
                <CardHeader className="pb-2">
                  <div className="flex items-center gap-3">
                    <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#E7F5EE] text-[#075E63]">
                      <Icon className="h-5 w-5" />
                    </div>
                    <CardTitle className="text-sm">{cap.title}</CardTitle>
                  </div>
                </CardHeader>
                <CardContent className="text-xs leading-relaxed text-[#54697a]">
                  {cap.desc}
                </CardContent>
              </Card>
            );
          })}
        </div>
      </section>

      {/* Three End-to-End Workflows */}
      <section id="workflows" className="border-t border-[#dce6ee] bg-white py-16 flex-1">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 space-y-10">
          <div className="text-center max-w-2xl mx-auto">
            <Badge>{t("wfBadge")}</Badge>
            <h2 className="mt-2.5 text-2xl font-extrabold text-[#12344A] sm:text-3xl">{t("wfTitle")}</h2>
            <p className="mt-2 text-sm leading-relaxed text-[#54697a]">{t("wfSub")}</p>
          </div>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
            {workflows.map((wf) => (
              <Card key={wf.tag} className="rounded-2xl bg-[#F4F8FA] hover:shadow-md transition-shadow">
                <CardHeader>
                  <Badge variant="teal" className="w-fit">{wf.tag}</Badge>
                  <CardTitle className="mt-1">{wf.title}</CardTitle>
                </CardHeader>
                <CardContent className="space-y-3 text-xs">
                  <ol className="space-y-2.5">
                    {wf.steps.map((st, idx) => (
                      <li key={idx} className="flex items-start gap-2.5">
                        <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-[#075E63] text-[10px] font-bold text-white">
                          {idx + 1}
                        </span>
                        <span className="text-[#203342]">{st}</span>
                      </li>
                    ))}
                  </ol>
                  <p className="rounded-lg bg-[#E8F2F8] p-2.5 text-[11px] font-medium text-[#12344A]">
                    {wf.note}
                  </p>
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      </section>

      {/* Clean Professional Footer — Only Clickable Privacy Policy Link to /privacy */}
      <footer className="border-t border-[#dce6ee] bg-[#F4F8FA] py-8">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 space-y-5">
          <div className="flex flex-col items-start justify-between gap-6 md:flex-row md:items-center">
            <div className="space-y-1.5">
              <CaremeshLogo />
              <p className="max-w-md text-xs text-[#54697a]">
                {lang === "hi"
                  ? "रोगियों, अस्पतालों और दवाखानों के लिए एकीकृत स्वास्थ्य समन्वय प्लेटफ़ॉर्म।"
                  : "Unified healthcare coordination platform connecting patients, hospitals, and dispensaries."}
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-5 text-xs font-semibold text-[#12344A]">
              <Link to="/privacy" className="text-[#075E63] underline-offset-4 hover:underline">
                {lang === "hi" ? "गोपनीयता नीति" : "Privacy Policy"}
              </Link>
              <Link to="/login" className="hover:text-[#0D9488]">{t("signInDemo")}</Link>
              <Link to="/patient" className="hover:text-[#0D9488]">{t("patientPortal")}</Link>
              <Link to="/hospital" className="hover:text-[#0D9488]">{t("hospitalPortal")}</Link>
              <Link to="/dispensary" className="hover:text-[#0D9488]">{t("dispensaryPortal")}</Link>
            </div>
          </div>

          <div className="flex flex-col justify-between gap-2 border-t border-[#dce6ee] pt-4 text-[11px] text-[#54697a] sm:flex-row sm:items-center">
            <span>© 2026 {BRAND_CONFIG.appName}. {lang === "hi" ? "सर्वाधिकार सुरक्षित।" : "All rights reserved."}</span>
            <span>{t("prototypeNotice", BRAND_CONFIG.prototypeBanner)}</span>
          </div>
        </div>
      </footer>
    </div>
  );
};
