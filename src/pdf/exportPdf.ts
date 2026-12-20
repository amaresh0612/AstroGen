import { jsPDF } from "jspdf";
import autoTable from "jspdf-autotable";
import type { ChartPack } from "../kp/chart";
import { PLANETS } from "../kp/constants";
import {
  formatDob,
  formatPeriodDate,
  formatTob,
  HOUSE_MEANING,
  FOCUS_HOUSE,
  indicationLabel,
  lifeReading,
} from "../kp/plain";

export function downloadKpPdf(pack: ChartPack): void {
  const doc = new jsPDF({ unit: "pt", format: "a4" });
  const margin = 40;
  let y = 48;

  doc.setFont("helvetica", "bold");
  doc.setFontSize(16);
  doc.text("AstroGen  ·  KP Consultation Report", margin, y);
  y += 20;
  doc.setFont("helvetica", "normal");
  doc.setFontSize(10);
  doc.text(
    `${pack.birth.name}${pack.birth.gender ? "  ·  " + pack.birth.gender : ""}`,
    margin,
    y,
  );
  y += 14;
  doc.text(
    `Date of birth: ${formatDob(pack.birth.date)}    Time of birth: ${formatTob(pack.birth.time)}    Age: ${pack.ageYears}`,
    margin,
    y,
  );
  y += 14;
  doc.text(`Place of birth: ${pack.birth.place}`, margin, y);
  y += 14;
  doc.text(
    `Consultation: ${formatDob(pack.consult.date)} ${formatTob(pack.consult.time)} at ${pack.consult.place}`,
    margin,
    y,
  );
  y += 14;
  doc.text(
    `Dasha balance at birth: ${pack.dashaBalance.lord} ${pack.dashaBalance.years}y ${pack.dashaBalance.months}m ${pack.dashaBalance.days}d`,
    margin,
    y,
  );
  y += 14;
  doc.text(
    `Lagna: ${pack.houses["1"].sign}    Moon: ${pack.planets.Moon.sign}, ${pack.planets.Moon.nakshatra} pada ${pack.planets.Moon.pada}`,
    margin,
    y,
  );
  y += 14;
  doc.text(
    `Running periods: ${pack.dasha.md.lord} / ${pack.dasha.ad.lord} / ${pack.dasha.pd.lord} (major period until ${formatPeriodDate(pack.dasha.md.end, pack.birth.tz)})`,
    margin,
    y,
  );
  y += 18;

  autoTable(doc, {
    startY: y,
    head: [["Planet", "Sign", "Birth star", "Pada", "Star lord", "Sub lord", "House", "Motion"]],
    body: PLANETS.map((p) => {
      const row = pack.planets[p];
      return [
        p,
        row.sign,
        row.nakshatra,
        String(row.pada),
        row.starLord,
        row.subLord,
        String(row.house),
        row.retrograde ? "Retrograde" : "Direct",
      ];
    }),
    styles: { fontSize: 8, cellPadding: 3 },
    headStyles: { fillColor: [27, 48, 57] },
  });

  // @ts-expect-error plugin field
  y = (doc.lastAutoTable?.finalY || y) + 16;
  doc.setFont("helvetica", "bold");
  doc.text("House cusps and cuspal sub-lords", margin, y);
  y += 8;

  autoTable(doc, {
    startY: y,
    head: [["House", "Matter", "Sign", "Star lord", "Cuspal sub-lord"]],
    body: Array.from({ length: 12 }, (_, i) => {
      const h = pack.houses[String(i + 1)];
      return [String(i + 1), HOUSE_MEANING[i + 1], h.sign, h.starLord, h.subLord];
    }),
    styles: { fontSize: 8, cellPadding: 3 },
    headStyles: { fillColor: [27, 48, 57] },
  });

  doc.addPage();
  y = 48;
  doc.setFont("helvetica", "bold");
  doc.setFontSize(12);
  doc.text("Significators", margin, y);
  y += 10;
  autoTable(doc, {
    startY: y,
    head: [["Planet", "Houses signified"]],
    body: PLANETS.map((p) => [p, (pack.significators[p] || []).join(", ")]),
    styles: { fontSize: 8, cellPadding: 3 },
    headStyles: { fillColor: [27, 48, 57] },
  });

  // @ts-expect-error plugin field
  y = (doc.lastAutoTable?.finalY || y) + 16;
  doc.text("Life-area indications", margin, y);
  y += 8;
  autoTable(doc, {
    startY: y,
    head: [["Area", "Indication", "Consultation note"]],
    body: pack.promise.map((p) => {
      const reading = lifeReading(pack, p);
      const focus = FOCUS_HOUSE[p.topic] || p.primaryHouses[0];
      const csl = pack.cuspalSublords[String(focus)];
      const supported = Boolean(
        csl && (pack.significators[csl] || []).includes(focus),
      );
      return [
        p.label,
        indicationLabel(p.verdict, supported),
        `${reading.cuspal} ${reading.timing}`,
      ];
    }),
    styles: { fontSize: 8, cellPadding: 3, valign: "top" },
    columnStyles: { 2: { cellWidth: 280 } },
    headStyles: { fillColor: [27, 48, 57] },
  });

  // @ts-expect-error plugin field
  y = (doc.lastAutoTable?.finalY || y) + 16;
  const rp = pack.rulingPlanets;
  doc.setFont("helvetica", "normal");
  doc.setFontSize(9);
  doc.text(
    `Ruling planets on ${formatDob(pack.consult.date)} at ${formatTob(pack.consult.time)} in ${pack.consult.place}: ${rp.rpList.join(", ")}. Day lord ${rp.dayLord}.`,
    margin,
    y,
    { maxWidth: 515 },
  );
  y += 28;
  doc.setFontSize(8);
  doc.text(
    "For guidance and study only. This report does not give medical, legal, or financial guarantees. Indications describe chart support and timing windows, not certain events.",
    margin,
    y,
    { maxWidth: 515 },
  );

  const safe = pack.birth.name.replace(/[^\w.-]+/g, "_") || "chart";
  doc.save(`AstroGen_KP_${safe}.pdf`);
}

export function downloadKpJson(pack: ChartPack): void {
  const blob = new Blob([JSON.stringify(pack, null, 2)], {
    type: "application/json",
  });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `AstroGen_KP_${pack.birth.name.replace(/[^\w.-]+/g, "_") || "chart"}.json`;
  a.click();
  URL.revokeObjectURL(url);
}
