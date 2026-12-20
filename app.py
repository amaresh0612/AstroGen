# app.py (FIXED VERSION - Aligned with reference calculations)
import streamlit as st
import os, uuid, io
import json
from enhanced_report_ui import render_enhanced_report_section  # additive: enhanced KP report
from datetime import datetime, timedelta
import swisseph as swe
from geopy.geocoders import Nominatim
from timezonefinder import TimezoneFinder
import pytz
import math
import html
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image as RLImage
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from PIL import Image, ImageDraw, ImageFont
import math
import pandas as pd
from runtime.openai_config import build_openai_client, resolve_openai_api_key

st.set_page_config(
    page_title="AstroGen · KP Astrology",
    page_icon="✨",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        "Get Help": None,
        "Report a bug": None,
        "About": (
            "AstroGen — KP (Krishnamurti Paddhati) Vedic astrology charts, "
            "evidence PDFs, and optional AI readings. Chart math and PDF export "
            "work without an OpenAI API key."
        ),
    },
)
THEME_CSS = r"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=Cinzel:wght@400;600&display=swap');

/* ── Design tokens ─────────────────────────────────────────── */
:root {
  --bg:           #f7f4ef;
  --bg2:          #eeebe3;
  --card-bg:      #ffffff;
  --border:       #ddd5c4;
  --border-soft:  #ede8df;
  --muted:        #6e665a;
  --text:         #1c1714;
  --accent:       #b8762a;
  --accent-hover: #9a5f1e;
  --accent-light: #f5e4c8;
  --gold:         #c9963a;
  --shadow-sm:    0 1px 3px rgba(0,0,0,0.07), 0 2px 8px rgba(0,0,0,0.04);
  --shadow-md:    0 4px 16px rgba(0,0,0,0.09), 0 1px 4px rgba(0,0,0,0.05);
  --shadow-lg:    0 8px 32px rgba(0,0,0,0.11);
  --radius:       14px;
  --radius-sm:    8px;
  --input-bg:     #faf7f3;
  --input-border: #cfc5b4;
  --line:         #ddd5c4;
  --font:         'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
  --font-display: 'Cinzel', Georgia, serif;
}

@media (prefers-color-scheme: dark) {
  :root {
    --bg:           #12100d;
    --bg2:          #1a1712;
    --card-bg:      #201d18;
    --border:       #2e2920;
    --border-soft:  #252119;
    --muted:        #857d72;
    --text:         #ede8e0;
    --accent:       #d4913c;
    --accent-hover: #eba84e;
    --accent-light: #2e2010;
    --gold:         #d4a54a;
    --shadow-sm:    0 1px 3px rgba(0,0,0,0.35), 0 2px 8px rgba(0,0,0,0.25);
    --shadow-md:    0 4px 16px rgba(0,0,0,0.45), 0 1px 4px rgba(0,0,0,0.30);
    --shadow-lg:    0 8px 32px rgba(0,0,0,0.55);
    --input-bg:     #171410;
    --input-border: #36302a;
    --line:         #2b2720;
  }
}

/* ── Base ────────────────────────────────────────────────────── */
html, body, [data-testid='stAppViewContainer'], [data-testid='stAppViewContainer'] > .main {
  font-family: var(--font) !important;
  background: var(--bg) !important;
  color: var(--text) !important;
}
[data-testid='stAppViewContainer'] > .main {
  padding-top: 0 !important;
}
[data-testid="stHeader"] {
  background: var(--bg) !important;
  border-bottom: 1px solid var(--border-soft) !important;
}

/* ── Sidebar / toolbar ───────────────────────────────────────── */
[data-testid="stSidebar"] {
  background: var(--bg2) !important;
  border-right: 1px solid var(--border) !important;
}

/* ── Hero header ─────────────────────────────────────────────── */
.app-header {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 6px;
  padding: 32px 24px 24px;
  background: linear-gradient(160deg, var(--bg2) 0%, var(--bg) 100%);
  border-bottom: 1px solid var(--border);
  margin-bottom: 28px;
  position: relative;
  overflow: hidden;
}
.app-header::before {
  content: '';
  position: absolute; inset: 0;
  background: radial-gradient(ellipse 70% 60% at 50% 0%, var(--accent-light) 0%, transparent 70%);
  pointer-events: none; opacity: 0.45;
}
.app-header-title {
  font-family: var(--font-display) !important;
  font-size: clamp(20px, 3vw, 28px);
  font-weight: 600;
  color: var(--accent) !important;
  letter-spacing: 0.06em;
  margin: 0;
  text-align: center;
  position: relative;
}
.app-header-sub {
  font-size: 13px;
  color: var(--muted);
  letter-spacing: 0.08em;
  text-transform: uppercase;
  margin: 0;
  position: relative;
}
.app-header-divider {
  width: 48px; height: 2px;
  background: linear-gradient(90deg, transparent, var(--gold), transparent);
  border-radius: 2px;
  position: relative;
}

/* ── Cards ───────────────────────────────────────────────────── */
.card {
  background: var(--card-bg) !important;
  border-radius: var(--radius);
  padding: 22px 24px;
  box-shadow: var(--shadow-md);
  border: 1px solid var(--border);
  margin-bottom: 20px;
  color: var(--text);
}
.card h2 {
  margin: 0 0 6px 0;
  font-size: 18px;
  font-weight: 600;
  color: var(--accent);
  font-family: var(--font-display);
  letter-spacing: 0.03em;
}
.card .muted {
  color: var(--muted);
  margin-bottom: 14px;
  font-size: 13px;
  line-height: 1.5;
}

/* ── Section headings (h3 rendered by st.markdown) ───────────── */
h3, .stMarkdown h3 {
  font-family: var(--font-display) !important;
  font-size: 16px !important;
  font-weight: 600 !important;
  color: var(--accent) !important;
  letter-spacing: 0.04em !important;
  border-bottom: 1px solid var(--border-soft);
  padding-bottom: 6px;
  margin-top: 28px !important;
  margin-bottom: 14px !important;
}

/* ── Form inputs ─────────────────────────────────────────────── */
.stTextInput > div > div > input,
.stTextInput > div > div > textarea,
.stTextArea > div > div > textarea {
  background: var(--input-bg) !important;
  border: 1px solid var(--input-border) !important;
  border-radius: var(--radius-sm) !important;
  color: var(--text) !important;
  font-family: var(--font) !important;
  font-size: 14px !important;
  padding: 10px 12px !important;
  transition: border-color 0.15s;
}
.stTextInput > div > div > input:focus,
.stTextArea > div > div > textarea:focus {
  border-color: var(--accent) !important;
  box-shadow: 0 0 0 3px var(--accent-light) !important;
  outline: none !important;
}
.stSelectbox > div > div > div,
.stSelectbox > div > div,
[data-baseweb="select"] > div {
  background: var(--input-bg) !important;
  border: 1px solid var(--input-border) !important;
  border-radius: var(--radius-sm) !important;
  color: var(--text) !important;
  font-family: var(--font) !important;
  font-size: 14px !important;
}
label, .stTextInput label, .stSelectbox label,
.stTextArea label, .stDateInput label, .stTimeInput label,
.stRadio label, .stCheckbox label, .stToggle label {
  color: var(--text) !important;
  font-size: 13px !important;
  font-weight: 500 !important;
  letter-spacing: 0.01em !important;
}

/* ── Buttons ─────────────────────────────────────────────────── */
div.stButton > button {
  background: var(--accent) !important;
  color: #fff !important;
  border: none !important;
  border-radius: var(--radius-sm) !important;
  padding: 9px 20px !important;
  font-family: var(--font) !important;
  font-weight: 600 !important;
  font-size: 13.5px !important;
  letter-spacing: 0.02em !important;
  box-shadow: 0 2px 8px rgba(184,118,42,0.25) !important;
  transition: background 0.15s, transform 0.12s, box-shadow 0.15s !important;
  cursor: pointer !important;
}
div.stButton > button:hover {
  background: var(--accent-hover) !important;
  transform: translateY(-1px) !important;
  box-shadow: 0 4px 14px rgba(184,118,42,0.35) !important;
}
div.stButton > button:active { transform: translateY(0) !important; }

/* Form submit button — slightly larger */
div.stFormSubmitButton > button {
  background: var(--accent) !important;
  color: #fff !important;
  border: none !important;
  border-radius: var(--radius-sm) !important;
  padding: 11px 28px !important;
  font-family: var(--font) !important;
  font-weight: 700 !important;
  font-size: 15px !important;
  letter-spacing: 0.03em !important;
  box-shadow: 0 2px 10px rgba(184,118,42,0.30) !important;
  transition: background 0.15s, transform 0.12s, box-shadow 0.15s !important;
  width: auto !important;
}
div.stFormSubmitButton > button:hover {
  background: var(--accent-hover) !important;
  transform: translateY(-1px) !important;
  box-shadow: 0 5px 18px rgba(184,118,42,0.40) !important;
}

/* Download button */
div.stDownloadButton > button {
  background: transparent !important;
  color: var(--accent) !important;
  border: 1.5px solid var(--accent) !important;
  border-radius: var(--radius-sm) !important;
  padding: 8px 20px !important;
  font-family: var(--font) !important;
  font-weight: 600 !important;
  font-size: 13.5px !important;
  transition: background 0.15s, color 0.15s !important;
}
div.stDownloadButton > button:hover {
  background: var(--accent) !important;
  color: #fff !important;
}

/* ── Expanders ───────────────────────────────────────────────── */
[data-testid="stExpander"] {
  border: 1px solid var(--border) !important;
  border-radius: var(--radius) !important;
  background: var(--card-bg) !important;
  box-shadow: var(--shadow-sm) !important;
  overflow: hidden !important;
  margin-bottom: 16px !important;
}
[data-testid="stExpander"] summary {
  padding: 14px 18px !important;
  font-weight: 600 !important;
  font-size: 14px !important;
  color: var(--text) !important;
  background: var(--bg2) !important;
  border-bottom: 1px solid var(--border-soft) !important;
}
[data-testid="stExpander"] summary:hover { background: var(--accent-light) !important; }

/* ── Info / warning / error boxes ───────────────────────────── */
[data-testid="stAlert"] {
  border-radius: var(--radius-sm) !important;
  border-left-width: 4px !important;
  font-size: 13.5px !important;
}

/* ── Dividers ────────────────────────────────────────────────── */
hr { border: none !important; border-top: 1px solid var(--line) !important; margin: 28px 0 !important; }

/* ── Chat ────────────────────────────────────────────────────── */
[data-testid="stChatMessageAvatar"] img { display: none !important; }
[data-testid="stChatMessage"] {
  background: var(--card-bg) !important;
  border: 1px solid var(--border-soft) !important;
  border-radius: var(--radius) !important;
  margin-bottom: 8px !important;
}
[data-testid="stChatInput"] > div {
  border: 1.5px solid var(--input-border) !important;
  border-radius: 10px !important;
  background: var(--input-bg) !important;
}
[data-testid="stChatInput"] > div:focus-within {
  border-color: var(--accent) !important;
  box-shadow: 0 0 0 3px var(--accent-light) !important;
}

/* ── Tables (Streamlit native) ───────────────────────────────── */
.stTable td, .stTable th, .stMarkdown { color: var(--text) !important; }

/* ── Captions / footnotes ────────────────────────────────────── */
.stCaption, [data-testid="stCaptionContainer"], footer { color: var(--muted) !important; font-size: 12px !important; }

/* ── Images ──────────────────────────────────────────────────── */
img { max-width: 100% !important; height: auto !important; border-radius: 6px; }

/* ── Toggle ─────────────────────────────────────────────────── */
[data-testid="stToggle"] [role="switch"][aria-checked="true"] {
  background-color: var(--accent) !important;
}

/* ── Radio ───────────────────────────────────────────────────── */
[data-testid="stRadio"] > div { gap: 6px !important; }

/* ── Utility ─────────────────────────────────────────────────── */
.canvas-legend, .chart-note { color: var(--muted) !important; }
</style>
"""
st.markdown(THEME_CSS, unsafe_allow_html=True)

# ---------- Professional header ----------
st.markdown(
    """
    <div class="app-header">
      <div class="app-header-divider"></div>
      <p class="app-header-title">✦ AstroGen ✦</p>
      <p class="app-header-sub">KP Vedic Astrology &nbsp;·&nbsp; AI-Powered Readings &nbsp;·&nbsp; Personal &amp; Organisation Charts</p>
      <div class="app-header-divider"></div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ensure submitted always exists
submitted = False

# Initialize session state
if "user_id" not in st.session_state:
    st.session_state.user_id = str(uuid.uuid4())[:8]
if "birth_details" not in st.session_state:
    st.session_state.birth_details = None
if "openai_api_key_override" not in st.session_state:
    st.session_state.openai_api_key_override = ""

# Optional OpenAI — secrets / env / sidebar. Never hard-stop the app without a key.
with st.sidebar:
    st.markdown("### Settings")
    st.caption(
        "Chart calculation, KP tables, and PDF exports work offline. "
        "An OpenAI key is only needed for AI readings and AI geocode fallback."
    )
    sidebar_key = st.text_input(
        "OpenAI API key (optional)",
        value=st.session_state.openai_api_key_override,
        type="password",
        help="Uses Streamlit secrets or OPENAI_API_KEY env when set. Sidebar overrides for this session only.",
        placeholder="sk-…",
    )
    if sidebar_key != st.session_state.openai_api_key_override:
        st.session_state.openai_api_key_override = sidebar_key

api_key = resolve_openai_api_key(st.session_state.get("openai_api_key_override"))
client = build_openai_client(api_key)
AI_ENABLED = client is not None

if AI_ENABLED:
    st.sidebar.success("AI features enabled")
else:
    st.sidebar.info("AI disabled — charts & PDFs still available")
    st.info(
        "AI readings are optional. Enter an OpenAI key in the sidebar, or set "
        "`OPENAI_API_KEY` via environment / Streamlit secrets, to enable AI sections. "
        "Swiss Ephemeris KP charts, significators, dashas, and PDF exports work without it."
    )


KP_MODE = "modern"   # options: "modern" | "legacy"
LEGACY_KP_DASHA = False
# --- Global sidereal mode (Lahiri / Chitrapaksha) ---
swe.set_sid_mode(swe.SIDM_LAHIRI)
#CHITRAPAKSHA_AYANAMSA_DEG = 24.0002777778
#try:
    # Preferred: set a USER sidereal mode with the fixed Chitrapaksha value
   # swe.set_sid_mode(swe.SIDM_USER, CHITRAPAKSHA_AYANAMSA_DEG)
#except Exception:
    # Fallback to KRISHNAMURTI if USER not supported
   # try:
     #   swe.set_sid_mode(swe.SIDM_KRISHNAMURTI)
    #except Exception:
        # Last-resort: leave default but warn
       # print("Warning: unable to set user/krishnamurti sidereal mode; results may vary.")
# ---------- Config ----------
#CHITRAPAKSHA_AYANAMSA_DEG = 24.0166666667 # 24°01'00" - Chitrapaksha standard

SIGNS = ['Aries','Taurus','Gemini','Cancer','Leo','Virgo','Libra','Scorpio','Sagittarius','Capricorn','Aquarius','Pisces']
SIGN_RULERS = {
    'Aries': 'Mars', 'Taurus': 'Venus', 'Gemini': 'Mercury', 'Cancer': 'Moon',
    'Leo': 'Sun', 'Virgo': 'Mercury', 'Libra': 'Venus', 'Scorpio': 'Mars',
    'Sagittarius': 'Jupiter', 'Capricorn': 'Saturn', 'Aquarius': 'Saturn', 'Pisces': 'Jupiter'
}
NAKSHATRAS = [
    ('Ashwini','Ketu'), ('Bharani','Venus'), ('Krittika','Sun'),
    ('Rohini','Moon'), ('Mrigashira','Mars'), ('Ardra','Rahu'),
    ('Punarvasu','Jupiter'), ('Pushya','Saturn'), ('Ashlesha','Mercury'),
    ('Magha','Ketu'), ('Purva Phalguni','Venus'), ('Uttara Phalguni','Sun'),
    ('Hasta','Moon'), ('Chitra','Mars'), ('Swati','Rahu'),
    ('Vishakha','Jupiter'), ('Anuradha','Saturn'), ('Jyeshtha','Mercury'),
    ('Mula','Ketu'), ('Purva Ashadha','Venus'), ('Uttara Ashadha','Sun'),
    ('Shravana','Moon'), ('Dhanishta','Mars'), ('Shatabhisha','Rahu'),
    ('Purva Bhadrapada','Jupiter'), ('Uttara Bhadrapada','Saturn'), ('Revati','Mercury')
]

# ---------- FIXED KP SUBLORD WITH CORRECT BOUNDARIES ----------
def get_sublord_kp_standard(deg360):
    """
    CORRECTED KP Sublord: Uses exact arc-minute calculations.
    Each nakshatra = 800 arc-minutes, divided by Vimshottari proportions.
    Sublord sequence starts with nakshatra's own lord.
    """
    # Vimshottari sequence
    VIMSHOTTARI_ORDER = ['Ketu', 'Venus', 'Sun', 'Moon', 'Mars', 'Rahu', 'Jupiter', 'Saturn', 'Mercury']
    DASHA_YEARS = [7, 20, 6, 10, 7, 18, 16, 19, 17]  # Total = 120
    
    nak_width = 360.0 / 27.0  # 13°20' = 13.333... degrees
    arc = float(deg360) % 360.0
    nak_idx = int(arc / nak_width)
    if nak_idx >= 27:
        nak_idx = 26
    
    # Get nakshatra lord
    nak_name, nak_lord = NAKSHATRAS[nak_idx]
    
    # Find starting position in Vimshottari cycle
    try:
        start_idx = VIMSHOTTARI_ORDER.index(nak_lord)
    except ValueError:
        start_idx = 0
    
    # Position within nakshatra in ARC-MINUTES (more precise)
    inside_nak_deg = arc - (nak_idx * nak_width)
    inside_nak_minutes = inside_nak_deg * 60.0  # Convert to arc-minutes
    
    # Each nakshatra = 800 arc-minutes
    nak_minutes = 800.0
    
    # Calculate sublord boundaries in arc-minutes
    # Rotate to start with nakshatra's lord
    rotated_lords = VIMSHOTTARI_ORDER[start_idx:] + VIMSHOTTARI_ORDER[:start_idx]
    rotated_years = DASHA_YEARS[start_idx:] + DASHA_YEARS[:start_idx]
    
    total_years = 120.0
    cumulative_minutes = 0.0
    
    for i, years in enumerate(rotated_years):
        # Calculate arc-minutes for this sublord
        sublord_minutes = (years / total_years) * nak_minutes
        cumulative_minutes += sublord_minutes
        
        if inside_nak_minutes <= cumulative_minutes:
            return rotated_lords[i]
    
    return rotated_lords[-1]

