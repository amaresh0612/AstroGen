import type { ChartPack } from "../kp/chart";
import { PLANETS } from "../kp/constants";
import { DateTime } from "luxon";

export function PlanetTable({ pack }: { pack: ChartPack }) {
  return (
    <div className="table-wrap">
      <table className="data">
        <thead>
          <tr>
            <th>Planet</th>
            <th>Longitude</th>
            <th>Sign</th>
            <th>Nakshatra</th>
            <th>Pada</th>
            <th>Star Lord</th>
            <th>Sub Lord</th>
            <th>Sub-Sub</th>
            <th>R</th>
            <th>House</th>
          </tr>
        </thead>
        <tbody>
          {PLANETS.map((p) => {
            const row = pack.planets[p];
            return (
              <tr key={p}>
                <td>{p}</td>
                <td>{row.longitude.toFixed(4)}°</td>
                <td>{row.sign}</td>
                <td>{row.nakshatra}</td>
                <td>{row.pada}</td>
                <td>{row.starLord}</td>
                <td>{row.subLord}</td>
                <td>{row.subSubLord}</td>
                <td>{row.retrograde ? "R" : ""}</td>
                <td>{row.house}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

export function HouseTable({ pack }: { pack: ChartPack }) {
  return (
    <div className="table-wrap">
      <table className="data">
        <thead>
          <tr>
            <th>House</th>
            <th>Cusp</th>
            <th>Sign</th>
            <th>Nakshatra</th>
            <th>Star Lord</th>
            <th>Sub Lord</th>
            <th>Sub-Sub</th>
          </tr>
        </thead>
        <tbody>
          {Array.from({ length: 12 }, (_, i) => {
            const h = pack.houses[String(i + 1)];
            return (
              <tr key={i}>
                <td>{i + 1}</td>
                <td>{h.cuspDegree.toFixed(4)}°</td>
                <td>{h.sign}</td>
                <td>{h.nakshatra}</td>
                <td>{h.starLord}</td>
                <td>{h.subLord}</td>
                <td>{h.subSubLord}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

export function SignificatorTable({ pack }: { pack: ChartPack }) {
  return (
    <div className="table-wrap">
      <table className="data">
        <thead>
          <tr>
            <th>Planet</th>
            <th>Signified houses (L1–L4)</th>
            <th>Strongest links</th>
          </tr>
        </thead>
        <tbody>
          {PLANETS.map((p) => {
            const houses = pack.significators[p] || [];
            const links = Object.entries(pack.strength[p] || {})
              .sort((a, b) => a[1].level - b[1].level)
              .slice(0, 6)
              .map(([h, info]) => `${h}:L${info.level}`)
              .join(" · ");
            return (
              <tr key={p}>
                <td>{p}</td>
                <td>{houses.join(", ") || "—"}</td>
                <td>{links || "—"}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

export function DashaTable({ pack }: { pack: ChartPack }) {
  const now = DateTime.utc().toMillis();
  const isActive = (start: string, end: string) => {
    const a = DateTime.fromISO(start, { zone: "utc" }).toMillis();
    const b = DateTime.fromISO(end, { zone: "utc" }).toMillis();
    return now >= a && now < b;
  };
  return (
    <>
      <div className="chips" style={{ marginBottom: "0.75rem" }}>
        <span className="chip">
          MD <strong>{pack.dasha.md.lord}</strong>
        </span>
        <span className="chip">
          AD <strong>{pack.dasha.ad.lord}</strong>
        </span>
        <span className="chip">
          PD <strong>{pack.dasha.pd.lord}</strong>
        </span>
      </div>
      <div className="table-wrap">
        <table className="data">
          <thead>
            <tr>
              <th>Level</th>
              <th>Lord</th>
              <th>Start</th>
              <th>End</th>
            </tr>
          </thead>
          <tbody>
            {pack.dasha.mds.slice(0, 12).map((p) => (
              <tr key={`md-${p.start}`} className={isActive(p.start, p.end) ? "active" : ""}>
                <td>MD</td>
                <td>{p.lord}</td>
                <td>{p.start.slice(0, 10)}</td>
                <td>{p.end.slice(0, 10)}</td>
              </tr>
            ))}
            {pack.dasha.ads.map((p) => (
              <tr key={`ad-${p.start}`} className={isActive(p.start, p.end) ? "active" : ""}>
                <td>AD</td>
                <td>{p.lord}</td>
                <td>{p.start.slice(0, 10)}</td>
                <td>{p.end.slice(0, 10)}</td>
              </tr>
            ))}
            {pack.dasha.pds.map((p) => (
              <tr key={`pd-${p.start}`} className={isActive(p.start, p.end) ? "active" : ""}>
                <td>PD</td>
                <td>{p.lord}</td>
                <td>{p.start.slice(0, 16).replace("T", " ")}</td>
                <td>{p.end.slice(0, 16).replace("T", " ")}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}

export function PromiseTable({ pack }: { pack: ChartPack }) {
  return (
    <div className="table-wrap">
      <table className="data">
        <thead>
          <tr>
            <th>Topic</th>
            <th>Verdict</th>
            <th>Score</th>
            <th>Houses</th>
            <th>CSL</th>
            <th>Dasha</th>
            <th>Sig</th>
          </tr>
        </thead>
        <tbody>
          {pack.promise.map((p) => (
            <tr key={p.topic}>
              <td>{p.label}</td>
              <td className={`verdict ${p.verdict}`}>{p.verdict}</td>
              <td>{p.score10.toFixed(2)}</td>
              <td>{p.primaryHouses.join(", ")}</td>
              <td>{p.cslScore.toFixed(2)}</td>
              <td>{p.dashaScore.toFixed(2)}</td>
              <td>{p.sigBonus.toFixed(2)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function RulingPlanetPanel({ pack }: { pack: ChartPack }) {
  const rp = pack.rulingPlanets;
  return (
    <div className="chips">
      <span className="chip">Day <strong>{rp.dayLord}</strong></span>
      <span className="chip">Asc sign <strong>{rp.ascSignLord}</strong></span>
      <span className="chip">Asc star <strong>{rp.ascStarLord}</strong></span>
      <span className="chip">Asc sub <strong>{rp.ascSubLord}</strong></span>
      <span className="chip">Moon sign <strong>{rp.moonSignLord}</strong></span>
      <span className="chip">Moon star <strong>{rp.moonStarLord}</strong></span>
      <span className="chip">Moon sub <strong>{rp.moonSubLord}</strong></span>
      <span className="chip">RP list <strong>{rp.rpList.join(", ")}</strong></span>
    </div>
  );
}
