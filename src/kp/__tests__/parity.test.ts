import { describe, expect, it } from "vitest";
import { DateTime } from "luxon";
import golden from "../../fixtures/golden_parity.json";
import chennai from "../../fixtures/sample_chennai.json";
import { buildChartFromGolden } from "../chart";
import {
  getNakshatraAndPada,
  getSublordKpStandard,
  houseFromLongitude,
  nakStarSub,
  signOf,
} from "../math";
import { significatorsFromStrength, computeSignificatorStrength } from "../significators";
import { mahadashaTimeline, resolveVimshottari } from "../dasha";

const ALL_CHARTS = [...golden, chennai];

describe("KP pure math vs Python golden longitudes", () => {
  for (const [idx, chart] of ALL_CHARTS.entries()) {
    const label = `chart ${idx + 1} (${chart.meta.name})`;

    it(`${label}: planet sign/nakshatra/star/sub/house match`, () => {
      const cusps = Array.from({ length: 12 }, (_, i) =>
        Number(
          (chart.houses as Record<string, { cusp_degree: number }>)[
            String(i + 1)
          ].cusp_degree,
        ),
      );
      for (const [, expected] of Object.entries(chart.planets)) {
        const lon = expected.longitude;
        expect(signOf(lon)).toBe(expected.sign);
        const [nak, star, , pada] = getNakshatraAndPada(lon);
        expect(nak).toBe(expected.nakshatra);
        expect(star).toBe(expected.star_lord);
        expect(pada).toBe(expected.pada);
        expect(getSublordKpStandard(lon)).toBe(expected.sub_lord);
        const [, , sub] = nakStarSub(lon);
        expect(sub).toBe(expected.sub_lord);
        expect(houseFromLongitude(lon, cusps)).toBe(expected.house);
      }
    });

    it(`${label}: house cusp sign/star/sub match`, () => {
      for (const [h, expected] of Object.entries(chart.houses)) {
        const lon = expected.cusp_degree;
        expect(signOf(lon)).toBe(expected.sign);
        const [, star, sub] = nakStarSub(lon);
        expect(star).toBe(expected.star_lord);
        expect(sub).toBe(expected.sub_lord);
        expect(
          (chart.cuspal_sublords as Record<string, string>)[h],
        ).toBe(expected.sub_lord);
      }
    });

    it(`${label}: significators from rebuilt pack match golden`, () => {
      const birth = {
        name: String(chart.meta.name),
        gender: "",
        date: String(chart.meta.dob).slice(0, 10),
        time: String(chart.meta.tob).slice(0, 5),
        place: String(chart.meta.place),
        lat: Number(chart.meta.lat),
        lng: Number(chart.meta.lng),
        tz: String(chart.meta.tz_name),
      };
      const pack = buildChartFromGolden({
        birth,
        ayanamsa: chart.ayanamsa ?? undefined,
        planets: Object.fromEntries(
          Object.entries(chart.planets).map(([k, v]) => [
            k,
            { longitude: v.longitude },
          ]),
        ),
        houses: Object.fromEntries(
          Object.entries(chart.houses).map(([k, v]) => [
            k,
            { cusp_degree: v.cusp_degree },
          ]),
        ),
      });
      for (const [planet, houses] of Object.entries(chart.significators)) {
        expect(pack.significators[planet]).toEqual(houses);
      }
      // Dasha lords at lock date should match locked MD/AD/PD when available
      if (chart.dasha_locked_md?.lord) {
        const lock = DateTime.fromISO(String(chart.meta.lock_dt), {
          zone: birth.tz,
        });
        const birthDt = DateTime.fromISO(`${birth.date}T${birth.time}`, {
          zone: birth.tz,
        });
        const resolved = resolveVimshottari(
          chart.planets.Moon.longitude,
          birthDt,
          lock,
        );
        expect(resolved.md.lord).toBe(chart.dasha_locked_md.lord);
        if (chart.dasha_locked_ad?.lord) {
          expect(resolved.ad.lord).toBe(chart.dasha_locked_ad.lord);
        }
        if (chart.dasha_locked_pd?.lord) {
          expect(resolved.pd.lord).toBe(chart.dasha_locked_pd.lord);
        }
      }
      void computeSignificatorStrength;
      void significatorsFromStrength;
      void mahadashaTimeline;
    });
  }
});
