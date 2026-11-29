#!/usr/bin/env python3
"""Interior mesh hypotheses for the Casardi archive, corrected against the accepted photos.

These are NOT verified reconstructions.  Each interior is based on a single
accepted photograph, so dimensions, furniture counts and room extents remain
explicit hypotheses (see 08_REPORT/mesh_3d_manifest.md).  No connection to the
facade is asserted.

Evidence:
  * CAS-0062/0063 (two crops of the same photo): blue round tables, laptops,
    blue chairs, dark green partition walls, projection screen.
  * CAS-0074: orchestra rehearsal hall, tall multi-pane windows, whiteboard,
    cabinets, rows of chairs and music stands.

Coordinate system: X horizontal, Z vertical, Y depth.  Rooms are open toward
+Y so the interior is viewed from yaw=180 in the preview renderer.
"""
from pathlib import Path
import numpy as np
import trimesh

OUT = Path(__file__).parent
COL = {
    "floor": (205, 205, 200, 255),
    "wall": (232, 230, 220, 255),
    "partition": (68, 78, 80, 255),
    "trim": (218, 222, 220, 255),
    "blue": (35, 95, 205, 255),
    "blue_dark": (24, 66, 150, 255),
    "black": (28, 30, 34, 255),
    "screen": (244, 244, 236, 255),
    "glass": (198, 222, 232, 255),
    "wood": (176, 138, 88, 255),
    "metal": (150, 154, 158, 255),
    "cabinet": (108, 114, 110, 255),
}


def paint(mesh, color):
    arr = np.array(COL[color], dtype=np.uint8)
    mesh.visual = trimesh.visual.ColorVisuals(
        mesh=mesh, face_colors=np.tile(arr, (len(mesh.faces), 1)))
    return mesh


def box(name, x0, x1, y0, y1, z0, z1, color):
    m = trimesh.creation.box(extents=(x1-x0, y1-y0, z1-z0))
    m.apply_translation(((x0+x1)/2, (y0+y1)/2, (z0+z1)/2))
    m.name = name
    return paint(m, color)


def cyl(name, center, radius, height, color, sections=32):
    m = trimesh.creation.cylinder(radius=radius, height=height, sections=sections)
    m.apply_translation(center)
    m.name = name
    return paint(m, color)


def chair(name, x, y, z=0, color="blue"):
    parts = [box(name+"_seat", x-18, x+18, y-18, y+18, z+44, z+50, color),
             box(name+"_back", x-18, x+18, y+14, y+20, z+50, z+92, color)]
    for dx in (-14, 14):
        for dy in (-14, 14):
            parts.append(box(name+"_leg", x+dx-2, x+dx+2, y+dy-2, y+dy+2, z, z+44, "metal"))
    return parts


def laptop(name, x, y, z, angle=0.0):
    # base and upright lid, rotated about Z to face the table centre
    base = box(name+"_base", x-22, x+22, y-15, y+15, z+2, z+7, "black")
    lid = box(name+"_lid", x-22, x+22, y+12, y+17, z+7, z+45, "black")
    m = trimesh.util.concatenate([base, lid])
    a = np.radians(angle)
    T = np.array([[np.cos(a), -np.sin(a), 0, 0], [np.sin(a), np.cos(a), 0, 0],
                  [0, 0, 1, 0], [0, 0, 0, 1]])
    c = np.array([x, y, z], float)
    m.apply_translation(-c)
    m.apply_transform(T)
    m.apply_translation(c)
    m.name = name
    return m


def music_stand(name, x, y):
    parts = [box(name+"_top", x-24, x+24, y-3, y+3, 86, 122, "black"),
             box(name+"_post", x-2, x+2, y-2, y+2, 20, 86, "metal"),
             box(name+"_foot", x-18, x+18, y-16, y+16, 12, 17, "metal")]
    return parts


def window_frame(name, x0, x1, y, z0, z1, panes_x=2, panes_y=3):
    parts = [box(name+"_glass", x0, x1, y-2, y, z0, z1, "glass")]
    t = 3.0
    parts.append(box(name+"_frame", x0-t, x1+t, y-3, y+1, z0-t, z0+t, "trim"))
    parts.append(box(name+"_frame", x0-t, x1+t, y-3, y+1, z1-t, z1+t, "trim"))
    parts.append(box(name+"_frame", x0-t, x0+t, y-3, y+1, z0, z1, "trim"))
    parts.append(box(name+"_frame", x1-t, x1+t, y-3, y+1, z0, z1, "trim"))
    for i in range(1, panes_x):
        xx = x0 + i*(x1-x0)/panes_x
        parts.append(box(name+"_mv", xx-t/2, xx+t/2, y-3, y+1, z0, z1, "trim"))
    for i in range(1, panes_y):
        zz = z0 + i*(z1-z0)/panes_y
        parts.append(box(name+"_mh", x0, x1, y-3, y+1, zz-t/2, zz+t/2, "trim"))
    return parts


