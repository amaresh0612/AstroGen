import { EVENT_HOUSES, TOPIC_LABELS } from "./constants";
import type { StrengthMap } from "./significators";

export interface TopicVerdict {
  topic: string;
  label: string;
  primaryHouses: number[];
  score10: number;
  verdict: string;
  cslScore: number;
  dashaScore: number;
  sigBonus: number;
  darkHouses: number[];
  notes: string[];
}

function band(score: number): string {
  if (score >= 8) return "STRONG";
  if (score >= 6.5) return "ACTIVE";
  if (score >= 5) return "MODERATE";
  if (score >= 4) return "MIXED";
  return "WEAK";
}

/** Frozen 3-layer promise/denial score — mirrors analysis/promise_denial.py */
export function computePromiseDenial(
  topic: string,
  cuspalSublords: Record<string, string>,
  significators: Record<string, number[]>,
  strength: StrengthMap,
  mdLord: string,
  adLord: string,
  pdLord: string,
): TopicVerdict {
  const primary = EVENT_HOUSES[topic] || [];
  const n = Math.max(primary.length, 1);
  const notes: string[] = [];

  let cslHits = 0;
  for (const h of primary) {
    const csl = cuspalSublords[String(h)];
    if (csl && (significators[csl] || []).includes(h)) cslHits += 1;
  }
  const cslScore = (cslHits / n) * 3;

  const dashaLords = [mdLord, adLord, pdLord];
  let dashaHits = 0;
  for (const h of primary) {
    const covered = dashaLords.some((lord) => {
      const lvl = strength[lord]?.[h]?.level;
      return typeof lvl === "number" && lvl >= 1 && lvl <= 4;
    });
    if (covered) dashaHits += 1;
  }
  const dashaScore = (dashaHits / n) * 3;

  let sigBonus = 0;
  for (const h of primary) {
    for (const p of Object.keys(strength)) {
      const lvl = strength[p]?.[h]?.level;
      if (lvl && lvl <= 3) sigBonus += Math.max(0, 4 - lvl);
    }
  }
  sigBonus = Math.min(2, sigBonus);

  let pct10 = ((cslScore + dashaScore + sigBonus) / 8) * 10;
  const darkHouses: number[] = [];
  for (const h of primary) {
    const csl = cuspalSublords[String(h)];
    const cslOk = !!(csl && (significators[csl] || []).includes(h));
    const dashaOk = dashaLords.some((lord) => {
      const lvl = strength[lord]?.[h]?.level;
      return typeof lvl === "number" && lvl <= 4;
    });
    if (!cslOk && !dashaOk) darkHouses.push(h);
  }
  if (dashaHits === 0) {
    pct10 = Math.min(pct10, 4);
    notes.push("Zero dasha permission — score capped at 4.0");
  } else if (darkHouses.length) {
    pct10 = Math.min(pct10, 6);
    notes.push(`Dark houses ${darkHouses.join(",")}: score capped at 6.0`);
  }

  return {
    topic,
    label: TOPIC_LABELS[topic] || topic,
    primaryHouses: primary,
    score10: Math.round(pct10 * 100) / 100,
    verdict: band(pct10),
    cslScore: Math.round(cslScore * 100) / 100,
    dashaScore: Math.round(dashaScore * 100) / 100,
    sigBonus: Math.round(sigBonus * 100) / 100,
    darkHouses,
    notes,
  };
}

export function computeAllTopics(
  topics: readonly string[],
  cuspalSublords: Record<string, string>,
  significators: Record<string, number[]>,
  strength: StrengthMap,
  mdLord: string,
  adLord: string,
  pdLord: string,
): TopicVerdict[] {
  return topics.map((t) =>
    computePromiseDenial(
      t,
      cuspalSublords,
      significators,
      strength,
      mdLord,
      adLord,
      pdLord,
    ),
  );
}
