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
  buildChartFromGolden,
  type BirthInput,
  type ChartPack,
  type ConsultInput,
} from "./kp/chart";
import { SAMPLE_PROFILES } from "./kp/samples";
import { formatDob, parseDayMonthYear } from "./kp/plain";
import { geocodePlace } from "./lib/geocode";
import { downloadKpJson, downloadKpPdf } from "./pdf/exportPdf";
import { DateTime } from "luxon";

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

function nowLocal(): { date: string; time: string } {
  const now = DateTime.local();
  return {
    date: now.toISODate() || "",
    time: now.toFormat("HH:mm"),
  };
}

const emptyConsult: ConsultInput = {
  place: "",
  lat: Number.NaN,
  lng: Number.NaN,
  tz: "",
  ...nowLocal(),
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
  const [birthDateText, setBirthDateText] = useState("");
  const [consultDateText, setConsultDateText] = useState(() =>
    formatDob(emptyConsult.date),
  );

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
      date: consult.date,
      time: consult.time,
    };
    setConsult(next);
    return next;
  }

  async function onGenerate() {
    setError("");
    setBusy(true);
    try {
      if (!birth.name.trim()) throw new Error("Please enter the native’s name.");
      const parsedBirth = parseDayMonthYear(birthDateText);
      if (!parsedBirth) {
        throw new Error("Please enter the date of birth as day/month/year, for example 15/03/1992.");
      }
      const parsedConsult = parseDayMonthYear(consultDateText);
      if (!parsedConsult) {
        throw new Error("Please enter the date of consultation as day/month/year.");
      }
      if (!birth.time) throw new Error("Please enter the time of birth.");
      if (!birth.place.trim()) throw new Error("Please enter the place of birth.");
      if (!consult.place.trim()) {
        throw new Error(
          "Please enter the current city (where the native is now). Birth place is only for the natal chart.",
        );
      }
      if (!consult.time) throw new Error("Please enter the time of consultation.");

      setStatus("Finding birth place and current city…");
      let natal = { ...birth, date: parsedBirth };
      setBirth(natal);
      if (!Number.isFinite(natal.lat) || !natal.tz) {
        natal = await resolveBirthPlace();
        natal = { ...natal, date: parsedBirth };
      }
      const consultReady = { ...consult, date: parsedConsult };
      let nowPlace = consultReady;
      if (!Number.isFinite(nowPlace.lat) || !nowPlace.tz) {
        const geo = await resolveConsultPlace(consult.place);
        nowPlace = { ...geo, date: parsedConsult, time: consult.time };
      }

      const next = buildChart(
        { ...natal, name: natal.name.trim() },
        nowPlace,
      );
      setBirth(next.birth);
      setConsult(next.consult);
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
    setBirthDateText(formatDob(sample.birth.date));
    const when = nowLocal();
    setConsultDateText(formatDob(when.date));
    const consultNow = { ...sample.consult, ...when };
    setConsult(consultNow);
    setPack(
      buildChartFromGolden({
        birth: sample.birth,
        consult: consultNow,
        ayanamsa: sample.pack.ayanamsa,
        planets: Object.fromEntries(
          Object.entries(sample.pack.planets).map(([name, row]) => [
            name,
            { longitude: row.longitude, retrograde: row.retrograde },
          ]),
        ),
        houses: Object.fromEntries(
          Object.entries(sample.pack.houses).map(([house, row]) => [
            house,
            { cusp_degree: row.cuspDegree },
          ]),
        ),
      }),
    );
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
        {chatOpen ? null : (
          <button
            type="button"
            className="secondary"
            onClick={() => setChatOpen(true)}
          >
            Ask about this chart
          </button>
        )}
      </header>

      <main className={`workspace ${chatOpen ? "chat-open" : ""}`}>
        <section className="panel">
          <h2>Birth details</h2>
          <p className="lede">
            Enter the native’s particulars as you would for a sitting. The birth
            place builds the natal chart. The current city, date, and time are
            used for ruling planets and transits, and must be filled separately.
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
                inputMode="numeric"
                placeholder="DD/MM/YYYY"
                value={birthDateText}
                onChange={(e) => setBirthDateText(e.target.value)}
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
            <div className="field">
              <label htmlFor="consult-date">Date of consultation</label>
              <input
                id="consult-date"
                inputMode="numeric"
                placeholder="DD/MM/YYYY"
                value={consultDateText}
                onChange={(e) => setConsultDateText(e.target.value)}
              />
            </div>
            <div className="field">
              <label htmlFor="consult-time">Time of consultation</label>
              <input
                id="consult-time"
                type="time"
                value={consult.time}
                onChange={(e) =>
                  setConsult((c) => ({ ...c, time: e.target.value }))
                }
              />
            </div>
            <div className="field wide">
              <label htmlFor="consult">Current city (where the native is now)</label>
              <input
                id="consult"
                value={consult.place}
                onChange={(e) =>
                  setConsult((c) => ({
                    ...c,
                    place: e.target.value,
                    lat: Number.NaN,
                    lng: Number.NaN,
                    tz: "",
                  }))
                }
                placeholder="Required — e.g. Bengaluru, Karnataka, India"
              />
            </div>
          </div>

          <p className="hint">
            Enter dates as day / month / year. Time of birth is the local
            clock time at the birth place. Time of consultation is the local
            clock time at the current city. If the birth time is approximate,
            treat house cusps with extra care.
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
              Save chart file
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
              <p className="lede">
                Read the chart in this order: Lagna and Moon, then the running
                periods, then the cuspal sub-lord of the house that owns the
                question. Significators and ruling planets confirm the picture.
                Transits are a second check, not the first verdict.
              </p>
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
                These are the planets as they stand at the consultation city on
                the consultation date and time. They confirm timing. They do not
                replace what the birth chart already promises. The house shown is
                the natal house the planet is passing through.
              </p>
              <TransitTable pack={pack} />
            </section>

            <section className="panel">
              <div className="section-title">
                <h3>Life areas</h3>
              </div>
              <p className="lede">
                Each note says what the chart supports, which cusp is judged
                first, and whether the running periods connect. These are
                indications for a sitting, not guaranteed outcomes.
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
