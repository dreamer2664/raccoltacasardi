#!/usr/bin/env python3
"""Use Chromium to capture high-resolution Satellite views (Google Maps Satellite + Esri Ortho)
and Apple Look Around (lookmap.skzk.dev) screenshots walking all 4 facades."""
import io
import json
import math
import urllib.request
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path("/home/user/raccoltacasardi")
WORK = ROOT / "99_WORK" / "maps_streetview"
OUT_BASE = ROOT / "01_SEDE_CENTRALE" / "RILIEVO_STREETVIEW_SATELLITE"
SAT_DIR = OUT_BASE / "06_SATELLITE_E_ORTOFOTO"
ALA_DIR = OUT_BASE / "07_APPLE_LOOKAROUND_E_MAPILLARY"
SAT_DIR.mkdir(parents=True, exist_ok=True)
ALA_DIR.mkdir(parents=True, exist_ok=True)

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"

records = json.load(open(WORK / "downloaded_sv_records.json"))

# 1. Google Maps Satellite targets (clean zoomed views of roof, wings, courtyard, surroundings)
SAT_TARGETS = [
    ("SAT_01_overview_isolato",     41.31742, 16.28655, "130m", "Vista satellitare generale isolato Liceo Casardi"),
    ("SAT_02_zoom_intero_plesso",   41.31742, 16.28655,  "75m", "Vista satellitare ravvicinata intero plesso"),
    ("SAT_03_ala_nord_ingresso",    41.31769, 16.28653,  "48m", "Dettaglio tetto ala Nord, pronao ed esedra semicircolare"),
    ("SAT_04_esedra_e_cortile",     41.31746, 16.28651,  "48m", "Dettaglio esedra semicircolare e campi sportivi cortile"),
    ("SAT_05_ala_est_vitrani",      41.31738, 16.28692,  "52m", "Dettaglio copertura ala Est su Via Ruggiero Vitrani"),
    ("SAT_06_corpo_sud_palestra",   41.31719, 16.28653,  "50m", "Dettaglio copertura palestra/corpo Sud su Via Liberta (fotovoltaico)"),
    ("SAT_07_ala_ovest_casardi",    41.31742, 16.28612,  "52m", "Dettaglio copertura ala Ovest su Via Alfredo Casardi"),
    ("SAT_08_angolo_NE_aragona_vitrani", 41.31768, 16.28700, "45m", "Angolo Nord-Est Via d'Aragona / Via Ruggiero Vitrani"),
    ("SAT_09_angolo_SE_vitrani_liberta", 41.31709, 16.28695, "45m", "Angolo Sud-Est Via Ruggiero Vitrani / Via Liberta"),
    ("SAT_10_angolo_SW_liberta_casardi", 41.31714, 16.28608, "45m", "Angolo Sud-Ovest Via Liberta / Via Alfredo Casardi"),
    ("SAT_11_angolo_NW_casardi_aragona", 41.31772, 16.28610, "45m", "Angolo Nord-Ovest Via Alfredo Casardi / Via d'Aragona"),
]