# ---------- Helpers ----------
def deg_to_sign_index_and_offset(deg360):
    d = float(deg360) % 360.0
    idx = int(d // 30)
    deg_in = d - idx * 30
    return SIGNS[idx], deg_in

def decdeg_to_dms_string(deg_within_sign):
    """Decimal degrees within sign -> D°M'S\" (seconds precision)."""
    d = int(math.floor(deg_within_sign))
    rem = (deg_within_sign - d) * 60.0
    m = int(math.floor(rem))
    s = int(round((rem - m) * 60.0))
    if s == 60:
        s = 0
        m += 1
    if m == 60:
        m = 0
        d += 1
    return f"{d}°{m:02d}'{s:02d}\""

def _planet_abbr(name: str) -> str:
    mapping = {
        'Sun': 'SUN', 'Moon': 'MOO', 'Mars': 'MAR', 'Mercury': 'MER',
        'Jupiter': 'JUP', 'Venus': 'VEN', 'Saturn': 'SAT',
        'Rahu': 'RAH', 'Ketu': 'KET'
    }
    return mapping.get(name, name[:3].upper())

def get_coordinates(place):
    # LOCAL LOOKUP: Precise coordinates for requested cities
    fallback_places = {
        "Bhubaneswar": (20.2961, 85.8245),
        "Bhubaneshwar": (20.2961, 85.8245),
        "Bhubaneswar, Odisha": (20.2961, 85.8245),
        "Cuttack": (20.4625, 85.8830),
        "Cuttack, Odisha": (20.4625, 85.8830),
        "Jamshedpur": (22.8046, 86.2029),
        "Jamshedpur, Jharkhand": (22.8046, 86.2029),
        "Brajrajnagar": (21.8211, 83.9189),
        "Brajrajnagar, Odisha": (21.8211, 83.9189),
        "Delhi": (28.6139, 77.2090),
        "Mumbai": (19.0760, 72.8777),
        "Kolkata": (22.5726, 88.3639)
    }

    # 1. Clean the input
    user_input = place.strip()
    
    # 2. Check for exact match
    if user_input in fallback_places:
        return fallback_places[user_input]
    
    # 3. Check for partial match (if user types "Cuttack India", it finds "Cuttack")
    for city_name, coords in fallback_places.items():
        if city_name.lower() in user_input.lower():
            return coords

    # 4. Try external Geocoding if not in local list
    try:
        # India-only app: constrain lookup to India for higher hit-rate and fewer wrong matches.
        # Also normalize query to include "India" if user didn't provide a country.
        q = user_input
        if "india" not in q.lower():
            q = f"{q}, India"

        g = Nominatim(user_agent="astrogen-app")
        loc = g.geocode(q, timeout=10, country_codes="in", addressdetails=False)

        # If India-constrained search fails, try a more permissive query (still free OSM/Nominatim)
        if not loc:
            loc = g.geocode(user_input, timeout=10, addressdetails=False)
        if loc:
            return loc.latitude, loc.longitude
    except:
        pass

    # 5. AI fallback: if free geocoding fails, ask ChatGPT for an approximate match (India only)
    coords_ai = _ai_geocode_india(user_input)
    if coords_ai:
        return coords_ai

    # 6. Final Guard: If all else fails, return None to trigger an error
    # rather than calculating for the wrong city.
    return None


@st.cache_data(show_spinner=False, ttl=60 * 60 * 24)
def _ai_geocode_india(place_str: str):
    """
    AI fallback to infer coordinates for an India place string.
    Returns (lat, lng) or None.
    """
    try:
        if client is None:
            return None
        q = (place_str or "").strip()
        if not q:
            return None

        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a geocoding assistant for INDIA only. "
                        "Given a place description (city/town/village, district, state), "
                        "return an approximate latitude/longitude for the place center. "
                        "Return ONLY valid JSON with keys: lat, lng, confidence. "
                        "confidence must be a number from 0 to 1. "
                        "If you cannot determine it, return lat/lng as null and confidence as 0."
                    ),
                },
                {
                    "role": "user",
                    "content": json.dumps({"place": q, "country": "India"}),
                },
            ],
            max_tokens=120,
            temperature=0.1,
        )

        text = (resp.choices[0].message.content or "").strip()
        if text.startswith("```"):
            # strip code fences if present
            text = text.strip().strip("`").replace("json", "", 1).strip()

        data = json.loads(text)
        lat = data.get("lat")
        lng = data.get("lng")
        conf = float(data.get("confidence", 0) or 0)

        if lat is None or lng is None:
            return None
        lat = float(lat)
        lng = float(lng)

        if not (-90.0 <= lat <= 90.0 and -180.0 <= lng <= 180.0):
            return None
        if conf < 0.35:
            return None

        return lat, lng
    except Exception:
        return None


def _compute_jd_from_local_using_lat_lng(dob_date, tob_time, lat, lng):
    """
    Convert local birth time to Julian Day (UT) using supplied coordinates.
    This bypasses geocoding and is used when the user manually provides lat/lng.
    """
    try:
        lat = float(lat)
        lng = float(lng)
    except Exception:
        return None, None, None, None

    local_dt = datetime.combine(dob_date, tob_time)
    tf = TimezoneFinder()
    tz_name = tf.timezone_at(lat=lat, lng=lng)

    if not tz_name:
        tz_name = "UTC"
        utc_dt = local_dt
    else:
        tz = pytz.timezone(tz_name)
        if local_dt.tzinfo is None:
            local_dt = tz.localize(local_dt)
        utc_dt = local_dt.astimezone(pytz.utc)

    year, month, day = utc_dt.year, utc_dt.month, utc_dt.day
    hour_decimal = (
        utc_dt.hour
        + utc_dt.minute / 60.0
        + utc_dt.second / 3600.0
        + utc_dt.microsecond / 3_600_000_000.0
    )
    jd_ut = swe.julday(year, month, day, hour_decimal)

    return jd_ut, tz_name, lat, lng





def _calc_planet_longitude_sidereal(jd_ut, planet_const):
    try:
        # 1. Set the correct Sidereal Mode (Lahiri/Chitrapaksha)
        #swe.set_sid_mode(swe.SIDM_LAHIRI) 
        
        # 2. Get the specific Ayanamsa for THIS Julian Day
        ayanamsa_val = swe.get_ayanamsa_ut(jd_ut)
        
        # 3. Calculate tropical longitude
        res = swe.calc_ut(jd_ut, planet_const, swe.FLG_SWIEPH)
        lon_trop = res[0][0]
        
        # 4. Subtract the DYNAMIC ayanamsa
        #lon_sid = (lon_trop - ayanamsa_val) % 360.0
        lon_sid = kp_round((lon_trop - ayanamsa_val) % 360.0)
        return lon_sid
    except Exception as e:
        print(f"Error: {e}")
        return None


def _calc_planet_longitude_tropical(jd_ut, planet_const):
    """Tropical longitude using SWIEPH."""
    try:
        res = swe.calc_ut(jd_ut, planet_const, swe.FLG_SWIEPH)
        lon = res[0][0] if isinstance(res[0], (list, tuple)) else res[0]
        return float(lon) % 360.0
    except Exception as e:
        print("Tropical calc error:", e)
        return None

def _calc_ascendant(jd_ut, lat, lng):
    # Set to Lahiri to match standard 1964 charts
    #swe.set_sid_mode(swe.SIDM_LAHIRI)
    ay = swe.get_ayanamsa_ut(jd_ut)
    
    cusps_trop, ascmc_trop = swe.houses(jd_ut, lat, lng, b'P')
    #asc_sid = (ascmc_trop[0] - ay) % 360.0
    asc_sid = kp_round((ascmc_trop[0] - ay) % 360.0)
    #cusps_sid = [(c - ay) % 360.0 for c in cusps_trop]
    cusps_sid = [kp_round((c - ay) % 360.0) for c in cusps_trop]
    return asc_sid, cusps_sid, ascmc_trop[0], cusps_trop, ay


import math

def get_nakshatra_and_pada(deg360):
    """
    Return: (nak_name, nak_lord, nak_index, pada)
    Robust to floating rounding and consistent with KP (13°20' nakshatra, 4 padas).
    """
    # normalized degree 0..360
    arc = float(deg360) % 360.0

    # exact nak width in degrees and pada width
    nak_width = 13.0 + (20.0 / 60.0)             # 13°20' = 13.3333333333...
    pada_width = nak_width / 4.0                # 3°20' = 3.3333333333...

    # tiny epsilon to guard against floating point boundaries (~0.5 arc-second)
    eps = 1e-6

    # nakshatra index 0..26
    nak_index = int(math.floor(arc / nak_width))
    if nak_index >= 27:
        nak_index = 26

    nak_name, nak_lord = NAKSHATRAS[nak_index]

    # degree inside the nak (0 <= inside < nak_width)
    inside_nak = arc - (nak_index * nak_width)

    # correct any tiny floating rounding that would make inside_nak == nak_width
    if inside_nak + eps >= nak_width:
        # move to next nakshatra (rare)
        inside_nak = 0.0
        nak_index = min(26, nak_index + 1)
        nak_name, nak_lord = NAKSHATRAS[nak_index]

    # compute pada using floor; add epsilon so boundary cases fall consistently to upper pada
    # e.g. if inside_nak/pada_width is very near to an integer, we want consistent behavior.
    fraction = inside_nak / pada_width
    # If fraction is extremely close to an integer (within eps/pada_width), nudge it a touch
    if abs(round(fraction) - fraction) <= (eps / pada_width):
        fraction = round(fraction)

    pada = int(math.floor(fraction)) + 1

    # clamp pada into 1..4
    if pada < 1:
        pada = 1
    elif pada > 4:
        pada = 4

    return nak_name, nak_lord, nak_index, pada


def compute_pratyantardashas(bhukti_dasha, all_dasha_years=[7,20,6,10,7,18,16,19,17], 
                             all_dasha_lords=['Ketu','Venus','Sun','Moon','Mars','Rahu','Jupiter','Saturn','Mercury']):
    """
    Divides a Bhukti (level 2) into 9 Pratyantardashas (level 3).
    Formula: (Bhukti Years * Planet Years) / 120
    """
    bhukti_years = float(bhukti_dasha['years'])
    denom = 120.0
    pratyantars = []
    cur = bhukti_dasha['start']
    
    # Sequence starts from the Bhukti lord
    try:
        start_idx = all_dasha_lords.index(bhukti_dasha['lord'])
    except:
        start_idx = 0

    for i in range(9):
        idx = (start_idx + i) % 9
        p_years = bhukti_years * (all_dasha_years[idx] / denom)
        #end_dt = cur + timedelta(days=365.25 * p_years)

        if LEGACY_KP_DASHA:
            end_dt = cur + timedelta(days=_legacy_days(p_years))
        else:
            end_dt = cur + timedelta(days=365.25 * p_years)
      
        pratyantars.append({
            'lord': all_dasha_lords[idx],
            'start': cur,
            'end': end_dt,
            'years': p_years
        })
        cur = end_dt
    
    if pratyantars and not LEGACY_KP_DASHA:
        pratyantars[-1]['end'] = bhukti_dasha['end']
    return pratyantars

def classify_position_simple(planet, sign_name, deg_in_sign):
    """Simple Friend/Neutral/Deb classification."""
    own = {
        'Sun':['Leo'], 'Moon':['Cancer'], 'Mars':['Aries','Scorpio'],
        'Mercury':['Gemini','Virgo'], 'Jupiter':['Sagittarius','Pisces'],
        'Venus':['Taurus','Libra'], 'Saturn':['Capricorn','Aquarius']
    }
    if planet in own and sign_name in own[planet]:
        return "Friend"
    
    EXALT = {
        'Sun': ('Aries', 10.0), 'Moon': ('Taurus', 3.0),
        'Mars': ('Capricorn', 28.0), 'Mercury': ('Virgo', 15.0),
        'Jupiter': ('Cancer', 5.0), 'Venus': ('Pisces', 27.0),
        'Saturn': ('Libra', 20.0)
    }
    exalt = EXALT.get(planet)
    if exalt and exalt[0] == sign_name:
        return "Friend"
    
    # Check debilitation (opposite to exaltation)
    DEB = {
        'Sun': 'Libra', 'Moon': 'Scorpio', 'Mars': 'Cancer',
        'Mercury': 'Pisces', 'Jupiter': 'Capricorn',
        'Venus': 'Virgo', 'Saturn': 'Aries'
    }
    if planet in DEB and sign_name == DEB[planet]:
        return "Deb"
    
    return "Neutral"


def calculate_vimshottari_dasha(moon_degree: float, birth_dt: datetime):
    """
    Calculate Vimshottari mahadashas starting at birth_dt.
    - moon_degree: sidereal Moon longitude in degrees (0..360).
    - birth_dt: a datetime (preferably aware or local as used elsewhere).
    Returns: list of mahadashas in order (each dict has lord, start, end, years).
    """
    # Standard Vimshottari order & durations (years)
    dasha_lords = ['Ketu', 'Venus', 'Sun', 'Moon', 'Mars', 'Rahu', 'Jupiter', 'Saturn', 'Mercury']
    dasha_years = [7, 20, 6, 10, 7, 18, 16, 19, 17]
    total_cycle_years = sum(dasha_years)  # should be 120

    # Compute which nakshatra (0..26) the moon is in and fraction inside it
    nak_width = 360.0 / 27.0  # 13°20'
    moon_arc = float(moon_degree) % 360.0
    nak_idx = int(math.floor(moon_arc / nak_width))
    if nak_idx >= 27:
        nak_idx = 26

    # get nakshatra lord from your NAKSHATRAS lookup
    nak_name, nak_lord = NAKSHATRAS[nak_idx]

    # fraction inside the nakshatra (0..1)
    inside_deg = moon_arc - (nak_idx * nak_width)
    nak_fraction = inside_deg / nak_width

    # the starting mahadasha is the one ruled by the nakshatra lord
    try:
        start_idx = dasha_lords.index(nak_lord)
    except ValueError:
        # fallback to Moon index (safe default)
        start_idx = dasha_lords.index('Moon')

    # remaining portion of the first mahadasha (in years)
    first_maha_total = dasha_years[start_idx]
    first_maha_balance = first_maha_total * (1.0 - nak_fraction)

    dashas = []
    current_start = birth_dt if isinstance(birth_dt, datetime) else datetime.combine(birth_dt, datetime.min.time())

    # First (balance) mahadasha
    first_end = current_start + timedelta(days=365.25 * first_maha_balance)
    dashas.append({
        'lord': dasha_lords[start_idx],
        'start': current_start,
        'years': first_maha_balance,
        'end': first_end
    })

    # subsequent full mahadashas until a safe horizon (e.g., 210 years) or count cap
    # subsequent full mahadashas until a safe horizon (100 years) or count cap
    current_start = first_end
    i = 1
    while True:
        idx = (start_idx + i) % 9
        years = dasha_years[idx]
        end_dt = current_start + timedelta(days=365.25 * years)
        dashas.append({
            'lord': dasha_lords[idx],
            'start': current_start,
            'years': years,
            'end': end_dt
        })
        current_start = end_dt
        i += 1
        # STOP when mahadasha end would exceed 100 years from the first mahadasha start
        horizon_days = 365.25 * 100.0
        if (dashas[-1]['end'] - dashas[0]['start']).days > horizon_days:
            # trim the last if it overshot the 100-year horizon
            if (dashas[-1]['start'] - dashas[0]['start']).days >= horizon_days:
                dashas.pop()  # remove last completely if it starts beyond horizon
            else:
                # clamp the end date to the horizon boundary
                dashas[-1]['end'] = dashas[0]['start'] + timedelta(days=horizon_days)
                dashas[-1]['years'] = (dashas[-1]['end'] - dashas[-1]['start']).days / 365.25
            break
        if i > 40:  # defensive cap
            break


    return dashas

def _legacy_days(years: float) -> int:
    """
    Old KP behavior:
    Convert years → days using 365
    DROP fractional days (no rounding)
    """
    return int(years * 365)


def compute_antardashas(maha_dasha, all_dasha_years = [7,20,6,10,7,18,16,19,17],
                        all_dasha_lords = ['Ketu','Venus','Sun','Moon','Mars','Rahu','Jupiter','Saturn','Mercury']):
    """
    Given one maha_dasha dict with 'lord','start','years','end', return a list of 9 antardashas.
    Each antar-dasha has proportional length = maha_length * (planet_year / 120).
    Returns list of dicts {lord, start, end, years}
    """
    maha_years = float(maha_dasha['years'])
    # normalization denominator = 120 (sum of Vimshottari years)
    denom = float(sum(all_dasha_years))
    antars = []
    cur = maha_dasha['start']
    # Find cycle index where first antar starts — antar cycle always begins with same planet order as Vimshottari,
    # but the antar cycle for a given maha starts from its own starting point: the antar sequence for a maha
    # begins from the maha's starting lord index in the Vimshottari cycle.
    try:
        start_idx = all_dasha_lords.index(maha_dasha['lord'])
    except ValueError:
        start_idx = 0

    for i in range(9):
        idx = (start_idx + i) % 9
        antar_years = maha_years * (all_dasha_years[idx] / denom)
        #end_dt = cur + timedelta(days=365.25 * antar_years)

        if LEGACY_KP_DASHA:
            end_dt = cur + timedelta(days=_legacy_days(antar_years))
        else:
            end_dt = cur + timedelta(days=365.25 * antar_years)
        antars.append({
            'lord': all_dasha_lords[idx],
            'start': cur,
            'years': antar_years,
            'end': end_dt
        })
        cur = end_dt

    # Guard: ensure last antar end aligns with maha end (adjust tiny float drift)
    if antars and not LEGACY_KP_DASHA:
        antars[-1]['end'] = maha_dasha['end']
    return antars


def kp_round(deg):
    """
    KP rounding:
    - modern  → no rounding
    - legacy  → round to nearest arc-minute
    """
    if KP_MODE == "legacy":
        return round(deg * 60.0) / 60.0
    return deg


def get_current_dasha(dashas, current_date):
    """Get current and upcoming dasha."""
    now = current_date if isinstance(current_date, datetime) else datetime.combine(current_date, datetime.min.time())
    for idx, d in enumerate(dashas):
        if d['start'] <= now <= d['end']:
            current = d
            upcoming = dashas[idx + 1] if (idx + 1) < len(dashas) else None
            return current, upcoming
    
    if dashas and now > dashas[-1]['end']:
        return dashas[-1], None
    return None, dashas[0] if dashas else (None, None)


# ------------------- NEW / FIXED FUNCTIONS -------------------

def get_all_cuspal_sublords(house_cusps, get_sublord_fn):
    """
    Compute full 12 cuspal sub-lords from the _cusp degrees_ list.
    - house_cusps: iterable of 12 degrees (0..360)
    - get_sublord_fn: function(deg360) -> sublord name (your get_sublord_kp_standard)

    Returns dict keyed by '1'..'12' with sublord string values.
    """
    mapping = {}
    for i, cusp_deg in enumerate(house_cusps, start=1):
        try:
            deg = float(cusp_deg) % 360.0
            sublord = get_sublord_fn(deg)
        except Exception:
            sublord = ""
        mapping[str(i)] = sublord
    return mapping


