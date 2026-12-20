import golden from "../fixtures/golden_parity.json";
import type { BirthInput } from "./chart";
import { buildChartFromGolden, type ChartPack } from "./chart";

export interface SampleProfile {
  id: string;
  label: string;
  birth: BirthInput;
  pack: ChartPack;
}

function fromGolden(entry: (typeof golden)[number], id: string, label: string): SampleProfile {
  const meta = entry.meta;
  const birth: BirthInput = {
    name: String(meta.name),
    date: String(meta.dob).slice(0, 10),
    time: String(meta.tob).slice(0, 5),
    place: String(meta.place),
    lat: Number(meta.lat),
    lng: Number(meta.lng),
    tz: String(meta.tz_name),
  };
  const pack = buildChartFromGolden({
    birth,
    ayanamsa: entry.ayanamsa ?? undefined,
    planets: Object.fromEntries(
      Object.entries(entry.planets).map(([k, v]) => [
        k,
        { longitude: v.longitude, retrograde: k === "Rahu" || k === "Ketu" },
      ]),
    ),
    houses: Object.fromEntries(
      Object.entries(entry.houses).map(([k, v]) => [
        k,
        { cusp_degree: v.cusp_degree },
      ]),
    ),
  });
  return { id, label, birth, pack };
}

export const SAMPLE_PROFILES: SampleProfile[] = [
  fromGolden(golden[0], "hyderabad-1992", "Sample A · Hyderabad 1992"),
  fromGolden(golden[1], "london-1985", "Sample B · London 1985"),
];
