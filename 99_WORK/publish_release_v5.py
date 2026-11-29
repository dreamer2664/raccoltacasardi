#!/usr/bin/env python3
"""Create the GitHub Release v5.0 and upload the v5 deliverables as release assets.

Reads the PAT from /home/user/.secrets/github_pat (never committed).
Usage: python3 99_WORK/publish_release_v5.py
"""
import json
import mimetypes
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

REPO = "dreamer2664/raccoltacasardi"
TAG = "v5.0"
PAT = Path("/home/user/.secrets/github_pat").read_text().strip()
SKETCH = Path("/home/user/raccoltacasardi/01_SEDE_CENTRALE/SKETCH_3D")
ASSETS = Path("/home/user/.release_assets")

FILES = [
    (SKETCH / "casardi_sede_centrale.glb", "MODELLO COMPLETO — glTF 2.0 binario, 6.375.184 triangoli (5.423.890 la sola scuola), 58 materiali PBR procedurali, zero texture fotografiche"),
    (SKETCH / "casardi_sede_centrale.blend", "SCENA NATIVA Blender 4.3.2 — materiali procedurali, cielo Nishita, sole fisico, camera e compositing; colori visibili anche in viewport"),
    (ASSETS / "casardi_sede_centrale_obj_mtl.zip", "OBJ + MTL per software CAD/3D esterni"),
    (ASSETS / "casardi_v5_render_10viste.zip", "10 render di verifica Cycles 1440x900 (64 spp esterni, 32 spp interni, denoise OIDN)"),
    (ASSETS / "casardi_v5_anteprima.png", "Anteprima del prospetto principale su Via Ferdinando I d'Aragona"),
]

BODY = """## v5 — «passata di realismo»: **5.423.890 triangoli per il solo edificio scolastico**

Revisione millimetrica di ogni componente del Liceo "A. Casardi" (Barletta): nessun triangolo
aggiunto a riempimento, solo dettaglio costruttivo reale ricavato dalle 646 viste Street View /
satellitari del rilievo. **Zero foto o texture fotografiche incollate**: solo geometria e
materiali procedurali.

### Contabilità verificata

| Gruppo | Vertici | Facce | Triangoli |
|---|---|---|---|
| **SCUOLA** (edificio) | 2.804.918 | 2.648.977 | **5.423.890** |
| CONTESTO (alberi, auto, strade, isolati) | 491.868 | 544.567 | 951.294 |
| Totale scena | 3.296.786 | 3.193.544 | 6.375.184 |

Obiettivo 5.000.000 **superato di 423.890 triangoli** (+8,5%) contando solo l'edificio.

### Cosa è stato aggiunto (tutto geometria vera)

- **Cornicione modanato** su tutto il perimetro: profilo a 14 punti (gola, pianetto, cavetto,
  corona) estruso **in blocchi di pietra separati con giunti aperti di 16 mm**, come si costruisce
  davvero; **dentelli singoli** sotto la corona (uno ogni 245 mm); **copertina modanata** dei parapetti.
- **Bugne angolari** alternate lunghe/corte su ogni cantonale, **marcapiano modanato** in blocchi.
- **Architravi in travertino** su ogni finestra (due stipiti + architrave superiore, in blocchi),
  **davanzali modanati con gola** e **mensole tornite**, gocciolatoio, cimasa e chiave di volta.
- **Serramenti**: tapparella a lamelle **curve** estrose con guide, barra inferiore e maniglia;
  fermavetri perimetrali; asta cremonese; **3 cerniere per anta**.
- **Arredi scolastici reali**: banco a due posti (piano modanato, bordo, gambe, traversi,
  frangivista, portacarte, cassetto con maniglia), sedia con gambe tornite e schienale a tre doghe,
  termosifone a 26 alette con valvola, libreria a cinque ripiani con libri, postazioni informatiche complete.

### Verifiche

- `99_WORK/verify_meshes.py` → **exit 0**, contratto v5: fallisce se la scuola scende sotto 5.000.000 triangoli.
- `99_WORK/audit_glb_materials.py` → **58 materiali, 0 materiali bianchi, 0 immagini, 0 texture**.
- 10 render Cycles rigenerati dalla scena v5 (nessun render riciclato dalle versioni precedenti).

### Note tecniche

- Con ~6,4 M triangoli il denoiser *dentro* il render non entra più nei 2 GB della macchina di
  build: le immagini vengono rese grezze e denoisate da `denoise_png.py` in un processo separato.
- L'export GLB/OBJ richiede ~1,4 GB transienti: il build salva prima il `.blend`, poi
  `export_glb_obj.py` esporta da un processo dedicato.
- I binari superano il limite GitHub di 100 MB per file: **non sono versionati in Git**, sono qui
  come asset della release.
"""


def api(method, url, data=None, headers=None, stream_file=None):
    h = {"Authorization": f"Bearer {PAT}", "Accept": "application/vnd.github+json",
         "User-Agent": "casardi-v5-publisher"}
    if headers:
        h.update(headers)
    body = data
    if stream_file is not None:
        body = open(stream_file, "rb")
    req = urllib.request.Request(url, data=body, headers=h, method=method)
    with urllib.request.urlopen(req, timeout=1800) as r:
        return json.loads(r.read().decode())


def main():
    # 1. release
    try:
        rel = api("POST", f"https://api.github.com/repos/{REPO}/releases",
                  data=json.dumps({"tag_name": TAG, "name": "v5.0 — passata di realismo (5.423.890 triangoli scuola)",
                                   "body": BODY, "target_commitish": "main", "draft": False,
                                   "prerelease": False}).encode())
        print("release created:", rel["id"], rel["html_url"], flush=True)
        rel_id = rel["id"]
    except urllib.error.HTTPError as e:
        msg = e.read().decode()
        print("release creation failed:", e.code, msg[:400], flush=True)
        if e.code == 422 and "already_exists" in msg:
            rel = api("GET", f"https://api.github.com/repos/{REPO}/releases/tags/{TAG}")
            rel_id = rel["id"]
            print("reusing existing release", rel_id, flush=True)
        else:
            sys.exit(1)

    existing = {a["name"] for a in api("GET", f"https://api.github.com/repos/{REPO}/releases/{rel_id}/assets")}
    for path, label in FILES:
        if path.name in existing:
            print("already uploaded:", path.name, flush=True)
            continue
        size = path.stat().st_size
        ctype = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        print(f"uploading {path.name} ({size / 1e6:.1f} MB)...", flush=True)
        t0 = time.time()
        try:
            out = api("POST",
                      f"https://uploads.github.com/repos/{REPO}/releases/{rel_id}/assets?name={path.name}",
                      headers={"Content-Type": ctype, "Content-Length": str(size)},
                      stream_file=path)
            print(f"  ok {out['name']} {out['size']} bytes in {time.time() - t0:.1f}s -> {out['browser_download_url']}", flush=True)
        except urllib.error.HTTPError as e:
            print("  FAILED", e.code, e.read().decode()[:400], flush=True)
        time.sleep(2)


if __name__ == "__main__":
    main()
