/**
 * Pure KP arithmetic — mirrors app.py / analysis/kp_constants.py.
 * Boundary rule for sublords: longitude exactly on a cut belongs to the EARLIER sub (<=).
 */
import {
  DAYS_PER_YEAR,
  NAK_WIDTH,
  NAKSHATRAS,
  PADA_WIDTH,
  SIGN_LORDS,
  SIGNS,
  type SignName,
  VIMSHOTTARI_ORDER,
  VIMSHOTTARI_TOTAL,
  VIMSHOTTARI_YEARS,
} from "./constants";

export function norm360(deg: number): number {
  const x = deg % 360;
  return x < 0 ? x + 360 : x;
}

export function signOf(lon: number): SignName {
  return SIGNS[Math.floor(norm360(lon) / 30) % 12];
}

export function signLordOf(lon: number): string {
  return SIGN_LORDS[signOf(lon)];
}

export function degInSign(lon: number): number {
  return norm360(lon) % 30;
}

export function formatDms(lon: number): string {
  const d = Math.floor(degInSign(lon));
  const mf = (degInSign(lon) - d) * 60;
  const m = Math.floor(mf);
  const s = Math.floor((mf - m) * 60);
  return `${d}°${m}'${s}"`;
}

export function getNakshatraAndPada(
  deg360: number,
): [string, string, number, number] {
  const arc = norm360(deg360);
  let nakIndex = Math.min(Math.floor(arc / NAK_WIDTH), 26);
  let [nakName, nakLord] = NAKSHATRAS[nakIndex];
  let inside = arc - nakIndex * NAK_WIDTH;
  const eps = 1e-6;
  if (inside + eps >= NAK_WIDTH) {
    inside = 0;
    nakIndex = Math.min(26, nakIndex + 1);
    [nakName, nakLord] = NAKSHATRAS[nakIndex];
  }
  let fraction = inside / PADA_WIDTH;
  if (Math.abs(Math.round(fraction) - fraction) <= eps / PADA_WIDTH) {
    fraction = Math.round(fraction);
  }
  let pada = Math.floor(fraction) + 1;
  pada = Math.max(1, Math.min(4, pada));
  return [nakName, nakLord, nakIndex, pada];
}

/** KP sublord — same as app.get_sublord_kp_standard / nak_star_sub */
export function getSublordKpStandard(deg360: number): string {
  const arc = norm360(deg360);
  const nakIdx = Math.min(Math.floor(arc / NAK_WIDTH), 26);
  const nakLord = NAKSHATRAS[nakIdx][1];
  const start = VIMSHOTTARI_ORDER.indexOf(
    nakLord as (typeof VIMSHOTTARI_ORDER)[number],
  );
  const insideMin = (arc - nakIdx * NAK_WIDTH) * 60;
  let cum = 0;
  for (let i = 0; i < 9; i++) {
    const k = (start + i) % 9;
    cum += (VIMSHOTTARI_YEARS[k] / VIMSHOTTARI_TOTAL) * 800;
    if (insideMin <= cum) return VIMSHOTTARI_ORDER[k];
  }
  return VIMSHOTTARI_ORDER[(start + 8) % 9];
}

export function nakStarSub(lon: number): [string, string, string] {
  const [nak, star] = getNakshatraAndPada(lon);
  return [nak, star, getSublordKpStandard(lon)];
}

/** Sub-Sub Lord: Vimshottari subdivision of the active sub arc. */
export function getSubSubLord(deg360: number): string {
  const arc = norm360(deg360);
  const nakIdx = Math.min(Math.floor(arc / NAK_WIDTH), 26);
  const nakLord = NAKSHATRAS[nakIdx][1];
  const start = VIMSHOTTARI_ORDER.indexOf(
    nakLord as (typeof VIMSHOTTARI_ORDER)[number],
  );
  const insideMin = (arc - nakIdx * NAK_WIDTH) * 60;
  let cum = 0;
  let subStart = 0;
  let subIdx = start;
  let subSpan = 0;
  for (let i = 0; i < 9; i++) {
    const k = (start + i) % 9;
    const span = (VIMSHOTTARI_YEARS[k] / VIMSHOTTARI_TOTAL) * 800;
    if (insideMin <= cum + span) {
      subIdx = k;
      subStart = cum;
      subSpan = span;
      break;
    }
    cum += span;
  }
  const intoSub = insideMin - subStart;
  let sslCum = 0;
  for (let i = 0; i < 9; i++) {
    const k = (subIdx + i) % 9;
    sslCum += (VIMSHOTTARI_YEARS[k] / VIMSHOTTARI_TOTAL) * subSpan;
    if (intoSub <= sslCum) return VIMSHOTTARI_ORDER[k];
  }
  return VIMSHOTTARI_ORDER[(subIdx + 8) % 9];
}

export function houseFromLongitude(lon: number, cusps: number[]): number {
  const L = norm360(lon);
  for (let i = 0; i < 12; i++) {
    const start = norm360(cusps[i]);
    const end = norm360(cusps[(i + 1) % 12]);
    if (start < end) {
      if (start <= L && L < end) return i + 1;
    } else if (L >= start || L < end) {
      return i + 1;
    }
  }
  return 1;
}

export function annotateLongitude(lon: number) {
  const [nakshatra, starLord, , pada] = getNakshatraAndPada(lon);
  const subLord = getSublordKpStandard(lon);
  const subSubLord = getSubSubLord(lon);
  const sign = signOf(lon);
  return {
    longitude: Math.round(norm360(lon) * 1e6) / 1e6,
    sign,
    degree: formatDms(lon),
    nakshatra,
    pada,
    starLord,
    subLord,
    subSubLord,
    signLord: SIGN_LORDS[sign],
  };
}

export function yearsToMs(years: number): number {
  return years * DAYS_PER_YEAR * 86400000;
}
