import { useMemo, useState } from "react";
import { ChatDrawer } from "./chat/ChatDrawer";
import {
  DashaTable,
  HouseTable,
  PlanetTable,
  PromiseTable,
  RulingPlanetPanel,
  SignificatorTable,
} from "./components/ChartTables";
import { buildChart, type BirthInput, type ChartPack } from "./kp/chart";
import { SAMPLE_PROFILES } from "./kp/samples";
import { geocodePlace } from "./lib/geocode";
import { downloadKpJson, downloadKpPdf } from "./pdf/exportPdf";

const emptyBirth: BirthInput = {
  name: "",
  date: "1992-03-15",
  time: "10:30",
  place: "Hyderabad, India",
  lat: 17.385,
  lng: 78.4867,
  tz: "Asia/Kolkata",
};

export default function App() {
  const [birth, setBirth] = useState<BirthInput>(emptyBirth);
  const [pack, setPack] = useState<ChartPack | null>(null);
  const [chatOpen, setChatOpen] = useState(false);
  const [status, setStatus] = useState<string>("");
  const [error, setError] = useState<string>("");
  const [busy, setBusy] = useState(false);

  const summary = useMemo(() => {
    if (!pack) return null;
    return `${pack.birth.name || "Chart"} · MD ${pack.dasha.md.lord} / AD ${pack.dasha.ad.lord} / PD ${pack.dasha.pd.lord} · source ${pack.source}`;
  }, [pack]);

  function update<K extends keyof BirthInput>(key: K, value: BirthInput[K]) {
    setBirth((b) => ({ ...b, [key]: value }));
  }

  async function onGeocode() {
    setError("");
    setStatus("Looking up place via OpenStreetMap Nominatim…");
    setBusy(true);
    try {
      const geo = await geocodePlace(birth.place);
      if (!geo) throw new Error("Place not found. Try a clearer city name or set lat/lon manually.");
      setBirth((b) => ({
        ...b,
        place: geo.displayName.split(",").slice(0, 3).join(","),
        lat: Number(geo.lat.toFixed(6)),
        lng: Number(geo.lng.toFixed(6)),
        tz: geo.tz,
      }));
      setStatus(`Resolved ${geo.displayName} → ${geo.tz}`);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Geocode failed");
      setStatus("");
    } finally {
      setBusy(false);
    }
  }

  function onGenerate() {
    setError("");
    setBusy(true);
    try {
      if (!birth.date || !birth.time) throw new Error("Date and time are required.");
      if (!Number.isFinite(birth.lat) || !Number.isFinite(birth.lng)) {
        throw new Error("Latitude and longitude are required.");
      }
      const next = buildChart({
        ...birth,
        name: birth.name.trim() || "Native",
      });
      setPack(next);
      setStatus(
        `Chart ready (${next.source}). Ayanamsa ${next.ayanamsa.toFixed(4)}° Lahiri.`,
      );
      setChatOpen(true);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Chart generation failed");
    } finally {
      setBusy(false);
    }
  }

  function loadSample(id: string) {
    const sample = SAMPLE_PROFILES.find((s) => s.id === id);
    if (!sample) return;
    setBirth(sample.birth);
    setPack(sample.pack);
    setError("");
    setStatus(
      `Loaded ${sample.label} from Python Swiss Ephemeris golden fixture (exact KP parity source).`,
    );
    setChatOpen(true);
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <div>
          <h1 className="brand">
            Astro<span>Gen</span>
          </h1>
          <p className="tagline">
            Static KP workspace · client-side engine · evidence PDF · offline chat
          </p>
        </div>
        <div className="chips">
          <span className="chip">Lahiri ayanamsa</span>
          <span className="chip">Placidus cusps</span>
          <span className="chip">Always-on static</span>
        </div>
      </header>

      <main className={`workspace ${chatOpen ? "chat-open" : ""}`}>
        <section className="panel">
          <h2>Data Generation & KP Analysis</h2>
          <p className="lede">
            Enter birth details, resolve place with free Nominatim geocoding, then generate
            a full KP pack in the browser. Sample profiles use locked Python Swiss Ephemeris
            fixtures for exact parity demos.
          </p>

          <div className="form-grid">
            <div className="field">
              <label htmlFor="name">Name</label>
              <input
                id="name"
                value={birth.name}
                onChange={(e) => update("name", e.target.value)}
                placeholder="Client name"
              />
            </div>
            <div className="field">
              <label htmlFor="date">Date</label>
              <input
                id="date"
                type="date"
                value={birth.date}
                onChange={(e) => update("date", e.target.value)}
              />
            </div>
            <div className="field">
              <label htmlFor="time">Time</label>
              <input
                id="time"
                type="time"
                value={birth.time}
                onChange={(e) => update("time", e.target.value)}
              />
            </div>
            <div className="field wide">
              <label htmlFor="place">Place</label>
              <input
                id="place"
                value={birth.place}
                onChange={(e) => update("place", e.target.value)}
                placeholder="City, region, country"
              />
            </div>
            <div className="field">
              <label htmlFor="tz">Timezone</label>
              <input
                id="tz"
                value={birth.tz}
                onChange={(e) => update("tz", e.target.value)}
                placeholder="Asia/Kolkata"
              />
            </div>
            <div className="field">
              <label htmlFor="lat">Latitude</label>
              <input
                id="lat"
                type="number"
                step="0.000001"
                value={birth.lat}
                onChange={(e) => update("lat", Number(e.target.value))}
              />
            </div>
            <div className="field">
              <label htmlFor="lng">Longitude</label>
              <input
                id="lng"
                type="number"
                step="0.000001"
                value={birth.lng}
                onChange={(e) => update("lng", Number(e.target.value))}
              />
            </div>
          </div>

          <div className="actions">
            <button type="button" className="primary" disabled={busy} onClick={onGenerate}>
              Generate KP Chart
            </button>
            <button type="button" className="secondary" disabled={busy} onClick={() => void onGeocode()}>
              Geocode place
            </button>
            {SAMPLE_PROFILES.map((s) => (
              <button
                key={s.id}
                type="button"
                className="ghost"
                onClick={() => loadSample(s.id)}
              >
                {s.label}
              </button>
            ))}
            <button
              type="button"
              className="ghost"
              disabled={!pack}
              onClick={() => pack && downloadKpPdf(pack)}
            >
              Download PDF
            </button>
            <button
              type="button"
              className="ghost"
              disabled={!pack}
              onClick={() => pack && downloadKpJson(pack)}
            >
              Export JSON pack
            </button>
          </div>

          {status ? <div className="banner">{status}</div> : null}
          {error ? <div className="banner error">{error}</div> : null}
          {summary ? <div className="banner">{summary}</div> : null}
        </section>

        {pack ? (
          <>
            <section className="panel">
              <div className="section-title">
                <h3>Planet Table</h3>
              </div>
              <PlanetTable pack={pack} />
              <div className="section-title">
                <h3>House Cusps</h3>
              </div>
              <HouseTable pack={pack} />
            </section>

            <section className="panel">
              <div className="section-title">
                <h3>KP Significators</h3>
              </div>
              <SignificatorTable pack={pack} />
              <div className="section-title">
                <h3>Ruling Planets</h3>
              </div>
              <RulingPlanetPanel pack={pack} />
            </section>

            <section className="panel">
              <div className="section-title">
                <h3>Vimshottari Dasha / Bhukti / Antara</h3>
              </div>
              <DashaTable pack={pack} />
            </section>

            <section className="panel">
              <div className="section-title">
                <h3>Promise & Denial Analysis</h3>
              </div>
              <PromiseTable pack={pack} />
            </section>
          </>
        ) : null}
      </main>

      <ChatDrawer
        pack={pack}
        open={chatOpen}
        onToggle={() => setChatOpen((v) => !v)}
      />
    </div>
  );
}
