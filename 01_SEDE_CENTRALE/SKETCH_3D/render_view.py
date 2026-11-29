#!/usr/bin/env python3
"""Render ONE verification view from casardi_sede_centrale.blend.

Running each view in its own Blender process keeps the peak RAM of the 2 GB CPU
sandbox under control (the full in-process batch was OOM-killed).

Usage:
    blender --background casardi_sede_centrale.blend --python render_view.py -- <view_file.png> [samples]
"""
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector

OUT_DIR = Path(__file__).resolve().parent
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
if not argv:
    raise SystemExit("usage: ... -- <render_file.png> [samples]")

wanted = argv[0]
samples = int(argv[1]) if len(argv) > 1 else 0
res = argv[2] if len(argv) > 2 else ""

views = json.loads((OUT_DIR / "views.json").read_text())
view = next(v for v in views if v["file"] == wanted)

scene = bpy.context.scene
cam = scene.camera
cam.location = Vector(view["pos"])
cam.data.lens = view["lens"]
cam.data.clip_start = 0.15
cam.data.clip_end = 500.0
direction = Vector(view["target"]) - Vector(view["pos"])
cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

import os
if os.environ.get("VT"):
    scene.view_settings.view_transform = os.environ["VT"]
if os.environ.get("LK"):
    try:
        scene.view_settings.look = os.environ["LK"]
    except Exception:
        pass
if os.environ.get("EXP"):
    scene.view_settings.exposure = float(os.environ["EXP"])
if os.environ.get("OUT"):
    view = dict(view); view["file"] = os.environ["OUT"]

if res and "x" in res:
    _rx, _ry = res.split("x")
    scene.render.resolution_x, scene.render.resolution_y = int(_rx), int(_ry)
scene.cycles.samples = samples if samples > 0 else view["samples"]
# v5 note: the geometry is now ~5.4 M triangles, so the in-render OIDN denoiser no longer
# fits in this 2 GB box (peak RSS 1.62 GB -> OOM). We render raw and denoise in a second,
# tiny process (denoise_png.py) that only holds the final image.
scene.cycles.use_denoising = False
scene.render.filepath = str(OUT_DIR / wanted)
bpy.ops.render.render(write_still=True)
print("RENDERED", wanted, "samples", scene.cycles.samples)
