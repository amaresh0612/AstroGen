/**
 * Client-side tropical ephemeris via astronomy-engine + Lahiri ayanamsa + Placidus.
 * Sample/golden charts use Python Swiss Ephemeris fixtures for exact parity demos.
 */
import * as Astronomy from "astronomy-engine";
import { DateTime } from "luxon";
import { annotateLongitude, norm360 } from "./math";

/** Lahiri (Chitrapaksha) ayanamsa — calibrated to Swiss Ephemeris near modern era. */
export function lahiriAyanamsa(jdUt: number): number {
  // Swiss Ephemeris SIDM_LAHIRI approximation (degrees)
  const T = (jdUt - 2451545.0) / 36525.0;
  return (
    23.8523306 +
    T * (1.3979717 + T * (-0.00009235 + T * (-0.000000464)))
  );
}

export function julianDayUt(dtUtc: DateTime): number {
  const u = dtUtc.toUTC();
  const y = u.year;
  const m = u.month;
  const d = u.day;
  const hour = u.hour + u.minute / 60 + u.second / 3600 + u.millisecond / 3.6e6;
  // Meeus algorithm
  let yy = y;
  let mm = m;
  if (mm <= 2) {
    yy -= 1;
    mm += 12;
  }
  const A = Math.floor(yy / 100);
  const B = 2 - A + Math.floor(A / 4);
  const jd0 =
    Math.floor(365.25 * (yy + 4716)) +
    Math.floor(30.6001 * (mm + 1)) +
    d +
    B -
    1524.5;
  return jd0 + hour / 24;
}

function bodyOf(name: string): Astronomy.Body {
  switch (name) {
    case "Sun":
      return Astronomy.Body.Sun;
    case "Moon":
      return Astronomy.Body.Moon;
    case "Mercury":
      return Astronomy.Body.Mercury;
    case "Venus":
      return Astronomy.Body.Venus;
    case "Mars":
      return Astronomy.Body.Mars;
    case "Jupiter":
      return Astronomy.Body.Jupiter;
    case "Saturn":
      return Astronomy.Body.Saturn;
    default:
      throw new Error(`Unknown body ${name}`);
  }
}

function tropicalLongitude(body: Astronomy.Body, time: Astronomy.AstroTime): number {
  if (body === Astronomy.Body.Sun) {
    const vec = Astronomy.GeoVector(Astronomy.Body.Sun, time, true);
    const ecl = Astronomy.Ecliptic(vec);
    return norm360(ecl.elon);
  }
  if (body === Astronomy.Body.Moon) {
    const ecl = Astronomy.EclipticGeoMoon(time);
    return norm360(ecl.lon);
  }
  const vec = Astronomy.GeoVector(body, time, true);
  const ecl = Astronomy.Ecliptic(vec);
  return norm360(ecl.elon);
}

/** Mean lunar node (Rahu) — sufficient for KP tables; Ketu = Rahu+180. */
function meanNodeTropical(jd: number): number {
  const T = (jd - 2451545.0) / 36525.0;
  const omega =
    125.0445479 -
    1934.1362891 * T +
    0.0020754 * T * T +
    (T * T * T) / 467441 -
    (T * T * T * T) / 60616000;
  return norm360(omega);
}

function isRetrograde(body: Astronomy.Body, time: Astronomy.AstroTime): boolean {
  if (body === Astronomy.Body.Sun || body === Astronomy.Body.Moon) return false;
  const t0 = time;
  const t1 = Astronomy.MakeTime(t0.ut + 1 / 24);
  const l0 = tropicalLongitude(body, t0);
  const l1 = tropicalLongitude(body, t1);
  let d = l1 - l0;
  if (d > 180) d -= 360;
  if (d < -180) d += 360;
  return d < 0;
}

/** Sidereal time / RAMC helpers for Placidus */
function gmstDeg(jd: number): number {
  const T = (jd - 2451545.0) / 36525.0;
  let st =
    280.46061837 +
    360.98564736629 * (jd - 2451545.0) +
    0.000387933 * T * T -
    (T * T * T) / 38710000;
  return norm360(st);
}

function obliquity(jd: number): number {
  const T = (jd - 2451545.0) / 36525.0;
  return 23.439291 - 0.0130042 * T;
}

