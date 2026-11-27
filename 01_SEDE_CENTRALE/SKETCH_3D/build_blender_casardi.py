#!/usr/bin/env python3
"""Blender 4.3 architectural reconstruction of Liceo Classico Statale 'Alfredo Casardi'
(Via Ferdinando I d'Aragona 100, Barletta — full perimeter block bounded by:
  North: Via Ferdinando I d'Aragona
  East:  Via Ruggiero Vitrani
  South: Via Liberta
  West:  Via Alfredo Casardi)

STRICT DESIGN RULES:
  - ZERO pasted photos / ZERO phototexturing on any mesh.
  - 100% clean, hand-crafted 3D architectural geometry built in Blender (bpy + bmesh)
    from visual & metric analysis of 646 Street View / Apple Look Around / Mapillary /
    Satellite images + OpenStreetMap building footprints (ways 45379408 & 1432247006).
  - Scale: 1 Blender unit = 1.00 meter.
    Axes in Blender: X = West -> East, Y = North (-Y, main facade) -> South (+Y, Via Liberta), Z = Up.
"""
import math
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector, Matrix

OUT_DIR = Path("/home/user/raccoltacasardi/01_SEDE_CENTRALE/SKETCH_3D")
OUT_DIR.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------------------
# Scene reset & PBR Material library (100% procedural / clean Principled BSDF)
# ---------------------------------------------------------------------------
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = 1.0


def srgb_to_lin(c):
    return tuple(((x / 255.0) ** 2.2) for x in c) + (1.0,)


def make_mat(name, rgb255, roughness=0.65, metallic=0.0):
    m = bpy.data.materials.new(name=name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = srgb_to_lin(rgb255)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return m


MATS = {
    "trani_stone":   make_mat("Pietra_Trani_Chiara",     (235, 227, 210), roughness=0.56),
    "trani_joint":   make_mat("Pietra_Trani_Fuga",       (214, 205, 188), roughness=0.72),
    "rustic_base":   make_mat("Zoccolo_Pietra_Bugnata",  (214, 206, 191), roughness=0.84),
    "stucco_main":   make_mat("Intonaco_Crema_Casardi",  (226, 203, 179), roughness=0.68),
    "stucco_trim":   make_mat("Intonaco_Lesene_Cornici", (236, 219, 198), roughness=0.60),
    "cornice_red":   make_mat("Cornicione_Rosso_Granata",(126,  39,  34), roughness=0.50),
    "frame_metal":   make_mat("Infissi_Metallo_Scuro",   ( 86,  80,  70), roughness=0.40, metallic=0.45),
    "glass_dark":    make_mat("Vetro_Finestre",          ( 40,  62,  82), roughness=0.10, metallic=0.18),
    "shadow_back":   make_mat("Interno_Ombra",           ( 26,  28,  32), roughness=0.90),
    "wood_portal":   make_mat("Legno_Portone_Noce",      ( 64,  40,  27), roughness=0.46),
    "sign_white":    make_mat("Targa_Istituzionale",     (244, 242, 236), roughness=0.40),
    "roof_flat":     make_mat("Copertura_Lastrico",      (182, 179, 172), roughness=0.85),
    "pv_panel":      make_mat("Pannelli_Fotovoltaici",   ( 24,  46,  84), roughness=0.20, metallic=0.35),
    "pv_frame":      make_mat("Telaio_Alluminio",        (200, 204, 208), roughness=0.35, metallic=0.75),
    "paving_light":  make_mat("Pavimentazione_Piazzale", (198, 194, 186), roughness=0.80),
    "asphalt":       make_mat("Asfalto_Perimetro",       ( 76,  79,  84), roughness=0.88),
    "court_green":   make_mat("Campo_Sportivo_Verde",    ( 62, 124,  89), roughness=0.72),
    "court_red":     make_mat("Campo_Sportivo_Rosso",    (156,  62,  52), roughness=0.74),
    "court_line":    make_mat("Segnaletica_Bianca",      (245, 245, 242), roughness=0.60),
    "hedge_green":   make_mat("Verde_Aiuole_Siepi",      ( 58,  98,  54), roughness=0.86),
    "fence_black":   make_mat("Cancellata_Ferro_Nero",   ( 36,  39,  43), roughness=0.45, metallic=0.55),
    "fence_teal":    make_mat("Recinzione_Verde_Sud",    ( 78, 136, 120), roughness=0.48, metallic=0.40),
    "flag_green":    make_mat("Bandiera_IT_Verde",       (  0, 140,  69), roughness=0.55),
    "flag_red":      make_mat("Bandiera_IT_Rosso",       (205,  33,  42), roughness=0.55),
    "flag_eu":       make_mat("Bandiera_UE_Blu",         (  0,  51, 153), roughness=0.55),
}


# ---------------------------------------------------------------------------
# Fast BMesh accumulator per material -> clean grouped objects
# ---------------------------------------------------------------------------
BMS = {k: bmesh.new() for k in MATS}


def add_box(mat_key, cx, cy, cz, sx, sy, sz, rot_z=0.0):
    """Axis-aligned or Z-rotated box centered at (cx, cy, cz) with dimensions (sx, sy, sz)."""
    if sx <= 1e-4 or sy <= 1e-4 or sz <= 1e-4:
        return
    bm = BMS[mat_key]
    ret = bmesh.ops.create_cube(bm, size=1.0)
    verts = ret["verts"]
    mat = Matrix.Translation((cx, cy, cz))
    if abs(rot_z) > 1e-6:
        mat = mat @ Matrix.Rotation(rot_z, 4, "Z")
    mat = mat @ Matrix.Diagonal((sx, sy, sz, 1.0))
    bmesh.ops.transform(bm, matrix=mat, verts=verts)


def add_box_minmax(mat_key, x0, y0, z0, x1, y1, z1):
    add_box(
        mat_key,
        0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1),
        abs(x1 - x0), abs(y1 - y0), abs(z1 - z0),
    )


def add_prism_xy(mat_key, poly_xy, z0, z1):
    """Extrude a 2D polygon [(x,y), ...] vertically from z0 to z1."""
    bm = BMS[mat_key]
    bot = [bm.verts.new((x, y, z0)) for x, y in poly_xy]
    top = [bm.verts.new((x, y, z1)) for x, y in poly_xy]
    n = len(poly_xy)
    try:
        bm.faces.new(list(reversed(bot)))
        bm.faces.new(top)
    except ValueError:
        pass
    for i in range(n):
        j = (i + 1) % n
        try:
            bm.faces.new([bot[i], bot[j], top[j], top[i]])
        except ValueError:
            pass


def add_cyl_z(mat_key, cx, cy, z0, z1, radius, segs=24, half_front=False, rot_z=0.0):
    """Vertical cylinder or half-cylinder."""
    pts = []
    if half_front:
        for i in range(segs + 1):
            a = math.pi + (math.pi * i / segs)  # 180..360 deg -> -Y front semicircle
            px = math.cos(a) * radius
            py = math.sin(a) * radius
            if abs(rot_z) > 1e-6:
                rx = px * math.cos(rot_z) - py * math.sin(rot_z)
                ry = px * math.sin(rot_z) + py * math.cos(rot_z)
                px, py = rx, ry
            pts.append((cx + px, cy + py))
    else:
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            pts.append((cx + math.cos(a) * radius, cy + math.sin(a) * radius))
    add_prism_xy(mat_key, pts, z0, z1)


