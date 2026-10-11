"""Distinctness sheet at contact scale (ED #17: 240px-tall tiles).
Row 1: P01-P05 real build frames (S00 or nearest), P06 and P07 S00 sketches (no evidence frames yet).
Row 2: P08 S00 D (The Tissue), P08 S03b PLACES, P08 smoothed colourway, discarded Thread, discarded plan rings.
Row 3 (greyscale): P03, P04, P05, P07 against P08 S00 and S03b: structure must separate without hue.
Right column: P08 S00 M.
Run from the project root: uv run --with pillow python design/sketches/compose_sheet.py
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

HERE = Path(__file__).parent
PJ = HERE / "../../.."
P = {
    "p01": (PJ / "01-atlas-human-mobility/artifacts/evidence/stage-b3/1440x900/06-futures-a-busier.png", "P01 REAL: STROKED RING, NODES"),
    "p02": (PJ / "02-market-microstructure-lab/artifacts/evidence/stage-a/1440x900/00-s00-t1250.png", "P02 REAL: ELECTRIC ORB"),
    "p03": (PJ / "03-climate-signal-observatory/artifacts/evidence/stage-a/1440x900/01-s00-t4600-end.png", "P03 REAL: GLOBE OF CELLS"),
    "p04": (PJ / "04-pulse-energy-grid/artifacts/evidence/stage-a/1440x900/01-s00-t4600-end.png", "P04 REAL: DAY ROSE"),
    "p05": (PJ / "05-economic-atlas/artifacts/evidence/stage-a/1440x900/01-s00-t4600-end.png", "P05 REAL: SEED HEAD"),
    "p06": (PJ / "06-sentinel-anomaly-lab/design/sketches/lens-s00-d.png", "P06 SKETCH: THE LENS"),
    "p07": (PJ / "07-supply-chain-orchestra/design/sketches/dock-s00-d.png", "P07 SKETCH: CROSS-DOCK"),
    "a0": (HERE / "tissue-s00-d.png", "P08 A: THE TISSUE, S00 (PEOPLE)"),
    "a3": (HERE / "tissue-s03b-d.png", "P08 A: S03b PLACES, AGE-ADJ."),
    "a4": (HERE / "tissue-s04-smoothed-d.png", "P08 A: SMOOTHED (DERIVED) COLOURWAY"),
    "b0": (HERE / "thread-s00-d.png", "P08 B DISCARDED: THE THREAD"),
    "c0": (HERE / "rings-s00-d.png", "P08 C DISCARDED: PLAN RINGS"),
}
W, H, LAB, G = 320, 200, 16, 6
rows = [
    [("p01", 0), ("p02", 0), ("p03", 0), ("p04", 0), ("p05", 0), ("p06", 0), ("p07", 0)],
    [("a0", 0), ("a3", 0), ("a4", 0), ("b0", 0), ("c0", 0)],
    [("p03", 1), ("p04", 1), ("p05", 1), ("p07", 1), ("a0", 1), ("a3", 1)],
]
mw = 150
sheet = Image.new("RGB", (7 * (W + G) + G + mw + G, len(rows) * (H + LAB + G) + G), "#111")
d = ImageDraw.Draw(sheet)
for r, row in enumerate(rows):
    for c, (k, grey) in enumerate(row):
        path, label = P[k]
        im = Image.open(path).convert("RGB").resize((W, H), Image.LANCZOS)
        if grey:
            im = ImageOps.grayscale(im).convert("RGB"); label = "GREY " + label
        x, y = G + c * (W + G), G + r * (H + LAB + G)
        sheet.paste(im, (x, y + LAB))
        d.text((x + 2, y + 2), label, fill="#fff" if k.startswith("p") else "#c9b5ff")
m = Image.open(HERE / "tissue-s00-m.png").convert("RGB")
mh = 2 * (H + LAB) + G - LAB
m = m.resize((round(m.width * mh / m.height), mh), Image.LANCZOS)
x = G + 7 * (W + G)
sheet.paste(m, (x, G + LAB)); d.text((x + 2, G + 2), "P08 S00 M", fill="#c9b5ff")
sheet.save(HERE / "distinctness-sheet.png")
print("sheet", sheet.size)
