import { DateTime } from "luxon";
import { PRIMARY_TOPICS } from "./constants";
import { dashaBalanceAtBirth, resolveVimshottari, type Period } from "./dasha";
import { annotateLongitude, houseFromLongitude } from "./math";
import { computeEphemeris } from "./ephemeris";
import { computeAllTopics, type TopicVerdict } from "./promise";
import {
  assignHouses,
  computeSignificatorStrength,
  significatorsFromStrength,
  type HousePoint,
  type PlanetPoint,
  type StrengthMap,
} from "./significators";
import { computeRulingPlanets, type RulingPlanets } from "./rulingPlanets";

export interface BirthInput {
  name: string;
  gender: string;
  date: string; // YYYY-MM-DD
  time: string; // HH:mm
  place: string;
  lat: number;
  lng: number;
  tz: string;
}

export interface ConsultInput {
  place: string;
  lat: number;
  lng: number;
  tz: string;
  /** Local date at the current city, YYYY-MM-DD. */
  date: string;
  /** Local clock time at the current city, HH:mm. */
  time: string;
}

export interface ChartPack {
  schemaVersion: string;
  generatedAt: string;
  birth: BirthInput;
  consult: ConsultInput;
  ayanamsa: number;
  transits: Record<
    string,
    { longitude: number; sign: string; nakshatra: string; starLord: string; subLord: string; house: number }
  >;
  source: "ephemeris" | "golden-fixture";
  planets: Record<string, PlanetPoint & { retrograde: boolean; degree: string; nakshatra: string; pada: number; subLord: string; subSubLord: string }>;
  houses: Record<string, HousePoint & { nakshatra: string; pada: number; subSubLord: string; degree: string }>;
  cuspalSublords: Record<string, string>;
  cuspDegrees: number[];
  significators: Record<string, number[]>;
  strength: StrengthMap;
  dasha: {
    md: Period;
    ad: Period;
    pd: Period;
    mds: Period[];
    ads: Period[];
    pds: Period[];
  };
  rulingPlanets: RulingPlanets;
  promise: TopicVerdict[];
  /** Consultation moment, local to the current city. */
  asOf: string;
  dashaBalance: { lord: string; years: number; months: number; days: number };
  ageYears: number;
}

function consultMoment(consult: ConsultInput): DateTime {
  const date =
    consult.date ||
    DateTime.now().setZone(consult.tz || "utc").toISODate() ||
    "";
  const time =
    consult.time ||
    DateTime.now().setZone(consult.tz || "utc").toFormat("HH:mm");
  const local = DateTime.fromISO(`${date}T${time}`, { zone: consult.tz });
  if (!local.isValid) {
    throw new Error(
      "Enter a valid date and time of consultation for the current city.",
    );
  }
  return local;
}

function ageOn(birthDate: string, asOfDate: string): number {
  const birth = DateTime.fromISO(birthDate);
  const asOf = DateTime.fromISO(asOfDate);
  if (!birth.isValid || !asOf.isValid) return 0;
  return Math.max(0, Math.floor(asOf.diff(birth, "years").years));
}