# ---------------------------------------------------------------------------
# Parametric Recessed Window / Door Builder (REAL 35 cm wall depth!)
# ---------------------------------------------------------------------------
def build_recessed_window(origin_xy, tangent_xy, normal_xy, w, z0, z1,
                          wall_depth=0.36, mullion_cols=3, has_transom=True,
                          blind=False, frame_mat="frame_metal"):
    """Build a true recessed window with stone sill, relief trim, metal mullions, glass & shadow back."""
    tx, ty = tangent_xy
    nx, ny = normal_xy  # outward normal
    rot_z = math.atan2(ty, tx)
    h = z1 - z0
    zc = 0.5 * (z0 + z1)

    def world(u, v):
        # u along tangent from window center, v along outward normal from outer wall plane
        return (origin_xy[0] + u * tx + v * nx, origin_xy[1] + u * ty + v * ny)

    # 1. Exterior stone sill (projecting +0.11m)
    sx, sy = world(0.0, 0.045)
    add_box("trani_stone", sx, sy, z0 - 0.045, w + 0.24, 0.15, 0.09, rot_z=rot_z)

    # 2. Exterior relief architrave/frame around window (+0.045m proud of stucco)
    trim_w = 0.13
    for side in (-1.0, 1.0):
        ux, uy = world(side * (0.5 * w + 0.5 * trim_w), 0.022)
        add_box("stucco_trim", ux, uy, zc, trim_w, 0.045, h + 0.14, rot_z=rot_z)
    tx_top, ty_top = world(0.0, 0.022)
    add_box("stucco_trim", tx_top, ty_top, z1 + 0.07, w + 2 * trim_w, 0.045, 0.14, rot_z=rot_z)

    if blind:
        # Framed blind niche (e.g., SW end wall left bay observed in SV_0578)
        bx, by = world(0.0, -0.08)
        add_box("stucco_main", bx, by, zc, w, 0.08, h, rot_z=rot_z)
        return

    # 3. Deep window jambs & soffit (lined in stucco)
    for side in (-1.0, 1.0):
        jx, jy = world(side * (0.5 * w + 0.04), -0.5 * wall_depth)
        add_box("stucco_trim", jx, jy, zc, 0.04, wall_depth - 0.04, h - 0.02, rot_z=rot_z)
    sx_top, sy_top = world(0.0, -0.5 * wall_depth)
    add_box("stucco_trim", sx_top, sy_top, z1 - 0.02, w - 0.01, wall_depth - 0.04, 0.04, rot_z=rot_z)

    # 4. Metal outer frame & mullions recessed at v = -0.26m
    fv = -0.26
    ft = 0.055
    for side in (-1.0, 1.0):
        fx, fy = world(side * (0.5 * w - 0.5 * ft), fv)
        add_box(frame_mat, fx, fy, zc, ft, 0.06, h, rot_z=rot_z)
    for zv in (z0 + 0.5 * ft, z1 - 0.5 * ft):
        fx, fy = world(0.0, fv)
        add_box(frame_mat, fx, fy, zv, w, 0.06, ft, rot_z=rot_z)

    if has_transom:
        zt = z0 + 0.72 * h
        fx, fy = world(0.0, fv)
        add_box(frame_mat, fx, fy, zt, w - ft, 0.055, 0.05, rot_z=rot_z)

    if mullion_cols >= 2:
        for k in range(1, mullion_cols):
            u = -0.5 * w + (w * k / mullion_cols)
            mx, my = world(u, fv)
            add_box(frame_mat, mx, my, zc, 0.042, 0.05, h - ft, rot_z=rot_z)

    # 5. Glass pane at v = -0.30m + dark interior shadow backing at v = -0.35m
    gx, gy = world(0.0, -0.30)
    add_box("glass_dark", gx, gy, zc, w - 0.04, 0.02, h - 0.04, rot_z=rot_z)
    bx, by = world(0.0, -0.35)
    add_box("shadow_back", bx, by, zc, w - 0.02, 0.03, h - 0.02, rot_z=rot_z)


