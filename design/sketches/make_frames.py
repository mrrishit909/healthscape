"""Wraps the disc rasters from render_sketches.py into 1440x900 / 390x844 SVG frames.
Numbers in the copy are from sketch_summary.json (real PLACES rows), or are design copy.
Run: python3 design/sketches/make_frames.py ; then render_sheet.mjs rasterizes the SVGs.
"""
import json
from pathlib import Path

HERE = Path(__file__).parent.resolve()
F = "file:///Users/rishitmathurrishit/data-frontier/projects/03-climate-signal-observatory/site/node_modules/@fontsource-variable"
S = json.load(open(HERE / "sketch_summary.json"))
miss_m = S["ky_pa_adults"] / 1e6
STYLE = (f'<style>@font-face{{font-family:NR;src:url("{F}/newsreader/files/newsreader-latin-wght-normal.woff2")}}'
         f'@font-face{{font-family:JB;src:url("{F}/jetbrains-mono/files/jetbrains-mono-latin-wght-normal.woff2")}}'
         '.s{font-family:NR,Georgia,serif;fill:#fff}.m{font-family:JB,monospace;fill:#fff;text-transform:uppercase;letter-spacing:.04em}'
         '.h{fill:rgba(255,255,255,.62)}.c{fill:#C9B5FF}.a{fill:#66DBC8}</style>')


