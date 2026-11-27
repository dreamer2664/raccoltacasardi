#!/usr/bin/env python3
"""Print the glTF PBR baseColorFactor of every material in a .glb file.

Used to prove that the exported GLB carries real colours (no white default
materials, which is what happens when Base Color is left linked to procedural
nodes and the exporter falls back to baseColorFactor = [1,1,1,1]).

Usage: python3 audit_glb_materials.py <file.glb>
"""
import json
import struct
import sys
from pathlib import Path

path = Path(sys.argv[1] if len(sys.argv) > 1 else "casardi_sede_centrale.glb")
with path.open("rb") as f:
    magic, version, total = struct.unpack("<4sII", f.read(12))
    assert magic == b"glTF" and version == 2, "not a GLB 2.0"
    chunk_len, chunk_type = struct.unpack("<II", f.read(8))
    assert chunk_type == 0x4E4F534A, "first chunk is not JSON"
    gltf = json.loads(f.read(chunk_len).decode("utf-8"))

mats = gltf.get("materials", [])
white = []
for m in mats:
    pbr = m.get("pbrMetallicRoughness", {})
    bcf = pbr.get("baseColorFactor", [1.0, 1.0, 1.0, 1.0])
    tex = "TEX" if pbr.get("baseColorTexture") else "   "
    if all(abs(c - 1.0) < 1e-6 for c in bcf[:3]):
        white.append(m["name"])
    print(f"{tex} {m['name']:<34} baseColorFactor={[round(c, 3) for c in bcf]} alphaMode={m.get('alphaMode', 'OPAQUE')}")

print("---")
print(f"materials={len(mats)}  images={len(gltf.get('images', []))}  textures={len(gltf.get('textures', []))}")
print(f"white (all-white baseColorFactor) = {len(white)}")
if white:
    print("  " + ", ".join(white))