# ---------------------------------------------------------------------------
# Parametric Multi-Bay Classical-Rationalist Facade Strip (TRUE perforated wall!)
# ---------------------------------------------------------------------------
def build_facade_strip(p0, p1, n_bays, floors=2, wall_thick=0.42,
                       win_w=2.05, has_pilasters=True, has_red_cornice=True,
                       door_bay=None, blind_bays=(), basement_vents=True,
                       z_top_override=None):
    """Construct a complete architectural facade from p0=(x0,y0) to p1=(x1,y1)
    with outward normal to the RIGHT of vector (p0 -> p1) if counter-clockwise,
    Wait: let's pass explicit outward unit normal via right-hand rule:
    Going from p0 to p1 with building interior on the LEFT -> outward normal is (dy/L, -dx/L)."""
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy)
    tx, ty = dx / L, dy / L
    nx, ny = dy / L, -dx / L  # outward unit normal!
    rot_z = math.atan2(ty, tx)

    # Heights verified from Apple Look Around camera height & step proportions:
    # Base plinth: 0.00..1.25m, torus cap: 1.25..1.38m
    # Floor 1 windows: 2.25..4.85m (h=2.60m)
    # Stringcourse: 5.45..5.62m
    # Floor 2 windows: 6.25..8.85m (h=2.60m)
    # If 3 floors (South block / Central shoulders): Floor 3 windows: 9.85..12.15m
    if floors == 2:
        win_bands = [(2.25, 4.85), (6.25, 8.85)]
        z_frieze = 9.75
        z_cornice_bot = 10.05
        z_cornice_top = 10.62
        z_parapet_top = z_top_override or 11.48
    else:
        win_bands = [(2.15, 4.55), (5.85, 8.25), (9.55, 11.85)]
        z_frieze = 12.65
        z_cornice_bot = 12.90
        z_cornice_top = 13.38
        z_parapet_top = z_top_override or 14.10

    def place_seg(u0, u1, v_front, v_back, za, zb, mat_key):
        if u1 <= u0 + 1e-4 or zb <= za + 1e-4:
            return
        uc = 0.5 * (u0 + u1)
        vc = 0.5 * (v_front + v_back)
        cx = p0[0] + uc * tx + vc * nx
        cy = p0[1] + uc * ty + vc * ny
        add_box(mat_key, cx, cy, 0.5 * (za + zb), u1 - u0, abs(v_front - v_back), zb - za, rot_z=rot_z)

    bay_pitch = L / n_bays
    win_w_eff = min(win_w, bay_pitch * 0.56)

    # 1. Rustic stone base plinth (Z: 0..1.25m) with optional basement vents
    for b in range(n_bays):
        ub0 = b * bay_pitch
        ub1 = (b + 1) * bay_pitch
        uc = 0.5 * (ub0 + ub1)
        if b == door_bay:
            # Split plinth around entrance steps
            dw = min(2.30, bay_pitch * 0.64)
            place_seg(ub0, uc - 0.5 * dw, +0.07, -wall_thick, 0.0, 1.38, "rustic_base")
            place_seg(uc + 0.5 * dw, ub1, +0.07, -wall_thick, 0.0, 1.38, "rustic_base")
            # Entrance steps
            for si in range(4):
                place_seg(uc - 0.5 * dw, uc + 0.5 * dw, +0.95 - si * 0.24, -0.10, si * 0.24, (si + 1) * 0.24, "trani_stone")
        elif basement_vents and bay_pitch >= 3.4:
            vw = 1.05
            place_seg(ub0, uc - 0.5 * vw, +0.07, -wall_thick, 0.0, 1.25, "rustic_base")
            place_seg(uc + 0.5 * vw, ub1, +0.07, -wall_thick, 0.0, 1.25, "rustic_base")
            place_seg(uc - 0.5 * vw, uc + 0.5 * vw, +0.07, -wall_thick, 0.0, 0.38, "rustic_base")
            place_seg(uc - 0.5 * vw, uc + 0.5 * vw, +0.07, -wall_thick, 0.96, 1.25, "rustic_base")
            # Basement vent recessed grille
            gx = p0[0] + uc * tx - 0.16 * nx
            gy = p0[1] + uc * ty - 0.16 * ny
            add_box("glass_dark", gx, gy, 0.67, vw, 0.04, 0.58, rot_z=rot_z)
            add_box("fence_black", p0[0] + uc * tx - 0.04 * nx, p0[1] + uc * ty - 0.04 * ny, 0.67, vw, 0.03, 0.05, rot_z=rot_z)
        else:
            place_seg(ub0, ub1, +0.07, -wall_thick, 0.0, 1.25, "rustic_base")
        if b != door_bay:
            place_seg(ub0, ub1, +0.09, -wall_thick, 1.25, 1.38, "trani_stone")

    # 2. Spandrel bands & piers around real window openings
    cur_z = 1.38
    for fl_idx, (wz0, wz1) in enumerate(win_bands):
        # Horizontal spandrel below this window row (except door bay on floor 0)
        for b in range(n_bays):
            ub0, ub1 = b * bay_pitch, (b + 1) * bay_pitch
            uc = 0.5 * (ub0 + ub1)
            if fl_idx == 0 and b == door_bay:
                dw = min(2.15, bay_pitch * 0.60)
                place_seg(ub0, uc - 0.5 * dw, 0.0, -wall_thick, 1.38, wz1, "stucco_main")
                place_seg(uc + 0.5 * dw, ub1, 0.0, -wall_thick, 1.38, wz1, "stucco_main")
                # Secondary doorway frame + dark wood/glass door + transom
                ox, oy = p0[0] + uc * tx, p0[1] + uc * ty
                add_box("trani_stone", ox + 0.03 * nx, oy + 0.03 * ny, 0.5 * (0.96 + wz1), dw + 0.28, 0.08, wz1 - 0.96 + 0.18, rot_z=rot_z)
                add_box("wood_portal", ox - 0.24 * nx, oy - 0.24 * ny, 2.35, dw - 0.06, 0.08, 2.75, rot_z=rot_z)
                add_box("glass_dark", ox - 0.24 * nx, oy - 0.24 * ny, 4.25, dw - 0.12, 0.05, 0.95, rot_z=rot_z)
                continue

            # Spandrel below window
            place_seg(ub0, ub1, 0.0, -wall_thick, cur_z, wz0, "stucco_main")
            # Left and right solid masonry piers flanking window opening
            place_seg(ub0, uc - 0.5 * win_w_eff, 0.0, -wall_thick, wz0, wz1, "stucco_main")
            place_seg(uc + 0.5 * win_w_eff, ub1, 0.0, -wall_thick, wz0, wz1, "stucco_main")

            # Recessed window assembly
            w_orig = (p0[0] + uc * tx, p0[1] + uc * ty)
            is_blind = (b in blind_bays)
            build_recessed_window(
                w_orig, (tx, ty), (nx, ny),
                w=win_w_eff, z0=wz0, z1=wz1,
                wall_depth=0.36, mullion_cols=3 if win_w_eff >= 1.65 else 2,
                has_transom=True, blind=is_blind,
            )

        # Horizontal stringcourse molding between floors
        if fl_idx == 0:
            z_mid = 0.5 * (wz1 + win_bands[1][0])
            place_seg(0.02, L - 0.02, +0.055, +0.004, z_mid - 0.08, z_mid + 0.08, "stucco_trim")
        cur_z = wz1

    # Top frieze band above highest windows
    place_seg(0.0, L, 0.0, -wall_thick, cur_z, z_frieze, "stucco_main")

    # 3. Giant Order Pilasters (Lesene) between bays + corner piers
    if has_pilasters:
        corner_w = min(0.88, bay_pitch * 0.22)
        place_seg(0.02, corner_w, +0.085, +0.005, 1.39, z_frieze - 0.01, "stucco_trim")
        place_seg(L - corner_w, L - 0.02, +0.085, +0.005, 1.39, z_frieze - 0.01, "stucco_trim")
        pil_w = min(0.54, bay_pitch * 0.15)
        for b in range(1, n_bays):
            up = b * bay_pitch
            place_seg(up - 0.5 * pil_w, up + 0.5 * pil_w, +0.075, +0.005, 1.39, z_frieze - 0.01, "stucco_trim")

    # Architrave necking
    place_seg(0.0, L, +0.11, -wall_thick, z_frieze, z_cornice_bot, "stucco_trim")

    # 4. Characteristic Red-Garnet Projecting Cornice + Attic Parapet + Stone Coping
    if has_red_cornice:
        place_seg(0.0, L, +0.34, -wall_thick + 0.02, z_cornice_bot, z_cornice_top, "cornice_red")
        place_seg(0.0, L, +0.39, +0.30, z_cornice_top - 0.14, z_cornice_top + 0.03, "cornice_red")
    else:
        place_seg(-0.24, L + 0.24, +0.26, -wall_thick, z_cornice_bot, z_cornice_top, "stucco_trim")

    place_seg(0.0, L, +0.04, -0.35, z_cornice_top, z_parapet_top - 0.12, "stucco_main")
    place_seg(-0.06, L + 0.06, +0.10, -0.40, z_parapet_top - 0.12, z_parapet_top, "trani_stone")


