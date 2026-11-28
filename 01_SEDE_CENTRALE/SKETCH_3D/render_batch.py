#!/usr/bin/env python3
"""Renderizza PIU' viste nello stesso processo, riusando un solo BVH.

Con 29,6 M di triangoli la costruzione del BVH costa 2-3 minuti: farla una volta
sola per tutte le viste e' l'unico modo per chiudere la campagna in tempi sensati.

Uso:
    blender --background <blend> --python render_batch.py -- <vista1.png> [<vista2.png> ...]
    blender --background <blend> --python render_batch.py -- ALL
Variabili d'ambiente:
    RES=1440x900   SPP=48   VT=AgX   LK="AgX - Medium High Contrast"   EXP=0
    TAG=_prev     (suffisso aggiunto al nome del file)
"""
import json
import os
import sys
import time
from pathlib import Path

import bpy
from mathutils import Vector

OUT_DIR = Path(__file__).resolve().parent
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
views = json.loads((OUT_DIR / "views.json").read_text())
if not argv or argv[0] == "ALL":
    wanted = [v["file"] for v in views]
else:
    wanted = argv

res = os.environ.get("RES", "1440x900")
rx, ry = (int(x) for x in res.split("x"))
spp_env = int(os.environ.get("SPP", "0"))
tag = os.environ.get("TAG", "")

scene = bpy.context.scene
cam = scene.camera
cam.data.clip_start = 0.15
cam.data.clip_end = 600.0
scene.render.resolution_x = rx
scene.render.resolution_y = ry
scene.render.resolution_percentage = 100
scene.cycles.use_denoising = False
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.render.image_settings.compression = 15

# tempi: con 29,6 M di triangoli i rimbalzi costano moltissimo. 6 rimbalzi + campionamento
# adattivo dimezzano il tempo senza differenze visibili su un edificio.
scene.cycles.max_bounces = int(os.environ.get("BOUNCES", "6"))
scene.cycles.diffuse_bounces = 3
scene.cycles.glossy_bounces = 3
scene.cycles.transmission_bounces = 4
scene.cycles.transparent_max_bounces = 4
scene.cycles.volume_bounces = 0
scene.cycles.use_adaptive_sampling = True
scene.cycles.adaptive_threshold = float(os.environ.get("ADAPT", "0.015"))
scene.cycles.use_adaptive_sampling = True
scene.cycles.caustics_reflective = False
scene.cycles.caustics_refractive = False

if os.environ.get("VT"):
    scene.view_settings.view_transform = os.environ["VT"]
if os.environ.get("LK"):
    try:
        scene.view_settings.look = os.environ["LK"]
    except Exception as exc:
        print("look non applicato:", exc, flush=True)
if os.environ.get("EXP"):
    scene.view_settings.exposure = float(os.environ["EXP"])

print(f"device: {scene.cycles.device}, samples da vista, risoluzione {rx}x{ry}, "
      f"{len(wanted)} viste", flush=True)
t_all = time.time()
for name in wanted:
    view = next(v for v in views if v["file"] == name)
    cam.location = Vector(view["pos"])
    cam.data.lens = view["lens"]
    direction = Vector(view["target"]) - Vector(view["pos"])
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.cycles.samples = spp_env if spp_env > 0 else view["samples"]
    out = OUT_DIR / (tag + name if tag else name)
    scene.render.filepath = str(out)
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"OK {out.name}  {scene.cycles.samples} spp  {time.time() - t0:.0f}s", flush=True)

print(f"BATCH DONE in {(time.time() - t_all) / 60:.1f} min", flush=True)
