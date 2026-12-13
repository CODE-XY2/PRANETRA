import React from "react";
import { Link } from "react-router-dom";
import { ArrowLeft, Lock, ShieldCheck } from "lucide-react";
import { CaremeshLogo } from "@/components/CaremeshLogo";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { BRAND_CONFIG } from "@/config/brand";
import { LanguageToggle, useLanguage } from "@/context/LanguageContext";
import { ThemeToggle } from "@/context/ThemeContext";

interface PolicySection {
  number: string;
  title: string;
  body: string;
}

const SECTIONS_EN: PolicySection[] = [
  {
    number: "01",
    title: "Introduction and Purpose of PRANETRA",
    body: "PRANETRA (SEE HEALTH. STAY AHEAD.) is a Health Hackathon 3.0 prototype built to demonstrate connected healthcare access, bed and emergency request coordination, and dispensary medicine inventory visibility across Patients, Hospitals, and Medical Dispensaries. It is a demonstration prototype and is not a substitute for professional medical advice, diagnosis, treatment, or official emergency services.",
  },
  {
    number: "02",
    title: "Information Collected and Handled",
    body: "Depending on your role, the platform stores: (a) Patient registration fields (full name, email address, mobile number, city/location, preferred language, optional emergency contact, accessibility notes, and registration mode); (b) Facility operator records (hospital/dispensary details, bed counts, department schedules, indicative service tariffs in INR, medicine batch/lot quantities, and expiry dates); and (c) Operational coordination data (bed requests, SOS coordination summaries and coordinates/landmarks, inter-facility referrals, supply requests, patient feedback, notifications, and compliance logs). Demo accounts and seeded hospitals use synthetic demonstration data.",
  },
  {
    number: "03",
    title: "Patient Data Privacy & Identity Minimisation",
    body: "PRANETRA practices data minimisation. Instead of collecting government-issued Aadhaar numbers, each registered patient is automatically assigned a random, non-Aadhaar platform identifier (Health ID, formatted as CM-XXXXXX). Patients should not enter real confidential medical records into this demonstration environment.",
  },
  {
    number: "04",
    title: "Data Storage and Database Security",
    body: "Persistent application data is stored in Supabase Managed PostgreSQL and accessed exclusively through the Python FastAPI backend using SQLAlchemy ORM and Alembic schema constraints. Database connection strings (DATABASE_URL), passwords, and signing keys remain strictly server-side in environment configuration and are never exposed in frontend JavaScript.",
  },
  {
    number: "05",
    title: "User Authentication and Role-Based Access Control",
    body: "User passwords are hashed using Argon2 (with bcrypt compatibility) via Passlib and are never stored in plaintext. Authenticated sessions use HTTP-only signed JWT session cookies (or bearer headers where applicable). Every protected API endpoint enforces strict role-based access control (RBAC) across Patient, Hospital, Dispensary, and Compliance Administrator roles.",
  },
  {
    number: "06",
    title: "Data Access and Authorised Personnel",
    body: "Patients can view only their own profile, notifications, bed requests, SOS requests, and linked referrals. Hospital operators can review bed requests, SOS requests, referrals, and supply requests relevant to hospital operations. Dispensary operators manage batch stock for their assigned dispensary and review incoming supply requests, while raw batch/lot identifiers remain hidden from external hospitals until pharmacist review. Compliance administrators review 48-hour hospital and 30-day dispensary verification logs and simulated penalty proposals. Sensitive administrative and workflow actions are recorded in audit_logs.",
  },
  {
    number: "07",
    title: "Consent and Responsible Data Handling",
    body: "During patient registration, explicit user consents (platform terms, coordination data sharing with selected hospitals, and emergency location sharing) are recorded in the user_consents table along with consent version and timestamp. Facility verification rules require human confirmation before bed admissions or medicine stock transfers take effect.",
  },
  {
    number: "08",
    title: "Notifications and Communication",
    body: "PRANETRA generates persistent in-app notifications scoped by user role and facility (such as bed confirmation updates, SOS acknowledgement statuses, dispensary supply requests, and 48-hour/30-day compliance verification reminders). No external SMS, WhatsApp, or automated emergency dispatch network is triggered by this prototype.",
  },
  {
    number: "09",
    title: "MediGrid Intelligence and Responsible AI Usage",
    body: "MediGrid Intelligence runs server-side in Python (using Pandas, NumPy, scikit-learn, and explainable rules) to rank affordable hospitals, detect bed capacity and supply gaps, strictly exclude expired medicine batches from transfer matches, compute 7-day statistical moving-average baselines, identify potential emergency receiving hospitals, and group patient feedback themes. Every MediGrid output explains the records analysed, data freshness, uncertainty/limitations, and requires human operator decision-making. It never diagnoses, prescribes, or autonomously dispatches ambulances.",
  },
  {
    number: "10",
    title: "Data Retention and Deletion",
    body: "Operational coordination records, audit logs, and compliance history are retained in the PostgreSQL database to preserve workflow traceability and data persistence across restarts during evaluation. Because this is a hackathon prototype, an automated self-service account erasure workflow is not currently implemented; data deletion or reset requests can be handled directly by the system administrator.",
  },
  {
    number: "11",
    title: "Third-Party Services and Integrations",
    body: "PRANETRA connects to Supabase Managed PostgreSQL for backend database hosting and loads interactive map tiles from OpenStreetMap (via Leaflet) and web typography from Google Fonts in the browser. It does not integrate with live government health registries, Aadhaar verification APIs, real 108/112 ambulance dispatch systems, or payment gateways.",
  },
  {
    number: "12",
    title: "Security Limitations and Prototype Disclaimer",
    body: "This application is a hackathon prototype using synthetic/demo data. While implemented controls include password hashing, HTTP-only cookies, RBAC, CORS restrictions, and audit logging, PRANETRA does NOT claim HIPAA compliance, ISO certification, NABH approval, external security audit certification, or production clinical readiness. Do not rely on this prototype for real medical emergencies—always contact local emergency services (108 / 112).",
  },
  {
    number: "13",
    title: "Contact and Privacy-Related Queries",
    body: "For questions regarding synthetic demonstration data, role access, or privacy practices in this Health Hackathon 3.0 prototype, please contact the PRANETRA project team or compliance administrator via the project documentation.",
  },
];

