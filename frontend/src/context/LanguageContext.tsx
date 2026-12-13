import React, { createContext, useContext, useEffect, useState } from "react";

export type Language = "en" | "hi";

const LANG_STORAGE_KEY = "caremesh_lang";

export const TRANSLATIONS = {
  // Brand & Common
  brandTagline: { en: "SEE HEALTH. STAY AHEAD.", hi: "स्वास्थ्य देखें। आगे रहें।" },
  publicHome: { en: "Public Home", hi: "मुख्य पृष्ठ" },
  backToHome: { en: "Back to Home", hi: "मुख्य पृष्ठ पर लौटें" },
  signOut: { en: "Sign Out", hi: "लॉग आउट" },
  signIn: { en: "Sign In", hi: "साइन इन" },
  signInDemo: { en: "Sign In / Demo", hi: "साइन इन / डेमो" },
  getStarted: { en: "Get Started", hi: "शुरू करें" },
  cancel: { en: "Cancel", hi: "रद्द करें" },
  save: { en: "Save", hi: "सहेजें" },
  submit: { en: "Submit", hi: "जमा करें" },
  enter: { en: "Enter", hi: "प्रवेश करें" },
  loadingText: { en: "Loading...", hi: "लोड हो रहा है..." },
  processingText: { en: "Processing...", hi: "प्रक्रिया चल रही है..." },
  prototypeNotice: {
    en: "Hackathon Prototype • Synthetic demo data • Human verification required (no automated diagnosis, live ambulance dispatch, or automatic stock transfers).",
    hi: "हैकथॉन प्रोटोटाइप • सिंथेटिक डेमो डेटा • मानवीय सत्यापन आवश्यक (कोई स्वचालित निदान, लाइव एम्बुलेंस डिस्पैच या स्वचालित स्टॉक ट्रांसफर नहीं)।",
  },
  apiDocs: { en: "API Docs", hi: "एपीआई दस्तावेज़" },
  openPortal: { en: "Open Portal", hi: "पोर्टल खोलें" },

  // Portals & Roles
  patientPortal: { en: "Patient Portal", hi: "रोगी पोर्टल" },
  hospitalPortal: { en: "Hospital Hub", hi: "अस्पताल हब" },
  hospitalOpsTitle: { en: "Hospital Operations Portal", hi: "अस्पताल संचालन पोर्टल" },
  dispensaryPortal: { en: "Dispensary Hub", hi: "दवाखाना हब" },
  dispensaryOpsTitle: { en: "Dispensary Inventory & Supply Portal", hi: "दवाखाना इन्वेंटरी और आपूर्ति पोर्टल" },
  adminCompliance: { en: "Compliance Console", hi: "अनुपालन कंसोल" },
  adminPortalTitle: { en: "Platform Compliance & Accountability Console", hi: "प्लेटफ़ॉर्म अनुपालन और जवाबदेही कंसोल" },
  medigridActive: { en: "MediGrid Active", hi: "मेडीग्रिड सक्रिय" },

  // Freshness & Status
  recentlyVerified: { en: "Recently Verified", hi: "हाल ही में सत्यापित" },
  verificationOverdue: { en: "Verification Overdue", hi: "सत्यापन लंबित" },
  outdatedData: { en: "Unverified / Outdated", hi: "असत्यापित / पुराना डेटा" },
  hospitalLabel: { en: "HOSPITAL", hi: "अस्पताल" },
  dispensaryLabel: { en: "DISPENSARY", hi: "दवाखाना" },
  generalOpen: { en: "General Open", hi: "सामान्य बेड उपलब्ध" },
  icuOpen: { en: "ICU Open", hi: "आईसीयू उपलब्ध" },
  available: { en: "Available", hi: "उपलब्ध" },
  occupied: { en: "Occupied", hi: "भरे हुए" },
  lowStock: { en: "Low Stock", hi: "कम स्टॉक" },
  outOfStock: { en: "Out of Stock", hi: "स्टॉक समाप्त" },
  normal: { en: "Normal", hi: "सामान्य" },
  expiringSoon: { en: "Expiring Soon", hi: "जल्द समाप्त" },
  expired: { en: "Expired", hi: "समय-सीमा समाप्त" },

  // Landing Page
  heroHeadline: {
    en: "Smarter Healthcare. Better Connected.",
    hi: "स्मार्ट स्वास्थ्य सेवा। बेहतर जुड़ाव।",
  },
  heroDescription: {
    en: "A unified healthcare access, emergency coordination, and resource intelligence platform connecting patients, hospitals, and medical dispensaries.",
    hi: "रोगियों, अस्पतालों और चिकित्सा दवाखानों को जोड़ने वाला एकीकृत स्वास्थ्य पहुँच, आपातकालीन समन्वय और संसाधन इंटेलिजेंस प्लेटफ़ॉर्म।",
  },
  explorePlatform: { en: "Explore Platform", hi: "प्लेटफ़ॉर्म देखें" },
  humanInLoop: { en: "Human-in-the-Loop Coordination", hi: "मानव-नियंत्रित समन्वय" },
  nonAadhaarId: { en: "Privacy-First Health ID (CM)", hi: "गोपनीयता-प्रथम स्वास्थ्य आईडी (CM)" },
  livePreviewTitle: { en: "Connected Healthcare Portals", hi: "जुड़े हुए स्वास्थ्य पोर्टल" },
  livePreviewSub: {
    en: "Explore each role workspace with demonstration accounts",
    hi: "डेमो खातों के साथ प्रत्येक भूमिका का कार्यक्षेत्र देखें",
  },
  tryDemo: { en: "Try Demo", hi: "डेमो देखें" },
  openingText: { en: "Opening...", hi: "खुल रहा है..." },
  challengesBadge: { en: "Healthcare Challenges", hi: "स्वास्थ्य सेवा चुनौतियाँ" },
  challengesTitle: {
    en: "Why Healthcare Coordination Breaks Down",
    hi: "स्वास्थ्य सेवा समन्वय क्यों बाधित होता है",
  },
  challengesSub: {
    en: "Patients, hospitals, and dispensaries operate in disconnected silos—creating avoidable delays, unaffordable choices, and untracked shortages.",
    hi: "रोगी, अस्पताल और दवाखाने अलग-अलग काम करते हैं—जिससे देरी, महंगे विकल्प और दवाओं की कमी का पता नहीं चल पाता।",
  },
  ch1Title: { en: "Limited Healthcare Access", hi: "सीमित स्वास्थ्य सेवा पहुँच" },
  ch1Desc: {
    en: "Patients struggle to identify nearby hospitals with active departments and accessible care corridors.",
    hi: "रोगियों को सक्रिय विभागों और सुगम देखभाल वाले नजदीकी अस्पताल खोजने में कठिनाई होती है।",
  },
  ch2Title: { en: "Affordability Barriers", hi: "खर्च और सामर्थ्य की बाधाएँ" },
  ch2Desc: {
    en: "Opaque treatment costs leave families unable to compare indicative charges against their budget upfront.",
    hi: "अस्पष्ट शुल्क के कारण परिवार पहले से अपने बजट के अनुसार उपचार खर्च की तुलना नहीं कर पाते।",
  },
  ch3Title: { en: "Hospital Resource Shortages", hi: "अस्पताल संसाधनों की कमी" },
  ch3Desc: {
    en: "Disconnected bed & ICU census data leads to overcrowding at one hospital while nearby beds stay open.",
    hi: "बेड और आईसीयू डेटा जुड़ा न होने से एक अस्पताल में भीड़ रहती है जबकि पास के बेड खाली रहते हैं।",
  },
  ch4Title: { en: "Medicine Availability Gaps", hi: "दवा उपलब्धता की समस्या" },
  ch4Desc: {
    en: "Essential drugs run short in wards while valid non-expired batches sit untracked in nearby dispensaries.",
    hi: "वार्डों में आवश्यक दवाएं कम पड़ जाती हैं जबकि पास के दवाखानों में वैध बैच उपलब्ध होते हैं।",
  },
  ch5Title: { en: "Emergency Coordination Delays", hi: "आपातकालीन समन्वय में देरी" },
  ch5Desc: {
    en: "Critical minutes are lost locating emergency-capable facilities with verified open capacity.",
    hi: "सत्यापित खाली क्षमता वाले आपातकालीन केंद्र खोजने में महत्वपूर्ण समय नष्ट हो जाता है।",
  },
  solutionBadge: { en: "Unified Architecture", hi: "एकीकृत संरचना" },
  solutionTitle: {
    en: "Three Connected Portals. One Shared Intelligence Core.",
    hi: "तीन जुड़े पोर्टल। एक साझा इंटेलिजेंस कोर।",
  },
  solutionSub: {
    en: "Actions recorded in one portal synchronize across partner facilities so patients, hospitals, and dispensaries stay aligned.",
    hi: "एक पोर्टल में किए गए कार्य भागीदार केंद्रों में तुरंत समन्वित होते हैं ताकि रोगी, अस्पताल और दवाखाने जुड़े रहें।",
  },
  aiBadge: { en: "Intelligence Capabilities", hi: "इंटेलिजेंस क्षमताएं" },
  aiTitle: {
    en: "Six Explainable MediGrid Capabilities",
    hi: "मेडीग्रिड की छह स्पष्ट क्षमताएं",
  },
  aiSub: {
    en: "Every insight explains what was detected, which records were analysed, data freshness, uncertainty, and suggested operator actions.",
    hi: "प्रत्येक सुझाव यह स्पष्ट करता है कि क्या पाया गया, कौन-से रिकॉर्ड जांचे गए, डेटा ताजगी, सीमाएं और आवश्यक मानवीय कार्रवाई।",
  },
  cap1Title: { en: "1. Capacity Gap Intelligence", hi: "1. क्षमता अंतर इंटेलिजेंस" },
  cap1Desc: {
    en: "Monitors ward & ICU occupancy, bed requests, and active SOS pressure to highlight overloaded hospitals early.",
    hi: "भीड़ वाले अस्पतालों की समय रहते पहचान करने के लिए वार्ड और आईसीयू उपयोग व अनुरोधों की निगरानी करता है।",
  },
  cap2Title: { en: "2. Supply Gap Intelligence", hi: "2. आपूर्ति अंतर इंटेलिजेंस" },
  cap2Desc: {
    en: "Matches hospital shortages against dispensary stock while strictly excluding expired lots and requiring human review.",
    hi: "अस्पताल की कमी को दवाखाने के स्टॉक से मिलाता है, समाप्त बैच को बाहर रखता है और मानवीय जांच अनिवार्य करता है।",
  },
  cap3Title: { en: "3. Accessibility Gap Intelligence", hi: "3. पहुँच अंतर इंटेलिजेंस" },
  cap3Desc: {
    en: "Uses distance, active service schedules, and indicative INR tariffs to highlight underserved zones and affordable options.",
    hi: "दूरी, सेवा समय और अनुमानित शुल्क के आधार पर वंचित क्षेत्रों और किफायती विकल्पों की पहचान करता है।",
  },
  cap4Title: { en: "4. Demand-Supply Prediction", hi: "4. मांग-आपूर्ति पूर्वानुमान" },
  cap4Desc: {
    en: "Applies transparent 7-day moving averages and linear statistical baselines to historical demand with explicit limitations.",
    hi: "ऐतिहासिक डेटा पर 7-दिवसीय मूविंग एवरेज और सांख्यिकीय आधाररेखा लागू करता है व सीमाएं स्पष्ट दिखाता है।",
  },
  cap5Title: { en: "5. Emergency Coordination AI", hi: "5. आपातकालीन समन्वय एआई" },
  cap5Desc: {
    en: "Ranks emergency-capable facilities by proximity, reported capacity, and freshness—never diagnosing autonomously.",
    hi: "दूरी, उपलब्ध क्षमता और ताजगी के अनुसार आपातकालीन केंद्र सुझाता है—कभी स्वचालित निदान नहीं करता।",
  },
  cap6Title: { en: "6. Feedback Intelligence", hi: "6. प्रतिक्रिया इंटेलिजेंस" },
  cap6Desc: {
    en: "Groups patient feedback into waiting time, medicine availability, access, and affordability signals for improvement.",
    hi: "प्रतीक्षा समय, दवा उपलब्धता, पहुँच और खर्च जैसे प्रमुख मुद्दों की पहचान के लिए रोगी प्रतिक्रिया का विश्लेषण करता है।",
  },
  wfBadge: { en: "End-to-End Connected Flows", hi: "एंड-टू-एंड समन्वित प्रक्रियाएं" },
  wfTitle: {
    en: "How Information Flows Across PRANETRA",
    hi: "प्राणेत्र में सूचना प्रवाह कैसे काम करता है",
  },
  wfSub: {
    en: "Demonstrate three complete cross-portal coordination workflows backed by persistent database records.",
    hi: "स्थायी डेटाबेस रिकॉर्ड द्वारा समर्थित तीन पूर्ण क्रॉस-पोर्टल समन्वय प्रक्रियाओं का परीक्षण करें।",
  },
  privacyTitle: {
    en: "Privacy, Data Protection & Prototype Boundaries",
    hi: "गोपनीयता, डेटा सुरक्षा और प्रोटोटाइप सीमाएं",
  },
  privacySub: {
    en: "PRANETRA is built around data minimisation, transparent auditability, and honest prototype safeguards.",
    hi: "प्राणेत्र न्यूनतम डेटा संग्रह, पारदर्शी ऑडिट लॉग और स्पष्ट प्रोटोटाइप सुरक्षा नियमों पर आधारित है।",
  },

  // Auth Page
  signInTitle: { en: "Sign In to PRANETRA", hi: "प्राणेत्र में साइन इन करें" },
  registerTitle: { en: "Patient Account Registration", hi: "रोगी खाता पंजीकरण" },
  signInDesc: {
    en: "Access your Patient, Hospital, Dispensary, or Compliance Administrator workspace.",
    hi: "अपने रोगी, अस्पताल, दवाखाना या अनुपालन व्यवस्थापक कार्यक्षेत्र में प्रवेश करें।",
  },
  registerDesc: {
    en: "Automatically assigns a non-Aadhaar private PRANETRA Health ID (CM-XXXXXX).",
    hi: "गैर-आधार निजी प्राणेत्र स्वास्थ्य आईडी (CM-XXXXXX) स्वतः प्रदान की जाती है।",
  },
  emailLabel: { en: "Email Address", hi: "ईमेल पता" },
  passwordLabel: { en: "Password", hi: "पासवर्ड" },
  fullNameLabel: { en: "Full Name", hi: "पूरा नाम" },
  mobileLabel: { en: "Mobile Number", hi: "मोबाइल नंबर" },
  cityLabel: { en: "City / Location", hi: "शहर / स्थान" },
  regModeLabel: { en: "Registration Mode", hi: "पंजीकरण प्रकार" },
  regDigital: { en: "Self-Service Digital", hi: "स्व-सेवा डिजिटल" },
  regAssisted: { en: "Assisted Desk Registration", hi: "सहायता डेस्क पंजीकरण" },
  quickDemoTitle: { en: "Role-Based Quick Demo Login", hi: "भूमिका-आधारित त्वरित डेमो लॉगिन" },
  quickDemoBadge: { en: "Demo Accounts", hi: "डेमो खाते" },
  registerBtn: { en: "Register & Generate Health ID", hi: "पंजीकरण करें और आईडी प्राप्त करें" },

  // Patient Portal
  home: { en: "Home", hi: "होम" },
  findCare: { en: "Find Care & Map", hi: "स्वास्थ्य केंद्र और मानचित्र" },
  sos: { en: "SOS", hi: "आपातकाल" },
  sosHelp: { en: "SOS HELP", hi: "आपातकालीन मदद" },
  coordinateCare: { en: "Coordinate Care", hi: "सहायता समन्वय" },
  myRequests: { en: "My Requests", hi: "मेरे अनुरोध" },
  profileFeedback: { en: "Profile & Feedback", hi: "प्रोफ़ाइल और प्रतिक्रिया" },
  helloPrefix: { en: "Hello", hi: "नमस्ते" },
  findAffordableCare: { en: "Find Affordable Care", hi: "किफायती देखभाल खोजें" },
  viewMyRequests: { en: "View My Requests", hi: "मेरे अनुरोध देखें" },
  recentNotifications: { en: "Recent Notifications", hi: "हालिया सूचनाएं" },
  noNotifications: { en: "No notifications yet.", hi: "अभी कोई सूचना नहीं है।" },
  markRead: { en: "Mark read", hi: "पठित चिह्नित करें" },
  networkHospitals: { en: "Network Hospitals", hi: "नेटवर्क अस्पताल" },
  totalBedRequests: { en: "Total Bed Requests", hi: "कुल बेड अनुरोध" },
  confirmedBeds: { en: "Confirmed Beds", hi: "पुष्ट बेड" },
  activeSosAlerts: { en: "Active SOS Alerts", hi: "सक्रिय SOS अनुरोध" },
  allFacilities: { en: "All Facilities", hi: "सभी केंद्र" },
  hospitalsOnly: { en: "Hospitals", hi: "अस्पताल" },
  dispensariesOnly: { en: "Dispensaries", hi: "दवाखाने" },
  searchFacilities: { en: "Search", hi: "खोजें" },
  requestBed: { en: "Request Bed", hi: "बेड का अनुरोध करें" },
  affordableMatchingTitle: {
    en: "Affordable Healthcare Matching (MediGrid Intelligence)",
    hi: "किफायती स्वास्थ्य सेवा मिलान (मेडीग्रिड इंटेलिजेंस)",
  },
  requiredService: { en: "Required Service", hi: "आवश्यक सेवा" },
  budgetInr: { en: "Budget (INR)", hi: "बजट (रुपये)" },
  matchHospitalsBtn: { en: "Match Hospitals", hi: "अस्पताल खोजें" },
  verifiedOnlyLabel: { en: "Show verified facilities only", hi: "केवल सत्यापित केंद्र दिखाएं" },
  sosTitle: { en: "Initiate SOS Emergency Coordination", hi: "SOS आपातकालीन समन्वय शुरू करें" },
  sosSubmitBtn: { en: "Submit SOS Coordination Request", hi: "SOS समन्वय अनुरोध भेजें" },
  sosTrackerTitle: { en: "Live SOS Coordination Tracker", hi: "लाइव SOS समन्वय स्थिति" },
  bedRequestsHistory: { en: "Bed Requests History", hi: "बेड अनुरोध इतिहास" },
  referralsLinked: { en: "Inter-Hospital Referrals Linked to Your Account", hi: "आपके खाते से जुड़े रेफरल" },
  patientProfileTitle: { en: "Patient Profile & Accessibility Settings", hi: "रोगी प्रोफ़ाइल और सुगम्यता सेटिंग्स" },
  saveProfileBtn: { en: "Save Profile Changes", hi: "प्रोफ़ाइल सहेजें" },
  submitFeedbackTitle: { en: "Submit Facility Feedback", hi: "सुविधा प्रतिक्रिया दर्ज करें" },
  submitFeedbackBtn: { en: "Submit Feedback", hi: "प्रतिक्रिया भेजें" },

  // Hospital & Dispensary Sidebar + Common Sections
  dashboardTab: { en: "Dashboard", hi: "डैशबोर्ड" },
  bedManagementTab: { en: "Bed Management", hi: "बेड प्रबंधन" },
  departmentsTab: { en: "Departments & OPD", hi: "विभाग और ओपीडी" },
  patientRequestsTab: { en: "Patient Requests", hi: "रोगी अनुरोध" },
  emergencyCoordTab: { en: "Emergency Coordination", hi: "आपातकालीन समन्वय" },
  referralsTab: { en: "Referrals", hi: "रेफरल" },
  resourceMgmtTab: { en: "Resource Management", hi: "संसाधन प्रबंधन" },
  medicineReqTab: { en: "Medicine Requests", hi: "दवा अनुरोध" },
  medigridInsights: { en: "MediGrid Insights", hi: "मेडीग्रिड इंटेलिजेंस" },
  feedbackTab: { en: "Feedback", hi: "प्रतिक्रिया" },
  complianceTab: { en: "Compliance & Freshness", hi: "अनुपालन और ताजगी" },
  settingsTab: { en: "Settings", hi: "सेटिंग्स" },
  inventoryTab: { en: "Medicine Inventory", hi: "दवा इन्वेंटरी" },
  expiryTab: { en: "Expiry Tracking", hi: "समाप्ति निगरानी" },
  stockUpdatesTab: { en: "Stock Updates", hi: "स्टॉक अपडेट" },
  demandMonitoringTab: { en: "Demand Monitoring", hi: "मांग निगरानी" },
  hospitalReqTab: { en: "Hospital Requests", hi: "अस्पताल अनुरोध" },
  supplyCoordTab: { en: "Supply Coordination", hi: "आपूर्ति समन्वय" },
  analyticsTab: { en: "Analytics", hi: "विश्लेषण" },
  confirmBedBtn: { en: "Confirm Bed", hi: "बेड की पुष्टि करें" },
  rejectBtn: { en: "Reject", hi: "अस्वीकार करें" },
  acknowledgeSosBtn: { en: "Acknowledge SOS", hi: "SOS स्वीकार करें" },
  addMedicineBtn: { en: "Add Medicine Batch", hi: "नया दवा बैच जोड़ें" },
  verifyFulfillBtn: { en: "Verify & Fulfill Transfer", hi: "सत्यापित करें और आपूर्ति भेजें" },
  confirmVerifiedBtn: { en: "Confirm Verified Data Update", hi: "डेटा सत्यापन की पुष्टि करें" },
  runCheckNowBtn: { en: "Run Scheduled Check Now", hi: "अभी अनुपालन जांच चलाएं" },
} as const;

