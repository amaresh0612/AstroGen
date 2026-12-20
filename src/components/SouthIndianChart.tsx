import type { ChartPack } from "../kp/chart";
import { PLANETS, SIGNS } from "../kp/constants";

const CELL: Array<{ sign: number; r: number; c: number }> = [
  { sign: 11, r: 0, c: 0 },
  { sign: 0, r: 0, c: 1 },
  { sign: 1, r: 0, c: 2 },
  { sign: 2, r: 0, c: 3 },
  { sign: 10, r: 1, c: 0 },
  { sign: 3, r: 1, c: 3 },
  { sign: 9, r: 2, c: 0 },
  { sign: 4, r: 2, c: 3 },
  { sign: 8, r: 3, c: 0 },
  { sign: 7, r: 3, c: 1 },
  { sign: 6, r: 3, c: 2 },
  { sign: 5, r: 3, c: 3 },
];

export function SouthIndianChart({ pack }: { pack: ChartPack }) {
  const lagnaSign = SIGNS.indexOf(pack.houses["1"].sign as (typeof SIGNS)[number]);
  const bySign: Record<number, string[]> = {};
  for (const p of PLANETS) {
    const si = SIGNS.indexOf(pack.planets[p].sign as (typeof SIGNS)[number]);
    (bySign[si] ||= []).push(
      `${p.slice(0, 2)}${pack.planets[p].retrograde ? " (R)" : ""}`,
    );
  }

  return (
    <div className="rasi-wrap">
      <div className="rasi-grid" role="img" aria-label="South Indian birth chart">
        {CELL.map((cell) => {
          const house = ((cell.sign - lagnaSign + 12) % 12) + 1;
          return (
            <div
              key={cell.sign}
              className={`rasi-cell ${house === 1 ? "lagna" : ""}`}
              style={{ gridRow: cell.r + 1, gridColumn: cell.c + 1 }}
            >
              <div className="rasi-meta">
                <span>{SIGNS[cell.sign].slice(0, 3)}</span>
                <span>H{house}</span>
              </div>
              <div className="rasi-planets">{(bySign[cell.sign] || []).join(" ")}</div>
            </div>
          );
        })}
        <div className="rasi-center">
          <strong>Rasi</strong>
          <span>Lagna {pack.houses["1"].sign}</span>
        </div>
      </div>
    </div>
  );
}
