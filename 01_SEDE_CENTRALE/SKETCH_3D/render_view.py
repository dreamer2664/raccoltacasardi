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

scene.cycles.samples = samples if samples > 0 else view["samples"]
scene.render.filepath = str(OUT_DIR / wanted)
bpy.ops.render.render(write_still=True)
print("RENDERED", wanted, "samples", scene.cycles.samples)