# 2. Apple Look Around checkpoints walking clockwise around all 4 streets
ALA_TARGETS = [
    # Via d'Aragona Partenza (#100 -> East)
    ("ALA_01_aragona_ingresso_centro", 41.317845, 16.286560, 185, 6,  "Via Ferdinando I d'Aragona - Ingresso principale 100"),
    ("ALA_02_aragona_ingresso_alto",   41.317845, 16.286560, 185, 18, "Via Ferdinando I d'Aragona - Parte alta pilastri e loggia"),
    ("ALA_03_aragona_ala_est_1",       41.317825, 16.286780, 186, 8,  "Via Ferdinando I d'Aragona - Ala Est campate centrali"),
    ("ALA_04_aragona_ala_est_2",       41.317805, 16.287000, 195, 8,  "Via Ferdinando I d'Aragona - Ala Est verso Via Vitrani"),
    ("ALA_05_angolo_NE",               41.317780, 16.287180, 225, 8,  "Incrocio Via d'Aragona / Via Ruggiero Vitrani"),
    # Via Ruggiero Vitrani (North -> South)
    ("ALA_06_vitrani_nord",            41.317620, 16.287210, 264, 8,  "Via Ruggiero Vitrani - Tratto Nord facciata Est"),
    ("ALA_07_vitrani_centro_nord",     41.317480, 16.287190, 264, 8,  "Via Ruggiero Vitrani - Tratto Centro-Nord"),
    ("ALA_08_vitrani_centro_sud",      41.317330, 16.287160, 264, 8,  "Via Ruggiero Vitrani - Tratto Centro-Sud"),
    ("ALA_09_vitrani_sud",             41.317180, 16.287130, 266, 8,  "Via Ruggiero Vitrani - Tratto Sud e recinzione"),
    ("ALA_10_angolo_SE",               41.317030, 16.287090, 310, 8,  "Incrocio Via Ruggiero Vitrani / Via Liberta"),
    # Via Liberta (East -> West)
    ("ALA_11_liberta_est",             41.317030, 16.286860,   6, 8,  "Via Liberta - Lato Est verso palestra/cortile"),
    ("ALA_12_liberta_centro_est",      41.317055, 16.286660,   6, 8,  "Via Liberta - Corpo Sud / Palestra lato Est"),
    ("ALA_13_liberta_centro",          41.317075, 16.286480,   6, 9,  "Via Liberta - Corpo Sud / Palestra centro"),
    ("ALA_14_liberta_ovest",           41.317095, 16.286280,   6, 8,  "Via Liberta - Corpo Sud / Ala Ovest"),
    ("ALA_15_angolo_SW",               41.317115, 16.285950,  45, 8,  "Incrocio Via Liberta / Via Alfredo Casardi"),
    # Via Alfredo Casardi (South -> North)
    ("ALA_16_casardi_sud",             41.317240, 16.285855,  84, 8,  "Via Alfredo Casardi - Tratto Sud facciata Ovest"),
    ("ALA_17_casardi_centro_sud",      41.317380, 16.285870,  84, 8,  "Via Alfredo Casardi - Tratto Centro-Sud"),
    ("ALA_18_casardi_centro_nord",     41.317530, 16.285885,  84, 8,  "Via Alfredo Casardi - Tratto Centro-Nord"),
    ("ALA_19_casardi_nord",            41.317680, 16.285900,  86, 8,  "Via Alfredo Casardi - Tratto Nord"),
    ("ALA_20_angolo_NW",               41.317860, 16.285940, 135, 8,  "Incrocio Via Alfredo Casardi / Via d'Aragona"),
    # Via d'Aragona Ritorno (West -> #100)
    ("ALA_21_aragona_ala_ovest_1",     41.317865, 16.286150, 175, 8,  "Via Ferdinando I d'Aragona - Ala Ovest esterno"),
    ("ALA_22_aragona_ala_ovest_2",     41.317855, 16.286350, 182, 8,  "Via Ferdinando I d'Aragona - Ala Ovest verso pronao"),
]

