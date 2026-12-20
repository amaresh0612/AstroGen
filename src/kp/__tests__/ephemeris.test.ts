import { describe, expect, it } from "vitest";
import { DateTime } from "luxon";
import golden from "../../fixtures/golden_parity.json";
import chennai from "../../fixtures/sample_chennai.json";
import { computeEphemeris } from "../ephemeris";
import { signOf } from "../math";

function angDiff(a: number, b: number): number {
  let d = Math.abs(a - b) % 360;
  if (d > 180) d = 360 - d;
  return d;
}

describe("live ephemeris cusps vs Swiss fixtures", () => {
  for (const chart of [...golden, chennai]) {
    it(`${chart.meta.place} ${chart.meta.dob}: ascendant and cusps stay close to Swiss Ephemeris`, () => {
      const local = DateTime.fromISO(
        `${String(chart.meta.dob).slice(0, 10)}T${String(chart.meta.tob).slice(0, 8)}`,
        { zone: String(chart.meta.tz_name) },
      );
      const eph = computeEphemeris(
        local.toUTC(),
        Number(chart.meta.lat),
        Number(chart.meta.lng),
      );
      const expectedAsc = Number(
        (chart.houses as Record<string, { cusp_degree: number }>)["1"].cusp_degree,
      );
      expect(signOf(eph.cuspsSidereal[0])).toBe(signOf(expectedAsc));
      expect(angDiff(eph.cuspsSidereal[0], expectedAsc)).toBeLessThan(0.05);
      for (let i = 0; i < 12; i++) {
        const expected = Number(
          (chart.houses as Record<string, { cusp_degree: number }>)[String(i + 1)]
            .cusp_degree,
        );
        expect(angDiff(eph.cuspsSidereal[i], expected)).toBeLessThan(0.08);
      }
    });
  }
});