const SECTIONS_HI: PolicySection[] = [
  {
    number: "01",
    title: "परिचय और प्राणेत्र का उद्देश्य",
    body: "PRANETRA (स्वास्थ्य देखें। आगे रहें।) हेल्थ हैकथॉन 3.0 के लिए निर्मित एक प्रोटोटाइप प्लेटफ़ॉर्म है, जो रोगियों, अस्पतालों और चिकित्सा दवाखानों के बीच स्वास्थ्य सेवा खोज, बेड व आपातकालीन समन्वय, और दवा इन्वेंटरी दृश्यता को प्रदर्शित करता है। यह एक प्रदर्शन प्रोटोटाइप है और पेशेवर चिकित्सा सलाह, निदान, उपचार या वास्तविक आपातकालीन सेवाओं का विकल्प नहीं है।",
  },
  {
    number: "02",
    title: "संग्रहीत और संसाधित जानकारी",
    body: "आपकी भूमिका के अनुसार प्लेटफ़ॉर्म निम्नलिखित जानकारी सहेजता है: (क) रोगी पंजीकरण विवरण (पूरा नाम, ईमेल, मोबाइल नंबर, शहर/स्थान, पसंदीदा भाषा, वैकल्पिक आपातकालीन संपर्क और पंजीकरण प्रकार); (ख) सुविधा संचालक डेटा (अस्पताल/दवाखाना विवरण, बेड क्षमता, ओपीडी समय, अनुमानित सेवा शुल्क, दवा बैच मात्रा और समाप्ति तिथि); तथा (ग) समन्वय रिकॉर्ड (बेड अनुरोध, SOS समन्वय सारांश, रेफरल, आपूर्ति अनुरोध, रोगी प्रतिक्रिया, सूचनाएं और अनुपालन लॉग)। डेमो खातों और सुविधाओं में सिंथेटिक डेटा उपयोग होता है।",
  },
  {
    number: "03",
    title: "रोगी डेटा गोपनीयता और न्यूनतम पहचान",
    body: "प्राणेत्र डेटा न्यूनतमीकरण का पालन करता है। आधार नंबर एकत्र करने के बजाय प्रत्येक पंजीकृत रोगी को एक यादृच्छिक गैर-आधार पहचानकर्ता (Health ID, जैसे CM-XXXXXX) दिया जाता है। कृपया इस प्रोटोटाइप में वास्तविक गोपनीय चिकित्सा रिकॉर्ड दर्ज न करें।",
  },
  {
    number: "04",
    title: "डेटा भंडारण और डेटाबेस सुरक्षा",
    body: "डेटा Supabase Managed PostgreSQL में संग्रहीत होता है और केवल Python FastAPI बैकएंड द्वारा SQLAlchemy ORM तथा Alembic बाधाओं के माध्यम से एक्सेस किया जाता है। डेटाबेस कनेक्शन स्ट्रिंग (DATABASE_URL), पासवर्ड और साइनिंग कुंजी केवल सर्वर पर्यावरण में रहते हैं और फ्रंटएंड JavaScript में कभी उजागर नहीं होते।",
  },
  {
    number: "05",
    title: "उपयोगकर्ता प्रमाणीकरण और भूमिका-आधारित पहुँच (RBAC)",
    body: "उपयोगकर्ता पासवर्ड Passlib के माध्यम से Argon2/bcrypt से हैश किए जाते हैं और कभी भी सादे टेक्स्ट में सहेजे नहीं जाते। लॉगिन सत्र HTTP-only हस्ताक्षरित कुकीज़ का उपयोग करते हैं। प्रत्येक सुरक्षित API एंडपॉइंट रोगी, अस्पताल, दवाखाना और अनुपालन व्यवस्थापक भूमिकाओं की सख्त जांच करता है।",
  },
  {
    number: "06",
    title: "डेटा पहुँच और अधिकृत कर्मी",
    body: "रोगी केवल अपनी प्रोफ़ाइल, सूचनाएं, बेड अनुरोध, SOS अनुरोध और रेफरल देख सकते हैं। अस्पताल कर्मी अपने अस्पताल से संबंधित बेड, SOS और आपूर्ति अनुरोध देख सकते हैं। दवाखाना कर्मी अपने बैच स्टॉक की देखरेख करते हैं और फार्मासिस्ट समीक्षा तक बाहरी अस्पतालों से कच्चे लॉट नंबर छिपे रहते हैं। संवेदनशील कार्य audit_logs में दर्ज होते हैं।",
  },
  {
    number: "07",
    title: "सहमति और जिम्मेदार डेटा प्रबंधन",
    body: "रोगी पंजीकरण के समय प्लेटफ़ॉर्म शर्तों, अस्पताल समन्वय साझाकरण और आपातकालीन स्थान साझाकरण की सहमति user_consents तालिका में संस्करण और समय-मुद्रा के साथ दर्ज होती है। बेड पुष्टि या दवा ट्रांसफर के लिए मानवीय स्वीकृति अनिवार्य है।",
  },
  {
    number: "08",
    title: "सूचनाएं और संचार",
    body: "प्राणेत्र भूमिका और सुविधा के अनुसार इन-ऐप सूचनाएं उत्पन्न करता है (जैसे बेड पुष्टि, SOS स्थिति अपडेट, दवा आपूर्ति अनुरोध और 48-घंटे/30-दिन सत्यापन अनुस्मारक)। यह प्रोटोटाइप कोई बाहरी SMS या स्वचालित एम्बुलेंस डिस्पैच नहीं भेजता।",
  },
  {
    number: "09",
    title: "मेडीग्रिड इंटेलिजेंस और जिम्मेदार एआई उपयोग",
    body: "मेडीग्रिड इंटेलिजेंस बैकएंड में Python (Pandas, NumPy, scikit-learn और स्पष्ट नियमों) का उपयोग करके किफायती अस्पताल रैंकिंग, क्षमता व आपूर्ति अंतर पहचान (समाप्त बैच को बाहर रखते हुए), 7-दिवसीय सांख्यिकीय मांग आधाररेखा और प्रतिक्रिया विषय समूहन प्रदान करता है। यह कभी स्वचालित निदान या प्रिस्क्रिप्शन नहीं करता।",
  },
  {
    number: "10",
    title: "डेटा प्रतिधारण और विलोपन",
    body: "समन्वय रिकॉर्ड, ऑडिट लॉग और अनुपालन इतिहास मूल्यांकन के दौरान डेटा स्थिरता बनाए रखने के लिए PostgreSQL डेटाबेस में रखे जाते हैं। चूंकि यह एक हैकथॉन प्रोटोटाइप है, अभी स्वचालित स्व-सेवा खाता हटाने की सुविधा शामिल नहीं है; डेटा हटाने हेतु सिस्टम व्यवस्थापक से संपर्क किया जा सकता है।",
  },
  {
    number: "11",
    title: "तृतीय-पक्ष सेवाएं और एकीकरण",
    body: "यह प्रोटोटाइप डेटाबेस होस्टिंग के लिए Supabase PostgreSQL, मानचित्र टाइल्स के लिए OpenStreetMap (Leaflet) और फ़ॉन्ट्स के लिए Google Fonts का उपयोग करता है। इसमें कोई सरकारी आधार API, लाइव 108/112 एम्बुलेंस API या भुगतान गेटवे एकीकृत नहीं है।",
  },
  {
    number: "12",
    title: "सुरक्षा सीमाएं और प्रोटोटाइप अस्वीकरण",
    body: "यह एक सिंथेटिक/डेमो डेटा आधारित हैकथॉन प्रोटोटाइप है। हालांकि इसमें पासवर्ड हैशिंग, HTTP-only कुकीज़, RBAC, CORS और ऑडिट लॉग लागू हैं, PRANETRA किसी HIPAA, ISO, NABH या सरकारी नियामक प्रमाणन का दावा नहीं करता। वास्तविक चिकित्सा आपात स्थिति में हमेशा 108 या 112 पर संपर्क करें।",
  },
  {
    number: "13",
    title: "संपर्क और गोपनीयता संबंधी प्रश्न",
    body: "इस प्रोटोटाइप की गोपनीयता नीति, सिंथेटिक डेटा या भूमिका पहुँच से संबंधित किसी भी प्रश्न के लिए कृपया प्रोजेक्ट दस्तावेज़ीकरण के माध्यम से PRANETRA टीम या अनुपालन व्यवस्थापक से संपर्क करें।",
  },
];

