#!/usr/bin/env python3
"""Tavola di contatto dei render: 4x4 di miniature etichettate.

Uso:
    python3 make_render_sheet.py <cartella_render> <output.jpg> [larghezza_miniatura]
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

src = Path(sys.argv[1])
out = Path(sys.argv[2])
thumb_w = int(sys.argv[3]) if len(sys.argv) > 3 else 470
files = sorted(p for p in src.glob("render_*.png"))
if not files:
    raise SystemExit("nessun render trovato in %s" % src)

cols = 4
rows = (len(files) + cols - 1) // cols
aspect = 800.0 / 1280.0
thumb_h = int(round(thumb_w * aspect))
lab_h = 30
pad = 8
canvas = Image.new("RGB", (cols * (thumb_w + pad) + pad, rows * (thumb_h + lab_h + pad) + pad), "white")
try:
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 17)
except Exception:
    font = ImageFont.load_default()
d = ImageDraw.Draw(canvas)
for i, f in enumerate(files):
    im = Image.open(f).convert("RGB").resize((thumb_w, thumb_h), Image.LANCZOS)
    c, r = i % cols, i // cols
    x = pad + c * (thumb_w + pad)
    y = pad + r * (thumb_h + lab_h + pad)
    canvas.paste(im, (x, y))
    label = f.stem.replace("render_", "").replace("_", " ")
    d.text((x + 2, y + thumb_h + 6), label, fill=(30, 30, 30), font=font)
canvas.save(out, quality=88, optimize=True)
print("scritto", out, canvas.size)
