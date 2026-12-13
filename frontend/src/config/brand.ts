/**
 * Centralized Branding & Design System Configuration for PRANETRA.
 * Update appName, tagline, colors, or disclaimers here to rebrand across the entire UI.
 */
export const BRAND_CONFIG = {
  appName: "PRANETRA",
  shortName: "PRANETRA",
  tagline: "SEE HEALTH. STAY AHEAD.",
  logoPath: "/pranetra-logo.jpg",
  logoAlt: "Pranetra — See Health. Stay Ahead.",
  engineName: "MediGrid Intelligence",
  eventName: "Health Hackathon 3.0",
  caremeshIdPrefix: "CM",
  heroHeadline: "Smarter Healthcare. Better Connected.",
  heroDescription:
    "A unified healthcare access, emergency coordination, and resource intelligence platform connecting patients, hospitals, and medical dispensaries through MediGrid Intelligence.",
  prototypeBanner:
    "Health Hackathon 3.0 Prototype • Synthetic demo data • Human-in-the-loop coordination (no automated clinical diagnosis, live ambulance dispatch, or automatic stock transfer).",
  colors: {
    deepTeal: "#075E63",
    primaryTeal: "#0D9488",
    navy: "#12344A",
    background: "#F4F8FA",
    white: "#FFFFFF",
    lightBlue: "#E8F2F8",
    lightGreen: "#E7F5EE",
    mainText: "#203342",
  },
  roles: {
    patient: {
      label: "Patient Portal",
      route: "/patient",
      description: "Accessible care discovery, affordable matching, bed requests, and SOS coordination.",
    },
    hospital: {
      label: "Hospital Portal",
      route: "/hospital",
      description: "Operational bed capacity, OPD schedules, emergency coordination, and MediGrid insights.",
    },
    dispensary: {
      label: "Dispensary Portal",
      route: "/dispensary",
      description: "Batch-level medicine inventory, expiry tracking, and verified hospital supply fulfillment.",
    },
  },
} as const;
