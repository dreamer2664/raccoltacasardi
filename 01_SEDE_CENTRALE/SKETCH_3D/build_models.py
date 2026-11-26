#!/usr/bin/env python3
"""Build real 3D meshes (GLB/OBJ) from the verified Casardi facade and tentative interiors.

Coordinate system: X horizontal, Z vertical, Y depth (front of building faces -Y).
Unit: U = width of the central bay = 100 model units. Absolute scale is UNKNOWN.
Depth D is a declared hypothesis, not a measured value.
"""
from pathlib import Path
import numpy as np
import trimesh
from shapely.geometry import Polygon
from trimesh.transformations import rotation_matrix, translation_matrix

OUT = Path(__file__).parent
D = 120.0  # NOMINAL/unverified depth
COL = {
    "stone": [0.82, 0.81, 0.79, 1],
    "wall": [0.94, 0.88, 0.76, 1],
    "red": [0.66, 0.18, 0.18, 1],
    "glass": [0.66, 0.82, 0.94, 1],
    "wood": [0.36, 0.22, 0.14, 1],
    "metal": [0.45, 0.48, 0.52, 1],
    "flag_it": [0.00, 0.55, 0.25, 1],
    "flag_eu": [0.10, 0.25, 0.65, 1],
    "desk": [0.98, 0.78, 0.32, 1],
    "screen": [0.10, 0.15, 0.35, 1],
}


def paint(mesh, color):
    arr = np.array(COL[color], dtype=float)
    if arr.max() <= 1.0:
        arr = arr * 255.0
    arr = arr.astype(np.uint8)
    mesh.visual = trimesh.visual.ColorVisuals(
        mesh=mesh, face_colors=np.tile(arr, (len(mesh.faces), 1)))
    return mesh