with sync_playwright() as p:
    b = p.chromium.launch(
        executable_path="/usr/bin/chromium",
        headless=True,
        args=["--no-sandbox","--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader","--enable-webgl","--ignore-gpu-blocklist","--disable-blink-features=AutomationControlled"]
    )
    ctx = b.new_context(viewport={"width": 1600, "height": 1000}, user_agent=UA, locale="it-IT")
    page = ctx.new_page()

    # Capture Google Satellite views (hide search box/UI overlays via CSS for crystal-clear roof views)
    for code, lat, lng, dist, desc in SAT_TARGETS:
        url = f"https://www.google.com/maps/@{lat},{lng},{dist}/data=!3m1!1e3"
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=35000)
            page.wait_for_timeout(5500)
            page.add_style_tag(content="#omnibox-container, #assistive-chips, .app-viewcard-strip, .scene-footer-container, #watermark { display: none !important; }")
            page.wait_for_timeout(500)
            png_bytes = page.screenshot()
            im = Image.open(io.BytesIO(png_bytes)).convert("RGB")
            out_p = SAT_DIR / f"{code}.jpg"
            im.save(out_p, format="JPEG", quality=88, optimize=True)
            records.append({
                "id": code.replace("_", "-", 1)[:6],
                "source": "Google Maps Satellite (Chromium)",
                "seg": 6,
                "street": desc,
                "panoid": code,
                "lat": lat, "lng": lng, "yaw": 0.0, "pitch": -90.0, "fov": 0,
                "angle_type": "satellite_zenith",
                "rel_path": str(out_p.relative_to(ROOT)),
                "url": url,
            })
            print("Saved", out_p.name)
        except Exception as e:
            print("SAT err", code, e)

    # Capture Apple Look Around views via Lookmap
    for code, lat, lng, yaw, pitch, desc in ALA_TARGETS:
        url = f"https://lookmap.skzk.dev/#c=18/{lat}/{lng}&p={lat}/{lng}&a={yaw:.2f}/{pitch:.2f}"
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=35000)
            page.wait_for_timeout(4500)
            png_bytes = page.screenshot()
            im = Image.open(io.BytesIO(png_bytes)).convert("RGB")
            out_p = ALA_DIR / f"{code}.jpg"
            im.save(out_p, format="JPEG", quality=84, optimize=True)
            records.append({
                "id": code[:6].replace("_", "-"),
                "source": "Apple Maps Look Around (Lookmap/Chromium)",
                "seg": 7,
                "street": desc,
                "panoid": code,
                "lat": lat, "lng": lng, "yaw": yaw, "pitch": pitch, "fov": 75,
                "angle_type": "apple_look_around",
                "rel_path": str(out_p.relative_to(ROOT)),
                "url": url,
            })
            print("Saved", out_p.name)
        except Exception as e:
            print("ALA err", code, e)

    b.close()

# Also stitch Esri World Imagery zoom-19 ortho mosaic directly over the block
def deg2num(lat_deg, lon_deg, zoom):
    lat_rad = math.radians(lat_deg)
    n = 2.0 ** zoom
    xtile = int((lon_deg + 180.0) / 360.0 * n)
    ytile = int((1.0 - math.asinh(math.tan(lat_rad)) / math.pi) / 2.0 * n)
    return xtile, ytile

z = 19
cx, cy = deg2num(41.31742, 16.28655, z)
mosaic = Image.new("RGB", (256 * 3, 256 * 3))
esri_ok = True
for dx in (-1, 0, 1):
    for dy in (-1, 0, 1):
        u = f"https://services.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{cy+dy}/{cx+dx}"
        try:
            req = urllib.request.Request(u, headers={"User-Agent": UA})
            tile = Image.open(io.BytesIO(urllib.request.urlopen(req, timeout=15).read())).convert("RGB")
            mosaic.paste(tile, ((dx + 1) * 256, (dy + 1) * 256))
        except Exception:
            esri_ok = False
if esri_ok:
    ep = SAT_DIR / "SAT_12_esri_world_imagery_z19.jpg"
    mosaic.save(ep, format="JPEG", quality=90)
    records.append({
        "id": "SAT-12",
        "source": "Esri World Imagery",
        "seg": 6,
        "street": "Ortofoto Esri World Imagery z19 isolato Casardi",
        "panoid": "esri_z19",
        "lat": 41.31742, "lng": 16.28655, "yaw": 0.0, "pitch": -90.0, "fov": 0,
        "angle_type": "satellite_ortho",
        "rel_path": str(ep.relative_to(ROOT)),
        "url": "https://services.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer",
    })
    print("Saved", ep.name)

open(WORK / "all_map_survey_records.json", "w").write(json.dumps(records, indent=2))
print(f"FINAL MAP/SV SURVEY DATASET COUNT: {len(records)}")
