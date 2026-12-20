import type { ChartPack } from "../kp/chart";
import { TOPIC_LABELS } from "../kp/constants";
import {
  formatDob,
  formatPeriodDate,
  formatTob,
  lifeReading,
} from "../kp/plain";

function mentions(q: string, words: string[]): boolean {
  const s = q.toLowerCase();
  return words.some((w) => s.includes(w));
}

/** Deterministic offline KP Q&A grounded in the current chart pack. */
export function answerOffline(question: string, pack: ChartPack | null): string {
  if (!pack) {
    return "Please prepare a birth chart first. Then I can speak about the running periods, career, marriage, wealth, and the ruling planets for the consultation.";
  }
  const q = question.trim();
  if (!q) {
    return "Ask about the running periods, career, marriage, wealth, or the ruling planets for this consultation.";
  }

  const { dasha, rulingPlanets, promise, significators, planets, cuspalSublords } = pack;
  const tz = pack.birth.tz;

  if (mentions(q, ["dasha", "bhukti", "antara", "md", "ad", "pd", "period"])) {
    return [
      "**Running periods for this native**",
      `- Major period: **${dasha.md.lord}** (${formatPeriodDate(dasha.md.start, tz)} to ${formatPeriodDate(dasha.md.end, tz)})`,
      `- Sub-period: **${dasha.ad.lord}** (${formatPeriodDate(dasha.ad.start, tz)} to ${formatPeriodDate(dasha.ad.end, tz)})`,
      `- Sub-sub period: **${dasha.pd.lord}** (${formatPeriodDate(dasha.pd.start, tz)} to ${formatPeriodDate(dasha.pd.end, tz)})`,
      "",
      `Balance of the birth major period: ${pack.dashaBalance.lord} ${pack.dashaBalance.years} years, ${pack.dashaBalance.months} months, ${pack.dashaBalance.days} days.`,
      "",
      "These periods show when a matter can ripen. They are not a guarantee of a particular event.",
    ].join("\n");
  }

  if (mentions(q, ["ruling", "rp", "horary", "day lord"])) {
    return [
      "**Ruling planets for this consultation**",
      `- When: ${formatDob(pack.consult.date)} at ${formatTob(pack.consult.time)}, ${pack.consult.place}`,
      `- Day lord: ${rulingPlanets.dayLord}`,
      `- Ascendant: sign lord ${rulingPlanets.ascSignLord}, star lord ${rulingPlanets.ascStarLord}, sub lord ${rulingPlanets.ascSubLord}`,
      `- Moon: sign lord ${rulingPlanets.moonSignLord}, star lord ${rulingPlanets.moonStarLord}, sub lord ${rulingPlanets.moonSubLord}`,
      `- Combined list: ${rulingPlanets.rpList.join(", ")}`,
      "",
      "These planets are taken for the current city, not for the birth place.",
    ].join("\n");
  }

  if (mentions(q, ["significator", "sig ", "abcd", "l1", "l2"])) {
    const lines = Object.entries(significators).map(
      ([p, hs]) => `- ${p} can give houses ${hs.join(", ") || "—"}`,
    );
    return ["**Planets and the houses they can give**", ...lines].join("\n");
  }

  if (mentions(q, ["csl", "cuspal", "cusp sub"])) {
    const lines = Object.entries(cuspalSublords).map(
      ([h, lord]) => `- House ${h} cuspal sub-lord: ${lord}`,
    );
    return ["**Cuspal sub-lords**", ...lines].join("\n");
  }

  const topicMap: Array<[string[], string]> = [
    [["career", "job", "profession", "promotion"], "career"],
    [["wealth", "money", "finance", "income", "gain"], "wealth"],
    [["marriage", "spouse", "wedding"], "marriage"],
    [["relationship", "partner", "love", "romance"], "relationship"],
    [["health", "illness", "body"], "health"],
    [["education", "study", "college"], "education"],
    [["travel", "foreign", "abroad", "overseas"], "travel"],
    [["property", "home", "house", "real estate"], "property"],
  ];
  for (const [words, topic] of topicMap) {
    if (mentions(q, words)) {
      const row =
        promise.find((p) => p.topic === topic) ||
        promise.find((p) => p.topic === "foreign_settlement" && topic === "travel");
      if (!row) break;
      const reading = lifeReading(pack, row);
      return [
        `**${TOPIC_LABELS[row.topic] || row.label}**`,
        reading.lead,
        reading.cuspal,
        reading.timing,
        reading.caution,
      ].join("\n\n");
    }
  }

  if (mentions(q, ["moon", "lagna", "asc", "sun", "planet", "birth"])) {
    const moon = planets.Moon;
    const sun = planets.Sun;
    return [
      "**Birth particulars from this chart**",
      `- Date of birth: ${formatDob(pack.birth.date)} · Time of birth: ${formatTob(pack.birth.time)} · Place of birth: ${pack.birth.place}`,
      `- Age at consultation: ${pack.ageYears} years`,
      `- Lagna: ${pack.houses["1"].sign}, cuspal sub-lord ${pack.houses["1"].subLord}`,
      `- Moon: ${moon.sign}, ${moon.nakshatra} pada ${moon.pada}, star lord ${moon.starLord}, sub lord ${moon.subLord}, house ${moon.house}`,
      `- Sun: ${sun.sign}, house ${sun.house}`,
      `- Running periods: ${dasha.md.lord} / ${dasha.ad.lord} / ${dasha.pd.lord}`,
    ].join("\n");
  }

  return [
    "I can answer from this chart about:",
    "- the running major period, sub-period, and sub-sub period",
    "- career, wealth, marriage, health, education, travel, and property",
    "- which planets can give which houses, the cuspal sub-lords, and the ruling planets",
    "",
    `Running now: **${dasha.md.lord} / ${dasha.ad.lord} / ${dasha.pd.lord}**. Try asking “How does the chart look for career?”`,
  ].join("\n");
}
