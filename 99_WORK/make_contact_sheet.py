#!/usr/bin/env python3
"""Create labelled contact sheets from a JSON manifest of downloaded images."""
import json, math, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

WORK = Path(__file__).parent
DL = WORK / "_downloads"
CS = WORK / "_contact_sheets"
CS.mkdir(exist_ok=True)

manifest_path = Path(sys.argv[1])
prefix = sys.argv[2] if len(sys.argv) > 2 else "sheet"
per_sheet = int(sys.argv[3]) if len(sys.argv) > 3 else 40
thumb_w = int(sys.argv[4]) if len(sys.argv) > 4 else 200

items = json.loads(manifest_path.read_text(encoding="utf-8"))
font = ImageFont.load_default()

for sheet_i in range(math.ceil(len(items) / per_sheet)):
    chunk = items[sheet_i * per_sheet:(sheet_i + 1) * per_sheet]
    cols = 5
    rows = math.ceil(len(chunk) / cols)
    cell_h = thumb_w + 26
    canvas = Image.new("RGB", (cols * thumb_w, rows * cell_h), "white")
    d = ImageDraw.Draw(canvas)
    for j, rec in enumerate(chunk):
        path = (Path(rec["local_path"]) if rec.get("local_path") else
                (Path(__file__).parent.parent / rec["archive_path"]) if rec.get("archive_path") else
                (DL / rec["file"] if "file" in rec else Path(rec.get("local_path", ""))))
        try:
            with Image.open(path) as im:
                im = im.convert("RGB")
                im.thumbnail((thumb_w - 4, thumb_w - 4))
                x = (j % cols) * thumb_w + (thumb_w - im.width) // 2
                y = (j // cols) * cell_h
                canvas.paste(im, (x, y))
        except Exception as e:
            d.text(((j % cols) * thumb_w + 5, (j // cols) * cell_h + 20), f"ERR {str(e)[:20]}", fill="red", font=font)
        label = rec.get("id") or rec.get("file") or str(j)
        extra = f"{rec.get('w','?')}x{rec.get('h','?')}"
        d.text(((j % cols) * thumb_w + 3, (j // cols) * cell_h + thumb_w + 2), f"{label} {extra}", fill="black", font=font)
    out = CS / f"{prefix}_{sheet_i+1:02d}.jpg"
    canvas.save(out, quality=85)
    print(out)