export type TranslationKey = keyof typeof TRANSLATIONS;

interface LanguageContextValue {
  lang: Language;
  setLang: (lang: Language) => void;
  t: (key: string, fallback?: string) => string;
}

const LanguageContext = createContext<LanguageContextValue | undefined>(undefined);

function getInitialLanguage(): Language {
  try {
    const saved = window.localStorage.getItem(LANG_STORAGE_KEY);
    if (saved === "hi" || saved === "en") return saved;
  } catch {
    // ignore storage errors
  }
  return "en";
}

export const LanguageProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [lang, setLangState] = useState<Language>(getInitialLanguage);

  useEffect(() => {
    document.documentElement.lang = lang;
    try {
      window.localStorage.setItem(LANG_STORAGE_KEY, lang);
    } catch {
      // ignore storage errors
    }
  }, [lang]);

  const setLang = (next: Language) => setLangState(next);

  const t = (key: string, fallback?: string) => {
    const entry = (TRANSLATIONS as Record<string, { en: string; hi: string }>)[key];
    if (entry) return entry[lang];
    return fallback ?? key;
  };

  return (
    <LanguageContext.Provider value={{ lang, setLang, t }}>
      {children}
    </LanguageContext.Provider>
  );
};

export function useLanguage() {
  const ctx = useContext(LanguageContext);
  if (!ctx) {
    return {
      lang: "en" as Language,
      setLang: () => {},
      t: (key: string, fallback?: string) =>
        (TRANSLATIONS as Record<string, { en: string; hi: string }>)[key]?.en ?? fallback ?? key,
    };
  }
  return ctx;
}

export const LanguageToggle: React.FC = () => {
  const { lang, setLang } = useLanguage();
  return (
    <div
      className="inline-flex items-center rounded-lg border border-[#cbd9e3] bg-white p-0.5 text-[11px] font-bold dark:border-[#2a4a60] dark:bg-[#152836]"
      role="group"
      aria-label="Language switch"
    >
      <button
        type="button"
        onClick={() => setLang("en")}
        className={`rounded-md px-2 py-1 transition ${
          lang === "en"
            ? "bg-[#075E63] text-white dark:bg-[#0D9488]"
            : "text-[#203342] hover:bg-[#E8F2F8] dark:text-[#d6e7f0] dark:hover:bg-[#1e3749]"
        }`}
      >
        EN
      </button>
      <button
        type="button"
        onClick={() => setLang("hi")}
        className={`rounded-md px-2 py-1 transition ${
          lang === "hi"
            ? "bg-[#075E63] text-white dark:bg-[#0D9488]"
            : "text-[#203342] hover:bg-[#E8F2F8] dark:text-[#d6e7f0] dark:hover:bg-[#1e3749]"
        }`}
      >
        हिंदी
      </button>
    </div>
  );
};