# ---------------------------------------------------------------------------
# 1. MAIN C-SHAPED HISTORICAL BUILDING (OSM way 45379408 — 78.8 m x 64.2 m)
# ---------------------------------------------------------------------------
# Coordinates (meters):
#   North Main Facade (Via Ferdinando I d'Aragona):
#     West Wing: X in [-39.4, -13.5], Y_front = -30.0, Y_courtyard = -17.4 (depth 12.6m)
#     East Wing: X in [+13.5, +39.4], Y_front = -30.0, Y_courtyard = -17.4 (depth 12.6m)
#     Central Monumental Corps: X in [-13.5, +13.5]
#       Shoulders: X in [-13.5, -6.2] & [+6.2, +13.5], Y_front = -31.3
#       Monumental Stone Pronaos: X in [-6.2, +6.2], Y_front = -33.2 (pillars project to -34.7)
#   West Wing (Via Alfredo Casardi):
#     X in [-39.4, -28.4] (width 11.0m), Y in [-30.0, +34.2] (total length 64.2m)
#   East Wing (Via Ruggiero Vitrani):
#     X in [+28.4, +39.4] (width 11.0m), Y in [-30.0, +34.2] (total length 64.2m)

# --- North Facade Wings (5 bays West + 5 bays East, going left->right so interior is on +Y!) ---
# Wait: for North facade at Y = -30.0, interior is at Y > -30.0 (+Y), outward normal is -Y (0, -1).
# In build_facade_strip, outward normal is (dy/L, -dx/L).
# For n = (0, -1), we need dy = 0, -dx/L = -1 => dx > 0! So go from West (-X) to East (+X)!
build_facade_strip((-39.4, -30.0), (-13.5, -30.0), n_bays=5, floors=2)
build_facade_strip((+13.5, -30.0), (+39.4, -30.0), n_bays=5, floors=2)

# Return cheeks where Central Shoulders step forward from Y=-30.0 to Y=-31.3
build_facade_strip((-13.5, -31.3), (-13.5, -30.0), n_bays=1, floors=2, win_w=0.6, blind_bays=(0,), basement_vents=False)
build_facade_strip((+13.5, -30.0), (+13.5, -31.3), n_bays=1, floors=2, win_w=0.6, blind_bays=(0,), basement_vents=False)

# --- East Facade along Via Ruggiero Vitrani (X = +39.4, outward +X -> go from North Y=-30.0 to South Y=+34.2: dx=0, dy>0 -> n=(+1,0)!) ---
# Slight NE pavilion step observed in OSM & ALA_05: North head Y in [-30.0, -17.4] (3 bays) + main long wing Y in [-17.4, +34.2] (12 bays, secondary door at bay 9)
build_facade_strip((+39.4, -30.0), (+39.4, -17.4), n_bays=3, floors=2)
build_facade_strip((+39.4, -17.4), (+39.4, +34.2), n_bays=12, floors=2, door_bay=9)

# --- South End-Wall of East Wing (Y = +34.2, X from +39.4 to +28.4 -> dx<0, dy=0 -> n=(0,+1) South!) ---
build_facade_strip((+39.4, +34.2), (+28.4, +34.2), n_bays=2, floors=2)

# --- Courtyard-facing Facade of East Wing (X = +28.4, outward toward courtyard is -X -> go from South Y=+34.2 to North Y=-17.4!) ---
build_facade_strip((+28.4, +34.2), (+28.4, -17.4), n_bays=12, floors=2, door_bay=3)

# --- Courtyard-facing Facades of North Wing flanking the Semicircular Exedra ---
# Outward normal toward courtyard is +Y (0, +1) -> go from East (+X) to West (-X)!
build_facade_strip((+28.4, -17.4), (+6.4, -17.4), n_bays=5, floors=2)
build_facade_strip((-6.4, -17.4), (-28.4, -17.4), n_bays=5, floors=2)

# --- Courtyard-facing Facade of West Wing (X = -28.4, outward toward courtyard is +X -> go from North Y=-17.4 to South Y=+34.2!) ---
build_facade_strip((-28.4, -17.4), (-28.4, +34.2), n_bays=12, floors=2, door_bay=8)

# --- South End-Wall of West Wing (Y = +34.2, X from -28.4 to -39.4 -> outward +Y South; left bay from street = West bay = bay 1 is blind as seen in SV_0578!) ---
build_facade_strip((-28.4, +34.2), (-39.4, +34.2), n_bays=2, floors=2, blind_bays=(1,))

# --- West Facade along Via Alfredo Casardi (X = -39.4, outward -X -> go from South Y=+34.2 to North Y=-30.0!) ---
build_facade_strip((-39.4, +34.2), (-39.4, -17.4), n_bays=12, floors=2, door_bay=4)
build_facade_strip((-39.4, -17.4), (-39.4, -30.0), n_bays=3, floors=2)

# Accessible ramp & handrail at Via Alfredo Casardi entrance (bay 4 along Y=+34.2..-17.4 -> Y ~ +14.8m)
add_box("trani_stone", -40.25, +14.85, 0.48, 1.55, 5.20, 0.96)
add_prism_xy("trani_stone", [(-41.0, +17.45), (-39.5, +17.45), (-39.5, +21.6), (-41.0, +21.6)], 0.0, 0.48)
for rx in (-40.95, -39.55):
    add_box("fence_teal", rx, +16.2, 1.42, 0.05, 7.6, 0.05)
    for ry in (+12.6, +14.5, +16.4, +18.3, +20.0):
        add_box("fence_teal", rx, ry, 0.95, 0.05, 0.05, 0.95)


# ---------------------------------------------------------------------------
# 2. MONUMENTAL CENTRAL CORPS & TRANI STONE PRONAOS (Via d'Aragona 100)
# ---------------------------------------------------------------------------
# Central shoulders (X: -13.5..-6.2 and +6.2..+13.5, Y_front = -31.3):
# Verified from ALA_02 & SV_0017: 2 grand window tiers aligned with the wings + tall monumental frieze rising to Z=12.9m red cornice & Z=14.2m attic!
build_facade_strip((-13.5, -31.3), (-6.2, -31.3), n_bays=1, floors=2, win_w=2.35, has_red_cornice=False, z_top_override=12.85)
build_facade_strip((+6.2, -31.3), (+13.5, -31.3), n_bays=1, floors=2, win_w=2.35, has_red_cornice=False, z_top_override=12.85)
for sx0, sx1 in [(-13.5, -6.2), (+6.2, +13.5)]:
    add_box_minmax("stucco_main", sx0, -31.30, 10.05, sx1, -30.88, 12.85)
    add_box_minmax("cornice_red", sx0 - 0.12, -31.66, 12.85, sx1 + 0.12, -30.88, 13.38)
    add_box_minmax("stucco_main", sx0, -31.26, 13.38, sx1, -30.92, 14.08)
    add_box_minmax("trani_stone", sx0 - 0.06, -31.36, 14.08, sx1 + 0.06, -30.88, 14.22)

# Recessed central attic volume rising above the 2-story wings (inset by 0.45m so ZERO coplanar z-fighting!)
add_box_minmax("stucco_main", -13.35, -30.85, 10.70, +13.35, -17.85, 14.06)
add_box_minmax("trani_stone", -13.42, -30.90, 14.06, +13.42, -17.80, 14.20)