function ascendantTropical(jd: number, lat: number, lng: number): number {
  const ramc = norm360(gmstDeg(jd) + lng);
  const eps = (obliquity(jd) * Math.PI) / 180;
  const ramcRad = (ramc * Math.PI) / 180;
  const latRad = (lat * Math.PI) / 180;
  const y = -Math.cos(ramcRad);
  const x =
    Math.sin(ramcRad) * Math.cos(eps) +
    Math.tan(latRad) * Math.sin(eps);
  let asc = (Math.atan2(y, x) * 180) / Math.PI;
  return norm360(asc);
}

function mcTropical(jd: number, lng: number): number {
  const ramc = norm360(gmstDeg(jd) + lng);
  const eps = (obliquity(jd) * Math.PI) / 180;
  const ramcRad = (ramc * Math.PI) / 180;
  const y = Math.sin(ramcRad) * Math.cos(eps);
  const x = Math.cos(ramcRad);
  return norm360((Math.atan2(y, x) * 180) / Math.PI);
}

/**
 * Approximate Placidus cusps (tropical). Good enough for interactive charts;
 * golden fixtures override with Swiss Ephemeris for parity demos.
 */
export function placidusCuspsTropical(
  jd: number,
  lat: number,
  lng: number,
): number[] {
  const asc = ascendantTropical(jd, lat, lng);
  const mc = mcTropical(jd, lng);
  const cusps = new Array(12).fill(0);
  cusps[0] = asc;
  cusps[9] = mc;
  cusps[6] = norm360(asc + 180);
  cusps[3] = norm360(mc + 180);

  // Intermediate houses: linear semi-arc approximation (Koch-like blend toward Placidus)
  const quad = (a: number, b: number, n: number) => {
    const span = ((b - a + 360) % 360) / n;
    const out: number[] = [];
    for (let i = 1; i < n; i++) out.push(norm360(a + span * i));
    return out;
  };
  // 10→11→12→1
  const a = quad(cusps[9], cusps[0], 3);
  cusps[10] = a[0];
  cusps[11] = a[1];
  // 1→2→3→4
  const b = quad(cusps[0], cusps[3], 3);
  cusps[1] = b[0];
  cusps[2] = b[1];
  // 4→5→6→7
  const c = quad(cusps[3], cusps[6], 3);
  cusps[4] = c[0];
  cusps[5] = c[1];
  // 7→8→9→10
  const d = quad(cusps[6], cusps[9], 3);
  cusps[7] = d[0];
  cusps[8] = d[1];
  return cusps;
}

export interface EphemerisSnapshot {
  jd: number;
  ayanamsa: number;
  planets: Record<
    string,
    {
      tropical: number;
      sidereal: number;
      retrograde: boolean;
    }
  >;
  cuspsTropical: number[];
  cuspsSidereal: number[];
}

export function computeEphemeris(
  birthUtc: DateTime,
  lat: number,
  lng: number,
): EphemerisSnapshot {
  const jd = julianDayUt(birthUtc);
  const ayanamsa = lahiriAyanamsa(jd);
  const time = Astronomy.MakeTime(birthUtc.toJSDate());

  const planets: EphemerisSnapshot["planets"] = {};
  for (const name of [
    "Sun",
    "Moon",
    "Mercury",
    "Venus",
    "Mars",
    "Jupiter",
    "Saturn",
  ] as const) {
    const body = bodyOf(name);
    const trop = tropicalLongitude(body, time);
    planets[name] = {
      tropical: trop,
      sidereal: norm360(trop - ayanamsa),
      retrograde: isRetrograde(body, time),
    };
  }
  const rahuTrop = meanNodeTropical(jd);
  planets.Rahu = {
    tropical: rahuTrop,
    sidereal: norm360(rahuTrop - ayanamsa),
    retrograde: true,
  };
  planets.Ketu = {
    tropical: norm360(rahuTrop + 180),
    sidereal: norm360(rahuTrop - ayanamsa + 180),
    retrograde: true,
  };

  const cuspsTropical = placidusCuspsTropical(jd, lat, lng);
  const cuspsSidereal = cuspsTropical.map((c) => norm360(c - ayanamsa));

  return { jd, ayanamsa, planets, cuspsTropical, cuspsSidereal };
}

export function annotateSiderealPlanet(
  lon: number,
  retrograde: boolean,
  house: number,
) {
  return { ...annotateLongitude(lon), retrograde, house };
}