export const PrivacyPolicyPage: React.FC = () => {
  const { lang, t } = useLanguage();
  const sections = lang === "hi" ? SECTIONS_HI : SECTIONS_EN;

  return (
    <div className="min-h-screen bg-[#F4F8FA] text-[#203342] flex flex-col">
      {/* Header matching extreme-left branding alignment */}
      <header className="sticky top-0 z-40 w-full border-b border-[#dce6ee] bg-white/95 backdrop-blur">
        <div className="flex w-full items-center justify-between gap-3 px-4 py-3 sm:px-6">
          <Link to="/" aria-label="PRANETRA Home" className="shrink-0">
            <CaremeshLogo />
          </Link>

          <div className="flex items-center gap-2 sm:gap-2.5">
            <ThemeToggle />
            <LanguageToggle />
            <Link to="/">
              <Button size="sm" variant="outline">
                <ArrowLeft className="h-4 w-4" />
                <span>{t("backToHome")}</span>
              </Button>
            </Link>
          </div>
        </div>
      </header>

      <main className="mx-auto w-full max-w-5xl flex-1 px-4 py-10 sm:px-6 space-y-8">
        {/* Hero Header */}
        <div className="rounded-2xl border border-[#cde0ec] bg-gradient-to-br from-[#FFFFFF] via-[#F4F8FA] to-[#E8F2F8] dark:from-[#0f1f2b] dark:via-[#112230] dark:to-[#152d3f] p-6 sm:p-8 shadow-sm">
          <div className="flex flex-wrap items-center gap-2.5">
            <Badge variant="teal">
              <ShieldCheck className="h-3.5 w-3.5" />
              <span>{lang === "hi" ? "पारदर्शी डेटा संचालन" : "Transparent Data Governance"}</span>
            </Badge>
            <Badge variant="outline">
              <Lock className="h-3 w-3" />
              <span>{lang === "hi" ? "हैकथॉन प्रोटोटाइप" : "Hackathon Prototype"}</span>
            </Badge>
          </div>

          <h1 className="mt-4 text-3xl font-extrabold text-[#12344A] sm:text-4xl">
            {lang === "hi" ? "गोपनीयता नीति" : "Privacy Policy"}
          </h1>
          <p className="mt-2.5 max-w-3xl text-sm leading-relaxed text-[#425767]">
            {lang === "hi"
              ? "यह दस्तावेज़ स्पष्ट रूप से बताता है कि PRANETRA प्रोटोटाइप में कौन-सा डेटा एकत्र किया जाता है, इसे कैसे सुरक्षित रखा जाता है, और वर्तमान प्रणाली की सीमाएं क्या हैं।"
              : "This Privacy Policy describes honestly what data PRANETRA handles, which security and role-access controls are currently implemented, and the boundaries of this Health Hackathon 3.0 prototype."}
          </p>
        </div>

        {/* All 13 Structured Sections */}
        <div className="grid grid-cols-1 gap-4">
          {sections.map((sec) => (
            <Card key={sec.number} className="border-[#dce6ee] hover:border-[#0D9488]/60 transition-colors">
              <CardHeader className="pb-2">
                <div className="flex items-center gap-3">
                  <span className="inline-flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-[#075E63] text-xs font-extrabold text-white">
                    {sec.number}
                  </span>
                  <CardTitle className="text-base sm:text-lg">{sec.title}</CardTitle>
                </div>
              </CardHeader>
              <CardContent className="pl-[3.25rem] text-sm leading-relaxed text-[#425767]">
                {sec.body}
              </CardContent>
            </Card>
          ))}
        </div>

        <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-[#dce6ee] bg-white p-5">
          <p className="text-xs text-[#54697a] max-w-2xl">
            {t("prototypeNotice", BRAND_CONFIG.prototypeBanner)}
          </p>
          <Link to="/">
            <Button variant="navy">
              <ArrowLeft className="h-4 w-4" />
              {t("backToHome")}
            </Button>
          </Link>
        </div>
      </main>

      <footer className="border-t border-[#dce6ee] bg-white py-6">
        <div className="mx-auto flex max-w-5xl flex-wrap items-center justify-between gap-4 px-4 text-xs text-[#54697a] sm:px-6">
          <span>© 2026 {BRAND_CONFIG.appName}. {BRAND_CONFIG.tagline}.</span>
          <Link to="/" className="font-semibold text-[#075E63] hover:underline">
            {t("backToHome")}
          </Link>
        </div>
      </footer>
    </div>
  );
};