# --- Monumental Trani Stone Pronaos (X in [-6.35, +6.35]) ---
# Two colossal semicircular-fronted Trani stone piers centered at X = -4.65 and X = +4.65
PIER_R = 1.68
PIER_Y = -33.05
PIER_Z_TOP = 15.65

for sign in (-1.0, +1.0):
    px = sign * 4.65
    # Rectangular shaft body tying back into central corps (Y: -33.05 .. -30.8)
    # Build in 26 ashlar courses with subtle recessed horizontal stone joints!
    n_courses = 26
    z_start = 1.15
    course_h = (PIER_Z_TOP - 0.85 - z_start) / n_courses
    for c in range(n_courses):
        zc0 = z_start + c * course_h
        zc1 = zc0 + course_h - 0.014
        add_box_minmax("trani_stone", px - PIER_R, PIER_Y, zc0, px + PIER_R, -30.80, zc1)
        add_cyl_z("trani_stone", px, PIER_Y, zc0, zc1, PIER_R, segs=20, half_front=True)
        # Subtle recessed joint course
        add_box_minmax("trani_joint", px - PIER_R + 0.02, PIER_Y + 0.02, zc1, px + PIER_R - 0.02, -30.82, zc1 + 0.014)
        add_cyl_z("trani_joint", px, PIER_Y, zc1, zc1 + 0.014, PIER_R - 0.02, segs=18, half_front=True)

    # Rounded monumental pier crown / drum cap (Z: PIER_Z_TOP - 0.85 .. PIER_Z_TOP)
    for k in range(6):
        t0, t1 = k / 6.0, (k + 1) / 6.0
        shrink = 0.22 * (t1 ** 2)
        za = PIER_Z_TOP - 0.85 + t0 * 0.85
        zb = PIER_Z_TOP - 0.85 + t1 * 0.85
        add_box_minmax("trani_stone", px - PIER_R + shrink * 0.4, PIER_Y + shrink, za, px + PIER_R - shrink * 0.4, -30.80, zb)
        add_cyl_z("trani_stone", px, PIER_Y + shrink * 0.5, za, zb, PIER_R - shrink * 0.5, segs=20, half_front=True)

    # Iconic 3-stepped monumental Trani stone plinths / benches at base of each pier (ALA_01 & g_thumb.jpg!)
    # Step 1 (lowest, furthest forward), Step 2 (middle), Step 3 (highest against pier)
    step_defs = [
        (-36.45, -33.05, 0.00, 0.52, PIER_R + 0.34),
        (-35.70, -33.05, 0.52, 1.02, PIER_R + 0.22),
        (-34.95, -33.05, 1.02, 1.52, PIER_R + 0.12),
    ]
    for y_fr, y_bk, za, zb, hw in step_defs:
        add_box_minmax("trani_stone", px - hw, y_fr, za, px + hw, y_bk, zb - 0.05)
        add_box_minmax("trani_joint", px - hw - 0.03, y_fr - 0.03, zb - 0.05, px + hw + 0.03, y_bk, zb)

# --- Central Grand Staircase (7 steps between X = -2.97 and X = +2.97) ---
N_STEPS = 7
STEP_RISE = 1.15 / N_STEPS
STEP_RUN = 0.36
for s in range(N_STEPS):
    ys_front = -35.60 + s * STEP_RUN
    add_box_minmax("trani_stone", -2.98, ys_front, s * STEP_RISE, +2.98, -30.80, (s + 1) * STEP_RISE - 0.02)
    add_box_minmax("trani_joint", -2.98, ys_front - 0.02, (s + 1) * STEP_RISE - 0.02, +2.98, ys_front + 0.06, (s + 1) * STEP_RISE)

# --- Deep Recessed Entrance Portal & Upper Flag Loggia (X in [-2.98, +2.98]) ---
# Landing floor & portal stone surround
add_box_minmax("trani_stone", -3.05, -33.15, 1.10, +3.05, -30.50, 1.16)
# Stone jamb walls & lintel framing the recessed entrance vestibule
add_box_minmax("trani_stone", -3.05, -33.20, 1.15, -2.35, -31.00, 6.55)
add_box_minmax("trani_stone", +2.35, -33.20, 1.15, +3.05, -31.00, 6.55)
add_box_minmax("trani_stone", -3.05, -33.25, 5.75, +3.05, -31.00, 6.95)
# Inner vestibule walls & ceiling
add_box_minmax("trani_stone", -2.35, -32.95, 5.55, +2.35, -31.10, 5.75)

# Monumental Dark Wood Portal at Y = -31.55 (width 4.70m, Z: 1.16..5.55m)
add_box_minmax("wood_portal", -2.35, -31.62, 1.16, +2.35, -31.46, 5.55)
# Recessed wood panels & central openable doorway detail
for px in (-1.55, +1.55):
    for pz in (2.15, 3.65):
        add_box("frame_metal", px, -31.65, pz, 1.15, 0.04, 1.15)
# Central glazed inner door & brass frame
add_box("frame_metal", 0.0, -31.65, 2.35, 1.25, 0.06, 2.38)
add_box("glass_dark", 0.0, -31.67, 2.45, 0.98, 0.03, 1.85)
# Institutional Sign Plaque above doorway ("LICEO CLASSICO STATALE A. CASARDI")
add_box("frame_metal", 0.0, -31.67, 4.78, 2.55, 0.05, 0.92)
add_box("sign_white",  0.0, -31.70, 4.78, 2.42, 0.04, 0.80)

# --- Piano Nobile Recessed Loggia with Balcony & 3 Flags (Z: 6.95 .. 12.10 m) ---
# Stone balcony parapet at Y = -32.85 (Z: 6.95 .. 8.05 m)
add_box_minmax("trani_stone", -2.96, -32.92, 6.96, +2.96, -32.56, 7.95)
add_box_minmax("trani_joint", -2.96, -33.00, 7.95, +2.96, -32.52, 8.10)
# Loggia side walls & coffered ceiling
add_box_minmax("trani_stone", -2.98, -32.95, 6.95, -2.55, -30.80, 12.20)
add_box_minmax("trani_stone", +2.55, -32.95, 6.95, +2.98, -30.80, 12.20)
add_box_minmax("trani_stone", -2.98, -33.05, 11.95, +2.98, -30.80, 12.65)
# Rear glazed wall of the loggia at Y = -31.15
build_recessed_window(
    (0.0, -31.15), (1.0, 0.0), (0.0, -1.0),
    w=4.30, z0=7.25, z1=11.45, wall_depth=0.35, mullion_cols=4, has_transom=True
)
add_box_minmax("stucco_main", -2.55, -31.15, 6.95, +2.55, -30.65, 7.25)
add_box_minmax("stucco_main", -2.55, -31.15, 11.45, +2.55, -30.65, 12.00)

