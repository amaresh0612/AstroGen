import { describe, expect, it } from "vitest";
import { DateTime } from "luxon";
import * as Astronomy from "astronomy-engine";
import golden from "../../fixtures/golden_parity.json";
import trueNodeRefs from "../../fixtures/true_node_refs.json";
import { computeEphemeris, trueNodeTropical } from "../ephemeris";
import {
  annotateLongitude,
  getNakshatraAndPada,
  getSublordKpStandard,
  signOf,
} from "../math";

function angDiff(a: number, b: number): number {
  let d = Math.abs(a - b) % 360;
  if (d > 180) d = 360 - d;
  return d;
}

const PLANETS = [
  "Sun",
  "Moon",
  "Mars",
  "Mercury",
  "Jupiter",
  "Venus",
  "Saturn",
  "Rahu",
  "Ketu",
] as const;

describe("true lunar node vs Swiss Ephemeris", () => {
  it("tracks swe.TRUE_NODE within one arcminute across 1900–2050", () => {
    let max = 0;
    for (const row of trueNodeRefs.rows) {
      const time = Astronomy.MakeTime(DateTime.fromISO(row.iso).toJSDate());
      const got = trueNodeTropical(time);
      const diff = angDiff(got, row.true_tropical);
      if (diff > max) max = diff;
      expect(diff).toBeLessThan(60 / 3600);
    }
    // Osculating ECT node stays within one arcminute of Swiss TRUE_NODE.
    expect(max).toBeLessThan(60 / 3600);
  });

  it("differs from the mean node by up to ~1°50′ on the reference set", () => {
    const spreads = trueNodeRefs.rows.map((row) =>
      angDiff(row.true_tropical, row.mean_tropical),
    );
    expect(Math.max(...spreads)).toBeGreaterThan(1.5);
  });
});

describe("live ephemeris planets + cusps vs Swiss fixtures", () => {
  for (const chart of golden) {
    const label = `${chart.meta.place} ${chart.meta.dob}`;

    it(`${label}: all 9 planets match sign, nakshatra, star lord and sub lord`, () => {
      const local = DateTime.fromISO(
        `${String(chart.meta.dob).slice(0, 10)}T${String(chart.meta.tob).slice(0, 8)}`,
        { zone: String(chart.meta.tz_name) },
      );
      const eph = computeEphemeris(
        local.toUTC(),
        Number(chart.meta.lat),
        Number(chart.meta.lng),
      );

      for (const name of PLANETS) {
        const expected = chart.planets[name];
        const got = eph.planets[name];
        expect(got, name).toBeTruthy();
        expect(angDiff(got.sidereal, expected.longitude)).toBeLessThan(0.02);
        const ann = annotateLongitude(got.sidereal);
        expect(ann.sign).toBe(expected.sign);
        expect(ann.nakshatra).toBe(expected.nakshatra);
        expect(ann.starLord).toBe(expected.star_lord);
        expect(ann.subLord).toBe(expected.sub_lord);
        expect(getSublordKpStandard(got.sidereal)).toBe(expected.sub_lord);
        const [nak, star] = getNakshatraAndPada(got.sidereal);
        expect(nak).toBe(expected.nakshatra);
        expect(star).toBe(expected.star_lord);
      }
    });

    it(`${label}: all 12 house cusps stay close to Swiss Placidus`, () => {
      const local = DateTime.fromISO(
        `${String(chart.meta.dob).slice(0, 10)}T${String(chart.meta.tob).slice(0, 8)}`,
        { zone: String(chart.meta.tz_name) },
      );
      const eph = computeEphemeris(
        local.toUTC(),
        Number(chart.meta.lat),
        Number(chart.meta.lng),
      );
      for (let i = 0; i < 12; i++) {
        const expected = Number(
          (chart.houses as Record<string, { cusp_degree: number; sign: string; star_lord: string; sub_lord: string }>)[
            String(i + 1)
          ].cusp_degree,
        );
        const house = (
          chart.houses as Record<
            string,
            { cusp_degree: number; sign: string; star_lord: string; sub_lord: string }
          >
        )[String(i + 1)];
        expect(angDiff(eph.cuspsSidereal[i], expected)).toBeLessThan(0.08);
        expect(signOf(eph.cuspsSidereal[i])).toBe(house.sign);
        const [, star] = getNakshatraAndPada(eph.cuspsSidereal[i]);
        expect(star).toBe(house.star_lord);
        expect(getSublordKpStandard(eph.cuspsSidereal[i])).toBe(house.sub_lord);
      }
    });
  }

  it("Hyderabad 15/03/1992 10:30: Ketu sub lord is Mercury when computed live", () => {
    const local = DateTime.fromISO("1992-03-15T10:30:00", {
      zone: "Asia/Kolkata",
    });
    const eph = computeEphemeris(local.toUTC(), 17.385, 78.4867);
    expect(getSublordKpStandard(eph.planets.Ketu.sidereal)).toBe("Mercury");
    expect(annotateLongitude(eph.planets.Ketu.sidereal).nakshatra).toBe("Ardra");
    expect(annotateLongitude(eph.planets.Rahu.sidereal).nakshatra).toBe("Mula");
    expect(getSublordKpStandard(eph.planets.Rahu.sidereal)).toBe("Mercury");
    expect(signOf(eph.cuspsSidereal[0])).toBe("Taurus");
  });
});
