#!/usr/bin/env python3
"""Download the 555 Google Street View views + Mapillary + Esri Ortho tiles
along the complete 4-street loop around Liceo Classico 'A. Casardi'."""
import csv
import io
import json
import math
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from PIL import Image

ROOT = Path("/home/user/raccoltacasardi")
WORK = ROOT / "99_WORK" / "maps_streetview"
OUT_BASE = ROOT / "01_SEDE_CENTRALE" / "RILIEVO_STREETVIEW_SATELLITE"
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"

stations = json.load(open(WORK / "selected_ring_stations.json"))

ANGLES = [
    ("A_front",  0.0,   8.0, 85),
    ("B_upper",  0.0,  20.0, 65),
    ("C_lower",  0.0,  -4.0, 72),
    ("D_diagL", -32.0,  7.0, 80),
    ("E_diagR", +32.0,  7.0, 80),
]

tasks = []
idx = 1
for st_i, st in enumerate(stations, 1):
    sub = OUT_BASE / st["folder"]
    sub.mkdir(parents=True, exist_ok=True)
    for code, dyaw, pitch, fov in ANGLES:
        yaw = (st["yaw_school"] + dyaw) % 360.0
        fname = f"SV_{idx:04d}_S{st['seg']}_{st_i:03d}_{code}_y{int(round(yaw)):03d}.jpg"
        fpath = sub / fname
        url = (
            f"https://streetviewpixels-pa.clients6.google.com/v1/thumbnail"
            f"?cb_client=maps_sv.tactile&w=1024&h=640"
            f"&pitch={pitch:.1f}&panoid={st['panoid']}&yaw={yaw:.2f}&thumbfov={fov}"
        )
        tasks.append({
            "id": f"SV-{idx:04d}",
            "source": "Google Maps Street View",
            "seg": st["seg"],
            "street": st["street_label"],
            "panoid": st["panoid"],
            "lat": st["lat"],
            "lng": st["lng"],
            "yaw": round(yaw, 2),
            "pitch": pitch,
            "fov": fov,
            "angle_type": code,
            "rel_path": str(fpath.relative_to(ROOT)),
            "abs_path": fpath,
            "url": url,
        })
        idx += 1

def fetch_one(t):
    p = t["abs_path"]
    if p.is_file() and p.stat().st_size > 5000:
        return True, t, p.stat().st_size
    for attempt in range(3):
        try:
            req = urllib.request.Request(t["url"], headers={"User-Agent": UA, "Referer": "https://www.google.com/"})
            raw = urllib.request.urlopen(req, timeout=20).read()
            im = Image.open(io.BytesIO(raw)).convert("RGB")
            buf = io.BytesIO()
            im.save(buf, format="JPEG", quality=80, optimize=True)
            data = buf.getvalue()
            p.write_bytes(data)
            return True, t, len(data)
        except Exception as e:
            time.sleep(0.4 * (attempt + 1))
    return False, t, 0

ok = 0
fail = 0
total_bytes = 0
t0 = time.time()
records = []
with ThreadPoolExecutor(max_workers=10) as ex:
    futs = [ex.submit(fetch_one, t) for t in tasks]
    for i, f in enumerate(as_completed(futs), 1):
        success, t, sz = f.result()
        if success:
            ok += 1
            total_bytes += sz
            records.append(t)
        else:
            fail += 1
        if i % 100 == 0 or i == len(tasks):
            print(f"Progress {i}/{len(tasks)} | ok={ok} fail={fail} size={total_bytes/1e6:.1f} MB elapsed={time.time()-t0:.1f}s", flush=True)

# Also download Mapillary street-level images along Via d'Aragona & Via Ruggiero Vitrani
mly_dir = OUT_BASE / "07_APPLE_LOOKAROUND_E_MAPILLARY"
mly_dir.mkdir(parents=True, exist_ok=True)
mly_data = json.load(open(WORK / "mapillary_casardi.json")).get("data", [])
mly_ok = 0
for j, item in enumerate(mly_data, 1):
    lon, lat = item["geometry"]["coordinates"]
    # Keep images close to Via d'Aragona or Via Ruggiero Vitrani around the school
    if not (41.3168 <= lat <= 41.3183 and 16.2854 <= lon <= 16.2876):
        continue
    u = item.get("thumb_2048_url")
    if not u:
        continue
    fpath = mly_dir / f"MLY_{j:03d}_{item['id']}.jpg"
    try:
        req = urllib.request.Request(u, headers={"User-Agent": UA})
        raw = urllib.request.urlopen(req, timeout=20).read()
        im = Image.open(io.BytesIO(raw)).convert("RGB")
        im.thumbnail((1280, 960), Image.Resampling.LANCZOS)
        im.save(fpath, format="JPEG", quality=80, optimize=True)
        mly_ok += 1
        records.append({
            "id": f"MLY-{mly_ok:03d}",
            "source": "Mapillary",
            "seg": 7,
            "street": "Via Ferdinando I d'Aragona / Via Ruggiero Vitrani",
            "panoid": item["id"],
            "lat": lat,
            "lng": lon,
            "yaw": round(item.get("compass_angle", 0.0), 2),
            "pitch": 0.0,
            "fov": 90,
            "angle_type": "mapillary_street",
            "rel_path": str(fpath.relative_to(ROOT)),
            "url": f"https://www.mapillary.com/app/?pKey={item['id']}",
        })
    except Exception as e:
        pass

print(f"Mapillary saved: {mly_ok}")
records.sort(key=lambda r: r["id"])
open(WORK / "downloaded_sv_records.json", "w").write(json.dumps([{k: v for k, v in r.items() if k != "abs_path"} for r in records], indent=2))
print(f"TOTAL SAVED SO FAR: {len(records)}")
