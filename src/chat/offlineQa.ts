import type { ChartPack } from "../kp/chart";
import { TOPIC_LABELS } from "../kp/constants";

function mentions(q: string, words: string[]): boolean {
  const s = q.toLowerCase();
  return words.some((w) => s.includes(w));
}

/** Deterministic offline KP Q&A grounded in the current chart pack. */
export function answerOffline(question: string, pack: ChartPack | null): string {
  if (!pack) {
    return "Please prepare a birth chart first. Then I can speak about the running dasha, career, marriage, wealth, and the ruling planets for today.";
  }
  const q = question.trim();
  if (!q) return "Ask about the running dasha, career, marriage, wealth, or today’s ruling planets.";

  const { dasha, rulingPlanets, promise, significators, planets, cuspalSublords } = pack;

  if (mentions(q, ["dasha", "bhukti", "antara", "md", "ad", "pd", "period"])) {
    return [
      "**Running dasha for this native**",
      `- Major period: **${dasha.md.lord}** (${dasha.md.start.slice(0, 10)} to ${dasha.md.end.slice(0, 10)})`,
      `- Bhukti: **${dasha.ad.lord}** (${dasha.ad.start.slice(0, 10)} to ${dasha.ad.end.slice(0, 10)})`,
      `- Antara: **${dasha.pd.lord}** (${dasha.pd.start.slice(0, 10)} to ${dasha.pd.end.slice(0, 10)})`,
      "",
      "These periods show when a matter can ripen. They are not a guarantee of a particular event.",
    ].join("\n");
  }

  if (mentions(q, ["ruling", "rp", "horary", "day lord"])) {
    return [
      "**Ruling planets for this moment**",
      `- Day lord: ${rulingPlanets.dayLord}`,
      `- Ascendant: sign lord ${rulingPlanets.ascSignLord}, star lord ${rulingPlanets.ascStarLord}, sub lord ${rulingPlanets.ascSubLord}`,
      `- Moon: sign lord ${rulingPlanets.moonSignLord}, star lord ${rulingPlanets.moonStarLord}, sub lord ${rulingPlanets.moonSubLord}`,
      `- Combined list: ${rulingPlanets.rpList.join(", ")}`,
      "",
      rulingPlanets.note,
    ].join("\n");
  }

  if (mentions(q, ["significator", "sig ", "abcd", "l1", "l2"])) {
    const lines = Object.entries(significators).map(
      ([p, hs]) => `- ${p}: houses ${hs.join(", ") || "—"}`,
    );
    return ["**KP Significators (houses signified)**", ...lines].join("\n");
  }

  if (mentions(q, ["csl", "cuspal", "cusp sub"])) {
    const lines = Object.entries(cuspalSublords).map(
      ([h, lord]) => `- House ${h} CSL: ${lord}`,
    );
    return ["**Cuspal Sublords**", ...lines].join("\n");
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
      return [
        `**${TOPIC_LABELS[row.topic] || row.label} — promise evidence**`,
        `- Verdict band: **${row.verdict}** (score ${row.score10}/10)`,
        `- Primary houses: ${row.primaryHouses.join(", ")}`,
        `- CSL support: ${row.cslScore}/3 · Dasha permission: ${row.dashaScore}/3 · Sig bonus: ${row.sigBonus}/2`,
        row.darkHouses.length
          ? `- Dark houses: ${row.darkHouses.join(", ")}`
          : "- No dark houses in the primary set",
        "",
        ...(row.notes.length ? row.notes.map((n) => `- Note: ${n}`) : []),
        "",
        "Score is evidence for interpretation only — not a prediction guarantee.",
      ].join("\n");
    }
  }

  if (mentions(q, ["moon", "lagna", "asc", "sun", "planet"])) {
    const moon = planets.Moon;
    const sun = planets.Sun;
    return [
      "**Key points from this pack**",
      `- Lagna cusp: ${pack.houses["1"].sign} ${pack.houses["1"].degree} · CSL ${pack.houses["1"].subLord}`,
      `- Moon: ${moon.sign} ${moon.degree} · ${moon.nakshatra} p${moon.pada} · star ${moon.starLord} · sub ${moon.subLord} · house ${moon.house}`,
      `- Sun: ${sun.sign} ${sun.degree} · house ${sun.house}`,
      `- Active dasha: ${dasha.md.lord}/${dasha.ad.lord}/${dasha.pd.lord}`,
    ].join("\n");
  }

  return [
    "I can answer from this chart pack about:",
    "- current **dasha / bhukti / antara**",
    "- **career / wealth / marriage / health / education / travel / property** promise scores",
    "- **significators**, **cuspal sublords**, **ruling planets**",
    "",
    `Active now: **${dasha.md.lord} / ${dasha.ad.lord} / ${dasha.pd.lord}**. Try asking “What is my career promise?”`,
  ].join("\n");
}