# 3 Inclined Flagpoles on the Loggia Balcony (Italian Flag + EU Flag + Institutional Flag)
flag_specs = [
    (-0.55, ["flag_green", "sign_white", "flag_red"]),
    ( 0.00, ["flag_eu", "flag_eu", "flag_eu"]),
    (+0.55, ["flag_green", "sign_white", "flag_red"]),
]
for fx, stripes in flag_specs:
    # Inclined metal pole
    for seg_i in range(10):
        t = seg_i / 10.0
        add_box("pv_frame", fx, -32.85 - t * 1.15, 7.85 + t * 1.95, 0.04, 0.16, 0.22)
    # Draped 3-stripe flag
    for si, smat in enumerate(stripes):
        add_box(smat, fx + (si - 1) * 0.16, -33.65, 8.85 - si * 0.04, 0.16, 0.45, 0.72)

# Upper Attic Wall tying the two monumental piers (Z: 12.65 .. 14.95 m)
add_box_minmax("trani_stone", -3.05, -32.75, 12.65, +3.05, -30.80, 14.75)
add_box_minmax("trani_joint", -3.15, -32.92, 14.75, +3.15, -30.75, 15.02)


# ---------------------------------------------------------------------------
# 3. SEMICIRCULAR COURTYARD EXEDRA / APSE (Center X=0, Y=-17.4, Radius=6.4 m)
#    Visible in SAT_03, SAT_04, and through Via Liberta gate in SV_0576!
# ---------------------------------------------------------------------------
EX_CX, EX_CY = 0.0, -17.4
EX_R = 6.35
EX_BAYS = 7
for b in range(EX_BAYS):
    # Angle from 0 (East, +X) to pi (West, -X) -> bulges into courtyard (+Y)!
    a0 = math.pi * b / EX_BAYS
    a1 = math.pi * (b + 1) / EX_BAYS
    # Go from a0 to a1: p0 = (R cos a0, CY + R sin a0), p1 = (R cos a1, CY + R sin a1)
    # Vector p0->p1 has dx < 0, dy > then < 0 -> right-hand normal (dy, -dx) points OUTWARD (+cos, +sin)!
    p0 = (EX_CX + EX_R * math.cos(a0), EX_CY + EX_R * math.sin(a0))
    p1 = (EX_CX + EX_R * math.cos(a1), EX_CY + EX_R * math.sin(a1))
    build_facade_strip(
        p0, p1, n_bays=1, floors=3, win_w=1.45,
        has_pilasters=True, has_red_cornice=True, basement_vents=False, z_top_override=14.08
    )

# Solid roof & interior core volume inset 0.55m behind outer walls so zero clipping of recessed windows!
add_box_minmax("roof_flat", -38.85, -29.45, 0.0, +38.85, -17.95, 10.75)
add_box_minmax("roof_flat", -38.85, -17.95, 0.0, -28.95, +33.65, 10.75)
add_box_minmax("roof_flat", +28.95, -17.95, 0.0, +38.85, +33.65, 10.75)
add_box_minmax("roof_flat", -13.05, -30.75, 10.75, +13.05, -17.95, 13.55)
# Semicircular roof deck of Exedra (inset 0.58m so all 21 curved Exedra windows show deep glass & mullions!)
ex_poly = [(EX_CX + (EX_R - 0.58) * math.cos(math.pi * i / 28), EX_CY + (EX_R - 0.58) * math.sin(math.pi * i / 28)) for i in range(29)]
add_prism_xy("roof_flat", ex_poly, 0.0, 13.45)

# Roof central spine curbs observed in SAT_05 & SAT_07
add_box_minmax("trani_stone", -34.1, -16.0, 10.75, -33.7, +32.5, 11.05)
add_box_minmax("trani_stone", +33.7, -16.0, 10.75, +34.1, +32.5, 11.05)


# ---------------------------------------------------------------------------
# 4. SOUTH BLOCK ON VIA LIBERTA (OSM way 1432247006 — 45.0 m x 13.0/18.6 m, 3 floors)
#    Verified from SV_0560..SV_0576 & SAT_06!
# ---------------------------------------------------------------------------
# Main 3-story body X in [-22.5, +22.5], Y in [+20.5, +33.2] + courtyard projection X in [-11.5, +11.5], Y in [+15.0, +20.5]
# South facade facing Via Liberta (outward +Y -> go from East +22.5 to West -22.5): 9 paired window bays!
build_facade_strip((+22.5, +33.2), (-22.5, +33.2), n_bays=9, floors=3, win_w=2.35, has_red_cornice=False, z_top_override=13.75)
# East & West side walls of South block
build_facade_strip((+22.5, +20.5), (+22.5, +33.2), n_bays=3, floors=3, win_w=1.85, has_red_cornice=False, z_top_override=13.75)
build_facade_strip((-22.5, +33.2), (-22.5, +20.5), n_bays=3, floors=3, win_w=1.85, has_red_cornice=False, z_top_override=13.75)
# Courtyard-facing step & central projection (gym/auditorium wing)
build_facade_strip((-22.5, +20.5), (-11.5, +20.5), n_bays=2, floors=3, win_w=1.95, has_red_cornice=False, z_top_override=13.75)
build_facade_strip((+11.5, +20.5), (+22.5, +20.5), n_bays=2, floors=3, win_w=1.95, has_red_cornice=False, z_top_override=13.75)
build_facade_strip((-11.5, +20.5), (-11.5, +15.0), n_bays=1, floors=2, win_w=1.80, has_red_cornice=False, z_top_override=11.20)
build_facade_strip((+11.5, +15.0), (+11.5, +20.5), n_bays=1, floors=2, win_w=1.80, has_red_cornice=False, z_top_override=11.20)
build_facade_strip((-11.5, +15.0), (+11.5, +15.0), n_bays=5, floors=2, win_w=2.10, has_red_cornice=False, z_top_override=11.20)

# Solid roof slabs for South block
add_box_minmax("roof_flat", -21.95, +21.05, 0.0, +21.95, +32.65, 13.10)
add_box_minmax("roof_flat", -10.95, +15.55, 0.0, +10.95, +21.05, 10.60)

# External Fire-Escape Staircase on SE facade along Via Liberta (seen in SV_0560..SV_0564 & ALA_12!)
# Landings at Z = 4.5m and Z = 8.2m with inclined ramps and teal-green railings
add_box_minmax("trani_stone", +18.5, +33.2, 8.05, +22.2, +34.8, 8.30)
add_box_minmax("trani_stone", +10.2, +33.2, 4.35, +13.6, +34.8, 4.60)
# Inclined stair flights
for st_i in range(14):
    t = st_i / 14.0
    add_box("trani_stone", +13.6 + t * 4.9, +34.0, 4.55 + t * 3.55, 0.42, 1.35, 0.22)
    add_box("trani_stone", +4.8 + t * 5.4,  +34.0, 0.25 + t * 4.15, 0.42, 1.35, 0.22)
# Stair columns & safety railings
for sx in (+5.0, +10.2, +13.6, +18.5, +22.0):
    zh = 9.2 if sx >= 18.0 else (5.5 if sx >= 10.0 else 1.4)
    add_box("fence_teal", sx, +34.75, 0.5 * zh, 0.12, 0.12, zh)