def build_lab():
    """CAS-0062/0063: round blue table with laptops and a projection screen."""
    p = [box("lab_floor", 0, 500, 0, 400, -4, 0, "floor"),
         box("lab_partition_back", 0, 500, 0, 6, 0, 300, "partition"),
         box("lab_partition_left", 0, 6, 0, 400, 0, 300, "partition"),
         box("lab_partition_right", 494, 500, 0, 400, 0, 300, "partition")]
    # vertical silver mullions visible in the photograph
    for x in (90, 230, 370):
        p.append(box("lab_mullion_%d" % x, x-3, x+3, 6, 10, 0, 300, "trim"))
    # projection screen at the right of the photographed wall
    p.append(box("lab_screen_frame", 365, 495, 4, 7, 185, 295, "black"))
    p.append(box("lab_screen", 372, 488, 7, 9, 192, 288, "screen"))
    # main round table and chairs/laptops around it
    p.append(cyl("lab_round_table", (280, 230, 72), 170, 8, "blue", 48))
    p.append(cyl("lab_table_column", (280, 230, 36), 22, 72, "metal", 24))
    for i in range(9):
        a = 2*np.pi*i/9 + 0.2
        cx, cy = 280 + 205*np.cos(a), 230 + 205*np.sin(a)
        p.extend(chair("lab_chair_%d" % i, cx, cy, color="blue"))
        lx, ly = 280 + 115*np.cos(a), 230 + 115*np.sin(a)
        p.append(laptop("lab_laptop_%d" % i, lx, ly, 76, np.degrees(a)+90))
    # edge of a second table visible at the left of the source photo
    p.append(cyl("lab_table_partial", (115, 215, 72), 105, 8, "blue", 32))
    return trimesh.Scene(p)


def build_hall():
    """CAS-0074: orchestral rehearsal hall, tall windows, chairs and stands."""
    p = [box("hall_floor", 0, 800, 0, 600, -4, 0, "floor"),
         box("hall_back_wall", 0, 800, 0, 6, 0, 420, "wall"),
         box("hall_left_wall", 0, 6, 0, 600, 0, 420, "wall"),
         box("hall_right_wall", 794, 800, 0, 600, 0, 420, "wall")]
    p.extend(window_frame("hall_window_back_1", 330, 500, 6, 90, 360, 2, 4))
    p.extend(window_frame("hall_window_back_2", 560, 690, 6, 105, 320, 2, 3))
    # whiteboard and cabinets on the left side of the photographed wall
    p.append(box("hall_whiteboard_frame", 40, 230, 3, 5, 140, 265, "metal"))
    p.append(box("hall_whiteboard", 45, 225, 2, 3, 145, 260, "screen"))
    for i, x in enumerate((20, 105, 190)):
        p.append(box("hall_cabinet_%d" % i, x, x+80, 6, 30, 90, 205, "cabinet"))
    for i in range(9):
        x = 250 + (i % 3)*180
        y = 180 + (i // 3)*130
        p.extend(chair("hall_chair_%d" % i, x, y, color="wood"))
        p.extend(music_stand("hall_stand_%d" % i, x+55, y-40))
    p.append(box("hall_speaker_1", 300, 330, 4, 12, 250, 310, "black"))
    p.append(box("hall_speaker_2", 520, 550, 4, 12, 245, 305, "black"))
    return trimesh.Scene(p)


def save(scene, stem):
    scene.export(str(OUT / (stem + ".glb")))
    scene.export(str(OUT / (stem + ".obj")))
    print("wrote", stem, "geometries:", len(scene.geometry), "triangles:",
          sum(len(g.faces) for g in scene.geometry.values()))


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(OUT))
    from build_photo_facade import render

    lab = build_lab()
    hall = build_hall()
    save(lab, "interior_lab_hypothesis")
    save(hall, "interior_hall_hypothesis")
    render(lab, OUT / "interior_lab_preview.png", yaw=160, pitch=12)
    render(hall, OUT / "interior_hall_preview.png", yaw=160, pitch=12)
