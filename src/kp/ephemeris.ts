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

/**
 * True lunar ascending node (Rahu) in tropical ecliptic longitude.
 *
 * Matches Swiss Ephemeris `swe.TRUE_NODE` by taking the osculating ascending
 * node of the Moon's geocentric state in the true ecliptic of date (ECT).
 * Mean-node formulas disagree by up to ~1°56′ and flip KP sub-lords.
 */
export function trueNodeTropical(time: Astronomy.AstroTime): number {
  const state = Astronomy.GeoMoonState(time);
  const ecliptic = Astronomy.RotateState(
    Astronomy.Rotation_EQJ_ECT(time),
    state,
  );
  const hx = ecliptic.y * ecliptic.vz - ecliptic.z * ecliptic.vy;
  const hy = ecliptic.z * ecliptic.vx - ecliptic.x * ecliptic.vz;
  return norm360((Math.atan2(hx, -hy) * 180) / Math.PI);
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

function ramcAndObliquity(
  time: Astronomy.AstroTime,
  lng: number,
): { ramc: number; eps: number } {
  const gastDeg = Astronomy.SiderealTime(time) * 15;
  return {
    ramc: norm360(gastDeg + lng),
    eps: Astronomy.e_tilt(time).tobl,
  };
}

function ascendantTropical(ramc: number, lat: number, eps: number): number {
  const epsRad = (eps * Math.PI) / 180;
  const ramcRad = (ramc * Math.PI) / 180;
  const latRad = (lat * Math.PI) / 180;
  const y = Math.cos(ramcRad);
  const x = -(
    Math.sin(ramcRad) * Math.cos(epsRad) +
    Math.tan(latRad) * Math.sin(epsRad)
  );
  return norm360((Math.atan2(y, x) * 180) / Math.PI);
}

function mcTropical(ramc: number, eps: number): number {
  const epsRad = (eps * Math.PI) / 180;
  const ramcRad = (ramc * Math.PI) / 180;
  return norm360(
    (Math.atan2(Math.sin(ramcRad), Math.cos(ramcRad) * Math.cos(epsRad)) * 180) /
      Math.PI,
  );
}

function lonFromRa(ra: number, eps: number): number {
  const raRad = (ra * Math.PI) / 180;
  const epsRad = (eps * Math.PI) / 180;
  return norm360(
    (Math.atan2(Math.sin(raRad), Math.cos(raRad) * Math.cos(epsRad)) * 180) /
      Math.PI,
  );
}

/** Placidus intermediate cusp. Returns null when the latitude is circumpolar for that point. */
function placidusIntermediate(
  ramc: number,
  lat: number,
  eps: number,
  kind: "11" | "12" | "2" | "3",
): number | null {
  let ra =
    ramc + ({ "11": 30, "12": 60, "2": 120, "3": 150 }[kind] as number);
  let lon = lonFromRa(ra, eps);
  for (let i = 0; i < 40; i++) {
    lon = lonFromRa(ra, eps);
    const dec =
      (Math.asin(
        Math.sin((eps * Math.PI) / 180) * Math.sin((lon * Math.PI) / 180),
      ) *
        180) /
      Math.PI;
    const adArg =
      Math.tan((lat * Math.PI) / 180) * Math.tan((dec * Math.PI) / 180);
    if (!Number.isFinite(adArg) || Math.abs(adArg) > 1) return null;
    const ad = (Math.asin(adArg) * 180) / Math.PI;
    const dsa = 90 + ad;
    const nsa = 90 - ad;
    if (kind === "11") ra = norm360(ramc + dsa / 3);
    else if (kind === "12") ra = norm360(ramc + (2 * dsa) / 3);
    else if (kind === "2") ra = norm360(ramc + dsa + nsa / 3);
    else ra = norm360(ramc + dsa + (2 * nsa) / 3);
  }
  return lonFromRa(ra, eps);
}

function spanCusp(a: number, b: number, fraction: number): number {
  return norm360(a + (((b - a + 360) % 360) * fraction));
}

/**
 * Placidus cusps in tropical longitude.
 * Uses apparent sidereal time and true obliquity so the ascendant matches
 * Swiss Ephemeris within a small fraction of a degree.
 */
export function placidusCuspsTropical(
  time: Astronomy.AstroTime,
  lat: number,
  lng: number,
): number[] {
  const { ramc, eps } = ramcAndObliquity(time, lng);
  const asc = ascendantTropical(ramc, lat, eps);
  const mc = mcTropical(ramc, eps);
  const h11 = placidusIntermediate(ramc, lat, eps, "11");
  const h12 = placidusIntermediate(ramc, lat, eps, "12");
  const h2 = placidusIntermediate(ramc, lat, eps, "2");
  const h3 = placidusIntermediate(ramc, lat, eps, "3");
  const cusps = new Array(12).fill(0);
  cusps[0] = asc;
  cusps[9] = mc;
  cusps[6] = norm360(asc + 180);
  cusps[3] = norm360(mc + 180);
  cusps[10] = h11 ?? spanCusp(mc, asc, 1 / 3);
  cusps[11] = h12 ?? spanCusp(mc, asc, 2 / 3);
  cusps[1] = h2 ?? spanCusp(asc, cusps[3], 1 / 3);
  cusps[2] = h3 ?? spanCusp(asc, cusps[3], 2 / 3);
  cusps[4] = norm360(cusps[10] + 180);
  cusps[5] = norm360(cusps[11] + 180);
  cusps[7] = norm360(cusps[1] + 180);
  cusps[8] = norm360(cusps[2] + 180);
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
  const rahuTrop = trueNodeTropical(time);
  // Nodes always retrograde in KP presentation; true-node speed is also negative.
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

  const cuspsTropical = placidusCuspsTropical(time, lat, lng);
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
