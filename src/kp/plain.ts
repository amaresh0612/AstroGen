import { DateTime } from "luxon";
import type { ChartPack } from "./chart";
import type { TopicVerdict } from "./promise";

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

/** The house whose cuspal sub-lord is judged first for each life area. */
export const FOCUS_HOUSE: Record<string, number> = {
  career: 10,
  promotion: 10,
  job_change: 10,
  business: 10,
  marriage: 7,
  relationship: 7,
  children: 5,
  property: 4,
  travel: 9,
  travel_home: 4,
  foreign_settlement: 12,
  wealth: 2,
  expenses: 12,
  education: 5,
  health: 1,
  spirituality: 9,
};

/** Client-facing label. A high score is qualified when the main cusp is cautious. */
export function indicationLabel(
  verdict: string,
  focusSupported: boolean,
): string {
  if (!focusSupported && (verdict === "STRONG" || verdict === "ACTIVE")) {
    return "Supportive, with care on the main house";
  }
  return verdictPlain(verdict);
}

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

/** Parse a day/month/year date typed by the user into YYYY-MM-DD. */
export function parseDayMonthYear(text: string): string | null {
  const m = text.trim().match(/^(\d{1,2})[\/\-.](\d{1,2})[\/\-.](\d{4})$/);
  if (!m) return null;
  const day = Number(m[1]);
  const month = Number(m[2]);
  const year = Number(m[3]);
  const dt = DateTime.fromObject({ year, month, day });
  if (!dt.isValid || dt.day !== day || dt.month !== month || dt.year !== year) {
    return null;
  }
  return dt.toISODate();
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

/** Show a stored UTC dasha boundary as a calendar date in the birth timezone. */
export function formatPeriodDate(iso: string, tz: string): string {
  const dt = DateTime.fromISO(iso, { zone: "utc" }).setZone(tz);
  if (!dt.isValid) return iso.slice(0, 10);
  return dt.toFormat("dd/MM/yyyy");
}

export function ordinal(n: number): string {
  const v = n % 100;
  if (v >= 11 && v <= 13) return `${n}th`;
  switch (n % 10) {
    case 1:
      return `${n}st`;
    case 2:
      return `${n}nd`;
    case 3:
      return `${n}rd`;
    default:
      return `${n}th`;
  }
}

function houseList(houses: number[]): string {
  if (!houses.length) return "none";
  const labels = houses.map((h) => ordinal(h));
  if (labels.length === 1) return `the ${labels[0]} house`;
  return `the ${labels.slice(0, -1).join(", ")} and ${labels[labels.length - 1]} houses`;
}

function lordsForHouse(pack: ChartPack, house: number): string[] {
  return (["md", "ad", "pd"] as const)
    .map((key) => pack.dasha[key].lord)
    .filter((lord, idx, all) => all.indexOf(lord) === idx)
    .filter((lord) => (pack.significators[lord] || []).includes(house));
}

export interface LifeReading {
  lead: string;
  cuspal: string;
  timing: string;
  caution: string;
}

/** Plain consultation note grounded only in the computed chart pack. */
export function lifeReading(pack: ChartPack, row: TopicVerdict): LifeReading {
  const focus = FOCUS_HOUSE[row.topic] || row.primaryHouses[0] || 1;
  const csl = pack.cuspalSublords[String(focus)] || pack.houses[String(focus)]?.subLord;
  const cslHouses = csl ? pack.significators[csl] || [] : [];
  const cslSupportsFocus = cslHouses.includes(focus);
  const supported = row.primaryHouses.filter((h) => {
    const lord = pack.cuspalSublords[String(h)];
    return lord && (pack.significators[lord] || []).includes(h);
  });
  const open = row.primaryHouses.filter((h) => lordsForHouse(pack, h).length > 0);

  const headline = indicationLabel(row.verdict, cslSupportsFocus);
  const lead =
    row.topic === "health"
      ? `${headline} for vitality and daily strain. This is a soft note for discussion, not a medical diagnosis.`
      : `${headline}. This is chart support for discussion, not a promised event.`;

  const cuspal = !csl
    ? `The ${ordinal(focus)} house sub-lord is missing, so this area cannot be judged.`
    : cslSupportsFocus
      ? `Judge this first from the ${ordinal(focus)} house, which covers ${HOUSE_MEANING[focus]}. Its sub-lord is ${csl}, and ${csl} does signify that house, so the cusp supports the matter. Cusp support is present for ${supported.length} of ${row.primaryHouses.length} houses in this area (${houseList(supported)}).`
      : `Judge this first from the ${ordinal(focus)} house, which covers ${HOUSE_MEANING[focus]}. Its sub-lord is ${csl}, and ${csl} does not signify that house, so the main cusp is cautious. Other houses in this area still have cusp support: ${houseList(supported)}.`;

  const periodBits = (
    [
      ["major period", pack.dasha.md.lord],
      ["sub-period", pack.dasha.ad.lord],
      ["sub-sub period", pack.dasha.pd.lord],
    ] as const
  ).map(([name, lord]) => {
    const touched = row.primaryHouses.filter((h) =>
      (pack.significators[lord] || []).includes(h),
    );
    return touched.length
      ? `${lord} (${name}) touches ${houseList(touched)}`
      : `${lord} (${name}) does not touch these houses`;
  });

  const timing = open.length
    ? `Running periods: ${periodBits.join("; ")}. Because the periods touch ${houseList(open)}, timing for this area is open.`
    : `Running periods: ${periodBits.join("; ")}. The natal promise stays quiet until a connecting period arrives.`;

  let caution = "";
  if (row.darkHouses.length) {
    caution = `Take care with ${houseList(row.darkHouses)}. Neither the house sub-lord nor the running periods support ${row.darkHouses.length === 1 ? "it" : "them"} right now.`;
  } else if (csl && !cslSupportsFocus) {
    caution = `The overall indication can still be supportive when the other houses and the running periods connect. Read the ${ordinal(focus)} house with extra care.`;
  } else {
    caution = `Each house in this area is supported by its own sub-lord, a running period, or both.`;
  }

  return { lead, cuspal, timing, caution };
}
