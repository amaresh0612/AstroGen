import { PLANETS, SIGN_LORDS, type PlanetName } from "./constants";
import { houseFromLongitude } from "./math";

export interface PlanetPoint {
  longitude: number;
  sign: string;
  starLord: string;
  signLord: string;
  house: number;
  nakshatra?: string;
  subLord?: string;
}

export interface HousePoint {
  cuspDegree: number;
  sign: string;
  starLord: string;
  subLord: string;
}

const NODES = new Set(["Rahu", "Ketu"]);
const LEVEL_LABELS: Record<number, string> = {
  1: "In Star of Occupant",
  2: "Occupant",
  3: "In Star of Owner",
  4: "Owner",
};

function nodeAgents(
  node: string,
  planets: Record<string, PlanetPoint>,
): string[] {
  const ndata = planets[node];
  const agents: string[] = [];
  const signLord =
    ndata.signLord || SIGN_LORDS[ndata.sign as keyof typeof SIGN_LORDS] || "";
  if (signLord && !NODES.has(signLord)) agents.push(signLord);
  for (const q of PLANETS) {
    if (NODES.has(q) || agents.includes(q)) continue;
    if (ndata.sign && planets[q]?.sign === ndata.sign) agents.push(q);
  }
  return agents;
}

export type StrengthMap = Record<
  string,
  Record<number, { level: number; levelLabel: string; reasons: string[] }>
>;

/** Classical KP L1–L4 significator strength — mirrors analysis/significator_strength.py */
export function computeSignificatorStrength(
  planets: Record<string, PlanetPoint>,
  houses: Record<string, HousePoint>,
): StrengthMap {
  const owners: Record<number, string> = {};
  for (const [hStr, hdata] of Object.entries(houses)) {
    const h = Number(hStr);
    const owner = SIGN_LORDS[hdata.sign as keyof typeof SIGN_LORDS];
    if (owner) owners[h] = owner;
  }
  const ownedBy: Record<string, number[]> = {};
  for (const p of PLANETS) {
    ownedBy[p] = Object.entries(owners)
      .filter(([, o]) => o === p)
      .map(([h]) => Number(h))
      .sort((a, b) => a - b);
  }

  const occupied = (p: string): number | null => {
    const h = planets[p]?.house;
    return typeof h === "number" && h >= 1 && h <= 12 ? h : null;
  };

  const heldOcc: Record<string, Array<[number, string]>> = {};
  const heldOwn: Record<string, Array<[number, string]>> = {};
  for (const p of PLANETS) {
    const occ: Array<[number, string]> = occupied(p)
      ? [[occupied(p) as number, p]]
      : [];
    const own: Array<[number, string]> = ownedBy[p].map((h) => [h, p]);
    if (NODES.has(p)) {
      for (const a of nodeAgents(p, planets)) {
        if (occupied(a)) occ.push([occupied(a) as number, a]);
        for (const h of ownedBy[a] || []) own.push([h, a]);
      }
    }
    heldOcc[p] = occ;
    heldOwn[p] = own;
  }

  const result: StrengthMap = {};
  for (const p of PLANETS) {
    result[p] = {};
    const S = planets[p]?.starLord || "";
    const add = (h: number, level: number, reason: string) => {
      const cur = result[p][h];
      if (!cur || level < cur.level) {
        result[p][h] = {
          level,
          levelLabel: LEVEL_LABELS[level],
          reasons: [reason],
        };
      } else if (cur.level === level && !cur.reasons.includes(reason)) {
        cur.reasons.push(reason);
      }
    };

    for (const [h, who] of heldOcc[S] || []) {
      add(h, 1, `${S} occupies ${h} (star of ${p}; via ${who})`);
    }
    if (occupied(p)) {
      add(occupied(p) as number, 2, `${p} occupies house`);
    }
    for (const [h, who] of heldOwn[S] || []) {
      add(h, 3, `${S} owns house ${h} (star of ${p}; via ${who})`);
    }
    for (const h of ownedBy[p] || []) {
      add(h, 4, `${p} owns house ${h}`);
    }

    // Node self-agency inheritance at agents' levels
    if (NODES.has(p)) {
      for (const a of nodeAgents(p, planets)) {
        for (const [h, info] of Object.entries(result[a] || {})) {
          add(Number(h), info.level, `agency of ${a}`);
        }
      }
    }
  }
  return result;
}

export function significatorsFromStrength(
  strength: StrengthMap,
): Record<string, number[]> {
  const out: Record<string, number[]> = {};
  for (const p of PLANETS) {
    out[p] = Object.keys(strength[p] || {})
      .map(Number)
      .sort((a, b) => a - b);
  }
  return out;
}

export function assignHouses(
  planets: Record<string, PlanetPoint>,
  cuspDegrees: number[],
): Record<string, PlanetPoint> {
  const out: Record<string, PlanetPoint> = {};
  for (const [name, p] of Object.entries(planets)) {
    out[name] = {
      ...p,
      house: houseFromLongitude(p.longitude, cuspDegrees),
    };
  }
  return out;
}

export type { PlanetName };
