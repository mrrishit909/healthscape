"""P03 watch item: the real P03 S00 end frame next to P08 S03b at the binding G2 crop
(and the uncropped variant), in colour and greyscale, 240px-tall tiles (ED #17).
Run: uv run --with pillow python design/sketches/compose_p03_pair.py
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

HERE = Path(__file__).parent
P03 = HERE / "../../../03-climate-signal-observatory/artifacts/evidence/stage-a/1440x900/01-s00-t4600-end.png"
tiles = [(P03, "P03 REAL S00 END"), (HERE / "tissue-s03b-g2-d.png", "P08 S03b AT G2 (BINDING)"),
         (HERE / "tissue-s03b-d.png", "P08 S03b UNCROPPED (NOT USED)")]
W, H, LAB, G = 384, 240, 16, 6
sheet = Image.new("RGB", (3 * (W + G) + G, 2 * (H + LAB + G) + G), "#111")
d = ImageDraw.Draw(sheet)
for r, grey in enumerate((False, True)):
    for c, (p, label) in enumerate(tiles):
        im = Image.open(p).convert("RGB").resize((W, H), Image.LANCZOS)
        if grey:
            im = ImageOps.grayscale(im).convert("RGB")
        x, y = G + c * (W + G), G + r * (H + LAB + G)
        sheet.paste(im, (x, y + LAB)); d.text((x + 2, y + 2), ("GREY " if grey else "") + label, fill="#fff")
sheet.save(HERE / "p03-p08-pair.png"); print("pair", sheet.size)
