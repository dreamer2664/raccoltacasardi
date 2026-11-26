#!/usr/bin/env python3
"""Reopen every delivered 3D mesh and report geometry counts and bounds.

Also verifies that the textured facade has its OBJ material and texture PNG.
"""
from pathlib import Path
import trimesh

SKETCH = Path(__file__).resolve().parents[1] / "01_SEDE_CENTRALE" / "SKETCH_3D"
for path in sorted(SKETCH.glob("*.glb")):
    scene = trimesh.load(path)
    parts = list(scene.geometry.values())
    triangles = sum(len(g.faces) for g in parts)
    assert parts and triangles > 0, path
    obj = path.with_suffix(".obj")
    assert obj.is_file(), f"missing OBJ companion: {obj}"
    lo, hi = scene.bounds
    print(f"{path.name}: {len(parts)} geometries, {triangles} triangles, "
          f"bounds {lo.round(1).tolist()} -> {hi.round(1).tolist()}, OBJ present")
    if "photo_textured" in path.name:
        mtl = path.with_suffix(".mtl")
        tex = SKETCH / "material_0.png"
        assert mtl.is_file() and tex.is_file(), "textured OBJ missing MTL or PNG"
        assert "map_Kd material_0.png" in mtl.read_text(encoding="utf-8")
        print("  textured OBJ: MTL and material_0.png present")
