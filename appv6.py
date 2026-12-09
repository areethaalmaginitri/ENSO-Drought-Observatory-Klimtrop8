import os
import re
import json
import unicodedata
import numpy as np
import pandas as pd
import geopandas as gpd
import xarray as xr
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# =========================
# 1. PAGE CONFIG (WAJIB PALING ATAS)
# =========================
st.set_page_config(
    page_title="ENSO Drought Observatory",
    page_icon="🌤️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# =========================
# 2. HELPER & CACHED LOADERS
# =========================
OUTPUT_DIR = ""

def normalize_region(name):
    name = str(name).upper().strip()
    name = unicodedata.normalize("NFKD", name)
    name = "".join(c for c in name if not unicodedata.combining(c))
    name = re.sub(r"\bKABUPATEN\b|\bKAB\b|\bKOTA\b", "", name)
    name = re.sub(r"[^A-Z0-9]", "", name)
    return name

@st.cache_data
def load_jatim_shapefile(shp_path="jatim_kabkota.shp"):
    gdf = gpd.read_file(shp_path)
    if "NAME_1" in gdf.columns:
        filtered = gdf[gdf["NAME_1"].astype(str).str.upper() == "JAWA TIMUR"]
        jatim = filtered.copy() if not filtered.empty else gdf.copy()
    else:
        jatim = gdf.copy()
    jatim = jatim.to_crs("EPSG:4326").reset_index(drop=True)
    if "GID_2" in jatim.columns:
        jatim["map_id"] = jatim["GID_2"].astype(str)
    return jatim

def get_output_path(filename):
    return os.path.join(OUTPUT_DIR, filename)

def output_exists(filename):
    return os.path.exists(get_output_path(filename))

def show_output_image(filename, caption=None):
    path = get_output_path(filename)
    if output_exists(filename):
        st.image(path, caption=caption, use_container_width=True)
    else:
        st.warning(f"File belum ditemukan: {path}")


def show_interpretation(paragraph, title="Interpretasi Hasil"):
    """Display a short report-based interpretation beneath a result."""
    with st.container(border=True):
        st.markdown(f"#### {title}")
        st.write(paragraph)


def render_enso_ship():
    """Show a decorative research vessel once after a navigation/button action."""
    if st.session_state.pop("enso_ship_pending", False):
        st.markdown("""
        <div class="enso-ship-pass" aria-hidden="true">
          <div class="enso-ship-wake"></div>
          <svg class="enso-ship" viewBox="0 0 180 90" xmlns="http://www.w3.org/2000/svg">
            <defs>
              <linearGradient id="shipHull" x1="0" y1="0" x2="1" y2="1">
                <stop offset="0%" stop-color="#F3DCAE"/>
                <stop offset="100%" stop-color="#D58A55"/>
              </linearGradient>
              <filter id="shipGlow">
                <feGaussianBlur stdDeviation="3" result="b"/>
                <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
              </filter>
            </defs>
            <!-- mast and sails -->
            <path d="M91 12 V62" stroke="#D9E5E8" stroke-width="2"/>
            <path d="M88 17 Q57 35 67 57 L88 57 Z" fill="#83B8B0" fill-opacity=".92" stroke="#C8E4DD" stroke-width="1"/>
            <path d="M95 24 Q124 36 112 57 L95 57 Z" fill="#F4A261" fill-opacity=".94" stroke="#F7D4A6" stroke-width="1"/>
            <!-- research vessel hull -->
            <path d="M34 62 Q89 78 145 62 L131 79 Q88 88 49 78 Z" fill="url(#shipHull)" stroke="#FFE0B4" stroke-width="1.4" filter="url(#shipGlow)"/>
            <path d="M48 65 H132" stroke="#17354A" stroke-width="2" opacity=".8"/>
            <rect x="79" y="53" width="23" height="9" rx="2" fill="#E8EDF3"/>
            <circle cx="88" cy="57" r="2" fill="#2A9D8F"/>
            <path d="M20 84 Q44 77 67 84 T114 84 T160 84" fill="none" stroke="#83B8B0" stroke-width="2" stroke-linecap="round" opacity=".85"/>
          </svg>
          <div class="enso-ship-label">ENSO RESEARCH VESSEL</div>
        </div>
        """, unsafe_allow_html=True)



def render_page_ambience(page_name):
    """Render a subtle, decorative animated background for the active dashboard page."""
    page_map = {
        "Overview": ("overview", """
          <circle class="ambient-ring" cx="760" cy="310" r="175"/>
          <circle class="ambient-ring" cx="760" cy="310" r="125"/>
          <path class="ambient-soft" d="M330 330 C470 180 620 470 820 290 S1100 180 1300 330"/>
          <path class="ambient-line" d="M330 330 C470 180 620 470 820 290 S1100 180 1300 330"/>
          <circle class="ambient-node" cx="760" cy="135" r="6"/>
          <circle class="ambient-node" cx="930" cy="310" r="4"/>
          <text class="ambient-label" x="650" y="540">GLOBAL CLIMATE SYSTEM</text>
        """),
        "Drought Hazard": ("drought", """
          <path class="ambient-soft" d="M260 420 Q400 320 520 405 T790 390 T1120 410"/>
          <path class="ambient-line" d="M260 420 Q400 320 520 405 T790 390 T1120 410"/>
          <path class="ambient-line" d="M310 470 Q450 370 570 455 T840 440 T1170 460" style="animation-delay:-7s"/>
          <path class="ambient-fill" d="M430 230 l35 34 -18 31 38 23 -24 40 44 30 -12 52"/>
          <path class="ambient-fill" d="M650 180 l-22 38 28 26 -34 34 27 33 -17 45"/>
          <circle class="ambient-node" cx="520" cy="405" r="7"/>
          <text class="ambient-label" x="650" y="540">DROUGHT &amp; HEAT SIGNAL</text>
        """),
        "Hazard Comparison": ("comparison", """
          <path class="ambient-soft" d="M300 270 C430 120 570 420 700 270"/>
          <path class="ambient-line" d="M300 270 C430 120 570 420 700 270"/>
          <path class="ambient-soft" d="M700 360 C830 210 970 510 1120 340"/>
          <path class="ambient-line" d="M700 360 C830 210 970 510 1120 340"/>
          <path class="ambient-ring" cx="700" cy="315" r="190"/>
          <path class="ambient-line" d="M700 115 V510" style="stroke-dasharray:3 10"/>
          <text class="ambient-label" x="430" y="540">CONVENTIONAL</text>
          <text class="ambient-label" x="830" y="540">MODOKI</text>
        """),
        "Climate Composite": ("composite", """
          <path class="ambient-soft" d="M170 280 C360 220 470 300 650 265 S950 220 1220 280"/>
          <path class="ambient-line" d="M170 280 C360 220 470 300 650 265 S950 220 1220 280"/>
          <path class="ambient-line" d="M170 320 C360 260 470 340 650 305 S950 260 1220 320" style="animation-delay:-5s"/>
          <path class="ambient-line" d="M170 360 C360 300 470 380 650 345 S950 300 1220 360" style="animation-delay:-10s"/>
          <path class="ambient-ring" cx="730" cy="310" r="245"/>
          <circle class="ambient-node" cx="650" cy="265" r="7"/>
          <text class="ambient-label" x="610" y="540">PACIFIC OCEAN CURRENTS</text>
        """),
        "Partial Correlation": ("correlation", """
          <g class="ambient-line">
            <path d="M350 220 L560 330 L780 190 L1000 320 L1150 210"/>
            <path d="M350 220 L430 450 L780 190 L850 450 L1150 210"/>
            <path d="M430 450 L650 500 L850 450 L1000 320"/>
          </g>
          <circle class="ambient-node" cx="350" cy="220" r="8"/>
          <circle class="ambient-node" cx="560" cy="330" r="7" style="animation-delay:.7s"/>
          <circle class="ambient-node" cx="780" cy="190" r="9" style="animation-delay:1.2s"/>
          <circle class="ambient-node" cx="1000" cy="320" r="7" style="animation-delay:1.7s"/>
          <circle class="ambient-node" cx="430" cy="450" r="6"/>
          <circle class="ambient-node" cx="850" cy="450" r="6"/>
          <text class="ambient-label" x="620" y="550">CLIMATE VARIABLE NETWORK</text>
        """),
        "Spatial Characteristics": ("spatial", """
          <g class="ambient-line" style="stroke-dasharray:3 8">
            <path d="M260 130 H1150 M260 230 H1150 M260 330 H1150 M260 430 H1150"/>
            <path d="M360 90 V490 M560 90 V490 M760 90 V490 M960 90 V490"/>
          </g>
          <path class="ambient-fill" d="M690 160 L760 180 795 235 770 280 800 330 760 405 715 450 680 390 660 320 635 260 Z"/>
          <path class="ambient-line" d="M650 300 Q760 260 840 340"/>
          <circle class="ambient-node" cx="710" cy="245" r="6"/>
          <circle class="ambient-node" cx="750" cy="330" r="6" style="animation-delay:1s"/>
          <circle class="ambient-node" cx="720" cy="390" r="5" style="animation-delay:2s"/>
          <text class="ambient-label" x="650" y="540">SPATIAL OBSERVATION GRID</text>
        """),
        "Regional Analysis": ("regional", """
          <path class="ambient-soft" d="M250 360 Q430 260 620 350 T1000 330"/>
          <path class="ambient-line" d="M250 360 Q430 260 620 350 T1000 330"/>
          <path class="ambient-line" d="M350 410 Q520 330 710 405 T1080 385" style="animation-delay:-8s"/>
          <path class="ambient-ring" cx="760" cy="320" r="180"/>
          <circle class="ambient-node" cx="760" cy="140" r="6"/>
          <circle class="ambient-node" cx="940" cy="320" r="5"/>
          <text class="ambient-label" x="650" y="540">EAST JAVA FIELD EXPLORATION</text>
        """),
        "Daftar Pustaka": ("archive", """
          <g class="ambient-fill">
            <rect x="480" y="190" width="170" height="220" rx="8"/>
            <rect x="670" y="160" width="170" height="250" rx="8"/>
            <rect x="860" y="205" width="150" height="205" rx="8"/>
          </g>
          <g class="ambient-line">
            <path d="M510 245 H620 M510 275 H620 M510 305 H600"/>
            <path d="M700 220 H810 M700 250 H810 M700 280 H790"/>
            <path d="M890 255 H980 M890 285 H980 M890 315 H965"/>
          </g>
          <circle class="ambient-particle" cx="420" cy="180" r="4"/>
          <circle class="ambient-particle" cx="1040" cy="150" r="3" style="animation-delay:1.5s"/>
          <circle class="ambient-particle" cx="930" cy="460" r="4" style="animation-delay:2.5s"/>
          <text class="ambient-label" x="650" y="540">RESEARCH KNOWLEDGE ARCHIVE</text>
        """)
    }
    theme, artwork = page_map.get(page_name, page_map["Overview"])
    # Remove leading indentation so Markdown does not interpret SVG lines as a code block.
    artwork = "\n".join(line.strip() for line in artwork.splitlines()).strip()
    transition = ""
    if st.session_state.pop("enso_transition_pending", False):
        transition = '<div class="enso-transition-sweep"></div>'
    st.markdown(f"""
      {transition}
      <div class="enso-page-ambience {theme}" aria-hidden="true">
        <svg viewBox="0 0 1400 700" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg">
          {artwork}
        </svg>
      </div>
    """, unsafe_allow_html=True)


# =========================
# 3. GLOBAL STYLING & ANIMATIONS
# =========================
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;700;800&display=swap');

.stApp {
    background: radial-gradient(circle at 85% 20%, #162B45 0%, #0B1726 55%, #07101B 100%);
    color: #E8EDF3;
    font-family: 'DM Sans', sans-serif;
}

[data-testid="stSidebar"] {
    background: #111F30;
    border-right: 1px solid #263A50;
}

.block-container {
    padding-top: 2rem;
    padding-bottom: 2.5rem;
}

h1, h2, h3 {
    font-family: 'Manrope', sans-serif;
    color: #F1F5F9 !important;
}

/* Metric Cards */
div[data-testid="stMetric"] {
    background: #17283B;
    border: 1px solid #293F56;
    padding: 18px;
    border-radius: 14px;
    transition: transform 0.2s ease, border-color 0.2s ease;
}
div[data-testid="stMetric"]:hover {
    transform: translateY(-2px);
    border-color: #F4A261;
}
div[data-testid="stMetricLabel"] { color: #91A6BB !important; }
div[data-testid="stMetricValue"] { color: #F4A261 !important; }

/* Hero Banner Inside Pages */
.hero {
    background: linear-gradient(120deg, #17283B, #203951);
    padding: 28px 32px;
    border-radius: 18px;
    border: 1px solid #314A63;
    margin-bottom: 22px;
}
.hero-label {
    color: #F4A261;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 2px;
}
.hero-title {
    font-size: 30px;
    font-weight: 800;
    color: #F1F5F9;
    margin-top: 8px;
    line-height: 1.25;
}
.hero-subtitle {
    color: #A9BCCD;
    font-size: 14px;
    margin-top: 10px;
    line-height: 1.65;
}

/* Cover Animations & Cards */
@keyframes floatGlobe {
    0%, 100% { transform: translateY(0px); }
    50% { transform: translateY(-8px); }
}
@keyframes spinOrbit {
    0% { transform: rotate(0deg); }
    100% { transform: rotate(360deg); }
}
@keyframes pulseSun {
    0%, 100% { box-shadow: 0 0 25px rgba(244, 162, 97, 0.35); }
    50% { box-shadow: 0 0 45px rgba(244, 162, 97, 0.65); }
}

.orbit-stage {
    position: relative;
    width: 150px;
    height: 150px;
    margin: 10px auto 18px auto;
    display: flex;
    align-items: center;
    justify-content: center;
    animation: floatGlobe 4.5s ease-in-out infinite;
}
.orbit-ring {
    position: absolute;
    width: 144px;
    height: 144px;
    border-radius: 50%;
    border: 1.5px dashed rgba(244, 162, 97, 0.55);
    animation: spinOrbit 18s linear infinite;
}
.orbit-satellite {
    position: absolute;
    top: -6px;
    left: 50%;
    transform: translateX(-50%);
    width: 12px;
    height: 12px;
    background: #F4A261;
    border-radius: 50%;
    box-shadow: 0 0 10px #F4A261;
}
.earth-core {
    width: 88px;
    height: 88px;
    border-radius: 50%;
    background: linear-gradient(135deg, #1E6091 0%, #2A9D8F 55%, #F4A261 100%);
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 40px;
    animation: pulseSun 4s ease-in-out infinite;
}

.cover-pill {
    display: inline-block;
    background: rgba(244, 162, 97, 0.14);
    border: 1px solid rgba(244, 162, 97, 0.45);
    color: #F4A261;
    padding: 5px 14px;
    border-radius: 999px;
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 1.4px;
    margin-bottom: 14px;
}

.cover-main-title {
    font-family: 'Manrope', sans-serif;
    font-size: 52px;
    font-weight: 800;
    line-height: 1.08;
    color: #F8FAFC;
    margin-bottom: 18px;
}
.cover-main-title span {
    background: linear-gradient(90deg, #F4A261, #E76F51);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}

.meta-card {
    background: rgba(23, 40, 59, 0.75);
    border: 1px solid #293F56;
    border-radius: 14px;
    padding: 14px 18px;
}
.meta-card-label {
    font-size: 11px;
    color: #8CA3B8;
    letter-spacing: 1.2px;
    text-transform: uppercase;
}
.meta-card-val {
    font-size: 16px;
    font-weight: 700;
    color: #F1F5F9;
    margin-top: 3px;
}

.pacific-strip {
    background: #102033;
    border: 1px solid #263E57;
    border-radius: 12px;
    padding: 12px 14px;
    margin-top: 10px;
    font-size: 13px;
    color: #CBD5E1;
}
/* Card khusus alas peta: punya alas terang-gelap kontras & efek hover interaktif */
div[data-testid="stVerticalBlockBorderWrapper"]:has(.map-card-marker) {
    background: linear-gradient(160deg, #17283B 0%, #132233 100%);
    border: 1px solid #2D4663 !important;
    border-radius: 18px !important;
    padding: 18px 20px 14px 20px !important;
    box-shadow: 0 10px 28px rgba(0, 0, 0, 0.28);
    transition: transform 0.22s ease, border-color 0.22s ease, box-shadow 0.22s ease;
}

div[data-testid="stVerticalBlockBorderWrapper"]:has(.map-card-marker):hover {
    transform: translateY(-3px);
    border-color: #F4A261 !important;
    box-shadow: 0 16px 36px rgba(0, 0, 0, 0.42);
}

/* ENSO animated world-map backdrop — cover only */
.enso-world-bg {
    position: fixed;
    inset: 0;
    z-index: 0;
    pointer-events: none;
    overflow: hidden;
    opacity: 0.78;
    background:
        radial-gradient(ellipse at 52% 42%, rgba(20, 76, 91, 0.16), transparent 58%),
        linear-gradient(180deg, rgba(7, 16, 27, 0.04), rgba(7, 16, 27, 0.35));
}
.stApp [data-testid="stMainBlockContainer"] { position: relative; z-index: 1; }
.enso-world-bg svg {
    position: absolute;
    width: min(118vw, 1500px);
    height: auto;
    left: 50%;
    top: 48%;
    transform: translate(-50%, -50%);
    overflow: visible;
}
.enso-world-bg .continent {
    fill: rgba(91, 133, 151, 0.12);
    stroke: rgba(131, 184, 176, 0.38);
    stroke-width: 1.15;
    vector-effect: non-scaling-stroke;
}
.enso-world-bg .gridline {
    fill: none;
    stroke: rgba(131, 184, 176, 0.13);
    stroke-width: 1;
    stroke-dasharray: 3 8;
}
.enso-world-bg .enso-band {
    fill: none;
    stroke: url(#ensoWarm);
    stroke-width: 34;
    stroke-linecap: round;
    opacity: 0.18;
    filter: url(#ensoBlur);
    stroke-dasharray: 170 520;
    animation: ensoCurrent 15s linear infinite;
}
.enso-world-bg .enso-core {
    fill: none;
    stroke: url(#ensoWarm);
    stroke-width: 5;
    stroke-linecap: round;
    opacity: 0.68;
    filter: url(#ensoGlow);
    stroke-dasharray: 80 610;
    animation: ensoCurrent 15s linear infinite;
}
.enso-world-bg .enso-pulse {
    fill: #F4A261;
    opacity: 0.85;
    filter: url(#ensoGlow);
    transform-box: fill-box;
    transform-origin: center;
    animation: ensoPulse 3.8s ease-in-out infinite;
}
.enso-world-bg .enso-flow {
    fill: none;
    stroke: rgba(244, 190, 120, 0.55);
    stroke-width: 1.8;
    stroke-dasharray: 5 10;
    animation: ensoFlow 20s linear infinite;
}
.cover-content {
    position: relative;
    z-index: 1;
}
@keyframes ensoCurrent {
    from { stroke-dashoffset: 0; }
    to { stroke-dashoffset: -690; }
}
@keyframes ensoFlow {
    from { stroke-dashoffset: 0; }
    to { stroke-dashoffset: -300; }
}
@keyframes ensoPulse {
    0%, 100% { opacity: .35; transform: scale(.82); }
    50% { opacity: .95; transform: scale(1.35); }
}
@media (prefers-reduced-motion: reduce) {
    .enso-world-bg * { animation: none !important; }
}


/* ENSO research vessel — one-shot transition animation */
.enso-ship-pass {
    position: fixed;
    z-index: 999999;
    left: 0;
    top: 73vh;
    width: 100vw;
    height: 100px;
    pointer-events: none;
    overflow: visible;
    animation: shipPass 3.8s cubic-bezier(.18,.62,.32,1) both;
}
.enso-ship {
    position: absolute;
    left: 0;
    top: 0;
    width: 150px;
    height: 76px;
    filter: drop-shadow(0 0 10px rgba(244,162,97,.36));
    animation: shipBob .75s ease-in-out infinite alternate;
}
.enso-ship-wake {
    position: absolute;
    left: -210px;
    top: 51px;
    width: 250px;
    height: 18px;
    border-top: 2px solid rgba(131,184,176,.72);
    border-radius: 50%;
    filter: drop-shadow(0 0 7px rgba(131,184,176,.7));
    transform: rotate(-2deg);
}
.enso-ship-wake::after {
    content: "";
    position: absolute;
    left: 28px;
    top: 7px;
    width: 175px;
    border-top: 1px dashed rgba(214,183,121,.62);
    border-radius: 50%;
}
.enso-ship-label {
    position: absolute;
    left: 28px;
    top: 78px;
    color: rgba(243,220,174,.82);
    font: 10px 'DM Sans', sans-serif;
    letter-spacing: 2px;
    white-space: nowrap;
    text-shadow: 0 0 10px rgba(244,162,97,.55);
}
@keyframes shipPass {
    0%   { transform: translateX(-190px); opacity: 0; }
    8%   { opacity: 1; }
    88%  { opacity: 1; }
    100% { transform: translateX(calc(100vw + 210px)); opacity: 0; }
}
@keyframes shipBob {
    from { transform: translateY(-3px) rotate(-1deg); }
    to   { transform: translateY(3px) rotate(1deg); }
}
@media (prefers-reduced-motion: reduce) {
    .enso-ship-pass, .enso-ship { animation: none !important; }
    .enso-ship-pass { display: none !important; }
}


/* Per-page ambient motion: atmospheric, restrained, and behind dashboard content */
.stApp [data-testid="stMainBlockContainer"] { position: relative; z-index: 2; }
.stApp [data-testid="stSidebar"] { position: relative; z-index: 5; }
.enso-page-ambience {
    position: fixed;
    inset: 44px 0 0 233px;
    z-index: 0;
    pointer-events: none;
    overflow: hidden;
    opacity: .72;
    background:
        radial-gradient(ellipse at 72% 16%, var(--page-glow-a), transparent 38%),
        radial-gradient(ellipse at 18% 82%, var(--page-glow-b), transparent 42%);
}
.enso-page-ambience svg {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
}
.enso-page-ambience .ambient-line {
    fill: none;
    stroke: var(--page-line);
    stroke-width: 1.6;
    stroke-linecap: round;
    stroke-dasharray: 7 13;
    animation: ambientDash 24s linear infinite;
}
.enso-page-ambience .ambient-soft {
    fill: none;
    stroke: var(--page-line);
    stroke-width: 22;
    opacity: .10;
    filter: blur(12px);
    stroke-linecap: round;
    stroke-dasharray: 120 500;
    animation: ambientDash 19s linear infinite;
}
.enso-page-ambience .ambient-node {
    fill: var(--page-accent);
    filter: drop-shadow(0 0 7px var(--page-accent));
    transform-box: fill-box;
    transform-origin: center;
    animation: ambientPulse 4s ease-in-out infinite;
}
.enso-page-ambience .ambient-ring {
    fill: none;
    stroke: var(--page-line);
    stroke-width: 1.4;
    stroke-dasharray: 4 9;
    transform-origin: center;
    animation: ambientRotate 70s linear infinite;
}
.enso-page-ambience .ambient-label {
    fill: var(--page-label);
    font: 11px 'DM Sans', sans-serif;
    letter-spacing: 3px;
    opacity: .56;
}
.enso-page-ambience .ambient-fill {
    fill: var(--page-accent);
    opacity: .07;
    stroke: var(--page-line);
    stroke-width: 1.2;
}
.enso-page-ambience .ambient-particle {
    fill: var(--page-accent);
    opacity: .65;
    filter: drop-shadow(0 0 5px var(--page-accent));
    animation: ambientFloat 7s ease-in-out infinite;
}
.enso-page-ambience.overview {
    --page-glow-a: rgba(42,157,143,.16);
    --page-glow-b: rgba(104,120,166,.13);
    --page-line: rgba(131,184,176,.34);
    --page-accent: #83B8B0;
    --page-label: #A9C8C7;
}
.enso-page-ambience.drought {
    --page-glow-a: rgba(244,162,97,.15);
    --page-glow-b: rgba(177,91,55,.12);
    --page-line: rgba(244,162,97,.32);
    --page-accent: #F4A261;
    --page-label: #E6B98C;
}
.enso-page-ambience.comparison {
    --page-glow-a: rgba(244,162,97,.13);
    --page-glow-b: rgba(42,157,143,.13);
    --page-line: rgba(198,176,143,.34);
    --page-accent: #D6B779;
    --page-label: #D6C7A9;
}
.enso-page-ambience.composite {
    --page-glow-a: rgba(42,157,143,.19);
    --page-glow-b: rgba(30,96,145,.16);
    --page-line: rgba(105,194,190,.38);
    --page-accent: #83B8B0;
    --page-label: #9ACDCE;
}
.enso-page-ambience.correlation {
    --page-glow-a: rgba(104,120,166,.16);
    --page-glow-b: rgba(42,157,143,.12);
    --page-line: rgba(157,171,211,.38);
    --page-accent: #A6B5E0;
    --page-label: #B9C4E4;
}
.enso-page-ambience.spatial {
    --page-glow-a: rgba(42,157,143,.16);
    --page-glow-b: rgba(214,183,121,.10);
    --page-line: rgba(131,184,176,.38);
    --page-accent: #83B8B0;
    --page-label: #A5C9C1;
}
.enso-page-ambience.regional {
    --page-glow-a: rgba(214,183,121,.13);
    --page-glow-b: rgba(42,157,143,.12);
    --page-line: rgba(214,183,121,.34);
    --page-accent: #D6B779;
    --page-label: #D8C79E;
}
.enso-page-ambience.archive {
    --page-glow-a: rgba(214,183,121,.12);
    --page-glow-b: rgba(104,120,166,.12);
    --page-line: rgba(214,183,121,.28);
    --page-accent: #D6B779;
    --page-label: #D8C79E;
}
.enso-transition-sweep {
    position: fixed;
    z-index: 999998;
    inset: 0;
    pointer-events: none;
    background: linear-gradient(105deg, transparent 0%, rgba(131,184,176,.02) 38%, rgba(244,190,120,.22) 50%, rgba(131,184,176,.04) 62%, transparent 100%);
    transform: translateX(-110%);
    animation: ensoSweep .72s ease-out both;
}
@keyframes ambientDash { to { stroke-dashoffset: -420; } }
@keyframes ambientPulse { 0%,100% { opacity:.35; transform:scale(.78); } 50% { opacity:.9; transform:scale(1.28); } }
@keyframes ambientRotate { to { transform: rotate(360deg); } }
@keyframes ambientFloat { 0%,100% { transform:translateY(0); opacity:.3; } 50% { transform:translateY(-13px); opacity:.85; } }
@keyframes ensoSweep { to { transform: translateX(110%); opacity:0; } }
@media (max-width: 700px) {
    .enso-page-ambience { inset-left: 0; left: 0; }
}
@media (prefers-reduced-motion: reduce) {
    .enso-page-ambience *, .enso-transition-sweep { animation: none !important; }
    .enso-transition-sweep { display:none !important; }
}

</style>
""", unsafe_allow_html=True)

# =========================
# 4. INTERACTIVE COVER PAGE
# =========================
if "show_cover" not in st.session_state:
    st.session_state.show_cover = True

if st.session_state.show_cover:
    # Sembunyikan sidebar sepenuhnya agar cover full-screen & bersih
    st.markdown("""
    <style>
        [data-testid="stSidebar"], [data-testid="collapsedControl"] {
            display: none !important;
        }
    </style>
    """, unsafe_allow_html=True)

    # Animated Pacific ENSO map backdrop (cover page only)
    st.markdown("""
    <div class="enso-world-bg" aria-hidden="true">
      <svg viewBox="0 0 1200 620" xmlns="http://www.w3.org/2000/svg">
        <defs>
          <linearGradient id="ensoWarm" x1="0" y1="0" x2="1" y2="0">
            <stop offset="0%" stop-color="#2A9D8F" stop-opacity="0.1"/>
            <stop offset="45%" stop-color="#F4A261"/>
            <stop offset="100%" stop-color="#E76F51" stop-opacity="0.25"/>
          </linearGradient>
          <filter id="ensoBlur"><feGaussianBlur stdDeviation="13"/></filter>
          <filter id="ensoGlow">
            <feGaussianBlur stdDeviation="4" result="blur"/>
            <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
          </filter>
        </defs>
        <g class="gridline">
          <path d="M60 150 H1140 M60 250 H1140 M60 350 H1140 M60 450 H1140"/>
          <path d="M200 70 V550 M400 70 V550 M600 70 V550 M800 70 V550 M1000 70 V550"/>
          <ellipse cx="600" cy="310" rx="520" ry="225"/>
          <ellipse cx="600" cy="310" rx="340" ry="225"/>
        </g>
        <!-- Simplified world silhouettes, intentionally atmospheric rather than a data map -->
        <g class="continent">
          <path d="M115 165 L150 128 205 112 250 126 275 155 260 182 225 190 213 220 185 237 160 220 132 213 115 190 Z"/>
          <path d="M250 245 L282 260 302 298 292 340 310 372 293 421 270 458 250 421 243 378 224 343 230 300 Z"/>
          <path d="M420 155 L455 132 495 140 516 162 498 183 465 185 450 205 422 194 Z"/>
          <path d="M475 215 L520 198 560 215 574 255 560 294 545 335 520 372 497 342 490 300 468 270 Z"/>
          <path d="M520 150 L575 125 650 130 700 152 745 148 792 170 835 165 880 190 920 220 900 248 860 244 830 270 790 255 765 280 725 263 700 235 655 245 620 220 580 220 550 195 Z"/>
          <path d="M650 270 L700 255 745 278 770 320 752 360 720 380 690 355 675 320 Z"/>
          <path d="M825 340 L860 330 900 345 925 370 905 395 865 390 840 370 Z"/>
          <path d="M970 405 L1005 390 1040 405 1050 430 1025 450 985 445 965 425 Z"/>
        </g>
        <!-- Equatorial Pacific warm anomaly ribbon and eastward-moving pulse -->
        <path class="enso-band" d="M170 325 C330 300 445 320 565 315 S800 315 1010 300"/>
        <path class="enso-core" d="M170 325 C330 300 445 320 565 315 S800 315 1010 300"/>
        <path class="enso-flow" d="M190 355 C370 340 500 352 650 342 S870 342 1010 330"/>
        <circle class="enso-pulse" cx="650" cy="315" r="7"/>
        <circle class="enso-pulse" cx="650" cy="315" r="19" fill="none" stroke="#F4A261" stroke-width="1.5" style="animation-delay:1s"/>
        <g fill="#F4A261" font-family="sans-serif" font-size="13" letter-spacing="2" opacity=".72">
          <text x="340" y="286">EQUATORIAL PACIFIC</text>
          <text x="835" y="286">ENSO SIGNAL →</text>
        </g>
      </svg>
    </div>
    """, unsafe_allow_html=True)

    render_enso_ship()

    st.caption("◉  TROPICAL CLIMATOLOGY RESEARCH  ·  IPB UNIVERSITY")
    st.write("")

    left, right = st.columns([1.35, 0.95], gap="large")

    with left:
        st.markdown('<div class="cover-pill">🌤️ CLIMATE OBSERVATORY · EAST JAVA</div>', unsafe_allow_html=True)

        st.markdown("""
        <div class="cover-main-title">
            ENSO &amp; <span>DROUGHT</span><br>
            OBSERVATORY
        </div>
        """, unsafe_allow_html=True)

        st.markdown(
            """
            <p style="font-size: 16px; color: #B4C5D6; line-height: 1.7; max-width: 580px;">
            Menjelajahi jejak anomali suhu muka laut Pasifik hingga dampaknya terhadap
            <b>bahaya kekeringan meteorologis</b> di 38 Kabupaten/Kota Jawa Timur
            pada kejadian <b>El Niño Konvensional</b> dan <b>El Niño Modoki</b>.
            </p>
            """,
            unsafe_allow_html=True
        )

        st.write("")

        m1, m2, m3 = st.columns(3)
        with m1:
            st.markdown("""
            <div class="meta-card">
                <div class="meta-card-label">📍 Study Region</div>
                <div class="meta-card-val">Jawa Timur</div>
            </div>
            """, unsafe_allow_html=True)
        with m2:
            st.markdown("""
            <div class="meta-card">
                <div class="meta-card-label">🗓️ Climatology</div>
                <div class="meta-card-val">1991 — 2020</div>
            </div>
            """, unsafe_allow_html=True)
        with m3:
            st.markdown("""
            <div class="meta-card">
                <div class="meta-card-label">📊 Indicators</div>
                <div class="meta-card-val">SPI-3 &amp; CDD</div>
            </div>
            """, unsafe_allow_html=True)

        st.write("")
        st.write("")

        btn_col1, btn_col2 = st.columns([1.2, 1])
        with btn_col1:
            if st.button(
                "🚀  MASUK KE OBSERVATORY",
                type="primary",
                use_container_width=True,
                key="enter_observatory"
            ):
                st.session_state.show_cover = False
                st.session_state.enso_ship_pending = True
                st.rerun()
        with btn_col2:
            st.caption("Klik untuk membuka peta spasial, komposit iklim, dan analisis korelasi parsial.")

    with right:
        with st.container(border=True):
            st.markdown(
                "<div style='text-align:center; font-size:11px; letter-spacing:1.5px; color:#91A6BB;'>"
                "INTERACTIVE ENSO SIGNAL PREVIEW</div>",
                unsafe_allow_html=True
            )

            # Animasi Orbit Bumi & Sinyal Iklim
            st.markdown("""
            <div class="orbit-stage">
                <div class="orbit-ring">
                    <div class="orbit-satellite"></div>
                </div>
                <div class="earth-core">🌏</div>
            </div>
            """, unsafe_allow_html=True)

            # Mini-interaktif: Pengguna bisa intip beda Konvensional vs Modoki langsung di cover!
            preview_mode = st.radio(
                "Pilih Sinyal Pasifik:",
                ["🔥 El Niño Konvensional", "🎯 El Niño Modoki"],
                horizontal=True,
                label_visibility="collapsed"
            )

            if "Konvensional" in preview_mode:
                st.markdown("""
                <div class="pacific-strip">
                    <b>Pemanasan Pasifik Timur (Niño 3 / 3.4)</b><br>
                    <span style="color:#F4A261;">●</span> Kolam air hangat bergeser jauh ke timur Pasifik.<br>
                    <span style="color:#91A6BB;">➔ Cenderung memicu defisit curah hujan luas saat JJA–SON di Jawa Timur.</span>
                </div>
                """, unsafe_allow_html=True)
            else:
                st.markdown("""
                <div class="pacific-strip">
                    <b>Pemanasan Pasifik Tengah (EMI)</b><br>
                    <span style="color:#E76F51;">●</span> Anomali hangat terpusat di Pasifik ekuator tengah, diapit suhu lebih dingin di barat &amp; timur.<br>
                    <span style="color:#91A6BB;">➔ Pola respon kekeringan spasialnya berbeda dibanding tipe konvensional.</span>
                </div>
                """, unsafe_allow_html=True)

    st.write("")
    st.divider()

    f1, f2, f3 = st.columns([1.2, 1, 1.2])
    with f1:
        st.caption("MATA KULIAH")
        st.markdown("**Klimatologi Tropika**")
    with f2:
        st.caption("TIM PENELITI")
        st.markdown("**Kelompok 8**")
    with f3:
        st.caption("INSTITUSI")
        st.markdown("**IPB University · 2026**")

    with st.expander("👥 Lihat Daftar Anggota Kelompok 8 & Dosen Pengampu"):
        col_tim, col_dosen = st.columns(2)
        with col_tim:
            st.markdown("**Anggota Kelompok 8**")
            st.markdown("""
            1. Siti Nur Fadilah Nasrudy — `G2401231077`
            2. Elzi Saputra — `G2401241007`
            3. Muhammad Fazza Ilham Ersafero — `G2401241025`
            4. Khaerunisa Sinta Dewi — `G2401241035`
            5. Buana Zaky Depasko — `G2401241052`
            6. Areetha Alma Ginitri — `G2401241053`
            7. Finky Intania — `G2401241073`
            8. Puspita Devianti Sukma — `G2401241075`
            """)
        with col_dosen:
            st.markdown("**Dosen Pengampu**")
            st.markdown("""
            - Dr. Drs. Bambang Dwi Dasanto, M.Si.
            - Dr. Akhmad Faqih, S.Si.
            """)

    st.stop()

# =========================
# LOAD STUDY AREA
# =========================

jatim = load_jatim_shapefile("jatim_kabkota.shp")
geojson_jatim = jatim.__geo_interface__

# =========================
# EAST JAVA MAP
# =========================

import json

jatim = jatim.reset_index(drop=True)
jatim["map_id"] = jatim["GID_2"].astype(str)

geojson_jatim = json.loads(jatim.to_json())

fig_map = go.Figure(
    go.Choropleth(
        geojson=geojson_jatim,
        locations=jatim["map_id"],
        z=[1] * len(jatim),
        featureidkey="properties.map_id",
        colorscale=[
            [0, "#26445F"],
            [1, "#26445F"]
        ],
        showscale=False,
        marker_line_color="#F4A261",
        marker_line_width=0.8,
        hovertext=jatim["NAME_2"],
        hovertemplate="<b>%{hovertext}</b><extra></extra>"
    )
)

fig_map.update_geos(
    fitbounds="locations",
    visible=False,
    bgcolor="#17283B"
)

fig_map.update_layout(
    height=400,
    margin=dict(l=0, r=0, t=0, b=0),
    paper_bgcolor="#17283B",
    plot_bgcolor="#17283B"
)

# =========================
# STYLE
# =========================
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@400;600;700;800&display=swap');

.stApp {
    background: #0B1726;
    color: #E8EDF3;
    font-family: 'DM Sans', sans-serif;
}

[data-testid="stSidebar"] {
    background: #111F30;
    border-right: 1px solid #263A50;
}

.block-container {
    padding-top: 2rem;
    padding-bottom: 2rem;
}

h1, h2, h3 {
    font-family: 'Manrope', sans-serif;
    color: #F1F5F9 !important;
}

div[data-testid="stMetric"] {
    background: #17283B;
    border: 1px solid #293F56;
    padding: 18px;
    border-radius: 14px;
}

div[data-testid="stMetricLabel"] {
    color: #91A6BB !important;
}

div[data-testid="stMetricValue"] {
    color: #F4A261 !important;
}

.hero {
    background: linear-gradient(120deg, #17283B, #203951);
    padding: 30px;
    border-radius: 18px;
    border: 1px solid #314A63;
    margin-bottom: 20px;
}

.hero-label {
    color: #F4A261;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 2px;
}

.hero-title {
    font-size: 32px;
    font-weight: 800;
    color: #F1F5F9;
    margin-top: 10px;
    line-height: 1.25;
}

.hero-subtitle {
    color: #A9BCCD;
    font-size: 14px;
    margin-top: 12px;
    line-height: 1.7;
}

.panel {
    background: #17283B;
    border: 1px solid #293F56;
    border-radius: 16px;
    padding: 22px;
}

.panel-title {
    font-size: 17px;
    font-weight: 700;
    color: #F1F5F9;
}

.panel-subtitle {
    font-size: 12px;
    color: #91A6BB;
    margin-top: 4px;
}

.small-label {
    font-size: 11px;
    color: #91A6BB;
    letter-spacing: 1px;
}

.big-number {
    color: #F4A261;
    font-size: 26px;
    font-weight: 800;
}

div[data-testid="stPlotlyChart"] {
    background: transparent;
}

hr {
    border-color: #293F56;
}


/* Research Focus */
.focus-item {
    display: flex;
    align-items: flex-start;
    gap: 12px;
    padding: 16px 0;
    border-bottom: 1px solid #30465D;
}

.focus-item:last-child {
    border-bottom: none;
}

.focus-number {
    color: #F4A261;
    font-size: 13px;
    font-weight: 700;
    min-width: 28px;
    padding-top: 2px;
}

.focus-name {
    color: #F1F5F9;
    font-size: 15px;
    font-weight: 700;
    margin-bottom: 5px;
}

.focus-desc {
    color: #94AFC9;
    font-size: 12px;
    line-height: 1.6;
}


/* =========================
   ENSO VISUAL PASS — warm glow + gentle floating motion
   ========================= */
.stApp {
    background:
        radial-gradient(ellipse at 82% 16%, rgba(214, 183, 121, 0.13) 0%, transparent 34%),
        radial-gradient(ellipse at 12% 78%, rgba(42, 157, 143, 0.13) 0%, transparent 38%),
        radial-gradient(ellipse at 52% 48%, rgba(104, 120, 166, 0.10) 0%, transparent 42%),
        linear-gradient(135deg, #0B1726 0%, #101E30 52%, #091522 100%);
    background-size: 150% 150%;
    animation: ensoBackgroundDrift 22s ease-in-out infinite alternate;
}

@keyframes ensoBackgroundDrift {
    0%   { background-position: 0% 30%; }
    100% { background-position: 100% 70%; }
}

@keyframes ensoHaloBreathe {
    0%, 100% {
        opacity: 0.55;
        transform: translate(-50%, -50%) scale(0.94);
    }
    50% {
        opacity: 0.95;
        transform: translate(-50%, -50%) scale(1.08);
    }
}

@keyframes ensoParticleDrift {
    0%, 100% { transform: translate3d(0, 0, 0); opacity: 0.35; }
    50%      { transform: translate3d(5px, -10px, 0); opacity: 0.9; }
}

@keyframes ensoCardFloat {
    0%, 100% { transform: translateY(0); }
    50%      { transform: translateY(-3px); }
}

.orbit-stage {
    isolation: isolate;
    filter: drop-shadow(0 10px 28px rgba(18, 119, 133, 0.12));
}

.orbit-stage::before {
    content: "";
    position: absolute;
    z-index: -1;
    left: 50%;
    top: 50%;
    width: 184px;
    height: 184px;
    border-radius: 50%;
    background: radial-gradient(circle,
        rgba(244, 162, 97, 0.20) 0%,
        rgba(42, 157, 143, 0.13) 38%,
        rgba(42, 157, 143, 0) 72%);
    filter: blur(9px);
    animation: ensoHaloBreathe 5.5s ease-in-out infinite;
}

.orbit-stage::after {
    content: "✦";
    position: absolute;
    z-index: 2;
    top: 12px;
    right: 4px;
    color: rgba(243, 220, 174, 0.9);
    font-size: 13px;
    text-shadow: 0 0 12px rgba(244, 190, 120, 0.9);
    animation: ensoParticleDrift 4.2s ease-in-out infinite;
}

.orbit-ring {
    border-color: rgba(214, 183, 121, 0.62);
    filter: drop-shadow(0 0 5px rgba(214, 183, 121, 0.20));
}

.orbit-satellite {
    box-shadow:
        0 0 8px rgba(244, 162, 97, 0.95),
        0 0 18px rgba(244, 162, 97, 0.65),
        0 0 30px rgba(244, 162, 97, 0.28);
}

.earth-core {
    box-shadow:
        0 0 18px rgba(42, 157, 143, 0.38),
        0 0 38px rgba(244, 162, 97, 0.25),
        inset 0 0 18px rgba(255, 255, 255, 0.14);
    border: 1px solid rgba(243, 220, 174, 0.45);
    animation: pulseSun 4.8s ease-in-out infinite, floatGlobe 6s ease-in-out infinite;
}

.meta-card {
    backdrop-filter: blur(8px);
    background: linear-gradient(135deg, rgba(28, 48, 68, 0.82), rgba(18, 38, 55, 0.72));
    transition: transform 0.25s ease, border-color 0.25s ease, box-shadow 0.25s ease;
}
.meta-card:hover {
    transform: translateY(-3px);
    border-color: rgba(214, 183, 121, 0.72);
    box-shadow: 0 10px 26px rgba(214, 183, 121, 0.10);
}

.cover-pill {
    box-shadow: 0 0 22px rgba(244, 162, 97, 0.10);
}

.cover-main-title span {
    background: linear-gradient(90deg, #F3DCAE 0%, #F4A261 48%, #83B8B0 100%);
    -webkit-background-clip: text;
    background-clip: text;
}

.pacific-strip {
    background: linear-gradient(120deg, rgba(16, 32, 51, 0.94), rgba(24, 53, 67, 0.82));
    border-color: rgba(131, 184, 176, 0.24);
    box-shadow: inset 0 0 22px rgba(42, 157, 143, 0.05);
}

div[data-testid="stVerticalBlockBorderWrapper"]:has(.orbit-stage) {
    background: linear-gradient(145deg, rgba(25, 44, 64, 0.92), rgba(13, 31, 47, 0.92));
    border: 1px solid rgba(131, 184, 176, 0.28) !important;
    box-shadow:
        0 18px 48px rgba(0, 0, 0, 0.24),
        0 0 34px rgba(42, 157, 143, 0.08);
    animation: ensoCardFloat 8s ease-in-out infinite;
}

@media (prefers-reduced-motion: reduce) {
    .stApp,
    .orbit-stage,
    .orbit-stage::before,
    .orbit-stage::after,
    .earth-core,
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.orbit-stage) {
        animation: none !important;
    }
}

</style>
""", unsafe_allow_html=True)

# =========================
# 6. SIDEBAR NAVIGATION
# =========================
with st.sidebar:
    st.markdown("""
    <div style="padding: 6px 0 14px;">
        <div style="font-size: 26px;">🌤️</div>
        <div style="font-size: 19px; font-weight: 800; color: #F1F5F9; line-height: 1.2;">
            ENSO Drought
        </div>
        <div style="font-size: 11px; color: #8298AD; letter-spacing: 1.2px; margin-top: 2px;">
            OBSERVATORY · EAST JAVA
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.divider()

    menu_options = [
        "Overview",
        "Drought Hazard",
        "Hazard Comparison",
        "Climate Composite",
        "Partial Correlation",
        "Spatial Characteristics",
        "Regional Analysis",
        "Daftar Pustaka"
    ]

    if "selected_menu" not in st.session_state:
        st.session_state.selected_menu = "Overview"

    previous_menu = st.session_state.get("_enso_previous_menu", st.session_state.selected_menu)
    menu = st.radio(
        "NAVIGATION",
        menu_options,
        key="selected_menu"
    )
    if menu != previous_menu:
        st.session_state.enso_ship_pending = True
        st.session_state.enso_transition_pending = True
    st.session_state._enso_previous_menu = menu

    st.divider()

    st.markdown("""
    <div style="font-size: 11px; color: #8298AD; letter-spacing: 1px;">STUDY PERIOD</div>
    <div style="font-size: 15px; font-weight: 700; color: #E8EDF3; margin-bottom: 10px;">1991 — 2020</div>
    <div style="font-size: 11px; color: #8298AD; letter-spacing: 1px;">STUDY AREA</div>
    <div style="font-size: 15px; font-weight: 700; color: #E8EDF3;">East Java (38 Kab/Kota)</div>
    """, unsafe_allow_html=True)

    st.write("")
    if st.button("✦  Kembali ke Cover", use_container_width=True, key="back_to_cover"):
        st.session_state.show_cover = True
        st.session_state.enso_ship_pending = True
        st.session_state.enso_transition_pending = True
        st.rerun()

    st.caption("Tropical Climatology · Kelompok 8")

render_page_ambience(menu)
render_enso_ship()

# =========================================================
# OVERVIEW
# =========================================================

if menu == "Overview":
    st.title("East Java Drought Research")
    st.caption(
        "Comparative analysis of meteorological drought "
        "during Conventional El Niño and El Niño Modoki"
    )

    st.markdown("---")

    # Research information
    st.markdown("### Research Overview")

    st.write(
        """
        Penelitian ini menganalisis perbedaan karakteristik bahaya
        kekeringan meteorologis di Jawa Timur selama kejadian
        El Niño Konvensional dan El Niño Modoki pada periode 1991–2020.

        Analisis mencakup distribusi spasial tingkat bahaya kekeringan,
        perbandingan komposit SPI-3 dan CDD, serta hubungan parsial
        indeks ENSO terhadap indikator kekeringan dengan mempertimbangkan
        pengaruh DMI.
        """
    )

    st.markdown("---")

    
    # =====================================================
    # RESEARCH OUTPUT EXPLORER
    # =====================================================

    st.markdown("### Research Output Explorer")
    st.caption(
        "Explore spatial and statistical results of meteorological drought analysis."
    )

    selected_analysis = st.selectbox(
        "Select analysis",
        [
            "Drought Hazard",
            "Climate Composite",
            "Partial Correlation"
        ],
        key="overview_analysis"
    )

    # Informasi setiap analisis
    analysis_info = {
        "Drought Hazard": {
            "file": "fig_bahaya.png",
            "description": (
                "Spatial distribution of drought hazard across "
                "districts and cities in East Java."
            )
        },
        "Climate Composite": {
            "file": "fig_komposit.png",
            "description": (
                "Comparison of SPI-3 and consecutive dry days "
                "during different ENSO conditions and seasons."
            )
        },
        "Partial Correlation": {
            "file": "fig_korelasi_parsial.png",
            "description": (
                "Partial relationship between ENSO indices "
                "and drought indicators while controlling for DMI."
            )
        }
    }

    selected_info = analysis_info[selected_analysis]

    st.markdown(
        f"#### {selected_analysis}"
    )

    st.write(selected_info["description"])

    # Visualisasi satu per satu
    show_output_image(
        selected_info["file"]
    )

    st.markdown("---")

    # =====================================================
    # RESEARCH MODULES
    # =====================================================

    st.markdown("### Research Modules")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown("**01 — Drought Hazard**")
        st.caption(
            "Spatial assessment of drought hazard conditions."
        )

    with col2:
        st.markdown("**02 — Climate Composite**")
        st.caption(
            "ENSO-based composite analysis of SPI and CDD."
        )

    with col3:
        st.markdown("**03 — Partial Correlation**")
        st.caption(
            "Statistical relationships between climate indices and drought."
        )

# =========================
# DROUGHT HAZARD
# =========================
elif menu == "Drought Hazard":

    st.markdown("""
    <div class="hero">
        <div class="hero-label">SPATIAL HAZARD ASSESSMENT · 1991—2020</div>
        <div class="hero-title">Meteorological Drought Hazard</div>
        <div class="hero-subtitle">
            Spatial distribution and regional characteristics of drought hazard
            across East Java during Conventional El Niño and El Niño Modoki.
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.info(
        "Peta menampilkan kelas bahaya relatif per kabupaten/kota. Skor dibentuk "
        "dari frekuensi SPI-3 ≤ -1, keparahan berbasis rerata SPI-3, dan anomali "
        "CDD terhadap tahun netral. Warna kelas tidak dapat dibaca sebagai "
        "probabilitas kejadian kekeringan. SPI mengukur anomali presipitasi "
        "(WMO, 2012; McKee et al., 1993), sedangkan CDD merupakan indeks "
        "ekstrem durasi hari kering berturut-turut (Zhang et al., 2011)."
    )

    # =====================================================
    # DATA
    # =====================================================
    hazard_path = "bahaya_kabkota.csv"

    if not os.path.exists(hazard_path):
        st.error(f"Data tidak ditemukan: {hazard_path}")

    else:

        hazard_df = pd.read_csv(hazard_path)

        # =================================================
        # FILTER
        # =================================================
        with st.container(border=True):
            st.caption("FILTER PARAMETER")
            col1, col2 = st.columns(2)

            with col1:
                selected_type = st.selectbox(
                    "ENSO Event",
                    ["Modoki", "Konvensional"],
                    key="hazard_type"
                )

            with col2:
                selected_season = st.selectbox(
                    "Season",
                    ["Annual Seasonal Average", "JJA", "SON"],
                    key="hazard_season"
                )
        st.write("")

        # =================================================
        # SELECT SCORE
        # =================================================
        score_mapping = {
            "Annual Seasonal Average": "skor_akhir",
            "JJA": "skor_JJA",
            "SON": "skor_SON"
        }

        score_column = score_mapping[selected_season]

        # =================================================
        # JOIN SHAPEFILE
        # =================================================
        map_df = hazard_df[
            hazard_df["tipe"] == selected_type
        ].copy()

        map_df["key"] = map_df["kab_kota"].apply(
            normalize_region
        )

        boundary = jatim.copy()

        boundary["key"] = boundary["NAME_2"].apply(
            normalize_region
        )

        merged_hazard = boundary.merge(
            map_df,
            on="key",
            how="left"
        )

        # =================================================
        # MAP
        # =================================================
        if selected_season == "Annual Seasonal Average":

            fig_hazard = px.choropleth(
                merged_hazard,
                geojson=merged_hazard.__geo_interface__,
                locations=merged_hazard["GID_2"],
                featureidkey="properties.GID_2",
                color="kelas",
                hover_name="NAME_2",

                hover_data={
                    "tipe": True,
                    "kelas": True,
                    "skor_akhir": ":.3f",
                    "skor_JJA": ":.3f",
                    "skor_SON": ":.3f",
                    "frekuensi_JJA": ":.2f",
                    "frekuensi_SON": ":.2f",
                    "SPI_rerata_JJA": ":.2f",
                    "SPI_rerata_SON": ":.2f",
                    "anomali_CDD_JJA": ":.2f",
                    "anomali_CDD_SON": ":.2f",
                    "GID_2": False,
                    "key": False
                },

                color_discrete_map={
                    "Rendah": "#E5F2E9",
                    "Sedang": "#F4C95D",
                    "Tinggi": "#D1493F"
                },

                category_orders={
                    "kelas": ["Rendah", "Sedang", "Tinggi"]
                }
            )

        else:

            fig_hazard = px.choropleth(
                merged_hazard,
                geojson=merged_hazard.__geo_interface__,
                locations=merged_hazard["GID_2"],
                featureidkey="properties.GID_2",
                color=score_column,
                hover_name="NAME_2",

                hover_data={
                    "tipe": True,
                    "kelas": True,
                    "skor_akhir": ":.3f",
                    "skor_JJA": ":.3f",
                    "skor_SON": ":.3f",
                    "frekuensi_JJA": ":.2f",
                    "frekuensi_SON": ":.2f",
                    "SPI_rerata_JJA": ":.2f",
                    "SPI_rerata_SON": ":.2f",
                    "anomali_CDD_JJA": ":.2f",
                    "anomali_CDD_SON": ":.2f",
                    "GID_2": False,
                    "key": False
                },

                color_continuous_scale=[
                    "#F5C77E",
                    "#E84908",
                    "#800000"
                ]
            )

            fig_hazard.update_coloraxes(
                colorbar_title="Hazard Score"
            )

        # =================================================
        # MAP LAYOUT (DI DALAM CARD INTERAKTIF)
        # =================================================
        fig_hazard.update_geos(
            fitbounds="locations",
            visible=False,
            bgcolor="rgba(0,0,0,0)"
        )

        fig_hazard.update_layout(
            height=650,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#E8EDF3"),
            margin=dict(l=0, r=0, t=45, b=0),
            title=dict(
                text=f"{selected_type} · {selected_season}",
                x=0.02,
                font=dict(size=18)
            ),
            legend=dict(
                title="Hazard Class",
                bgcolor="rgba(11, 23, 38, 0.75)",
                bordercolor="#2D4663",
                borderwidth=1
            )
        )

        with st.container(border=True):
            st.markdown('<div class="map-card-marker"></div>', unsafe_allow_html=True)

            head_l, head_r = st.columns([4, 1])
            with head_l:
                st.caption("INTERACTIVE CHOROPLETH MAP · SCROLL TO ZOOM · HOVER FOR DETAILS")
            with head_r:
                with st.popover("💡 Info Peta", use_container_width=True):
                    st.markdown(f"**Mode:** {selected_type} — *{selected_season}*")
                    st.caption(
                        "Arahkan kursor ke tiap kabupaten/kota untuk melihat skor, kelas bahaya, "
                        "frekuensi, SPI rerata, dan anomali CDD."
                    )

            st.plotly_chart(
                fig_hazard,
                use_container_width=True,
                config={
                    "scrollZoom": True,
                    "displayModeBar": True
                }
            )

        if selected_season == "Annual Seasonal Average":
            if selected_type == "Modoki":
                hazard_interpretation = (
                    "Berdasarkan hasil penelitian, tingkat bahaya kekeringan "
                    "meteorologis saat El Niño Modoki di Jawa Timur didominasi "
                    "kategori rendah. Kategori sedang muncul pada sejumlah "
                    "kabupaten/kota, terutama di bagian utara dan tengah, "
                    "sedangkan kategori tinggi hanya ditemukan pada wilayah "
                    "terbatas. Pola ini menunjukkan bahwa bahaya kekeringan "
                    "saat Modoki tidak tersebar merata dan masih memperlihatkan "
                    "perbedaan antarwilayah."
                )
            else:
                hazard_interpretation = (
                    "Hasil penelitian menunjukkan bahwa tingkat bahaya "
                    "kekeringan meteorologis saat El Niño konvensional relatif "
                    "lebih tinggi dan tersebar lebih luas dibandingkan saat "
                    "Modoki. Kategori tinggi banyak dijumpai di bagian utara "
                    "hingga tengah Jawa Timur, kategori sedang lebih banyak "
                    "terdapat di bagian selatan, dan kategori rendah hanya "
                    "muncul pada sebagian kecil wilayah barat daya. Temuan ini "
                    "menggambarkan bahwa dampak El Niño konvensional dalam "
                    "analisis ini cenderung menghasilkan bahaya kekeringan "
                    "yang lebih luas."
                )
        else:
            season_label = "JJA" if selected_season == "JJA" else "SON"
            hazard_interpretation = (
                f"Pada periode {season_label}, peta menampilkan variasi skor "
                f"bahaya secara kontinu untuk kejadian El Niño {selected_type}. "
                "Nilai skor yang lebih tinggi menunjukkan kombinasi indikator "
                "kekeringan yang relatif lebih besar pada wilayah tersebut. "
                "Perlu diperhatikan bahwa kelas rendah, sedang, dan tinggi "
                "pada laporan ditetapkan dari skor gabungan tahunan, sehingga "
                "peta musiman ini dibaca sebagai perbandingan nilai skor, "
                "bukan sebagai kelas bahaya musiman tersendiri."
            )
        show_interpretation(hazard_interpretation)

        # =================================================
        # REGIONAL RANKING
        # =================================================
        st.write("")
        with st.container(border=True):
            st.markdown("### Regional Hazard Ranking")

            ranking = map_df.sort_values(
                score_column,
                ascending=False
            ).reset_index(drop=True)

            ranking.index = ranking.index + 1

            ranking_display = ranking[
                [
                    "kab_kota",
                    "kelas",
                    "skor_akhir",
                    "skor_JJA",
                    "skor_SON",
                    "frekuensi_JJA",
                    "frekuensi_SON"
                ]
            ].copy()

            ranking_display.columns = [
                "Kabupaten/Kota",
                "Hazard Class",
                "Overall Score",
                "JJA Score",
                "SON Score",
                "JJA Frequency",
                "SON Frequency"
            ]

            st.dataframe(
                ranking_display.round(3),
                use_container_width=True,
                hide_index=True
            )

elif menu == "Hazard Comparison":

    st.markdown("""
    <div class="hero">
        <div class="hero-label">COMPARATIVE HAZARD · 1991—2020</div>
        <div class="hero-title">Hazard Comparison</div>
        <div class="hero-subtitle">
            Comparative analysis of meteorological drought hazard between El Niño Modoki and Conventional El Niño.
        </div>
    </div>
    """, unsafe_allow_html=True)

    hazard_file = "bahaya_kabkota.csv"

    if not os.path.exists(hazard_file):
        st.error("File bahaya_kabkota.csv tidak ditemukan.")
    else:
        hazard_df = pd.read_csv(hazard_file)

        # Season selector
        with st.container(border=True):
            st.caption("PERIODE ANALISIS")
            selected_season = st.selectbox(
                "Select Analysis Period",
                ["Annual Seasonal Average", "JJA", "SON"],
                key="comparison_season"
            )

        st.write("")

        score_mapping = {
            "Annual Seasonal Average": "skor_akhir",
            "JJA": "skor_JJA",
            "SON": "skor_SON"
        }

        score_col = score_mapping[selected_season]

        # Regional key
        jatim_comparison = jatim.copy()
        jatim_comparison["region_key"] = jatim_comparison["NAME_2"].apply(normalize_region)

        hazard_df["region_key"] = hazard_df["kab_kota"].apply(normalize_region)

        colors_hazard = {
            "Low": "#E5F2E9",
            "Moderate": "#F4C95D",
            "High": "#D1493F"
        }

        def create_comparison_map(enso_type, score_col, selected_season):

            df_type = hazard_df[
                hazard_df["tipe"].astype(str).str.lower() == enso_type.lower()
            ].copy()

            merged = jatim_comparison.merge(
                df_type,
                on="region_key",
                how="left"
            )

            if selected_season == "Annual Seasonal Average":

                fig = px.choropleth(
                    merged,
                    geojson=merged.geometry.__geo_interface__,
                    locations=merged.index,
                    color="kelas",
                    color_discrete_map=colors_hazard,
                    category_orders={
                        "kelas": ["Low", "Moderate", "High"]
                    },
                    hover_name="NAME_2",
                    hover_data={
                        "kelas": True,
                        "skor_akhir": ":.3f",
                        "skor_JJA": ":.3f",
                        "skor_SON": ":.3f",
                        "NAME_2": False
                    }
                )

            else:

                fig = px.choropleth(
                    merged,
                    geojson=merged.geometry.__geo_interface__,
                    locations=merged.index,
                    color=score_col,
                    color_continuous_scale=[
                        "#E5F2E9",
                        "#F4C95D",
                        "#D1493F"
                    ],
                    range_color=(
                        comparison_min,
                        comparison_max
                    ),
                    hover_name="NAME_2",
                    hover_data={
                        "kelas": True,
                        "skor_akhir": ":.3f",
                        "skor_JJA": ":.3f",
                        "skor_SON": ":.3f",
                        "NAME_2": False
                    }
                )

            fig.update_geos(
                fitbounds="locations",
                visible=False,
                bgcolor="rgba(0,0,0,0)"
            )

            fig.update_layout(
                height=520,
                margin=dict(l=0, r=0, t=15, b=0),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font=dict(color="#E8EDF3"),
                legend=dict(
                    title=dict(text="Hazard Class"),
                    bgcolor="rgba(23,40,59,0.75)",
                    bordercolor="#293F56",
                    borderwidth=1,
                    font=dict(color="#E8EDF3")
                ),
                coloraxis_colorbar=dict(
                    title=dict(
                        text="Hazard Score",
                        font=dict(color="#E8EDF3")
                    ),
                    tickfont=dict(color="#E8EDF3")
                )
            )

            return fig, merged

        # Shared scale for JJA / SON comparison
        if selected_season != "Annual Seasonal Average":

            score_values = pd.to_numeric(
                hazard_df[score_col],
                errors="coerce"
            ).dropna()

            comparison_min = float(score_values.min())
            comparison_max = float(score_values.max())

        else:
            comparison_min = 0
            comparison_max = 1

        # Two maps
        col1, col2 = st.columns(2)

        with col1:
            with st.container(border=True):
                st.markdown('<div class="map-card-marker"></div>', unsafe_allow_html=True)
                c1_top_l, c1_top_r = st.columns([3, 1])
                with c1_top_l:
                    st.subheader("El Niño Modoki")
                with c1_top_r:
                    with st.popover("📌 Info", use_container_width=True):
                        st.caption("Peta bahaya kekeringan pada kejadian El Niño Modoki.")

                fig_modoki, data_modoki = create_comparison_map(
                    "Modoki",
                    score_col,
                    selected_season
                )

                st.plotly_chart(
                    fig_modoki,
                    use_container_width=True,
                    key="comparison_modoki"
                )

        with col2:
            with st.container(border=True):
                st.markdown('<div class="map-card-marker"></div>', unsafe_allow_html=True)
                c2_top_l, c2_top_r = st.columns([3, 1])
                with c2_top_l:
                    st.subheader("El Niño Konvensional")
                with c2_top_r:
                    with st.popover("📌 Info", use_container_width=True):
                        st.caption("Peta bahaya kekeringan pada kejadian El Niño Konvensional.")

                fig_conventional, data_conventional = create_comparison_map(
                    "Konvensional",
                    score_col,
                    selected_season
                )

                st.plotly_chart(
                    fig_conventional,
                    use_container_width=True,
                    key="comparison_conventional"
                )

        # Summary metrics
        score_modoki = pd.to_numeric(
            data_modoki[score_col],
            errors="coerce"
        )

        score_conventional = pd.to_numeric(
            data_conventional[score_col],
            errors="coerce"
        )

        mean_modoki = score_modoki.mean()
        mean_conventional = score_conventional.mean()

        if selected_season == "Annual Seasonal Average":
            comparison_text = (
                "Pada hasil penelitian, peta El Niño konvensional "
                "memperlihatkan tingkat bahaya yang cenderung lebih tinggi "
                "dan lebih luas daripada El Niño Modoki. Bahaya saat Modoki "
                "lebih banyak berada pada kategori rendah, sedangkan saat "
                "El Niño konvensional kategori tinggi meluas terutama di "
                "wilayah utara hingga tengah Jawa Timur. Perbedaan ini "
                "menunjukkan bahwa respons kekeringan tidak hanya bergantung "
                "pada keberadaan El Niño, tetapi juga pada tipe kejadian dan "
                "karakteristik wilayah."
            )
        elif selected_season == "JJA":
            comparison_text = (
                "Pada musim JJA, hasil komposit penelitian menunjukkan bahwa "
                "kedua tipe El Niño berkaitan dengan kondisi lebih kering "
                "dibandingkan tahun netral. Namun, indikator SPI-3 "
                "memperlihatkan Modoki cenderung lebih kering daripada "
                "konvensional, sementara CDD menunjukkan peningkatan durasi "
                "hari kering pada kedua tipe dan relatif lebih menonjol saat "
                "Modoki di sebagian besar wilayah. Dengan demikian, "
                "perbandingan perlu mempertimbangkan indikator yang digunakan."
            )
        else:
            comparison_text = (
                "Pada musim SON, hasil penelitian menunjukkan bahwa El Niño "
                "konvensional cenderung menghasilkan kondisi SPI-3 yang lebih "
                "kering dan peningkatan CDD yang lebih luas, terutama di "
                "wilayah utara dan barat Jawa Timur. Modoki tetap menunjukkan "
                "peningkatan CDD di beberapa wilayah selatan dan timur. "
                "Perbedaan spasial ini menegaskan bahwa respons kekeringan "
                "kedua tipe El Niño berubah menurut musim dan lokasi."
            )
        show_interpretation(comparison_text, "Interpretasi Perbandingan")
        difference = mean_modoki - mean_conventional

        st.divider()
        st.subheader("Comparative Summary")

        m1, m2, m3 = st.columns(3)

        m1.metric(
            "Mean Hazard Score — Modoki",
            f"{mean_modoki:.3f}"
        )

        m2.metric(
            "Mean Hazard Score — Conventional",
            f"{mean_conventional:.3f}"
        )

        m3.metric(
            "Mean Score Difference (M − C)",
            f"{difference:+.3f}"
        )

        # Comparison table
        comparison_table = pd.DataFrame({
            "Kabupaten/Kota": data_modoki["NAME_2"],
            "Modoki": score_modoki.values,
            "Konvensional": score_conventional.values
        })

        comparison_table["Difference (M − C)"] = (
            comparison_table["Modoki"] -
            comparison_table["Konvensional"]
        )

        comparison_table = comparison_table.sort_values(
            "Difference (M − C)",
            ascending=False
        )

        st.subheader("Regional Score Comparison")

        st.dataframe(
            comparison_table,
            width="stretch",
            hide_index=True
        )


elif menu == "Climate Composite":
    from config import ALPHA_LOCAL
    st.markdown("""
    <div class="hero">
        <div class="hero-label">CLIMATE COMPOSITE · 1991—2020</div>
        <div class="hero-title">Climate Composite Explorer</div>
        <div class="hero-subtitle">
            Spatial anomalies of drought indicators during ENSO events
            and their statistical significance.
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.info(
        "Komposit menunjukkan selisih rerata indikator pada kelompok tahun "
        "kejadian terhadap kelompok pembanding. Untuk SPI-3, nilai negatif "
        "mengarah pada kondisi lebih kering; untuk CDD, nilai positif berarti "
        "hari kering berturut-turut lebih panjang. Pada kontras Modoki − "
        "Konvensional, tanda positif/negatif harus dibaca sesuai satuan masing-"
        "masing indikator. Titik signifikansi menunjukkan hasil uji permutasi "
        "lokal dan/atau koreksi FDR; tidak semua area berwarna otomatis "
        "signifikan (Benjamini & Hochberg, 1995; Wilks, 2016)."
    )

    nc_file = "komposit_selisih.nc"
    csv_file = "ringkasan_signifikansi.csv"

    if not os.path.exists(nc_file):
        st.error("File komposit_selisih.nc tidak ditemukan.")

    elif not os.path.exists(csv_file):
        st.error("File ringkasan_signifikansi.csv tidak ditemukan.")

    else:

        # =========================
        # SELECTORS
        # =========================

        c1, c2, c3 = st.columns(3)

        with c1:
            variable_selected = st.selectbox(
                "Drought Indicator",
                ["SPI", "CDD"],
                key="composite_variable"
            )

        with c2:
            season_selected = st.selectbox(
                "Season",
                ["JJA", "SON"],
                key="composite_season"
            )

        with c3:
            contrast_selected = st.selectbox(
                "Climate Comparison",
                [
                    "Modoki − Netral",
                    "Konvensional − Netral",
                    "Modoki − Konvensional"
                ],
                key="composite_contrast"
            )

        contrast_mapping = {
            "Modoki − Netral": "MN",
            "Konvensional − Netral": "KN",
            "Modoki − Konvensional": "MK"
        }

        contrast_code = contrast_mapping[contrast_selected]

        variable_name = (
            f"{variable_selected}_{season_selected}_"
            f"{contrast_code}_selisih"
        )

        # =========================
        # LOAD NETCDF & CSV
        # =========================

        ds_composite = xr.open_dataset(nc_file)
        summary_composite = pd.read_csv(csv_file)

        try:

            if variable_name not in ds_composite:
                st.error(
                    f"Variabel {variable_name} tidak ditemukan "
                    "di NetCDF."
                )

            else:

                diff = ds_composite[variable_name]

                p_data = ds_composite[
                    f"{variable_selected}_{season_selected}_"
                    f"{contrast_code}_p"
                ]

                fdr_data = ds_composite[
                    f"{variable_selected}_{season_selected}_"
                    f"{contrast_code}_lolosFDR"
                ]

                lon = ds_composite["lon"].values
                lat = ds_composite["lat"].values

                z = diff.values
                p_values = p_data.values
                fdr_mask = fdr_data.values.astype(bool)

                # =========================
                # SIGNIFICANCE SELECTOR
                # =========================

                significance_selected = st.radio(
                    "Significance Overlay",
                    [
                        "None",
                        "Local p-value ≤ 0.05",
                        "FDR Significant"
                    ],
                    horizontal=True,
                    key="composite_significance"
                )

                # =========================
                # COLOR SCALE
                # =========================

                if contrast_code in ["MN", "KN"]:

                    if variable_selected == "SPI":
                        color_scale = "YlOrRd_r"
                        zmin, zmax = -1.5, 0

                    else:
                        color_scale = "YlOrRd"
                        zmin, zmax = 0, 20

                else:

                    if variable_selected == "SPI":
                        color_scale = "YlOrRd_r"
                        zmin, zmax = -1, 1

                    else:
                        color_scale = "YlOrRd"
                        zmin, zmax = -20, 20

                # =========================
                # MAP
                # =========================

                fig = go.Figure()

                fig.add_trace(
                    go.Heatmap(
                        x=lon,
                        y=lat,
                        z=z,
                        colorscale=color_scale,
                        zmin=zmin,
                        zmax=zmax,
                        colorbar=dict(
                            title=dict(
                                text=(
                                    "SPI-3 Difference"
                                    if variable_selected == "SPI"
                                    else "CDD Difference (days)"
                                ),
                                font=dict(color="#E8EDF3")
                            ),
                            tickfont=dict(color="#E8EDF3")
                        ),
                        hovertemplate=(
                            "Longitude: %{x:.2f}<br>"
                            "Latitude: %{y:.2f}<br>"
                            "Difference: %{z:.3f}"
                            "<extra></extra>"
                        )
                    )
                )

                # =========================
                # SIGNIFICANCE POINTS
                # =========================

                if significance_selected == "Local p-value ≤ 0.05":

                    sig_mask = (
                        (p_values <= ALPHA_LOCAL)
                        & np.isfinite(z)
                    )

                    yy, xx = np.where(sig_mask)

                    fig.add_trace(
                        go.Scatter(
                            x=lon[xx],
                            y=lat[yy],
                            mode="markers",
                            marker=dict(
                                size=3,
                                color="#737373"
                            ),
                            name="Local Significance",
                            hoverinfo="skip"
                        )
                    )

                elif significance_selected == "FDR Significant":

                    sig_mask = (
                        fdr_mask
                        & np.isfinite(z)
                    )

                    yy, xx = np.where(sig_mask)

                    fig.add_trace(
                        go.Scatter(
                            x=lon[xx],
                            y=lat[yy],
                            mode="markers",
                            marker=dict(
                                size=4,
                                color="black"
                            ),
                            name="FDR Significant",
                            hoverinfo="skip"
                        )
                    )

                # =========================
                # DISTRICT BOUNDARIES
                # =========================

                for geom in jatim.geometry:

                    if geom is None:
                        continue

                    boundaries = (
                        [geom]
                        if geom.geom_type == "Polygon"
                        else list(geom.geoms)
                        if geom.geom_type == "MultiPolygon"
                        else []
                    )

                    for polygon in boundaries:

                        coords = list(polygon.exterior.coords)

                        fig.add_trace(
                            go.Scatter(
                                x=[p[0] for p in coords],
                                y=[p[1] for p in coords],
                                mode="lines",
                                line=dict(
                                    color="#E8EDF3",
                                    width=0.6
                                ),
                                hoverinfo="skip",
                                showlegend=False
                            )
                        )

                        for interior in polygon.interiors:

                            coords = list(interior.coords)

                            fig.add_trace(
                                go.Scatter(
                                    x=[p[0] for p in coords],
                                    y=[p[1] for p in coords],
                                    mode="lines",
                                    line=dict(
                                        color="#E8EDF3",
                                        width=0.4
                                    ),
                                    hoverinfo="skip",
                                    showlegend=False
                                )
                            )

                # =========================
                # LAYOUT
                # =========================

                fig.update_layout(
                    height=650,
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    font=dict(color="#E8EDF3"),
                    margin=dict(l=10, r=10, t=40, b=10),
                    title=dict(
                        text=(
                            f"{variable_selected} · "
                            f"{season_selected} · "
                            f"{contrast_selected}"
                        ),
                        x=0.02,
                        font=dict(size=17)
                    ),
                    xaxis=dict(
                        title="Longitude",
                        gridcolor="#293F56",
                        zeroline=False
                    ),
                    yaxis=dict(
                        title="Latitude",
                        gridcolor="#293F56",
                        zeroline=False,
                        scaleanchor="x",
                        scaleratio=1
                    )
                )

                with st.container(border=True):
                    st.markdown('<div class="map-card-marker"></div>', unsafe_allow_html=True)
                    top_l, top_r = st.columns([4, 1])
                    with top_l:
                        st.caption("COMPOSITE ANOMALY MAP · SIGNIFICANCE OVERLAY READY")
                    with top_r:
                        with st.popover("💡 Info", use_container_width=True):
                            st.markdown(f"**Indikator:** `{variable_selected}` ({season_selected})")
                            st.markdown(f"**Kontras:** {contrast_selected}")
                            st.caption(f"Overlay aktif: **{significance_selected}**.")

                    st.plotly_chart(
                        fig,
                        use_container_width=True,
                        config={
                            "scrollZoom": True,
                            "displayModeBar": True
                        }
                    )

                if variable_selected == "SPI":
                    if contrast_selected == "Modoki − Netral" and season_selected == "JJA":
                        composite_text = (
                            "Pada musim JJA, SPI-3 saat El Niño Modoki lebih "
                            "rendah dibandingkan tahun netral di sebagian "
                            "besar Jawa Timur. Kondisi lebih kering tampak "
                            "terutama di wilayah tengah, utara, dan timur, "
                            "sedangkan bagian barat daya menunjukkan anomali "
                            "yang relatif lebih lemah."
                        )
                    elif contrast_selected == "Konvensional − Netral" and season_selected == "JJA":
                        composite_text = (
                            "Pada musim JJA, SPI-3 saat El Niño konvensional "
                            "juga lebih rendah dibandingkan tahun netral dan "
                            "polanya relatif lebih merata di Jawa Timur. "
                            "Dominasi nilai negatif menunjukkan kondisi "
                            "curah hujan yang lebih kering pada sebagian "
                            "besar wilayah kajian."
                        )
                    elif contrast_selected == "Modoki − Konvensional" and season_selected == "JJA":
                        composite_text = (
                            "Peta selisih SPI-3 pada musim JJA menunjukkan "
                            "bahwa kondisi El Niño Modoki cenderung lebih "
                            "kering dibandingkan El Niño konvensional, "
                            "meskipun besar perbedaannya bervariasi secara "
                            "spasial di Jawa Timur."
                        )
                    elif contrast_selected == "Modoki − Netral":
                        composite_text = (
                            "Pada musim SON, SPI-3 saat El Niño Modoki "
                            "menunjukkan kondisi lebih kering dibandingkan "
                            "tahun netral, terutama di sejumlah wilayah "
                            "tengah dan timur Jawa Timur."
                        )
                    elif contrast_selected == "Konvensional − Netral":
                        composite_text = (
                            "Pada musim SON, kondisi SPI-3 saat El Niño "
                            "konvensional lebih kering dan relatif lebih kuat "
                            "serta merata dibandingkan tahun netral. Hasil ini "
                            "menunjukkan pengaruh konvensional yang lebih "
                            "menonjol pada akhir musim kemarau."
                        )
                    else:
                        composite_text = (
                            "Pada musim SON, perbandingan kedua tipe El Niño "
                            "menunjukkan bahwa kondisi saat El Niño "
                            "konvensional cenderung lebih kering daripada "
                            "Modoki. Dengan demikian, tipe El Niño yang "
                            "relatif lebih berpengaruh terhadap defisit hujan "
                            "berubah menurut musim."
                        )
                else:
                    if season_selected == "JJA" and contrast_selected == "Modoki − Konvensional":
                        composite_text = (
                            "Pada musim JJA, kedua tipe El Niño meningkatkan "
                            "CDD dibandingkan tahun netral. Peningkatan saat "
                            "Modoki tersebar cukup luas, terutama di wilayah "
                            "tengah dan utara, dan peta selisih menunjukkan "
                            "durasi hari kering berturut-turut cenderung lebih "
                            "panjang saat Modoki dibandingkan konvensional."
                        )
                    elif season_selected == "JJA":
                        event_name = "Modoki" if contrast_selected == "Modoki − Netral" else "konvensional"
                        area_name = "tengah dan utara" if event_name == "Modoki" else "barat dan tengah"
                        composite_text = (
                            f"Pada musim JJA, kejadian El Niño {event_name} "
                            "meningkatkan CDD dibandingkan tahun netral. "
                            f"Peningkatan tersebut tampak terutama di wilayah {area_name} "
                            "Jawa Timur, yang menunjukkan bertambahnya durasi "
                            "hari kering berturut-turut."
                        )
                    elif contrast_selected == "Modoki − Konvensional":
                        composite_text = (
                            "Pada musim SON, perbedaan CDD menunjukkan "
                            "kontras spasial: El Niño konvensional lebih "
                            "meningkatkan CDD di wilayah utara dan barat, "
                            "sedangkan Modoki relatif lebih menonjol di "
                            "wilayah selatan dan timur Jawa Timur."
                        )
                    else:
                        event_name = "Modoki" if contrast_selected == "Modoki − Netral" else "konvensional"
                        area_name = "barat dan utara" if event_name == "Modoki" else "utara dan barat"
                        composite_text = (
                            f"Pada musim SON, El Niño {event_name} "
                            "meningkatkan CDD dibandingkan tahun netral. "
                            f"Peningkatan saat kejadian tersebut tampak di wilayah {area_name} "
                            "Jawa Timur, meskipun kekuatan anomali berbeda "
                            "antarwilayah."
                        )
                show_interpretation(composite_text)

                # =========================
                # SIGNIFICANCE SUMMARY
                # =========================

                selected_summary = summary_composite[
                    (summary_composite["variabel"] == variable_selected)
                    & (summary_composite["musim"] == season_selected)
                    & (summary_composite["kontras"] == contrast_selected)
                ]

                st.divider()
                st.subheader("Statistical Summary")

                if not selected_summary.empty:

                    row = selected_summary.iloc[0]

                    m1, m2, m3 = st.columns(3)

                    m1.metric(
                        "Mean Difference",
                        f"{row['rata2_selisih']:.3f}"
                    )

                    m2.metric(
                        "Local Significant Grid",
                        f"{row['persen_sel_p_lokal']:.1f}%"
                    )

                    m3.metric(
                        "FDR Significant Grid",
                        f"{row['persen_sel_lolos_FDR']:.1f}%"
                    )

                st.caption(
                    "Local significance is based on permutation testing. "
                    "FDR significance represents grid cells passing "
                    "multiple-testing correction."
                )

        finally:
            ds_composite.close()


elif menu == "Regional Analysis":

    st.title("Regional Drought Analysis")
    st.caption("District-level drought characteristics across ENSO conditions.")

    hazard_file = "bahaya_kabkota.csv"

    if not os.path.exists(hazard_file):
        st.error("File bahaya_kabkota.csv tidak ditemukan.")

    else:

        df_regional = pd.read_csv(hazard_file)

        # =========================
        # SELECTORS
        # =========================

        col1, col2 = st.columns(2)

        with col1:
            selected_region = st.selectbox(
                "Kabupaten/Kota",
                sorted(df_regional["kab_kota"].dropna().unique()),
                key="regional_region"
            )

        with col2:
            selected_enso = st.selectbox(
                "ENSO Type",
                ["Modoki", "Konvensional"],
                key="regional_enso"
            )

        df_selected = df_regional[
            (df_regional["kab_kota"] == selected_region)
            & (df_regional["tipe"] == selected_enso)
        ].copy()

        if df_selected.empty:

            st.warning("Data wilayah tidak ditemukan.")

        else:

            row = df_selected.iloc[0]

            # =========================
            # METRICS
            # =========================

            st.subheader("Regional Hazard Profile")

            m1, m2, m3, m4 = st.columns(4)

            m1.metric(
                "Hazard Score",
                f"{row['skor_akhir']:.3f}"
            )

            m2.metric(
                "Hazard Class",
                str(row["kelas"])
            )

            m3.metric(
                "Mean SPI-3",
                f"{row['SPI_rerata_JJA']:.3f}"
            )

            m4.metric(
                "CDD Anomaly",
                f"{row['anomali_CDD_JJA']:.2f} days"
            )

            # =========================
            # SEASONAL PROFILE
            # =========================

            st.divider()
            st.subheader("Seasonal Hazard Profile")

            seasonal_data = pd.DataFrame({
                "Season": ["JJA", "SON"],
                "Hazard Score": [
                    row["skor_JJA"],
                    row["skor_SON"]
                ]
            })

            fig_season = px.bar(
                seasonal_data,
                x="Season",
                y="Hazard Score",
                color="Season",
                color_discrete_map={
                    "JJA": "#F4A261",
                    "SON": "#4E79A7"
                },
                text_auto=".3f"
            )

            fig_season.update_layout(
                height=400,
                paper_bgcolor="#0B1726",
                plot_bgcolor="#17283B",
                font=dict(color="white"),
                showlegend=False,
                yaxis=dict(
                    title="Hazard Score",
                    gridcolor="#30465C"
                ),
                xaxis=dict(
                    title="Season"
                )
            )

            st.plotly_chart(
                fig_season,
                width="stretch"
            )

            # =========================
            # REGIONAL RANKING
            # =========================

            st.divider()
            st.subheader("Regional Hazard Ranking")

            ranking = df_regional[
                df_regional["tipe"] == selected_enso
            ].copy()

            ranking = ranking.sort_values(
                "skor_akhir",
                ascending=False
            ).reset_index(drop=True)

            ranking["Rank"] = ranking.index + 1

            ranking["Selected"] = (
                ranking["kab_kota"] == selected_region
            )

            ranking["skor_akhir"] = ranking["skor_akhir"].round(3)

            ranking_display = ranking[
                [
                    "Rank",
                    "kab_kota",
                    "skor_akhir",
                    "kelas",
                    "Selected"
                ]
            ]

            st.dataframe(
                ranking_display,
                width="stretch",
                hide_index=True
            )

            # =========================
            # REGIONAL INTERPRETATION
            # =========================

            st.divider()
            st.subheader("Regional Interpretation")

            rank_selected = int(
                ranking.loc[
                    ranking["kab_kota"] == selected_region,
                    "Rank"
            ].iloc[0])

            total_region = len(ranking)

            st.markdown(
                f"""
                **{selected_region}** berada pada peringkat **{rank_selected}**
                dari **{total_region} kabupaten/kota** berdasarkan skor bahaya
                kekeringan pada kondisi El Niño **{selected_enso}**.

                Kelas bahaya wilayah ini adalah **{row['kelas']}**,
                dengan skor akhir **{row['skor_akhir']:.3f}**.
                """
            )


elif menu == "Spatial Characteristics":

    st.title("Spatial Characteristics")
    st.caption("Spatial distribution and regional concentration of meteorological drought hazard.")

    hazard_file = "bahaya_kabkota.csv"

    if not os.path.exists(hazard_file):
        st.error("File bahaya_kabkota.csv tidak ditemukan.")

    else:

        spatial_df = pd.read_csv(hazard_file)

        # =========================
        # SELECTORS
        # =========================

        col1, col2 = st.columns(2)

        with col1:
            selected_enso_spatial = st.selectbox(
                "ENSO Type",
                ["Modoki", "Konvensional"],
                key="spatial_enso"
            )

        with col2:
            selected_period_spatial = st.selectbox(
                "Analysis Period",
                ["Annual Seasonal Average", "JJA", "SON"],
                key="spatial_period"
            )

        score_mapping_spatial = {
            "Annual Seasonal Average": "skor_akhir",
            "JJA": "skor_JJA",
            "SON": "skor_SON"
        }

        selected_score_spatial = score_mapping_spatial[
            selected_period_spatial
        ]

        # =========================
        # FILTER DATA
        # =========================

        filtered_spatial = spatial_df[
            spatial_df["tipe"] == selected_enso_spatial
        ].copy()

        filtered_spatial[selected_score_spatial] = pd.to_numeric(
            filtered_spatial[selected_score_spatial],
            errors="coerce"
        )

        filtered_spatial = filtered_spatial.dropna(
            subset=[selected_score_spatial]
        )

        filtered_spatial = filtered_spatial.sort_values(
            selected_score_spatial,
            ascending=False
        )

        # =========================
        # SUMMARY METRICS
        # =========================

        mean_score = filtered_spatial[selected_score_spatial].mean()
        max_score = filtered_spatial[selected_score_spatial].max()
        min_score = filtered_spatial[selected_score_spatial].min()

        highest_region = filtered_spatial.iloc[0]["kab_kota"]
        lowest_region = filtered_spatial.iloc[-1]["kab_kota"]

        st.subheader("Spatial Summary")

        m1, m2, m3 = st.columns(3)

        m1.metric(
            "Mean Hazard Score",
            f"{mean_score:.3f}"
        )

        m2.metric(
            "Highest Score",
            f"{max_score:.3f}",
            highest_region
        )

        m3.metric(
            "Lowest Score",
            f"{min_score:.3f}",
            lowest_region
        )

        # =========================
        # SCORE DISTRIBUTION
        # =========================

        st.divider()
        st.subheader("Hazard Score Distribution")

        fig_dist = px.histogram(
            filtered_spatial,
            x=selected_score_spatial,
            nbins=10,
            color_discrete_sequence=["#F4A261"],
            labels={
                selected_score_spatial: "Hazard Score",
                "count": "Number of Regions"
            }
        )

        fig_dist.update_layout(
            height=380,
            paper_bgcolor="#0B1726",
            plot_bgcolor="#17283B",
            font=dict(color="white"),
            xaxis=dict(
                title="Hazard Score",
                gridcolor="#30465C"
            ),
            yaxis=dict(
                title="Number of Regions",
                gridcolor="#30465C"
            )
        )

        st.plotly_chart(
            fig_dist,
            width="stretch"
        )

        # =========================
        # SPATIAL DISTRIBUTION
        # =========================

        st.divider()
        st.subheader("Spatial Distribution of Hazard Scores")

        spatial_map = jatim.copy()

        spatial_map["region_key"] = spatial_map["NAME_2"].apply(
            normalize_region
        )

        filtered_spatial["region_key"] = filtered_spatial[
            "kab_kota"
        ].apply(normalize_region)

        spatial_map = spatial_map.merge(
            filtered_spatial,
            on="region_key",
            how="left"
        )

        # Representative point for each district/city
        spatial_map["representative_point"] = spatial_map.geometry.apply(
            lambda geom: geom.representative_point()
            if geom is not None else None
        )

        spatial_map["longitude"] = spatial_map[
            "representative_point"
        ].apply(
            lambda p: p.x if p is not None else np.nan
        )

        spatial_map["latitude"] = spatial_map[
            "representative_point"
        ].apply(
            lambda p: p.y if p is not None else np.nan
        )

        spatial_map = spatial_map.dropna(
            subset=[
                "longitude",
                "latitude",
                selected_score_spatial
            ]
        )

        fig_spatial = px.scatter(
            spatial_map,
            x="longitude",
            y="latitude",
            color=selected_score_spatial,
            size=selected_score_spatial,
            size_max=24,
            color_continuous_scale=[
                "#E5F2E9",
                "#F4C95D",
                "#D1493F"
            ],
            hover_name="NAME_2",
            hover_data={
                selected_score_spatial: ":.3f",
                "longitude": ":.3f",
                "latitude": ":.3f"
            }
        )

        # District boundary
        for geom in jatim.geometry:

            if geom is None:
                continue

            boundaries = (
                [geom]
                if geom.geom_type == "Polygon"
                else list(geom.geoms)
                if geom.geom_type == "MultiPolygon"
                else []
            )

            for polygon in boundaries:

                coords = list(polygon.exterior.coords)

                fig_spatial.add_trace(
                    go.Scatter(
                        x=[p[0] for p in coords],
                        y=[p[1] for p in coords],
                        mode="lines",
                        line=dict(
                            color="rgba(220,230,240,0.45)",
                            width=0.6
                        ),
                        hoverinfo="skip",
                        showlegend=False
                    )
                )

        fig_spatial.update_layout(
            height=600,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="white"),
            margin=dict(l=10, r=10, t=30, b=10),
            xaxis=dict(
                title="Longitude",
                gridcolor="#30465C"
            ),
            yaxis=dict(
                title="Latitude",
                gridcolor="#30465C",
                scaleanchor="x",
                scaleratio=1
            ),
            coloraxis_colorbar=dict(
                title=dict(
                    text="Hazard Score",
                    font=dict(color="white")
                ),
                tickfont=dict(color="white")
            )
        )

        with st.container(border=True):
            st.markdown('<div class="map-card-marker"></div>', unsafe_allow_html=True)
            sp_l, sp_r = st.columns([4, 1])
            with sp_l:
                st.caption("PROPORTIONAL POINT MAP · REPRESENTATIVE COORDINATES PER REGION")
            with sp_r:
                with st.popover("💡 Info", use_container_width=True):
                    st.markdown(f"**ENSO:** {selected_enso_spatial}")
                    st.markdown(f"**Periode:** {selected_period_spatial}")
                    st.caption("Ukuran & warna titik mewakili skor bahaya di titik representatif tiap wilayah.")

            st.plotly_chart(
                fig_spatial,
                use_container_width=True
            )

        # =========================
        # TOP 10 REGIONS
        # =========================

        st.divider()
        st.subheader("Top 10 Regions by Hazard Score")

        top10_spatial = filtered_spatial.head(10).copy()

        fig_top10 = px.bar(
            top10_spatial,
            x=selected_score_spatial,
            y="kab_kota",
            orientation="h",
            color=selected_score_spatial,
            color_continuous_scale=[
                "#E5F2E9",
                "#F4C95D",
                "#D1493F"
            ],
            text_auto=".3f"
        )

        fig_top10.update_layout(
            height=500,
            paper_bgcolor="#0B1726",
            plot_bgcolor="#17283B",
            font=dict(color="white"),
            yaxis=dict(
                title="",
                autorange="reversed"
            ),
            xaxis=dict(
                title="Hazard Score",
                gridcolor="#30465C"
            )
        )

        st.plotly_chart(
            fig_top10,
            width="stretch"
        )

        # =========================
        # COMPLETE RANKING
        # =========================

        st.divider()
        st.subheader("Complete Regional Distribution")

        ranking_spatial = filtered_spatial[
            [
                "kab_kota",
                selected_score_spatial,
                "kelas"
            ]
        ].copy()

        ranking_spatial.insert(
            0,
            "Rank",
            range(1, len(ranking_spatial) + 1)
        )

        ranking_spatial = ranking_spatial.rename(
            columns={
                "kab_kota": "Kabupaten/Kota",
                selected_score_spatial: "Hazard Score",
                "kelas": "Hazard Class"
            }
        )

        st.dataframe(
            ranking_spatial.round(3),
            width="stretch",
            hide_index=True
        )

# =========================
# PARTIAL CORRELATION
# =========================
elif menu == "Partial Correlation":

    st.markdown("""
    <div class="hero">
        <div class="hero-label">CLIMATE RELATIONSHIP · 1991—2020</div>
        <div class="hero-title">Partial Correlation Explorer</div>
        <div class="hero-subtitle">
            Spatial relationship between ENSO indices and meteorological drought
            indicators, controlling for DMI.
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.info(
        "Koefisien korelasi parsial menggambarkan hubungan linear antara "
        "indeks ENSO dan indikator kekeringan setelah variasi yang berkaitan "
        "dengan DMI dikendalikan. Nilai r positif menunjukkan hubungan "
        "searah dan nilai negatif menunjukkan hubungan berlawanan arah. "
        "Korelasi tidak membuktikan sebab-akibat. Penanda signifikansi perlu "
        "dibaca terpisah dari besar-kecilnya koefisien (Wilks, 2016)."
    )

    # =====================================================
    # MAP SELECTION
    # =====================================================
    c1, c2, c3 = st.columns(3)

    with c1:
        index_selected = st.selectbox(
            "ENSO Index",
            ["EMI", "Niño3.4"],
            key="pc_index"
        )

    with c2:
        variable_selected = st.selectbox(
            "Drought Indicator",
            ["SPI-3", "CDD"],
            key="pc_variable"
        )

    with c3:
        season_selected = st.selectbox(
            "Season",
            ["JJA", "SON"],
            key="pc_season"
        )

    # =====================================================
    # SIGNIFICANCE OPTION
    # =====================================================
    significance_option = st.selectbox(
        "Significance overlay",
        [
            "None",
            "Local significance (p ≤ 0.05)",
            "FDR significance (q ≤ 0.05)"
        ],
        key="pc_significance"
    )

    st.markdown("---")

    # =====================================================
    # VARIABLE NAME
    # =====================================================
    variable_code = {
        "SPI-3": "SPI",
        "CDD": "CDD"
    }

    nc_variable = (
        f"{variable_code[variable_selected]}_"
        f"{season_selected}_"
        f"{index_selected}_r"
    )

    nc_pvalue = (
        f"{variable_code[variable_selected]}_"
        f"{season_selected}_"
        f"{index_selected}_p"
    )

    nc_path = "korelasi_parsial.nc"

    # =====================================================
    # BENJAMINI-HOCHBERG FDR
    # =====================================================
    def calculate_fdr_mask(p_values, alpha=0.05):

        p = np.asarray(p_values, dtype=float)

        valid = np.isfinite(p)
        p_valid = p[valid]

        mask = np.zeros(p.shape, dtype=bool)

        if len(p_valid) == 0:
            return mask

        sorted_p = np.sort(p_valid)
        n = len(sorted_p)

        thresholds = (
            alpha * np.arange(1, n + 1) / n
        )

        passed = sorted_p <= thresholds

        if not np.any(passed):
            return mask

        cutoff = sorted_p[np.where(passed)[0][-1]]

        mask = valid & (p <= cutoff)

        return mask

    # =====================================================
    # LOAD NETCDF
    # =====================================================
    try:

        if not os.path.exists(nc_path):
            st.error(f"File NetCDF tidak ditemukan: {nc_path}")

        else:

            with xr.open_dataset(nc_path) as ds:

                correlation = ds[nc_variable].values
                p_value = ds[nc_pvalue].values

                lon = ds["lon"].values
                lat = ds["lat"].values

            lon_grid, lat_grid = np.meshgrid(lon, lat)

            valid = (
                np.isfinite(correlation)
                & np.isfinite(p_value)
            )

            # =================================================
            # SIGNIFICANCE MASK
            # =================================================
            local_mask = valid & (p_value <= 0.05)

            fdr_mask = (
                calculate_fdr_mask(p_value, alpha=0.05)
                & valid
            )

            if significance_option == "Local significance (p ≤ 0.05)":
                sig_mask = local_mask

            elif significance_option == "FDR significance (q ≤ 0.05)":
                sig_mask = fdr_mask

            else:
                sig_mask = np.zeros_like(valid, dtype=bool)

            # =================================================
            # CREATE MAP
            # =================================================
            fig = go.Figure()

            # -------------------------
            # CORRELATION GRID
            # -------------------------
            fig.add_trace(
                go.Heatmap(
                    x=lon,
                    y=lat,
                    z=np.where(valid, correlation, np.nan),

                    colorscale="RdBu",
                    zmin=-0.7,
                    zmax=0.7,
                    zmid=0,

                    colorbar=dict(
                        title=dict(text="Partial r"),
                        thickness=15,
                        len=0.78,
                        tickvals=[
                            -0.7, -0.5, -0.3, 0,
                            0.3, 0.5, 0.7
                        ]
                    ),

                    customdata=p_value,

                    hovertemplate=(
                        "<b>Partial Correlation</b><br>"
                        "Longitude: %{x:.2f}°<br>"
                        "Latitude: %{y:.2f}°<br>"
                        "r: %{z:.3f}<br>"
                        "p-value: %{customdata:.4f}"
                        "<extra></extra>"
                    ),

                    name="Correlation",
                    connectgaps=False
                )
            )

            # =================================================
            # SIGNIFICANCE POINTS
            # =================================================
            if significance_option != "None" and np.any(sig_mask):

                fig.add_trace(
                    go.Scatter(
                        x=lon_grid[sig_mask],
                        y=lat_grid[sig_mask],

                        mode="markers",

                        marker=dict(
                            size=3.5,
                            color="#FFFFFF",
                            opacity=0.85,
                            line=dict(
                                width=0.3,
                                color="#17283B"
                            )
                        ),

                        customdata=np.column_stack([
                            correlation[sig_mask],
                            p_value[sig_mask]
                        ]),

                        hovertemplate=(
                            "<b>Significant Grid Point</b><br>"
                            "Longitude: %{x:.2f}°<br>"
                            "Latitude: %{y:.2f}°<br>"
                            "Partial r: %{customdata[0]:.3f}<br>"
                            "p-value: %{customdata[1]:.4f}"
                            "<extra></extra>"
                        ),

                        name="Significant",
                        showlegend=True
                    )
                )

            # =================================================
            # DISTRICT BOUNDARIES
            # =================================================
            boundary_lon = []
            boundary_lat = []

            for geom in jatim.geometry:

                if geom is None:
                    continue

                polygons = (
                    [geom]
                    if geom.geom_type == "Polygon"
                    else list(geom.geoms)
                )

                for polygon in polygons:

                    # Exterior
                    coords = list(polygon.exterior.coords)

                    boundary_lon.extend(
                        [p[0] for p in coords]
                    )
                    boundary_lat.extend(
                        [p[1] for p in coords]
                    )

                    boundary_lon.append(None)
                    boundary_lat.append(None)

                    # Interior rings, if any
                    for ring in polygon.interiors:

                        coords = list(ring.coords)

                        boundary_lon.extend(
                            [p[0] for p in coords]
                        )
                        boundary_lat.extend(
                            [p[1] for p in coords]
                        )

                        boundary_lon.append(None)
                        boundary_lat.append(None)

            fig.add_trace(
                go.Scatter(
                    x=boundary_lon,
                    y=boundary_lat,

                    mode="lines",

                    line=dict(
                        color="#E8EDF3",
                        width=0.7
                    ),

                    hoverinfo="skip",
                    showlegend=False,
                    name="District Boundary"
                )
            )

            # =================================================
            # MAP LAYOUT
            # =================================================
            fig.update_layout(

                height=680,

                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",

                font=dict(
                    color="#E8EDF3",
                    family="DM Sans"
                ),

                margin=dict(
                    l=35,
                    r=35,
                    t=55,
                    b=35
                ),

                title=dict(
                    text=(
                        f"<b>{index_selected}</b> vs "
                        f"<b>{variable_selected}</b> "
                        f"· {season_selected}"
                    ),
                    x=0.02,
                    font=dict(size=18)
                ),

                xaxis=dict(
                    title="Longitude",
                    showgrid=True,
                    gridcolor="#263A50",
                    zeroline=False,
                    color="#91A6BB",
                    scaleanchor="y",
                    scaleratio=0.99
                ),

                yaxis=dict(
                    title="Latitude",
                    showgrid=True,
                    gridcolor="#263A50",
                    zeroline=False,
                    color="#91A6BB"
                ),

                legend=dict(
                    bgcolor="rgba(11, 23, 38, 0.75)",
                    bordercolor="#2D4663",
                    borderwidth=1
                )
            )

            # =================================================
            # DISPLAY (DI DALAM CARD INTERAKTIF)
            # =================================================
            with st.container(border=True):
                st.markdown('<div class="map-card-marker"></div>', unsafe_allow_html=True)
                pc_l, pc_r = st.columns([4, 1])
                with pc_l:
                    st.caption("PARTIAL CORRELATION MAP · DMI CONTROLLED")
                with pc_r:
                    with st.popover("💡 Info", use_container_width=True):
                        st.markdown(f"**Indeks:** {index_selected} → `{variable_selected}`")
                        st.markdown(f"**Musim:** {season_selected}")
                        st.caption(f"Overlay signifikansi: **{significance_option}**.")

                st.plotly_chart(
                    fig,
                    use_container_width=True,
                    config={
                        "scrollZoom": True,
                        "displayModeBar": True,
                        "modeBarButtonsToRemove": [
                            "lasso2d",
                            "select2d"
                        ]
                    }
                )

            if variable_selected == "SPI-3":
                if season_selected == "JJA" and index_selected == "EMI":
                    partial_text = (
                        "Pada musim JJA, EMI menunjukkan hubungan negatif "
                        "yang relatif lemah dan tidak merata terhadap SPI-3. "
                        "Korelasi lebih kuat terlihat di bagian utara dan "
                        "timur laut, sedangkan wilayah selatan cenderung "
                        "lebih lemah. Pola ini menunjukkan keterkaitan "
                        "Modoki dengan penurunan SPI-3 belum sekuat dan "
                        "seluas hubungan yang terlihat pada Niño3.4."
                    )
                elif season_selected == "JJA":
                    partial_text = (
                        "Pada musim JJA, Niño3.4 memperlihatkan hubungan "
                        "negatif terhadap SPI-3 yang relatif lebih kuat, "
                        "terutama di wilayah utara, Madura, dan sebagian "
                        "timur Jawa Timur. Setelah pengaruh DMI dikendalikan, "
                        "pola ini menunjukkan keterkaitan El Niño "
                        "konvensional yang lebih menonjol dengan kondisi "
                        "penurunan SPI-3."
                    )
                elif index_selected == "EMI":
                    partial_text = (
                        "Pada musim SON, EMI menunjukkan hubungan negatif "
                        "yang lebih kuat dan meluas terhadap SPI-3, terutama "
                        "di bagian selatan, barat, dan timur Jawa Timur. "
                        "Sebaran signifikansi pada peta menunjukkan bahwa "
                        "hubungan antara Modoki dan kondisi lebih kering "
                        "menguat pada akhir musim kemarau."
                    )
                else:
                    partial_text = (
                        "Pada musim SON, Niño3.4 menunjukkan hubungan "
                        "negatif yang kuat dan relatif merata terhadap SPI-3, "
                        "termasuk di wilayah utara dan Madura. Hasil ini "
                        "menunjukkan keterkaitan El Niño konvensional yang "
                        "lebih konsisten dengan penurunan curah hujan "
                        "tiga bulanan pada akhir musim kemarau."
                    )
            else:
                if season_selected == "JJA" and index_selected == "EMI":
                    partial_text = (
                        "Pada musim JJA, EMI memiliki hubungan positif "
                        "lemah hingga sedang terhadap CDD yang tersebar di "
                        "bagian barat, tengah, dan timur Jawa Timur. Namun, "
                        "titik signifikansi masih terpencar dan hampir tidak "
                        "ada grid yang lolos koreksi FDR, sehingga hubungan "
                        "ini belum kuat secara statistik pada skala wilayah."
                    )
                elif season_selected == "JJA":
                    partial_text = (
                        "Pada musim JJA, Niño3.4 menunjukkan hubungan "
                        "positif terhadap CDD yang lebih terpusat di wilayah "
                        "barat dan pesisir utara Jawa Timur. Meski demikian, "
                        "signifikansi setelah koreksi FDR masih terbatas, "
                        "sehingga keterkaitan dengan pertambahan hari kering "
                        "belum merata."
                    )
                elif index_selected == "EMI":
                    partial_text = (
                        "Pada musim SON, hubungan EMI dengan CDD cenderung "
                        "lemah. Korelasi positif sedang hanya terlihat di "
                        "sebagian wilayah barat dan pesisir utara, sementara "
                        "wilayah tengah hingga timur mendekati nol atau "
                        "negatif kecil. Hampir tidak ada grid yang lolos "
                        "koreksi FDR."
                    )
                else:
                    partial_text = (
                        "Pada musim SON, Niño3.4 menunjukkan hubungan "
                        "positif yang lebih kuat dan meluas terhadap CDD, "
                        "terutama di wilayah utara, barat, dan tengah Jawa "
                        "Timur. Banyak titik yang tetap signifikan setelah "
                        "koreksi FDR, sehingga El Niño konvensional memiliki "
                        "keterkaitan yang lebih konsisten dengan "
                        "perpanjangan deret hari kering pada akhir musim kemarau."
                    )
            show_interpretation(partial_text)

            # =================================================
            # SUMMARY
            # =================================================
            col1, col2, col3 = st.columns(3)

            with col1:
                st.metric(
                    "Mean Partial Correlation",
                    f"{np.nanmean(correlation):.3f}"
                )

            with col2:
                st.metric(
                    "Significant Grid Points",
                    f"{np.sum(local_mask):,}"
                )

            with col3:
                st.metric(
                    "FDR Significant Points",
                    f"{np.sum(fdr_mask):,}"
                )

            st.caption(
                "Partial correlation controls for DMI. "
                "The map displays the spatial correlation coefficient "
                "(r), with significance based on local p-values "
                "and Benjamini–Hochberg FDR correction."
            )

    except Exception as e:

        st.error(
            f"Gagal memuat peta korelasi: {e}"
        )

# =========================
# REFERENCES / DAFTAR PUSTAKA
# =========================
elif menu == "Daftar Pustaka":
    st.markdown("""
    <div class="hero">
        <div class="hero-label">SCIENTIFIC SOURCES · DATA & METHODS</div>
        <div class="hero-title">Daftar Pustaka</div>
        <div class="hero-subtitle">Sumber data, dasar teori, dan metode statistik yang digunakan dalam ENSO Drought Observatory.</div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("### Sitasi dalam aplikasi")
    st.write(
        "Penjelasan SPI merujuk pada McKee et al. (1993) dan WMO (2012); "
        "penanganan probabilitas nol pada SPI mengacu pada Stagge et al. (2015); "
        "identifikasi El Niño Modoki mengacu pada Ashok et al. (2007); "
        "indeks hari kering berturut-turut mengacu pada Zhang et al. (2011); "
        "sedangkan pengujian berganda dan interpretasi signifikansi mengacu "
        "pada Benjamini dan Hochberg (1995) serta Wilks (2016). Dataset "
        "curah hujan yang digunakan adalah CHIRPS v3 (Funk et al., 2026)."
    )
    st.caption("Catatan: daftar berikut menggabungkan referensi yang tercantum pada draf laporan Kelompok 8 dengan rujukan metode/data yang relevan. Periksa kembali kesesuaian setiap sumber dengan sitasi yang benar-benar digunakan pada naskah final.")

    references = [
        "Affandy NA, Prayoga D, Dhana RR, Iranata D. 2026. Pemetaan kerentanan dan peramalan kekeringan meteorologis di DAS Blega menggunakan indeks China-Z multiskala dan model SARIMA. Jurnal Sains dan Teknologi. 5(1):78–94. doi:10.32492/nucleus.v5i1.5106.",
        "Alim MK, Maulana DA. 2025. Prediksi kekeringan ekstrem di Jawa Timur menggunakan Generalized Pareto Distribution (GPD). MATHunesa: Jurnal Ilmiah Matematika. 13(2):597–606. doi:10.26740/mathunesa.v13n2.p597-606.",
        "Alsepan G, Minobe S. 2020. Relations between interannual variability of regional-scale Indonesian precipitation and large-scale climate modes during 1960–2007. Journal of Climate. 33(12):5271–5291. doi:10.1175/JCLI-D-19-0811.1.",
        "Apsari BS, Fitriani V, Yuristiawan ST. 2026. Sebaran kekeringan meteorologis dan implikasinya di Kabupaten Jember. Makalah Geografi Indonesia. 40(1):67–73. doi:10.22146/mgi.",
        "Ardiansyah W, Nuarsa IW, Bhayunagiri IBP. 2021. Analisis daerah rawan bencana kekeringan berbasis sistem informasi geografis di Kabupaten Bondowoso Provinsi Jawa Timur. Jurnal Agroteknologi Tropika. 10(4):417–427.",
        "Ariefianty D, Susanto AB, Waskita AA. 2026. Spatiotemporal dynamics of el niño modoki impacts on East Java rainfall using EOF, BIRCH clustering, and wavelet coherence. Journal of Informatics and Vocational Education. 9(3):101–113.",
        "Ariska M, Suhadi, Supari, Irfan M, Iskandar I. 2024. Spatio-temporal variations of Indonesian rainfall and their links to Indo-Pacific modes. Atmosphere. 15(9):1036. doi:10.3390/atmos15091036.",
        "Ashok K, Behera SK, Rao SA, Weng H, Yamagata T. 2007. El Niño Modoki and its possible teleconnection. Journal of Geophysical Research: Oceans. 112(C11). doi:10.1029/2006JC003798.",
        "Avia LQ, Yulihastin E, Izzaturrahim MH, Muharsyah R, Satyawardhana H. 2023. The spatial distribution of a comprehensive drought risk index in Java, Indonesia. Kuwait Journal of Science. 50:753–760. doi:10.1016/j.kjs.2023.02.031.",
        "Benjamini Y, Hochberg Y. 1995. Controlling the false discovery rate: a practical and powerful approach to multiple testing. Journal of the Royal Statistical Society: Series B (Methodological). 57(1):289–300. doi:10.1111/j.2517-6161.1995.tb02031.x.",
        "Bimaprawira AK, Rejeki HA. 2021. Keterkaitan periodisitas curah hujan di daerah pesisir dan pegunungan provinsi Jawa Timur dengan variabilitas cuaca skala global dan regional. Jurnal Sains & Teknologi Modifikasi Cuaca. 22(2):51–59.",
        "Chang CWJ, Hsu HH, Wu CR, Sheu WJ. 2008. Interannual mode of sea level in the South China Sea and the roles of El Niño and El Niño Modoki. Geophysical Research Letters. 35(3). doi:10.1029/2007GL032562.",
        "Indarto, Nadzirah R, Belagama HR. 2020. Pemetaan lahan sub-optimal berbasis nilai NDVI Sentinel 2a: Studi Pendahuluan. Jurnal Presipitasi: Media Komunikasi dan Pengembangan Teknik Lingkungan. 17(3):194–205.",
        "Iskandar I, Lestrai DO, Nur M. 2019. Impact of El Niño and El Niño Modoki events on Indonesian rainfall. Makara Journal of Science. 23(4):217–222. doi:10.7454/mss.v23i4.11517.",
        "Kurniadi A, Weller E, Min SK, Seong MG. 2021. Independent ENSO and IOD impacts on rainfall extremes over Indonesia. International Journal of Climatology. 41(6):3640–3656. doi:10.1002/joc.7040.",
        "Marzuki M, Ramadhan R, Yusnaini H, Vonnisa M, Muharsyah R, Nugraha Y, Sari AY, Erajalita A. 2025. Long-term spatial–temporal variability, trends and extreme rainfall events over Indonesia based on 43 years of CHIRPS data. International Journal of Climatology. 45(14):e70107. doi:10.1002/joc.70107.",
        "McKee TB, Doesken NJ, Kleist J. 1993. The relationship of drought frequency and duration to time scales. Proceedings of the 8th Conference on Applied Climatology; 1993 Jan 17–22; Anaheim, California. American Meteorological Society (AMS). hlm 179–183.",
        "Merisa BN. 2026. Analisis Risiko Kesehatan Lingkungan (ARKL) Berbasis Konsentrasi PM₂.₅ dan Deret Hari Kering (Studi Kasus: DKI Jakarta). Skripsi. Bogor, Jawa Barat: IPB University.",
        "Milladina SH, Suminarti NE. 2019. Analisis potensi produksi padi (Oryza sativa L.) pada pola curah hujan monsunal di Jawa Timur. Jurnal Produksi Tanaman. 7(8):1481–1487.",
        "Mulsandi A, Koesmaryono Y, Hidayat R, Faqih A, Sopaheluwakan A. 2024. On the interannual variability of Indonesian monsoon rainfall (IMR): a literature review of the role of its external forcing. Jurnal Meteorologi dan Geofisika. 24(2):115–127. doi:10.31172/jmg.v24i2.1049.",
        "Nabila A, Nurdiati S, Purnaba IGP, Najib MK. 2026. Analysis of drought characteristics in West Java based on return period of consecutive dry days. Jambura Geoscience Review. 8(1):30–40. doi:10.37905/jgeosrev.v8i1.32484.",
        "Niati BS, Khakim MYN, Affandi AK. 2025. Analisis kekeringan menggunakan SDCI serta kaitannya dengan ENSO dan IOD di KHG Sungai Sibumbung – Sungai Talangrimba (2018–2020). Jurnal Penelitian Sains. 27(2b):1–10. doi:10.56064/jps.v27i2.1202.",
        "Nur’Utami MN, Hayasaka T. 2022. Interannual variability of the Indonesian rainfall and air–sea interaction over the Indo–Pacific associated with interdecadal Pacific Oscillation phases in the dry season. Journal of the Meteorological Society of Japan. 100(1):77–97. doi:10.2151/jmsj.2022-004.",
        "Nurwahyudi M, Maryanto S, Efani A, Kurniawan A. 2025. Alternatif perhitungan signifikansi ENSO terhadap curah hujan: bootstrap ganda dan triwulan penuh. Jurnal Geosaintek. 11(2):239–251. doi:10.12962/j25023659.v11i2.6396.",
        "Pan X, Chin M, Ichoku CM, Field RD. 2018. Connecting Indonesian fires and drought with the type of El Niño and phase of the Indian Ocean Dipole during 1979–2016. Journal of Geophysical Research: Atmospheres. 123(15):7974–7988. doi:10.1029/2018JD028402.",
        "Pascolini-Campbell M, Zanchettin D, Bothe O, Timmreck C, Matei D, et al. 2015. Toward a record of Central Pacific El Niño events since 1880. Theoretical and Applied Climatology. 119(1):379–389. doi:10.1007/s00704-014-1114-2.",
        "Prasetyo, Pusparini N. 2019. Respon curah hujan terhadap el niño Modoki di Sulawesi. Jurnal Meteorologi dan Geofisika. 20(1):21–29. doi:10.31172/jmg.v20i1.517.",
        "Putri MRC. 2026. Pemetaan sebaran kekeringan menggunakan metode Standardized Precipitation Index (SPI) [skripsi]. Jawa Timur (ID): Fakultas Agrikultur, UPN Veteran.",
        "Rusmayadi G, Salawati U, Adriani DE. 2022. Adaptasi terhadap dampak iklim ekstrem pada pola tanam jeruk siam banjar (Citrus suhuensis) dengan sistem surjan. Jurnal Ilmu Pertanian Indonesia. 27(2):237–247. doi:10.18343/jipi.27.2.237.",
        "Saji NH, Goswami BN, Vinayachandran PN, Yamagata T. 1999. A dipole mode in the tropical Indian Ocean. Nature. 401(6751):360–363. doi:10.1038/43854.",
        "Sandi YA, Harisuseno D, Lufira RD. 2024. Analisis indeks kekeringan metode standardized precipitation index (SPI) untuk pemetaan kekeringan di DAS Pekalen Kabupaten Probolinggo. JTRESDA. 4(2):1338–1347.",
        "Setiawan AM, Lee W-S, Rhee J. 2017. Spatio-temporal characteristics of Indonesian drought related to El Niño events and its predictability using the multi-model ensemble. International Journal of Climatology. 37:4700–4719. doi:10.1002/joc.5117.",
        "Simanjuntak PP, Nopiyanti AD. 2023. Pengaruh komponen angin zonal dan meridional terhadap curah hujan bulanan di Mempawah, Kalimantan Barat serta pengaruh ENSO terhadap variasinya. Jurnal Kumparan Fisika. 5(3):187–192. doi:10.33369/jkf.5.3.187-192.",
        "Sintayehu EG, Dikinya O, Sebego R, Segosebe E, Abraha AZ. 2018. Modeling the spatio-temporal meteorological drought characteristics using the standardized precipitation index (SPI) in Raya and Its Environs, Northern Ethiopia. Earth Systems and Environment. 2(2):281–292. doi:10.1007/s41748-018-0057-7.",
        "Stagge JH, Tallaksen LM, Gudmundsson L, Van Loon AF, Stahl K. 2015. Candidate distributions for climatological drought indices (SPI and SPEI). International Journal of Climatology. 35(13):4027–4040. doi:10.1002/joc.4267.",
        "Supari, Tangang F, Salimun E, Aldrian E, Sopaheluwakan A, et al. 2018. ENSO modulation of seasonal rainfall and extremes in Indonesia. Climate Dynamics. 51:2559–2580. doi:10.1007/s00382-017-4028-8.",
        "Svoboda M, Hayes M, Wood D. 2012. Standardized Precipitation Index: User Guide. World Meteorological Organization.",
        "Timmermann A, An SI, Kug JS, Jin FF, Cai W, et al. 2018. El Niño–Southern Oscillation complexity. Nature. 559:535–545. doi:10.1038/s41586-018-0252-6.",
        "Trenberth KE. 1997. The definition of el nino. Bulletin of the American Meteorological Society. 78(12):2771–2778. doi:10.1175/1520-0477(1997)078<2771:TDOENO>2.0.CO;2.",
        "Weng H, Ashok K, Behera SK, Rao SA, Yamagata T. 2007. Impacts of recent El Niño Modoki on dry/wet conditions in the Pacific rim during boreal summer. Climate Dynamics. 29(2):113–129. doi:10.1007/s00382-007-0234-0.",
        "Wijaya A, Ferdiansyah A. 2026. Analisis kekeringan meteorologis dan hidrologis DAS Brantas, Kabupaten Trenggalek. Jurnal Sumber Daya Air. 22(1). doi:10.32679/jsda.v22i1.963.",
        "Wilks D. 2016. “The stippling shows statistically significant grid points”: How research results are routinely overstated and overinterpreted, and what to do about it. Bulletin of the American Meteorological Society. 97(12):2263–2273. doi:10.1175/BAMS-D-15-00267.1.",
        "Wilks DS. 2020. Statistical Methods in The Atmospheric Sciences. Vol 2. Elsevier.",
        "Windari EH, Faqih A, Hermawan E. 2012. El nino modoki dan pengaruhnya terhadap perilaku curah hujan monsunal di Indonesia. Jurnal Meteorologi dan Geofisika. 13(3). doi:10.31172/jmg.v13i3.130.",
        "Wirahma S, Santikayasa IP, Taufik M, Renggono F. 2022. Analisis perambatan kekeringan meteorologi menuju kekeringan hidrologi di DAS Brantas Hulu, Jawa Timur. Jurnal Sains & Teknologi Modifikasi Cuaca. 23(2):53–62.",
        "Yudi MN, Maryanto S, Efani A, Kurniawan A. 2025. Alternatif perhitungan signifikansi ENSO terhadap curah hujan: Bootstrap ganda dan triwulan penuh. Jurnal Geosaintek. 11(2):239–251. doi:10.12962/j25023659.v11i2.6396.",
        "Zhang X, Alexander L, Hegerl GC, Jones P, Tank AK, et al. 2011. Indices for monitoring changes in extremes based on daily temperature and precipitation data. Wiley Interdisciplinary Reviews: Climate Change. 2(6):851–870. doi:10.1002/wcc.147."
    ]

    search_ref = st.text_input("Cari referensi", placeholder="Ketik nama penulis, tahun, atau kata kunci...")
    filtered_refs = [r for r in references if search_ref.lower() in r.lower()] if search_ref else references
    st.caption(f"Menampilkan {len(filtered_refs)} dari {len(references)} referensi")
    for i, ref in enumerate(filtered_refs, start=1):
        st.markdown(f"{i}. {ref}")

    st.download_button(
        "⬇️ Unduh daftar pustaka (.txt)",
        data="\n\n".join(references),
        file_name="daftar_pustaka_enso_drought_observatory.txt",
        mime="text/plain",
        use_container_width=True
    )

# =========================
# OTHER PAGES
# =========================
else:

    descriptions = {
        "Drought Hazard": "Karakteristik bahaya kekeringan meteorologis.",
        "Hazard Comparison": "Perbandingan bahaya kekeringan El Niño Modoki dan Konvensional.",
        "Climate Composite": "Analisis anomali SPI dan CDD berdasarkan tipe ENSO.",
        "Spatial Characteristics": "Karakteristik spasial SPI dan CDD pada kondisi iklim berbeda.",
        "Regional Analysis": "Analisis distribusi bahaya kekeringan per wilayah."
    }

    st.markdown(f"# {menu}")
    st.markdown(descriptions[menu])

    st.info("Section ini akan dikembangkan setelah Overview selesai.")