def get_house_number_whole_sign(degree, asc_degree):
    """
    Determine house number using WHOLE-SIGN system:
      - Identify sign index (0..11) of the given degree
      - Identify ascendant's sign index
      - House number = ((planet_sign_index - asc_sign_index) mod 12) + 1

    Returns integer 1..12.
    """
    d = float(degree) % 360.0
    asc = float(asc_degree) % 360.0
    sign_idx = int(d // 30)  # 0..11
    asc_sign_idx = int(asc // 30)
    house = ((sign_idx - asc_sign_idx) % 12) + 1
    return house



def _compute_jd_from_local_using_place(dob_date, tob_time, place_str):
    """
    Convert local birth time to Julian Day (UT).
    CRITICAL FIX: Add 10.5-second correction to match reference software.
    """
    lat, lng = get_coordinates(place_str)
    if lat is None or lng is None:
        return None, None, None, None
    
    # CORRECTION: Add 10.5 seconds to match reference IMAGE
    # Reference software appears to round/calculate time slightly differently
    #from datetime import timedelta
    #corrected_tob = (datetime.combine(dob_date, tob_time) + timedelta(seconds=10.5)).time()
    
    #local_dt = datetime.combine(dob_date, corrected_tob)
    local_dt = datetime.combine(dob_date, tob_time)
    tf = TimezoneFinder()
    tz_name = tf.timezone_at(lat=lat, lng=lng)
    
    if not tz_name:
        tz_name = "UTC"
        utc_dt = local_dt
    else:
        tz = pytz.timezone(tz_name)
        if local_dt.tzinfo is None:
            local_dt = tz.localize(local_dt)
        utc_dt = local_dt.astimezone(pytz.utc)
    
    year, month, day = utc_dt.year, utc_dt.month, utc_dt.day
    hour_decimal = (utc_dt.hour + utc_dt.minute / 60.0 + 
                   utc_dt.second / 3600.0 + utc_dt.microsecond / 3_600_000_000.0)
    jd_ut = swe.julday(year, month, day, hour_decimal)
    
    return jd_ut, tz_name, lat, lng



def calculate_comprehensive_chart(dob, tob, place):
    """Calculate complete KP chart."""
    # Optional manual coordinates override (UI provides these fields).
    _bd = st.session_state.get("birth_details") or {}
    lat_in = _bd.get("lat")
    lng_in = _bd.get("lng")

    if lat_in not in (None, "") and lng_in not in (None, ""):
        jd, tz_name, lat, lng = _compute_jd_from_local_using_lat_lng(dob, tob, lat_in, lng_in)
        if jd is None:
            return None, "Invalid manual latitude/longitude."
    else:
        coords = get_coordinates(place)
        if not coords:
            return None, "Could not geocode place. Try adding ', India' or enter latitude/longitude manually."
        lat, lng = coords
        jd, tz_name, lat, lng = _compute_jd_from_local_using_place(dob, tob, place)
    if jd is None:
        return None, "Could not compute JD / timezone."
    
    # Calculate ascendant and cusps
    asc_sid, cusps_sid, asc_trop, cusps_trop, ay = _calc_ascendant(jd, lat, lng)
    if asc_sid is None:
        return None, "Could not calculate ascendant."
    
    # Calculate planets
    planets = {
        'Sun': swe.SUN, 'Moon': swe.MOON, 'Mars': swe.MARS,
        'Mercury': swe.MERCURY, 'Jupiter': swe.JUPITER,
        'Venus': swe.VENUS, 'Saturn': swe.SATURN, 'Rahu': swe.TRUE_NODE
    }
    
    planet_data = {}
    for name, pid in planets.items():
        lon_sid = _calc_planet_longitude_sidereal(jd, pid)
        if lon_sid is None:
            return None, f"Could not compute {name}"
        
        sign, deg_in = deg_to_sign_index_and_offset(lon_sid)
        deg_dms = decdeg_to_dms_string(deg_in)
        nak_name, nak_lord, nak_index, pada = get_nakshatra_and_pada(lon_sid)
        sublord = get_sublord_kp_standard(lon_sid)
        sign_lord = SIGN_RULERS.get(sign, '')
        position = classify_position_simple(name, sign, deg_in)
        
        planet_data[name] = {
            'full_degree': float(lon_sid),
            'sign': sign,
            'degree': deg_dms,
            'deg_decimal_in_sign': deg_in,
            'nakshatra': nak_name,
            'nakshatra_lord': nak_lord,
            'pada': pada,
            'sublord': sublord,
            'sign_lord': sign_lord,
            'position': position
        }
    
    # Add Ketu (opposite Rahu)
    if 'Rahu' in planet_data:
        rahu_deg = planet_data['Rahu']['full_degree']
        ketu_deg = (rahu_deg + 180.0) % 360.0
        sign, deg_in = deg_to_sign_index_and_offset(ketu_deg)
        deg_dms = decdeg_to_dms_string(deg_in)
        nak_name, nak_lord, nak_index, pada = get_nakshatra_and_pada(ketu_deg)
        
        planet_data['Ketu'] = {
            'full_degree': float(ketu_deg),
            'sign': sign, 'degree': deg_dms, 'deg_decimal_in_sign': deg_in,
            'nakshatra': nak_name, 'nakshatra_lord': nak_lord, 'pada': pada,
            'sublord': get_sublord_kp_standard(ketu_deg),
            'sign_lord': SIGN_RULERS.get(sign,''), 
            'position': classify_position_simple('Ketu', sign, deg_in)
        }
    
    # Calculate house cusps data
    house_data = {}
    house_names = ['1st (Lagna)', '2nd', '3rd', '4th', '5th', '6th',
                   '7th', '8th', '9th', '10th', '11th', '12th']
    
    for i, cusp_deg in enumerate(cusps_sid):
        cusp_deg = float(cusp_deg) % 360.0
        sign, deg_in = deg_to_sign_index_and_offset(cusp_deg)
        deg_dms = decdeg_to_dms_string(deg_in)
        nak_name, nak_lord, nak_index, pada = get_nakshatra_and_pada(cusp_deg)
        sublord = get_sublord_kp_standard(cusp_deg)
        
        house_data[house_names[i]] = {
            'cusp_degree': cusp_deg,
            'sign': sign, 'degree': deg_dms, 'deg_decimal_in_sign': deg_in,
            'nakshatra': nak_name, 'nakshatra_lord': nak_lord, 
            'pada': pada, 'sublord': sublord
        }
        # ---------- compute cuspal sublords once ----------
        cuspal_map = get_all_cuspal_sublords(cusps_sid, get_sublord_kp_standard)

        for pname, pdata in planet_data.items():
            fd = float(pdata.get('full_degree', 0.0)) % 360.0
            pdata['house_cuspal'] = get_house_number_from_degree(fd, cusps_sid)
            pdata['house_whole'] = get_house_number_whole_sign(fd, asc_sid)

        # Ascendant whole-sign (should always be 1)
        asc_whole = get_house_number_whole_sign(asc_sid, asc_sid)
    # Calculate dashas
    moon_deg = planet_data['Moon']['full_degree']
    # compute full raw list (list of mahadasha dicts)
    raw_dashas = calculate_vimshottari_dasha(moon_deg, datetime.combine(dob, tob))

    # find current & upcoming using helper
    current_dasha, upcoming_dasha = get_current_dasha(raw_dashas, datetime.now())

    
    dasha_info = {
        'raw': raw_dashas,   # <-- important: full list used by PDF table
        'current': {
            'lord': current_dasha['lord'],
            'start': current_dasha['start'].strftime('%Y-%m-%d'),
            'end': current_dasha['end'].strftime('%Y-%m-%d'),
            'years': f"{current_dasha['years']:.2f}"
        } if current_dasha else None,
        'upcoming': {
            'lord': upcoming_dasha['lord'],
            'start': upcoming_dasha['start'].strftime('%Y-%m-%d'),
            'years': f"{upcoming_dasha['years']:.2f}"
        } if upcoming_dasha else None
    }
    
    # Get tropical positions for summary
    sun_trop = _calc_planet_longitude_tropical(jd, swe.SUN)
    moon_trop = _calc_planet_longitude_tropical(jd, swe.MOON)
    
    return {
        'houses': house_data,
        'planets': planet_data,
        'dashas': dasha_info,
        'location': {'place': place, 'lat': lat, 'lng': lng, 'tz_name': tz_name},
        'house_cusps_degrees': cusps_sid,
        'asc_degree': asc_sid,
        'asc_whole': asc_whole,
        'cuspal_sublords': cuspal_map,
        'ayanamsa': ay,
        'tropical': {'Sun': sun_trop, 'Moon': moon_trop}
    }, None

def get_house_number_from_degree(degree, house_cusps):
    """Determine which house a degree falls into."""
    d = float(degree) % 360
    cusps = [float(c) % 360 for c in house_cusps]
    
    for i in range(12):
        current = cusps[i]
        nxt = cusps[(i + 1) % 12]
        
        if current < nxt:
            if current <= d < nxt:
                return i + 1
        else:  # Wraps around 360
            if d >= current or d < nxt:
                return i + 1
    
    return 1

def render_chart_png_bytes_pil(planet_data, house_cusps_degrees, size=900, show_pada=True):
    """
    Render Odia-style (East-Indian) Lagna chart.

    ODIA STYLE RULES:
    - Sign positions are FIXED in the grid (Aries always top-center, etc.)
    - House numbers rotate based on the Lagna sign
    - 12 signs fill 8 cells of the 3x3 grid; 4 cells have 2 signs each

    Fixed sign layout (counterclockwise from Aries):
        [Gemini      ] | [Aries + Taurus    ] | [Pisces      ]
        [Cancer      ] | [      empty       ] | [Aquarius    ]
        [Leo + Virgo ] | [Libra + Scorpio   ] | [Sag + Cap   ]
    """
    pad   = int(size * 0.05)
    inner = size - 2 * pad
    cell  = inner / 3.0
    ox, oy = pad, pad

    # ── Colours ──────────────────────────────────────────────────
    bg           = (252, 248, 242)   # warm off-white
    border_color = (58,  26,   0)    # dark brown
    grid_color   = (58,  26,   0)
    planet_color = (10,  26,  64)    # dark navy
    house_color  = (140, 100,  60)   # muted brown for house numbers
    sign_color   = (160, 120,  70)   # muted for sign labels

    im   = Image.new("RGB", (size, size), bg)
    draw = ImageDraw.Draw(im)

    # ── Outer border ──────────────────────────────────────────────
    bw = max(3, int(size * 0.012))
    draw.rectangle([pad // 4, pad // 4, size - pad // 4, size - pad // 4],
                   outline=border_color, width=bw)

    # ── 3x3 inner grid ────────────────────────────────────────────
    gw = max(2, int(size * 0.004))
    draw.rectangle([ox, oy, ox + inner, oy + inner],
                   outline=grid_color, width=gw)
    for i in range(1, 3):
        x = ox + i * cell
        y = oy + i * cell
        draw.line([(x, oy), (x, oy + inner)], fill=grid_color, width=gw)
        draw.line([(ox, y), (ox + inner, y)], fill=grid_color, width=gw)

    # ── Corner diagonal lines (Odia style) ────────────────────────
    x0, x1, x2, x3 = ox, ox + cell, ox + 2 * cell, ox + 3 * cell
    y0, y1, y2, y3 = oy, oy + cell, oy + 2 * cell, oy + 3 * cell
    draw.line([(x0, y0), (x1, y1)], fill=grid_color, width=gw)   # top-left
    draw.line([(x3, y0), (x2, y1)], fill=grid_color, width=gw)   # top-right
    draw.line([(x0, y3), (x1, y2)], fill=grid_color, width=gw)   # bot-left
    draw.line([(x3, y3), (x2, y2)], fill=grid_color, width=gw)   # bot-right

    # ── Load fonts ────────────────────────────────────────────────
    try:
        font_planet = ImageFont.truetype("DejaVuSans-Bold.ttf",
                                         size=max(13, int(size * 0.032)))
        font_house  = ImageFont.truetype("DejaVuSans-Bold.ttf",
                                         size=max(10, int(size * 0.020)))
        font_sign   = ImageFont.truetype("DejaVuSans.ttf",
                                         size=max(9,  int(size * 0.016)))
    except Exception:
        font_planet = ImageFont.load_default()
        font_house  = font_planet
        font_sign   = font_planet

    # ── Fixed ODIA sign positions (sign index 0=Aries … 11=Pisces) ──
    # Two-sign cells split vertically: upper = sign n, lower = sign n+1
    half = cell * 0.27
    SIGN_POS = {
        0:  (ox + 1.50*cell, oy + 0.50*cell - half, 'center'),  # Aries   (TC upper)
        1:  (ox + 1.50*cell, oy + 0.50*cell + half, 'center'),  # Taurus  (TC lower)
        2:  (ox + 0.34*cell, oy + 0.36*cell,        'center'),  # Gemini  (TL corner)
        3:  (ox + 0.34*cell, oy + 1.50*cell,        'left'  ),  # Cancer  (ML)
        4:  (ox + 0.34*cell, oy + 2.50*cell - half, 'left'  ),  # Leo     (BL upper)
        5:  (ox + 0.34*cell, oy + 2.50*cell + half, 'left'  ),  # Virgo   (BL lower)
        6:  (ox + 1.50*cell, oy + 2.50*cell - half, 'center'),  # Libra   (BC upper)
        7:  (ox + 1.50*cell, oy + 2.50*cell + half, 'center'),  # Scorpio (BC lower)
        8:  (ox + 2.66*cell, oy + 2.50*cell - half, 'right' ),  # Sagittarius (BR upper)
        9:  (ox + 2.66*cell, oy + 2.50*cell + half, 'right' ),  # Capricorn   (BR lower)
        10: (ox + 2.66*cell, oy + 1.50*cell,        'right' ),  # Aquarius (MR)
        11: (ox + 2.66*cell, oy + 0.36*cell,        'right' ),  # Pisces   (TR corner)
    }

    SIGN_NAMES = ['Ari','Tau','Gem','Can','Leo','Vir',
                  'Lib','Sco','Sag','Cap','Aqu','Pis']

    # ── Determine Lagna sign from first house cusp ─────────────────
    try:
        asc_degree      = float(house_cusps_degrees[0]) % 360.0
        lagna_sign_idx  = int(asc_degree / 30) % 12
    except Exception:
        lagna_sign_idx  = 0

    def house_of_sign(sign_idx):
        return (sign_idx - lagna_sign_idx) % 12 + 1

    # ── Group planets by SIGN index (Odia rule) ───────────────────
    sign_cells = {i: [] for i in range(12)}
    for pname, pdata in planet_data.items():
        try:
            full_deg  = float(pdata['full_degree'] if isinstance(pdata, dict)
                              else pdata) % 360.0
        except Exception:
            continue
        sign_idx = int(full_deg / 30) % 12
        label    = _planet_abbr(pname)
        if show_pada and isinstance(pdata, dict):
            p = pdata.get('pada')
            if p:
                label = f"{label} p{p}"
        sign_cells[sign_idx].append((pname, label))

    # ── Helper: measure text ──────────────────────────────────────
    def text_size(txt, fnt):
        try:
            bb = draw.textbbox((0, 0), txt, font=fnt)
            return bb[2] - bb[0], bb[3] - bb[1]
        except AttributeError:
            return draw.textsize(txt, font=fnt)

    # ── Draw house number labels at cell anchor points ─────────────
    # For each sign position, draw a small house-number label
    # slightly above-left of the planet area
    LABEL_OFFSET = {
        'center': (0, -int(cell * 0.30)),
        'left':   (int(cell * 0.06), -int(cell * 0.30)),
        'right':  (-int(cell * 0.06), -int(cell * 0.30)),
    }
    # Track which cell areas already got a house label (skip duplicates in same cell)
    labeled_cells = set()
    CELL_OF_SIGN = {
        0: 'TC', 1: 'TC',   # Aries+Taurus → top-center
        2: 'TL',             # Gemini → top-left
        3: 'ML',             # Cancer → mid-left
        4: 'BL', 5: 'BL',   # Leo+Virgo → bot-left
        6: 'BC', 7: 'BC',   # Libra+Scorpio → bot-center
        8: 'BR', 9: 'BR',   # Sag+Cap → bot-right
        10: 'MR',            # Aquarius → mid-right
        11: 'TR',            # Pisces → top-right
    }
    # Cell label anchor positions (one per cell, for house number badge)
    CELL_LABEL_POS = {
        'TC': (ox + 1.50*cell, oy + 0.08*cell, 'center'),
        'TL': (ox + 0.08*cell, oy + 0.08*cell, 'left'),
        'TR': (ox + 2.92*cell, oy + 0.08*cell, 'right'),
        'ML': (ox + 0.08*cell, oy + 1.08*cell, 'left'),
        'MR': (ox + 2.92*cell, oy + 1.08*cell, 'right'),
        'BL': (ox + 0.08*cell, oy + 2.08*cell, 'left'),
        'BC': (ox + 1.50*cell, oy + 2.08*cell, 'center'),
        'BR': (ox + 2.92*cell, oy + 2.08*cell, 'right'),
    }

    for sign_idx in range(12):
        cell_key = CELL_OF_SIGN[sign_idx]
        hnum     = house_of_sign(sign_idx)
        # For two-sign cells draw both house numbers on first visit only
        if cell_key in labeled_cells:
            continue
        # Collect all house numbers in this cell
        cell_signs = [s for s, c in CELL_OF_SIGN.items() if c == cell_key]
        hnums_in_cell = sorted(house_of_sign(s) for s in cell_signs)
        label_txt = " / ".join(str(h) for h in hnums_in_cell)
        lx, ly, anchor = CELL_LABEL_POS[cell_key]
        lw, lh = text_size(label_txt, font_house)
        if anchor == 'center':
            tx = lx - lw / 2
        elif anchor == 'right':
            tx = lx - lw
        else:
            tx = lx
        draw.text((tx, ly), label_txt, fill=house_color, font=font_house)
        labeled_cells.add(cell_key)

    # ── Draw planets ──────────────────────────────────────────────
    line_gap = max(3, int(size * 0.010))

    for sign_idx in range(12):
        items = sign_cells[sign_idx]
        if not items:
            continue

        px, py, anchor = SIGN_POS[sign_idx]
        labels = [lab for (_, lab) in items]

        # Measure total height stack
        heights = []
        for lab in labels:
            _, lh = text_size(lab, font_planet)
            heights.append(lh)
        total_h = sum(heights) + line_gap * (len(heights) - 1)
        cur_y   = py - total_h / 2

        for lab, lh in zip(labels, heights):
            lw, _ = text_size(lab, font_planet)
            if anchor == 'left':
                txp = px + int(cell * 0.04)
            elif anchor == 'right':
                txp = px - lw - int(cell * 0.04)
            else:
                txp = px - lw / 2

            draw.text((txp, cur_y), lab, fill=planet_color, font=font_planet)
            cur_y += lh + line_gap

    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()

# ---------- Numerology helpers ----------
CHALDEAN_MAP = {
    'A':1, 'I':1, 'J':1, 'Q':1, 'Y':1,
    'B':2, 'K':2, 'R':2,
    'C':3, 'G':3, 'L':3, 'S':3,
    'D':4, 'M':4, 'T':4,
    'E':5, 'H':5, 'N':5, 'X':5,
    'U':6, 'V':6, 'W':6,
    'O':7, 'Z':7,
    'F':8, 'P':8
}

def numerology_name_number(name: str) -> int:
    if not name:
        return None
    total = 0
    for ch in name.upper():
        if ch.isalpha():
            total += CHALDEAN_MAP.get(ch, 0)
    
    def reduce_to_digit(n):
        while n > 9:
            n = sum(int(d) for d in str(n))
        return n
    
    return reduce_to_digit(total)

def numerology_life_path(dob):
    parts = dob.strftime("%d%m%Y")
    s = sum(int(ch) for ch in parts)
    while s > 9:
        s = sum(int(d) for d in str(s))
    return s


def _build_ai_pdf_context(chart_data: dict, birth_data: dict) -> str:
    """Build a compact context string for the AI PDF summary (kept short to reduce tokens)."""
    try:
        planets = chart_data.get("planets", {}) or {}
        houses = chart_data.get("houses", {}) or {}
        dashas = chart_data.get("dashas", {}) or {}
        csl = chart_data.get("cuspal_sublords", {}) or {}

        def p(name):
            d = planets.get(name, {}) or {}
            return f"{name}:{d.get('sign','?')} {d.get('degree','?')} Nak:{d.get('nakshatra','?')}/{d.get('nakshatra_lord','?')} Sub:{d.get('sublord','?')} H:{d.get('house_whole', d.get('house_cuspal','?'))}"

        def h(key):
            d = houses.get(key, {}) or {}
            return f"{key}:{d.get('sign','?')} {d.get('degree','?')} CSL:{d.get('sublord','?')}"

        cur = (dashas.get("current") or {})
        up = (dashas.get("upcoming") or {})

        lines = [
            f"DOB:{birth_data.get('dob','?')} TOB:{birth_data.get('tob_display', birth_data.get('tob','?'))} Place:{birth_data.get('place','?')}",
            f"TZ:{(chart_data.get('location') or {}).get('tz_name','?')} LatLng:{(chart_data.get('location') or {}).get('lat','?')},{(chart_data.get('location') or {}).get('lng','?')}",
            f"Ayanamsa:{chart_data.get('ayanamsa','?')} Asc:{chart_data.get('asc_degree','?')}",
            f"{h('1st (Lagna)')}",
            "Planets: " + " | ".join([p(x) for x in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu") if x in planets]),
            "CSL key houses: " + ", ".join([f"{k}:{csl.get(str(k),'?')}" for k in (2, 6, 7, 10, 11)]),
            f"DashaNow:{cur.get('lord','?')} {cur.get('start','?')}→{cur.get('end','?')} | Next:{up.get('lord','?')} {up.get('start','?')}",
        ]
        return "\n".join(lines)
    except Exception:
        return ""


def _ai_pdf_summary(chart_data: dict, birth_data: dict) -> str | None:
    """
    Returns a short, fixed-structure summary for PDF or None on failure.
    Must never block PDF generation if OpenAI fails.
    """
    try:
        if client is None:
            return None
        context = _build_ai_pdf_context(chart_data, birth_data)
        if not context.strip():
            return None

        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are an expert KP astrologer. Write concise, practical guidance. "
                        "No medical/financial/legal claims. No disclaimers. "
                        "Output MUST be plain text with EXACT line counts per section.\n\n"
                        "Format:\n"
                        "PERSONA (10 lines)\n"
                        "- ... (10 lines)\n"
                        "CAREER (4 lines)\n"
                        "- ... (4 lines)\n"
                        "RELATIONSHIP & MARRIAGE (5 lines)\n"
                        "- ... (5 lines)\n"
                        "FINANCE (4 lines)\n"
                        "- ... (4 lines)\n\n"
                        "Each line must be a single bullet starting with '- '. "
                        "Use the provided context: asc, moon, CSL key houses (2,6,7,10,11), "
                        "planet houses, and current/upcoming dasha for timing. Keep it specific."
                    ),
                },
                {"role": "user", "content": context},
            ],
            max_tokens=300,
            temperature=0.5,
        )
        text = (resp.choices[0].message.content or "").strip()
        return text if text else None
    except Exception:
        return None


# ═══════════════════════════════════════════════════════════════════════
# NEW FEATURE: MUHURTHA KALAS (Rahu Kalam / Yama Kantam / Gulika Kalam)
# ═══════════════════════════════════════════════════════════════════════

def _get_sunrise_sunset_jd(date_val, lat, lng):
    """Return (jd_rise, jd_set) for the given date/location using SwissEph rise_trans."""
    try:
        jd_start = swe.julday(date_val.year, date_val.month, date_val.day, 0.0)
        geopos = (float(lng), float(lat), 0.0)   # swisseph: longitude first, then latitude
        rc_r, tret_r = swe.rise_trans(jd_start, swe.SUN, b"", swe.FLG_SWIEPH, 1, geopos, 1013.25, 15.0)
        rc_s, tret_s = swe.rise_trans(jd_start, swe.SUN, b"", swe.FLG_SWIEPH, 2, geopos, 1013.25, 15.0)
        if rc_r >= 0 and rc_s >= 0 and tret_r[0] > 0 and tret_s[0] > 0:
            return tret_r[0], tret_s[0]
    except Exception:
        pass
    # Fallback: approximate 6am / 6pm offset by longitude
    lng_h = float(lng) / 15.0
    jd_noon = swe.julday(date_val.year, date_val.month, date_val.day, 12.0 - lng_h)
    return jd_noon - 0.25, jd_noon + 0.25


def _jd_to_local_dt(jd, tz_name):
    """Convert a Julian Day (UT) to a timezone-aware local datetime."""
    y, m, d, h = swe.revjul(jd)
    hh = int(h); mm = int((h - hh) * 60); ss = int(((h - hh) * 60 - mm) * 60)
    utc_dt = datetime(int(y), int(m), int(d), hh, mm, ss, tzinfo=pytz.utc)
    try:
        return utc_dt.astimezone(pytz.timezone(tz_name))
    except Exception:
        return utc_dt


def compute_muhurtha_kalas(date_val, lat, lng, tz_name="Asia/Kolkata"):
    """
    Compute Rahu Kalam, Yama Kantam and Gulika Kalam for a given date and location.
    The daytime (sunrise → sunset) is divided into 8 equal slots.
    Slot assignments follow the standard Vedic weekday tables.
    Returns a dict, or None on failure.
    """
    jd_rise, jd_set = _get_sunrise_sunset_jd(date_val, lat, lng)
    if jd_rise is None or jd_set is None:
        return None
    sunrise_local = _jd_to_local_dt(jd_rise, tz_name)
    sunset_local  = _jd_to_local_dt(jd_set,  tz_name)
    day_secs = (sunset_local - sunrise_local).total_seconds()
    if day_secs <= 0:
        return None
    slot = timedelta(seconds=day_secs / 8)
    # Python weekday(): Mon=0 … Sun=6 → convert to astro (Sun=0 Mon=1 … Sat=6)
    astro_day = (date_val.weekday() + 1) % 7
    RAHU_SLOTS   = [8, 2, 7, 5, 6, 4, 3]
    YAMA_SLOTS   = [5, 4, 3, 2, 1, 7, 6]
    GULIKA_SLOTS = [7, 6, 5, 4, 3, 2, 1]
    def window(n):
        s = sunrise_local + slot * (n - 1)
        return s, s + slot
    return {
        'date':         date_val,
        'sunrise':      sunrise_local,
        'sunset':       sunset_local,
        'rahu_kalam':   window(RAHU_SLOTS[astro_day]),
        'yama_kantam':  window(YAMA_SLOTS[astro_day]),
        'gulika_kalam': window(GULIKA_SLOTS[astro_day]),
        'tz_name':      tz_name,
    }


# ═══════════════════════════════════════════════════════════════════════
# NEW FEATURE: KP SIGNIFICATORS
# ═══════════════════════════════════════════════════════════════════════

def compute_kp_significators(chart_result):
    """
    KP Significators — classical levels on cuspal (Placidus) occupancy, with
    Rahu/Ketu agency; delegated to analysis.significator_strength.
    Returns dict: planet_name → {occupied_house, owned_houses, signified_houses}
    """
    from analysis.significator_strength import significators_from_app_chart
    return significators_from_app_chart(chart_result)


# ═══════════════════════════════════════════════════════════════════════
# NEW FEATURE: CURRENT TRANSITS
# ═══════════════════════════════════════════════════════════════════════

def compute_current_transits(natal_chart):
    """
    Compute current sidereal planetary positions using Lahiri ayanamsa —
    the same ayanamsa as the natal chart. Zero risk of calculation drift.
    Returns dict: planet_name → transit data with natal comparison fields.
    """
    swe.set_sid_mode(swe.SIDM_LAHIRI)
    now    = datetime.utcnow()
    jd_now = swe.julday(now.year, now.month, now.day,
                        now.hour + now.minute / 60.0 + now.second / 3600.0)
    PLANET_IDS = {
        'Sun': swe.SUN, 'Moon': swe.MOON, 'Mars': swe.MARS,
        'Mercury': swe.MERCURY, 'Jupiter': swe.JUPITER,
        'Venus': swe.VENUS, 'Saturn': swe.SATURN, 'Rahu': swe.TRUE_NODE,
    }
    natals = natal_chart.get('planets', {}) or {}
    result = {}
    for pname, pid in PLANET_IDS.items():
        try:
            res, _ = swe.calc_ut(jd_now, pid, swe.FLG_SWIEPH | swe.FLG_SIDEREAL)
            lon    = float(res[0]) % 360.0
            sign, deg_in = deg_to_sign_index_and_offset(lon)
            nak_name, nak_lord, _, _ = get_nakshatra_and_pada(lon)
            nat = natals.get(pname) or {}
            result[pname] = {
                'full_degree':     lon,
                'sign':            sign,
                'degree':          decdeg_to_dms_string(deg_in),
                'nakshatra':       nak_name,
                'nakshatra_lord':  nak_lord,
                'sublord':         get_sublord_kp_standard(lon),
                'natal_sign':      nat.get('sign',      '–'),
                'natal_degree':    nat.get('degree',     '–'),
                'natal_nakshatra': nat.get('nakshatra',  '–'),
            }
        except Exception:
            pass
    # Ketu = Rahu + 180°
    if 'Rahu' in result:
        ketu_lon = (result['Rahu']['full_degree'] + 180.0) % 360.0
        sign, deg_in = deg_to_sign_index_and_offset(ketu_lon)
        nak_name, nak_lord, _, _ = get_nakshatra_and_pada(ketu_lon)
        nat_k = natals.get('Ketu') or {}
        result['Ketu'] = {
            'full_degree':     ketu_lon,
            'sign':            sign,
            'degree':          decdeg_to_dms_string(deg_in),
            'nakshatra':       nak_name,
            'nakshatra_lord':  nak_lord,
            'sublord':         get_sublord_kp_standard(ketu_lon),
            'natal_sign':      nat_k.get('sign',     '–'),
            'natal_degree':    nat_k.get('degree',    '–'),
            'natal_nakshatra': nat_k.get('nakshatra', '–'),
        }
    return result


def generate_pdf_report(birth_data, chart_data, name=None, numerology=None, include_ai_summary: bool = False):
    """Generate PDF report."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=0.45*inch, rightMargin=0.45*inch, topMargin=0.5*inch, bottomMargin=0.5*inch)
    story = []
    styles = getSampleStyleSheet()
    
    title_style = ParagraphStyle('CustomTitle', parent=styles['Heading1'],
                                fontSize=16, textColor=colors.HexColor('#8B4513'),
                                alignment=TA_CENTER, spaceAfter=12)
    
    story.append(Paragraph("🙏 KP ASTROLOGY CHART REPORT", title_style))
    story.append(Spacer(1, 0.1*inch))

    # AI Summary (optional). If model/quota fails, continue without it.
    if include_ai_summary:
        ai_text = _ai_pdf_summary(chart_data, birth_data)
        if ai_text:
            story.append(Paragraph("AI Summary (Concise)", styles["Heading3"]))
            for line in ai_text.splitlines():
                line = line.strip()
                if not line:
                    continue
                # Keep headings readable; bullets as normal text
                if line.upper() in ("PERSONA (10 LINES)", "CAREER (4 LINES)", "RELATIONSHIP & MARRIAGE (5 LINES)", "FINANCE (4 LINES)"):
                    story.append(Spacer(1, 0.05 * inch))
                    story.append(Paragraph(line, styles["Heading4"]))
                else:
                    story.append(Paragraph(html.escape(line), styles["Normal"]))
            story.append(Spacer(1, 0.15*inch))
    
    # Birth details table
    birth_table_data = [
        ["Name:", name or ""],
        ["Date of Birth:", str(birth_data['dob'])],
        ["Time of Birth:", birth_data.get('tob_display', birth_data['tob'].strftime('%I:%M %p'))],
        ["Place of Birth:", birth_data['place']],
        ["Gender:", birth_data['gender']],
        ["Coordinates:", f"{chart_data['location']['lat']:.3f}°, {chart_data['location']['lng']:.3f}°"],
        ["Ayanamsa:", f"{chart_data.get('ayanamsa', 24.0):.2f}°"]
    ]

    # === ADD FULL 12 CSLs TO PDF ===
    csl_all = chart_data.get("cuspal_sublords", {}) or st.session_state.get("cuspal_sublords", {})

    
    if numerology:
        birth_table_data.append(["Name Number:", str(numerology.get('name_number', ''))])
        birth_table_data.append(["Life Path:", str(numerology.get('life_path', ''))])
    
    birth_table = Table(birth_table_data, colWidths=[1.6*inch, 4.4*inch])
    birth_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#FFF8DC')),
        ('GRID', (0,0), (-1,-1), 0.5, colors.grey),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('FONTNAME', (0,0), (0,-1), 'Helvetica-Bold')
    ]))
    story.append(birth_table)
    story.append(Spacer(1, 0.15*inch))

    # --- Insert near top of generate_pdf_report, after styles defined ---
    wrap_style = ParagraphStyle(
        'Wrap',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=7,
        leading=8,
        alignment=TA_LEFT,
        wordWrap='LTR',
    )

    # Planetary positions table
    # Planetary positions table (wrapped Paragraph cells, 10 columns)
    planet_table_data = [
        [
            "House","Entity","Sign","Degree","Nakshatra",
            "Pada","Nak Lord","Sub-lord","Sign Lord","Cusp Sublord"
        ]
    ]

    # Reuse wrap_style (already defined above)
    def P(text):
        text = "" if text is None else str(text)
        return Paragraph(html.escape(text), wrap_style)

    # Ascendant row (use Paragraphs to allow wrapping)
    asc_house = chart_data['houses']['1st (Lagna)']
    csl_all_pdf = chart_data.get('cuspal_sublords', {}) or (st.session_state.get("cuspal_sublords", {}))
    planet_table_data.append([
        P("1 (Lagna)"),
        P("Ascendant"),
        P(asc_house.get('sign','')),
        P(asc_house.get('degree','')),
        P(asc_house.get('nakshatra','')),
        P(str(asc_house.get('pada',''))),
        P(asc_house.get('nakshatra_lord','')),
        P(asc_house.get('sublord','')),
        P(SIGN_RULERS.get(asc_house.get('sign',''), '')),
        P(csl_all_pdf.get("1",""))
    ])

    # Group planets by whole-sign house (fall back to cuspal)
    house_map = {i: [] for i in range(1,13)}
    for pname, pdata in chart_data['planets'].items():
        hnum = pdata.get('house_whole') or pdata.get('house_cuspal') or get_house_number_whole_sign(pdata['full_degree'], chart_data['asc_degree'])
        house_map[int(hnum)].append((pname, pdata))

    # Add planet rows (use Paragraph for each cell)
    for h in range(1, 13):
        for pname, pdata in house_map[h]:
            planet_table_data.append([
                P(str(h)),
                P(pname + (" (R)" if pname in ("Rahu","Ketu") else "")),
                P(pdata.get('sign','')),
                P(pdata.get('degree','')),
                P(pdata.get('nakshatra','')),
                P(str(pdata.get('pada',''))),
                P(pdata.get('nakshatra_lord','')),
                P(pdata.get('sublord','')),
                P(pdata.get('sign_lord','')),
                P(csl_all_pdf.get(str(h), ""))
            ])

    # Ten column widths that fit your A4 printable area with the margins used above
    col_widths = [
        0.45*inch,  # House
        1.00*inch,  # Entity
        0.7*inch,   # Sign
        0.8*inch,   # Degree
        1.6*inch,   # Nakshatra
        0.35*inch,  # Pada
        0.8*inch,   # Nak Lord
        0.8*inch,   # Sub-lord
        0.8*inch,   # Sign Lord
        1.0*inch    # Cusp Sublord
    ]

    planet_table = Table(planet_table_data, colWidths=col_widths, repeatRows=1)
    planet_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#E8E8E8')),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 7),
        ('GRID', (0,0), (-1,-1), 0.35, colors.grey),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('ALIGN', (0, 0), (0, -1), 'CENTER'),
        ('LEFTPADDING', (0,0), (-1,-1), 4),
        ('RIGHTPADDING', (0,0), (-1,-1), 4),
        ('TOPPADDING', (0,0), (-1,-1), 3),
        ('BOTTOMPADDING', (0,0), (-1,-1), 3),
    ]))
    story.append(planet_table)
    story.append(Spacer(1, 0.15*inch))

    # Chart image
    png_bytes = render_chart_png_bytes_pil(chart_data['planets'], chart_data['house_cusps_degrees'], size=1200, show_pada=True)
    img_io = io.BytesIO(png_bytes)
    img = RLImage(img_io, width=4.5*inch, height=4.5*inch) 
    story.append(img)

    # --- Vimshottari Dasha + Antardasha table with durations (years) ---
    from datetime import datetime as _dt

    # load raw dashas from chart_data / session
    raw_dashas = None
    if isinstance(chart_data.get('dashas'), dict) and chart_data['dashas'].get('raw'):
        raw_dashas = list(chart_data['dashas']['raw'])
    elif st.session_state.get("chart_result", {}).get('raw_dashas'):
        raw_dashas = list(st.session_state["chart_result"]['raw_dashas'])

    # normalize: ensure dates are datetimes
    def _ensure_dt(x):
        if isinstance(x, _dt):
            return x
        try:
            return _dt.fromisoformat(str(x))
        except Exception:
            try:
                return _dt.strptime(str(x), "%Y-%m-%d")
            except Exception:
                return None

    if raw_dashas:
        # ensure each item has datetime objects
        for r in raw_dashas:
            if not isinstance(r.get('start'), _dt):
                r['start'] = _ensure_dt(r.get('start')) or r.get('start')
            if not isinstance(r.get('end'), _dt):
                r['end'] = _ensure_dt(r.get('end')) or r.get('end')

        # apply 100-year horizon relative to first mahadasha start
        first_start = raw_dashas[0].get('start')
        if isinstance(first_start, _dt):
            horizon_end = first_start + timedelta(days=365.25 * 100.0)
            filtered = []
            for r in raw_dashas:
                r_start = r.get('start')
                if not isinstance(r_start, _dt):
                    continue
                if r_start <= horizon_end:
                    # if r['end'] extends past horizon, clamp it
                    if isinstance(r.get('end'), _dt) and r['end'] > horizon_end:
                        r = r.copy()
                        r['end'] = horizon_end
                        r['years'] = (r['end'] - r['start']).days / 365.25
                    filtered.append(r)
            raw_dashas = filtered
        else:
            # if first_start is not a datetime, fall back to trimming the first ~12 dasha items
            raw_dashas = raw_dashas[:12]

    # --- FINAL ADJUSTMENT: Match Reference Image Structure and Values ---
    if raw_dashas:
        story.append(Spacer(1, 0.2*inch))
        story.append(Paragraph("Vimshottari Dasha: Complete Life Timeline (Mahadasha & Antardasha)", styles['Heading3']))

        dash_table_data = [["MAHADASHA", "MAHA PERIOD", "YRS", "ANTARDASHA", "ANTAR PERIOD", "YRS"]]
        now_dt = datetime.now()
        for maha in raw_dashas:
            antars = compute_antardashas(maha)
            first_row = True
            for antar in antars:
                is_cur_antar = antar['start'] <= now_dt <= antar['end']
                maha_cell   = maha['lord'].upper() if first_row else ""
                maha_period = (f"{maha['start'].strftime('%b %Y')} \u2013 {maha['end'].strftime('%b %Y')}"
                               if first_row else "")
                maha_yrs    = f"{maha['years']:.1f}" if first_row else ""
                dash_table_data.append([
                    maha_cell,
                    maha_period,
                    maha_yrs,
                    antar['lord'].upper() + (" \u25c0" if is_cur_antar else ""),
                    f"{antar['start'].strftime('%b %Y')} \u2013 {antar['end'].strftime('%b %Y')}",
                    f"{antar['years']:.1f}",
                ])
                first_row = False

        dt_style_cmds = [
            ('BACKGROUND',    (0, 0), (-1,  0), colors.HexColor('#8B4513')),
            ('TEXTCOLOR',     (0, 0), (-1,  0), colors.white),
            ('FONTNAME',      (0, 0), (-1,  0), 'Helvetica-Bold'),
            ('FONTSIZE',      (0, 0), (-1, -1), 8),
            ('GRID',          (0, 0), (-1, -1), 0.4, colors.HexColor('#CCCCCC')),
            ('VALIGN',        (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING',    (0, 0), (-1, -1), 3),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
            ('ALIGN',         (2, 0), (2,  -1), 'CENTER'),
            ('ALIGN',         (5, 0), (5,  -1), 'CENTER'),
        ]
        for i in range(1, len(dash_table_data)):
            bg = colors.HexColor('#FDF8F0') if i % 2 == 0 else colors.white
            if '\u25c0' in str(dash_table_data[i][3]):
                bg = colors.HexColor('#FFE8C0')
            dt_style_cmds.append(('BACKGROUND', (0, i), (-1, i), bg))
        dt = Table(dash_table_data,
                   colWidths=[0.95*inch, 1.4*inch, 0.45*inch, 0.95*inch, 1.4*inch, 0.45*inch],
                   repeatRows=1)
        dt.setStyle(TableStyle(dt_style_cmds))
        story.append(dt)

        story.append(Spacer(1, 0.1*inch))

    # ── KP Significators ────────────────────────────────────────────
    try:
        story.append(Spacer(1, 0.2*inch))
        story.append(Paragraph("KP Significators", styles['Heading3']))
        sig_data = compute_kp_significators(chart_data)
        sig_rows = [["PLANET", "OCCUPIED HOUSE", "OWNED HOUSES", "SIGNIFIED HOUSES"]]
        for pname in ['Sun', 'Moon', 'Mars', 'Mercury', 'Jupiter', 'Venus', 'Saturn', 'Rahu', 'Ketu']:
            s = sig_data.get(pname)
            if not s:
                continue
            sig_rows.append([
                pname,
                str(s['occupied_house']) if s['occupied_house'] else "–",
                ", ".join(str(h) for h in s['owned_houses'])     or "–",
                ", ".join(str(h) for h in s['signified_houses']) or "–",
            ])
        sig_t = Table(sig_rows, colWidths=[1.1*inch, 1.3*inch, 1.4*inch, 2.2*inch], repeatRows=1)
        sig_cmds = [
            ('BACKGROUND',    (0, 0), (-1,  0), colors.HexColor('#8B4513')),
            ('TEXTCOLOR',     (0, 0), (-1,  0), colors.white),
            ('FONTNAME',      (0, 0), (-1,  0), 'Helvetica-Bold'),
            ('FONTSIZE',      (0, 0), (-1, -1), 8.5),
            ('GRID',          (0, 0), (-1, -1), 0.4, colors.HexColor('#CCCCCC')),
            ('VALIGN',        (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING',    (0, 0), (-1, -1), 3),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ]
        for i in range(1, len(sig_rows)):
            sig_cmds.append(('BACKGROUND', (0, i), (-1, i),
                             colors.HexColor('#FDF8F0') if i % 2 == 0 else colors.white))
        sig_t.setStyle(TableStyle(sig_cmds))
        story.append(sig_t)
    except Exception as _e:
        story.append(Paragraph(f"KP Significators unavailable: {_e}", styles['Normal']))

    # ── Current Transits ────────────────────────────────────────────
    try:
        story.append(Spacer(1, 0.2*inch))
        story.append(Paragraph(
            f"Current Planetary Transits  ({datetime.now().strftime('%d %b %Y')})",
            styles['Heading3']))
        transits = compute_current_transits(chart_data)
        tr_rows  = [["PLANET", "TRANSIT SIGN", "TRANSIT NAK.", "SUBLORD", "NATAL SIGN", "NATAL NAK."]]
        for pname in ['Sun', 'Moon', 'Mars', 'Mercury', 'Jupiter', 'Venus', 'Saturn', 'Rahu', 'Ketu']:
            t = transits.get(pname)
            if not t:
                continue
            tr_rows.append([
                pname,
                t.get('sign',            '–'),
                t.get('nakshatra',        '–'),
                t.get('sublord',          '–'),
                t.get('natal_sign',       '–'),
                t.get('natal_nakshatra',  '–'),
            ])
        tr_t = Table(tr_rows, colWidths=[0.85*inch, 0.9*inch, 1.1*inch, 1.0*inch, 0.9*inch, 1.25*inch], repeatRows=1)
        tr_cmds = [
            ('BACKGROUND',    (0, 0), (-1,  0), colors.HexColor('#2c4a7c')),
            ('TEXTCOLOR',     (0, 0), (-1,  0), colors.white),
            ('FONTNAME',      (0, 0), (-1,  0), 'Helvetica-Bold'),
            ('FONTSIZE',      (0, 0), (-1, -1), 8),
            ('GRID',          (0, 0), (-1, -1), 0.4, colors.HexColor('#CCCCCC')),
            ('VALIGN',        (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING',    (0, 0), (-1, -1), 3),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ]
        for i in range(1, len(tr_rows)):
            tr_cmds.append(('BACKGROUND', (0, i), (-1, i),
                            colors.HexColor('#F0F4F8') if i % 2 == 0 else colors.white))
        tr_t.setStyle(TableStyle(tr_cmds))
        story.append(tr_t)
    except Exception as _e:
        story.append(Paragraph(f"Transits unavailable: {_e}", styles['Normal']))

    # ── Muhurtha Kalas for today ─────────────────────────────────────
    try:
        story.append(Spacer(1, 0.2*inch))
        today = datetime.now().date()
        loc   = chart_data.get('location', {}) or {}
        tz_nm = loc.get('tz_name', 'Asia/Kolkata')
        mk    = compute_muhurtha_kalas(today, loc.get('lat', 20.0), loc.get('lng', 78.0), tz_nm)
        if mk:
            story.append(Paragraph(
                f"Daily Muhurtha Kalas  —  {today.strftime('%A, %d %b %Y')}  ({tz_nm})",
                styles['Heading3']))
            def _fmt(pair):
                s, e = pair
                return f"{s.strftime('%I:%M %p')} \u2013 {e.strftime('%I:%M %p')}"
            mk_rows = [
                ["KALA",         "TIME",                         "GUIDANCE"],
                ["Sunrise",      mk['sunrise'].strftime('%I:%M %p'), "Start of daytime"],
                ["Rahu Kalam",   _fmt(mk['rahu_kalam']),         "Avoid new beginnings / important decisions"],
                ["Yama Kantam",  _fmt(mk['yama_kantam']),        "Inauspicious for travel & new ventures"],
                ["Gulika Kalam", _fmt(mk['gulika_kalam']),       "Avoid auspicious ceremonies"],
                ["Sunset",       mk['sunset'].strftime('%I:%M %p'), "End of daytime"],
            ]
            mk_t = Table(mk_rows, colWidths=[1.3*inch, 1.7*inch, 3.0*inch], repeatRows=1)
            mk_cmds = [
                ('BACKGROUND',    (0, 0), (-1,  0), colors.HexColor('#4a3728')),
                ('TEXTCOLOR',     (0, 0), (-1,  0), colors.white),
                ('FONTNAME',      (0, 0), (-1,  0), 'Helvetica-Bold'),
                ('GRID',          (0, 0), (-1, -1), 0.4, colors.HexColor('#CCCCCC')),
                ('FONTSIZE',      (0, 0), (-1, -1), 8.5),
                ('VALIGN',        (0, 0), (-1, -1), 'MIDDLE'),
                ('TOPPADDING',    (0, 0), (-1, -1), 4),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
                ('BACKGROUND',    (0, 2), (-1,  4), colors.HexColor('#FFF5E6')),
            ]
            mk_t.setStyle(TableStyle(mk_cmds))
            story.append(mk_t)
    except Exception as _e:
        story.append(Paragraph(f"Muhurtha Kalas unavailable: {_e}", styles['Normal']))

    # ── Pratyantardasha Detail (Jan 2023 onwards) ────────────────────
    try:
        _raw_praty = (chart_data.get('dashas') or {}).get('raw') or []
        if _raw_praty:
            praty_window_start = datetime.now() - timedelta(days=365.25 * 3)
            praty_window_end   = datetime.now() + timedelta(days=365.25 * 8)
            story.append(Spacer(1, 0.25*inch))
            story.append(Paragraph(
                f"Pratyantardasha Detail  ({praty_window_start.strftime('%b %Y')} \u2013 {praty_window_end.strftime('%b %Y')})",
                styles['Heading3']))
            praty_data = [["DASA", "ANTARDASHA", "PRATYANTARDASHA", "DATE", "MONTH", "YEAR"]]
            for maha in _raw_praty:
                if not isinstance(maha.get('start'), datetime) or not isinstance(maha.get('end'), datetime):
                    continue
                if maha['end'] < praty_window_start or maha['start'] > praty_window_end:
                    continue
                for antar in compute_antardashas(maha):
                    if antar['end'] < praty_window_start or antar['start'] > praty_window_end:
                        continue
                    for p in compute_pratyantardashas(antar):
                        if p['end'] < praty_window_start or p['start'] > praty_window_end:
                            continue
                        praty_data.append([
                            maha['lord'].upper(),
                            antar['lord'].upper(),
                            p['lord'].upper(),
                            p['start'].strftime('%d'),
                            p['start'].strftime('%m'),
                            p['start'].strftime('%Y'),
                        ])
            praty_cmds = [
                ('BACKGROUND',    (0, 0), (-1,  0), colors.HexColor('#4a3728')),
                ('TEXTCOLOR',     (0, 0), (-1,  0), colors.white),
                ('FONTNAME',      (0, 0), (-1,  0), 'Helvetica-Bold'),
                ('FONTSIZE',      (0, 0), (-1, -1), 7.5),
                ('GRID',          (0, 0), (-1, -1), 0.4, colors.HexColor('#CCCCCC')),
                ('VALIGN',        (0, 0), (-1, -1), 'MIDDLE'),
                ('TOPPADDING',    (0, 0), (-1, -1), 2),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
                ('ALIGN',         (3, 0), (-1, -1), 'CENTER'),
            ]
            for i in range(1, len(praty_data)):
                praty_cmds.append(('BACKGROUND', (0, i), (-1, i),
                                   colors.HexColor('#FDF8F0') if i % 2 == 0 else colors.white))
            pt = Table(praty_data,
                       colWidths=[1.1*inch, 1.2*inch, 1.5*inch, 0.6*inch, 0.65*inch, 0.75*inch],
                       repeatRows=1)
            pt.setStyle(TableStyle(praty_cmds))
            story.append(pt)
            story.append(Spacer(1, 0.1*inch))
    except Exception as _e:
        story.append(Paragraph(f"Pratyantardasha unavailable: {_e}", styles['Normal']))

    doc.build(story)
    buffer.seek(0)
    return buffer


# ----------------- Organization / Team Analysis -----------------
def _org_planet_house(chart_data: dict, planet_name: str) -> str:
    pdata = (chart_data.get("planets") or {}).get(planet_name, {}) or {}
    return str(pdata.get("house_whole") or pdata.get("house_cuspal") or "N/A")


def _org_future_dasha_windows(chart_data: dict, horizon_years: int = 15) -> list[dict]:
    """Return future maha/antar windows so AI forecasts stay anchored to current and upcoming years."""
    raw_dashas = list(((chart_data.get("dashas") or {}).get("raw")) or [])
    now = datetime.now()
    horizon = now + timedelta(days=365.25 * horizon_years)
    windows = []

    for maha in raw_dashas:
        m_start = maha.get("start")
        m_end = maha.get("end")
        if not isinstance(m_start, datetime) or not isinstance(m_end, datetime):
            continue
        if m_end < now or m_start > horizon:
            continue

        windows.append(
            {
                "level": "Mahadasha",
                "lord": maha.get("lord", ""),
                "start": max(m_start, now).strftime("%Y-%m-%d"),
                "end": min(m_end, horizon).strftime("%Y-%m-%d"),
                "planet_house": _org_planet_house(chart_data, maha.get("lord", "")),
            }
        )

        for antar in compute_antardashas(maha):
            a_start = antar.get("start")
            a_end = antar.get("end")
            if not isinstance(a_start, datetime) or not isinstance(a_end, datetime):
                continue
            if a_end < now or a_start > horizon:
                continue
            windows.append(
                {
                    "level": "Antardasha",
                    "lord": f"{maha.get('lord', '')}/{antar.get('lord', '')}",
                    "start": max(a_start, now).strftime("%Y-%m-%d"),
                    "end": min(a_end, horizon).strftime("%Y-%m-%d"),
                    "planet_house": _org_planet_house(chart_data, antar.get("lord", "")),
                }
            )

    return windows[:36]


def _org_ai_payload(
    org_payload: dict,
    chart_data: dict,
    horizon_years: int = 15,
    match_payload: dict | None = None,
    match_chart: dict | None = None,
) -> dict:
    houses = chart_data.get("houses", {}) or {}
    planets = chart_data.get("planets", {}) or {}
    dashas = chart_data.get("dashas", {}) or {}

    def house_summary(house_name: str) -> dict:
        house = houses.get(house_name, {}) or {}
        return {
            "sign": house.get("sign", ""),
            "degree": house.get("degree", ""),
            "nakshatra": house.get("nakshatra", ""),
            "nakshatra_lord": house.get("nakshatra_lord", ""),
            "sublord": house.get("sublord", ""),
        }

    def planet_summary(planet_name: str) -> dict:
        planet = planets.get(planet_name, {}) or {}
        return {
            "sign": planet.get("sign", ""),
            "degree": planet.get("degree", ""),
            "nakshatra": planet.get("nakshatra", ""),
            "nakshatra_lord": planet.get("nakshatra_lord", ""),
            "sublord": planet.get("sublord", ""),
            "house": planet.get("house_whole") or planet.get("house_cuspal") or "",
        }

    payload = {
        "organization": org_payload,
        "analysis_date": datetime.now().strftime("%Y-%m-%d"),
        "forecast_horizon": f"{datetime.now().year}-{(datetime.now() + timedelta(days=365.25 * horizon_years)).year}",
        "instruction": (
            "Forecast only from the analysis_date forward. Mention past/foundation facts only as chart context. "
            "Every timing bullet must include a concrete future date range or year range."
        ),
        "foundation_chart": {
            "location": chart_data.get("location", {}),
            "ayanamsa": chart_data.get("ayanamsa", ""),
            "key_houses": {
                "1_identity_brand": house_summary("1st (Lagna)"),
                "6_competition_disputes": house_summary("6th"),
                "7_public_alliances_opposition": house_summary("7th"),
                "10_authority_reputation": house_summary("10th"),
                "11_gains_support_base": house_summary("11th"),
            },
            "key_planets": {
                name: planet_summary(name)
                for name in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu")
                if name in planets
            },
        },
        "current_dasha": dashas.get("current"),
        "upcoming_dasha": dashas.get("upcoming"),
        "future_dasha_windows": _org_future_dasha_windows(chart_data, horizon_years),
    }

    if match_payload and match_chart:
        match_houses = match_chart.get("houses", {}) or {}
        match_planets = match_chart.get("planets", {}) or {}
        match_dashas = match_chart.get("dashas", {}) or {}
        payload["match_event"] = {
            "match_details": match_payload,
            "instruction": (
                "For a game/match, give an astrological edge/lean only, never a guaranteed winner. "
                "If opponent is provided, compare the remembered organisation/team as Team A against Team B. "
                "If opponent is blank, forecast Team A's event performance, momentum, risks, and likely outcome themes."
            ),
            "event_chart": {
                "location": match_chart.get("location", {}),
                "key_houses": {
                    "1_team_a": house_summary_from(match_houses, "1st (Lagna)"),
                    "6_competition": house_summary_from(match_houses, "6th"),
                    "7_team_b_opponent": house_summary_from(match_houses, "7th"),
                    "10_result_status": house_summary_from(match_houses, "10th"),
                    "11_gain_victory": house_summary_from(match_houses, "11th"),
                    "12_loss_pressure": house_summary_from(match_houses, "12th"),
                },
                "moon": planet_summary_from(match_planets, "Moon"),
                "current_dasha": match_dashas.get("current"),
                "upcoming_dasha": match_dashas.get("upcoming"),
            },
        }

    return payload


def house_summary_from(houses: dict, house_name: str) -> dict:
    house = houses.get(house_name, {}) or {}
    return {
        "sign": house.get("sign", ""),
        "degree": house.get("degree", ""),
        "nakshatra": house.get("nakshatra", ""),
        "nakshatra_lord": house.get("nakshatra_lord", ""),
        "sublord": house.get("sublord", ""),
    }


def planet_summary_from(planets: dict, planet_name: str) -> dict:
    planet = planets.get(planet_name, {}) or {}
    return {
        "sign": planet.get("sign", ""),
        "degree": planet.get("degree", ""),
        "nakshatra": planet.get("nakshatra", ""),
        "nakshatra_lord": planet.get("nakshatra_lord", ""),
        "sublord": planet.get("sublord", ""),
        "house": planet.get("house_whole") or planet.get("house_cuspal") or "",
    }


def _org_ai_report(
    org_payload: dict,
    chart_data: dict,
    match_payload: dict | None = None,
    match_chart: dict | None = None,
) -> str | None:
    """
    Returns an AI-generated report for an organization/team based on foundation details.
    Returns None on failure so PDF generation still works.
    """
    try:
        if client is None:
            return None
        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are AstroGen, an astrologer who can do foundation-chart style readings for organizations "
                        "(political parties, football clubs, sports teams, companies). "
                        "Be practical, concise, and non-inflammatory. "
                        "Do NOT provide targeted persuasion, endorsements, or instructions for wrongdoing. "
                        "No medical/legal/financial guarantees. Do not discuss the past except one short foundation context line. "
                        "The forecast must be anchored to the supplied analysis_date and future dasha windows.\n\n"
                        "Return plain text with this structure:\n"
                        "CURRENT PHASE (4 bullets for analysis_date through next 18 months)\n"
                        "NEXT 3 YEARS (5 bullets with date ranges)\n"
                        "YEARS 4-7 (5 bullets with year ranges)\n"
                        "YEARS 8-15 (5 bullets with year ranges)\n"
                        "WATCHPOINTS (5 bullets with likely event themes and dates)\n"
                        "MATCH / EVENT EDGE (only if match_event is provided: 6 bullets with Team A lean/performance, opponent risks if available, and confidence)\n"
                        "STRATEGIC GUIDANCE (5 bullets tied to future periods)\n\n"
                        "Each bullet must start with '- '. Each timing bullet must include a date range or year range. "
                        "Use language like 'likely themes', 'watch for', 'favourable for', and 'edge/lean'; avoid certainty. "
                        "For match predictions, never mention betting, odds, stakes, or guaranteed outcomes."
                    ),
                },
                {
                    "role": "user",
                    "content": json.dumps(
                        _org_ai_payload(org_payload, chart_data, match_payload=match_payload, match_chart=match_chart),
                        ensure_ascii=False,
                        default=str,
                    ),
                },
            ],
            max_tokens=1400,
            temperature=0.6,
        )
        text = (resp.choices[0].message.content or "").strip()
        return text if text else None
    except Exception:
        return None


def _calculate_org_foundation_chart(org_date, org_time, org_place: str, lat_val=None, lng_val=None):
    """Calculate an org foundation chart without leaking individual birth coordinates."""
    had_birth_details = "birth_details" in st.session_state
    previous_birth_details = st.session_state.get("birth_details")
    try:
        st.session_state["birth_details"] = {
            "lat": lat_val if lat_val is not None else None,
            "lng": lng_val if lng_val is not None else None,
        }
        place_for_chart = org_place.strip() or "Manual coordinates"
        return calculate_comprehensive_chart(org_date, org_time, place_for_chart)
    finally:
        if had_birth_details:
            st.session_state["birth_details"] = previous_birth_details
        else:
            st.session_state.pop("birth_details", None)


def _org_house_row(chart_data: dict, house_name: str, meaning: str) -> list[str]:
    house = (chart_data.get("houses") or {}).get(house_name, {}) or {}
    return [
        meaning,
        house_name,
        house.get("sign", ""),
        house.get("nakshatra", ""),
        house.get("sublord", ""),
    ]


def _org_non_ai_forecast_lines(chart_data: dict, org_payload: dict) -> list[str]:
    """Create a deterministic KP-style organisation forecast when AI is off/unavailable."""
    houses = chart_data.get("houses", {}) or {}
    planets = chart_data.get("planets", {}) or {}
    dashas = chart_data.get("dashas", {}) or {}
    category = org_payload.get("category", "organization")

    lagna = houses.get("1st (Lagna)", {}) or {}
    sixth = houses.get("6th", {}) or {}
    seventh = houses.get("7th", {}) or {}
    tenth = houses.get("10th", {}) or {}
    eleventh = houses.get("11th", {}) or {}
    moon = planets.get("Moon", {}) or {}
    sun = planets.get("Sun", {}) or {}
    current = dashas.get("current") or {}
    upcoming = dashas.get("upcoming") or {}

    def house_of(planet_name: str) -> str:
        pdata = planets.get(planet_name, {}) or {}
        return str(pdata.get("house_whole") or pdata.get("house_cuspal") or "N/A")

    lines = [
        (
            f"- Foundation identity: Lagna in {lagna.get('sign', 'N/A')} with {lagna.get('sublord', 'N/A')} sublord "
            f"shows the core operating style and public personality of this {category.lower()}."
        ),
        (
            f"- Leadership signal: Sun in {sun.get('sign', 'N/A')} / {sun.get('nakshatra', 'N/A')} "
            f"placed around house {house_of('Sun')} highlights how authority, visibility, and senior decision-making express."
        ),
        (
            f"- Public mood: Moon in {moon.get('sign', 'N/A')} / {moon.get('nakshatra', 'N/A')} "
            f"placed around house {house_of('Moon')} indicates the emotional tone of supporters, members, or customers."
        ),
        (
            f"- Competition and pressure: 6th cusp sublord {sixth.get('sublord', 'N/A')} points to how the organisation handles "
            "rivals, disputes, execution discipline, and day-to-day problem solving."
        ),
        (
            f"- Public relationships: 7th cusp sublord {seventh.get('sublord', 'N/A')} describes alliances, opposition, partnerships, "
            "and the way the organisation is received by outsiders."
        ),
        (
            f"- Reputation and command: 10th cusp in {tenth.get('sign', 'N/A')} with {tenth.get('sublord', 'N/A')} sublord is the key "
            "indicator for status, leadership credibility, and institutional direction."
        ),
        (
            f"- Gains and networks: 11th cusp sublord {eleventh.get('sublord', 'N/A')} shows support base, funding/community gains, "
            "coalitions, audience growth, and fulfilment of goals."
        ),
    ]

    if current:
        lines.append(
            f"- Current dasha focus: {current.get('lord', 'N/A')} runs from {current.get('start', 'N/A')} to {current.get('end', 'N/A')}; "
            f"watch themes connected to house {house_of(current.get('lord', ''))} and that planet's sign/nakshatra."
        )
    if upcoming:
        lines.append(
            f"- Next phase: {upcoming.get('lord', 'N/A')} begins around {upcoming.get('start', 'N/A')}, so planning should prepare for "
            "a shift in priorities before that period starts."
        )

    future_windows = [w for w in _org_future_dasha_windows(chart_data, 15) if w.get("level") == "Mahadasha"]
    for window in future_windows[:4]:
        lines.append(
            f"- Future window {window.get('start')} to {window.get('end')}: {window.get('lord')} {window.get('level').lower()} "
            f"activates house {window.get('planet_house')}; treat this as a major planning cycle for leadership, public response, "
            "competition, alliances, and gains depending on supporting transits."
        )

    return lines


def _org_match_forecast_lines(
    org_chart: dict,
    match_chart: dict,
    org_payload: dict,
    match_payload: dict,
) -> list[str]:
    """Create a cautious match edge from the org foundation chart and match event chart."""
    event_houses = match_chart.get("houses", {}) or {}
    event_planets = match_chart.get("planets", {}) or {}
    event_dashas = match_chart.get("dashas", {}) or {}
    org_houses = org_chart.get("houses", {}) or {}

    team_name = org_payload.get("name", "Team A")
    opponent = (match_payload.get("opponent") or "").strip()
    has_opponent = bool(opponent)
    opponent_label = opponent if has_opponent else "no opponent specified"
    current = event_dashas.get("current") or {}
    moon = event_planets.get("Moon", {}) or {}

    team_score = 0
    opponent_score = 0
    reasons = []

    team_success_sublords = {
        (org_houses.get("6th", {}) or {}).get("sublord"),
        (org_houses.get("10th", {}) or {}).get("sublord"),
        (org_houses.get("11th", {}) or {}).get("sublord"),
    }
    event_team_sublords = {
        (event_houses.get("1st (Lagna)", {}) or {}).get("sublord"),
        (event_houses.get("6th", {}) or {}).get("sublord"),
        (event_houses.get("10th", {}) or {}).get("sublord"),
        (event_houses.get("11th", {}) or {}).get("sublord"),
    }
    event_opponent_sublords = {
        (event_houses.get("7th", {}) or {}).get("sublord"),
        (event_houses.get("12th", {}) or {}).get("sublord"),
    }

    shared_team_support = {x for x in team_success_sublords.intersection(event_team_sublords) if x}
    shared_opponent_pressure = {x for x in team_success_sublords.intersection(event_opponent_sublords) if x}
    team_score += len(shared_team_support) * 2
    opponent_score += len(shared_opponent_pressure) * 2

    moon_house = moon.get("house_whole") or moon.get("house_cuspal")
    if moon_house in (1, 6, 10, 11):
        team_score += 1
    if moon_house in (7, 12):
        opponent_score += 1

    current_lord_house = _org_planet_house(match_chart, current.get("lord", ""))
    if current_lord_house in ("1", "6", "10", "11"):
        team_score += 1
    if current_lord_house in ("7", "12"):
        opponent_score += 1

    if shared_team_support:
        reasons.append(f"shared success sublords {', '.join(sorted(shared_team_support))} connect the team foundation with match houses 1/6/10/11")
    if shared_opponent_pressure:
        reasons.append(f"pressure sublords {', '.join(sorted(shared_opponent_pressure))} connect the team foundation with event houses 7/12")
    if not reasons:
        reasons.append("the event chart gives mixed signals, so use the edge as low-confidence")

    if not has_opponent:
        opponent_score = 0
        if team_score >= 3:
            lean = f"{team_name} has a favourable event/performance window"
            confidence = "medium"
        elif team_score >= 1:
            lean = f"{team_name} has a mixed but usable event/performance window"
            confidence = "low"
        else:
            lean = f"{team_name} has a cautious/volatile event window"
            confidence = "low"
    elif team_score > opponent_score:
        lean = f"{team_name} has the astrological edge"
        confidence = "medium" if team_score - opponent_score >= 2 else "low"
    elif opponent_score > team_score:
        lean = f"{opponent} has the astrological edge"
        confidence = "medium" if opponent_score - team_score >= 2 else "low"
    else:
        lean = "No clear edge; treat this as a close/volatile match"
        confidence = "low"

    return [
        f"- Match/event context: {team_name} vs {opponent_label} on {match_payload.get('match_date', 'N/A')} at {match_payload.get('match_time', 'N/A')} in {match_payload.get('match_place', 'N/A')}.",
        f"- Edge/lean: {lean}; confidence is {confidence}, not a guarantee.",
        f"- Team A score signal: {team_score}; {'opponent score signal: ' + str(opponent_score) if has_opponent else 'solo event mode'}; this is a symbolic KP comparison, not a statistical model.",
        f"- Event Moon: {moon.get('sign', 'N/A')} / {moon.get('nakshatra', 'N/A')} in house {moon_house or 'N/A'} describes match mood and momentum swings.",
        f"- Event dasha: {current.get('lord', 'N/A')} from {current.get('start', 'N/A')} to {current.get('end', 'N/A')} activates event house {current_lord_house}.",
        f"- Main reason: {reasons[0]}.",
    ]


def generate_org_pdf_report(
    org_payload: dict,
    chart_data: dict | None = None,
    ai_text: str | None = None,
    match_payload: dict | None = None,
    match_chart: dict | None = None,
) -> io.BytesIO:
    """Generate a PDF report for an organization/team analysis."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=0.45 * inch,
        rightMargin=0.45 * inch,
        topMargin=0.5 * inch,
        bottomMargin=0.5 * inch,
    )
    story = []
    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "OrgTitle",
        parent=styles["Heading1"],
        fontSize=16,
        textColor=colors.HexColor("#8B4513"),
        alignment=TA_CENTER,
        spaceAfter=12,
    )

    story.append(Paragraph("ORGANISATION / TEAM FORECAST REPORT", title_style))
    story.append(Spacer(1, 0.1 * inch))

    rows = [
        ["Organization / Team:", org_payload.get("name", "")],
        ["Category:", org_payload.get("category", "")],
        ["Foundation Date:", org_payload.get("foundation_date", "")],
        ["Foundation Time:", org_payload.get("foundation_time", "")],
        ["Foundation Place:", org_payload.get("foundation_place", "")],
        ["Coordinates:", org_payload.get("coordinates", "")],
        ["Notes:", org_payload.get("notes", "")],
    ]
    t = Table(rows, colWidths=[1.7 * inch, 4.3 * inch])
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#FFF8DC")),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
            ]
        )
    )
    story.append(t)
    story.append(Spacer(1, 0.15 * inch))

    if chart_data:
        location = chart_data.get("location", {}) or {}
        asc = (chart_data.get("houses") or {}).get("1st (Lagna)", {}) or {}
        moon = (chart_data.get("planets") or {}).get("Moon", {}) or {}
        sun = (chart_data.get("planets") or {}).get("Sun", {}) or {}
        dashas = chart_data.get("dashas", {}) or {}
        current = dashas.get("current") or {}
        upcoming = dashas.get("upcoming") or {}

        story.append(Paragraph("Foundation Chart Snapshot", styles["Heading3"]))
        snapshot_rows = [
            ["Lagna:", f"{asc.get('sign', '')} {asc.get('degree', '')} | Nakshatra: {asc.get('nakshatra', '')} | Sublord: {asc.get('sublord', '')}"],
            ["Sun:", f"{sun.get('sign', '')} {sun.get('degree', '')} | House: {sun.get('house_whole', sun.get('house_cuspal', ''))} | Sublord: {sun.get('sublord', '')}"],
            ["Moon:", f"{moon.get('sign', '')} {moon.get('degree', '')} | House: {moon.get('house_whole', moon.get('house_cuspal', ''))} | Sublord: {moon.get('sublord', '')}"],
            ["Current Dasha:", f"{current.get('lord', '')} | {current.get('start', '')} to {current.get('end', '')}"],
            ["Upcoming Dasha:", f"{upcoming.get('lord', '')} | starts {upcoming.get('start', '')}"],
            ["Resolved Location:", f"{location.get('lat', ''):.4f}, {location.get('lng', ''):.4f} | {location.get('tz_name', '')}"],
        ]
        snapshot = Table(snapshot_rows, colWidths=[1.45 * inch, 4.55 * inch])
        snapshot.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F5F5F5")),
                    ("GRID", (0, 0), (-1, -1), 0.35, colors.grey),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                ]
            )
        )
        story.append(snapshot)
        story.append(Spacer(1, 0.15 * inch))

        story.append(Paragraph("Key KP Organisation Indicators", styles["Heading3"]))
        indicator_rows = [["Area", "House", "Sign", "Nakshatra", "Sublord"]]
        indicator_rows.extend(
            [
                _org_house_row(chart_data, "1st (Lagna)", "Identity / brand"),
                _org_house_row(chart_data, "6th", "Competition / disputes"),
                _org_house_row(chart_data, "7th", "Public / alliances"),
                _org_house_row(chart_data, "10th", "Authority / reputation"),
                _org_house_row(chart_data, "11th", "Gains / support base"),
            ]
        )
        indicators = Table(indicator_rows, colWidths=[1.35 * inch, 1.0 * inch, 1.0 * inch, 1.45 * inch, 1.2 * inch], repeatRows=1)
        indicators.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EDECEC")),
                    ("GRID", (0, 0), (-1, -1), 0.35, colors.grey),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ]
            )
        )
        story.append(indicators)
        story.append(Spacer(1, 0.15 * inch))

        story.append(Paragraph("Non-AI KP Forecast", styles["Heading3"]))
        for line in _org_non_ai_forecast_lines(chart_data, org_payload):
            story.append(Paragraph(html.escape(line), styles["Normal"]))
        story.append(Spacer(1, 0.15 * inch))

    if chart_data and match_payload and match_chart:
        match_location = match_chart.get("location", {}) or {}
        story.append(Paragraph("Game / Event Edge Forecast", styles["Heading3"]))
        match_rows = [
            ["Team A:", org_payload.get("name", "")],
            ["Opponent / Team B:", match_payload.get("opponent") or "Not specified"],
            ["Event Date:", match_payload.get("match_date", "")],
            ["Event Time:", match_payload.get("match_time", "")],
            ["Event Place:", match_payload.get("match_place", "")],
            ["Venue Type:", match_payload.get("venue_type", "")],
            ["Event Coordinates:", f"{match_location.get('lat', ''):.4f}, {match_location.get('lng', ''):.4f} | {match_location.get('tz_name', '')}"],
        ]
        match_table = Table(match_rows, colWidths=[1.7 * inch, 4.3 * inch])
        match_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F5F5F5")),
                    ("GRID", (0, 0), (-1, -1), 0.35, colors.grey),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                ]
            )
        )
        story.append(match_table)
        story.append(Spacer(1, 0.1 * inch))
        for line in _org_match_forecast_lines(chart_data, match_chart, org_payload, match_payload):
            story.append(Paragraph(html.escape(line), styles["Normal"]))
        story.append(Spacer(1, 0.15 * inch))

    story.append(Paragraph("AI Forecast", styles["Heading3"]))
    if ai_text:
        for line in ai_text.splitlines():
            line = (line or "").strip()
            if line:
                story.append(Paragraph(html.escape(line), styles["Normal"]))
    else:
        story.append(
            Paragraph(
                "AI forecast was not included. The chart-based non-AI forecast above was generated from the foundation details.",
                styles["Normal"],
            )
        )

    doc.build(story)
    buffer.seek(0)
    return buffer


