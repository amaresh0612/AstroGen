import { DateTime } from "luxon";
import {
  DAYS_PER_YEAR,
  NAK_WIDTH,
  NAKSHATRAS,
  VIMSHOTTARI_ORDER,
  VIMSHOTTARI_YEARS,
} from "./constants";
import { norm360 } from "./math";

export interface Period {
  lord: string;
  start: string; // ISO
  end: string;
  years: number;
}

function toIso(dt: DateTime): string {
  return dt.toUTC().toFormat("yyyy-MM-dd'T'HH:mm:ss");
}

function fromIso(iso: string): DateTime {
  return DateTime.fromISO(iso, { zone: "utc" });
}

/** Subdivide a parent period into 9 Vimshottari children; pin last end to parent.end */
export function subdivide(
  lord: string,
  startIso: string,
  endIso: string,
  years: number,
): Period[] {
  const start = fromIso(startIso);
  const end = fromIso(endIso);
  const startIdx = VIMSHOTTARI_ORDER.indexOf(
    lord as (typeof VIMSHOTTARI_ORDER)[number],
  );
  const out: Period[] = [];
  let cursor = start;
  for (let i = 0; i < 9; i++) {
    const k = (startIdx + i) % 9;
    const childYears = years * (VIMSHOTTARI_YEARS[k] / 120);
    const childEnd =
      i === 8
        ? end
        : cursor.plus({ milliseconds: childYears * DAYS_PER_YEAR * 86400000 });
    out.push({
      lord: VIMSHOTTARI_ORDER[k],
      start: toIso(cursor),
      end: toIso(childEnd),
      years: childYears,
    });
    cursor = childEnd;
  }
  return out;
}

export function mahadashaTimeline(
  moonLon: number,
  birth: DateTime,
  horizonYears = 120,
): Period[] {
  const arc = norm360(moonLon);
  const nakIdx = Math.min(Math.floor(arc / NAK_WIDTH), 26);
  const nakLord = NAKSHATRAS[nakIdx][1];
  const startIdx = VIMSHOTTARI_ORDER.indexOf(
    nakLord as (typeof VIMSHOTTARI_ORDER)[number],
  );
  const nakFraction = (arc - nakIdx * NAK_WIDTH) / NAK_WIDTH;
  const firstBalance =
    VIMSHOTTARI_YEARS[startIdx] * (1 - nakFraction);

  const periods: Period[] = [];
  let cursor = birth.toUTC();
  const horizon = birth.plus({ years: horizonYears }).toUTC();

  let years = firstBalance;
  let idx = startIdx;
  while (cursor < horizon) {
    const end = cursor.plus({
      milliseconds: years * DAYS_PER_YEAR * 86400000,
    });
    const clamped = end > horizon ? horizon : end;
    periods.push({
      lord: VIMSHOTTARI_ORDER[idx],
      start: toIso(cursor),
      end: toIso(clamped),
      years,
    });
    cursor = clamped;
    idx = (idx + 1) % 9;
    years = VIMSHOTTARI_YEARS[idx];
  }
  return periods;
}

export function activePeriod(
  periods: Period[],
  at: DateTime,
): Period | null {
  const t = at.toUTC().toMillis();
  for (const p of periods) {
    const a = fromIso(p.start).toMillis();
    const b = fromIso(p.end).toMillis();
    if (t >= a && t < b) return p;
  }
  return periods[periods.length - 1] ?? null;
}

/** Balance of the birth mahadasha left from the Moon's nakshatra. */
export function dashaBalanceAtBirth(moonLon: number): {
  lord: string;
  years: number;
  months: number;
  days: number;
} {
  const arc = norm360(moonLon);
  const nakIdx = Math.min(Math.floor(arc / NAK_WIDTH), 26);
  const lord = NAKSHATRAS[nakIdx][1];
  const startIdx = VIMSHOTTARI_ORDER.indexOf(
    lord as (typeof VIMSHOTTARI_ORDER)[number],
  );
  const nakFraction = (arc - nakIdx * NAK_WIDTH) / NAK_WIDTH;
  const balanceYears = VIMSHOTTARI_YEARS[startIdx] * (1 - nakFraction);
  const totalDays = balanceYears * DAYS_PER_YEAR;
  const years = Math.floor(totalDays / DAYS_PER_YEAR);
  const afterYears = totalDays - years * DAYS_PER_YEAR;
  const monthDays = DAYS_PER_YEAR / 12;
  const months = Math.floor(afterYears / monthDays);
  const days = Math.floor(afterYears - months * monthDays);
  return { lord, years, months, days };
}

export function resolveVimshottari(
  moonLon: number,
  birth: DateTime,
  query: DateTime,
) {
  const mds = mahadashaTimeline(moonLon, birth);
  const md = activePeriod(mds, query) ?? mds[0];
  const ads = subdivide(md.lord, md.start, md.end, md.years);
  const ad = activePeriod(ads, query) ?? ads[0];
  const pds = subdivide(ad.lord, ad.start, ad.end, ad.years);
  const pd = activePeriod(pds, query) ?? pds[0];
  return { mds, md, ads, ad, pds, pd };
}