# ---------------------------------------------------------------------------
# 5. ROOFTOP PHOTOVOLTAIC ARRAYS (Verified from SAT_03 & SAT_06!)
# ---------------------------------------------------------------------------
def add_solar_array(x0, x1, y_row, z_base, n_panels):
    pw = (x1 - x0) / n_panels
    for i in range(n_panels):
        cx = x0 + (i + 0.5) * pw
        # Tilted south (+Y) at 20 deg -> in our coords +Y is South, so tilt -20 deg around X
        bm = BMS["pv_panel"]
        ret = bmesh.ops.create_cube(bm, size=1.0)
        mat = (
            Matrix.Translation((cx, y_row, z_base + 0.35))
            @ Matrix.Rotation(math.radians(-20.0), 4, "X")
            @ Matrix.Diagonal((pw - 0.08, 1.65, 0.05, 1.0))
        )
        bmesh.ops.transform(bm, matrix=mat, verts=ret["verts"])
        add_box("pv_frame", cx, y_row, z_base + 0.16, 0.06, 1.20, 0.32)

# 2 long rows on NW wing roof (SAT_03)
add_solar_array(-37.5, -16.0, -25.8, 10.75, 18)
add_solar_array(-37.5, -16.0, -21.8, 10.75, 18)

# 3 long rows on South block roof (SAT_06)
add_solar_array(-19.5, +16.5, +23.2, 13.10, 28)
add_solar_array(-19.5, +16.5, +26.2, 13.10, 28)
add_solar_array(-19.5, +16.5, +29.2, 13.10, 28)


# ---------------------------------------------------------------------------
# 6. INTERNAL COURTYARD, TWO SPORTS COURTS, PIAZZALE, GARDENS & FENCES
# ---------------------------------------------------------------------------
# Surrounding urban plinth (streets + sidewalks)
add_box_minmax("asphalt",      -54.0, -48.0, -0.28, +54.0, +48.0, -0.08)
add_box_minmax("paving_light", -46.5, -40.5, -0.08, +46.5, +38.5,  0.00)

# Courtyard paving
add_box_minmax("paving_light", -28.4, -17.4, 0.00, +28.4, +20.5, 0.03)

# Sports Court 1 (West side, oriented East-West — Basketball/Futsal, SAT_04!)
c1x, c1y = -13.5, +2.2
add_box("court_red",   c1x, c1y, 0.04, 24.5, 14.2, 0.02)
add_box("court_green", c1x, c1y, 0.055, 21.5, 11.6, 0.02)
# White boundary & center lines
for dy in (-5.75, +5.75):
    add_box("court_line", c1x, c1y + dy, 0.07, 21.6, 0.12, 0.01)
for dx in (-10.75, 0.0, +10.75):
    add_box("court_line", c1x + dx, c1y, 0.07, 0.12, 11.6, 0.01)
# Center circle & basketball hoops
for i in range(24):
    a = 2 * math.pi * i / 24
    add_box("court_line", c1x + 2.4 * math.cos(a), c1y + 2.4 * math.sin(a), 0.07, 0.45, 0.12, 0.01, rot_z=a)
for sx in (-11.2, +11.2):
    add_box("fence_black", c1x + sx, c1y, 1.65, 0.12, 0.12, 3.30)
    add_box("sign_white",  c1x + sx * 0.94, c1y, 3.05, 0.08, 1.60, 1.05)
    add_box("cornice_red", c1x + sx * 0.90, c1y, 2.75, 0.45, 0.45, 0.05)

# Sports Court 2 (East side, oriented North-South — Volleyball/Basketball, SAT_04!)
c2x, c2y = +17.5, +1.5
add_box("court_red",   c2x, c2y, 0.04, 15.6, 23.5, 0.02)
add_box("court_green", c2x, c2y, 0.055, 12.6, 20.5, 0.02)
for dx in (-6.25, +6.25):
    add_box("court_line", c2x + dx, c2y, 0.07, 0.12, 20.6, 0.01)
for dy in (-10.25, 0.0, +10.25):
    add_box("court_line", c2x, c2y + dy, 0.07, 12.6, 0.12, 0.01)
# Volleyball net posts
for dx in (-6.6, +6.6):
    add_box("fence_black", c2x + dx, c2y, 1.25, 0.10, 0.10, 2.50)
add_box("court_line", c2x, c2y, 2.15, 13.2, 0.04, 0.75)

# --- Front Piazzale Landscaped Planter Beds & Benches (Via d'Aragona, OSM ways 61556980..99) ---
planters_north = [
    (-39.0, -39.2, -27.5, -33.0),
    (-24.8, -39.2, -13.8, -33.2),
    (+13.8, -39.2, +25.5, -33.2),
    (+28.0, -39.2, +39.0, -33.0),
]
for x0, y0, x1, y1 in planters_north:
    # Stone curb + lawn + trimmed perimeter hedge
    add_box_minmax("trani_stone", x0, y0, 0.0, x1, y1, 0.24)
    add_box_minmax("hedge_green", x0 + 0.25, y0 + 0.25, 0.24, x1 - 0.25, y1 - 0.25, 0.32)
    # Low clipped boxwood hedge border (kept realistic height 0.75m so facade is 100% unobstructed!)
    hw = 0.55
    add_box_minmax("hedge_green", x0 + 0.2, y0 + 0.2, 0.24, x1 - 0.2, y0 + 0.2 + hw, 0.78)
    add_box_minmax("hedge_green", x0 + 0.2, y1 - 0.2 - hw, 0.24, x1 - 0.2, y1 - 0.2, 0.78)
    add_box_minmax("hedge_green", x0 + 0.2, y0 + 0.21 + hw, 0.24, x0 + 0.2 + hw, y1 - 0.21 - hw, 0.78)
    add_box_minmax("hedge_green", x1 - 0.2 - hw, y0 + 0.21 + hw, 0.24, x1 - 0.2, y1 - 0.21 - hw, 0.78)

# Park benches on the front piazzale (observed in test_lookmap.png & ALA_03!)
for bx in (-12.5, +12.5):
    add_box("wood_portal", bx, -35.8, 0.45, 1.85, 0.55, 0.08)
    add_box("wood_portal", bx, -35.55, 0.72, 1.85, 0.08, 0.45)
    for lx in (-0.75, +0.75):
        add_box("fence_black", bx + lx, -35.75, 0.24, 0.08, 0.50, 0.48)

# --- West Side Planters along Via Alfredo Casardi ---
for y0, y1 in [(-27.0, -12.0), (-9.0, +10.0), (+22.5, +33.0)]:
    add_box_minmax("trani_stone", -45.2, y0, 0.0, -41.2, y1, 0.22)
    add_box_minmax("hedge_green", -44.9, y0 + 0.25, 0.22, -41.5, y1 - 0.25, 0.72)