def svg(w, h, body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">{STYLE}<rect width="{w}" height="{h}" fill="#000"/>{body}</svg>'


def disc(png, cx, cy, r):
    return f'<image href="file://{HERE / png}" x="{cx - r}" y="{cy - r}" width="{2 * r}" height="{2 * r}"/>'


def chip(x, y, text, cls="", size=12):
    w = len(text) * size * 0.62 + 16
    return f'<rect x="{x}" y="{y - size - 6}" width="{w:.0f}" height="{size + 14}" fill="rgba(255,255,255,.1)"/><text class="m {cls}" x="{x + 8}" y="{y + 2}" font-size="{size}">{text}</text>'


def nav(w, h, active, items):
    x = (w - sum(len(i) * 8.1 + 16 for i in items)) / 2; out = []
    out.append(f'<rect x="{x - 4:.0f}" y="{h - 44}" width="{sum(len(i) * 8.1 + 16 for i in items) + 8:.0f}" height="32" fill="rgba(242,242,242,.1)"/>')
    for i in items:
        iw = len(i) * 8.1 + 16
        if i == active:
            out.append(f'<rect x="{x:.0f}" y="{h - 40}" width="{iw:.0f}" height="24" fill="#fff"/>')
        out.append(f'<text class="m" x="{x + 8:.0f}" y="{h - 23}" font-size="13" style="fill:{"#000" if i == active else "#fff"}">{i}</text>')
        x += iw
    return "".join(out)


NAV = ["ADDRESS", "ESTIMATES", "PEOPLE", "PLACES", "SMALL PLACES", "TOGETHER", "BEDS", "EVIDENCE", "THE SLIDE"]


def scrim_tl(w, h):
    return ('<defs><radialGradient id="sc" cx="0" cy="0" r="1"><stop offset="0" stop-color="#000" stop-opacity=".9"/>'
            '<stop offset=".6" stop-color="#000" stop-opacity=".55"/><stop offset="1" stop-color="#000" stop-opacity="0"/></radialGradient></defs>'
            f'<rect width="{w}" height="{h}" fill="url(#sc)" transform="scale({w * 0.62},{h * 0.5})" style="transform-box:fill-box"/>')


def s00_d(png, h1=("Health has", "an address."), sub=None):
    b = disc(png, 980, 520, 640)
    b += '<defs><linearGradient id="sl" x1="0" x2="1"><stop offset="0" stop-color="#000" stop-opacity=".92"/><stop offset=".7" stop-color="#000" stop-opacity=".6"/><stop offset="1" stop-color="#000" stop-opacity="0"/></linearGradient></defs>'
    b += '<rect x="0" y="60" width="760" height="270" fill="url(#sl)"/>'
    b += '<text class="m" x="32" y="40" font-size="13">HEALTHSCAPE</text>'
    b += f'<text class="s" x="96" y="168" font-size="96">{h1[0]}</text><text class="s" x="96" y="268" font-size="96">{h1[1]}</text>'
    b += '<text class="m" x="1408" y="40" font-size="13" text-anchor="end">FAIR OR POOR GENERAL HEALTH · CRUDE · 2023 BRFSS · PLACES 2025</text>'
    b += '<text class="m h" x="1408" y="60" font-size="13" text-anchor="end">AREA = ADULTS · BRIGHTER = HIGHER ESTIMATED SHARE</text>'
    # ledger of absence, bottom-left, mono (not a headline)
    y = 640
    rows = [("■", f"{S['ghlth_present'] - S['ghlth_suppressed']:,} COUNTIES ESTIMATED", ""),
            ("▨", f"187 NOT IN THIS RELEASE: KY, PA · {miss_m:.1f} M ADULTS", ""),
            ("▩", f"{S['ghlth_suppressed']} SUPPRESSED (UNDER 50 PEOPLE): LOVING, TX", ""),
            ("▧", "WIDE INTERVAL: HATCHED, STILL SHOWN", "")]
    b += '<rect x="80" y="604" width="470" height="150" fill="rgba(0,0,0,.72)"/>'
    for g, t, _ in rows:
        b += f'<text class="m" x="96" y="{y}" font-size="13">{g}  {t}</text>'; y += 24
    b += chip(96, 790, "OBSERVED · MODEL-BASED ESTIMATE · CDC PLACES", "", 12)
    b += nav(1440, 900, "ADDRESS", NAV)
    b += '<text class="m" x="1408" y="878" font-size="13" text-anchor="end">SKIP INTRO</text>'
    if sub:
        b += f'<text class="m a" x="96" y="320" font-size="14">{sub}</text>'
    return svg(1440, 900, b)


def s00_m(png):
    b = disc(png, 195, 700, 520)
    b += '<text class="m" x="16" y="30" font-size="11">HEALTHSCAPE</text>'
    b += '<text class="s" x="16" y="92" font-size="44">Health has</text><text class="s" x="16" y="140" font-size="44">an address.</text>'
    b += '<rect x="8" y="772" width="374" height="72" fill="rgba(0,0,0,.6)"/>'
    b += chip(16, 172, "OBSERVED · MODEL-BASED · PLACES", "", 11)
    b += '<rect x="115" y="800" width="160" height="32" fill="#fff"/><text class="m" x="195" y="821" font-size="13" text-anchor="middle" style="fill:#000">= ADDRESS</text>'
    return svg(390, 844, b)


def s03_d(png, cx=1010, cy=470, r=400):
    b = disc(png, cx, cy, r)
    b += '<text class="m" x="32" y="40" font-size="13">HEALTHSCAPE</text>'
    b += '<text class="s" x="96" y="200" font-size="64">Every county</text><text class="s" x="96" y="268" font-size="64">counts once.</text>'
    b += '<text class="m h" x="96" y="320" font-size="13">WEIGHT</text>'
    b += '<rect x="170" y="304" width="90" height="24" fill="rgba(255,255,255,.1)"/><text class="m" x="182" y="321" font-size="13">PEOPLE</text>'
    b += '<rect x="262" y="304" width="90" height="24" fill="#690DE2"/><text class="m" x="274" y="321" font-size="13">PLACES</text>'
    b += '<text class="m h" x="96" y="360" font-size="13">TYPE</text>'
    b += '<rect x="170" y="344" width="80" height="24" fill="rgba(255,255,255,.1)"/><text class="m" x="182" y="361" font-size="13">CRUDE</text>'
    b += '<rect x="252" y="344" width="140" height="24" fill="#690DE2"/><text class="m" x="264" y="361" font-size="13">AGE-ADJUSTED</text>'
    lines = ["EACH CELL IS ONE COUNTY, EQUAL AREA.", "AGE-ADJUSTED: COMPARE PLACES, NOT PEOPLE.",
             "KY AND PA: NOT IN THIS RELEASE. NEVER FILLED."]
    for i, t in enumerate(lines):
        b += f'<text class="m" x="96" y="{420 + 22 * i}" font-size="13">{t}</text>'
    b += chip(96, 520, "OBSERVED · MODEL-BASED · AGE-ADJUSTED", "", 12)
    b += nav(1440, 900, "PLACES", NAV)
    return svg(1440, 900, b)


frames = {
    "tissue-s00-d.svg": s00_d("tissue-people-r640.png"),
    "tissue-s00-m.svg": s00_m("tissue-people-r520.png"),
    "tissue-s03b-d.svg": s03_d("tissue-places-r400.png"),
    "tissue-s03b-g2-d.svg": s03_d("tissue-places-r640.png", 1060, 500, 460),  # the binding G2 crop
    "tissue-s04-smoothed-d.svg": s00_d("tissue-people-smoothed-r640.png", ("Small places,", "pulled in."), "DERIVED · EMPIRICAL-BAYES SMOOTHED · SHOWN BESIDE THE RAW VALUE, NEVER INSTEAD"),
    "thread-s00-d.svg": s00_d("thread-people.png"),
    "rings-s00-d.svg": s00_d("rings-plan.png"),
}
for k, v in frames.items():
    (HERE / k).write_text(v)
print("frames", list(frames))
