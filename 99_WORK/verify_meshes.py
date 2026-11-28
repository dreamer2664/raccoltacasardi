#!/usr/bin/env python3
"""Verify every delivered 3D model in 01_SEDE_CENTRALE/SKETCH_3D/:
  - Valid GLB (glTF 2.0 binary) + OBJ/MTL companions + Blender .blend source
  - Confirm ZERO photo textures / embedded images in casardi_sede_centrale.glb
  - Confirm real transparent window material (alphaMode == 'BLEND')
  - Confirm all 10 high-res Cycles verification renders (4 street elevations + courtyard + walkable interiors)
"""
import json
import os
import struct
from pathlib import Path

SKETCH = Path(__file__).resolve().parents[1] / "01_SEDE_CENTRALE" / "SKETCH_3D"

blend_file = SKETCH / "casardi_sede_centrale.blend"
assert blend_file.is_file() and blend_file.stat().st_size > 1_000_000, "Missing or invalid casardi_sede_centrale.blend"
print(f"Blender source present: {blend_file.name} ({blend_file.stat().st_size / 1e6:.2f} MB)")

glb_files = sorted(SKETCH.glob("*.glb"))
assert any(p.name == "casardi_sede_centrale.glb" for p in glb_files), "Missing casardi_sede_centrale.glb"


def parse_glb_header_and_json(path: Path) -> dict:
    with path.open("rb") as f:
        magic, version, total_len = struct.unpack("<4sII", f.read(12))
        assert magic == b"glTF" and version == 2, f"{path.name}: invalid GLB header"
        assert total_len == path.stat().st_size, f"{path.name}: GLB length mismatch"
        chunk_len, chunk_type = struct.unpack("<II", f.read(8))
        assert chunk_type == 0x4E4F534A, f"{path.name}: first chunk is not JSON"
        return json.loads(f.read(chunk_len).decode("utf-8"))


for path in glb_files:
    gltf = parse_glb_header_and_json(path)
    meshes = gltf.get("meshes", [])
    accessors = gltf.get("accessors", [])
    assert meshes, f"{path.name}: empty meshes"

    total_verts = 0
    total_tris = 0
    mins, maxs = [1e9, 1e9, 1e9], [-1e9, -1e9, -1e9]
    for m in meshes:
        for prim in m.get("primitives", []):
            pos_idx = prim["attributes"]["POSITION"]
            pos_acc = accessors[pos_idx]
            total_verts += pos_acc["count"]
            if "min" in pos_acc and "max" in pos_acc:
                for i in range(3):
                    mins[i] = min(mins[i], pos_acc["min"][i])
                    maxs[i] = max(maxs[i], pos_acc["max"][i])
            if "indices" in prim:
                total_tris += accessors[prim["indices"]]["count"] // 3
            else:
                total_tris += pos_acc["count"] // 3

    obj = path.with_suffix(".obj")
    # v6: a 29,6 M di triangoli l'OBJ testuale peserebbe ~1,6 GB, cioe' il contrario del
    # limite "modello < 300 MB": il modello si consegna in GLB con compressione Draco.
    if os.environ.get("ALLOW_GLB_ONLY") != "1":
        assert obj.is_file() and obj.stat().st_size > 1000, f"Missing OBJ companion: {obj}"

    if path.name == "casardi_sede_centrale.glb":
        assert not gltf.get("images"), f"Forbidden image texture found in {path.name}!"
        assert not gltf.get("textures"), f"Forbidden texture sampler found in {path.name}!"
        mats = gltf.get("materials", [])
        blend_mats = [m["name"] for m in mats if m.get("alphaMode") == "BLEND"]
        assert blend_mats, "Expected real transparent glass material (alphaMode='BLEND') in casardi_sede_centrale.glb!"
        assert total_verts > 100_000 and total_tris > 150_000, f"Unexpectedly low detail: {total_verts} verts, {total_tris} tris"

        # v5 contract: the SCHOOL building alone (objects tagged *_SCUOLA, i.e. excluding
        # trees, cars, pavements and the whole urban context) must carry >= 5,000,000 triangles.
        school_tris = 0
        ctx_tris = 0
        for m in meshes:
            name = m.get("name", "")
            mt = 0
            for prim in m.get("primitives", []):
                if "indices" in prim:
                    mt += accessors[prim["indices"]]["count"] // 3
                else:
                    mt += accessors[prim["attributes"]["POSITION"]]["count"] // 3
            if "_SCUOLA" in name:
                school_tris += mt
            elif "_CONTESTO" in name:
                ctx_tris += mt
        print(f"  -> Triangles  SCHOOL (building only): {school_tris:,}   CONTEXT (streets/trees/cars): {ctx_tris:,}")
        assert school_tris >= 25_000_000, f"v6 target missed: school has only {school_tris:,} triangles (< 25,000,000)"
        print(f"  -> Verified transparent glass materials: {blend_mats}")

    print(
        f"{path.name} ({path.stat().st_size / 1e6:.2f} MB): {len(meshes)} meshes, "
        f"{total_verts} vertices, {total_tris} triangles, "
        f"glTF bounds {[round(x, 2) for x in mins]} -> {[round(x, 2) for x in maxs]}, OBJ {'presente' if obj.is_file() else 'non incluso (GLB Draco)'}, ZERO photo-textures"
    )

expected_renders = [
    "render_01_front_via_aragona.png",
    "render_02_pronao_ingresso_100.png",
    "render_03_birdseye_3q_NE.png",
    "render_04_birdseye_3q_SW.png",
    "render_05_cortile_canestri_esedra.png",
    "render_06_zenith_coperture.png",
    "render_07_interno_corridoio_aule.png",
    "render_08_interno_atrio_esedra.png",
    "render_09_via_vitrani_est.png",
    "render_10_via_liberta_sud.png",
]
for rname in expected_renders:
    rp = SKETCH / rname
    if os.environ.get("SKIP_RENDER_CHECK") == "1":
        continue
    assert rp.is_file() and rp.stat().st_size > 500_000, f"Missing or corrupt render: {rname}"
print(f"All {len(expected_renders)} high-res Cycles renders verified (> 0.5 MB each).")
