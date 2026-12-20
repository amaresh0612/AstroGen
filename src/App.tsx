import { useMemo, useState } from "react";
import { ChatDrawer } from "./chat/ChatDrawer";
import {
  ChartCover,
  DashaTable,
  HouseTable,
  PlanetTable,
  PromiseTable,
  RulingPlanetPanel,
  SignificatorTable,
  TransitTable,
} from "./components/ChartTables";
import { SouthIndianChart } from "./components/SouthIndianChart";
import {
  buildChart,
  type BirthInput,
  type ChartPack,
  type ConsultInput,
} from "./kp/chart";
import { SAMPLE_PROFILES } from "./kp/samples";
import { geocodePlace } from "./lib/geocode";
import { downloadKpJson, downloadKpPdf } from "./pdf/exportPdf";

const emptyBirth: BirthInput = {
  name: "",
  gender: "",
  date: "",
  time: "",
  place: "",
  lat: Number.NaN,
  lng: Number.NaN,
  tz: "",
};

const emptyConsult: ConsultInput = {
  place: "",
  lat: Number.NaN,
  lng: Number.NaN,
  tz: "",
};

export default function App() {
  const [birth, setBirth] = useState<BirthInput>(emptyBirth);
  const [consult, setConsult] = useState<ConsultInput>(emptyConsult);
  const [pack, setPack] = useState<ChartPack | null>(null);
  const [chatOpen, setChatOpen] = useState(false);
  const [status, setStatus] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [showAdvanced, setShowAdvanced] = useState(false);

  const summary = useMemo(() => {
    if (!pack) return null;
    return `${pack.birth.name} · Lagna ${pack.houses["1"].sign} · Moon in ${pack.planets.Moon.nakshatra} · Running ${pack.dasha.md.lord}–${pack.dasha.ad.lord}–${pack.dasha.pd.lord}`;
  }, [pack]);

  function updateBirth<K extends keyof BirthInput>(key: K, value: BirthInput[K]) {
    setBirth((b) => ({ ...b, [key]: value }));
  }

  async function resolveBirthPlace() {
    const geo = await geocodePlace(birth.place);
    if (!geo) {
      throw new Error(
        "Could not find that birth place. Add the state or country, or open Advanced and enter latitude and longitude.",
      );
    }
    const next = {
      ...birth,
      place: geo.displayName.split(",").slice(0, 3).join(","),
      lat: Number(geo.lat.toFixed(6)),
      lng: Number(geo.lng.toFixed(6)),
      tz: geo.tz,
    };
    setBirth(next);
    return next;
  }

  async function resolveConsultPlace(place: string) {
    const geo = await geocodePlace(place);
    if (!geo) {
      throw new Error(
        "Could not find the current city. Enter the city you are in now — this is required for ruling planets.",
      );
    }
    const next = {
      place: geo.displayName.split(",").slice(0, 3).join(","),
      lat: Number(geo.lat.toFixed(6)),
      lng: Number(geo.lng.toFixed(6)),
      tz: geo.tz,
    };
    setConsult(next);
    return next;
  }

  async function onGenerate() {
    setError("");
    setBusy(true);
    try {
      if (!birth.name.trim()) throw new Error("Please enter the native’s name.");
      if (!birth.date) throw new Error("Please enter the date of birth.");
      if (!birth.time) throw new Error("Please enter the time of birth.");
      if (!birth.place.trim()) throw new Error("Please enter the place of birth.");
      if (!consult.place.trim()) {
        throw new Error(
          "Please enter the current city (where the native is now). Birth place is only for the natal chart.",
        );
      }

      setStatus("Finding birth place and current city…");
      let natal = birth;
      if (!Number.isFinite(natal.lat) || !natal.tz) {
        natal = await resolveBirthPlace();
      }
      let nowPlace = consult;
      if (!Number.isFinite(nowPlace.lat) || !nowPlace.tz) {
        nowPlace = await resolveConsultPlace(consult.place);
      }

      const next = buildChart(
        { ...natal, name: natal.name.trim() },
        nowPlace,
      );
      setPack(next);
      setStatus(
        `Chart prepared for ${next.birth.name}. Consultation city: ${next.consult.place}.`,
      );
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not prepare the chart.");
      setStatus("");
    } finally {
      setBusy(false);
    }
  }

  function loadSample(id: string) {
    const sample = SAMPLE_PROFILES.find((s) => s.id === id);
    if (!sample) return;
    setBirth(sample.birth);
    setConsult(sample.consult);
    setPack(sample.pack);
    setError("");
    setStatus(
      `Opened a demonstration chart for ${sample.birth.place}. These sample details are fictional.`,
    );
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <div>
          <h1 className="brand">
            Astro<span>Gen</span>
          </h1>
          <p className="tagline">
            Krishnamurti Paddhati birth charts, dasha timing, and a clear consultation report
          </p>
        </div>
      </header>

      <main className={`workspace ${chatOpen ? "chat-open" : ""}`}>
        <section className="panel">
          <h2>Birth details</h2>
          <p className="lede">
            Enter the native’s particulars as you would for a sitting. Birth place
            builds the natal chart. Current city is used for today’s ruling planets
            and must be filled separately.
          </p>

          <div className="form-grid">
            <div className="field">
              <label htmlFor="name">Name</label>
              <input
                id="name"
                value={birth.name}
                onChange={(e) => updateBirth("name", e.target.value)}
                placeholder="Full name"
              />
            </div>
            <div className="field">
              <label htmlFor="gender">Gender</label>
              <select
                id="gender"
                value={birth.gender}
                onChange={(e) => updateBirth("gender", e.target.value)}
              >
                <option value="">Select</option>
                <option>Male</option>
                <option>Female</option>
                <option>Other</option>
              </select>
            </div>
            <div className="field">
              <label htmlFor="date">Date of birth</label>
              <input
                id="date"
                type="date"
                value={birth.date}
                onChange={(e) => updateBirth("date", e.target.value)}
              />
            </div>
            <div className="field">
              <label htmlFor="time">Time of birth</label>
              <input
                id="time"
                type="time"
                value={birth.time}
                onChange={(e) => updateBirth("time", e.target.value)}
              />
            </div>
            <div className="field wide">
              <label htmlFor="place">Place of birth</label>
              <input
                id="place"
                value={birth.place}
                onChange={(e) =>
                  setBirth((b) => ({
                    ...b,
                    place: e.target.value,
                    lat: Number.NaN,
                    lng: Number.NaN,
                    tz: "",
                  }))
                }
                placeholder="City, state, country — e.g. Hyderabad, Telangana, India"
              />
            </div>
            <div className="field wide">
              <label htmlFor="consult">Current city (where the native is now)</label>
              <input
                id="consult"
                value={consult.place}
                onChange={(e) =>
                  setConsult({
                    place: e.target.value,
                    lat: Number.NaN,
                    lng: Number.NaN,
                    tz: "",
                  })
                }
                placeholder="Required — e.g. Bengaluru, Karnataka, India"
              />
            </div>
          </div>

          <p className="hint">
            Time of birth should be the local clock time at the birth place. If the
            birth time is approximate, treat house cusps with extra care.
          </p>

          <button
            type="button"
            className="linkish"
            onClick={() => setShowAdvanced((v) => !v)}
          >
            {showAdvanced ? "Hide advanced coordinates" : "Advanced: latitude, longitude, timezone"}
          </button>

          {showAdvanced ? (
            <div className="form-grid" style={{ marginTop: "0.75rem" }}>
              <div className="field">
                <label htmlFor="lat">Birth latitude</label>
                <input
                  id="lat"
                  type="number"
                  step="0.000001"
                  value={Number.isFinite(birth.lat) ? birth.lat : ""}
                  onChange={(e) => updateBirth("lat", Number(e.target.value))}
                />
              </div>
              <div className="field">
                <label htmlFor="lng">Birth longitude</label>
                <input
                  id="lng"
                  type="number"
                  step="0.000001"
                  value={Number.isFinite(birth.lng) ? birth.lng : ""}
                  onChange={(e) => updateBirth("lng", Number(e.target.value))}
                />
              </div>
              <div className="field">
                <label htmlFor="tz">Birth timezone</label>
                <input
                  id="tz"
                  value={birth.tz}
                  onChange={(e) => updateBirth("tz", e.target.value)}
                  placeholder="Asia/Kolkata"
                />
              </div>
            </div>
          ) : null}

          <div className="actions">
            <button type="button" className="primary" disabled={busy} onClick={() => void onGenerate()}>
              Prepare KP chart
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
              Download consultation PDF
            </button>
            <button
              type="button"
              className="ghost"
              disabled={!pack}
              onClick={() => pack && downloadKpJson(pack)}
            >
              Download chart data
            </button>
          </div>

          {status ? <div className="banner">{status}</div> : null}
          {error ? <div className="banner error">{error}</div> : null}
          {summary ? <div className="banner">{summary}</div> : null}
        </section>

        {pack ? (
          <>
            <section className="panel">
              <ChartCover pack={pack} />
              <div className="section-title">
                <h3>Birth chart (South Indian)</h3>
              </div>
              <p className="lede">
                Signs stay fixed; houses move with the Lagna. This is the rasi
                picture used in most South Indian sittings.
              </p>
              <SouthIndianChart pack={pack} />
            </section>

            <section className="panel">
              <div className="section-title">
                <h3>Planetary positions</h3>
              </div>
              <p className="lede">
                Each planet is read by sign, birth star, and KP sub-lord. The
                sub-lord is the deciding factor in Krishnamurti Paddhati.
              </p>
              <PlanetTable pack={pack} />
              <div className="section-title">
                <h3>House cusps and cuspal sub-lords</h3>
              </div>
              <p className="lede">
                In KP, the promise of a matter is judged first from the sub-lord of
                the house cusp — not from the sign alone.
              </p>
              <HouseTable pack={pack} />
            </section>

            <section className="panel">
              <div className="section-title">
                <h3>Significators</h3>
              </div>
              <p className="lede">
                A planet can give a house if it occupies it, owns it, or sits in the
                star of a planet that occupies or owns it. Stronger links appear first.
              </p>
              <SignificatorTable pack={pack} />
            </section>

            <section className="panel">
              <div className="section-title">
                <h3>Running dasha</h3>
              </div>
              <DashaTable pack={pack} />
            </section>

            <section className="panel">
              <div className="section-title">
                <h3>Ruling planets for this moment</h3>
              </div>
              <RulingPlanetPanel pack={pack} />
            </section>

            <section className="panel">
              <div className="section-title">
                <h3>Current transits over the natal houses</h3>
              </div>
              <p className="lede">
                Transits confirm timing; they do not replace the natal promise.
                Houses below are counted on the natal Placidus cusps.
              </p>
              <TransitTable pack={pack} />
            </section>

            <section className="panel">
              <div className="section-title">
                <h3>Life areas — promise in the chart</h3>
              </div>
              <p className="lede">
                These notes summarise chart support for each area. They are
                indications for discussion, not guaranteed outcomes.
              </p>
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
