import golden from "../fixtures/golden_parity.json";
import chennai from "../fixtures/sample_chennai.json";
import type { BirthInput, ChartPack, ConsultInput } from "./chart";
import { DateTime } from "luxon";
import { buildChartFromGolden } from "./chart";
import { computeEphemeris } from "./ephemeris";

export interface SampleProfile {
  id: string;
  label: string;
  birth: BirthInput;
  consult: ConsultInput;
  pack: ChartPack;
}

function fromEntry(
  entry: {
    meta: Record<string, unknown>;
    ayanamsa: number | null;
    planets: Record<string, { longitude: number }>;
    houses: Record<string, { cusp_degree: number }>;
  },
  id: string,
  label: string,
  gender: string,
): SampleProfile {
  const meta = entry.meta;
  const birth: BirthInput = {
    name: id.startsWith("hyderabad")
      ? "Sample native (Hyderabad)"
      : "Sample native (Chennai)",
    gender,
    date: String(meta.dob).slice(0, 10),
    time: String(meta.tob).slice(0, 5),
    place: String(meta.place),
    lat: Number(meta.lat),
    lng: Number(meta.lng),
    tz: String(meta.tz_name),
  };
  const consult: ConsultInput = {
    place: birth.place,
    lat: birth.lat,
    lng: birth.lng,
    tz: birth.tz,
    date: "",
    time: "",
  };
  const birthUtc = DateTime.fromISO(`${birth.date}T${birth.time}`, {
    zone: birth.tz,
  }).toUTC();
  const motion = computeEphemeris(birthUtc, birth.lat, birth.lng);
  const pack = buildChartFromGolden({
    birth,
    consult,
    ayanamsa: entry.ayanamsa ?? undefined,
    planets: Object.fromEntries(
      Object.entries(entry.planets).map(([k, v]) => [
        k,
        {
          longitude: v.longitude,
          retrograde: motion.planets[k]?.retrograde ?? (k === "Rahu" || k === "Ketu"),
        },
      ]),
    ),
    houses: Object.fromEntries(
      Object.entries(entry.houses).map(([k, v]) => [
        k,
        { cusp_degree: v.cusp_degree },
      ]),
    ),
  });
  return { id, label, birth, consult, pack };
}

/** Demonstration charts for Indian birth places only. Fictional natives. */
export const SAMPLE_PROFILES: SampleProfile[] = [
  fromEntry(
    golden[0] as never,
    "hyderabad-1992",
    "Try a sample chart · Hyderabad",
    "Male",
  ),
  fromEntry(
    chennai as never,
    "chennai-1988",
    "Try a sample chart · Chennai",
    "Female",
  ),
];
