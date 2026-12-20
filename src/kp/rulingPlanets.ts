import { DateTime } from "luxon";
import { VARA_LORDS } from "./constants";
import { computeEphemeris } from "./ephemeris";
import { annotateLongitude } from "./math";

export interface RulingPlanets {
  dayLord: string;
  ascSignLord: string;
  ascStarLord: string;
  ascSubLord: string;
  moonSignLord: string;
  moonStarLord: string;
  moonSubLord: string;
  rpList: string[];
  asOf: string;
  note: string;
}

function uniquePreserve(items: string[]): string[] {
  const seen = new Set<string>();
  const out: string[] = [];
  for (const x of items) {
    if (!seen.has(x)) {
      seen.add(x);
      out.push(x);
    }
  }
  return out;
}

/** Horary / current-moment ruling planets (prediction location). */
export function computeRulingPlanets(
  at: DateTime,
  lat: number,
  lng: number,
  tz: string,
): RulingPlanets {
  const local = at.setZone(tz);
  const utc = local.toUTC();
  const eph = computeEphemeris(utc, lat, lng);
  const asc = annotateLongitude(eph.cuspsSidereal[0]);
  const moon = annotateLongitude(eph.planets.Moon.sidereal);
  // Luxon weekday: 1=Mon … 7=Sun → convert to Sunday=0
  const jsDow = local.weekday % 7; // Sun=0 when weekday=7
  const dayLord = VARA_LORDS[jsDow];

  const ordered = [
    dayLord,
    asc.signLord,
    asc.starLord,
    asc.subLord,
    moon.signLord,
    moon.starLord,
    moon.subLord,
  ];

  return {
    dayLord,
    ascSignLord: asc.signLord,
    ascStarLord: asc.starLord,
    ascSubLord: asc.subLord,
    moonSignLord: moon.signLord,
    moonStarLord: moon.starLord,
    moonSubLord: moon.subLord,
    rpList: uniquePreserve(ordered),
    asOf: local.toISO() || local.toString(),
    note: "Taken for the present moment at the consultation city — not silently from the birth place.",
  };
}