def box(name, x0, x1, y0, y1, z0, z1, color):
    m = trimesh.creation.box(extents=(x1 - x0, y1 - y0, z1 - z0))
    m.apply_translation(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    m.name = name
    return paint(m, color)


def prism_xz(name, profile, y0, y1, color):
    """Extrude a polygon defined in the X-Z plane along Y."""
    poly = Polygon([(x, z) for x, z in profile])
    m = trimesh.creation.extrude_polygon(poly, height=y1 - y0)
    m.apply_transform(rotation_matrix(np.pi / 2, [1, 0, 0]))
    m.apply_translation((0, y1, 0))
    m.name = name
    return paint(m, color)


def window(name, x0, x1, z0, z1, y, color="glass"):
    parts = [box(name + "_glass", x0, x1, y - 0.6, y, z0, z1, color)]
    t = 2.0
    parts.append(box(name + "_frame_v", (x0 + x1) / 2 - t / 2, (x0 + x1) / 2 + t / 2,
                     y - 1.2, y + 0.4, z0, z1, "wall"))
    parts.append(box(name + "_frame_h", x0, x1, y - 1.2, y + 0.4,
                     (z0 + z1) / 2 - t / 2, (z0 + z1) / 2 + t / 2, "wall"))
    return parts


def build_facade(depth=D, front_only=False):
    parts = []
    dep = 1.0 if front_only else depth
    # wings (verified: two levels of windows, red fascia)
    parts.append(box("left_wing", -270, -190, 0, dep, 0, 253, "wall"))
    parts.append(box("right_wing", 190, 270, 0, dep, 0, 253, "wall"))
    # piers with chamfered/rounded tops (verified in E1,E2,E3,E4,E6)
    parts.append(prism_xz("left_pier",
                          [(-190, 0), (-50, 0), (-50, 265), (-62, 290), (-178, 290), (-190, 265)],
                          0, dep, "stone"))
    parts.append(prism_xz("right_pier",
                          [(50, 0), (190, 0), (190, 265), (178, 290), (62, 290), (50, 265)],
                          0, dep, "stone"))
    # recessed central bay
    parts.append(box("central_recess", -50, 50, -12, dep, 0, 253, "stone"))
    # red fascia
    parts.append(box("red_fascia_left", -270, -190, -0.9, 0.2, 235, 253, "red"))
    parts.append(box("red_fascia_right", 190, 270, -0.9, 0.2, 235, 253, "red"))
    # roof slab (top profile unverified)
    parts.append(box("roof_slab", -270, 270, -12, dep, 253, 260, "metal"))
    # wing windows
    for x0, x1, nm in [(-255, -185, "left_upper"), (-255, -185, "left_lower"),
                       (185, 255, "right_upper"), (185, 255, "right_lower")]:
        z0, z1 = (145, 210) if "upper" in nm else (20, 85)
        parts.extend(window("win_" + nm, x0, x1, z0, z1, 0))
    # balcony, window, flags
    parts.append(box("balcony_slab", -55, 55, -22, 6, 152, 160, "stone"))
    parts.extend(window("balcony_window", -40, 40, 160, 205, -12))
    for x in (-30, -15, 0, 15, 30):
        parts.append(box("railing_%d" % x, x - 1, x + 1, -22, -20, 152, 178, "metal"))
    parts.append(box("flag_italy", -18, -10, -14, -13, 168, 200, "flag_it"))
    parts.append(box("flag_eu", -7, 1, -14, -13, 168, 202, "flag_eu"))
    # entrance and plaque
    parts.append(box("entrance_recess", -45, 45, -13, -11.5, 0, 152, "wall"))
    parts.append(box("wooden_door", -40, 40, -13.2, -12.5, 0, 100, "wood"))
    parts.append(box("door_plaque", -24, 24, -13.5, -13.2, 84, 96, "wall"))
    parts.append(box("door_glass_L", -32, -3, -13.6, -13.2, 8, 40, "glass"))
    parts.append(box("door_glass_R", 3, 32, -13.6, -13.2, 8, 40, "glass"))
    # steps (only their existence is verified)
    if not front_only:
        parts.append(box("step_1", -50, 50, -26, -13, -7, 0, "stone"))
        parts.append(box("step_2", -55, 55, -39, -26, -14, -7, "stone"))
        parts.append(box("step_3", -60, 60, -52, -39, -21, -14, "stone"))
    return trimesh.Scene(parts)


def build_lab():
    parts = [box("floor", 0, 500, 0, 350, 0, 6, "wall"),
             box("back_wall", 0, 500, 0, 6, 0, 300, "wall"),
             box("left_wall", 0, 6, 0, 350, 0, 300, "wall"),
             box("right_wall", 494, 500, 0, 350, 0, 300, "wall")]
    parts.extend(window("lab_window", 60, 220, 150, 260, 7))
    for row, y in enumerate((140, 250)):
        for col, x in enumerate((70, 210, 350)):
            parts.append(box(f"desk_{row}_{col}", x, x + 110, y, y + 60, 70, 76, "desk"))
            parts.append(box(f"monitor_{row}_{col}", x + 30, x + 75, y + 10, y + 16, 76, 108, "screen"))
    return trimesh.Scene(parts)


def build_hall():
    parts = [box("floor", 0, 600, 0, 400, 0, 6, "wall"),
             box("back_wall", 0, 600, 0, 6, 0, 320, "wall"),
             box("left_wall", 0, 6, 0, 400, 0, 320, "wall"),
             box("right_wall", 594, 600, 0, 400, 0, 320, "wall")]
    for i, (x0, x1) in enumerate(((60, 200), (230, 370), (400, 540))):
        parts.extend(window(f"hall_window_{i}", x0, x1, 160, 280, 7))
    parts.append(box("long_table", 90, 510, 180, 280, 72, 78, "desk"))
    for i, x in enumerate(range(120, 500, 60)):
        parts.append(box(f"chair_{i}", x, x + 34, 130, 165, 36, 72, "wood"))
    return trimesh.Scene(parts)


def save(scene, stem):
    scene.export(str(OUT / (stem + ".glb")))
    scene.export(str(OUT / (stem + ".obj")))
    print("wrote", stem, "geometries:", len(scene.geometry), "triangles:",
          sum(len(g.faces) for g in scene.geometry.values()))


def render(scene, path, yaw=0.0, pitch=0.0):
    """Small software renderer: orthographic projection from the verified -Y front."""
    from PIL import Image, ImageDraw

    W, H = 1400, 950
    cy, cx = H / 2, W / 2
    tris = []
    for g in scene.geometry.values():
        col = g.visual.face_colors[0][:3].astype(float)
        for f in g.faces:
            v = g.vertices[f].astype(float)
            # yaw about Z, then pitch about X
            a = np.radians(yaw)
            Ry = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
            b = np.radians(pitch)
            Rx = np.array([[1, 0, 0], [0, np.cos(b), -np.sin(b)], [0, np.sin(b), np.cos(b)]])
            v = v @ Ry.T @ Rx.T
            n = np.cross(v[1] - v[0], v[2] - v[0])
            nn = np.linalg.norm(n)
            if nn == 0:
                continue
            n /= nn
            light = np.array([-0.25, -0.7, 0.65])
            light /= np.linalg.norm(light)
            sh = 0.55 + 0.45 * abs(np.dot(n, light))
            tris.append((v, col * sh, float(v[:, 1].mean())))

    allv = np.vstack([t[0] for t in tris])
    span_x = np.ptp(allv[:, 0]) or 1
    span_z = np.ptp(allv[:, 2]) or 1
    scale = min((W - 140) / span_x, (H - 140) / span_z)

    xmid = (allv[:, 0].min() + allv[:, 0].max()) / 2
    zmid = (allv[:, 2].min() + allv[:, 2].max()) / 2

    def proj(pt):
        return (int(cx + (pt[0] - xmid) * scale), int(cy - (pt[2] - zmid) * scale))

    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    for v, col, depth in sorted(tris, key=lambda t: -t[2]):
        pts = [proj(p) for p in v]
        d.polygon(pts, fill=tuple(int(min(255, max(0, c))) for c in col))
    img.save(path)
    print("rendered", path, "triangles", len(tris))


if __name__ == "__main__":
    f = build_facade()
    save(f, "facade_verified_front_plus_nominal_depth")
    render(f, OUT / "facade_3d_preview.png", yaw=0, pitch=0)
    f0 = build_facade(front_only=True)
    save(f0, "facade_verified_front_plane")
    save(build_lab(), "interior_lab_hypothesis")
    save(build_hall(), "interior_hall_hypothesis")
