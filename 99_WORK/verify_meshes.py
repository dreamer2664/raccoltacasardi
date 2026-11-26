#!/usr/bin/env python3
"""Reopen every delivered 3D mesh and report geometry counts and bounds."""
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