# --- East Side Garden Wall & Black Iron Fence along Via Ruggiero Vitrani (ALA_06..09) ---
add_box_minmax("hedge_green", +40.2, -28.0, 0.0, +45.2, +33.5, 0.12)
add_box_minmax("trani_stone", +45.3, -29.5, 0.0, +45.75, +34.5, 0.65)
add_box("fence_black", +45.52, +2.5, 1.95, 0.06, 64.0, 0.06)
add_box("fence_black", +45.52, +2.5, 0.75, 0.06, 64.0, 0.05)
for fy_i in range(128):
    fy = -29.2 + fy_i * 0.50
    add_box("fence_black", +45.52, fy, 1.35, 0.04, 0.04, 1.35)

# --- South Side Perimeter Stone Wall, Teal-Green Security Fence & Courtyard Gates (Via Liberta, SV_0556..0576) ---
# Rustic stone wall + teal fence in front of South block & courtyard driveways
add_box_minmax("rustic_base", -22.8, +35.6, 0.0, +22.8, +36.05, 1.15)
add_box("fence_teal",  0.0,   +35.82, 2.75, 45.6, 0.06, 0.06)
add_box("fence_teal",  0.0,   +35.82, 1.85, 45.6, 0.05, 0.05)
for fx_i in range(92):
    fx = -22.6 + fx_i * 0.495
    add_box("fence_teal", fx, +35.82, 1.98, 0.04, 0.04, 1.65)

# Driveway gates connecting Via Liberta to Courtyard (West gate X: -28.4..-22.8 in SV_0576; East gate X: +22.8..+28.4 in SV_0556)
for gx0, gx1, gmat in [(-28.4, -22.8, "fence_teal"), (+22.8, +28.4, "fence_black")]:
    gcx = 0.5 * (gx0 + gx1)
    gw = gx1 - gx0
    add_box(gmat, gcx, +34.2, 2.25, gw, 0.07, 0.07)
    add_box(gmat, gcx, +34.2, 0.35, gw, 0.07, 0.55)
    for k in range(18):
        add_box(gmat, gx0 + (k + 0.5) * (gw / 18), +34.2, 1.25, 0.04, 0.04, 2.05)


# ---------------------------------------------------------------------------
# Finalize BMesh objects into Clean Blender Scene Hierarchy
# ---------------------------------------------------------------------------
root_col = bpy.data.collections.new("Liceo_Casardi_Sede_Centrale")
scene.collection.children.link(root_col)

total_verts = 0
total_faces = 0
for key, bm in BMS.items():
    if len(bm.verts) == 0:
        bm.free()
        continue
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(MATS[key].name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(MATS[key].name, mesh)
    obj.data.materials.append(MATS[key])
    root_col.objects.link(obj)
    total_verts += len(mesh.vertices)
    total_faces += len(mesh.polygons)

print(f"BUILT CASARDI MODEL: {len(root_col.objects)} material-grouped objects, {total_verts} verts, {total_faces} faces")


# ---------------------------------------------------------------------------
# Export Clean GLB + OBJ/MTL + Native .blend BEFORE adding cameras/lights
# (so the exported 3D asset contains pure architectural geometry & materials!)
# ---------------------------------------------------------------------------
glb_path = OUT_DIR / "casardi_sede_centrale.glb"
obj_path = OUT_DIR / "casardi_sede_centrale.obj"
blend_path = OUT_DIR / "casardi_sede_centrale.blend"

bpy.ops.export_scene.gltf(
    filepath=str(glb_path),
    export_format="GLB",
    export_apply=True,
    export_materials="EXPORT",
    export_cameras=False,
    export_lights=False,
)
bpy.ops.wm.obj_export(
    filepath=str(obj_path),
    export_materials=True,
    export_triangulated_mesh=False,
)


# ---------------------------------------------------------------------------
# Setup Crisp Mediterranean Architectural Daylight & Render 6 Multi-Angle Views
# ---------------------------------------------------------------------------
world = bpy.data.worlds.new("CasardiSky")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs["Color"].default_value = (0.58, 0.72, 0.92, 1.0)
bg.inputs["Strength"].default_value = 1.10

# Warm Mediterranean Sun from NNW-high so North Main Facade AND Courtyard are sculpted with crisp shadows
sun_data = bpy.data.lights.new(name="Sun_Main", type="SUN")
sun_data.energy = 3.6
sun_data.color = (1.0, 0.96, 0.90)
sun_data.angle = math.radians(1.8)
sun_obj = bpy.data.objects.new(name="Sun_Main", object_data=sun_data)
scene.collection.objects.link(sun_obj)
sun_obj.rotation_euler = (math.radians(46.0), math.radians(18.0), math.radians(148.0))

# Secondary gentle fill sun from South-West so South/West facades are also well-lit
fill_data = bpy.data.lights.new(name="Sun_Fill", type="SUN")
fill_data.energy = 1.15
fill_data.color = (0.88, 0.93, 1.0)
fill_data.angle = math.radians(8.0)
fill_obj = bpy.data.objects.new(name="Sun_Fill", object_data=fill_data)
scene.collection.objects.link(fill_obj)
fill_obj.rotation_euler = (math.radians(55.0), math.radians(-12.0), math.radians(-35.0))

# Save native .blend with lighting ready to inspect/edit in Blender
bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))

scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.use_denoising = False
scene.cycles.samples = 36
scene.render.resolution_x = 1600
scene.render.resolution_y = 1000
scene.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items] else "Filmic"

cam_data = bpy.data.cameras.new("RenderCam")
cam_obj = bpy.data.objects.new("RenderCam", cam_data)
scene.collection.objects.link(cam_obj)
scene.camera = cam_obj


def look_at(cam, pos, target, lens_mm=32.0):
    cam.location = Vector(pos)
    cam.data.lens = lens_mm
    cam.data.clip_end = 500.0
    direction = Vector(target) - Vector(pos)
    rot_quat = direction.to_track_quat("-Z", "Y")
    cam.rotation_euler = rot_quat.to_euler()


VIEWS = [
    ("render_01_front_via_aragona.png",   (  0.0, -96.0, 12.5), (  0.0, -30.5,  6.8), 28.0),
    ("render_02_pronao_ingresso_100.png", ( -7.5, -52.5,  6.2), (  0.0, -31.8,  7.0), 32.0),
    ("render_03_birdseye_3q_NE.png",      (+76.0, -82.0, 46.0), (  0.0,  -2.0,  5.0), 34.0),
    ("render_04_birdseye_3q_SW.png",      (-78.0, +84.0, 46.0), (  0.0,  +2.0,  5.0), 34.0),
    ("render_05_cortile_ed_esedra.png",   ( +8.0, +24.0, 22.0), ( -2.0, -15.0,  6.5), 26.0),
    ("render_06_zenith_coperture.png",    (  0.0,  -1.0,138.0), (  0.0,   0.0,  0.0), 35.0),
]

for fname, cpos, ctgt, flens in VIEWS:
    look_at(cam_obj, cpos, ctgt, lens_mm=flens)
    out_img = OUT_DIR / fname
    scene.render.filepath = str(out_img)
    bpy.ops.render.render(write_still=True)
    print("Rendered", out_img.name)

print("ALL EXPORTS AND RENDERS COMPLETE!")
