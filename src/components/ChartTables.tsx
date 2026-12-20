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
import { DateTime } from "luxon";

export function ChartCover({ pack }: { pack: ChartPack }) {
  const moon = pack.planets.Moon;
  return (
    <div className="cover-grid">
      <div>
        <p className="kicker">Native</p>
        <h3>{pack.birth.name}</h3>
        <p>{pack.birth.gender || "Native"}</p>
        <p>Date of birth: {formatDob(pack.birth.date)}</p>
        <p>Time of birth: {formatTob(pack.birth.time)}</p>
        <p>Place of birth: {pack.birth.place}</p>
        <p>Age at consultation: {pack.ageYears} years</p>
      </div>
      <div>
        <p className="kicker">Lagna (Ascendant)</p>
        <h3>{pack.houses["1"].sign}</h3>
        <p>
          Star {pack.houses["1"].starLord} · Sub-lord {pack.houses["1"].subLord}
        </p>
      </div>
      <div>
        <p className="kicker">Moon</p>
        <h3>
          {moon.sign} · {moon.nakshatra}
        </h3>
        <p>
          Pada {moon.pada} · Star lord {moon.starLord} · House {moon.house}
        </p>
      </div>
      <div>
        <p className="kicker">Running dasha</p>
        <h3>
          {pack.dasha.md.lord} / {pack.dasha.ad.lord} / {pack.dasha.pd.lord}
        </h3>
        <p>
          Major period {pack.dasha.md.lord} until{" "}
          {formatPeriodDate(pack.dasha.md.end, pack.birth.tz)}
        </p>
        <p>
          Balance at birth: {pack.dashaBalance.lord}{" "}
          {pack.dashaBalance.years}y {pack.dashaBalance.months}m{" "}
          {pack.dashaBalance.days}d
        </p>
      </div>
    </div>
  );
}

