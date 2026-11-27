#!/usr/bin/env python3
"""Collect >=500 verified Street View, Look Around, Mapillary, and Satellite images
walking the exact perimeter loop around Liceo Classico 'A. Casardi' (Via d'Aragona 100):
  1. Via Ferdinando I d'Aragona (~civ. 100 -> East corner)
  2. Via Ruggiero Vitrani (North -> South)
  3. Via Liberta (East -> West)
  4. Via Alfredo Casardi (South -> North)
  5. Via Ferdinando I d'Aragona (West corner -> back to ~civ. 100)
  + Satellite / Ortho views + Apple Look Around + Mapillary.
"""
import csv
import io
import json
import math
import os
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from PIL import Image

ROOT = Path("/home/user/raccoltacasardi")
WORK = ROOT / "99_WORK" / "maps_streetview"
OUT_BASE = ROOT / "01_SEDE_CENTRALE" / "RILIEVO_STREETVIEW_SATELLITE"
OUT_BASE.mkdir(parents=True, exist_ok=True)

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"

# Reference center of the school courtyard
LAT0, LON0 = 41.31742, 16.28654
M_LAT = 111060.0
M_LON = 111320.0 * math.cos(math.radians(LAT0))

def to_xy(lat, lon):
    return ((lon - LON0) * M_LON, (lat - LAT0) * M_LAT)

# Load exact school building walls from OSM to aim every camera accurately at the facade
osm = json.load(open(WORK / "osm_block.json"))
nodes = {e["id"]: (e["lat"], e["lon"]) for e in osm["elements"] if e["type"] == "node"}
ways = {e["id"]: e for e in osm["elements"] if e["type"] == "way"}

bldg_pts = [to_xy(*nodes[nid]) for nid in ways[45379408]["nodes"]] + \
           [to_xy(*nodes[nid]) for nid in ways[1432247006]["nodes"]]

def nearest_bldg_point(px, py):
    best_d2 = 1e18
    bx, by = 0.0, 0.0
    # Check vertices and segment midpoints of both school buildings
    for poly_id in (45379408, 1432247006):
        pts = [to_xy(*nodes[nid]) for nid in ways[poly_id]["nodes"]]
        for i in range(len(pts) - 1):
            x1, y1 = pts[i]
            x2, y2 = pts[i + 1]
            dx, dy = x2 - x1, y2 - y1
            L2 = dx * dx + dy * dy
            t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / L2))
            qx, qy = x1 + t * dx, y1 + t * dy
            d2 = (px - qx) ** 2 + (py - qy) ** 2
            if d2 < best_d2:
                best_d2 = d2
                bx, by = qx, qy
    return bx, by, math.sqrt(best_d2)

def bearing_deg(px, py, tx, ty):
    # Compass heading: 0 = North (+Y), 90 = East (+X), 180 = South (-Y), 270 = West (-X)
    ang = math.degrees(math.atan2(tx - px, ty - py)) % 360.0
    return ang

panos = json.load(open(WORK / "google_perimeter_panos.json"))

# Filter panos strictly on the 4 perimeter streets around the school lot (distance to school wall <= 28m)
ring_candidates = []
for p in panos:
    px, py = to_xy(p["lat"], p["lng"])
    bx, by, dist = nearest_bldg_point(px, py)
    if dist > 30.0:
        continue
    # Classify segment along the clockwise perimeter starting at Via d'Aragona #100 (x ~ 0, y > 28):
    # Seg 1: Via d'Aragona Partenza (North side, from entrance x >= -3 to East corner x <= 55, y > 20)
    # Seg 2: Via Ruggiero Vitrani (East side, x > 28, y from +25 down to -42)
    # Seg 3: Via Liberta (South side, y < -30, x from +45 to -48)
    # Seg 4: Via Alfredo Casardi (West side, x < -33, y from -38 up to +34)
    # Seg 5: Via d'Aragona Ritorno (North-West side, y > 24, x from -48 to -3)
    if py > 22.0 and px >= -3.0:
        seg = 1
        prog = px + 3.0  # West -> East
        folder = "01_VIA_D_ARAGONA_PARTENZA"
        street_label = "Via Ferdinando I d'Aragona (civ. 100 -> Est)"
    elif px > 28.0 and -34.0 <= py <= 22.0:
        seg = 2
        prog = 22.0 - py  # North -> South
        folder = "02_VIA_RUGGIERO_VITRANI"
        street_label = "Via Ruggiero Vitrani (Nord -> Sud)"
    elif py < -30.0:
        seg = 3
        prog = 45.0 - px  # East -> West
        folder = "03_VIA_LIBERTA"
        street_label = "Via Liberta (Est -> Ovest)"
    elif px < -32.0 and -30.0 <= py <= 26.0:
        seg = 4
        prog = py + 30.0  # South -> North
        folder = "04_VIA_ALFREDO_CASARDI"
        street_label = "Via Alfredo Casardi (Sud -> Nord)"
    elif py > 24.0 and px < -3.0:
        seg = 5
        prog = px + 50.0  # West corner -> back to entrance #100
        folder = "05_VIA_D_ARAGONA_RITORNO"
        street_label = "Via Ferdinando I d'Aragona (Ovest -> civ. 100)"
    else:
        continue

    yaw_school = bearing_deg(px, py, bx, by)
    ring_candidates.append({
        **p,
        "px": px, "py": py, "dist_m": round(dist, 2),
        "seg": seg, "prog": prog,
        "folder": folder, "street_label": street_label,
        "yaw_school": round(yaw_school, 2),
    })

ring_candidates.sort(key=lambda r: (r["seg"], r["prog"]))
print(f"Candidates on exact 4-street ring: {len(ring_candidates)}")
for s in range(1, 6):
    cnt = sum(1 for r in ring_candidates if r["seg"] == s)
    print(f"  Seg {s}: {cnt} panos")

# Spatially thin per segment so we get ~100 well-spaced stations (including multi-date views ~2.5m threshold)
selected = []
for s in range(1, 6):
    seg_list = [r for r in ring_candidates if r["seg"] == s]
    kept = []
    # Keep stations at least 2.2m apart; if dense, keep up to 24 per segment
    for r in seg_list:
        if all(math.hypot(r["px"] - k["px"], r["py"] - k["py"]) >= 2.2 for k in kept):
            kept.append(r)
    # If fewer than 18, relax spacing to 1.0m to capture alternate historical passes
    if len(kept) < 18:
        for r in seg_list:
            if r["panoid"] not in {k["panoid"] for k in kept}:
                if all(math.hypot(r["px"] - k["px"], r["py"] - k["py"]) >= 0.9 for k in kept):
                    kept.append(r)
                    if len(kept) >= 22:
                        break
    kept.sort(key=lambda r: r["prog"])
    print(f"  Selected seg {s}: {len(kept)} stations")
    selected.extend(kept[:24])

print(f"Total selected Google SV stations: {len(selected)} (x 5 angles = {len(selected)*5} views)")
open(WORK / "selected_ring_stations.json", "w").write(json.dumps(selected, indent=2))
