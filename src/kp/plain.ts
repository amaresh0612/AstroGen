export const HOUSE_MEANING: Record<number, string> = {
  1: "Self, body, and overall direction",
  2: "Family, speech, and savings",
  3: "Effort, siblings, and short travel",
  4: "Home, mother, and property",
  5: "Children, romance, and intelligence",
  6: "Work routine, service, and health strain",
  7: "Marriage and partnerships",
  8: "Shared resources, sudden change",
  9: "Fortune, father, dharma, long journeys",
  10: "Career, status, and public life",
  11: "Gains, friends, and fulfilment of wishes",
  12: "Expenses, foreign stay, and withdrawal",
};

export function verdictPlain(verdict: string): string {
  switch (verdict) {
    case "STRONG":
      return "Strong support in the chart";
    case "ACTIVE":
      return "Favourable indication";
    case "MODERATE":
      return "Moderate indication";
    case "MIXED":
      return "Mixed — timing matters";
    default:
      return "Weak support in the chart";
  }
}

export function formatDob(isoDate: string): string {
  const [y, m, d] = isoDate.split("-");
  if (!y || !m || !d) return isoDate;
  return `${d}/${m}/${y}`;
}

export function formatTob(hhmm: string): string {
  const [hStr, mStr] = hhmm.split(":");
  let h = Number(hStr);
  const m = mStr || "00";
  if (!Number.isFinite(h)) return hhmm;
  const mer = h >= 12 ? "PM" : "AM";
  const h12 = h % 12 === 0 ? 12 : h % 12;
  return `${h12}:${m} ${mer}`;
}