export function PlanetTable({ pack }: { pack: ChartPack }) {
  return (
    <div className="table-wrap">
      <table className="data">
        <thead>
          <tr>
            <th>Planet</th>
            <th>Position</th>
            <th>Sign</th>
            <th>Birth star</th>
            <th>Pada</th>
            <th>Star lord</th>
            <th>Sub lord</th>
            <th>Sub-sub lord</th>
            <th>Motion</th>
            <th>House</th>
          </tr>
        </thead>
        <tbody>
          {PLANETS.map((p) => {
            const row = pack.planets[p];
            return (
              <tr key={p}>
                <td>{p}</td>
                <td>{row.degree}</td>
                <td>{row.sign}</td>
                <td>{row.nakshatra}</td>
                <td>{row.pada}</td>
                <td>{row.starLord}</td>
                <td>{row.subLord}</td>
                <td>{row.subSubLord}</td>
                <td>{row.retrograde ? "Retrograde" : "Direct"}</td>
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
            <th>What it covers</th>
            <th>Cusp sign</th>
            <th>Star lord</th>
            <th>Cuspal sub-lord</th>
            <th>Sub-sub lord</th>
          </tr>
        </thead>
        <tbody>
          {Array.from({ length: 12 }, (_, i) => {
            const h = pack.houses[String(i + 1)];
            return (
              <tr key={i}>
                <td>{i + 1}</td>
                <td className="wrap">{HOUSE_MEANING[i + 1]}</td>
                <td>{h.sign}</td>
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
  const byHouse: Record<number, string[]> = {};
  for (const p of PLANETS) {
    for (const h of pack.significators[p] || []) {
      (byHouse[h] ||= []).push(p);
    }
  }
  return (
    <>
      <div className="table-wrap">
        <table className="data">
          <thead>
            <tr>
              <th>House</th>
              <th>Planets that can give this house</th>
            </tr>
          </thead>
          <tbody>
            {Array.from({ length: 12 }, (_, i) => (
              <tr key={i}>
                <td>
                  {i + 1} · {HOUSE_MEANING[i + 1]}
                </td>
                <td>{(byHouse[i + 1] || []).join(", ") || "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="table-wrap" style={{ marginTop: "0.9rem" }}>
        <table className="data">
          <thead>
            <tr>
              <th>Planet</th>
              <th>Houses it can signify</th>
              <th>Strongest links</th>
            </tr>
          </thead>
          <tbody>
            {PLANETS.map((p) => {
              const houses = pack.significators[p] || [];
              const linkName: Record<number, string> = {
                1: "star of a planet in the house",
                2: "occupies the house",
                3: "star of the house owner",
                4: "owns the house",
              };
              const links = Object.entries(pack.strength[p] || {})
                .sort((a, b) => a[1].level - b[1].level)
                .slice(0, 6)
                .map(
                  ([h, info]) =>
                    `House ${h}: ${linkName[info.level] || info.levelLabel}`,
                )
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
    </>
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
      <p className="lede">
        Events tend to show when the running major period, its sub-period, and
        the sub-sub period connect with the houses of the matter. The highlighted
        rows are running on the consultation date. Dates are day / month / year.
      </p>
      <div className="chips" style={{ marginBottom: "0.75rem" }}>
        <span className="chip">
          Major period <strong>{pack.dasha.md.lord}</strong>
        </span>
        <span className="chip">
          Sub-period <strong>{pack.dasha.ad.lord}</strong>
        </span>
        <span className="chip">
          Sub-sub period <strong>{pack.dasha.pd.lord}</strong>
        </span>
      </div>
      <div className="table-wrap">
        <table className="data">
          <thead>
            <tr>
              <th>Period</th>
              <th>Lord</th>
              <th>From</th>
              <th>To</th>
            </tr>
          </thead>
          <tbody>
            {pack.dasha.mds.slice(0, 9).map((p) => (
              <tr key={`md-${p.start}`} className={isActive(p.start, p.end) ? "active" : ""}>
                <td>Major period</td>
                <td>{p.lord}</td>
                <td>{formatPeriodDate(p.start, pack.birth.tz)}</td>
                <td>{formatPeriodDate(p.end, pack.birth.tz)}</td>
              </tr>
            ))}
            {pack.dasha.ads.map((p) => (
              <tr key={`ad-${p.start}`} className={isActive(p.start, p.end) ? "active" : ""}>
                <td>Sub-period</td>
                <td>{p.lord}</td>
                <td>{formatPeriodDate(p.start, pack.birth.tz)}</td>
                <td>{formatPeriodDate(p.end, pack.birth.tz)}</td>
              </tr>
            ))}
            {pack.dasha.pds.map((p) => (
              <tr key={`pd-${p.start}`} className={isActive(p.start, p.end) ? "active" : ""}>
                <td>Sub-sub period</td>
                <td>{p.lord}</td>
                <td>{formatPeriodDate(p.start, pack.birth.tz)}</td>
                <td>{formatPeriodDate(p.end, pack.birth.tz)}</td>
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
    <div className="promise-grid">
      {pack.promise.map((p) => {
        const reading = lifeReading(pack, p);
        const focusHouse = FOCUS_HOUSE[p.topic] || p.primaryHouses[0];
        const csl = pack.cuspalSublords[String(focusHouse)];
        const focusSupported = Boolean(
          csl && (pack.significators[csl] || []).includes(focusHouse),
        );
        return (
          <article key={p.topic} className="promise-card">
            <header>
              <h4>{p.label}</h4>
              <span className={`verdict ${p.verdict}`}>
                {indicationLabel(p.verdict, focusSupported)}
              </span>
            </header>
            <p>{reading.lead}</p>
            <p>{reading.cuspal}</p>
            <p>{reading.timing}</p>
            <p className="note">{reading.caution}</p>
            <details>
              <summary>Calculation notes for the practitioner</summary>
              <ul>
                <li>Cuspal support: {p.cslScore.toFixed(1)} / 3</li>
                <li>Period support: {p.dashaScore.toFixed(1)} / 3</li>
                <li>Significator quality: {p.sigBonus.toFixed(1)} / 2</li>
                <li>Overall evidence score: {p.score10.toFixed(1)} / 10</li>
              </ul>
            </details>
          </article>
        );
      })}
    </div>
  );
}

export function RulingPlanetPanel({ pack }: { pack: ChartPack }) {
  const rp = pack.rulingPlanets;
  return (
    <>
      <p className="lede">
        Ruling planets are taken for {formatDob(pack.consult.date)} at{" "}
        {formatTob(pack.consult.time)} in <strong>{pack.consult.place}</strong>.
        They confirm whether the moment is ready to speak on a question. They
        are not taken from the birth place.
      </p>
      <div className="chips">
        <span className="chip">Day lord <strong>{rp.dayLord}</strong></span>
        <span className="chip">Ascendant sign lord <strong>{rp.ascSignLord}</strong></span>
        <span className="chip">Ascendant star lord <strong>{rp.ascStarLord}</strong></span>
        <span className="chip">Ascendant sub lord <strong>{rp.ascSubLord}</strong></span>
        <span className="chip">Moon sign lord <strong>{rp.moonSignLord}</strong></span>
        <span className="chip">Moon star lord <strong>{rp.moonStarLord}</strong></span>
        <span className="chip">Moon sub lord <strong>{rp.moonSubLord}</strong></span>
        <span className="chip">Combined list <strong>{rp.rpList.join(", ")}</strong></span>
      </div>
    </>
  );
}

export function TransitTable({ pack }: { pack: ChartPack }) {
  return (
    <div className="table-wrap">
      <table className="data">
        <thead>
          <tr>
            <th>Planet now</th>
            <th>Sign</th>
            <th>Star</th>
            <th>Star lord</th>
            <th>Sub lord</th>
            <th>Natal house</th>
          </tr>
        </thead>
        <tbody>
          {Object.entries(pack.transits).map(([name, t]) => (
            <tr key={name}>
              <td>{name}</td>
              <td>{t.sign}</td>
              <td>{t.nakshatra}</td>
              <td>{t.starLord}</td>
              <td>{t.subLord}</td>
              <td>{t.house}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
