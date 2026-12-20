import tzlookup from "tz-lookup";

export interface GeoResult {
  displayName: string;
  lat: number;
  lng: number;
  tz: string;
}

/** Free OpenStreetMap Nominatim geocoding + tz-lookup timezone. */
export async function geocodePlace(query: string): Promise<GeoResult | null> {
  const q = query.trim();
  if (!q) return null;
  const url = new URL("https://nominatim.openstreetmap.org/search");
  url.searchParams.set("format", "json");
  url.searchParams.set("limit", "1");
  url.searchParams.set("q", q);
  const res = await fetch(url.toString(), {
    headers: {
      Accept: "application/json",
      "Accept-Language": "en",
    },
  });
  if (!res.ok) return null;
  const data = (await res.json()) as Array<{
    display_name: string;
    lat: string;
    lon: string;
  }>;
  if (!data.length) return null;
  const lat = Number(data[0].lat);
  const lng = Number(data[0].lon);
  if (!Number.isFinite(lat) || !Number.isFinite(lng)) return null;
  const tz = tzlookup(lat, lng);
  return {
    displayName: data[0].display_name,
    lat,
    lng,
    tz,
  };
}
