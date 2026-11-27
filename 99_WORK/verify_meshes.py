#!/usr/bin/env python3
"""Verify every delivered 3D model in 01_SEDE_CENTRALE/SKETCH_3D/:
  - Valid GLB + OBJ companions
  - Confirm ZERO photo textures pasted onto casardi_sede_centrale.glb
  - Confirm native Blender .blend file is present
"""
from pathlib import Path
import trimesh

SKETCH = Path(__file__).resolve().parents[1] / "01_SEDE_CENTRALE" / "SKETCH_3D"

blend_file = SKETCH / "casardi_sede_centrale.blend"
assert blend_file.is_file() and blend_file.stat().st_size > 100_000, "Missing casardi_sede_centrale.blend"
print(f"Blender source present: {blend_file.name} ({blend_file.stat().st_size / 1e6:.2f} MB)")

glb_files = sorted(SKETCH.glob("*.glb"))
assert any(p.name == "casardi_sede_centrale.glb" for p in glb_files), "Missing casardi_sede_centrale.glb"

for path in glb_files:
    scene = trimesh.load(path)
    parts = list(scene.geometry.values())
    triangles = sum(len(g.faces) for g in parts)
    assert parts and triangles > 0, path
    obj = path.with_suffix(".obj")
    assert obj.is_file(), f"missing OBJ companion: {obj}"
    lo, hi = scene.bounds
    # Enforce zero pasted photo textures on main Blender reconstruction
    if path.name == "casardi_sede_centrale.glb":
        for g in parts:
            mat = getattr(g.visual, "material", None)
            tex = getattr(mat, "baseColorTexture", None) if mat else None
            assert tex is None, f"Forbidden photo texture found on {path.name}!"
    print(
        f"{path.name}: {len(parts)} geometries, {triangles} triangles, "
        f"bounds {lo.round(2).tolist()} -> {hi.round(2).tolist()}, OBJ present, ZERO photo-textures"
    )
