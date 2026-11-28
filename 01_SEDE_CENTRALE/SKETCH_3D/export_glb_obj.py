#!/usr/bin/env python3
"""Export GLB + OBJ/MTL from the saved .blend, in a dedicated process.

Why a separate script: with v5 the building carries >5 M triangles after the bevel
pass, and writing the GLB/OBJ needs its own ~1.4 GB of transient memory. Doing it
inside build_blender_casardi.py risked OOM-killing the build before the .blend was
saved. Here the .blend already exists, so a failure never loses the scene.

Usage:
    blender --background casardi_sede_centrale.blend --python export_glb_obj.py
"""
import os
from pathlib import Path

import bpy

OUT_DIR = Path(__file__).resolve().parent
glb_path = OUT_DIR / "casardi_sede_centrale.glb"
obj_path = OUT_DIR / "casardi_sede_centrale.obj"


def _unlink_procedural_inputs():
    """glTF/OBJ cannot carry procedural node graphs: linked Base Color would be
    exported as baseColorFactor [1,1,1,1] (pure white). The Principled defaults hold
    the exact same colour/roughness, so unlink, export, then restore."""
    removed = []
    for m in bpy.data.materials:
        if not m.use_nodes or m.node_tree is None:
            continue
        nt = m.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is None:
            continue
        for sock_name in ("Base Color", "Roughness", "Metallic", "Normal"):
            sock = bsdf.inputs.get(sock_name)
            if sock is not None and sock.is_linked:
                for link in list(sock.links):
                    removed.append((nt, link.from_socket, link.to_socket))
                    nt.links.remove(link)
    return removed


import os

removed = _unlink_procedural_inputs()
if os.environ.get("ONLY_OBJ") != "1":
    kw = dict(
        filepath=str(glb_path),
        export_format="GLB",
        export_apply=True,
        export_materials="EXPORT",
        export_cameras=False,
        export_lights=False,
    )
    draco = os.environ.get("DRACO", "1") == "1"
    if draco:
        # 25 M triangoli non stanno in <300 MB senza compressione: Draco quantizza
        # solo gli attributi (posizioni 14 bit, normali 10, UV 12), triangoli identici.
        kw.update(
            export_draco_mesh_compression_enable=True,
            export_draco_mesh_compression_level=6,
            export_draco_position_quantization=14,
            export_draco_normal_quantization=10,
            export_draco_texcoord_quantization=12,
        )
    bpy.ops.export_scene.gltf(**kw)
    print(f"GLB written{' (Draco)' if draco else ''}: {glb_path.name} "
          f"({glb_path.stat().st_size / 1e6:.2f} MB)", flush=True)
if os.environ.get("SKIP_OBJ") == "1":
    print("SKIP_OBJ=1 -> OBJ non scritto", flush=True)
    raise SystemExit(0)
bpy.ops.wm.obj_export(filepath=str(obj_path), export_materials=True)
print(f"OBJ written: {obj_path.name} ({obj_path.stat().st_size / 1e6:.2f} MB)", flush=True)

for nt, from_sock, to_sock in removed:
    nt.links.new(from_sock, to_sock)
print(f"EXPORT DONE with {len(removed)} procedural links flattened to flat PBR colours")
