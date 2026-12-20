import { jsPDF } from "jspdf";
import autoTable from "jspdf-autotable";
import type { ChartPack } from "../kp/chart";
import { PLANETS } from "../kp/constants";

export function downloadKpPdf(pack: ChartPack): void {
  const doc = new jsPDF({ unit: "pt", format: "a4" });
  const margin = 40;
  let y = 48;

  doc.setFont("helvetica", "bold");
  doc.setFontSize(16);
  doc.text("AstroGen · KP Calculation & Evidence Report", margin, y);
  y += 22;
  doc.setFont("helvetica", "normal");
  doc.setFontSize(10);
  doc.text(
    `${pack.birth.name} · ${pack.birth.date} ${pack.birth.time} · ${pack.birth.place}`,
    margin,
    y,
  );
  y += 14;
  doc.text(
    `Lat ${pack.birth.lat}, Lng ${pack.birth.lng} · TZ ${pack.birth.tz} · Ayanamsa ${pack.ayanamsa.toFixed(4)}° Lahiri · Source ${pack.source}`,
    margin,
    y,
  );
  y += 14;
  doc.text(
    `Active dasha: MD ${pack.dasha.md.lord} / AD ${pack.dasha.ad.lord} / PD ${pack.dasha.pd.lord}`,
    margin,
    y,
  );
  y += 18;

  autoTable(doc, {
    startY: y,
    head: [["Planet", "Lon", "Sign", "Nak", "Pada", "Star", "Sub", "SSL", "R", "H"]],
    body: PLANETS.map((p) => {
      const row = pack.planets[p];
      return [
        p,
        row.longitude.toFixed(4),
        row.sign,
        row.nakshatra,
        String(row.pada),
        row.starLord,
        row.subLord,
        row.subSubLord,
        row.retrograde ? "R" : "",
        String(row.house),
      ];
    }),
    styles: { fontSize: 8, cellPadding: 3 },
    headStyles: { fillColor: [60, 48, 36] },
  });

  // @ts-expect-error lastAutoTable injected by plugin
  y = (doc.lastAutoTable?.finalY || y) + 16;
  doc.setFont("helvetica", "bold");
  doc.text("House Cusps", margin, y);
  y += 8;

  autoTable(doc, {
    startY: y,
    head: [["H", "Cusp", "Sign", "Star", "Sub", "SSL"]],
    body: Array.from({ length: 12 }, (_, i) => {
      const h = pack.houses[String(i + 1)];
      return [
        String(i + 1),
        h.cuspDegree.toFixed(4),
        h.sign,
        h.starLord,
        h.subLord,
        h.subSubLord,
      ];
    }),
    styles: { fontSize: 8, cellPadding: 3 },
    headStyles: { fillColor: [60, 48, 36] },
  });

  // @ts-expect-error lastAutoTable
  y = (doc.lastAutoTable?.finalY || y) + 16;
  doc.setFont("helvetica", "bold");
  doc.text("Promise & Denial (evidence scores)", margin, y);
  y += 8;

  autoTable(doc, {
    startY: y,
    head: [["Topic", "Verdict", "Score", "Houses", "CSL", "Dasha", "Sig"]],
    body: pack.promise.map((p) => [
      p.label,
      p.verdict,
      String(p.score10),
      p.primaryHouses.join(","),
      String(p.cslScore),
      String(p.dashaScore),
      String(p.sigBonus),
    ]),
    styles: { fontSize: 8, cellPadding: 3 },
    headStyles: { fillColor: [60, 48, 36] },
  });

  doc.addPage();
  y = 48;
  doc.setFont("helvetica", "bold");
  doc.setFontSize(12);
  doc.text("Significators & Ruling Planets", margin, y);
  y += 16;
  doc.setFont("helvetica", "normal");
  doc.setFontSize(9);
  for (const p of PLANETS) {
    doc.text(`${p}: ${(pack.significators[p] || []).join(", ")}`, margin, y);
    y += 12;
    if (y > 750) {
      doc.addPage();
      y = 48;
    }
  }
  y += 8;
  const rp = pack.rulingPlanets;
  doc.text(
    `RP: ${rp.rpList.join(", ")} · Day ${rp.dayLord} · Asc ${rp.ascSignLord}/${rp.ascStarLord}/${rp.ascSubLord} · Moon ${rp.moonSignLord}/${rp.moonStarLord}/${rp.moonSubLord}`,
    margin,
    y,
    { maxWidth: 515 },
  );
  y += 28;
  doc.setFontSize(8);
  doc.text(
    "Entertainment / guidance only. No medical, legal, or financial guarantees. PDF is a calculation & evidence report — not a narrative prediction.",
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
  a.download = `AstroGen_KP_Pack_${pack.birth.name.replace(/[^\w.-]+/g, "_") || "chart"}.json`;
  a.click();
  URL.revokeObjectURL(url);
}