function buildFromSidereal(
  birth: BirthInput,
  planetLons: Record<string, { lon: number; retrograde: boolean }>,
  cuspDegrees: number[],
  ayanamsa: number,
  source: ChartPack["source"],
  consult: ConsultInput,
  query?: DateTime,
): ChartPack {
  const moment = query ?? consultMoment(consult);
  const stampedConsult: ConsultInput = {
    ...consult,
    date: moment.setZone(consult.tz).toISODate() || consult.date,
    time: moment.setZone(consult.tz).toFormat("HH:mm"),
  };
  let planetsRaw: Record<string, PlanetPoint> = {};
  for (const [name, { lon, retrograde }] of Object.entries(planetLons)) {
    const ann = annotateLongitude(lon);
    planetsRaw[name] = {
      longitude: ann.longitude,
      sign: ann.sign,
      starLord: ann.starLord,
      signLord: ann.signLord,
      house: 0,
      nakshatra: ann.nakshatra,
      subLord: ann.subLord,
    };
    void retrograde;
  }
  planetsRaw = assignHouses(planetsRaw, cuspDegrees);

  const houses: ChartPack["houses"] = {};
  const cuspalSublords: Record<string, string> = {};
  for (let i = 0; i < 12; i++) {
    const ann = annotateLongitude(cuspDegrees[i]);
    const key = String(i + 1);
    houses[key] = {
      cuspDegree: ann.longitude,
      sign: ann.sign,
      starLord: ann.starLord,
      subLord: ann.subLord,
      nakshatra: ann.nakshatra,
      pada: ann.pada,
      subSubLord: ann.subSubLord,
      degree: ann.degree,
    };
    cuspalSublords[key] = ann.subLord;
  }

  const strength = computeSignificatorStrength(
    planetsRaw,
    Object.fromEntries(
      Object.entries(houses).map(([k, v]) => [
        k,
        {
          cuspDegree: v.cuspDegree,
          sign: v.sign,
          starLord: v.starLord,
          subLord: v.subLord,
        },
      ]),
    ),
  );
  const significators = significatorsFromStrength(strength);

  const birthLocal = DateTime.fromISO(`${birth.date}T${birth.time}`, {
    zone: birth.tz,
  });
  const moonLon = planetsRaw.Moon.longitude;
  const dasha = resolveVimshottari(moonLon, birthLocal, moment);
  const dashaBalance = dashaBalanceAtBirth(moonLon);

  const planets: ChartPack["planets"] = {};
  for (const [name, p] of Object.entries(planetsRaw)) {
    const ann = annotateLongitude(p.longitude);
    planets[name] = {
      ...p,
      ...ann,
      house: p.house,
      retrograde: planetLons[name]?.retrograde ?? ["Rahu", "Ketu"].includes(name),
    };
  }

  const rulingPlanets = computeRulingPlanets(
    moment,
    stampedConsult.lat,
    stampedConsult.lng,
    stampedConsult.tz,
  );
  const nowEph = computeEphemeris(
    moment.toUTC(),
    stampedConsult.lat,
    stampedConsult.lng,
  );
  const transits: ChartPack["transits"] = {};
  for (const name of ["Jupiter", "Saturn", "Rahu", "Ketu", "Mars", "Sun", "Moon"] as const) {
    const lon = nowEph.planets[name].sidereal;
    const ann = annotateLongitude(lon);
    transits[name] = {
      longitude: ann.longitude,
      sign: ann.sign,
      nakshatra: ann.nakshatra,
      starLord: ann.starLord,
      subLord: ann.subLord,
      house: houseFromLongitude(lon, cuspDegrees),
    };
  }
  const promise = computeAllTopics(
    PRIMARY_TOPICS,
    cuspalSublords,
    significators,
    strength,
    dasha.md.lord,
    dasha.ad.lord,
    dasha.pd.lord,
  );

  return {
    schemaVersion: "static-web-3.0",
    generatedAt: DateTime.utc().toISO() || new Date().toISOString(),
    birth,
    consult: stampedConsult,
    ayanamsa,
    asOf: moment.setZone(stampedConsult.tz).toFormat("dd/MM/yyyy HH:mm"),
    dashaBalance,
    ageYears: ageOn(birth.date, stampedConsult.date),
    source,
    transits,
    planets,
    houses,
    cuspalSublords,
    cuspDegrees,
    significators,
    strength,
    dasha: {
      md: dasha.md,
      ad: dasha.ad,
      pd: dasha.pd,
      mds: dasha.mds,
      ads: dasha.ads,
      pds: dasha.pds,
    },
    rulingPlanets,
    promise,
  };
}

export function buildChart(birth: BirthInput, consult: ConsultInput): ChartPack {
  const birthLocal = DateTime.fromISO(`${birth.date}T${birth.time}`, {
    zone: birth.tz,
  });
  if (!birthLocal.isValid) {
    throw new Error(`Invalid birth date/time: ${birthLocal.invalidReason}`);
  }
  const birthUtc = birthLocal.toUTC();
  const eph = computeEphemeris(birthUtc, birth.lat, birth.lng);
  const planetLons: Record<string, { lon: number; retrograde: boolean }> = {};
  for (const [name, p] of Object.entries(eph.planets)) {
    planetLons[name] = { lon: p.sidereal, retrograde: p.retrograde };
  }
  return buildFromSidereal(
    birth,
    planetLons,
    eph.cuspsSidereal,
    eph.ayanamsa,
    "ephemeris",
    consult,
  );
}

/** Rebuild a chart pack from known Swiss-Ephemeris longitudes (parity / samples). */
export function buildChartFromGolden(input: {
  birth: BirthInput;
  ayanamsa?: number;
  planets: Record<
    string,
    { longitude: number; retrograde?: boolean }
  >;
  houses: Record<string, { cusp_degree: number }>;
  consult?: ConsultInput;
}): ChartPack {
  const cuspDegrees = Array.from({ length: 12 }, (_, i) =>
    Number(input.houses[String(i + 1)].cusp_degree),
  );
  const planetLons: Record<string, { lon: number; retrograde: boolean }> = {};
  for (const [name, p] of Object.entries(input.planets)) {
    planetLons[name] = {
      lon: p.longitude,
      retrograde: p.retrograde ?? ["Rahu", "Ketu"].includes(name),
    };
  }
  // Ensure houses from cusps for planets
  for (const name of Object.keys(planetLons)) {
    void houseFromLongitude(planetLons[name].lon, cuspDegrees);
  }
  return buildFromSidereal(
    input.birth,
    planetLons,
    cuspDegrees,
    input.ayanamsa ?? 23.75,
    "golden-fixture",
    input.consult ?? {
      place: input.birth.place,
      lat: input.birth.lat,
      lng: input.birth.lng,
      tz: input.birth.tz,
      date: "",
      time: "",
    },
  );
}