def render_org_analysis_section() -> None:
    """Render org/team UI independently from individual chart generation."""
    st.markdown("---")
    st.markdown("### 🏛️ Organisation / Team Analysis")
    st.caption(
        "Use this for predictions for a political party, football club, company, or organisation based on foundation details."
    )

    org_memory = st.session_state.get("org_memory")
    if org_memory:
        remembered = org_memory.get("payload", {}) or {}
        st.info(
            f"Remembered organisation: {remembered.get('name', 'N/A')} "
            f"({remembered.get('category', 'N/A')}) | Foundation: {remembered.get('foundation_date', 'N/A')}"
        )
        if st.button("Clear organisation memory"):
            st.session_state.pop("org_memory", None)
            st.rerun()

    with st.expander("Open organisation / team analysis", expanded=False):
        with st.form("org_form", clear_on_submit=False):
            c1, c2 = st.columns([1.2, 1], gap="medium")
            with c1:
                org_name = st.text_input("Organization / Team name", value="", placeholder="e.g., XYZ Football Club")
                org_category = st.selectbox(
                    "Category",
                    ["Political party", "Sports team / club", "Company / Startup", "Other"],
                )
                org_place = st.text_input("Foundation place", value="", placeholder="e.g., Hyderabad, Telangana")
                org_notes = st.text_area(
                    "Context / notes (optional)",
                    value="",
                    height=90,
                    placeholder="e.g., ideology, league, goals, leadership, current challenges",
                )
                include_match = st.checkbox("Add game/event edge analysis", value=False)
                match_opponent = st.text_input("Opponent / Team B (optional)", value="", placeholder="Leave blank for solo org event")
                match_place = st.text_input("Match/event venue/place", value="", placeholder="e.g., Kolkata, West Bengal")
            with c2:
                org_date = st.date_input("Foundation date", value=datetime(2000, 1, 1).date())
                org_time = st.time_input("Foundation time (optional)", value=datetime.strptime("12:00", "%H:%M").time())
                match_date = st.date_input("Match date", value=datetime.now().date())
                match_time = st.time_input("Match start time", value=datetime.now().time().replace(second=0, microsecond=0))
                venue_type = st.selectbox("Venue type", ["Neutral", "Home for Team A", "Away for Team A"])
                with st.expander("Advanced (optional): manual coordinates", expanded=False):
                    org_lat = st.text_input("Latitude", value="", placeholder="e.g., 17.3850")
                    org_lng = st.text_input("Longitude", value="", placeholder="e.g., 78.4867")
                    match_lat = st.text_input("Match latitude", value="", placeholder="e.g., 22.5726")
                    match_lng = st.text_input("Match longitude", value="", placeholder="e.g., 88.3639")

                include_ai = st.toggle(
                    "Include AI forecast (uses OpenAI)",
                    value=AI_ENABLED,
                    disabled=not AI_ENABLED,
                    help="Requires an OpenAI API key (sidebar, secrets, or OPENAI_API_KEY env).",
                )
                org_submit = st.form_submit_button("Generate organisation forecast PDF")

        if org_submit:
            if not org_name.strip():
                st.error("Please enter the organization/team name.")
                return

            coords_str = ""
            lat_val = None
            lng_val = None
            if (org_lat or "").strip() or (org_lng or "").strip():
                try:
                    lat_val = float((org_lat or "").strip())
                    lng_val = float((org_lng or "").strip())
                    if not (-90.0 <= lat_val <= 90.0 and -180.0 <= lng_val <= 180.0):
                        raise ValueError("range")
                    coords_str = f"{lat_val:.4f}, {lng_val:.4f}"
                except Exception:
                    st.error("Invalid manual latitude/longitude. Leave both blank or enter valid numbers.")
                    return
            elif not org_place.strip():
                st.error("Please enter a foundation place, or provide manual latitude/longitude.")
                return

            org_chart, chart_error = _calculate_org_foundation_chart(
                org_date,
                org_time,
                org_place,
                lat_val,
                lng_val,
            )
            if chart_error:
                st.error(chart_error)
                return

            match_payload = None
            match_chart = None
            if include_match:
                match_lat_val = None
                match_lng_val = None
                if (match_lat or "").strip() or (match_lng or "").strip():
                    try:
                        match_lat_val = float((match_lat or "").strip())
                        match_lng_val = float((match_lng or "").strip())
                        if not (-90.0 <= match_lat_val <= 90.0 and -180.0 <= match_lng_val <= 180.0):
                            raise ValueError("range")
                    except Exception:
                        st.error("Invalid match latitude/longitude. Leave both blank or enter valid numbers.")
                        return
                elif not match_place.strip():
                    st.error("Please enter a match venue/place, or provide match latitude/longitude.")
                    return

                match_chart, match_error = _calculate_org_foundation_chart(
                    match_date,
                    match_time,
                    match_place,
                    match_lat_val,
                    match_lng_val,
                )
                if match_error:
                    st.error(match_error)
                    return

                match_payload = {
                    "team_a": org_name.strip(),
                    "opponent": match_opponent.strip(),
                    "match_date": match_date.strftime("%Y-%m-%d"),
                    "match_time": match_time.strftime("%H:%M"),
                    "match_place": match_place.strip(),
                    "venue_type": venue_type,
                    "coordinates": f"{match_chart['location']['lat']:.4f}, {match_chart['location']['lng']:.4f}",
                }

            payload = {
                "name": org_name.strip(),
                "category": org_category,
                "foundation_date": org_date.strftime("%Y-%m-%d"),
                "foundation_time": org_time.strftime("%H:%M"),
                "foundation_place": org_place.strip(),
                "coordinates": coords_str
                or f"{org_chart['location']['lat']:.4f}, {org_chart['location']['lng']:.4f}",
                "notes": (org_notes or "").strip()[:1200],
            }

            with st.spinner("Generating organisation report..."):
                ai_text = _org_ai_report(payload, org_chart, match_payload, match_chart) if include_ai else None
                pdf_buf = generate_org_pdf_report(payload, org_chart, ai_text, match_payload, match_chart)

            st.session_state["org_memory"] = {
                "payload": payload,
                "chart": org_chart,
                "ai_text": ai_text,
                "match_payload": match_payload,
                "match_chart": match_chart,
                "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            }

            st.success("✅ Organisation report ready")
            st.caption(
                f"Foundation chart calculated for {org_chart['location']['lat']:.4f}, "
                f"{org_chart['location']['lng']:.4f} ({org_chart['location']['tz_name']})."
            )
            if match_payload and match_chart:
                st.caption(
                    f"Match event chart calculated for {match_chart['location']['lat']:.4f}, "
                    f"{match_chart['location']['lng']:.4f} ({match_chart['location']['tz_name']}). "
                    "Organisation memory updated with this match context."
                )
            st.download_button(
                "📥 Download organisation forecast PDF",
                data=pdf_buf.getvalue(),
                file_name=f"Org_Forecast_{org_name.strip().replace(' ', '_')}_{uuid.uuid4().hex[:6]}.pdf",
                mime="application/pdf",
            )


# ========== STREAMLIT UI ==========
# Input form
st.markdown('<div class="card"><h2>Enter your birth details</h2><div class="muted">Provide accurate date, time and place for best results</div></div>', unsafe_allow_html=True)

with st.form("birth_form", clear_on_submit=False):
    left_col, right_col = st.columns([2, 1.15], gap="medium")
    with left_col:
        name_input = st.text_input("Name (optional, for numerology)", value="", placeholder="e.g., Your Name")
        dob_str = st.text_input("Date of Birth (DD/MM/YYYY)", value="", placeholder="e.g., 01/01/1900",
                                help="Enter birth date in DD/MM/YYYY")
        place = st.text_input("Place of Birth", value="", placeholder="Mumbai, India",
                              help="City, Country (for natal chart geocoding)")
        pred_location = st.text_input(
            "Current city (prediction location)",
            value=st.session_state.get("prediction_location", ""),
            placeholder="e.g. Hyderabad, India",
            help=(
                "Where you are now — used for the Report PDF, Ruling Planets, "
                "Hora, Kalam and the AI pack. Birth place is never used as a silent default."
            ),
        )
        with st.expander("Advanced (optional): manual coordinates", expanded=False):
            st.caption("If place lookup fails, enter coordinates manually (India only).")
            lat_str = st.text_input("Latitude", value="", placeholder="e.g., 19.0760")
            lng_str = st.text_input("Longitude", value="", placeholder="e.g., 72.8777")
    with right_col:
        st.write("**Time of Birth**")
        tcols = st.columns([1.1, 1.1, 1.2], gap="small")
        hour_12 = tcols[0].text_input("Hour (1-12)", value="", max_chars=2, placeholder="HH")
        minute = tcols[1].text_input("Minute (0-59)", value="", max_chars=2, placeholder="MM")
        am_pm = tcols[2].radio("Meridian", ["AM", "PM"], horizontal=True, label_visibility="collapsed")
        st.write("")  # spacer
        gender = st.selectbox("Gender", ["Male","Female","Other"], label_visibility="visible")
    submitted = st.form_submit_button("Generate Complete KP Chart ✨")

if submitted:
    st.session_state["prediction_location"] = (pred_location or "").strip()

render_org_analysis_section()

if not submitted and "chart_result" not in st.session_state:
    st.stop()
    
# Validate inputs
def _validated_date(s):
    s = s.strip()
    if not s:
        return None
    try:
        return datetime.strptime(s, "%d/%m/%Y").date()
    except:
        return None

dob = _validated_date(dob_str)
if dob is None:
    st.error("Enter valid date (DD/MM/YYYY)")
    st.stop()

def _validated_float(s):
    s = (s or "").strip()
    if not s:
        return None
    try:
        return float(s)
    except Exception:
        return None

lat_val = _validated_float(lat_str)
lng_val = _validated_float(lng_str)

# If either coordinate is provided, require both and validate ranges.
if (lat_str.strip() or lng_str.strip()):
    if lat_val is None or lng_val is None:
        st.error("Enter valid numeric latitude and longitude, or leave both blank.")
        st.stop()
    if not (-90.0 <= lat_val <= 90.0) or not (-180.0 <= lng_val <= 180.0):
        st.error("Latitude must be between -90 and 90, longitude between -180 and 180.")
        st.stop()

try:
    h = int(hour_12)
    m = int(minute)
    if not (1 <= h <= 12) or not (0 <= m <= 59):
        raise ValueError()
except:
    st.error("Enter valid time (hour 1-12, minute 0-59)")
    st.stop()

hour_24 = h if (am_pm == "AM" and h != 12) else (0 if (am_pm == "AM" and h == 12) else (h if h == 12 else h + 12))
tob = datetime.strptime(f"{hour_24:02d}:{m:02d}", "%H:%M").time()

pred_loc = (st.session_state.get("prediction_location") or "").strip()
if not pred_loc:
    st.error(
        "Enter **Current city (prediction location)** — where you are now. "
        "Birth place is only for the natal chart; current city is required for the Report PDF."
    )
    st.stop()

# Calculate chart
with st.spinner("Calculating comprehensive KP chart..."):
    chart_result, error = calculate_comprehensive_chart(dob, tob, place)
    if error:
        st.error(error)
        st.stop()
    st.success("✅ Chart computed successfully!")

    st.session_state["chart_result"] = chart_result    
    # === store all 12 cuspal sub-lords ===
    csl_map = chart_result.get('cuspal_sublords') \
              or get_all_cuspal_sublords(chart_result['house_cusps_degrees'], get_sublord_kp_standard)
    st.session_state["chart_result"]['cuspal_sublords'] = csl_map
    st.session_state["cuspal_sublords"] = csl_map
    # === END ADD ===


    st.session_state["birth_details"] = {
    'dob': dob,
    'tob': tob,
    'tob_display': f"{hour_12}:{minute} {am_pm}",
    'place': place,
    'lat': lat_val,
    'lng': lng_val,
    'gender': gender,
    'name': name_input.strip() if 'name_input' in locals() else "",
    }


# ========== DISPLAY RESULTS ==========
import html

# ── Pre-compute name / numerology (needed for PDF and display) ──
name_val   = name_input.strip()
numerology = {}
if name_val:
    numerology["name_number"] = numerology_name_number(name_val)
else:
    numerology["name_number"] = None
numerology["life_path"] = numerology_life_path(dob)

# One Report PDF (auto-built from prediction location on the birth form) + separate AI pack
try:
    render_enhanced_report_section(
        chart_result,
        name=name_val,
        dob=dob,
        tob=tob,
        place=place,
        numerology=numerology,
        prediction_location=st.session_state.get("prediction_location", ""),
    )
except Exception as _enh_err:
    st.warning(f"KP Report section unavailable: {_enh_err}")
st.markdown("---")

# Common CSS for both tables
common_css = """
<style>
/* Table tokens — dark default, light override */
:root {
  --table-border:      #2e2920;
  --table-header-bg:   #2a2318;
  --table-header-text: #e8e0d0;
  --table-row-even-bg: #1e1b14;
  --table-row-odd-bg:  #232019;
  --table-text-color:  #e0d9cc;
  --table-accent-bg:   #33280e;
  --note-color:        #857d72;
  --table-hover:       rgba(201,150,58,0.10);
}

@media (prefers-color-scheme: light) {
  :root {
    --table-border:      #ddd5c4;
    --table-header-bg:   #f0e9dc;
    --table-header-text: #2a1f10;
    --table-row-even-bg: #faf7f3;
    --table-row-odd-bg:  #ffffff;
    --table-text-color:  #1c1714;
    --table-accent-bg:   #fef3e2;
    --note-color:        #6e665a;
    --table-hover:       rgba(184,118,42,0.07);
  }
}

/* ── Summary table ────────────────────────────────────────── */
.summary-table {
  border-collapse: collapse;
  width: 100%;
  max-width: 860px;
  color: var(--table-text-color);
  margin-top: 8px;
  border-radius: 10px;
  overflow: hidden;
  box-shadow: 0 1px 4px rgba(0,0,0,0.08);
  font-size: 14px;
  font-family: 'Inter', sans-serif;
}
.summary-table th, .summary-table td {
  padding: 10px 14px;
  border-bottom: 1px solid var(--table-border);
  border-right: 1px solid var(--table-border);
  text-align: left;
}
.summary-table th:last-child, .summary-table td:last-child { border-right: none; }
.summary-table thead tr:last-child th { border-bottom: 2px solid var(--table-border); }
.summary-table tbody tr:last-child td { border-bottom: none; }
.summary-table th {
  background: var(--table-header-bg);
  color: var(--table-header-text);
  font-weight: 600;
  font-size: 12px;
  text-transform: uppercase;
  letter-spacing: 0.07em;
}
.summary-table tbody tr:nth-child(even) { background: var(--table-row-even-bg); }
.summary-table tbody tr:nth-child(odd)  { background: var(--table-row-odd-bg); }
.summary-table tbody tr:hover { background: var(--table-hover); }
.summary-note {
  color: var(--note-color);
  font-size: 11.5px;
  margin-top: 6px;
  font-family: 'Inter', sans-serif;
  letter-spacing: 0.02em;
}

/* ── KP planetary table ───────────────────────────────────── */
.kp-table {
  border-collapse: collapse;
  width: 100%;
  max-width: 1200px;
  margin-top: 12px;
  color: var(--table-text-color);
  font-size: 13.5px;
  font-family: 'Inter', sans-serif;
  border-radius: 10px;
  overflow: hidden;
  box-shadow: 0 1px 4px rgba(0,0,0,0.08);
}
.kp-table th, .kp-table td {
  padding: 9px 11px;
  border-bottom: 1px solid var(--table-border);
  border-right: 1px solid var(--table-border);
  text-align: center;
}
.kp-table th:last-child, .kp-table td:last-child { border-right: none; }
.kp-table thead tr:last-child th { border-bottom: 2px solid var(--table-border); }
.kp-table tbody tr:last-child td { border-bottom: none; }
.kp-table th {
  background: var(--table-header-bg);
  color: var(--table-header-text);
  font-weight: 600;
  font-size: 11.5px;
  text-transform: uppercase;
  letter-spacing: 0.07em;
}
.kp-table tbody tr:nth-child(even) { background: var(--table-row-even-bg); }
.kp-table tbody tr:nth-child(odd)  { background: var(--table-row-odd-bg); }
.kp-table tbody tr:hover { background: var(--table-hover); transition: background 0.12s; }
.kp-table tbody tr td:first-child {
  font-weight: 600;
  text-align: left;
  padding-left: 14px;
}
</style>
"""
st.markdown(common_css, unsafe_allow_html=True)

# ── Expander 1: Summary, Planetary Table, Chart ────────────────
with st.expander("🪐 Chart Details — Positions, Lagna Chart & Summary", expanded=False):
    # Summary table
    try:
        sun_trop = chart_result.get('tropical', {}).get('Sun')
        moon_trop = chart_result.get('tropical', {}).get('Moon')
        sun_kp = chart_result['planets']['Sun']['full_degree']
        moon_kp = chart_result['planets']['Moon']['full_degree']
        asc_kp = chart_result['asc_degree']
        ayanamsa = chart_result.get('ayanamsa', 24.0)

        if sun_trop is not None:
            st.markdown("### 🌙 Moonshine · Lagna · Sunshine Summary (Tropical & KP)")

            def full_deg_to_sign_dms(full_deg):
                dd = float(full_deg) % 360.0
                sign_index = int(dd // 30)
                deg_in_sign = dd - sign_index * 30
                deg_text = decdeg_to_dms_string(deg_in_sign)
                return SIGNS[sign_index], deg_text

            s_sign, s_txt = full_deg_to_sign_dms(sun_trop)
            m_sign, m_txt = full_deg_to_sign_dms(moon_trop) if moon_trop else ("", "")
            sk_sign, sk_txt = full_deg_to_sign_dms(sun_kp)
            mk_sign, mk_txt = full_deg_to_sign_dms(moon_kp)
            asc_sign, asc_txt = full_deg_to_sign_dms(asc_kp)

            summary_html = f"""
            <table class="summary-table">
              <thead>
                <tr>
                  <th>Aspect</th><th>Sign & Degree</th><th>Notes</th>
                </tr>
              </thead>
              <tbody>
                <tr><td>🌞 Tropical Sun</td><td>{html.escape(s_sign + ' ' + s_txt)}</td><td>Western (Tropical) Sun</td></tr>
                <tr><td>🌙 Tropical Moon</td><td>{html.escape(m_sign + ' ' + m_txt)}</td><td>Western (Tropical) Moon</td></tr>
                <tr><td>🌞 KP / Sidereal Sun</td><td>{html.escape(sk_sign + ' ' + sk_txt)}</td><td>KP (Sidereal) Sun</td></tr>
                <tr><td>🌙 KP / Sidereal Moon</td><td>{html.escape(mk_sign + ' ' + mk_txt)}</td><td>KP (Sidereal) Moon</td></tr>
                <tr><td>🏠 Lagna (Ascendant)</td><td>{html.escape(asc_sign + ' ' + asc_txt)}</td><td>KP Ascendant (House 1)</td></tr>
              </tbody>
            </table>
            <div class="summary-note">
              Ayanamsa: {ayanamsa:.2f}° · Timezone: {html.escape(chart_result['location'].get('tz_name','UTC'))} ·
              Lat: {chart_result['location']['lat']:.3f}, Lng: {chart_result['location']['lng']:.3f}
            </div>
            """
            st.markdown(summary_html, unsafe_allow_html=True)
    except Exception as e:
        st.error(f"Error building summary: {e}")

    st.markdown("---")

    # Planetary positions table
    try:
        csl_all = chart_result.get('cuspal_sublords', {}) or st.session_state.get('cuspal_sublords', {})

        rows = []

        asc_house = chart_result['houses']['1st (Lagna)']
        hnum = 1
        rows.append({
            "House": hnum,
            "Entity": "Asc",
            "Sign": asc_house.get("sign",""),
            "Degree": asc_house.get("degree",""),
            "Position": "",
            "Lord": SIGN_RULERS.get(asc_house.get("sign",""), ""),
            "Nakshatra": asc_house.get("nakshatra",""),
            "Pad": asc_house.get("pada",""),
            "Nakshatra Lord": asc_house.get("nakshatra_lord",""),
            "S. Lord": asc_house.get("sublord",""),
            "Cusp Sublord": csl_all.get("1","")
        })

        house_map = {i: [] for i in range(1, 13)}
        for pname, pdata in chart_result['planets'].items():
            fd = pdata.get('full_degree')
            if fd is None:
                continue
            hnum = pdata.get('house_whole') or pdata.get('house_cuspal') or get_house_number_whole_sign(float(fd), chart_result['asc_degree'])
            house_map[int(hnum)].append((pname, pdata))
        for h in range(1, 13):
            for pname, pdata in house_map[h]:
                deg_text = pdata.get('degree', '')
                sign_lord = pdata.get('sign_lord', SIGN_RULERS.get(pdata.get('sign',''), ''))
                rows.append({
                    "House": h,
                    "Entity": pname + (" (R)" if pname in ("Rahu","Ketu") else ""),
                    "Sign": pdata.get("sign",""),
                    "Degree": deg_text,
                    "Position": pdata.get("position",""),
                    "Lord": sign_lord,
                    "Nakshatra": pdata.get("nakshatra",""),
                    "Pad": pdata.get("pada",""),
                    "Nakshatra Lord": pdata.get("nakshatra_lord",""),
                    "S. Lord": pdata.get("sublord",""),
                    "Cusp Sublord": csl_all.get(str(h), "")
                })

        header_html = """
        <thead>
          <tr>
            <th>House</th><th>Entity</th><th>Sign</th><th>Degree</th><th>Position</th><th>Lord</th>
            <th>Nakshatra</th><th>Pad</th><th>Nakshatra Lord</th><th>S. Lord</th><th>Cusp Sublord</th>
          </tr>
        </thead>
        """
        body_html = "<tbody>" + "".join(
            f"<tr>"
            f"<td>{html.escape(str(r.get('House','')))}</td>"
            f"<td>{html.escape(str(r.get('Entity','')))}</td>"
            f"<td>{html.escape(str(r.get('Sign','')))}</td>"
            f"<td>{html.escape(str(r.get('Degree','')))}</td>"
            f"<td>{html.escape(str(r.get('Position','')))}</td>"
            f"<td>{html.escape(str(r.get('Lord','')))}</td>"
            f"<td>{html.escape(str(r.get('Nakshatra','')))}</td>"
            f"<td>{html.escape(str(r.get('Pad','')))}</td>"
            f"<td>{html.escape(str(r.get('Nakshatra Lord','')))}</td>"
            f"<td>{html.escape(str(r.get('S. Lord','')))}</td>"
            f"<td>{html.escape(str(r.get('Cusp Sublord','')))}</td>"
            f"</tr>"
            for r in rows
        ) + "</tbody>"

        table_html = f"<table class='kp-table'>{header_html}{body_html}</table>"

        st.markdown("### 🪐 Planetary Positions (Ordered from Lagna)")
        st.markdown(table_html, unsafe_allow_html=True)
    except Exception as e:
        st.error(f"Error building planetary table: {e}")

    st.markdown("---")

    # Chart image
    st.markdown("### 🗺️ Odia-Style Lagna Chart")
    try:
        png = render_chart_png_bytes_pil(chart_result['planets'], chart_result['house_cusps_degrees'], size=900, show_pada=True)
        st.image(png, width='stretch')
    except Exception as e:
        st.error(f"Chart render error: {e}")

# ── Expander 2: Dasha, Numerology, Antardasha Timeline ─────────
with st.expander("⏰ Dasha & Numerology — Vimshottari Timeline", expanded=False):
    # Current Dasha
    st.markdown("### ⏰ Vimshottari Dasha")
    d = chart_result['dashas']
    if d.get('current'):
        st.markdown(f"**Current:** {d['current']['lord']} — {d['current']['start']} to {d['current']['end']} ({d['current']['years']} years)")
    if d.get('upcoming'):
        st.markdown(f"**Upcoming:** {d['upcoming']['lord']} — starts {d['upcoming']['start']} ({d['upcoming']['years']} years)")

    # Numerology
    if name_val or numerology.get("life_path"):
        st.markdown("### 🔢 Numerology")
        if name_val and numerology.get("name_number"):
            st.write(f"**Name Number ({name_val}):** {numerology['name_number']}")
        st.write(f"**Life Path Number:** {numerology['life_path']}")

    st.markdown("---")

    # Antardasha Timeline
    st.markdown("### 📅 Antardasha Timeline (Complete Life)")
    try:
        raw_d = (chart_result.get('dashas') or {}).get('raw') or []
        if raw_d:
            now_ui = datetime.now()
            header_cols = ["Mahadasha", "Maha Period", "Antardasha", "Antar Period", "Duration (yrs)"]
            hdr = "<tr>" + "".join(f"<th>{c}</th>" for c in header_cols) + "</tr>"
            body = ""
            prev_maha = None
            for maha in raw_d:
                antars_ui = compute_antardashas(maha)
                for antar in antars_ui:
                    is_cur = antar['start'] <= now_ui <= antar['end']
                    maha_cell   = html.escape(maha['lord']) if maha['lord'] != prev_maha else ""
                    maha_period = (html.escape(f"{maha['start'].strftime('%b %Y')} – {maha['end'].strftime('%b %Y')}")
                                   if maha['lord'] != prev_maha else "")
                    row_style   = " style='background:rgba(212,160,60,0.18);font-weight:600'" if is_cur else ""
                    body += (
                        f"<tr{row_style}>"
                        f"<td style='font-weight:600'>{maha_cell}</td>"
                        f"<td>{maha_period}</td>"
                        f"<td>{'◀ ' if is_cur else ''}{html.escape(antar['lord'])}</td>"
                        f"<td>{html.escape(antar['start'].strftime('%b %Y'))} – {html.escape(antar['end'].strftime('%b %Y'))}</td>"
                        f"<td style='text-align:center'>{antar['years']:.2f}</td>"
                        f"</tr>"
                    )
                    prev_maha = maha['lord']
            st.markdown(f"<table class='kp-table'><thead>{hdr}</thead><tbody>{body}</tbody></table>",
                        unsafe_allow_html=True)
            st.caption("◀ indicates the currently active Antardasha period")
    except Exception as _e:
        st.error(f"Antardasha timeline error: {_e}")

# ── Expander 3: KP Significators ───────────────────────────────
with st.expander("🔗 KP Significators — House Significations per Planet", expanded=False):
    st.caption("Houses each planet signifies (via occupation, star-lordship, and sign ownership)")
    try:
        sigs = compute_kp_significators(chart_result)
        sig_header = "<tr><th>Planet</th><th>Occupied House</th><th>Owned Houses</th><th>Signified Houses</th></tr>"
        sig_body   = ""
        for pname in ['Sun', 'Moon', 'Mars', 'Mercury', 'Jupiter', 'Venus', 'Saturn', 'Rahu', 'Ketu']:
            s = sigs.get(pname)
            if not s:
                continue
            sig_body += (
                f"<tr>"
                f"<td style='font-weight:600'>{html.escape(pname)}</td>"
                f"<td style='text-align:center'>{html.escape(str(s['occupied_house']) if s['occupied_house'] else '–')}</td>"
                f"<td style='text-align:center'>{html.escape(', '.join(str(h) for h in s['owned_houses']) or '–')}</td>"
                f"<td style='text-align:center'>{html.escape(', '.join(str(h) for h in s['signified_houses']) or '–')}</td>"
                f"</tr>"
            )
        st.markdown(f"<table class='kp-table'><thead>{sig_header}</thead><tbody>{sig_body}</tbody></table>",
                    unsafe_allow_html=True)
    except Exception as _e:
        st.error(f"KP Significators error: {_e}")

# ── Expander 4: Current Transits ───────────────────────────────
with st.expander(f"🌍 Current Planetary Transits — {datetime.now().strftime('%d %b %Y')}", expanded=False):
    st.caption("Sidereal positions (Lahiri) as of today — same ayanamsa as your natal chart")
    try:
        transits_data = compute_current_transits(chart_result)
        tr_header = (
            "<tr><th>Planet</th><th>Transit Sign</th><th>Transit Deg</th>"
            "<th>Transit Nak.</th><th>Transit Sublord</th>"
            "<th>Natal Sign</th><th>Natal Nak.</th></tr>"
        )
        tr_body = ""
        for pname in ['Sun', 'Moon', 'Mars', 'Mercury', 'Jupiter', 'Venus', 'Saturn', 'Rahu', 'Ketu']:
            t = transits_data.get(pname)
            if not t:
                continue
            sign_changed = t.get('sign') != t.get('natal_sign')
            td_style = " style='color:var(--accent);font-weight:600'" if sign_changed else ""
            tr_body += (
                f"<tr>"
                f"<td style='font-weight:600'>{html.escape(pname)}</td>"
                f"<td{td_style}>{html.escape(t.get('sign','–'))}</td>"
                f"<td>{html.escape(t.get('degree','–'))}</td>"
                f"<td>{html.escape(t.get('nakshatra','–'))}</td>"
                f"<td>{html.escape(t.get('sublord','–'))}</td>"
                f"<td>{html.escape(t.get('natal_sign','–'))}</td>"
                f"<td>{html.escape(t.get('natal_nakshatra','–'))}</td>"
                f"</tr>"
            )
        st.markdown(f"<table class='kp-table'><thead>{tr_header}</thead><tbody>{tr_body}</tbody></table>",
                    unsafe_allow_html=True)
        st.caption("Highlighted transit sign = planet has moved sign since birth")
    except Exception as _e:
        st.error(f"Transits error: {_e}")

# ── Expander 5: Daily Muhurtha Kalas ───────────────────────────
with st.expander("⏳ Daily Muhurtha Kalas — Rahu Kalam, Yama Kantam, Gulika Kalam", expanded=False):
    st.caption("Rahu Kalam · Yama Kantam · Gulika Kalam — calculated from actual sunrise/sunset at birth location")
    try:
        _loc       = chart_result.get('location', {}) or {}
        _tz_name   = _loc.get('tz_name', 'Asia/Kolkata')
        _lat_mk    = _loc.get('lat', 20.0)
        _lng_mk    = _loc.get('lng', 78.0)
        mk_date    = st.date_input("Select date for Kalas", value=datetime.now().date(), key="mk_date_picker")
        mk_result  = compute_muhurtha_kalas(mk_date, _lat_mk, _lng_mk, _tz_name)
        if mk_result:
            def _fmt_window(pair):
                s, e = pair
                return f"{s.strftime('%I:%M %p')} – {e.strftime('%I:%M %p')}"
            mk_html = f"""
            <table class='kp-table'>
              <thead><tr><th>Kala</th><th>Time ({_tz_name})</th><th>Guidance</th></tr></thead>
              <tbody>
                <tr><td>🌅 Sunrise</td><td>{mk_result['sunrise'].strftime('%I:%M %p')}</td><td>Start of daytime</td></tr>
                <tr style='background:rgba(212,80,60,0.12)'><td>🔴 Rahu Kalam</td><td>{_fmt_window(mk_result['rahu_kalam'])}</td><td>Avoid new beginnings, important decisions or travel</td></tr>
                <tr style='background:rgba(212,80,60,0.08)'><td>🟠 Yama Kantam</td><td>{_fmt_window(mk_result['yama_kantam'])}</td><td>Inauspicious for travel and new ventures</td></tr>
                <tr style='background:rgba(212,80,60,0.08)'><td>🟡 Gulika Kalam</td><td>{_fmt_window(mk_result['gulika_kalam'])}</td><td>Avoid auspicious ceremonies</td></tr>
                <tr><td>🌇 Sunset</td><td>{mk_result['sunset'].strftime('%I:%M %p')}</td><td>End of daytime</td></tr>
              </tbody>
            </table>
            """
            st.markdown(mk_html, unsafe_allow_html=True)
        else:
            st.warning("Could not compute Muhurtha Kalas for selected date. Check location coordinates.")
    except Exception as _e:
        st.error(f"Muhurtha Kalas error: {_e}")
# ---------- AI Agent Prompts ----------

# ----------------- AI Agents -----------------
AGENTS = {
    "overall": (
        "You are an expert KP (Krishnamurti Paddhati) astrologer with deep knowledge of Vedic astrology. "
        "Provide a balanced, clear, and actionable overall life reading using KP rules, dasha logic, house-lord "
        "relationships and basic transits where relevant. Be concise, use bullet points for clarity, and avoid "
        "making medical/financial/legal claims."
    ),
    "career": (
        "You are an expert KP astrologer. Focus only on career, vocation, profession, income potential and timing. "
        "Use KP dashas, house-lord relationships for 10th/6th/2nd/11th houses, planets like Jupiter, Saturn, Mercury, "
        "and any career indicators. Suggest practical steps the user can take (skills, timing windows) without giving "
        "financial/legal advice."
    ),
    "relationship": (
        "You are an expert KP astrologer. Focus on relationships, marriage, partnerships and compatibility. Use house-lord "
        "analysis for 7th/5th/8th houses, Venus, Moon, and dasha timing to highlight relationship themes and likely windows. "
        "Give compassionate, practical suggestions and avoid medical/legal claims."
    ),
}

# ----------------- AI-reading function -----------------
def get_ai_reading(agent_type: str) -> str:
    """
    Robust AI-reading function: reads chart + birth details from session_state,
    builds planet/house summaries locally, and calls the LLM.
    Returns a string (or an error message).
    """
    try:
        if client is None:
            return (
                "⚠️ AI readings are disabled. Add an OpenAI API key in the sidebar, "
                "or set OPENAI_API_KEY via environment / Streamlit secrets."
            )
        chart = st.session_state.get("chart_result")
        birth_data = st.session_state.get("birth_details", {})

        if not chart:
            return "⚠️ Chart not available. Please generate the chart first."

        # Build planets_summary safely
        planets_summary_lines = []
        for name, data in chart.get("planets", {}).items():
            sign = data.get("sign", "N/A")
            degree = data.get("degree", f"{data.get('full_degree','N/A')}")
            nak = data.get("nakshatra", "N/A")
            nak_lord = data.get("nakshatra_lord", "N/A")
            sublord = data.get("sublord", "N/A")
            planets_summary_lines.append(
                f"- {name}: {sign} ({degree}) | Nakshatra: {nak} (Lord: {nak_lord}) | Sub-lord: {sublord}"
            )
        planets_summary = "\n".join(planets_summary_lines) if planets_summary_lines else "No planetary data."

        # Build houses_summary safely
        houses_summary_lines = []
        for hname, hdata in chart.get("houses", {}).items():
            sign = hdata.get("sign", "N/A")
            nak = hdata.get("nakshatra", "N/A")
            sublord = hdata.get("sublord", "N/A")
            houses_summary_lines.append(f"- {hname}: {sign} | Nakshatra: {nak} | Sub-lord: {sublord}")
        houses_summary = "\n".join(houses_summary_lines) if houses_summary_lines else "No house data."

        display_time = birth_data.get("tob_display", "N/A")
        chart_dashas = chart.get("dashas", {})
        current_dasha = chart_dashas.get("current", {})
        upcoming_dasha = chart_dashas.get("upcoming", {})

        chart_summary = f"""
Birth Details:
Date: {birth_data.get('dob', 'N/A')}
Time: {display_time}
Place: {birth_data.get('place', 'N/A')}
Gender: {birth_data.get('gender', 'N/A')}

=== PLANETARY POSITIONS (KP) ===
{planets_summary}

=== HOUSE CUSPS (KP) ===
{houses_summary}

=== VIMSHOTTARI DASHA ===
Current Dasha: {current_dasha.get('lord', 'N/A')}
Period: {current_dasha.get('start', 'N/A')} to {current_dasha.get('end', 'N/A')}
Upcoming Dasha: {upcoming_dasha.get('lord', 'N/A')} (starts {upcoming_dasha.get('start', 'N/A')})

Please provide a detailed KP analysis using the above data.
"""

        with st.spinner("Analyzing your complete chart..."):
            system_prompt = AGENTS.get(agent_type, AGENTS.get("overall"))
            response = client.chat.completions.create(
                model="gpt-4o-mini",  # safe, compact model used elsewhere; change if you prefer another
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": chart_summary},
                ],
                max_tokens=1200,
                temperature=0.7,
            )
        return response.choices[0].message.content.strip()
    except Exception as e:
        return f"⚠️ Error in get_ai_reading: {str(e)}"

# ----------------- AI Readings UI -----------------
st.markdown("---")
st.markdown("### AI Astrological Readings")
if not AI_ENABLED:
    st.warning(
        "AI readings are unavailable until an OpenAI API key is configured "
        "(sidebar, Streamlit secrets, or OPENAI_API_KEY)."
    )
col1, col2, col3 = st.columns(3)

with col1:
    if st.button("Overall Life", disabled=not AI_ENABLED):
        st.session_state["overall_result"] = get_ai_reading("overall")
with col2:
    if st.button("Career", disabled=not AI_ENABLED):
        st.session_state["career_result"] = get_ai_reading("career")
with col3:
    if st.button("Relationship", disabled=not AI_ENABLED):
        st.session_state["relationship_result"] = get_ai_reading("relationship")

if "overall_result" in st.session_state:
    st.markdown("#### Overall Life Reading")
    st.markdown(st.session_state["overall_result"])

if "career_result" in st.session_state:
    st.markdown("#### Career Reading")
    st.markdown(st.session_state["career_result"])

if "relationship_result" in st.session_state:
    st.markdown("#### Relationship Reading")
    st.markdown(st.session_state["relationship_result"])

# ----------------- Chat -----------------
st.markdown("---")
st.markdown("### Ask AstroGen")

if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "assistant",
            "content": (
                "Hello — generate your KP chart first, then ask about themes in your chart. "
                "AI chat needs an OpenAI API key when enabled."
            ),
        }
    ]

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# Chat input handling
if prompt := st.chat_input("Ask AstroGen about your chart...", disabled=not AI_ENABLED):
    # Save the user message
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    chart = st.session_state.get("chart_result")
    birth_data = st.session_state.get("birth_details", {})

    # If chart or birth details are missing, show a friendly assistant message and skip API call
    if not AI_ENABLED:
        assistant_msg = (
            "AI chat is disabled. Add an OpenAI API key in the sidebar, "
            "or set OPENAI_API_KEY via environment / Streamlit secrets."
        )
        with st.chat_message("assistant"):
            st.markdown(assistant_msg)
        st.session_state.messages.append({"role": "assistant", "content": assistant_msg})
    elif not chart or not birth_data:
        assistant_msg = "Please generate your KP chart first (fill birth details and press Generate)."
        with st.chat_message("assistant"):
            st.markdown(assistant_msg)
        st.session_state.messages.append({"role": "assistant", "content": assistant_msg})
    else:
        # Build safe summaries for the chat context
        house_summary_lines = []
        for name, data in chart.get("houses", {}).items():
            house_summary_lines.append(f"- {name}: {data.get('sign','N/A')} | Sub-lord: {data.get('sublord','N/A')}")
        house_summary = "\n".join(house_summary_lines) if house_summary_lines else "No house data."

        planet_summary_lines = []
        for name, data in chart.get("planets", {}).items():
            planet_summary_lines.append(f"- {name}: {data.get('sign','N/A')} ({data.get('nakshatra','N/A')}) | Sub-lord: {data.get('sublord','N/A')}")
        planet_summary = "\n".join(planet_summary_lines) if planet_summary_lines else "No planetary data."

        dasha = chart.get("dashas", {})
        current_dasha = dasha.get("current", {}).get("lord", "Not available")
        upcoming_dasha = dasha.get("upcoming", {}).get("lord", "Not available")

        org_memory = st.session_state.get("org_memory") or {}
        org_payload = org_memory.get("payload") or {}
        org_chart = org_memory.get("chart") or {}
        org_match = org_memory.get("match_payload") or {}
        org_context = ""
        if org_payload and org_chart:
            org_dashas = org_chart.get("dashas", {}) or {}
            org_current = org_dashas.get("current") or {}
            org_upcoming = org_dashas.get("upcoming") or {}
            org_context = f"""

🏛️ Remembered Organisation:
Name: {org_payload.get('name', 'N/A')}
Category: {org_payload.get('category', 'N/A')}
Foundation: {org_payload.get('foundation_date', 'N/A')} {org_payload.get('foundation_time', 'N/A')}
Place: {org_payload.get('foundation_place', 'N/A')}
Current Org Dasha: {org_current.get('lord', 'N/A')} ({org_current.get('start', 'N/A')} to {org_current.get('end', 'N/A')})
Upcoming Org Dasha: {org_upcoming.get('lord', 'N/A')} starts {org_upcoming.get('start', 'N/A')}
"""
            if org_match:
                org_context += f"""
Remembered Match:
Team A: {org_match.get('team_a', 'N/A')}
Opponent / Team B: {org_match.get('opponent', 'N/A')}
Date/Time: {org_match.get('match_date', 'N/A')} {org_match.get('match_time', 'N/A')}
Venue: {org_match.get('match_place', 'N/A')} ({org_match.get('venue_type', 'N/A')})
"""

        context = f"""
📅 Current Date: {datetime.now().strftime("%B %d, %Y")}

🌙 Birth Details:
Date of Birth: {birth_data.get('dob', 'N/A')}
Time of Birth: {birth_data.get('tob_display', 'N/A')}
Place of Birth: {birth_data.get('place', 'N/A')}
Gender: {birth_data.get('gender', 'N/A')}

🏠 House Cusps:
{house_summary}

🪐 Planetary Positions:
{planet_summary}

⏰ Vimshottari Dasha:
Current Dasha: {current_dasha}
Upcoming Dasha: {upcoming_dasha}
{org_context}
"""

        with st.chat_message("assistant"):
            with st.spinner("Consulting the stars..."):
                try:
                    response = client.chat.completions.create(
                        model="gpt-4o-mini",
                        messages=[
                            {
                                "role": "system",
                                "content": (
                                    "You are AstroGen, a kind KP astrologer who gives wise and gentle advice. "
                                    "If remembered organisation or match context is provided, use it for org/team questions. "
                                    "For match winner questions, give only an astrological edge/lean with confidence and no guarantees, betting advice, or odds."
                                ),
                            },
                            {"role": "user", "content": context + "\n\nUser Question: " + prompt},
                        ],
                        max_tokens=800,
                        temperature=0.7,
                    )
                    reply = response.choices[0].message.content.strip()
                except Exception as e:
                    reply = f"⚠️ Error: {e}"
                st.markdown(reply)
                st.session_state.messages.append({"role": "assistant", "content": reply})

