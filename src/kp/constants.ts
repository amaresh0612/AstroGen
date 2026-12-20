/** KP lookup tables — mirrored from analysis/kp_constants.py */

export const SIGNS = [
  "Aries",
  "Taurus",
  "Gemini",
  "Cancer",
  "Leo",
  "Virgo",
  "Libra",
  "Scorpio",
  "Sagittarius",
  "Capricorn",
  "Aquarius",
  "Pisces",
] as const;

export type SignName = (typeof SIGNS)[number];

export const SIGN_LORDS: Record<SignName, string> = {
  Aries: "Mars",
  Taurus: "Venus",
  Gemini: "Mercury",
  Cancer: "Moon",
  Leo: "Sun",
  Virgo: "Mercury",
  Libra: "Venus",
  Scorpio: "Mars",
  Sagittarius: "Jupiter",
  Capricorn: "Saturn",
  Aquarius: "Saturn",
  Pisces: "Jupiter",
};

export const NAKSHATRAS: ReadonlyArray<readonly [string, string]> = [
  ["Ashwini", "Ketu"],
  ["Bharani", "Venus"],
  ["Krittika", "Sun"],
  ["Rohini", "Moon"],
  ["Mrigashira", "Mars"],
  ["Ardra", "Rahu"],
  ["Punarvasu", "Jupiter"],
  ["Pushya", "Saturn"],
  ["Ashlesha", "Mercury"],
  ["Magha", "Ketu"],
  ["Purva Phalguni", "Venus"],
  ["Uttara Phalguni", "Sun"],
  ["Hasta", "Moon"],
  ["Chitra", "Mars"],
  ["Swati", "Rahu"],
  ["Vishakha", "Jupiter"],
  ["Anuradha", "Saturn"],
  ["Jyeshtha", "Mercury"],
  ["Mula", "Ketu"],
  ["Purva Ashadha", "Venus"],
  ["Uttara Ashadha", "Sun"],
  ["Shravana", "Moon"],
  ["Dhanishta", "Mars"],
  ["Shatabhisha", "Rahu"],
  ["Purva Bhadrapada", "Jupiter"],
  ["Uttara Bhadrapada", "Saturn"],
  ["Revati", "Mercury"],
];

export const VIMSHOTTARI_ORDER = [
  "Ketu",
  "Venus",
  "Sun",
  "Moon",
  "Mars",
  "Rahu",
  "Jupiter",
  "Saturn",
  "Mercury",
] as const;

export const VIMSHOTTARI_YEARS = [7, 20, 6, 10, 7, 18, 16, 19, 17] as const;
export const VIMSHOTTARI_TOTAL = 120;
export const DAYS_PER_YEAR = 365.25;
export const NAK_WIDTH = 360 / 27;
export const PADA_WIDTH = NAK_WIDTH / 4;

export const PLANETS = [
  "Sun",
  "Moon",
  "Mars",
  "Mercury",
  "Jupiter",
  "Venus",
  "Saturn",
  "Rahu",
  "Ketu",
] as const;

export type PlanetName = (typeof PLANETS)[number];

export const VARA_LORDS = [
  "Sun",
  "Moon",
  "Mars",
  "Mercury",
  "Jupiter",
  "Venus",
  "Saturn",
] as const;

export const EVENT_HOUSES: Record<string, number[]> = {
  career: [6, 10, 11],
  promotion: [2, 6, 10, 11],
  job_change: [3, 5, 9, 10, 12],
  business: [2, 7, 10, 11],
  marriage: [2, 7, 11],
  relationship: [5, 7, 11],
  children: [5, 11],
  property: [4, 11],
  travel: [3, 9, 12],
  travel_home: [3, 4, 9, 12],
  foreign_settlement: [4, 9, 12],
  wealth: [2, 6, 10, 11],
  expenses: [12],
  education: [4, 5, 9],
  health: [1, 6, 8],
  spirituality: [8, 9, 12],
};

export const TOPIC_LABELS: Record<string, string> = {
  career: "Career & Profession",
  promotion: "Promotion & Recognition",
  job_change: "Job / Employer Change",
  business: "Business / Self-Employment",
  marriage: "Marriage",
  relationship: "Relationship & Partnership",
  children: "Children",
  property: "Property",
  travel: "Travel",
  travel_home: "Travel Home / Family",
  foreign_settlement: "Foreign Settlement",
  wealth: "Wealth & Financial Gains",
  expenses: "Expenses & Outflow",
  education: "Education & Qualification",
  health: "Health (Soft Reference)",
  spirituality: "Spirituality & Inner Life",
};

export const PRIMARY_TOPICS = [
  "career",
  "wealth",
  "marriage",
  "relationship",
  "health",
  "education",
  "travel",
  "foreign_settlement",
  "property",
] as const;
