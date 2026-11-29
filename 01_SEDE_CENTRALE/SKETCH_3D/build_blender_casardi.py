#!/usr/bin/env python3
"""Blender 4.3 High-Detail Architectural & Walkable Interior Reconstruction of
Liceo Classico Statale 'Alfredo Casardi' — Via Ferdinando I d'Aragona 100, Barletta.

STRICT RULES:
  - ZERO pasted photos / ZERO phototextures.
  - Every exterior detail extracted from 1:1 visual inspection of the 646-image
    Google Street View / Apple Look Around / Mapillary / Satellite survey:
      * True cross-shaped raised central block merging into the semicircular courtyard Exedra
      * Vertical rectangular stone fin/rostrum crowning both semicircular Trani stone piers
      * Deep recessed square upper loggia with 3x3 champagne-gold mullions, railing & IT/EU flags
      * Entrance portal with colored PON plaques, linear ceiling neon, white marble sign & open glazed inner doors
      * Double-profile champagne-gold window frames, varied roller shutters, ground-floor security grilles, transparent glass
      * Cornice floodlights on brackets, downspouts with collars, CCTV cameras, rooftop technical volume & skylights
      * Regulation FIP basketball court (3-pt arcs, keys, gooseneck hoops, backboards, orange rims & nets) + volleyball court
      * Courtyard twin side stairs & glass greenhouse, realistic Mediterranean umbrella pines, NE palm tree, streetlamps, crosswalks
  - Full walkable generic interiors across all wings & floors:
      * Grand Entrance Atrium with columns, reception & twin-flight monumental staircase
      * Semicircular Ground Auditorium & First-Floor Aula Magna inside the Exedra
      * Continuous C-ring walkable corridors on Ground & First Floor + South Block corridors & Indoor Gym
      * ~28 classrooms, labs & offices around the corridors with openable doorways, desks, chairs & blackboards.
"""
import math
import random
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector, Matrix

OUT_DIR = Path("/home/user/raccoltacasardi/01_SEDE_CENTRALE/SKETCH_3D")
OUT_DIR.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# GAME=1 — cattura degli oggetti dinamici per il gioco in prima persona.
# Con GAME=0 (default) nessuno di questi rami viene toccato: build identiche
# alla v8 (verificato: GLB 6.704.770 triangoli, byte-identico alla release).
# Con GAME=1: porte, ant finestre, sedie e banchi vengono sottratti alla
# geometria statica e registrati come template + istanze per 09_GIOCO.
# ---------------------------------------------------------------------------
GAME = __import__("os").environ.get("GAME", "0") == "1"
GAME_TPL = []      # template locali: {"kind","bags":{mat:bmesh},"meta"}
GAME_INST = []     # istanze: {"tpl": idx, "x","y","z","ry","state0","meta"}
GAME_RAMPS = []    # rampe/scale: {"x0","y0","x1","y1","z0","z1","w"} (assi-allineate)
GAME_ROOMS = []    # rettangoli pavimento arredato (extra superfici calpestabili)
_CAP = None        # capture attivo: {"bags": {mat: bmesh}}


class _dyn_cap:
    """Cattura tutta la geometria emessa durante il blocco e la registra come
    template (in coordinate locali, pose chiusa) + istanza."""

    def __init__(self, kind, pivot, rot_built, rot_closed, meta=None):
        self.kind = kind
        self.pivot = pivot
        self.rot_built = rot_built
        self.rot_closed = rot_closed
        self.meta = dict(meta or {})
        self._prev = None

    def __enter__(self):
        global _CAP
        if not GAME:
            return self
        self._prev = _CAP
        _CAP = {"bags": {}}
        return self

    def __exit__(self, *exc):
        global _CAP
        if not GAME:
            return False
        cap, _CAP = _CAP, self._prev
        if exc[0] is None and cap["bags"]:
            _game_register(cap["bags"], self.kind, self.pivot,
                           self.rot_built, self.rot_closed, self.meta)
        return False


def _game_register(bags, kind, pivot, rot_built, rot_closed, meta):
    """Trasforma i vertici catturati in coordinate locali (pose chiusa),
    riutilizza un template esistente identico o ne crea uno nuovo."""
    import math as _m
    cb, sb = _m.cos(-rot_built), _m.sin(-rot_built)
    px, py, pz = pivot
    local = {}
    nverts = 0
    for mk, bm in bags.items():
        bm.normal_update()
        verts, idx, vmap = [], [], {}
        for f in bm.faces:
            fi = []
            for v in f.verts:
                key = v.index
                if key not in vmap:
                    dx, dy, dz = v.co.x - px, v.co.y - py, v.co.z - pz
                    lx = dx * cb - dy * sb
                    ly = dx * sb + dy * cb
                    vmap[key] = len(verts)
                    verts.append((lx, ly, dz))
                fi.append(vmap[key])
            # winding: la pose chiusa puo' specchiare se rot_built != rot_closed
            # (entrambe rotazioni proprie -> winding invariato)
            idx.append(tuple(fi))
        if verts:
            local[mk] = (verts, idx)
            nverts += len(verts)
    if not local:
        return
    # firma del template: tipo + materiali + vertici (tolleranza 1e-4)
    mats = tuple(sorted(local.keys()))
    sig = (kind, mats, nverts)
    tpl_id = None
    for i, t in enumerate(GAME_TPL):
        if t["sig"] != sig:
            continue
        # confronto coordinate con il primo template
        ok = True
        ref = t["local"]
        for mk in mats:
            rv, _ = ref[mk]
            lv, _ = local[mk]
            if len(rv) != len(lv):
                ok = False
                break
            for (a, b) in zip(rv, lv):
                if abs(a[0] - b[0]) > 1e-4 or abs(a[1] - b[1]) > 1e-4 or abs(a[2] - b[2]) > 1e-4:
                    ok = False
                    break
            if not ok:
                break
        if ok:
            tpl_id = i
            break
    if tpl_id is None:
        tpl_id = len(GAME_TPL)
        GAME_TPL.append({"kind": kind, "sig": sig, "local": local, "meta": dict(meta)})
    GAME_INST.append({"tpl": tpl_id, "x": px, "y": py, "z": pz,
                      "ry": rot_closed, "state0": rot_built - rot_closed,
                      "meta": dict(meta)})


def _game_ramp(x0, y0, x1, y1, z0, z1, w=0.0):
    """Registra un tratto di scale/gradini come rampa calpestabile + esenzione
    dai voxel di collisione. (x0,y0)-(x1,y1) = asse di corrimano; w = larghezza."""
    if not GAME:
        return
    dx, dy = abs(x1 - x0), abs(y1 - y0)
    if dx >= dy:
        axis, cy = "x", 0.5 * (y0 + y1)
        c0, c1 = cy - 0.5 * w, cy + 0.5 * w
        r0, r1 = min(x0, x1), max(x0, x1)
    else:
        axis, cx = "y", 0.5 * (x0 + x1)
        c0, c1 = cx - 0.5 * w, cx + 0.5 * w
        r0, r1 = min(y0, y1), max(y0, y1)
    GAME_RAMPS.append({"axis": axis, "c0": c0, "c1": c1,
                       "r0": r0, "r1": r1, "z0": z0, "z1": z1})


def _game_room(x0, y0, x1, y1, z):
    if GAME:
        GAME_ROOMS.append({"x0": min(x0, x1), "y0": min(y0, y1),
                           "x0m": max(x0, x1), "y0m": max(y0, y1), "z": z})


bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = 1.0


def srgb_to_lin(c):
    return tuple(((x / 255.0) ** 2.2) for x in c) + (1.0,)


def _scale_rgb(lin, k):
    return (min(1.0, lin[0] * k), min(1.0, lin[1] * k), min(1.0, lin[2] * k), 1.0)


def make_mat(name, rgb255, roughness=0.65, metallic=0.0, alpha=1.0,
             pattern="plaster", tex_scale=14.0, bump=0.12, var=0.05,
             rough_var=0.10, coat=0.0, emission=0.0):
    """Procedural PBR material factory.

    ZERO photographic textures: every surface detail (plaster grain, travertine
    banding, road aggregate, tile joints, wood grain, bark relief) is generated
    with procedural noise / wave / brick / voronoi nodes and a real bump normal.
    The Principled defaults are kept in sync so the exported glTF still carries
    the correct base colour / roughness / metallic factors.
    """
    m = bpy.data.materials.new(name=name)
    m.use_nodes = True
    nt = m.node_tree
    nodes, links = nt.nodes, nt.links
    bsdf = nodes.get("Principled BSDF")
    base = srgb_to_lin(rgb255)

    # Keep exporter-friendly flat factors in sync with the procedural look
    bsdf.inputs["Base Color"].default_value = base
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    # Viewport / Solid-shading colour: without this the .blend opens all-grey even
    # though the Cycles materials are coloured.
    m.diffuse_color = base
    m.roughness = roughness
    m.metallic = metallic
    if "Coat Weight" in bsdf.inputs and coat > 0.0:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.05
    if "IOR" in bsdf.inputs and pattern in ("glass",):
        bsdf.inputs["IOR"].default_value = 1.46

    if alpha < 0.999:
        bsdf.inputs["Alpha"].default_value = alpha
        if hasattr(m, "surface_render_method"):
            m.surface_render_method = "BLENDED"
        if hasattr(m, "blend_method"):
            m.blend_method = "BLEND"

    if pattern == "flat":
        return m

    tex = nodes.new("ShaderNodeTexCoord")
    tex.location = (-1150, 0)
    out_sock = tex.outputs["Object"]

    # Optional anisotropic mapping (bark / wood grain stretch)
    def mapped(sx, sy, sz):
        mp = nodes.new("ShaderNodeMapping")
        mp.location = (-980, -260)
        mp.inputs["Scale"].default_value = (sx, sy, sz)
        links.new(out_sock, mp.inputs["Vector"])
        return mp.outputs["Vector"]

    def noise(vec, scale, detail=6.0, rough=0.55, distortion=0.0):
        n = nodes.new("ShaderNodeTexNoise")
        n.location = (-780, 0)
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = rough
        n.inputs["Distortion"].default_value = distortion
        links.new(vec, n.inputs["Vector"])
        return n

    def ramp(fac_sock, c0, c1, p0=0.32, p1=0.68):
        r = nodes.new("ShaderNodeValToRGB")
        r.location = (-540, 120)
        r.color_ramp.elements[0].position = p0
        r.color_ramp.elements[0].color = c0
        r.color_ramp.elements[1].position = p1
        r.color_ramp.elements[1].color = c1
        links.new(fac_sock, r.inputs["Fac"])
        return r

    def bump_node(height_sock, strength, distance=0.06, normal_out=True):
        b = nodes.new("ShaderNodeBump")
        b.location = (-320, -320)
        b.inputs["Strength"].default_value = strength
        b.inputs["Distance"].default_value = distance
        links.new(height_sock, b.inputs["Height"])
        links.new(b.outputs["Normal"], bsdf.inputs["Normal"])

    c_dark = _scale_rgb(base, 1.0 - var)
    c_light = _scale_rgb(base, 1.0 + var)

    if pattern in ("plaster", "stucco"):
        n1 = noise(out_sock, tex_scale * 0.9, detail=6.0, rough=0.6)
        r = ramp(n1.outputs["Fac"], c_dark, c_light)
        links.new(r.outputs["Color"], bsdf.inputs["Base Color"])
        n2 = noise(out_sock, tex_scale * 18.0, detail=8.0, rough=0.75)
        bump_node(n2.outputs["Fac"], bump, distance=0.02)
        rr = ramp(n2.outputs["Fac"], (roughness * 0.86,) * 3 + (1.0,),
                  (min(1.0, roughness * 1.14),) * 3 + (1.0,))

    elif pattern == "stucco_dirt":
        # Intonaco reale: macchie larghe di patina + COLATURE VERTICALI sotto davanzali e
        # cornicioni (rumore stirato in Z) + grana fine. E' cio' che manca a un modello
        # "pulito" per sembrare un edificio vero.
        # scala METRICA: le coordinate oggetto sono in metri, quindi 0,5 = chiazze di ~2 m
        # e 0,035 in Z = colature lunghe ~10 m
        n1 = noise(out_sock, 0.30, detail=7.0, rough=0.68)
        n_streak = noise(out_sock, 2.40, detail=8.0, rough=0.75)
        mix_s = nodes.new("ShaderNodeMix")
        mix_s.data_type = "FLOAT"
        mix_s.location = (-560, -40)
        mix_s.inputs[0].default_value = 0.55
        links.new(n1.outputs["Fac"], mix_s.inputs[2])
        links.new(n_streak.outputs["Fac"], mix_s.inputs[3])
        c_dirt = _scale_rgb(base, 1.0 - var * 2.8)
        r = ramp(mix_s.outputs[0], c_dirt, c_light, 0.34, 0.78)
        links.new(r.outputs["Color"], bsdf.inputs["Base Color"])
        n2 = noise(out_sock, tex_scale * 18.0, detail=8.0, rough=0.75)
        bump_node(n2.outputs["Fac"], bump, distance=0.02)
        rr = ramp(n2.outputs["Fac"], (roughness * 0.88,) * 3 + (1.0,),
                  (min(1.0, roughness * 1.12),) * 3 + (1.0,))

    elif pattern == "stone":
        # Travertine: horizontal sedimentary banding + fine porous grain
        w = nodes.new("ShaderNodeTexWave")
        w.location = (-780, 160)
        w.wave_type = "BANDS"
        w.bands_direction = "Z"
        w.inputs["Scale"].default_value = tex_scale * 0.22
        w.inputs["Distortion"].default_value = 2.2
        w.inputs["Detail"].default_value = 2.0
        links.new(out_sock, w.inputs["Vector"])
        n1 = noise(out_sock, tex_scale * 2.4, detail=8.0, rough=0.7)
        mix_h = nodes.new("ShaderNodeMix")
        mix_h.data_type = "FLOAT"
        mix_h.location = (-560, -120)
        mix_h.inputs[0].default_value = 0.45
        links.new(w.outputs["Fac"], mix_h.inputs[2])
        links.new(n1.outputs["Fac"], mix_h.inputs[3])
        r = ramp(mix_h.outputs[0], c_dark, c_light, 0.25, 0.8)
        links.new(r.outputs["Color"], bsdf.inputs["Base Color"])
        n2 = noise(out_sock, tex_scale * 12.0, detail=8.0, rough=0.8)
        bump_node(n2.outputs["Fac"], bump * 1.25, distance=0.03)
        rr = ramp(n2.outputs["Fac"], (roughness * 0.85,) * 3 + (1.0,),
                  (min(1.0, roughness * 1.2),) * 3 + (1.0,))

    elif pattern == "bugnato":
        # Rough pebble-dash / bush-hammered travertine plinth (as on the real base course)
        v = nodes.new("ShaderNodeTexVoronoi")
        v.location = (-780, 0)
        v.inputs["Scale"].default_value = tex_scale * 5.0
        links.new(out_sock, v.inputs["Vector"])
        r = ramp(v.outputs["Distance"], c_dark, c_light, 0.0, 0.85)
        links.new(r.outputs["Color"], bsdf.inputs["Base Color"])
        bump_node(v.outputs["Distance"], bump * 1.9, distance=0.03)
        rr = ramp(v.outputs["Distance"], (roughness * 0.9,) * 3 + (1.0,),
                  (min(1.0, roughness * 1.1),) * 3 + (1.0,))

    elif pattern == "tiles":
        # Stone / concrete paving slabs with recessed mortar joints
        br = nodes.new("ShaderNodeTexBrick")
        br.location = (-780, 0)
        br.offset = 0.5
        br.inputs["Scale"].default_value = tex_scale * 0.55
        br.inputs["Mortar Size"].default_value = 0.012
        br.inputs["Brick Width"].default_value = 0.55
        br.inputs["Row Height"].default_value = 0.42
        br.inputs["Color1"].default_value = c_light
        br.inputs["Color2"].default_value = _scale_rgb(base, 1.0 - var * 0.6)
        br.inputs["Mortar"].default_value = _scale_rgb(base, 0.62)
        links.new(out_sock, br.inputs["Vector"])
        links.new(br.outputs["Color"], bsdf.inputs["Base Color"])
        n2 = noise(out_sock, tex_scale * 9.0, detail=8.0, rough=0.7)
        bump_node(n2.outputs["Fac"], bump, distance=0.02)
        rr = ramp(n2.outputs["Fac"], (roughness * 0.88,) * 3 + (1.0,),
                  (min(1.0, roughness * 1.12),) * 3 + (1.0,))

    elif pattern == "asphalt":
        n1 = noise(out_sock, tex_scale * 0.8, detail=4.0, rough=0.5)
        r = ramp(n1.outputs["Fac"], c_dark, c_light, 0.35, 0.65)
        links.new(r.outputs["Color"], bsdf.inputs["Base Color"])
        agg = noise(out_sock, tex_scale * 42.0, detail=10.0, rough=0.85)
        bump_node(agg.outputs["Fac"], bump * 2.2, distance=0.02)
        rr = ramp(agg.outputs["Fac"], (roughness * 0.92,) * 3 + (1.0,),
                  (min(1.0, roughness * 1.08),) * 3 + (1.0,))

    elif pattern == "gravel":
        v = nodes.new("ShaderNodeTexVoronoi")
        v.location = (-780, 0)
        v.inputs["Scale"].default_value = tex_scale * 12.0
        links.new(out_sock, v.inputs["Vector"])
        r = ramp(v.outputs["Distance"], c_dark, c_light, 0.0, 0.8)
        links.new(r.outputs["Color"], bsdf.inputs["Base Color"])
        bump_node(v.outputs["Distance"], bump * 1.7, distance=0.04)
        rr = None

    elif pattern == "wood":
        vec = mapped(1.0, 1.0, 0.12)
        w = nodes.new("ShaderNodeTexWave")
        w.location = (-780, 160)
        w.wave_type = "RINGS"
        w.inputs["Scale"].default_value = tex_scale * 0.5
        w.inputs["Distortion"].default_value = 5.0
        w.inputs["Detail"].default_value = 3.0
        links.new(vec, w.inputs["Vector"])
        r = ramp(w.outputs["Fac"], c_dark, c_light, 0.3, 0.75)
        links.new(r.outputs["Color"], bsdf.inputs["Base Color"])
        n2 = noise(vec, tex_scale * 6.0, detail=6.0)
        bump_node(n2.outputs["Fac"], bump, distance=0.02)
        rr = None

    elif pattern == "bark":
        vec = mapped(3.0, 3.0, 0.25)
        n1 = noise(vec, tex_scale * 3.0, detail=9.0, rough=0.8, distortion=1.4)
        r = ramp(n1.outputs["Fac"], c_dark, c_light, 0.3, 0.72)
        links.new(r.outputs["Color"], bsdf.inputs["Base Color"])
        bump_node(n1.outputs["Fac"], bump * 2.0, distance=0.05)
        rr = None

    elif pattern == "foliage":
        n1 = noise(out_sock, tex_scale * 2.2, detail=9.0, rough=0.8)
        r = ramp(n1.outputs["Fac"], c_dark, c_light, 0.24, 0.8)
        links.new(r.outputs["Color"], bsdf.inputs["Base Color"])
        bump_node(n1.outputs["Fac"], bump * 2.4, distance=0.06)
        rr = None

    elif pattern == "metal":
        n2 = noise(out_sock, tex_scale * 6.0, detail=6.0)
        bump_node(n2.outputs["Fac"], bump, distance=0.01)
        rr = ramp(n2.outputs["Fac"], (roughness * 0.7,) * 3 + (1.0,),
                  (min(1.0, roughness * 1.35),) * 3 + (1.0,))

    elif pattern == "glass":
        n2 = noise(out_sock, tex_scale, detail=3.0)
        rr = ramp(n2.outputs["Fac"], (roughness,) * 3 + (1.0,),
                  (min(1.0, roughness * 3.4),) * 3 + (1.0,))

    elif pattern == "paint":
        n1 = noise(out_sock, tex_scale * 1.5, detail=5.0)
        r = ramp(n1.outputs["Fac"], c_dark, c_light, 0.3, 0.7)
        links.new(r.outputs["Color"], bsdf.inputs["Base Color"])
        rr = None

    else:
        rr = None

    if rr is not None:
        links.new(rr.outputs["Color"], bsdf.inputs["Roughness"])

    if emission > 0.0 and "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = emission
        bsdf.inputs["Emission Color"].default_value = base

    return m


MATS = {
    # --- Trani stone & plasters (colour + grain read from ALA_01 / ALA_06 / n00047) ---
    "trani_stone":   make_mat("Pietra_Trani_Chiara",     (232, 222, 203), roughness=0.62, pattern="stone",  tex_scale=9.0,  bump=0.16, var=0.05),
    "trani_joint":   make_mat("Pietra_Trani_Fuga",       (204, 198, 185), roughness=0.80, pattern="stone",  tex_scale=13.0, bump=0.22, var=0.06),
    "rustic_base":   make_mat("Zoccolo_Pietra_Bugnata",  (208, 202, 190), roughness=0.86, pattern="bugnato",tex_scale=5.5,  bump=0.25, var=0.07),
    "stucco_main":   make_mat("Intonaco_Crema_Casardi",  (223, 199, 164), roughness=0.74, pattern="stucco_dirt",tex_scale=7.0, bump=0.16, var=0.045),
    "zinc_pipe":     make_mat("Pluviale_Zinco_Chiaro",    (200, 198, 192), roughness=0.42, metallic=0.55, pattern="metal",   tex_scale=8.0,  bump=0.03, var=0.03),
    "paving_apron":  make_mat("Pavimentazione_Isolato",   (178, 173, 164), roughness=0.86, pattern="tiles",   tex_scale=2.1,  bump=0.16, var=0.10),
    "stucco_pink":   make_mat("Intonaco_Rosa_Liberta",   (208, 176, 168), roughness=0.86, pattern="stucco_dirt",tex_scale=6.5, bump=0.18, var=0.05),
    "stucco_white":  make_mat("Intonaco_Bianco_Palestra",(226, 221, 209), roughness=0.88, pattern="plaster",tex_scale=9.0,  bump=0.14, var=0.04),
    "mesh_teal":     make_mat("Rete_Verde_Antisfondamento",(96, 138, 116), roughness=0.55, metallic=0.35, alpha=0.55, pattern="plaster", tex_scale=60.0, bump=0.02, var=0.02),
    "stucco_vitrani":make_mat("Travertino_Est_Vitrani",  (225, 218, 205), roughness=0.72, pattern="stone",  tex_scale=11.0, bump=0.18, var=0.05),
    "stucco_trim":   make_mat("Intonaco_Lesene_Cornici", (232, 223, 207), roughness=0.66, pattern="stucco_dirt",tex_scale=10.0, bump=0.10, var=0.035),
    "cornice_red":   make_mat("Cornicione_Rosso_Granata",(122,  44,  34), roughness=0.60, pattern="paint",  tex_scale=4.0,  bump=0.05, var=0.05),
    "frame_gold":    make_mat("Infissi_Alluminio_Chiaro", (196, 190, 176), roughness=0.46, metallic=0.28, pattern="metal", tex_scale=8.0, bump=0.05),
    "frame_dark":    make_mat("Metallo_Scuro_Infissi",   ( 71,  64,  57), roughness=0.40, metallic=0.55, pattern="metal", tex_scale=8.0, bump=0.05),
    "shutter_wood":  make_mat("Tapparelle_Avvolgibili",  (196, 172, 138), roughness=0.66, pattern="wood",   tex_scale=6.0,  bump=0.08),
    "glass_clear":   make_mat("Vetro_Trasparente_Reale", ( 58,  70,  80), roughness=0.05, metallic=0.0, alpha=0.60, pattern="glass", tex_scale=3.0),
    "wood_portal":   make_mat("Legno_Portone_Noce",      ( 62,  41,  30), roughness=0.50, pattern="wood",   tex_scale=7.0,  bump=0.10),
    "wood_warm":     make_mat("Legno_Arredi_Porte",      (163, 120,  78), roughness=0.55, pattern="wood",   tex_scale=7.0,  bump=0.10),
    "sign_white":    make_mat("Bianco_Marmo_Intonaco",   (243, 241, 235), roughness=0.44, pattern="stone",  tex_scale=16.0, bump=0.05),
    "interior_wall": make_mat("Pareti_Interne_Chiare",   (238, 234, 224), roughness=0.78, pattern="plaster",tex_scale=8.0,  bump=0.12),
    "floor_terrazzo":make_mat("Pavimento_Graniglia",     (206, 199, 186), roughness=0.34, pattern="tiles",  tex_scale=13.0, bump=0.05, var=0.04),
    "floor_parquet": make_mat("Parquet_Palestra_Palco",  (181, 133,  82), roughness=0.42, pattern="wood",   tex_scale=4.0,  bump=0.08),
    "board_slate":   make_mat("Lavagna_Ardesia_Verde",   ( 38,  70,  54), roughness=0.58, pattern="paint",  tex_scale=9.0,  bump=0.04),
    "desk_blue":     make_mat("Blu_Tavoli_Bacheche",     ( 32,  88, 176), roughness=0.46, pattern="paint",  tex_scale=6.0,  bump=0.04),
    "plaque_yellow": make_mat("Giallo_Corrimano_Targhe", (224, 184,  50), roughness=0.44, pattern="paint",  tex_scale=6.0,  bump=0.03),
    "hoop_orange":   make_mat("Arancione_Anello_Basket", (226,  82,  26), roughness=0.36, metallic=0.45, pattern="metal", tex_scale=6.0, bump=0.03),
    "terracotta_pot": make_mat("Cotto_Comignoli",        (176,  96,  62), roughness=0.78, pattern="stone", tex_scale=11.0, bump=0.14, var=0.06),
    "roof_flat":     make_mat("Copertura_Lastrico_Guaina",(137, 134, 129), roughness=0.90, pattern="gravel", tex_scale=3.2,  bump=0.20, var=0.06),
    "wainscot_pearl":make_mat("Boiserie_Corridoio_Perla",(202, 196, 184), roughness=0.58, pattern="paint",  tex_scale=6.0,  bump=0.04),
    "skirting_dark": make_mat("Battiscopa_Marmo_Scuro",  ( 86,  79,  73), roughness=0.34, pattern="stone",  tex_scale=14.0, bump=0.05),
    "bike_lane_red": make_mat("Pista_Ciclabile_Rossa",   (158,  58,  46), roughness=0.82, pattern="asphalt",tex_scale=9.0,  bump=0.10, var=0.05),
    "ctx_ochre":     make_mat("Edificio_Contesto_Ocra",  (219, 189, 128), roughness=0.76, pattern="plaster",tex_scale=5.0,  bump=0.14, var=0.05),
    "ctx_cream":     make_mat("Condominio_Contesto_Chiaro",(226, 222, 212), roughness=0.72, pattern="plaster",tex_scale=5.0, bump=0.14, var=0.05),
    "car_silver":    make_mat("Auto_Grigio_Metallizzato",(178, 182, 188), roughness=0.22, metallic=0.72, pattern="metal", tex_scale=4.0, bump=0.02, coat=1.0),
    "car_blue":      make_mat("Auto_Blu_Scuro",          ( 32,  54,  92), roughness=0.20, metallic=0.66, pattern="metal", tex_scale=4.0, bump=0.02, coat=1.0),
    "pv_panel":      make_mat("Pannelli_Fotovoltaici",   ( 22,  44,  82), roughness=0.16, metallic=0.42, pattern="metal", tex_scale=3.0, bump=0.02),
    "pv_frame":      make_mat("Alluminio_Chiaro",        (203, 207, 211), roughness=0.30, metallic=0.82, pattern="metal", tex_scale=10.0,bump=0.03),
    "paving_light":  make_mat("Pavimentazione_Piazzale", (168, 163, 154), roughness=0.80, pattern="tiles",  tex_scale=1.8,  bump=0.10, var=0.05),
    "asphalt":       make_mat("Asfalto_Strade",          ( 70,  71,  74), roughness=0.90, pattern="asphalt",tex_scale=5.0,  bump=0.14, var=0.06),
    "court_green":   make_mat("Campo_Sportivo_Verde",    ( 40, 128,  86), roughness=0.72, pattern="paint",  tex_scale=7.0,  bump=0.05),
    "court_red":     make_mat("Campo_Sportivo_Rosso",    (162,  54,  44), roughness=0.74, pattern="paint",  tex_scale=7.0,  bump=0.05),
    "court_line":    make_mat("Segnaletica_Bianca",      (243, 243, 240), roughness=0.60, pattern="paint",  tex_scale=9.0,  bump=0.03),
    "hedge_green":   make_mat("Siepi_Prato_Verde",       ( 52, 104,  44), roughness=0.88, pattern="foliage",tex_scale=2.6,  bump=0.30, var=0.10),
    "pine_foliage":  make_mat("Chioma_Pini_Mediterranei",( 38,  68,  36), roughness=0.86, pattern="foliage",tex_scale=2.0,  bump=0.30, var=0.10),
    "pine_foliage_b":make_mat("Chioma_Pini_Chiara",      ( 58,  88,  44), roughness=0.86, pattern="foliage",tex_scale=2.4,  bump=0.30, var=0.10),
    "pine_foliage_c":make_mat("Chioma_Pini_Scura",       ( 27,  50,  28), roughness=0.88, pattern="foliage",tex_scale=1.8,  bump=0.30, var=0.10),
    "palm_frond":    make_mat("Foglie_Palma_Verde",      ( 66, 104,  36), roughness=0.80, pattern="foliage",tex_scale=3.0,  bump=0.22, var=0.12),
    "tree_bark":     make_mat("Corteccia_Tronchi",       ( 84,  62,  46), roughness=0.92, pattern="bark",   tex_scale=2.4,  bump=0.30, var=0.10),
    "fence_black":   make_mat("Ferro_Antracite_Grate",   ( 34,  37,  41), roughness=0.42, metallic=0.62, pattern="metal", tex_scale=5.0, bump=0.04),
    "fence_teal":    make_mat("Recinzione_Verde_Sud",    ( 76, 132, 114), roughness=0.48, metallic=0.42, pattern="metal", tex_scale=5.0, bump=0.04),
    "flag_green":    make_mat("Bandiera_IT_Verde",       (  0, 132,  66), roughness=0.62, pattern="paint",  tex_scale=3.0, bump=0.02),
    "flag_red":      make_mat("Bandiera_IT_Rosso",       (198,  34,  42), roughness=0.62, pattern="paint",  tex_scale=3.0, bump=0.02),
    "flag_eu":       make_mat("Bandiera_UE_Blu",         (  0,  50, 148), roughness=0.62, pattern="paint",  tex_scale=3.0, bump=0.02),
    # --- new street / vehicle / context materials for the realism pass ---
    "kerb_stone":    make_mat("Cordolo_Marciapiede",     (196, 192, 184), roughness=0.78, pattern="stone",  tex_scale=10.0, bump=0.12),
    "manhole_iron":  make_mat("Chiusino_Ghisia",         ( 74,  72,  70), roughness=0.55, metallic=0.60, pattern="metal", tex_scale=4.0, bump=0.10),
    "car_tyre":      make_mat("Pneumatico_Gomma",        ( 26,  26,  28), roughness=0.92, pattern="gravel", tex_scale=14.0,bump=0.05),
    "car_glass":     make_mat("Vetri_Auto",              ( 38,  44,  50), roughness=0.10, metallic=0.20, pattern="glass", tex_scale=3.0),
    "car_dark":      make_mat("Auto_Grafite",            ( 54,  56,  60), roughness=0.24, metallic=0.70, pattern="metal", tex_scale=4.0, bump=0.02, coat=1.0),
    "car_white":     make_mat("Auto_Bianco",             (226, 226, 224), roughness=0.26, metallic=0.30, pattern="metal", tex_scale=4.0, bump=0.02, coat=1.0),
    "car_red":       make_mat("Auto_Rosso",              (146,  34,  34), roughness=0.24, metallic=0.55, pattern="metal", tex_scale=4.0, bump=0.02, coat=1.0),
    "ctx_window":    make_mat("Finestre_Contesto_Scure", ( 52,  56,  62), roughness=0.18, metallic=0.25, pattern="glass", tex_scale=4.0),
    "balcony_rail":  make_mat("Ringhiere_Balconi",       (156, 160, 164), roughness=0.34, metallic=0.72, pattern="metal", tex_scale=9.0, bump=0.03),
    "soil_dark":     make_mat("Terreno_Aiuole",          ( 84,  70,  54), roughness=0.94, pattern="gravel", tex_scale=6.0,  bump=0.18, var=0.10),
    "grass_dry":     make_mat("Prato_Aiuole",            ( 96, 130,  54), roughness=0.90, pattern="foliage",tex_scale=3.2,  bump=0.22, var=0.12),
    "ground_far":    make_mat("Suolo_Urbano_Lontano",   (150, 146, 138), roughness=0.92, pattern="asphalt",tex_scale=0.25, bump=0.06, var=0.06),
    "road_patch":    make_mat("Ripresa_Asfalto",         ( 60,  61,  64), roughness=0.88, pattern="asphalt",tex_scale=7.0,  bump=0.12, var=0.07),
}


# Geometry is accumulated in two independent bucket sets so the triangle budget of the
# SCHOOL BUILDING can be measured exactly, excluding trees, cars, street and neighbours.
CTX = False
BMS = {k: bmesh.new() for k in MATS}
BMS_CTX = {k: bmesh.new() for k in MATS}
# v6.1: ogni materiale accumula blocchi di ~CHUNK elementi gia' convertiti in mesh.
# Un unico bmesh gigante costa O(n^2): 6000 box = 48 s, a blocchi = 2,3 s.
CHUNK = 250
CHUNKS = {k: [] for k in MATS}
CHUNKS_CTX = {k: [] for k in MATS}
_COUNT = {k: 0 for k in MATS}
_COUNT_CTX = {k: 0 for k in MATS}
_CHUNK_OF = {id(BMS): CHUNKS, id(BMS_CTX): CHUNKS_CTX}
_CNT_OF = {id(BMS): _COUNT, id(BMS_CTX): _COUNT_CTX}


def _bm(mat_key):
    if _CAP is not None:
        # GAME=1: geometria dinamica -> borsa di cattura (mai nei chunk statici)
        return _CAP["bags"].setdefault(mat_key, bmesh.new())
    bags = BMS_CTX if CTX else BMS
    chunks = CHUNKS_CTX if CTX else CHUNKS
    counts = _COUNT_CTX if CTX else _COUNT
    counts[mat_key] += 1
    if counts[mat_key] >= CHUNK:
        me = bpy.data.meshes.new("_chunk")
        bags[mat_key].to_mesh(me)
        chunks[mat_key].append(me)
        bags[mat_key].free()
        bags[mat_key] = bmesh.new()
        counts[mat_key] = 0
    return bags[mat_key]


def add_box(mat_key, cx, cy, cz, sx, sy, sz, rot_z=0.0, rot_x=0.0, rot_y=0.0):
    if sx <= 1e-4 or sy <= 1e-4 or sz <= 1e-4:
        return
    if PRUNE and max(abs(sx), abs(sy), abs(sz)) < PRUNE:
        return
    bm = _bm(mat_key)
    ret = bmesh.ops.create_cube(bm, size=1.0)
    mat = Matrix.Translation((cx, cy, cz))
    if abs(rot_z) > 1e-6:
        mat = mat @ Matrix.Rotation(rot_z, 4, "Z")
    if abs(rot_y) > 1e-6:
        mat = mat @ Matrix.Rotation(rot_y, 4, "Y")
    if abs(rot_x) > 1e-6:
        mat = mat @ Matrix.Rotation(rot_x, 4, "X")
    mat = mat @ Matrix.Diagonal((sx, sy, sz, 1.0))
    bmesh.ops.transform(bm, matrix=mat, verts=ret["verts"])


def add_box_mm(mat_key, x0, y0, z0, x1, y1, z1):
    add_box(
        mat_key,
        0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1),
        abs(x1 - x0), abs(y1 - y0), abs(z1 - z0),
    )


def add_rod(mat_key, p0, p1, radius=0.04, segs=8):
    segs = max(3, int(round(segs * SEGF)))
    v0, v1 = Vector(p0), Vector(p1)
    dv = v1 - v0
    L = dv.length
    if L <= 1e-4:
        return
    bm = _bm(mat_key)
    ret = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=True, segments=segs, radius1=radius, radius2=radius, depth=L)
    quat = dv.normalized().to_track_quat("Z", "X")
    mat = Matrix.Translation(0.5 * (v0 + v1)) @ quat.to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=mat, verts=ret["verts"])


def add_prism_xy(mat_key, poly_xy, z0, z1):
    if z1 <= z0 + 1e-4 or len(poly_xy) < 3:
        return
    bm = _bm(mat_key)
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


def add_cyl_z(mat_key, cx, cy, z0, z1, radius, segs=20, half_front=False):
    segs = max(4, int(round(segs * SEGF)))
    pts = []
    if half_front:
        for i in range(segs + 1):
            a = math.pi + (math.pi * i / segs)
            pts.append((cx + math.cos(a) * radius, cy + math.sin(a) * radius))
    else:
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            pts.append((cx + math.cos(a) * radius, cy + math.sin(a) * radius))
    add_prism_xy(mat_key, pts, z0, z1)


def add_icosphere(mat_key, cx, cy, cz, rx, ry, rz, subdivisions=2, rot=None):
    bm = _bm(mat_key)
    ret = bmesh.ops.create_icosphere(bm, subdivisions=subdivisions, radius=1.0)
    mat = Matrix.Translation((cx, cy, cz))
    if rot is not None:
        mat = mat @ rot
    mat = mat @ Matrix.Diagonal((rx, ry, rz, 1.0))
    bmesh.ops.transform(bm, matrix=mat, verts=ret["verts"])


# ---------------------------------------------------------------------------
# Detail generators: extruded moulding profiles, lathe-turned solids, tubes
# ---------------------------------------------------------------------------
def add_sweep(mat_key, p0, p1, profile, up=(0.0, 0.0, 1.0)):
    """Extrude a closed 2-D profile [(u,v), ...] along the straight path p0 -> p1.

    This is how real cornices, plinths, handrails and sills are built: a moulded
    cross-section swept along the run, instead of a plain rectangular box.
    """
    a, b = Vector(p0), Vector(p1)
    d = b - a
    if d.length < 1e-6 or len(profile) < 3:
        return
    d.normalize()
    upv = Vector(up)
    right = d.cross(upv)
    if right.length < 1e-6:
        right = d.cross(Vector((1.0, 0.0, 0.0)))
    right.normalize()
    upn = right.cross(d).normalized()
    bm = _bm(mat_key)
    r0, r1 = [], []
    for (u, v) in profile:
        off = right * u + upn * v
        r0.append(bm.verts.new(a + off))
        r1.append(bm.verts.new(b + off))
    n = len(profile)
    for i in range(n):
        j = (i + 1) % n
        try:
            bm.faces.new([r0[i], r0[j], r1[j], r1[i]])
        except ValueError:
            pass
    try:
        bm.faces.new(list(reversed(r0)))
    except ValueError:
        pass
    try:
        bm.faces.new(r1)
    except ValueError:
        pass


def add_lathe(mat_key, cx, cy, z0, profile_rz, segs=16):
    segs = max(4, int(round(segs * SEGF)))
    """Revolve a (radius, dz) profile around the vertical axis: balusters, corbels,
    column bases, bosses, knobs — real turned solids."""
    if len(profile_rz) < 2:
        return
    bm = _bm(mat_key)
    rings = []
    for (r, dz) in profile_rz:
        if r <= 1e-5:
            rings.append([bm.verts.new((cx, cy, z0 + dz))])
        else:
            ring = []
            for s_i in range(segs):
                ang = 2.0 * math.pi * s_i / segs
                ring.append(bm.verts.new((cx + r * math.cos(ang), cy + r * math.sin(ang), z0 + dz)))
            rings.append(ring)
    for i in range(len(rings) - 1):
        ra, rb = rings[i], rings[i + 1]
        if len(ra) == 1 and len(rb) > 1:
            for s_i in range(len(rb)):
                try:
                    bm.faces.new([ra[0], rb[s_i], rb[(s_i + 1) % len(rb)]])
                except ValueError:
                    pass
        elif len(rb) == 1 and len(ra) > 1:
            for s_i in range(len(ra)):
                try:
                    bm.faces.new([ra[s_i], ra[(s_i + 1) % len(ra)], rb[0]])
                except ValueError:
                    pass
        elif len(ra) == len(rb) and len(ra) > 1:
            for s_i in range(len(ra)):
                try:
                    bm.faces.new([ra[s_i], ra[(s_i + 1) % len(ra)], rb[(s_i + 1) % len(rb)], rb[s_i]])
                except ValueError:
                    pass


# Classic moulded cornice profile (u = projection, v = height), 14 points
CORNICE_PROFILE = [
    (0.00, 0.00), (0.10, 0.00), (0.10, 0.05), (0.15, 0.07), (0.15, 0.12),
    (0.22, 0.15), (0.22, 0.20), (0.30, 0.24), (0.30, 0.30), (0.36, 0.34),
    (0.36, 0.40), (0.28, 0.42), (0.00, 0.44), (0.00, 0.44),
]

# Moulded stone sill profile (u = projection, v = thickness)
SILL_PROFILE = [
    (0.00, 0.00), (0.05, 0.00), (0.09, -0.02), (0.11, -0.05), (0.11, -0.08),
    (0.08, -0.09), (0.05, -0.08), (0.00, -0.08),
]

# Handrail / stringer section
RAIL_PROFILE = [
    (0.000, 0.000), (0.030, -0.010), (0.055, 0.000), (0.060, 0.025),
    (0.055, 0.050), (0.030, 0.060), (0.000, 0.050), (-0.005, 0.025),
]


# Stone architrave around the window reveal (u = projection outward, v = lateral)
ARCH_PROFILE = [
    (0.000, -0.040), (0.032, -0.040), (0.058, -0.024), (0.066, 0.000),
    (0.058, 0.024), (0.032, 0.040), (0.000, 0.040),
]

# Flat moulded string course (marcapiano) section
STRING_PROFILE = [
    (0.000, 0.000), (0.055, 0.000), (0.075, 0.022), (0.075, 0.055),
    (0.055, 0.075), (0.000, 0.075),
]

# Rounded parapet coping (u negative = inward over the wall, v = thickness)
COPE_PROFILE = [
    (-0.360, 0.000), (0.070, 0.000), (0.098, 0.020), (0.100, 0.048),
    (0.086, 0.076), (0.056, 0.092), (-0.360, 0.092),
]


def add_ashlar_run(mat_key, p0, p1, out_n, profile, block=0.62, gap=0.014):
    """Sweep a moulded profile as individual ashlar blocks (visible open joints).

    Real cornices, copings, string courses and architraves are laid as separate
    stone blocks: the joints are the detail that reads on a facade.
    """
    a, b = Vector(p0), Vector(p1)
    d = b - a
    L = d.length
    if L < 1e-4 or len(profile) < 3:
        return
    d.normalize()
    nv = Vector((out_n[0], out_n[1], 0.0))
    if nv.length < 1e-6:
        nv = Vector((1.0, 0.0, 0.0))
    nv.normalize()
    bin_v = d.cross(nv)
    if bin_v.length < 1e-6:
        bin_v = Vector((0.0, 0.0, 1.0))
    bin_v.normalize()
    if abs(d.z) < 0.5 and bin_v.z < 0.0:
        profile = [(u, -v) for (u, v) in profile]
    nb = max(1, int(round(L / block)))
    bl = L / nb
    bm = _bm(mat_key)
    n = len(profile)
    for i in range(nb):
        s0 = i * bl + 0.5 * gap
        s1 = (i + 1) * bl - 0.5 * gap
        ra, rb = [], []
        for (u, v) in profile:
            off = nv * u + bin_v * v
            ra.append(bm.verts.new(a + d * s0 + off))
            rb.append(bm.verts.new(a + d * s1 + off))
        for k in range(n):
            j = (k + 1) % n
            try:
                bm.faces.new([ra[k], ra[j], rb[j], rb[k]])
            except ValueError:
                pass
        try:
            bm.faces.new(list(reversed(ra)))
        except ValueError:
            pass
        try:
            bm.faces.new(rb)
        except ValueError:
            pass


# ---------------------------------------------------------------------------
# Realistic Window Assembly (Double-Profile Frames, Shutters, Grilles, Real Glass!)
# ---------------------------------------------------------------------------

# ===========================================================================
# v6 DETAIL HELPERS — real, individual pieces (persiane, bugnato, capitelli,
# lanterne, camini, pluviali, cassettoni, plafoniere, porte, zoccolature,
# spalliere, pavimenti piastrella per piastrella).
# ===========================================================================
SLAT_PROFILE = [(-0.014, -0.011), (0.014, -0.011), (0.014, 0.011), (-0.014, 0.011)]
BUGNA_PROFILE = [(0.000, 0.000), (0.018, 0.006), (0.032, 0.024), (0.034, 0.052),
                 (0.024, 0.072), (0.008, 0.080), (0.000, 0.081)]

SLAT_PITCH = 0.058

# --- v7 LOD: "light" ridistribuisce lo stesso dettaglio visibile su ~1/5 dei triangoli.
#     Levi: pavimenti a lastra unica (giunti dati dal materiale), persiane a 6 doghe,
#     lacunari con passo piu' largo e rosoni a 6 segmenti, sezioni ridotte per i micro
#     particolari, arredi semplificati.  LOD=heavy resta identico alla v6.3.
import os as _os_lod
LOD = _os_lod.environ.get("LOD", "heavy").strip().lower()
LIGHT = (LOD == "light")
SEGF = 0.85 if LIGHT else 1.0        # fattore sulle sezioni dei solidi di rivoluzione
COFFER_PITCH = 0.80 if LIGHT else 0.80
ROSETTE_SEGS = 12 if LIGHT else 12
# v7 light: pota i micro-particolari sotto la soglia di risoluzione (a 1280x800 e a
# distanza utile sono sub-pixel) invece di gonfiare i pezzi grandi.
PRUNE = float(_os_lod.environ.get("PRUNE", "0.0")) if LIGHT else 0.0
# v8 "isolato": solo la scuola con il suo marciapiede, le panchine e gli alberi.
# Via le strade, le auto, i cassonetti e gli isolati circostanti.
ISOLATED = _os_lod.environ.get("ISOLATED", "1") == "1"
BOIS_PITCH = 0.82
TILE_PITCH = 0.35
COFFER_PITCH = 0.80


def add_shutter_leaf(x, y, z, w, h, rot, mat="shutter_wood", drop=0.0):
    """Una vera anta a persiana: telaio (2 montanti + 3 traversi), listelli inclinati
    a passo reale, cerniere, catenaccio, maniglia. `drop` chiude la persiana."""
    ca, sa = math.cos(rot), math.sin(rot)

    def P(u, v):
        return (x + u * ca - v * sa, y + u * sa + v * ca)

    # telaio perimetrale
    for s_ in (-1.0, 1.0):
        px, py = P(s_ * (0.5 * w - 0.030), 0.006)
        add_box(mat, px, py, z + 0.5 * h, 0.060, 0.038, h, rot_z=rot)
    for fz in (0.030, 0.50 * h, h - 0.030):
        px, py = P(0.0, 0.006)
        add_box(mat, px, py, z + fz, w - 0.055, 0.036, 0.052, rot_z=rot)
    # listelli (louvers) — ognuno un pezzo reale
    if drop < 0.5:
        inner = h - 0.115
        n_lv = max(4, int(inner / (SLAT_PITCH * (1.45 if LIGHT else 1.0))))
        lv_p = inner / n_lv
        for i in range(n_lv):
            lz = z + 0.058 + (i + 0.5) * lv_p
            px, py = P(0.0, 0.004)
            add_box(mat, px, py, lz, w - 0.070, 0.030, lv_p * 0.72, rot_z=rot)
        # profilo ferma-listelli sui montanti
        for s_ in (-1.0, 1.0):
            px, py = P(s_ * (0.5 * w - 0.052), 0.012)
            add_box("frame_dark", px, py, z + 0.5 * h, 0.014, 0.020, h - 0.075, rot_z=rot)
    else:
        # persiana serrata: pannello in doghe accostate
        n_lv = max(6, int((h - 0.115) / (SLAT_PITCH * 0.9 * (1.45 if LIGHT else 1.0))))
        lv_p = (h - 0.115) / n_lv
        for i in range(n_lv):
            lz = z + 0.058 + (i + 0.5) * lv_p
            px, py = P(0.0, 0.010)
            add_box(mat, px, py, lz, w - 0.062, 0.026, lv_p * 0.94, rot_z=rot)
    # cerniere lato cardine
    for hz in (z + 0.10, z + 0.5 * h, z + h - 0.10):
        px, py = P(-0.5 * w + 0.012, 0.020)
        add_cyl_z("frame_dark", px, py, hz - 0.045, hz + 0.045, 0.010, segs=8)
    # catenaccio + maniglia + staffa
    px, py = P(0.5 * w - 0.070, 0.026)
    add_box("frame_dark", px, py, z + 0.52 * h, 0.012, 0.014, 0.26, rot_z=rot)
    add_box("frame_dark", px, py, z + 0.60 * h, 0.030, 0.024, 0.030, rot_z=rot)
    px, py = P(0.5 * w - 0.070, 0.040)
    add_cyl_z("frame_gold", px, py, z + 0.52 * h - 0.008, z + 0.52 * h + 0.008, 0.022, segs=8)


def add_bugnato_cladding(x0, y0, x1, y1, z0, z1, out_n=(0.0, -1.0), block=0.55, row=0.32):
    """Conci bugnati a cuscino su un tratto di parete (zoccolo/piedritti)."""
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 0.4 or z1 - z0 < 0.2:
        return
    tx, ty = (x1 - x0) / L, (y1 - y0) / L
    n_rows = max(1, int((z1 - z0) / row))
    dz = (z1 - z0) / n_rows
    n_blk = max(1, int(L / block))
    db = L / n_blk
    for j in range(n_rows):
        zc = z0 + (j + 0.5) * dz
        for i in range(n_blk):
            uc = (i + 0.5) * db
            add_sweep("trani_stone",
                      (x0 + (uc - 0.5 * db + 0.012) * tx, y0 + (uc - 0.5 * db + 0.012) * ty, zc),
                      (x0 + (uc + 0.5 * db - 0.012) * tx, y0 + (uc + 0.5 * db - 0.012) * ty, zc),
                      [(u, v) for (u, v) in BUGNA_PROFILE])


def add_corinthian_capital(cx, cy, z, w, mat_key="stucco_trim", base_mat="trani_stone"):
    """Capitello corinzio: astragalo, doppia corona di foglie d'acanto, volute, abaco."""
    add_cyl_z(base_mat, cx, cy, z - 0.10, z, 0.5 * w + 0.045, segs=24)
    add_lathe(base_mat, cx, cy, z, [(0.5 * w + 0.055, 0.00), (0.5 * w + 0.070, 0.03),
                                    (0.5 * w + 0.055, 0.06)], segs=24)
    for ring, (rr, zz, nn) in enumerate(((0.5 * w + 0.050, 0.09, 8), (0.5 * w + 0.062, 0.20, 8))):
        for k in range(nn):
            ang = 2.0 * math.pi * k / nn + ring * math.pi / nn
            lx = cx + (rr - 0.03) * math.cos(ang)
            ly = cy + (rr - 0.03) * math.sin(ang)
            add_box(mat_key, lx, ly, z + zz, 0.085, 0.085, 0.155, rot_z=ang)
            add_lathe(mat_key, lx, ly, z + zz - 0.06, [(0.055, 0.0), (0.070, 0.03),
                                                       (0.040, 0.07), (0.012, 0.09)], segs=10)
    for s_ in (-1.0, 1.0):
        vx = cx + s_ * (0.5 * w + 0.020)
        add_cyl_z(mat_key, vx, cy - (0.5 * w + 0.02), z + 0.22, z + 0.34, 0.055, segs=12)
        add_cyl_z(mat_key, vx, cy + (0.5 * w + 0.02), z + 0.22, z + 0.34, 0.055, segs=12)
    add_box(mat_key, cx, cy, z + 0.42, w + 0.16, w + 0.16, 0.085)
    add_box(base_mat, cx, cy, z + 0.475, w + 0.20, w + 0.20, 0.030)


def add_wall_lantern(x, y, z, rot=0.0, mat="fence_black"):
    """Lanterna a muro in ferro e vetro, braccio a volute, cappello e gocciolatoio."""
    ca, sa = math.cos(rot), math.sin(rot)

    def P(u, v, w_):
        return (x + u * ca - v * sa, y + u * sa + v * ca, z + w_)

    add_box(mat, *P(0.0, 0.0, 0.0), 0.22, 0.10, 0.22, rot_z=rot)
    px, py, pz = P(0.30, 0.0, 0.0)
    add_rod(mat, (x, y, z), (px, py, pz), radius=0.022, segs=6)
    add_lathe(mat, *P(0.36, 0.0, 0.0)[:2], z - 0.06, [(0.11, 0.0), (0.13, 0.02),
                                                     (0.10, 0.06), (0.06, 0.10)], segs=12)
    bx, by, bz = P(0.36, 0.0, -0.02)
    for k in range(4):
        ang = math.pi * 0.25 + k * math.pi * 0.5
        add_box("glass_clear", bx + 0.10 * math.cos(ang + rot), by + 0.10 * math.sin(ang + rot),
                bz - 0.16, 0.16, 0.008, 0.28, rot_z=rot + ang)
    for k in range(4):
        ang = math.pi * 0.25 + k * math.pi * 0.5
        add_box(mat, bx + 0.104 * math.cos(ang + rot), by + 0.104 * math.sin(ang + rot),
                bz - 0.16, 0.016, 0.016, 0.30, rot_z=rot + ang)
    add_box(mat, bx, by, bz - 0.31, 0.20, 0.20, 0.02, rot_z=rot)
    add_lathe(mat, bx, by, bz + 0.02, [(0.02, 0.0), (0.13, 0.02), (0.15, 0.08),
                                       (0.03, 0.11)], segs=12)
    add_box("sign_white", bx, by - 0.0, bz - 0.17, 0.09, 0.09, 0.20)


def add_chimney_stack(x, y, z, h=1.35, n_pots=3, rot=0.0):
    """Camino in muratura: fusto, cornice a guscia, comignoli in cotto, parafulmine."""
    add_box("stucco_main", x, y, z + 0.5 * h, 0.52, 0.52, h, rot_z=rot)
    add_box("terracotta_pot", x, y, z + h + 0.03, 0.62, 0.62, 0.07, rot_z=rot)
    add_box("trani_stone", x, y, z + h + 0.09, 0.58, 0.58, 0.05, rot_z=rot)
    for k in range(n_pots):
        off = (k - 0.5 * (n_pots - 1)) * 0.17
        px = x + off * math.cos(rot)
        py = y + off * math.sin(rot)
        add_lathe("terracotta_pot", px, py, z + h + 0.12,
                  [(0.055, 0.0), (0.062, 0.04), (0.070, 0.10), (0.078, 0.18),
                   (0.090, 0.24), (0.090, 0.26)], segs=14)
    add_rod("fence_black", (x, y, z + h + 0.14), (x, y, z + h + 0.95), radius=0.012, segs=6)
    add_box("fence_black", x, y, z + h + 0.30, 0.14, 0.02, 0.02)


def add_roof_drain(x, y, z_top, z_bot, mat="zinc_pipe"):
    """Pluviale con bicchiere, collarini, staffe e scarico a terra."""
    h = z_top - z_bot
    add_cyl_z(mat, x, y, z_bot, z_top, 0.055, segs=12)
    n_c = max(2, int(h / 1.15))
    for k in range(n_c):
        add_cyl_z(mat, x, y, z_bot + k * (h / n_c) + 0.05, z_bot + k * (h / n_c) + 0.13, 0.066, segs=12)
        add_box("fence_black", x, y, z_bot + k * (h / n_c) + 0.09, 0.14, 0.02, 0.03)
    add_lathe(mat, x, y, z_bot - 0.30, [(0.14, 0.0), (0.11, 0.10), (0.075, 0.24), (0.060, 0.30)], segs=12)


def add_coffer_ceiling(x0, x1, y0, y1, z, pitch=COFFER_PITCH, depth=0.15,
                       mat_beam="stucco_trim", mat_panel="sign_white", rosette=True):
    """Soffitto a cassettoni: travi incrociate, lacunari riquadrati, rosoni e mensole d'angolo."""
    if x1 - x0 < 0.5 or y1 - y0 < 0.5:
        return
    import os as _os
    if _os.environ.get("COFFER_TRACE"):
        print("COFFER x[%.2f,%.2f] y[%.2f,%.2f] z=%.2f pitch=%.2f" % (x0,x1,y0,y1,z,pitch), flush=True)
    nx = max(1, int(round((x1 - x0) / pitch)))
    ny = max(1, int(round((y1 - y0) / pitch)))
    dx = (x1 - x0) / nx
    dy = (y1 - y0) / ny
    for i in range(nx + 1):
        add_box(mat_beam, x0 + i * dx, 0.5 * (y0 + y1), z - 0.5 * depth, 0.085, y1 - y0, depth)
    for j in range(ny + 1):
        add_box(mat_beam, 0.5 * (x0 + x1), y0 + j * dy, z - 0.5 * depth + 0.004,
                x1 - x0, 0.085, depth)
    for i in range(nx):
        for j in range(ny):
            cx_ = x0 + (i + 0.5) * dx
            cy_ = y0 + (j + 0.5) * dy
            add_box(mat_panel, cx_, cy_, z - 0.006, dx - 0.10, dy - 0.10, 0.03)
            for sx in (-1.0, 1.0):
                for sy in (-1.0, 1.0):
                    add_box(mat_beam, cx_ + sx * (0.5 * dx - 0.075), cy_ + sy * (0.5 * dy - 0.075),
                            z - 0.055, 0.075, 0.075, 0.10)
            if rosette:
                add_lathe(mat_beam, cx_, cy_, z - 0.055,
                          [(0.020, 0.00), (0.075, 0.012), (0.100, 0.040),
                           (0.070, 0.070), (0.028, 0.080)], segs=ROSETTE_SEGS)


def add_pendant_lamp(x, y, z, drop=0.85):
    """Plafoniera a sospensione: rosone, asta, catena, diffusore in vetro e paralume smaltato."""
    add_cyl_z("stucco_trim", x, y, z - 0.03, z, 0.075, segs=12)
    add_rod("frame_dark", (x, y, z - 0.03), (x, y, z - drop), radius=0.010, segs=6)
    n_links = 5
    for k in range(n_links):
        add_cyl_z("frame_dark", x, y, z - 0.10 - k * 0.06, z - 0.08 - k * 0.06, 0.020, segs=6)
    add_lathe("sign_white", x, y, z - drop - 0.16, [(0.03, 0.0), (0.16, 0.02), (0.30, 0.10),
                                                    (0.34, 0.20), (0.30, 0.22)], segs=20)
    add_cyl_z("glass_clear", x, y, z - drop - 0.13, z - drop - 0.02, 0.11, segs=14)
    add_cyl_z("frame_gold", x, y, z - drop - 0.015, z - drop, 0.115, segs=14)


def add_panelled_door(x, y, z, rot=0.0, w=1.10, h=2.30, open_angle=0.0, glass=False,
                      mat="wood_portal"):
    """Porta a pannelli: telaio, 4 specchi, maniglia, cerniere; anta aperta di open_angle."""
    ca, sa = math.cos(rot), math.sin(rot)
    # telaio fisso nel vano
    for s_ in (-1.0, 1.0):
        add_box(mat, x + s_ * (0.5 * w + 0.045) * ca, y + s_ * (0.5 * w + 0.045) * sa,
                z + 0.5 * (h + 0.05), 0.09, 0.14, h + 0.05, rot_z=rot)
    add_box(mat, x, y, z + h + 0.045, w + 0.18, 0.14, 0.09, rot_z=rot)
    # anta ruotata di open_angle attorno al cardine di sinistra
    a = rot + open_angle
    aca, asa = math.cos(a), math.sin(a)
    hx = x - 0.5 * w * ca
    hy = y - 0.5 * w * sa

    # GAME=1: solo l'anta ruota attorno al cardine sinistro (telaio + cerniere
    # restano statici). Con GAME=0 il blocco e' un no-op e la geometria e' invariata.
    with _dyn_cap("door", (hx, hy, z), a, rot,
                  {"w": w, "h": h, "glass": glass, "mat": mat,
                   "open_angle": open_angle}):
        def D(u, v, zz, sx, sy, sz):
            add_box(mat if v == 0 else ("glass_clear" if glass else mat),
                    hx + u * aca - v * asa, hy + u * asa + v * aca, z + zz, sx, sy, sz, rot_z=a)

        for s_ in (0.045, w - 0.045):
            D(s_, 0.0, 0.5 * h, 0.075, 0.045, h)
        for zz in (0.035, 0.5 * h, h - 0.035):
            D(0.5 * w, 0.0, zz, w - 0.02, 0.045, 0.065)
        if not glass:
            for (u0, u1, z0_, z1_) in ((0.10, 0.48, 0.12, 0.24), (0.10, 0.48, 0.30, 0.56),
                                       (0.62, 0.98, 0.12, 0.24), (0.62, 0.98, 0.30, 0.56)):
                D(0.5 * (u0 + u1), 0.018, 0.5 * (z0_ + z1_), u1 - u0, 0.020, z1_ - z0_)
                D(0.5 * (u0 + u1), 0.026, z1_ + 0.012, u1 - u0 + 0.04, 0.014, 0.024)
        else:
            D(0.5 * w, 0.0, 0.52 * h, w - 0.12, 0.012, 0.62 * h)
        D(w - 0.10, 0.045, 1.02, 0.10, 0.055, 0.045)
        D(w - 0.10, 0.020, 1.02, 0.035, 0.060, 0.035)
    for zz in (0.20, 0.5 * h, h - 0.20):
        add_cyl_z("frame_gold", hx + 0.02 * aca, hy + 0.02 * asa, z + zz - 0.05, z + zz + 0.05,
                  0.012, segs=8)


def add_boiserie(x0, x1, y0, y1, z, face="S", pitch=BOIS_PITCH, hgt=1.02,
                 mat="wood_warm", rail_mat="wood_portal"):
    """Zoccolatura a pannelli (boiserie) con fascia, cornice e pannello riquadrato."""
    if face in ("S", "N"):
        run = x1 - x0
        if run < 0.6:
            return
        n = max(1, int(run / pitch))
        step = run / n
        yw = y0 if face == "S" else y1
        nv = +1.0 if face == "S" else -1.0
        for i in range(n):
            xc = x0 + (i + 0.5) * step
            add_box(mat, xc, yw + nv * 0.020, z + 0.5 * hgt, step - 0.06, 0.040, hgt)
            add_box(mat, xc, yw + nv * 0.028, z + 0.5 * hgt, step - 0.22, 0.028, hgt - 0.26)
            add_box(rail_mat, xc, yw + nv * 0.034, z + hgt - 0.045, step - 0.06, 0.036, 0.045)
            add_box(rail_mat, xc, yw + nv * 0.034, z + 0.075, step - 0.06, 0.036, 0.075)
            add_box(rail_mat, xc - 0.5 * step + 0.045, yw + nv * 0.034, z + 0.5 * hgt, 0.055, 0.036, hgt - 0.10)
            add_box(rail_mat, xc + 0.5 * step - 0.045, yw + nv * 0.034, z + 0.5 * hgt, 0.055, 0.036, hgt - 0.10)
            add_box(rail_mat, xc, yw + nv * 0.045, z + hgt - 0.085, step - 0.16, 0.018, 0.020)
    else:
        run = y1 - y0
        if run < 0.6:
            return
        n = max(1, int(run / pitch))
        step = run / n
        xw = x0 if face == "W" else x1
        nu = +1.0 if face == "W" else -1.0
        for i in range(n):
            yc = y0 + (i + 0.5) * step
            add_box(mat, xw + nu * 0.020, yc, z + 0.5 * hgt, 0.040, step - 0.06, hgt)
            add_box(mat, xw + nu * 0.028, yc, z + 0.5 * hgt, 0.028, step - 0.22, hgt - 0.26)
            add_box(rail_mat, xw + nu * 0.034, yc, z + hgt - 0.045, 0.036, step - 0.06, 0.045)
            add_box(rail_mat, xw + nu * 0.034, yc, z + 0.075, 0.036, step - 0.06, 0.075)
            add_box(rail_mat, xw + nu * 0.034, yc - 0.5 * step + 0.045, z + 0.5 * hgt, 0.036, 0.055, hgt - 0.10)
            add_box(rail_mat, xw + nu * 0.034, yc + 0.5 * step - 0.045, z + 0.5 * hgt, 0.036, 0.055, hgt - 0.10)
            add_box(rail_mat, xw + nu * 0.045, yc, z + hgt - 0.085, 0.018, step - 0.16, 0.020)


def add_wall_bars(x, y, z, rot=0.0, n_bars=11, w=2.60, h=2.55):
    """Spalliera svedese: montanti, traverse in faggio a passo regolare, staffe a muro."""
    ca, sa = math.cos(rot), math.sin(rot)
    for s_ in (-1.0, 1.0):
        add_box("wood_warm", x + s_ * 0.5 * w * ca, y + s_ * 0.5 * w * sa, z + 0.5 * h,
                0.09, 0.09, h, rot_z=rot)
    step = (h - 0.24) / (n_bars - 1)
    for i in range(n_bars):
        add_cyl_z("wood_warm", x, y, z + 0.16 + i * step, z + 0.16 + i * step + 0.045,
                  0.5 * w, segs=8)
        add_box("wood_warm", x, y, z + 0.16 + i * step + 0.022, w, 0.045, 0.045, rot_z=rot)
    for zz in (0.10, 0.6 * h, h - 0.12):
        add_box("fence_black", x, y, z + zz, w + 0.10, 0.03, 0.05, rot_z=rot)


def add_wc_block(x0, y0, x1, y1, z, n_cab=4, n_sink=3, n_ur=2):
    """Blocco servizi igienici completo: tramezzi, porte, wc, cassette, lavabi, orinatoi,
    specchi, dispensatori, asciugamani, cestini."""
    if x1 - x0 < 1.5 or y1 - y0 < 1.5:
        return
    add_tiled_floor(x0 + 0.02, y0 + 0.02, x1 - 0.02, y1 - 0.02, z, tile=0.20,
                    mat="sign_white", border_mat="skirting_dark")
    hgt = 2.10
    cw = (x1 - x0) / max(1, n_cab)
    for i in range(1, n_cab):
        add_box("stucco_trim", x0 + i * cw, 0.5 * (y0 + y1) - 0.25, z + 0.5 * hgt,
                0.10, max(0.9, (y1 - y0) - 0.5), hgt)
    for i in range(n_cab):
        cxc = x0 + (i + 0.5) * cw
        # tazza, cassetta, sedile, sciacquone, portarotolo
        add_cyl_z("sign_white", cxc, y1 - 0.45, z, z + 0.40, 0.19, segs=14)
        add_box("sign_white", cxc, y1 - 0.45, z + 0.42, 0.38, 0.50, 0.06)
        add_box("sign_white", cxc, y1 - 0.24, z + 0.62, 0.22, 0.14, 0.44)
        add_box("frame_dark", cxc, y1 - 0.30, z + 0.84, 0.18, 0.06, 0.03)
        add_cyl_z("frame_gold", cxc + 0.30, y1 - 0.05, z + 1.00, z + 1.06, 0.055, segs=10)
        add_box("frame_dark", cxc + 0.30, y1 - 0.10, z + 0.62, 0.14, 0.10, 0.16)
    for i in range(n_sink):
        sxc = x0 + (i + 0.5) * (x1 - x0) / n_sink
        add_box("sign_white", sxc, y0 + 0.30, z + 0.82, 0.50, 0.38, 0.16)
        add_cyl_z("frame_dark", sxc, y0 + 0.14, z + 0.82, z + 1.02, 0.014, segs=8)
        add_box("frame_dark", sxc, y0 + 0.20, z + 1.01, 0.016, 0.14, 0.016)
        add_box("glass_clear", sxc, y0 + 0.06, z + 1.35, 0.46, 0.02, 0.62)
        add_box("frame_dark", sxc, y0 + 0.07, z + 1.66, 0.50, 0.02, 0.03)
        add_box("plaque_yellow", sxc + 0.34, y0 + 0.10, z + 1.24, 0.14, 0.10, 0.22)
    for i in range(n_ur):
        uxc = x0 + (i + 0.5) * (x1 - x0) / max(1, n_ur)
        add_box("sign_white", uxc, y0 + 0.16, z + 1.05, 0.30, 0.22, 0.36)
        add_cyl_z("frame_dark", uxc, y0 + 0.06, z + 0.95, z + 1.12, 0.012, segs=6)
    add_box("skirting_dark", 0.5 * (x0 + x1), y1 - 0.06, z + 1.92, x1 - x0 - 0.2, 0.05, 0.02)
    add_cyl_z("sign_white", x1 - 0.35, y1 - 0.35, z, z + 0.55, 0.16, segs=10)


def add_stair_detail(x0, y0, z0, x1, y1, z1, width=1.65, n_steps=18, rail_side=+1.0):
    """Dettaglio della scala: pedate con naso a gola, alzate, zoccolo, ringhiera con
    balaustri e corrimano."""
    dx = (x1 - x0) / n_steps
    dz = (z1 - z0) / n_steps
    for i in range(n_steps):
        zc = z0 + (i + 1) * dz
        add_box("trani_stone", x0 + (i + 0.5) * dx, 0.5 * (y0 + y1), zc - 0.02,
                dx + 0.03, width, 0.04)
        add_box("stucco_trim", x0 + (i + 0.5) * dx, 0.5 * (y0 + y1), zc - dz * 0.5,
                dx, width - 0.04, dz - 0.02)
        add_box("trani_joint", x0 + i * dx, 0.5 * (y0 + y1), zc - 0.035, 0.05, width, 0.05)
    xs = 0.5 * (y0 + y1) + rail_side * (0.5 * width - 0.08)
    for i in range(0, n_steps, 2):
        zc = z0 + (i + 0.5) * dz
        add_cyl_z("fence_black", x0 + (i + 0.5) * dx, xs, zc, zc + 0.92, 0.020, segs=8)
    add_rod("wood_portal", (x0, xs, z0 + 0.95), (x1, xs, z1 + 0.95), radius=0.035, segs=8)


def add_tiled_floor(x0, y0, x1, y1, z, tile=TILE_PITCH, mat="floor_terrazzo",
                    border_mat="skirting_dark"):
    """Pavimento in graniglia posato piastrella per piastrella, con cordolo perimetrale."""
    if x1 - x0 < 1.0 or y1 - y0 < 1.0:
        return
    if LIGHT:
        tile = tile * 1.75   # piastrelle piu' grandi: giunti ancora leggibili, meta' pezzi
    nx = max(1, int(round((x1 - x0) / tile)))
    ny = max(1, int(round((y1 - y0) / tile)))
    tx = (x1 - x0) / nx
    ty = (y1 - y0) / ny
    for i in range(nx):
        for j in range(ny):
            m_ = border_mat if (i == 0 or j == 0 or i == nx - 1 or j == ny - 1) else mat
            add_box(m_, x0 + (i + 0.5) * tx, y0 + (j + 0.5) * ty, z + 0.005,
                    tx - 0.006, ty - 0.006, 0.010)


def build_detailed_window(origin_xy, tangent_xy, normal_xy, w, z0, z1,
                          wall_depth=0.40, mullion_cols=3, shutter_drop=0.0,
                          has_grille=False, blind=False, frame_mat="frame_gold",
                          persiana=0.0, persiana_drop=0.0):
    """True open window spanning the full wall thickness so interior rooms are visible through real glass!"""
    tx, ty = tangent_xy
    nx, ny = normal_xy
    rot_z = math.atan2(ty, tx)
    h = z1 - z0
    zc = 0.5 * (z0 + z1)

    def wpt(u, v):
        return (origin_xy[0] + u * tx + v * nx, origin_xy[1] + u * ty + v * ny)

    # 1. Projecting Trani stone sill: moulded cross-section swept along the opening,
    #    with a real drip groove, plus two turned stone corbels underneath.
    _s0 = wpt(-0.5 * w - 0.11, 0.0)
    _s1 = wpt(+0.5 * w + 0.11, 0.0)
    add_sweep("trani_stone", (_s0[0], _s0[1], z0 - 0.015), (_s1[0], _s1[1], z0 - 0.015),
              [(-u, v) for (u, v) in SILL_PROFILE])
    for _cs in (-1.0, +1.0):
        _cx, _cy = wpt(_cs * (0.5 * w - 0.10), +0.02)
        add_lathe("trani_joint", _cx, _cy, z0 - 0.30, [
            (0.035, 0.00), (0.052, 0.03), (0.060, 0.08), (0.055, 0.14),
            (0.062, 0.20), (0.075, 0.25), (0.080, 0.28), (0.080, 0.29),
        ], segs=10)
    # Drip groove: a thin recessed shadow line under the sill nose
    _d0 = wpt(-0.5 * w - 0.09, 0.0)
    _d1 = wpt(+0.5 * w + 0.09, 0.0)
    add_sweep("trani_joint", (_d0[0], _d0[1], z0 - 0.105), (_d1[0], _d1[1], z0 - 0.105),
              [(-0.004, 0.0), (0.004, 0.0), (0.004, 0.018), (-0.004, 0.018)])

    # 2. Exterior relief architrave/surround (+0.04m proud)
    tw = 0.12
    for side in (-1.0, +1.0):
        ux, uy = wpt(side * (0.5 * w + 0.5 * tw), +0.02)
        add_box("stucco_trim", ux, uy, zc, tw, 0.04, h + 0.12, rot_z=rot_z)
    tx_t, ty_t = wpt(0.0, +0.02)
    add_box("stucco_trim", tx_t, ty_t, z1 + 0.06, w + 2 * tw, 0.04, 0.12, rot_z=rot_z)
    # Moulded stone head-course over the opening + centred keystone
    _h0 = wpt(-0.5 * w - 0.20, 0.0)
    _h1 = wpt(+0.5 * w + 0.20, 0.0)
    add_sweep("trani_joint", (_h0[0], _h0[1], z1 + 0.14), (_h1[0], _h1[1], z1 + 0.14),
              [(-0.03, 0.0), (0.03, 0.0), (0.05, 0.05), (0.03, 0.09), (-0.03, 0.09)])
    _kx, _ky = wpt(0.0, 0.0)
    add_box("trani_stone", _kx, _ky, z1 + 0.155, 0.22, 0.09, 0.20, rot_z=rot_z)
    add_box("trani_joint", _kx, _ky, z1 + 0.245, 0.26, 0.10, 0.04, rot_z=rot_z)

    if blind:
        bx, by = wpt(0.0, -0.06)
        add_box("stucco_main", bx, by, zc, w, 0.08, h, rot_z=rot_z)
        return

    # 3. Deep window reveal lining (jambs, inner sill, soffit) through entire 0.40m wall!
    for side in (-1.0, +1.0):
        jx, jy = wpt(side * (0.5 * w - 0.015), -0.5 * wall_depth)
        add_box("stucco_trim", jx, jy, zc, 0.03, wall_depth - 0.02, h - 0.02, rot_z=rot_z)
    ix, iy = wpt(0.0, -0.5 * wall_depth)
    add_box("trani_stone", ix, iy, z0 + 0.015, w - 0.02, wall_depth - 0.02, 0.03, rot_z=rot_z)
    add_box("stucco_trim", ix, iy, z1 - 0.015, w - 0.02, wall_depth - 0.02, 0.03, rot_z=rot_z)

    # 4. Double-profile casement frame at v = -0.22m:
    #    Outer fixed frame + transom at 70% height + individual sash frames & handles!
    fv = -0.22
    ft = 0.055
    for side in (-1.0, +1.0):
        fx, fy = wpt(side * (0.5 * w - 0.5 * ft), fv)
        add_box(frame_mat, fx, fy, zc, ft, 0.065, h, rot_z=rot_z)
    for zv in (z0 + 0.5 * ft, z1 - 0.5 * ft):
        fx, fy = wpt(0.0, fv)
        add_box(frame_mat, fx, fy, zv, w, 0.065, ft, rot_z=rot_z)

    z_transom = z0 + 0.70 * h
    fx, fy = wpt(0.0, fv)
    add_box(frame_mat, fx, fy, z_transom, w - ft, 0.065, 0.055, rot_z=rot_z)

    # Individual vertical mullions + inner casement sash stiles & brass handles
    inner_w = w - 2 * ft
    sash_w = inner_w / mullion_cols
    lower_h = (z_transom - 0.028) - (z0 + ft)
    lower_zc = 0.5 * ((z0 + ft) + (z_transom - 0.028))
    upper_h = (z1 - ft) - (z_transom + 0.028)
    upper_zc = 0.5 * ((z_transom + 0.028) + (z1 - ft))

    for c in range(mullion_cols):
        uc = -0.5 * inner_w + (c + 0.5) * sash_w
        # GAME=1: l'anta di questa colonna (montanti, traversi, maniglia, vetro)
        # e' dinamica; cerniere a sinistra (stile +0.022 dal bordo anta).
        _whx, _why = wpt(uc - 0.5 * sash_w + 0.022, fv - 0.015)
        _wcx, _wcy = wpt(uc, fv - 0.015)
        with _dyn_cap("sash", (_whx, _why, z0), rot_z, rot_z,
                      {"hx": _whx, "hy": _why, "cx": _wcx, "cy": _wcy,
                       "nx": nx, "ny": ny, "w_sash": sash_w, "h": h,
                       "z0": z0, "z1": z1, "cols": mullion_cols}):
            # Sash inner border (lower leaf)
            for su in (-0.5 * sash_w + 0.022, +0.5 * sash_w - 0.022):
                sx_l, sy_l = wpt(uc + su, fv - 0.015)
                add_box(frame_mat, sx_l, sy_l, lower_zc, 0.036, 0.045, lower_h, rot_z=rot_z)
                add_box(frame_mat, sx_l, sy_l, upper_zc, 0.032, 0.040, upper_h, rot_z=rot_z)
            for sz_l in (z0 + ft + 0.02, z_transom - 0.045):
                sx_b, sy_b = wpt(uc, fv - 0.015)
                add_box(frame_mat, sx_b, sy_b, sz_l, sash_w - 0.02, 0.045, 0.036, rot_z=rot_z)
            # Cremonese handle on lower sash
            hx, hy = wpt(uc + 0.5 * sash_w - 0.045, fv - 0.045)
            add_box("frame_dark", hx, hy, z0 + 0.42 * h, 0.018, 0.03, 0.14, rot_z=rot_z)
            if GAME:
                # vetro di quest'anta (sostituisce il pannello unico della v7+)
                gx, gy = wpt(uc, fv - 0.02)
                add_box("glass_clear", gx, gy, zc, sash_w - 0.03, 0.014, h - 0.08, rot_z=rot_z)

    for k in range(1, mullion_cols):
        um = -0.5 * inner_w + k * sash_w
        mx, my = wpt(um, fv)
        add_box(frame_mat, mx, my, zc, 0.048, 0.065, h - ft, rot_z=rot_z)

    # 4b. Projecting travertine architrave (ashlar surround) on both jambs + head
    _tx, _ty = tangent_xy
    _rv = 0.5 * w + 0.055
    for _sgn in (-1.0, +1.0):
        _ax = origin_xy[0] + _sgn * _rv * _tx
        _ay = origin_xy[1] + _sgn * _rv * _ty
        add_ashlar_run("trani_stone", (_ax, _ay, z0 - 0.05), (_ax, _ay, z1 + 0.055),
                       normal_xy, ARCH_PROFILE, block=0.44, gap=0.010)
    _hx0 = origin_xy[0] - (0.5 * w + 0.095) * _tx
    _hy0 = origin_xy[1] - (0.5 * w + 0.095) * _ty
    _hx1 = origin_xy[0] + (0.5 * w + 0.095) * _tx
    _hy1 = origin_xy[1] + (0.5 * w + 0.095) * _ty
    add_ashlar_run("trani_stone", (_hx0, _hy0, z1 + 0.055), (_hx1, _hy1, z1 + 0.055),
                   normal_xy, ARCH_PROFILE, block=0.40, gap=0.010)

    # 5. Realistic slatted roller shutter (tapparella) partially dropped inside upper reveal!
    if shutter_drop > 0.03:
        sh_h = h * shutter_drop
        n_slats = max(3, int(sh_h / 0.055))
        slat_h = sh_h / n_slats
        shx, shy = wpt(0.0, fv + 0.055)
        for si in range(n_slats):
            sz_i = z1 - 0.04 - (si + 0.5) * slat_h
            # each slat is a real curved (cambered) extruded profile, not a flat card
            _a0 = wpt(-0.5 * (w - 0.08), fv + 0.055)
            _a1 = wpt(+0.5 * (w - 0.08), fv + 0.055)
            add_sweep("shutter_wood", (_a0[0], _a0[1], sz_i - slat_h * 0.44),
                      (_a1[0], _a1[1], sz_i - slat_h * 0.44),
                      [(-0.009, 0.000), (-0.002, 0.004), (0.006, 0.002), (0.007, -0.006),
                       (0.001, -0.010), (-0.008, -0.009)])
        # guide rails + bottom rail + lift handle of the roller shutter
        for gs in (-1.0, +1.0):
            _gx, _gy = wpt(gs * (0.5 * w - 0.035), fv + 0.055)
            add_box("frame_dark", _gx, _gy, z1 - 0.5 * sh_h - 0.02, 0.035, 0.05, sh_h + 0.10, rot_z=rot_z)
        _bx, _by = wpt(0.0, fv + 0.055)
        add_box("shutter_wood", _bx, _by, z1 - 0.04 - sh_h - 0.03, w - 0.08, 0.030, 0.06, rot_z=rot_z)
        add_box("frame_dark", _bx, _by, z1 - 0.04 - sh_h - 0.10, 0.24, 0.05, 0.035, rot_z=rot_z)

    # 6. Ground-floor security iron grille (observed on Via Ruggiero Vitrani & Via Liberta!)
    if has_grille:
        gv = -0.06
        n_bars = max(5, int(w / 0.14))
        for bi in range(n_bars):
            bu = -0.5 * w + 0.07 + bi * ((w - 0.14) / max(1, n_bars - 1))
            bx, by = wpt(bu, gv)
            add_box("fence_black", bx, by, zc, 0.016, 0.016, h - 0.04, rot_z=rot_z)
        for rz in (z0 + 0.22 * h, z0 + 0.52 * h, z0 + 0.82 * h):
            rx, ry = wpt(0.0, gv)
            add_box("fence_black", rx, ry, rz, w - 0.04, 0.02, 0.02, rot_z=rot_z)

    # 7. Glazing beads (fermavetri) all around each sash + real transparent glass pane
    for _bz in (z0 + ft + 0.03, z_transom - 0.03):
        _bx0, _by0 = wpt(-0.5 * inner_w, fv - 0.045)
        _bx1, _by1 = wpt(+0.5 * inner_w, fv - 0.045)
        add_sweep("frame_gold", (_bx0, _by0, _bz), (_bx1, _by1, _bz),
                  [(0.0, -0.012), (0.018, -0.012), (0.018, 0.012), (0.0, 0.012)])
    # Espagnolette / cremonese rod and its keeper
    _ex, _ey = wpt(0.0, fv - 0.050)
    add_box("frame_dark", _ex, _ey, z_transom - 0.045, inner_w - 0.06, 0.014, 0.020, rot_z=rot_z)
    # 3 hinges per leaf on the hinge side + casement stay
    for _hz in (z0 + 0.22 * h, z0 + 0.50 * h, z0 + 0.78 * h):
        for _hs in (-1.0, +1.0):
            _hx, _hy = wpt(_hs * (0.5 * inner_w - 0.03), fv - 0.030)
            add_cyl_z("frame_dark", _hx, _hy, _hz - 0.05, _hz + 0.05, 0.011, segs=8)
    if not GAME:
        # vetro unico dietro tutti i montanti (build classiche);
        # con GAME=1 il vetro e' gia' stato emesso per anta nel blocco sopra.
        gx, gy = wpt(0.0, fv - 0.02)
        add_box("glass_clear", gx, gy, zc, w - 0.08, 0.014, h - 0.08, rot_z=rot_z)

    # 8. v6 — persiane in legno: due ante reali, aperte contro la facciata o serrate,
    #    con telaio, listelli, cerniere, catenacci e maniglie.
    if persiana > 0.5:
        _hw = 0.5 * w
        for _ls in (-1.0, +1.0):
            _hx, _hy = wpt(_ls * (_hw + 0.012), fv + 0.075)
            if persiana_drop > 0.35:
                add_shutter_leaf(_hx, _hy, z0 + 0.02, w - 0.035, h - 0.03,
                                 rot_z, drop=1.0)
            else:
                # anta aperta a ~165 gradi: appoggiata alla facciata accanto al vano
                add_shutter_leaf(_hx, _hy, z0 + 0.02, w - 0.035, h - 0.03,
                                 rot_z + _ls * math.radians(96.0))
                for _bz in (z0 + 0.12, z0 + h - 0.12):
                    _bx, _by = wpt(_ls * (_hw + 0.012), fv + 0.09)
                    add_box("frame_dark", _bx, _by, _bz, 0.035, 0.030, 0.10, rot_z=rot_z)


# ---------------------------------------------------------------------------
# Parametric Multi-Bay Facade Strip with Floodlights, Downspouts & Paired Pilasters
# ---------------------------------------------------------------------------
def build_facade_strip(p0, p1, n_bays, floors=2, wall_thick=0.40,
                       win_w=2.08, has_pilasters=True, double_pilasters=False,
                       has_red_cornice=True, wall_mat="stucco_main",
                       door_bay=None, blind_bays=(), basement_vents=False,
                       ground_grilles=False, shutter_seed=0, floodlights=False,
                       z_top_override=None, frame_mat="frame_gold", shutters=True):
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy)
    tx, ty = dx / L, dy / L
    nx, ny = dy / L, -dx / L
    rot_z = math.atan2(ty, tx)

    if floors == 2:
        # Aligned with walkable floors: Floor 0 at Z=1.16m (sill 2.16m..4.76m), Floor 1 at Z=5.56m (sill 6.46m..9.02m)
        win_bands = [(2.16, 4.76), (6.46, 9.02)]
        z_frieze = 9.80
        z_cornice_bot = 10.08
        z_cornice_top = 10.64
        z_parapet_top = z_top_override or 11.50
    else:
        # 3-story South block: floors at Z=1.16m, Z=5.10m, Z=8.95m
        win_bands = [(2.05, 4.35), (5.95, 8.20), (9.75, 11.95)]
        z_frieze = 12.68
        z_cornice_bot = 12.92
        z_cornice_top = 13.38
        z_parapet_top = z_top_override or 14.08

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

    # 1. Rustic ashlar base plinth (Z: 0..1.05m + stone torus cap 1.05..1.18m)
    for b in range(n_bays):
        ub0, ub1 = b * bay_pitch, (b + 1) * bay_pitch
        uc = 0.5 * (ub0 + ub1)
        if b == door_bay:
            dw = min(2.25, bay_pitch * 0.62)
            place_seg(ub0, uc - 0.5 * dw, +0.06, -wall_thick, 0.0, 1.18, "rustic_base")
            place_seg(uc + 0.5 * dw, ub1, +0.06, -wall_thick, 0.0, 1.18, "rustic_base")
            for si in range(5):
                place_seg(uc - 0.5 * dw, uc + 0.5 * dw, +1.05 - si * 0.22, -wall_thick, si * 0.232, (si + 1) * 0.232, "trani_stone")
        elif basement_vents and bay_pitch >= 3.4:
            vw = 0.98
            place_seg(ub0, uc - 0.5 * vw, +0.06, -wall_thick, 0.0, 1.05, "rustic_base")
            place_seg(uc + 0.5 * vw, ub1, +0.06, -wall_thick, 0.0, 1.05, "rustic_base")
            place_seg(uc - 0.5 * vw, uc + 0.5 * vw, +0.06, -wall_thick, 0.0, 0.32, "rustic_base")
            place_seg(uc - 0.5 * vw, uc + 0.5 * vw, +0.06, -wall_thick, 0.84, 1.05, "rustic_base")
            gx, gy = p0[0] + uc * tx - 0.14 * nx, p0[1] + uc * ty - 0.14 * ny
            add_box("fence_black", gx, gy, 0.58, vw, 0.04, 0.50, rot_z=rot_z)
            place_seg(ub0, ub1, +0.08, -wall_thick, 1.05, 1.18, "trani_stone")
        else:
            place_seg(ub0, ub1, +0.06, -wall_thick, 0.0, 1.05, "rustic_base")
            place_seg(ub0, ub1, +0.08, -wall_thick, 1.05, 1.18, "trani_stone")

    # 2. Perforated masonry wall around open windows & walkable doors
    cur_z = 1.18
    for fl_idx, (wz0, wz1) in enumerate(win_bands):
        for b in range(n_bays):
            ub0, ub1 = b * bay_pitch, (b + 1) * bay_pitch
            uc = 0.5 * (ub0 + ub1)
            if fl_idx == 0 and b == door_bay:
                dw = min(2.10, bay_pitch * 0.58)
                place_seg(ub0, uc - 0.5 * dw, 0.0, -wall_thick, 1.18, wz1, wall_mat)
                place_seg(uc + 0.5 * dw, ub1, 0.0, -wall_thick, 1.18, wz1, wall_mat)
                place_seg(uc - 0.5 * dw, uc + 0.5 * dw, 0.0, -wall_thick, 3.85, wz1, wall_mat)
                # Stone surround + glazed double door (left leaf closed, right leaf open inward!)
                ox, oy = p0[0] + uc * tx, p0[1] + uc * ty
                for sgn in (-1.0, +1.0):
                    add_box("trani_stone", ox + sgn * (0.5 * dw + 0.08) * tx + 0.03 * nx,
                            oy + sgn * (0.5 * dw + 0.08) * ty + 0.03 * ny, 2.52, 0.16, 0.08, 2.75, rot_z=rot_z)
                add_box("trani_stone", ox + 0.03 * nx, oy + 0.03 * ny, 3.92, dw + 0.32, 0.08, 0.18, rot_z=rot_z)
                # Left leaf closed + transom glass (sits on the floor Z=1.16)
                add_box("frame_gold", ox - 0.25 * dw * tx - 0.20 * nx, oy - 0.25 * dw * ty - 0.20 * ny, 2.45, 0.48 * dw, 0.06, 2.55, rot_z=rot_z)
                # Right leaf hinged exactly at the East jamb, swung 90deg inward (walkable!)
                hx_door = ox + 0.5 * dw * tx - 0.20 * nx
                hy_door = oy + 0.5 * dw * ty - 0.20 * ny
                leaf_w_door = 0.48 * dw
                cx_door = hx_door - 0.5 * leaf_w_door * nx
                cy_door = hy_door - 0.5 * leaf_w_door * ny
                add_box("frame_gold", cx_door, cy_door, 2.45, leaf_w_door, 0.06, 2.55, rot_z=rot_z + math.pi / 2)
                add_box("glass_clear", cx_door, cy_door, 2.45, leaf_w_door - 0.12, 0.02, 2.35, rot_z=rot_z + math.pi / 2)
                # Brass handle on the closed leaf + intercom bell beside the door
                add_box("frame_dark", ox - 0.02 * dw * tx - 0.24 * nx, oy - 0.02 * dw * ty - 0.24 * ny, 2.45, 0.04, 0.10, 0.28, rot_z=rot_z)
                add_box("sign_white", ox + (0.5 * dw + 0.28) * tx + 0.02 * nx, oy + (0.5 * dw + 0.28) * ty + 0.02 * ny, 2.55, 0.14, 0.05, 0.22, rot_z=rot_z)
                # Exterior solid steps from street level (Z=0) up to the raised floor (Z=1.16)!
                for st_i in range(5):
                    v_out = (5 - st_i) * 0.32
                    v_in = (4 - st_i) * 0.32
                    z_top_st = (st_i + 1) * (1.16 / 5.0)
                    place_seg(uc - 0.5 * dw, uc + 0.5 * dw, v_out, v_in, 0.0, z_top_st, "trani_stone")
                continue

            place_seg(ub0, ub1, 0.0, -wall_thick, cur_z, wz0, wall_mat)
            place_seg(ub0, uc - 0.5 * win_w_eff, 0.0, -wall_thick, wz0, wz1, wall_mat)
            place_seg(uc + 0.5 * win_w_eff, ub1, 0.0, -wall_thick, wz0, wz1, wall_mat)

            # Interior plaster finish on inside face of exterior wall (-wall_thick)
            place_seg(ub0, ub1, -wall_thick + 0.02, -wall_thick - 0.01, cur_z + 0.05, wz0, "interior_wall")
            place_seg(ub0, uc - 0.5 * win_w_eff, -wall_thick + 0.02, -wall_thick - 0.01, wz0, wz1, "interior_wall")
            place_seg(uc + 0.5 * win_w_eff, ub1, -wall_thick + 0.02, -wall_thick - 0.01, wz0, wz1, "interior_wall")

            # Deterministic shutter variation on ALL floors of side streets
            # (Street View shows many ground-floor windows with half-closed shutters!)
            hval = (shutter_seed * 17 + fl_idx * 31 + b * 13) % 11
            if shutter_seed == 0:
                s_drop = 0.0
            elif fl_idx == 0:
                s_drop = [0.0, 0.18, 0.0, 0.32, 0.0, 0.18, 0.0, 0.0, 0.32, 0.0, 0.18][hval]
            else:
                s_drop = [0.0, 0.0, 0.18, 0.0, 0.32, 0.0, 0.48, 0.0, 0.22, 0.0, 0.0][hval]

            build_detailed_window(
                (p0[0] + uc * tx, p0[1] + uc * ty), (tx, ty), (nx, ny),
                w=win_w_eff, z0=wz0, z1=wz1, wall_depth=wall_thick,
                mullion_cols=3 if win_w_eff >= 1.65 else 2,
                shutter_drop=(s_drop if shutters else 0.0),
                has_grille=(ground_grilles and fl_idx == 0),
                blind=(b in blind_bays),
                frame_mat=frame_mat,
                persiana=1.0 if shutters else 0.0,
                persiana_drop=(1.0 if ((b + fl_idx) % 7 == 3) else 0.0) if shutters else 0.0,
            )

        if fl_idx == 0:
            z_mid = 5.56
            place_seg(0.02, L - 0.02, +0.035, +0.004, z_mid - 0.075, z_mid + 0.075, "stucco_trim")
            add_ashlar_run("trani_stone", (p0[0] + 0.02 * tx + 0.006 * nx, p0[1] + 0.02 * ty + 0.006 * ny, z_mid - 0.075),
                           (p1[0] - 0.02 * tx + 0.006 * nx, p1[1] - 0.02 * ty + 0.006 * ny, z_mid - 0.075),
                           (nx, ny), STRING_PROFILE, block=0.70, gap=0.014)
        cur_z = wz1

    place_seg(0.0, L, 0.0, -wall_thick, cur_z, z_frieze, wall_mat)

    # 3. Giant Pilasters (single or paired double-lesene as seen on Via Vitrani!)
    if has_pilasters:
        cw = min(0.86, bay_pitch * 0.22)
        place_seg(0.02, cw, +0.08, +0.004, 1.19, z_frieze - 0.01, "stucco_trim")
        place_seg(L - cw, L - 0.02, +0.08, +0.004, 1.19, z_frieze - 0.01, "stucco_trim")
        pw = min(0.50, bay_pitch * 0.14)
        for b in range(1, n_bays):
            up = b * bay_pitch
            if double_pilasters:
                place_seg(up - 0.42, up - 0.10, +0.075, +0.004, 1.19, z_frieze - 0.01, "stucco_trim")
                place_seg(up + 0.10, up + 0.42, +0.075, +0.004, 1.19, z_frieze - 0.01, "stucco_trim")
            else:
                place_seg(up - 0.5 * pw, up + 0.5 * pw, +0.075, +0.004, 1.19, z_frieze - 0.01, "stucco_trim")

    place_seg(0.0, L, +0.10, -wall_thick, z_frieze, z_cornice_bot, "stucco_trim")

    # 3b. Corner quoins (bugne angolari): alternating long/short travertine blocks
    if L > 6.0:
        zq0, zq1 = 1.18, z_frieze - 0.04
        nq = max(6, int(round((zq1 - zq0) / 0.44)))
        hq = (zq1 - zq0) / nq
        for _ce in (0, 1):
            _cx = p0[0] if _ce == 0 else p1[0]
            _cy = p0[1] if _ce == 0 else p1[1]
            _ts = +1.0 if _ce == 0 else -1.0
            for _kk in range(nq):
                _long = (_kk % 2 == 0)
                _Lb = 0.92 if _long else 0.50
                _th = 0.105 if _long else 0.075
                _uu = _ts * (0.5 * _Lb)
                add_box("trani_stone", _cx + _uu * tx + (0.014 + 0.5 * _th) * nx,
                        _cy + _uu * ty + (0.014 + 0.5 * _th) * ny,
                        zq0 + (_kk + 0.5) * hq, _Lb, _th, hq * 0.93, rot_z=rot_z)

    # 4. Cornice + Parapet + Stone Coping — all laid as real moulded ashlar blocks
    if has_red_cornice:
        place_seg(0.0, L, +0.22, -wall_thick + 0.02, z_cornice_bot, z_cornice_top, "cornice_red")
        place_seg(0.0, L, +0.26, +0.18, z_cornice_top - 0.14, z_cornice_top + 0.03, "cornice_red")
    else:
        place_seg(0.0, L, +0.20, -wall_thick + 0.02, z_cornice_bot, z_cornice_top, "stucco_trim")

    # Projecting moulded cornice (gorge, fillet, cavetto, corona) swept per stone block
    _cn = "cornice_red" if has_red_cornice else "stucco_trim"
    add_ashlar_run(_cn, (p0[0] + 0.012 * nx, p0[1] + 0.012 * ny, z_cornice_top - 0.44),
                   (p1[0] + 0.012 * nx, p1[1] + 0.012 * ny, z_cornice_top - 0.44),
                   (nx, ny), CORNICE_PROFILE, block=0.66, gap=0.016)

    # Dentil course under the corona (real dentils, each one a separate stone)
    if has_red_cornice and L > 4.0:
        _nd = max(2, int(L / 0.245))
        for _k in range(_nd):
            _uk = (_k + 0.5) * (L / _nd)
            add_box("cornice_red", p0[0] + _uk * tx + 0.115 * nx,
                    p0[1] + _uk * ty + 0.115 * ny, z_cornice_bot - 0.055,
                    0.105, 0.145, 0.115, rot_z=rot_z)

    place_seg(0.0, L, +0.03, -0.34, z_cornice_top, z_parapet_top - 0.12, wall_mat)
    # Moulded stone coping over the parapet, block by block
    add_ashlar_run("trani_stone", (p0[0] + 0.03 * nx, p0[1] + 0.03 * ny, z_parapet_top - 0.105),
                   (p1[0] + 0.03 * nx, p1[1] + 0.03 * ny, z_parapet_top - 0.105),
                   (nx, ny), COPE_PROFILE, block=0.72, gap=0.014)

    # 5. Architectural Floodlights on brackets along cornice + Downspouts (observed in crop_A & crop_B!)
    if floodlights and n_bays >= 3:
        for b in range(1, n_bays, 2):
            uf = (b + 0.5) * bay_pitch
            fx, fy = p0[0] + uf * tx, p0[1] + uf * ty
            add_rod("fence_black", (fx + 0.05 * nx, fy + 0.05 * ny, z_parapet_top + 0.02),
                    (fx + 0.72 * nx, fy + 0.72 * ny, z_parapet_top + 0.36), radius=0.022)
            add_box("fence_black", fx + 0.76 * nx, fy + 0.76 * ny, z_parapet_top + 0.34, 0.30, 0.20, 0.10, rot_z=rot_z)

    # Rainwater downspout near strip start if long wall
    if L >= 18.0:
        for ud in (0.65, L - 0.65):
            dxp, dyp = p0[0] + ud * tx + 0.06 * nx, p0[1] + ud * ty + 0.06 * ny
            add_cyl_z("frame_dark", dxp, dyp, 0.15, z_cornice_bot, 0.048, segs=10)
            for zcol in (1.5, 4.0, 6.5, 9.0):
                add_box("fence_black", dxp, dyp, zcol, 0.13, 0.12, 0.04, rot_z=rot_z)


# ---------------------------------------------------------------------------
# 1. EXTERIOR ENVELOPE — ALL 4 STREET FACADES + COURTYARD FACADES
# ---------------------------------------------------------------------------
# North Facade Wings (Via Ferdinando I d'Aragona — NO basement vents on front, champagne-gold frames, floodlights!)
build_facade_strip((-39.4, -30.0), (-13.5, -30.0), n_bays=5, floors=2, floodlights=True)
build_facade_strip((+13.5, -30.0), (+39.4, -30.0), n_bays=5, floors=2, floodlights=True)

# Return cheeks of Central Shoulders (Y=-30.85 to Y=-30.0)
build_facade_strip((-13.5, -30.85), (-13.5, -30.0), n_bays=1, floors=2, win_w=0.45, blind_bays=(0,))
build_facade_strip((+13.5, -30.0), (+13.5, -30.85), n_bays=1, floors=2, win_w=0.45, blind_bays=(0,))

# East Facade (Via Ruggiero Vitrani — Travertine tone, double pilasters, shutters, entrance!)
# Street View shows closed roller shutters (not grilles) on this facade: no grilles here.
build_facade_strip((+39.4, -30.0), (+39.4, -17.4), n_bays=3, floors=2, wall_mat="stucco_vitrani",
                   double_pilasters=True, ground_grilles=False, basement_vents=True, shutter_seed=3)
build_facade_strip((+39.4, -17.4), (+39.4, +34.2), n_bays=12, floors=2, wall_mat="stucco_vitrani",
                   double_pilasters=True, door_bay=9, ground_grilles=False, basement_vents=True, shutter_seed=5)

# South End-Walls of East & West Wings (Via Liberta — left bay of West end-wall is blind per SV_0578 + CCTV camera!)
build_facade_strip((+39.4, +34.2), (+28.4, +34.2), n_bays=2, floors=2, ground_grilles=True, wall_mat="stucco_pink")
build_facade_strip((-28.4, +34.2), (-39.4, +34.2), n_bays=2, floors=2, blind_bays=(1,), ground_grilles=True)
# CCTV Cameras on SW & SE corners (observed in SV_0576 & SV_0578!)
for cx_cam, cy_cam in [(-28.55, +34.35), (+28.55, +34.35), (-39.55, +13.2)]:
    add_rod("sign_white", (cx_cam, cy_cam, 4.35), (cx_cam, cy_cam + 0.32, 4.28), radius=0.025)
    add_box("sign_white", cx_cam, cy_cam + 0.36, 4.28, 0.14, 0.24, 0.12)

# Courtyard-facing Facades of East, North & West Wings (doors at courtyard stairs near Exedra!)
build_facade_strip((+28.4, +34.2), (+28.4, -17.4), n_bays=12, floors=2, door_bay=3, shutter_seed=2)
build_facade_strip((+28.4, -17.4), (+6.4, -17.4),  n_bays=5,  floors=2, door_bay=4)
build_facade_strip((-6.4, -17.4),  (-28.4, -17.4), n_bays=5,  floors=2, door_bay=0)
build_facade_strip((-28.4, -17.4), (-28.4, +34.2), n_bays=12, floors=2, door_bay=8, shutter_seed=7)

# West Facade (Via Alfredo Casardi — ramp entrance, floodlights along cornice, varied shutters!)
build_facade_strip((-39.4, +34.2), (-39.4, -17.4), n_bays=12, floors=2, door_bay=4, shutter_seed=11, floodlights=True)
build_facade_strip((-39.4, -17.4), (-39.4, -30.0), n_bays=3,  floors=2, shutter_seed=4, floodlights=True)

# Accessible ramp, handrail & fenced technical utility enclosure at Via Alfredo Casardi entrance (crop_D!)
add_box("trani_stone", -40.25, +14.85, 0.58, 1.55, 4.80, 1.16)
add_prism_xy("trani_stone", [(-41.0, +17.25), (-39.5, +17.25), (-39.5, +22.0), (-41.0, +22.0)], 0.0, 0.58)
for rx in (-40.95, -39.55):
    add_box("fence_teal", rx, +16.4, 1.55, 0.05, 8.2, 0.05)
    for ry in (+12.6, +14.6, +16.6, +18.6, +20.6):
        add_box("fence_teal", rx, ry, 1.05, 0.05, 0.05, 1.05)
# Green-fenced fire-pump / utility cabinet beside Via Casardi entrance (verified in crop_D bottom-left!)
add_box_mm("trani_stone", -44.6, +10.2, 0.0, -41.4, +13.4, 0.18)
add_box("sign_white", -43.0, +11.8, 0.98, 1.45, 1.25, 1.60)
for fx0, fy0, fx1, fy1 in [(-44.5, +10.3, -41.5, +10.3), (-44.5, +13.3, -41.5, +13.3), (-44.5, +10.3, -44.5, +13.3), (-41.5, +10.3, -41.5, +13.3)]:
    add_box_mm("fence_teal", fx0 - 0.03, fy0 - 0.03, 1.95, fx1 + 0.03, fy1 + 0.03, 2.01)
    for t_p in range(7):
        px_u = fx0 + (fx1 - fx0) * (t_p / 6.0)
        py_u = fy0 + (fy1 - fy0) * (t_p / 6.0)
        add_box("fence_teal", px_u, py_u, 1.08, 0.035, 0.035, 1.80)


# ---------------------------------------------------------------------------
# 2. TRUE CROSS-SHAPED CENTRAL MONUMENTAL BLOCK, PRONAOS & EXEDRA (crop_A + SAT_03!)
# ---------------------------------------------------------------------------
# Central Shoulders flanking piers (X: -13.5..-6.35 & +6.35..+13.5, Y_front = -30.85)
build_facade_strip((-13.5, -30.85), (-6.35, -30.85), n_bays=1, floors=2, win_w=2.30, has_red_cornice=False, z_top_override=12.85)
build_facade_strip((+6.35, -30.85), (+13.5, -30.85), n_bays=1, floors=2, win_w=2.30, has_red_cornice=False, z_top_override=12.85)
for sx0, sx1 in [(-13.5, -6.35), (+6.35, +13.5)]:
    add_box_mm("stucco_main", sx0, -30.85, 10.05, sx1, -30.45, 12.85)
    add_box_mm("cornice_red", sx0 - 0.10, -31.22, 12.85, sx1 + 0.10, -30.45, 13.38)
    add_box_mm("stucco_main", sx0, -30.82, 13.38, sx1, -30.48, 14.08)
    add_box_mm("trani_stone", sx0 - 0.05, -30.92, 14.08, sx1 + 0.05, -30.45, 14.22)

# TRUE CONTINUOUS HOLLOW CROSS-SHAPED CLERESTORY & SINGLE UNIFIED ROOF DECK (verified in SAT_03 & SAT_04!):
# Perimeter wall segments of the Cross (Transverse Front Bar [-13.45..+13.45, -30.60..-21.60] + Stem [-6.35..+6.35, -21.60..-17.40])
cross_walls = [
    (-13.38, -30.55, -13.02, -21.65),  # West cheek of front bar (inset 7cm from lower parapet to avoid coplanar z-fighting!)
    (+13.02, -30.55, +13.38, -21.65),  # East cheek of front bar
    (-13.38, -22.00,  -6.05, -21.65),  # South-West shoulder return
    ( +6.05, -22.00, +13.38, -21.65),  # South-East shoulder return
    ( -6.32, -21.65,  -5.95, -17.40),  # West wall of longitudinal stem
    ( +5.95, -21.65,  +6.32, -17.40),  # East wall of longitudinal stem
    (-13.38, -30.60, +13.38, -30.25),  # North clerestory wall behind piers
]
for wx0, wy0, wx1, wy1 in cross_walls:
    add_box_mm("stucco_main", wx0, wy0, 10.75, wx1, wy1, 14.08)
    add_box_mm("trani_stone", wx0 - 0.06, wy0 - 0.06, 14.08, wx1 + 0.06, wy1 + 0.06, 14.22)

# Continuous Red Cornice hugging ONLY the outer perimeter of the Cross (never cutting across the interior roof!)
for cx0, cy0, cx1, cy1 in [
    (-13.68, -30.72, -13.38, -21.38),
    (+13.38, -30.72, +13.68, -21.38),
    (-13.68, -21.68,  -6.32, -21.36),
    ( +6.32, -21.68, +13.68, -21.36),
    ( -6.64, -21.68,  -6.30, -17.40),
    ( +6.30, -21.68,  +6.64, -17.40),
]:
    add_box_mm("cornice_red", cx0, cy0, 12.85, cx1, cy1, 13.38)

# Single Unified Continuous Roof Membrane across Transverse Bar + Stem + Semicircular Exedra (Z = 13.40..13.58m)
add_box_mm("roof_flat", -13.05, -30.25, 13.40, +13.05, -22.00, 13.58)
add_box_mm("roof_flat",  -5.95, -22.05, 13.40,  +5.95, -17.35, 13.58)
# Central square skylight / roof hatch at center of Cross (seen in SAT_03!)
add_box("trani_stone", 0.0, -25.6, 13.68, 1.65, 1.65, 0.22)
add_box("glass_clear", 0.0, -25.6, 13.80, 1.38, 1.38, 0.06)

# --- Two Colossal Trani Stone Semicircular Piers WITH AUTHENTIC VERTICAL FIN ROSTRUM (crop_A & SAT_03!) ---
PIER_R = 1.65
PIER_Y = -32.75
PIER_Z_CYL = 15.25

for sign in (-1.0, +1.0):
    px = sign * 4.68
    n_courses = 28
    z_start = 1.16
    ch = (PIER_Z_CYL - z_start) / n_courses
    for c in range(n_courses):
        zc0 = z_start + c * ch
        zc1 = zc0 + ch - 0.012
        add_box_mm("trani_stone", px - PIER_R, PIER_Y, zc0, px + PIER_R, -30.50, zc1)
        add_cyl_z("trani_stone", px, PIER_Y, zc0, zc1, PIER_R, segs=22, half_front=True)
        add_box_mm("trani_joint", px - PIER_R + 0.015, PIER_Y + 0.015, zc1, px + PIER_R - 0.015, -30.52, zc1 + 0.012)
        add_cyl_z("trani_joint", px, PIER_Y, zc1, zc1 + 0.012, PIER_R - 0.015, segs=20, half_front=True)

    # Flat Trani stone cap on cylinder drum
    add_cyl_z("trani_stone", px, PIER_Y, PIER_Z_CYL, PIER_Z_CYL + 0.14, PIER_R + 0.03, segs=22, half_front=True)
    add_box_mm("trani_stone", px - PIER_R - 0.03, PIER_Y, PIER_Z_CYL, px + PIER_R + 0.03, -30.50, PIER_Z_CYL + 0.14)

    # AUTHENTIC VERTICAL RECTANGULAR STONE FIN / ROSTRUM projecting from upper pier crown (seen in n00047 & SAT_03!)
    fin_x = px - sign * 0.35
    add_box_mm("trani_stone", fin_x - 0.21, PIER_Y - PIER_R - 0.62, 12.80, fin_x + 0.21, PIER_Y - 0.40, 16.05)
    add_box_mm("trani_joint", fin_x - 0.23, PIER_Y - PIER_R - 0.64, 16.05, fin_x + 0.23, PIER_Y - 0.38, 16.14)

    # 3-stepped monumental Trani stone plinths / benches at base of each pier
    for y_fr, y_bk, za, zb, hw in [
        (-36.25, -32.75, 0.00, 0.50, PIER_R + 0.32),
        (-35.50, -32.75, 0.50, 0.98, PIER_R + 0.20),
        (-34.75, -32.75, 0.98, 1.46, PIER_R + 0.10),
    ]:
        add_box_mm("trani_stone", px - hw, y_fr, za, px + hw, y_bk, zb - 0.04)
        add_box_mm("trani_joint", px - hw - 0.025, y_fr - 0.025, zb - 0.04, px + hw + 0.025, y_bk, zb)

# --- Central Grand Staircase: WIDE travertine terrace-flight as in ALA_01/ALA_02 ---
# The real entrance is served by a broad stepped platform spanning the whole central
# bay between the two stone piers, with solid travertine cheek parapets at the sides.
N_RISERS = 8
RISE = 1.16 / N_RISERS
TREAD = 0.36
STAIR_X = 4.15          # half width of the main flight (piers' inner face is at 3.03)
STAIR_Y0 = -36.30       # front (lowest) riser line
for s in range(N_RISERS):
    ys = STAIR_Y0 + s * TREAD
    z0s, z1s = s * RISE, (s + 1) * RISE
    add_box_mm("trani_stone", -STAIR_X, ys, z0s, +STAIR_X, ys + TREAD + 0.02, z1s - 0.015)
    add_box_mm("trani_joint", -STAIR_X, ys - 0.035, z1s - 0.015, +STAIR_X, ys + 0.02, z1s)

# Upper terrace deck between flight and facade
add_box_mm("trani_stone", -STAIR_X, -31.35, 1.12, +STAIR_X, -30.55, 1.16)
# Solid cheek parapets flanking the flight (top = terrace + 0.55 m) + moulded coping
for sgn in (-1.0, +1.0):
    xa, xb = sorted((sgn * STAIR_X, sgn * (STAIR_X + 0.42)))
    add_box_mm("trani_stone", xa, -36.55, 0.0, xb, -31.20, 1.62)
    add_box_mm("trani_joint", xa - 0.03, -36.58, 1.62, xb + 0.03, -31.17, 1.70)
    add_box_mm("trani_joint", xa + 0.02, -36.52, 0.95, xb - 0.02, -31.20, 0.99)

# Raised travertine walkway along the two central shoulders (as in ALA_01: the wings
# sit on a low plinth reached by 3 steps, not flush with the sidewalk)
for wx0, wx1 in [(-13.50, -5.10), (+5.10, +13.50)]:
    add_box_mm("trani_stone", wx0, -33.95, 0.0, wx1, -30.55, 0.58)
    add_box_mm("trani_joint", wx0 - 0.02, -33.98, 0.58, wx1 + 0.02, -30.55, 0.63)
    for k in range(3):
        add_box_mm("trani_stone", wx0, -34.75 + k * 0.27, 0.0, wx1, -34.48 + k * 0.27, 0.19 * (3 - k))
        add_box_mm("trani_joint", wx0, -34.78 + k * 0.27, 0.19 * (3 - k) - 0.015, wx1, -34.75 + k * 0.27, 0.19 * (3 - k))

# GAME=1: superfici calpestabili dell'ingresso principale (gradinata centrale +
# due spalliere con i loro 3 gradini) — le rampe esentano anche i voxel.
_game_ramp(0.0, STAIR_Y0, 0.0, STAIR_Y0 + N_RISERS * TREAD, 0.0, 1.16, 2 * STAIR_X)
_game_ramp(-9.3, -34.75, -9.3, -33.94, 0.0, 0.58, 8.4)
_game_ramp(+9.3, -34.75, +9.3, -33.94, 0.0, 0.58, 8.4)
_game_room(-4.55, -33.40, +4.55, -30.55, 1.16)

# --- Monumental Entrance Vestibule, PON Plaques, Ceiling Neon & OPEN Glazed Doorway! ---
# Flat ashlar stone wall between the two semicircular piers (X in [-3.03, +3.03], Y = -32.55)
add_box_mm("trani_stone", -3.03, -32.55, 1.16, -2.18, -30.60, 14.75)
add_box_mm("trani_stone", +2.18, -32.55, 1.16, +3.03, -30.60, 14.75)
add_box_mm("trani_stone", -2.18, -32.55, 5.45, +2.18, -30.60, 7.35)
add_box_mm("trani_stone", -2.18, -32.55, 11.75, +2.18, -30.60, 14.75)
# Crown cornice & floodlight above central loggia (n00047!)
add_box_mm("trani_joint", -3.08, -32.85, 14.75, +3.08, -30.55, 15.05)
add_rod("fence_black", (0.0, -32.65, 15.05), (0.0, -33.45, 15.55), radius=0.025)
add_box("fence_black", 0.0, -33.50, 15.55, 0.34, 0.22, 0.12)

# Colored PON Institutional Plaques flanking the portal (observed in n00047 & ALA_01!)
# Left side: light-blue upper plaque + yellow lower plaque
add_box("desk_blue",     -2.60, -32.58, 4.15, 0.68, 0.03, 0.92)
add_box("plaque_yellow", -2.60, -32.58, 3.18, 0.68, 0.03, 0.88)
# Right side: green upper plaque + 4 small accreditation plaques
add_box("flag_green",    +2.60, -32.58, 4.18, 0.68, 0.03, 0.86)
for r_i, pz in enumerate((3.52, 3.24)):
    for c_i, px_o in enumerate((+2.42, +2.76)):
        add_box("plaque_yellow" if (r_i + c_i) % 2 == 0 else "sign_white", px_o, -32.58, pz, 0.28, 0.03, 0.20)

# Portal soffit linear neon fixture + vestibule floor
add_box_mm("trani_stone", -2.18, -33.00, 1.12, +2.18, -30.55, 1.16)
add_box("sign_white", 0.0, -31.85, 5.42, 0.12, 1.15, 0.05)

# Dark brown paneled portal surround at Y = -31.15 with OPEN central glazed brass entrance doors!
add_box_mm("wood_portal", -2.18, -31.22, 1.16, -0.82, -31.06, 5.45)
add_box_mm("wood_portal", +0.82, -31.22, 1.16, +2.18, -31.06, 5.45)
add_box_mm("wood_portal", -0.82, -31.22, 3.78, +0.82, -31.06, 5.45)
# White Marble Institutional Plaque ("LICEO CLASSICO STATALE ALFREDO CASARDI BARLETTA")
add_box("wood_portal", 0.0, -31.25, 4.62, 1.72, 0.05, 0.86)
add_box("sign_white",  0.0, -31.28, 4.62, 1.58, 0.04, 0.74)
# Double brass-gold glazed vestibule doors: left closed, right swung open 90 deg
# into the Grand Atrium, hinged exactly at the East jamb (X=+0.82, Y=-31.14)!
add_box("frame_gold", -0.41, -31.14, 2.46, 0.78, 0.06, 2.58)
add_box("glass_clear",-0.41, -31.14, 2.46, 0.66, 0.02, 2.38)
add_box("frame_gold", +0.82, -30.75, 2.46, 0.78, 0.06, 2.58, rot_z=math.radians(90.0))
add_box("glass_clear",+0.82, -30.75, 2.46, 0.66, 0.02, 2.38, rot_z=math.radians(90.0))
# Brass handles on both leaves
add_box("frame_dark", -0.06, -31.14, 2.45, 0.04, 0.10, 0.28)
add_box("frame_dark", +0.82, -30.40, 2.45, 0.10, 0.04, 0.28)

# --- Deep Recessed Square Upper Loggia (3x3 champagne-gold mullions, molded frame, low rail, IT & EU flags!) ---
# Molded Trani stone picture-frame surround around loggia opening (X: -2.18..+2.18, Z: 7.35..11.75)
add_box_mm("trani_joint", -2.36, -32.66, 7.20, +2.36, -32.52, 7.42)
add_box_mm("trani_joint", -2.36, -32.66, 11.72, +2.36, -32.52, 11.90)
add_box_mm("trani_joint", -2.36, -32.66, 7.42, -2.18, -32.52, 11.72)
add_box_mm("trani_joint", +2.18, -32.66, 7.42, +2.36, -32.52, 11.72)
# Deep stone soffit & sill of loggia
add_box_mm("trani_stone", -2.18, -32.55, 7.35, +2.18, -31.00, 7.48)
add_box_mm("trani_stone", -2.18, -32.55, 11.62, +2.18, -31.00, 11.75)
# 3x3 Champagne-gold monumental glazed screen at Y = -31.18 (transparent into First-Floor Hall!)
build_detailed_window(
    (0.0, -31.18), (1.0, 0.0), (0.0, -1.0),
    w=4.20, z0=7.48, z1=11.60, wall_depth=0.32, mullion_cols=3, frame_mat="frame_gold"
)
# Low protective metal rail across loggia sill + 2 authentic inclined flags (IT & EU, n00047!)
add_box("frame_gold", 0.0, -32.15, 7.82, 4.25, 0.04, 0.04)
for fx, flag_mats in [(-0.28, ["flag_green", "sign_white", "flag_red"]), (+0.28, ["flag_eu", "flag_eu", "flag_eu"])]:
    add_rod("pv_frame", (fx, -32.15, 7.55), (fx, -33.25, 9.65), radius=0.022)
    for si, sm in enumerate(flag_mats):
        add_box(sm, fx + (si - 1) * 0.20, -32.92, 8.65 - si * 0.04, 0.20, 0.55, 1.05)


# --- Semicircular Courtyard Exedra (7 curved bays, 3 window tiers, curved red cornice) ---
EX_CX, EX_CY, EX_R = 0.0, -17.4, 6.35
for b in range(7):
    a0 = math.pi * b / 7.0
    a1 = math.pi * (b + 1) / 7.0
    p0 = (EX_CX + EX_R * math.cos(a0), EX_CY + EX_R * math.sin(a0))
    p1 = (EX_CX + EX_R * math.cos(a1), EX_CY + EX_R * math.sin(a1))
    build_facade_strip(p0, p1, n_bays=1, floors=3, win_w=1.52, has_pilasters=True, has_red_cornice=True, z_top_override=14.08)

# Semicircular Exedra roof slab unified at Z: 13.40..13.58m with radial membrane seams (SAT_04!)
ex_roof_poly = [(EX_CX + (EX_R - 0.35) * math.cos(math.pi * i / 28), EX_CY + (EX_R - 0.35) * math.sin(math.pi * i / 28)) for i in range(29)]
add_prism_xy("roof_flat", ex_roof_poly, 13.40, 13.58)
for rad_i in range(1, 7):
    ar = math.pi * rad_i / 7.0
    add_rod("trani_joint", (EX_CX, EX_CY, 13.59),
            (EX_CX + (EX_R - 0.42) * math.cos(ar), EX_CY + (EX_R - 0.42) * math.sin(ar), 13.59), radius=0.025, segs=6)

# Twin Exterior Courtyard Staircases flanking the Exedra with Brick-Terracotta Parapet Cheeks + Floodlight Poles (SAT_04!)
for sgn in (-1.0, +1.0):
    scx = sgn * 9.2
    add_box_mm("trani_stone", scx - 1.8, -17.4, 0.0, scx + 1.8, -15.6, 1.16)
    for st in range(5):
        add_box_mm("trani_stone", scx - 1.5, -15.6 + st * 0.32, (4 - st) * 0.23, scx + 1.5, -15.28 + st * 0.32, (5 - st) * 0.23)
    # GAME=1: gradinata + pianerottolo calpestabili (cortile <-> edificio)
    _game_ramp(scx, -15.6, scx, -14.0, 1.16, 0.0, 3.0)
    _game_room(scx - 1.8, -17.4, scx + 1.8, -15.6, 1.16)
    add_box_mm("court_red",   scx - 1.88, -17.4, 0.0, scx - 1.65, -13.9, 1.38)
    add_box_mm("court_red",   scx + 1.65, -17.4, 0.0, scx + 1.88, -13.9, 1.38)
    add_box_mm("trani_stone", scx - 1.92, -17.4, 1.38, scx - 1.62, -13.86, 1.48)
    add_box_mm("trani_stone", scx + 1.62, -17.4, 1.38, scx + 1.92, -13.86, 1.48)
    # Tall Courtyard Sports Floodlight Pole (visible with diagonal shadows in SAT_04!)
    fl_px, fl_py = sgn * 8.4, -12.8
    add_cyl_z("fence_black", fl_px, fl_py, 0.0, 8.8, 0.075, segs=8)
    add_box("fence_black", fl_px, fl_py + 0.12, 8.85, 0.85, 0.14, 0.10)
    for fx_off in (-0.28, +0.28):
        add_box("pv_frame", fl_px + fx_off, fl_py + 0.22, 8.95, 0.26, 0.18, 0.16)

# Small Glass Greenhouse / Conservatory + Planter Pots & Manhole Covers in NW Courtyard (SAT_04!)
add_box_mm("rustic_base", -16.8, -17.2, 0.0, -13.6, -13.8, 0.45)
add_box("glass_clear", -15.2, -15.5, 1.45, 3.05, 3.25, 2.00)
for gx in (-16.7, -15.2, -13.7):
    for gy in (-17.1, -15.5, -13.9):
        add_box("frame_dark", gx, gy, 1.45, 0.06, 0.06, 2.05)
add_box("glass_clear", -15.2, -15.5, 2.52, 3.15, 3.35, 0.12)
for mh_x, mh_y in [(-11.5, -12.2), (-6.8, -10.8), (+7.2, -11.4), (-22.0, -14.5)]:
    add_box("frame_dark", mh_x, mh_y, 0.04, 0.68, 0.68, 0.02)
for pot_x in (-17.6, -13.0):
    add_box("court_red",   pot_x, -14.5, 0.25, 0.55, 0.55, 0.45)
    add_box("hedge_green", pot_x, -14.5, 0.58, 0.62, 0.62, 0.35)


# ---------------------------------------------------------------------------
# 3. HOLLOW ROOF DECKS & ROOFTOP TECHNICAL VOLUMES / SOLAR / SKYLIGHTS (SAT_03..07!)
# ---------------------------------------------------------------------------
# Roof slabs ONLY at roof level (Z: 10.55..10.82m), including the two shoulder pockets flanking the Exedra stem!
add_box_mm("roof_flat", -39.05, -29.65, 10.55, -13.38, -17.75, 10.82)
add_box_mm("roof_flat", +13.38, -29.65, 10.55, +39.05, -17.75, 10.82)
add_box_mm("roof_flat", -13.42, -21.65, 10.55,  -6.32, -17.75, 10.82)
add_box_mm("roof_flat",  +6.32, -21.65, 10.55, +13.42, -17.75, 10.82)
add_box_mm("roof_flat", -39.05, -17.75, 10.55, -28.75, +33.85, 10.82)
add_box_mm("roof_flat", +28.75, -17.75, 10.55, +39.05, +33.85, 10.82)
# Spine curbs & transverse expansion-joint seams along East, West & North roofs (seen in SAT_05 & SAT_07!)
add_box_mm("trani_stone", -34.1, -16.0, 10.82, -33.7, +32.5, 11.10)
add_box_mm("trani_stone", +33.7, -16.0, 10.82, +34.1, +32.5, 11.10)
for y_seam in range(-15, 33, 6):
    add_box_mm("trani_joint", -38.9, y_seam - 0.05, 10.82, -28.9, y_seam + 0.05, 10.85)
    add_box_mm("trani_joint", +28.9, y_seam - 0.05, 10.82, +38.9, y_seam + 0.05, 10.85)
for x_seam in (-34.0, -28.0, -22.0, -16.0, +16.0, +22.0, +28.0, +34.0):
    add_box_mm("trani_joint", x_seam - 0.05, -29.5, 10.82, x_seam + 0.05, -17.9, 10.85)

# Rooftop Staircase Penthouse + HVAC Chillers & Vent Chimneys on East & West Wings (SAT_05!)
add_box_mm("stucco_main", +31.4, +24.5, 10.82, +36.6, +28.4, 13.15)
add_box_mm("pv_frame",    +31.25,+24.35,13.15, +36.75,+28.55,13.28)
add_box("frame_dark",     +34.0, +24.48,11.845, 0.95, 0.08, 2.05)
for hv_x, hv_y, hv_z in [(+33.8, +21.5, 10.82), (+35.4, +21.5, 10.82), (-35.0, +27.5, 10.82), (+17.5, +26.5, 13.25), (+19.4, +26.5, 13.25)]:
    add_box("sign_white", hv_x, hv_y, hv_z + 0.52, 1.15, 0.65, 0.98)
    add_cyl_z("fence_black", hv_x - 0.25, hv_y + 0.34, hv_z + 0.55, hv_z + 0.58, 0.22, segs=12)
for vc_x, vc_y in [(-32.0, -24.0), (+32.0, -24.0), (-35.5, +8.0), (+35.5, -4.0)]:
    add_cyl_z("pv_frame", vc_x, vc_y, 10.82, 11.65, 0.14, segs=10)
    add_cyl_z("pv_frame", vc_x, vc_y, 11.65, 11.74, 0.24, segs=10)


# ---------------------------------------------------------------------------
# 4. SOUTH BLOCK ON VIA LIBERTA (3 Floors + Indoor Gym + Fire Stairs + Skylights + PV)
# ---------------------------------------------------------------------------
# v8: il corpo palestra su Via Liberta e' intonacato bianco, finestre alte SENZA
# persiane e senza grate: davanti alla vetrata del piano terra c'e' la gabbia verde
# antisfondamento (ALA_12/ALA_13 del rilievo Lookaround).
build_facade_strip((+22.5, +33.2), (-22.5, +33.2), n_bays=9, floors=3, win_w=2.30,
                   has_red_cornice=False, ground_grilles=False, frame_mat="frame_dark",
                   shutter_seed=0, z_top_override=13.75, wall_mat="stucco_white", shutters=False)
build_facade_strip((+22.5, +20.5), (+22.5, +33.2), n_bays=3, floors=3, win_w=1.85, has_red_cornice=False,
                   frame_mat="frame_dark", z_top_override=13.75, wall_mat="stucco_white", shutters=False)
build_facade_strip((-22.5, +33.2), (-22.5, +20.5), n_bays=3, floors=3, win_w=1.85, has_red_cornice=False,
                   frame_mat="frame_dark", z_top_override=13.75, wall_mat="stucco_white", shutters=False)
build_facade_strip((-22.5, +20.5), (-11.5, +20.5), n_bays=2, floors=3, win_w=1.95, has_red_cornice=False, door_bay=0, z_top_override=13.75)
build_facade_strip((+11.5, +20.5), (+22.5, +20.5), n_bays=2, floors=3, win_w=1.95, has_red_cornice=False, door_bay=1, z_top_override=13.75)
build_facade_strip((-11.5, +20.5), (-11.5, +15.0), n_bays=1, floors=2, win_w=1.80, has_red_cornice=False, z_top_override=11.20)
build_facade_strip((+11.5, +15.0), (+11.5, +20.5), n_bays=1, floors=2, win_w=1.80, has_red_cornice=False, z_top_override=11.20)
build_facade_strip((-11.5, +15.0), (+11.5, +15.0), n_bays=5, floors=2, win_w=2.10, has_red_cornice=False, door_bay=2, z_top_override=11.20)

# Close Upper 3rd-Floor North Clerestory Wall of South Block above the 2-Story Gym Projection (Y=+20.5, X=-11.5..+11.5, Z=10.75..13.75)!
s3_pitch = 23.0 / 5.0
for sb in range(5):
    sx_a = -11.5 + sb * s3_pitch
    sx_b = sx_a + s3_pitch
    sx_c = 0.5 * (sx_a + sx_b)
    add_box_mm("stucco_main", sx_a, +20.50, 10.72, sx_c - 0.95, +20.90, 11.95)
    add_box_mm("stucco_main", sx_c + 0.95, +20.50, 10.72, sx_b, +20.90, 11.95)
    build_detailed_window((sx_c, +20.50), (1.0, 0.0), (0.0, -1.0), w=1.90, z0=10.82, z1=11.95, wall_depth=0.40, mullion_cols=3, frame_mat="frame_dark")
add_box_mm("stucco_main", -11.5, +20.50, 11.95, +11.5, +20.90, 12.92)
add_box_mm("stucco_trim", -11.5, +20.25, 12.92, +11.5, +20.88, 13.38)
add_box_mm("stucco_main", -11.5, +20.47, 13.38, +11.5, +20.84, 13.63)
add_box_mm("trani_stone", -11.5, +20.41, 13.63, +11.5, +20.88, 13.75)

# Hollow Roof Slabs of South Block + Ribbed Gym Roof + South Shed Band with 9 Rectangular Skylights (SAT_06!)
add_box_mm("roof_flat", -22.15, +20.85, 13.00, +22.15, +32.85, 13.25)
add_box_mm("roof_flat", -11.15, +15.35, 10.50, +11.15, +20.85, 10.78)
for rib_x in range(-10, 11, 2):
    add_box_mm("trani_joint", rib_x - 0.06, +15.40, 10.78, rib_x + 0.06, +20.50, 10.83)
# v8: GABBIA VERDE ANTISFONDAMENTO sulle vetrate del piano terra del corpo palestra
# (la "rete" teal che si vede in tutte le foto Lookaround di Via Liberta: montanti,
#  correnti e pannelli a maglia davanti alle finestre, da z=1,25 a z=4,45).
_CAGE_Y = +34.30
_CAGE_X0, _CAGE_X1 = -22.2, +22.2
for _cz in (1.28, 2.62, 4.42):
    add_box("frame_dark", 0.0, _CAGE_Y, _cz, _CAGE_X1 - _CAGE_X0, 0.06, 0.06)
for _k in range(19):
    _cx = _CAGE_X0 + _k * (_CAGE_X1 - _CAGE_X0) / 18.0
    add_box("frame_dark", _cx, _CAGE_Y, 2.85, 0.07, 0.07, 3.24)
    add_box("frame_dark", _cx, _CAGE_Y - 0.12, 2.85, 0.05, 0.10, 0.10)
for _k in range(88):
    _cx = _CAGE_X0 + _k * (_CAGE_X1 - _CAGE_X0) / 87.0
    add_box("mesh_teal", _cx, _CAGE_Y, 2.85, 0.018, 0.012, 3.14)
for _k in range(11):
    _cz2 = 1.34 + _k * 0.30
    add_box("mesh_teal", 0.0, _CAGE_Y, _cz2, _CAGE_X1 - _CAGE_X0, 0.012, 0.018)

# Detailed Fire-Escape Staircase on SE facade with white stepped stringers, teal posts & yellow handrails (crop_B!)
add_box_mm("sign_white", +18.4, +33.2, 8.10, +22.2, +34.85, 8.32)
add_box_mm("sign_white", +10.2, +33.2, 4.42, +13.6, +34.85, 4.64)
for st_i in range(15):
    t = st_i / 15.0
    # Stringers touch the facade (Y=33.2) and reach the posts (Y=34.75): no floating!
    add_box("sign_white", +13.6 + t * 4.8, +33.95, 4.62 + t * 3.52, 0.40, 1.50, 0.18)
    add_box("sign_white", +4.8  + t * 5.4, +33.95, 0.20 + t * 4.25, 0.42, 1.50, 0.18)
# Yellow safety handrails (seen in SV_0562!)
add_rod("plaque_yellow", (+4.8, +34.72, 1.15), (+10.2, +34.72, 5.40), radius=0.03)
add_rod("plaque_yellow", (+10.2,+34.72, 5.40), (+13.6, +34.72, 5.40), radius=0.03)
add_rod("plaque_yellow", (+13.6,+34.72, 5.40), (+18.4, +34.72, 9.05), radius=0.03)
add_rod("plaque_yellow", (+18.4,+34.72, 9.05), (+22.2, +34.72, 9.05), radius=0.03)
for sx in (+4.9, +7.6, +10.2, +13.6, +16.0, +18.4, +22.0):
    zh = 9.1 if sx >= 18.0 else (5.45 if sx >= 10.0 else 3.2)
    add_box("fence_teal", sx, +34.75, 0.5 * zh, 0.12, 0.12, zh)

# Second steel fire-escape stair inside West driveway gap (observed in SV_0576!)
# Solid support mass under the flights (no floating steps!) + landings + posts
add_box_mm("frame_dark", -24.2, +24.0, 4.5, -22.5, +26.2, 4.7)
add_box_mm("frame_dark", -24.2, +24.0, 8.3, -22.5, +26.2, 8.5)
add_box_mm("frame_dark", -23.95, +21.9, 0.0, -22.75, +24.3, 4.5)
add_box_mm("frame_dark", -23.95, +21.9, 0.0, -22.75, +24.3, 8.3)
for zf in range(28):
    add_box("frame_dark", -23.35, +22.2 + (zf % 7) * 0.30, 0.3 + zf * 0.30, 1.1, 0.28, 0.08)
add_cyl_z("frame_dark", -23.9, +25.1, 0.0, 9.4, 0.10, segs=10)
add_cyl_z("frame_dark", -22.8, +25.1, 0.0, 9.4, 0.10, segs=10)

# Rooftop Photovoltaic Arrays (SAT_03: 2 rows on NW wing; SAT_06: 2 double-module rows on South block!)
def add_solar_row(x0, x1, y_row, z_base, n_panels, depth=1.65):
    pw = (x1 - x0) / n_panels
    for i in range(n_panels):
        cx = x0 + (i + 0.5) * pw
        add_box("pv_frame", cx, y_row, z_base + 0.34, pw - 0.04, depth + 0.04, 0.04, rot_x=math.radians(-18.0))
        add_box("pv_panel", cx, y_row, z_base + 0.36, pw - 0.10, depth - 0.04, 0.04, rot_x=math.radians(-18.0))
        add_box("pv_frame", cx, y_row - 0.45, z_base + 0.15, 0.05, 0.05, 0.30)
        add_box("pv_frame", cx, y_row + 0.45, z_base + 0.24, 0.05, 0.05, 0.45)

add_solar_row(-37.8, -16.2, -25.8, 10.82, 18)
add_solar_row(-37.8, -16.2, -21.8, 10.82, 18)
add_solar_row(-19.2, +14.5, +24.4, 13.25, 26, depth=2.65)
add_solar_row(-19.2, +14.5, +28.2, 13.25, 26, depth=2.65)


# ---------------------------------------------------------------------------
# 5. WALKABLE INTERIORS: FLOORS, STAIRCASES, CORRIDORS & FURNISHED ROOMS!
# ---------------------------------------------------------------------------
# Floor heights:
#   Z_GF = 1.16 m (Ground / Raised Main Floor — entered directly from front steps & side doors!)
#   Z_F1 = 5.56 m (First Floor — reached via Grand Atrium Twin Staircase + 2 South Wing stairs!)
#   Z_CEIL = 9.98 m (First-floor ceiling slab under roof)

Z_GF = 1.16
Z_F1 = 5.56
Z_CEIL = 9.98

# --- Ground Floor Slabs (continuous across entire C-building + Exedra + South Block!) ---
add_box_mm("floor_terrazzo", -39.0, -29.6, 0.95, +39.0, -17.8, Z_GF)
add_box_mm("floor_terrazzo", -13.1, -30.5, 0.95, +13.1, -29.6, Z_GF)
add_box_mm("floor_terrazzo", -39.0, -17.8, 0.95, -28.8, +33.8, Z_GF)
add_box_mm("floor_terrazzo", +28.8, -17.8, 0.95, +39.0, +33.8, Z_GF)
add_prism_xy("floor_terrazzo", ex_roof_poly, 0.95, Z_GF)

# --- First Floor Slabs (Z = 5.34..5.56m, leaving stairwell openings at X in [-11.8,-7.8] & [+7.8,+11.8] in Atrium,
#     and stairwell openings at Y in [+29.2, +33.5] at South ends of East & West wings!) ---
# Central Atrium First Floor landing & gallery around twin stairs:
add_box_mm("floor_terrazzo", -7.8,  -30.5, 5.34, +7.8,  -17.8, Z_F1)
add_box_mm("floor_terrazzo", -13.1, -23.0, 5.34, -7.8,  -17.8, Z_F1)
add_box_mm("floor_terrazzo", +7.8,  -23.0, 5.34, +13.1, -17.8, Z_F1)
# North-West & North-East Wing First Floor slabs:
add_box_mm("floor_terrazzo", -39.0, -29.6, 5.34, -13.1, -17.8, Z_F1)
add_box_mm("floor_terrazzo", +13.1, -29.6, 5.34, +39.0, -17.8, Z_F1)
# West & East Wing First Floor slabs (stopping at Y=+29.2 for South stairwell openings, with landing Y=+31.8..+33.8):
add_box_mm("floor_terrazzo", -39.0, -17.8, 5.34, -28.8, +29.2, Z_F1)
add_box_mm("floor_terrazzo", +28.8, -17.8, 5.34, +39.0, +29.2, Z_F1)
# Semicircular Exedra First-Floor Aula Magna slab:
add_prism_xy("floor_terrazzo", ex_roof_poly, 5.34, Z_F1)
# South-End First-Floor landing slabs (stairs arrive at Y=+29.2, floor must exist!)
add_box_mm("floor_terrazzo", -39.0, +29.2, 5.34, -28.8, +33.8, Z_F1)
add_box_mm("floor_terrazzo", +28.8, +29.2, 5.34, +39.0, +33.8, Z_F1)

# --- Interior Ceilings (Z = 9.98..10.18m on wings, Z = 13.20..13.40m in Central Aula Magna) ---
add_box_mm("interior_wall", -39.0, -29.6, Z_CEIL, -13.4, -17.8, Z_CEIL + 0.18)
add_box_mm("interior_wall", +13.4, -29.6, Z_CEIL, +39.0, -17.8, Z_CEIL + 0.18)
add_box_mm("interior_wall", -39.0, -17.8, Z_CEIL, -28.8, +33.8, Z_CEIL + 0.18)
add_box_mm("interior_wall", +28.8, -17.8, Z_CEIL, +39.0, +33.8, Z_CEIL + 0.18)


def add_doorway_wall(p0, p1, z0, z1, door_positions=(), door_w=1.25, door_h=2.30, thick=0.18, open_doors=True):
    """Build an interior partition wall from p0 to p1 with real walkable open doorways & wood doors!"""
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy)
    if L <= 0.05:
        return
    tx, ty = dx / L, dy / L
    nx, ny = dy / L, -dx / L
    rot_z = math.atan2(ty, tx)

    doors = sorted(door_positions)
    cur = 0.0
    for du in doors:
        u_a = max(cur, du - 0.5 * door_w)
        u_b = min(L, du + 0.5 * door_w)
        if u_a > cur + 0.02:
            uc = 0.5 * (cur + u_a)
            add_box("interior_wall", p0[0] + uc * tx, p0[1] + uc * ty, 0.5 * (z0 + z1), u_a - cur, thick, z1 - z0, rot_z=rot_z)
        uc_d = 0.5 * (u_a + u_b)
        ox, oy = p0[0] + uc_d * tx, p0[1] + uc_d * ty
        # Glazed transom window above door + lintel above transom (authentic Italian Liceo doorway!)
        trans_h = min(0.52, max(0.0, (z1 - (z0 + door_h)) - 0.35))
        if trans_h > 0.15:
            add_box("wood_warm",  ox, oy, z0 + door_h + trans_h + 0.025, door_w + 0.14, thick + 0.045, 0.06, rot_z=rot_z)
            add_box("glass_clear",ox, oy, z0 + door_h + 0.5 * trans_h + 0.02, door_w - 0.04, 0.02, trans_h - 0.04, rot_z=rot_z)
            z_lintel_bot = z0 + door_h + trans_h + 0.05
        else:
            z_lintel_bot = z0 + door_h
        add_box("interior_wall", ox, oy, 0.5 * (z_lintel_bot + z1), u_b - u_a, thick, z1 - z_lintel_bot, rot_z=rot_z)
        # Wood door frame jambs & head + classroom number plaque beside door!
        for sgn in (-1.0, +1.0):
            add_box("wood_warm", ox + sgn * 0.5 * door_w * tx, oy + sgn * 0.5 * door_w * ty, z0 + 0.5 * (door_h + trans_h), 0.07, thick + 0.04, door_h + trans_h, rot_z=rot_z)
        add_box("wood_warm", ox, oy, z0 + door_h + 0.035, door_w + 0.14, thick + 0.04, 0.07, rot_z=rot_z)
        # Brass/blue classroom sign plate beside doorway on both faces
        for f_sgn in (-1.0, +1.0):
            add_box("desk_blue", ox + (0.5 * door_w + 0.24) * tx + f_sgn * (0.5 * thick + 0.015) * nx,
                    oy + (0.5 * door_w + 0.24) * ty + f_sgn * (0.5 * thick + 0.015) * ny, z0 + 1.68, 0.22, 0.02, 0.12, rot_z=rot_z)
        # Open wooden door leaf with brass handle, swung 82 deg INTO THE ROOM
        # (X-oriented walls swing -82deg, Y-oriented walls +82deg, so the leaf
        # never blocks the corridor!)
        if open_doors:
            leaf_w = door_w - 0.10
            hx = ox - 0.45 * door_w * tx
            hy = oy - 0.45 * door_w * ty
            if abs(dx) > abs(dy):
                ang = rot_z - math.radians(82.0)
            else:
                ang = rot_z + math.radians(82.0)
            lx = hx + 0.5 * leaf_w * math.cos(ang)
            ly = hy + 0.5 * leaf_w * math.sin(ang)
            # GAME=1: anta piatta + maniglia -> dinamica (telaio/statici restano)
            with _dyn_cap("dleaf", (hx, hy, z0), ang, rot_z,
                          {"leaf_w": leaf_w, "door_h": door_h, "thick": 0.045}):
                add_box("wood_warm", lx, ly, z0 + 0.5 * (door_h - 0.04), leaf_w, 0.045, door_h - 0.04, rot_z=ang)
                add_box("frame_gold", hx + 0.85 * leaf_w * math.cos(ang), hy + 0.85 * leaf_w * math.sin(ang), z0 + 1.02, 0.04, 0.12, 0.04, rot_z=ang)
        cur = u_b
    if L > cur + 0.02:
        uc = 0.5 * (cur + L)
        add_box("interior_wall", p0[0] + uc * tx, p0[1] + uc * ty, 0.5 * (z0 + z1), L - cur, thick, z1 - z0, rot_z=rot_z)

    # Skirting dark marble baseboard + washable pearl wainscot band along non-door segments!
    # (Baseboard sits ON the floor: centre z0+0.06 with height 0.12 -> bottom at z0)
    cur = 0.0
    for du in list(doors) + [L + door_w]:
        u_a = min(L, max(cur, du - 0.5 * door_w - 0.06))
        if u_a > cur + 0.12:
            uc = 0.5 * (cur + u_a)
            seg_w = u_a - cur
            for f_sgn in (-1.0, +1.0):
                wx = p0[0] + uc * tx + f_sgn * (0.5 * thick + 0.008) * nx
                wy = p0[1] + uc * ty + f_sgn * (0.5 * thick + 0.008) * ny
                add_box("skirting_dark", wx, wy, z0 + 0.06, seg_w, 0.016, 0.12, rot_z=rot_z)
                add_box("wainscot_pearl", wx, wy, z0 + 0.72, seg_w, 0.012, 1.20, rot_z=rot_z)
                add_box("wood_warm", wx, wy, z0 + 1.33, seg_w, 0.022, 0.03, rot_z=rot_z)
        cur = du + 0.5 * door_w + 0.06


def add_stair_flight(x0, y0, z0, x1, y1, z1, width=1.65, n_steps=18):
    """Walkable staircase flight from (x0,y0,z0) to (x1,y1,z1) with solid stringers & handrail!"""
    _game_ramp(x0, y0, x1, y1, z0, z1, width)
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    dz = z1 - z0
    tx, ty = dx / L, dy / L
    nx, ny = dy / L, -dx / L
    rot_z = math.atan2(ty, tx)
    step_l = L / n_steps
    step_h = dz / n_steps
    # Solid stepped mass under treads (no floating steps!) + sloped stringer beams
    for i in range(n_steps):
        uc = (i + 0.5) * step_l
        z_top_i = z0 + (i + 1) * step_h
        add_box("trani_stone", x0 + uc * tx, y0 + uc * ty, 0.5 * (z0 + z_top_i),
                step_l + 0.03, width, z_top_i - z0, rot_z=rot_z)
    slope_len = math.hypot(L, dz)
    slope_ang = math.atan2(dz, L)
    mx, my, mz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
    # Stringers run along the slope, offset to both sides, tucked under the treads
    # (Stairs in this model are axis-aligned: Y-stairs rotate about X, X-stairs about Y)
    if abs(dy) >= abs(dx):
        for sgn in (-0.5 * width + 0.08, +0.5 * width - 0.08):
            add_box("trani_joint", mx + sgn * nx, my, mz - 0.18,
                    width * 0.18, slope_len, 0.28, rot_x=slope_ang)
    else:
        for sgn in (-0.5 * width + 0.08, +0.5 * width - 0.08):
            add_box("trani_joint", mx, my + sgn * ny, mz - 0.18,
                    slope_len, width * 0.18, 0.28, rot_y=-slope_ang)
    # Safety balustrade on both sides (posts sit on the tread surface)
    for sgn in (-0.5 * width + 0.04, +0.5 * width - 0.04):
        p_a = (x0 + sgn * nx, y0 + sgn * ny, z0 + 0.92)
        p_b = (x1 + sgn * nx, y1 + sgn * ny, z1 + 0.92)
        add_rod("frame_gold", p_a, p_b, radius=0.028)
        for pi in (0.05, 0.5, 0.95):
            px_p = x0 + pi * dx + sgn * nx
            py_p = y0 + pi * dy + sgn * ny
            pz_p = z0 + pi * dz
            add_box("fence_black", px_p, py_p, pz_p + 0.46, 0.04, 0.04, 0.92)


# --- Real school furniture, built part by part ---------------------------------
def add_school_chair(x, y, z, rot=0.0, seat_mat="wood_warm", frame_mat="fence_black"):
    """Classroom chair: 4 tapered tube legs, seat frame + seat, two uprights and
    a slatted backrest. Every part is separate geometry, nothing floats."""
    c, sn = math.cos(rot), math.sin(rot)

    def R(px, py):
        return (x + px * c - py * sn, y + px * sn + py * c)

    for lx, ly in ((-0.17, -0.15), (0.17, -0.15), (-0.17, 0.15), (0.17, 0.15)):
        px, py = R(lx, ly)
        add_lathe(frame_mat, px, py, z, [
            (0.017, 0.00), (0.015, 0.20), (0.013, 0.38), (0.014, 0.40), (0.014, 0.41),
        ], segs=8)
    # seat frame rails + seat board with rounded front edge
    for ry in (-0.15, 0.15):
        px, py = R(0.0, ry)
        add_box(frame_mat, px, py, z + 0.405, 0.36, 0.022, 0.030, rot_z=rot)
    for rx in (-0.17, 0.17):
        px, py = R(rx, 0.0)
        add_box(frame_mat, px, py, z + 0.405, 0.022, 0.32, 0.030, rot_z=rot)
    px, py = R(0.0, 0.0)
    add_box(seat_mat, px, py, z + 0.432, 0.385, 0.365, 0.022, rot_z=rot)
    # backrest: two uprights, three slats, top rail
    for bx in (-0.155, 0.155):
        px, py = R(bx, 0.165)
        add_box(frame_mat, px, py, z + 0.615, 0.020, 0.020, 0.415, rot_z=rot)
    for sz in (0.545, 0.625, 0.705):
        px, py = R(0.0, 0.170)
        add_box(seat_mat, px, py, z + sz, 0.325, 0.018, 0.062, rot_z=rot)
    px, py = R(0.0, 0.170)
    add_box(seat_mat, px, py, z + 0.775, 0.345, 0.022, 0.040, rot_z=rot)


def add_student_desk(x, y, z, rot=0.0, w=1.15, d=0.55):
    """Two-seat classroom desk: moulded top, edge banding, four legs, modesty
    panel, open book shelf and a drawer front with a real handle."""
    c, sn = math.cos(rot), math.sin(rot)

    def R(px, py):
        return (x + px * c - py * sn, y + px * sn + py * c)

    px, py = R(0.0, 0.0)
    add_box("wood_warm", px, py, z + 0.735, w, d, 0.035, rot_z=rot)
    # edge banding (4 moulded strips)
    for dy in (-d * 0.5 + 0.008, d * 0.5 - 0.008):
        tx, ty = R(0.0, dy)
        add_box("wood_warm", tx, ty, z + 0.712, w, 0.016, 0.020, rot_z=rot)
    for dx in (-w * 0.5 + 0.008, w * 0.5 - 0.008):
        tx, ty = R(dx, 0.0)
        add_box("wood_warm", tx, ty, z + 0.712, 0.016, d, 0.020, rot_z=rot)
    # legs (square steel section, tapered visually by the chamfer pass)
    for lx in (-w * 0.5 + 0.07, w * 0.5 - 0.07):
        for ly in (-d * 0.5 + 0.06, d * 0.5 - 0.06):
            tx, ty = R(lx, ly)
            add_box("fence_black", tx, ty, z + 0.36, 0.032, 0.032, 0.70, rot_z=rot)
    # rails + modesty panel + book rack
    for ly in (-d * 0.5 + 0.06, d * 0.5 - 0.06):
        tx, ty = R(0.0, ly)
        add_box("fence_black", tx, ty, z + 0.30, w - 0.10, 0.026, 0.026, rot_z=rot)
    tx, ty = R(0.0, -d * 0.5 + 0.06)
    add_box("wood_warm", tx, ty, z + 0.52, w - 0.12, 0.014, 0.30, rot_z=rot)
    tx, ty = R(0.0, d * 0.5 - 0.09)
    add_box("wood_warm", tx, ty, z + 0.20, w - 0.16, 0.30, 0.020, rot_z=rot)
    # drawer front + handle
    tx, ty = R(0.0, d * 0.5 - 0.075)
    add_box("wood_warm", tx, ty, z + 0.60, w - 0.30, 0.020, 0.14, rot_z=rot)
    add_box("pv_frame", tx, ty - 0.018, z + 0.60, 0.16, 0.012, 0.016, rot_z=rot)


# GAME=1: sedie e banchi diventano oggetti liberi (template + istanze);
# con GAME=0 questi wrapper non vengono nemmeno definiti.
if GAME:
    _orig_add_school_chair = add_school_chair

    def add_school_chair(x, y, z, rot=0.0, seat_mat="wood_warm", frame_mat="fence_black"):
        with _dyn_cap("chair", (x, y, z), rot, rot,
                      {"seat_mat": seat_mat, "frame_mat": frame_mat}):
            _orig_add_school_chair(x, y, z, rot=rot, seat_mat=seat_mat,
                                   frame_mat=frame_mat)

    _orig_add_student_desk = add_student_desk

    def add_student_desk(x, y, z, rot=0.0, w=1.15, d=0.55):
        with _dyn_cap("desk", (x, y, z), rot, rot, {"w": w, "d": d}):
            _orig_add_student_desk(x, y, z, rot=rot, w=w, d=d)


def add_radiator(x, y, z, length=1.20, rot=0.0, n_fins=26):
    """Cast-iron/tubular radiator: individual fins, top grille, wall brackets,
    inlet/outlet pipes and thermostatic valve."""
    c, sn = math.cos(rot), math.sin(rot)

    def R(px, py):
        return (x + px * c - py * sn, y + px * sn + py * c)

    step = length / n_fins
    for f in range(n_fins):
        fx = -0.5 * length + (f + 0.5) * step
        px, py = R(fx, 0.0)
        add_box("sign_white", px, py, z + 0.30, step * 0.52, 0.105, 0.56, rot_z=rot)
    px, py = R(0.0, 0.0)
    add_box("sign_white", px, py, z + 0.585, length, 0.135, 0.030, rot_z=rot)
    add_box("sign_white", px, py, z + 0.020, length, 0.135, 0.030, rot_z=rot)
    for bx in (-0.42 * length, 0.42 * length):
        px, py = R(bx, 0.075)
        add_box("fence_black", px, py, z + 0.34, 0.05, 0.06, 0.10, rot_z=rot)
    for ex in (-0.5 * length - 0.03, 0.5 * length + 0.03):
        px, py = R(ex, 0.0)
        add_lathe("pv_frame", px, py, z + 0.02, [
            (0.018, 0.00), (0.018, 0.24), (0.026, 0.28), (0.026, 0.34), (0.014, 0.36),
        ], segs=8)
    px, py = R(-0.5 * length - 0.03, 0.06)
    add_lathe("pv_frame", px, py, z + 0.30, [
        (0.028, 0.00), (0.028, 0.05), (0.020, 0.07), (0.020, 0.11), (0.030, 0.13),
    ], segs=8)


def add_bookshelf(x, y, z, w=1.10, h=2.05, d=0.34, rot=0.0, n_shelves=5, seed=0):
    """Bookcase with frame, back panel, shelves and rows of individual books."""
    rng = random.Random(seed * 977 + 13)
    c, sn = math.cos(rot), math.sin(rot)

    def R(px, py):
        return (x + px * c - py * sn, y + px * sn + py * c)

    px, py = R(0.0, 0.0)
    add_box("wood_warm", px, py, z + h * 0.5, w, d, h)
    px, py = R(0.0, d * 0.5 - 0.012)
    add_box("wood_warm", px, py, z + h * 0.5, w - 0.06, 0.02, h - 0.06)
    book_mats = ("flag_red", "desk_blue", "plaque_yellow", "sign_white", "flag_green", "wood_portal")
    for s_i in range(n_shelves):
        zs = z + 0.06 + s_i * ((h - 0.12) / max(1, n_shelves - 1))
        px, py = R(0.0, 0.0)
        add_box("wood_warm", px, py, zs, w - 0.05, d - 0.03, 0.022)
        if s_i == n_shelves - 1:
            continue
        bx = -0.5 * (w - 0.12)
        while bx < 0.5 * (w - 0.16):
            bw = rng.uniform(0.022, 0.055)
            bh = rng.uniform(0.20, 0.30)
            px, py = R(bx + bw * 0.5, -0.02)
            add_box(book_mats[rng.randrange(len(book_mats))], px, py,
                    zs + 0.012 + bh * 0.5, bw, d - 0.10, bh, rot_z=rot)
            bx += bw + rng.uniform(0.002, 0.008)


def furnish_classroom(x0, y0, x1, y1, z_floor, orientation="N", is_lab=False):
    """Generic realistic classroom or computer lab furniture inside room bounds.
    All furniture sits on the floor; blackboards are flush to the wall; ceiling
    lights are fixed to the actual ceiling slab of the floor they belong to."""
    cx, cy = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
    rx, ry = abs(x1 - x0), abs(y1 - y0)
    # Ceiling LED panel lights fixed to the real ceiling (GF: 5.34m, F1: 9.98m)
    ceil_z = Z_CEIL if z_floor > 4.0 else (Z_F1 - 0.22)
    for lx in (cx - 0.22 * rx, cx + 0.22 * rx):
        for ly in (cy - 0.22 * ry, cy + 0.22 * ry):
            add_box("sign_white", lx, ly, ceil_z - 0.03, 1.15, 0.32, 0.04)

    # ---- v6: pavimento in graniglia, soffitto a lacunari, boiserie e porta a pannelli
    # Il piano primo (quello delle piante di esodo) riceve un livello di dettaglio
    # decisamente superiore: lacunari completi, graniglia fine, zoccolature fitte.
    _upper = z_floor > 4.0
    add_tiled_floor(x0 + 0.02, y0 + 0.02, x1 - 0.02, y1 - 0.02, z_floor,
                    tile=(0.36 if _upper else 0.45))
    # soffitto dell'aula: intonaco, travi passanti e cornice perimetrale
    for _tb in range(int(ry / 0.92) + 1):
        add_box("stucco_trim", cx, y0 + 0.12 + _tb * 0.92, ceil_z - 0.11, rx - 0.24, 0.16, 0.18)
    for _sl in (y0 + 0.10, y1 - 0.10):
        add_box("stucco_trim", cx, _sl, ceil_z - 0.06, rx - 0.20, 0.14, 0.10)
    for _sl in (x0 + 0.10, x1 - 0.10):
        add_box("stucco_trim", _sl, cy, ceil_z - 0.06, 0.14, ry - 0.20, 0.10)
    _bp = 0.62 if _upper else 1.05
    if rx >= ry:
        add_boiserie(x0 + 0.06, x1 - 0.06, y0 + 0.02, y0 + 0.02, z_floor, face="S", pitch=_bp)
        add_boiserie(x0 + 0.06, x1 - 0.06, y1 - 0.02, y1 - 0.02, z_floor, face="N", pitch=_bp)
    else:
        add_boiserie(x0 + 0.02, x0 + 0.02, y0 + 0.06, y1 - 0.06, z_floor, face="W", pitch=_bp)
        add_boiserie(x1 - 0.02, x1 - 0.02, y0 + 0.06, y1 - 0.06, z_floor, face="E", pitch=_bp)
    if _upper:
        # lacunari con rosoni + veletta perimetrale (solo piano primo)
        # NB: firma add_coffer_ceiling(x0, x1, y0, y1, z) — prima x/y erano invertiti e
        # il cassettonato usciva grande quanto tutto il cortile ("rete bianca" a z=9,9).
        add_coffer_ceiling(x0 + 0.12, x1 - 0.12, y0 + 0.12, y1 - 0.12, ceil_z - 0.08,
                           pitch=0.98)
        # armadietto portariviste, cartina geografica, proiettore, lavagna luminosa,
        # appendiabiti multiplo, cestino, orologio e campanella
        add_box("wood_warm", x0 + 0.55, cy + 2.60, z_floor + 1.05, 0.42, 1.60, 2.10)
        for _sh in range(4):
            add_box("skirting_dark", x0 + 0.78, cy + 2.60, z_floor + 0.42 + _sh * 0.50,
                    0.05, 1.52, 0.025)
        for _bk in range(11):
            add_box("plaque_yellow" if _bk % 3 else "cornice_red",
                    x0 + 0.78, cy + 1.92 + _bk * 0.13, z_floor + 0.60, 0.05, 0.09, 0.22)
        add_box("sign_white", 0.5 * (x0 + x1), y0 + 0.05, z_floor + 1.75, 2.60, 0.04, 1.70)
        add_box("frame_dark", 0.5 * (x0 + x1), y0 + 0.09, z_floor + 3.10, 2.70, 0.06, 0.06)
        add_box("frame_dark", cx + 1.10, ceil_z - 0.34, z_floor + 0.0, 0.34, 0.34, 0.16)
        add_cyl_z("frame_dark", cx + 1.10, ceil_z - 0.34, z_floor + 0.16, z_floor + 0.30, 0.05, segs=8)
        add_box("sign_white", cx + 1.10, ceil_z - 0.34, z_floor + 0.32, 0.60, 0.44, 0.30)
        for _hk in range(5):
            add_cyl_z("frame_gold", x1 - 0.14, cy - 1.0 + _hk * 0.30, z_floor + 1.60,
                      z_floor + 1.66, 0.014, segs=6)
        add_lathe("frame_dark", x1 - 0.30, cy + 1.30, z_floor + 2.05,
                  [(0.14, 0.0), (0.16, 0.02), (0.10, 0.05), (0.04, 0.07)], segs=14)
        add_cyl_z("sign_white", x1 - 0.30, cy + 1.30, z_floor + 2.05, z_floor + 2.12, 0.13, segs=14)
    if orientation == "W":
        add_panelled_door(x1 - 0.09, cy + 1.60, z_floor, rot=math.radians(90.0),
                          open_angle=math.radians(102.0), glass=True)
    elif orientation == "E":
        add_panelled_door(x0 + 0.09, cy + 1.60, z_floor, rot=math.radians(90.0),
                          open_angle=math.radians(-102.0), glass=True)
    elif orientation == "N":
        add_panelled_door(cx + 1.90, y0 + 0.09, z_floor, rot=0.0,
                          open_angle=math.radians(102.0), glass=True)
    else:
        add_panelled_door(cx + 1.90, y1 - 0.09, z_floor, rot=0.0,
                          open_angle=math.radians(-102.0), glass=True)
    # cattedra con sedia, globo su piedistallo, armadio A/V con ante, cestino, appendiabiti
    add_school_chair(cx - 0.55, cy + 0.10, z_floor, rot=math.radians(0.0))
    add_lathe("trani_joint", x1 - 0.62, cy + 2.10, z_floor + 0.90,
              [(0.030, 0.00), (0.045, 0.02), (0.095, 0.13), (0.140, 0.28),
               (0.132, 0.40), (0.090, 0.50), (0.035, 0.55)], segs=16)
    add_box("wood_warm", x1 - 0.62, cy + 2.10, z_floor + 0.48, 0.09, 0.09, 0.86)
    add_lathe("fence_black", x1 - 0.62, cy + 2.10, z_floor,
              [(0.20, 0.00), (0.22, 0.02), (0.09, 0.05), (0.035, 0.07)], segs=14)
    add_box("wood_warm", x1 - 0.40, y1 - 1.55, z_floor + 0.92, 0.52, 1.05, 1.36)
    for _dh in range(2):
        add_box("fence_black", x1 - 0.13, y1 - 1.90 + _dh * 0.66, z_floor + 0.92,
                0.020, 0.58, 0.56, rot_z=math.radians(90.0))
        add_box("frame_dark", x1 - 0.11, y1 - 1.62 + _dh * 0.66, z_floor + 0.92,
                0.020, 0.09, 0.020, rot_z=math.radians(90.0))
    add_cyl_z("skirting_dark", x0 + 2.40, y1 - 0.52, z_floor, z_floor + 0.40, 0.17, segs=12)
    add_cyl_z("fence_black", x0 + 2.40, y1 - 0.52, z_floor + 0.40, z_floor + 0.42, 0.18, segs=12)
    for _ch in range(4):
        add_cyl_z("frame_dark", x1 - 0.10, cy - 1.30 + _ch * 0.28, z_floor + 1.58,
                  z_floor + 1.64, 0.011, segs=6)

    if is_lab:
        # Round blue computer tables (honoring verified photo CAS-0062!)
        add_cyl_z("pv_frame",  cx, cy, z_floor, z_floor + 0.72, 0.35, segs=14)
        add_cyl_z("desk_blue", cx, cy, z_floor + 0.72, z_floor + 0.77, 1.85, segs=22)
        for k in range(8):
            ang = 2.0 * math.pi * k / 8.0
            # Laptop + blue chair around table (chairs on pedestal bases, no floating!)
            lx, ly = cx + 1.25 * math.cos(ang), cy + 1.25 * math.sin(ang)
            add_box("fence_black", lx, ly, z_floor + 0.79, 0.36, 0.26, 0.02, rot_z=ang)
            add_box("fence_black", lx + 0.11 * math.cos(ang), ly + 0.11 * math.sin(ang), z_floor + 0.92, 0.02, 0.36, 0.24, rot_z=ang)
            # full workstation: LCD panel + stand + keyboard + mouse + tower under the top
            mx = cx + 1.25 * math.cos(ang) - 0.16 * math.cos(ang)
            my = cy + 1.25 * math.sin(ang) - 0.16 * math.sin(ang)
            add_box("fence_black", mx, my, z_floor + 0.98, 0.03, 0.44, 0.30, rot_z=ang)
            add_box("desk_blue", mx, my, z_floor + 0.98, 0.012, 0.40, 0.26, rot_z=ang)
            add_box("fence_black", mx, my, z_floor + 0.86, 0.03, 0.10, 0.10, rot_z=ang)
            add_box("fence_black", lx, ly, z_floor + 0.815, 0.15, 0.42, 0.015, rot_z=ang)
            add_box("fence_black", lx - 0.14 * math.cos(ang), ly - 0.14 * math.sin(ang), z_floor + 0.815,
                    0.055, 0.09, 0.022, rot_z=ang)
            add_box("fence_black", cx + 0.55 * math.cos(ang), cy + 0.55 * math.sin(ang), z_floor + 0.30,
                    0.20, 0.45, 0.42, rot_z=ang)
            chx, chy = cx + 2.25 * math.cos(ang), cy + 2.25 * math.sin(ang)
            add_cyl_z("desk_blue", chx, chy, z_floor, z_floor + 0.42, 0.20, segs=10)
            add_box("desk_blue", chx, chy, z_floor + 0.44, 0.44, 0.44, 0.05, rot_z=ang)
            add_box("desk_blue", chx + 0.20 * math.cos(ang), chy + 0.20 * math.sin(ang), z_floor + 0.68, 0.05, 0.44, 0.44, rot_z=ang)
        # Wall cabinet + bookshelf flush to the back wall
        add_box("wood_warm", cx, y1 - 0.28, z_floor + 1.05, 2.60, 0.45, 2.10)
        add_box("desk_blue",  cx, y1 - 0.28, z_floor + 1.55, 2.40, 0.03, 0.90)
        return

    # Standard Classroom: Slate blackboard + Teacher desk + 3x4 grid of student desks & chairs
    if orientation in ("N", "S"):
        # Blackboard FLUSH to the West wall (x0 is inset 0.40m from the wall face)
        add_box("wood_warm",   x0 - 0.36, cy, z_floor + 1.65, 0.05, 2.85, 1.25)
        add_box("board_slate", x0 - 0.33, cy, z_floor + 1.65, 0.04, 2.72, 1.12)
        # Chalk tray + wall clock + educational posters flush to the same wall
        add_box("wood_warm",   x0 - 0.33, cy, z_floor + 1.02, 0.06, 2.72, 0.04)
        add_cyl_z("fence_black", x0 - 0.30, cy - 1.85, z_floor + 2.55, z_floor + 2.60, 0.16, segs=12)
        for pz_off, pmat in [(-2.35, "flag_green"), (-1.55, "plaque_yellow"), (1.55, "desk_blue"), (2.35, "flag_red")]:
            add_box(pmat, x0 - 0.35, cy + pz_off, z_floor + 1.70, 0.03, 0.55, 0.75)
        # Teacher desk on a solid pedestal + bookcase against the East wall
        add_box("wood_warm",   x0 + 1.35, cy + 0.9, z_floor + 0.74, 0.75, 1.45, 0.05)
        add_box("fence_black", x0 + 1.35, cy + 0.9, z_floor + 0.37, 0.68, 1.35, 0.70)
        add_box("wood_warm",   x1 - 0.28, cy, z_floor + 1.05, 0.45, 2.60, 2.10)
        add_box("desk_blue",   x1 - 0.28, cy, z_floor + 1.55, 0.03, 2.40, 0.90)
        # Student desks facing the blackboard (-X), each with its own chair
        for r in range(3):
            dx = x0 + 2.85 + r * 1.55
            if dx > x1 - 0.8:
                break
            for c in range(3):
                dy = y0 + 1.45 + c * ((ry - 2.9) / 2.0)
                add_student_desk(dx, dy, z_floor, rot=math.radians(90.0))
                add_school_chair(dx + 0.52, dy, z_floor, rot=math.radians(270.0))
        # Wall fittings: bookcase, radiator under the window, bin, coat rail, projector
        add_bookshelf(x1 - 0.34, cy - 0.9, z_floor, rot=math.radians(90.0), seed=int(abs(x1) * 7 + 3))
        add_radiator(x1 - 0.20, cy + 1.35, z_floor, length=1.15, rot=math.radians(90.0))
        add_lathe("fence_black", x0 + 0.55, y1 - 0.55, z_floor, [
            (0.14, 0.00), (0.15, 0.02), (0.16, 0.34), (0.15, 0.36), (0.155, 0.37),
        ], segs=12)
        px, py = cx, y0 + 0.45
        add_box("fence_black", px, py, z_floor + 1.15, 0.06, 0.12, 0.06)
        add_box("sign_white", px, py, z_floor + 1.02, 0.02, 0.06, 0.20)
    else:
        # Wing rooms along East/West streets: blackboard FLUSH to the South wall
        add_box("wood_warm",   cx, y0 - 0.36, z_floor + 1.65, 2.85, 0.05, 1.25)
        add_box("board_slate", cx, y0 - 0.33, z_floor + 1.65, 2.72, 0.04, 1.12)
        add_box("wood_warm",   cx, y0 - 0.33, z_floor + 1.02, 2.72, 0.06, 0.04)
        add_cyl_z("fence_black", cx - 1.85, y0 - 0.30, z_floor + 2.55, z_floor + 2.60, 0.16, segs=12)
        for px_off, pmat in [(-2.35, "flag_green"), (-1.55, "plaque_yellow"), (1.55, "desk_blue"), (2.35, "flag_red")]:
            add_box(pmat, cx + px_off, y0 - 0.35, z_floor + 1.70, 0.55, 0.03, 0.75)
        add_box("wood_warm",   cx - 0.9, y0 + 1.35, z_floor + 0.74, 1.45, 0.75, 0.05)
        add_box("fence_black", cx - 0.9, y0 + 1.35, z_floor + 0.37, 1.35, 0.68, 0.70)
        add_box("wood_warm",   cx, y1 - 0.28, z_floor + 1.05, 2.60, 0.45, 2.10)
        add_box("desk_blue",   cx, y1 - 0.28, z_floor + 1.55, 2.40, 0.03, 0.90)
        for r in range(4):
            dy = y0 + 2.85 + r * 1.65
            if dy > y1 - 0.8:
                break
            for c in range(3):
                dx = x0 + 1.35 + c * ((rx - 2.7) / 2.0)
                add_student_desk(dx, dy, z_floor, rot=0.0)
                add_school_chair(dx, dy + 0.52, z_floor, rot=math.radians(180.0))
        add_bookshelf(cx + 0.9, y1 - 0.34, z_floor, rot=0.0, seed=int(abs(y1) * 11 + 5))
        add_radiator(cx - 1.35, y1 - 0.20, z_floor, length=1.15, rot=0.0)
        add_lathe("fence_black", x1 - 0.55, y0 + 0.55, z_floor, [
            (0.14, 0.00), (0.15, 0.02), (0.16, 0.34), (0.15, 0.36), (0.155, 0.37),
        ], segs=12)
        px, py = cx + 2.0, y0 + 0.45
        add_box("fence_black", px, py, z_floor + 1.15, 0.06, 0.12, 0.06)
        add_box("sign_white", px, py, z_floor + 1.02, 0.02, 0.06, 0.20)


# GAME=1: ogni aula arredata registra il rettangolo di pavimento calpestabile
if GAME:
    _orig_furnish_classroom = furnish_classroom

    def furnish_classroom(x0, y0, x1, y1, z_floor, orientation="N", is_lab=False):
        _game_room(x0, y0, x1, y1, z_floor)
        return _orig_furnish_classroom(x0, y0, x1, y1, z_floor,
                                       orientation=orientation, is_lab=is_lab)


# --- Build Grand Atrium, Twin Monumental Staircases & Walkable C-Ring Corridors on BOTH Floors! ---
# Grand Atrium Columns, Marble Floor Runner, Trophy Cabinet, Wall Clock & Reception Booth on Ground Floor (Z = 1.16m)
for ax in (-5.6, +5.6):
    for ay in (-27.2, -23.0):
        add_box("trani_stone",   ax, ay, 0.5 * (Z_GF + Z_CEIL), 0.62, 0.62, Z_CEIL - Z_GF)
        add_box("skirting_dark", ax, ay, Z_GF + 0.08, 0.68, 0.68, 0.16)
# Decorative marble border inlay in Atrium floor leading from entrance to Exedra Auditorium
add_box_mm("skirting_dark", -2.20, -30.2, Z_GF, -2.02, -21.6, Z_GF + 0.008)
add_box_mm("skirting_dark", +2.02, -30.2, Z_GF, +2.20, -21.6, Z_GF + 0.008)
# Reception desk on right side + Wooden Trophy/Book Vitrine placed cleanly on West Atrium wall (X=-6.8, out of camera path!)
add_box("wood_warm",  +4.2, -28.8, Z_GF + 0.55, 2.2, 0.85, 1.10)
add_box("glass_clear",+4.2, -28.4, Z_GF + 1.45, 2.1, 0.04, 0.75)
add_box("wood_warm",  -6.8, -29.8, Z_GF + 1.10, 2.0, 0.42, 2.20)
add_box("glass_clear",-6.8, -29.56,Z_GF + 1.25, 1.8, 0.02, 1.65)
# Institutional Wall Clock & Green Exit Sign above Exedra ceremonial doorway (flush to wall face Y=-21.59)
add_cyl_z("fence_black", 0.0, -21.56, Z_GF + 3.45, Z_GF + 3.50, 0.24, segs=16)
add_box("flag_green", 0.0, -21.56, Z_GF + 3.05, 0.38, 0.04, 0.16)
# Atrium potted plants + waiting benches (all standing on the floor!)
for plant_x in (-5.6, +5.6):
    add_box("court_red", plant_x, -25.1, Z_GF + 0.25, 0.60, 0.60, 0.50)
    add_box("hedge_green", plant_x, -25.1, Z_GF + 0.65, 0.68, 0.68, 0.35)
for bench_ax in (-4.2, +4.2):
    add_box("wood_portal", bench_ax, -24.6, Z_GF + 0.45, 1.85, 0.55, 0.08)
    add_box("wood_portal", bench_ax, -24.35, Z_GF + 0.72, 1.85, 0.08, 0.45)
    for lx in (-0.75, +0.75):
        add_box("fence_black", bench_ax + lx, -24.55, Z_GF + 0.24, 0.08, 0.50, 0.48)

# First-Floor Gallery Safety Balustrades around Atrium Stairwell Openings
# (on BOTH edges of each stair flight: inner X=+-8.70 and outer X=+-10.90)
for sgn in (-1.0, +1.0):
    for bx_bal in (sgn * 8.70, sgn * 10.90):
        add_rod("frame_gold", (bx_bal, -29.6, Z_F1 + 0.95), (bx_bal, -23.0, Z_F1 + 0.95), radius=0.028)
        for by_p in (-29.4, -27.2, -25.0, -23.1):
            add_box("fence_black", bx_bal, by_p, Z_F1 + 0.48, 0.04, 0.04, 0.95)

# Twin Monumental Staircases in Atrium (X = -9.8 and X = +9.8, rising from Y=-29.2 Z=1.16m to Y=-23.0 Z=5.56m!)
add_stair_flight(-9.8, -29.2, Z_GF, -9.8, -23.0, Z_F1, width=2.10, n_steps=22)
add_stair_flight(+9.8, -29.2, Z_GF, +9.8, -23.0, Z_F1, width=2.10, n_steps=22)

# Secondary South-End Staircases in West Wing (X=-33.8) and East Wing (X=+33.8)
add_stair_flight(-33.8, +24.2, Z_GF, -33.8, +29.2, Z_F1, width=1.80, n_steps=20)
add_stair_flight(+33.8, +24.2, Z_GF, +33.8, +29.2, Z_F1, width=1.80, n_steps=20)

# --- Semicircular Exedra Auditorium (Ground Floor) & Aula Magna (First Floor) ---
for z_fl in (Z_GF, Z_F1):
    # Partition separating Atrium/Gallery from Exedra Hall with wide open ceremonial double doorway!
    # (No leaf: the ceremonial opening stays fully clear for the camera and for circulation)
    add_doorway_wall((-6.0, -21.5), (+6.0, -21.5), z_fl, z_fl + 4.18, door_positions=[6.0], door_w=2.60, door_h=2.85, open_doors=False)
    # Semicircular wooden stage in Exedra apse (sits on the floor) + curved rows of seats on bases!
    st_poly = [(EX_CX + 4.8 * math.cos(math.pi * i / 20), EX_CY + 1.2 + 4.2 * math.sin(math.pi * i / 20)) for i in range(21)]
    add_prism_xy("floor_parquet", st_poly, z_fl, z_fl + 0.36)
    # Lectern/podium on a solid pedestal (no floating!) + stage side curtains
    add_box("wood_warm", 0.0, -14.2, z_fl + 0.55, 1.85, 0.65, 1.10)
    add_box("wood_warm", 0.0, -14.2, z_fl + 1.12, 1.95, 0.75, 0.05)
    for cur_x in (-4.4, +4.4):
        add_box("cornice_red", cur_x, -13.2, z_fl + 1.60, 0.55, 0.35, 3.20)
    # Seat rows INSIDE the Exedra semicircle (Y >= -17.4), each seat on a solid base
    for row_i in range(4):
        ry_s = -16.9 + row_i * 1.05
        for sx_s in (-3.6, -2.4, -1.2, +1.2, +2.4, +3.6):
            add_box("cornice_red", sx_s, ry_s, z_fl + 0.23, 0.52, 0.48, 0.46)
            add_box("cornice_red", sx_s, ry_s, z_fl + 0.48, 0.52, 0.48, 0.08)
            add_box("cornice_red", sx_s, ry_s - 0.22, z_fl + 0.72, 0.52, 0.08, 0.48)

# --- Walkable C-Ring Corridors & ~26 Surrounding Classrooms / Labs on BOTH Ground & First Floor ---
for fl_idx, z_fl in enumerate((Z_GF, Z_F1)):
    z_top_w = Z_F1 - 0.22 if fl_idx == 0 else Z_CEIL
    # --- v6 INTERIORS: soffitti a cassettoni, plafoniere a sospensione, boiserie,
    #     pavimenti in graniglia su tutte le maniche di corridoio
    for _cx0, _cx1 in ((-31.20, -16.50), (+16.50, +31.20)):
        add_coffer_ceiling(_cx0, _cx1, -20.30, -18.25, z_top_w, pitch=1.05)
        add_tiled_floor(_cx0, -20.30, _cx1, -18.25, z_fl, tile=0.55)
    for _sg in (-1.0, +1.0):
        _xa = min(_sg * 29.05, _sg * 31.35)
        _xb = max(_sg * 29.05, _sg * 31.35)
        add_coffer_ceiling(_xa, _xb, -17.60, +28.60, z_top_w, pitch=1.05)
        add_tiled_floor(_xa, -17.60, _xb, +28.60, z_fl, tile=0.55)
        add_boiserie(_sg * 31.34, _sg * 31.34, -17.60, +28.60, z_fl,
                     face=("W" if _sg < 0 else "E"), pitch=0.95)
        for _ly in range(-16, 29, 3):
            add_pendant_lamp(_sg * 30.20, float(_ly), z_top_w - 0.02, drop=0.80)
    add_coffer_ceiling(-11.20, +11.20, +21.05, +26.95, z_top_w, pitch=1.05)
    add_tiled_floor(-11.20, +21.05, +11.20, +26.95, z_fl, tile=0.55)
    for _lx2 in (-9.0, -4.5, 0.0, 4.5, 9.0):
        add_pendant_lamp(_lx2, +24.00, z_top_w - 0.02, drop=0.80)

    # Corridor ceiling lights + floor border runners + radiators, noticeboards, lockers & fire extinguishers!
    for lx in (-16.0, -22.0, -28.0, +16.0, +22.0, +28.0):
        add_box("sign_white", lx, -19.2, z_top_w - 0.04, 1.10, 0.28, 0.04)
    for ly in range(-14, 30, 6):
        add_box("sign_white", -30.2, float(ly), z_top_w - 0.04, 0.28, 1.10, 0.04)
        add_box("sign_white", +30.2, float(ly), z_top_w - 0.04, 0.28, 1.10, 0.04)
    # Terrazzo corridor border strips + courtyard-wall skirting & radiators under corridor windows!
    for sgn in (-1.0, +1.0):
        add_box_mm("skirting_dark", sgn * 31.35, -17.8, z_fl, sgn * 31.47, +29.0, z_fl + 0.006)
        add_box_mm("skirting_dark", sgn * 28.98, -17.8, z_fl, sgn * 29.10, +29.0, z_fl + 0.006)
        add_box_mm("skirting_dark", sgn * 28.82, -17.4, z_fl, sgn * 28.86, +33.5, z_fl + 0.12)
        # White finned wall radiators below courtyard windows (on feet, no floating!)
        # + Cork Noticeboards flush to the corridor wall & Red Fire Extinguishers on brackets
        for ry_rad in (-13.0, -4.4, +4.2, +12.8, +21.4):
            add_box("sign_white", sgn * 28.92, ry_rad, z_fl + 0.42, 0.12, 1.25, 0.68)
            for fx_off in (-0.45, +0.45):
                add_box("fence_black", sgn * 28.92, ry_rad + fx_off, z_fl + 0.05, 0.10, 0.06, 0.10)
            add_box("fence_black", sgn * 28.92, ry_rad, z_fl + 0.80, 0.10, 1.10, 0.05)
        for nb_y in (-10.8, -1.0, +9.0, +19.0):
            add_box("wood_warm",  sgn * 31.54, nb_y - 1.5, z_fl + 1.58, 0.04, 1.35, 0.88)
            add_box("sign_white", sgn * 31.51, nb_y - 1.7, z_fl + 1.62, 0.05, 0.36, 0.48)
            add_box("plaque_yellow", sgn * 31.51, nb_y - 1.2, z_fl + 1.55, 0.05, 0.34, 0.42)
        for fe_y in (-18.2, +1.5, +21.5):
            # Extinguisher on a wall bracket (no floating!) + red sign + green exit sign above it
            add_box("fence_black", sgn * 31.52, fe_y, z_fl + 0.92, 0.10, 0.06, 0.06)
            add_cyl_z("flag_red", sgn * 31.48, fe_y, z_fl + 0.85, z_fl + 1.38, 0.085, segs=10)
            add_box("flag_red",   sgn * 31.54, fe_y, z_fl + 1.58, 0.02, 0.22, 0.22)
            add_box("flag_green", sgn * 31.52, fe_y, z_fl + 1.92, 0.04, 0.36, 0.16)
        # Student lockers along the corridor wall, BETWEEN doorways (standing on the floor!)
        for lock_y in (-10.8, -1.0, +9.0, +19.0):
            add_box("desk_blue", sgn * 31.35, lock_y, z_fl + 0.90, 0.50, 2.20, 1.80)
            add_box("fence_black", sgn * 31.35, lock_y, z_fl + 0.90, 0.52, 0.06, 1.80)
            for lock_div in (-0.55, 0.0, +0.55):
                add_box("fence_black", sgn * 31.35, lock_y + lock_div, z_fl + 0.90, 0.53, 0.04, 1.80)

    # 1. North-West Wing: 2 large rooms (X: -39.0..-26.2 and -26.2..-13.4, Y: -29.6..-20.65)
    add_doorway_wall((-31.65, -20.65), (-13.4, -20.65), z_fl, z_top_w, door_positions=[4.5, 13.5])
    add_doorway_wall((-26.2, -29.6),   (-26.2, -20.65), z_fl, z_top_w)
    add_doorway_wall((-39.0, -20.65),  (-31.65, -20.65), z_fl, z_top_w, door_positions=[3.6])
    furnish_classroom(-38.6, -29.2, -26.5, -21.0, z_fl, orientation="N", is_lab=(fl_idx == 1))
    furnish_classroom(-25.9, -29.2, -13.8, -21.0, z_fl, orientation="N")

    # 2. North-East Wing: 2 large rooms (X: +13.4..+26.2 and +26.2..+39.0, Y: -29.6..-20.65)
    add_doorway_wall((+13.4, -20.65), (+31.65, -20.65), z_fl, z_top_w, door_positions=[4.8, 13.8])
    add_doorway_wall((+26.2, -29.6),  (+26.2, -20.65),  z_fl, z_top_w)
    add_doorway_wall((+31.65, -20.65),(+39.0, -20.65),  z_fl, z_top_w, door_positions=[3.6])
    furnish_classroom(+13.8, -29.2, +25.9, -21.0, z_fl, orientation="N")
    furnish_classroom(+26.5, -29.2, +38.6, -21.0, z_fl, orientation="N", is_lab=(fl_idx == 0))

    # 3. West Wing (Via Alfredo Casardi): 5 rooms along X in [-39.0, -31.65], Y in [-20.65, +29.0]
    # Aule per ala come da PIANTA PIANO PRIMO (pianta di esodo):
    #   ala Casardi/Vitrani laterale ovest = Aule 12..19 -> 8 aule + W.C. a nord
    #   ala est = Aule 5..10 -> 6 aule + W.C. a sud
    w_room_ys = [-20.65 + i * 5.65625 for i in range(9)]          # 8 aule
    e_room_ys = [-16.40 + i * 7.56667 for i in range(7)]          # 6 aule
    w_room_ys[-1] = +24.60
    w_doors = [0.5 * (w_room_ys[i] + w_room_ys[i + 1]) - (-20.65) for i in range(len(w_room_ys) - 1)]
    e_doors = [0.5 * (e_room_ys[i] + e_room_ys[i + 1]) - (-16.40) for i in range(len(e_room_ys) - 1)]
    # Leave entrance lobby bay open at Ground Floor where Via Casardi ramp door enters (~Y=+14.8)!
    if fl_idx == 0:
        add_doorway_wall((-31.65, -20.65), (-31.65, +11.8), z_fl, z_top_w, door_positions=[5.0, 14.8, 24.8])
        add_doorway_wall((-31.65, +17.8),  (-31.65, +29.0), z_fl, z_top_w, door_positions=[5.6])
    else:
        add_doorway_wall((-31.65, -20.65), (-31.65, +29.0), z_fl, z_top_w, door_positions=w_doors)

    for i in range(len(w_room_ys) - 1):
        ya, yb = w_room_ys[i], w_room_ys[i + 1]
        if i > 0:
            add_doorway_wall((-39.0, ya), (-31.65, ya), z_fl, z_top_w)
        if not (fl_idx == 0 and i == 3):  # keep side-entrance vestibule clear!
            furnish_classroom(-38.6, ya + 0.4, -32.0, yb - 0.4, z_fl, orientation="W")
    # W.C. di testa dell'ala ovest (pianta: W.C. a nord, accanto all'Aula 19)
    add_wc_block(-38.4, +24.85, -32.2, +28.80, z_fl, n_cab=4, n_sink=3, n_ur=2)

    # 4. East Wing (Via Ruggiero Vitrani): 5 rooms along X in [+31.65, +39.0], Y in [-20.65, +29.0]
    if fl_idx == 0:
        add_doorway_wall((+31.65, -20.65), (+31.65, +18.0), z_fl, z_top_w, door_positions=[5.0, 14.8, 24.8, 34.0])
        add_doorway_wall((+31.65, +23.5),  (+31.65, +29.0), z_fl, z_top_w, door_positions=[2.8])
    else:
        add_doorway_wall((+31.65, -20.65), (+31.65, +29.0), z_fl, z_top_w, door_positions=w_doors)

    for i in range(len(e_room_ys) - 1):
        ya, yb = e_room_ys[i], e_room_ys[i + 1]
        if i > 0:
            add_doorway_wall((+31.65, ya), (+39.0, ya), z_fl, z_top_w)
        if not (fl_idx == 0 and i == 4):  # keep Via Vitrani entrance vestibule clear!
            furnish_classroom(+32.0, ya + 0.4, +38.6, yb - 0.4, z_fl, orientation="E")
    # W.C. di testa dell'ala est (pianta: W.C. a sud, accanto all'Aula 5)
    add_wc_block(+32.2, -20.45, +38.4, -16.60, z_fl, n_cab=4, n_sink=3, n_ur=2)

# --- Corpo sud: sede della S.M.S. "De Nittis" (altra scuola, come da pianta di esodo).
# Il cortile ("Atrio interno") resta libero fino alla facciata nord della De Nittis:
# la vecchia palestra che sporgeva al centro del cortile e' stata rimossa.
add_box_mm("floor_terrazzo", -22.1, +20.9, 0.95, +22.1, +32.8, Z_GF)
# Facciata nord della De Nittis sul cortile: zoccolo, finestre, cornice e ingresso
add_ashlar_run("trani_stone", (-22.05, +20.86, 1.16), (+22.05, +20.86, 1.16),
               (0.0, -1.0), STRING_PROFILE, block=0.62, gap=0.014)
for _nx in range(-19, 20, 4):
    build_detailed_window((float(_nx), +20.86), (1.0, 0.0), (0.0, -1.0), w=1.55,
                          z0=Z_F1 + 0.85, z1=Z_F1 + 3.05, wall_depth=0.40,
                          mullion_cols=2, frame_mat="frame_dark", persiana=1.0)
add_box_mm("stucco_trim", -22.15, +20.80, 10.30, +22.15, +21.05, 10.55)
add_box_mm("cornice_red", -22.25, +20.72, 10.55, +22.25, +21.10, 10.72)
# ingresso della De Nittis dal cortile con bussola e gradinata
add_box_mm("trani_stone", -2.10, +19.90, 0.95, +2.10, +20.86, 1.16)
# Fedelta'/gioco: i gradini di discesa al cortile erano promessi ("gradinata")
# ma non costruiti: completamento dei 4 gradini 0 -> 0.95 m (trascurabile in tri)
for _gk in range(4):
    _zy1 = 0.95 - _gk * 0.2375
    _gy1 = 19.90 - _gk * 0.28
    add_box_mm("trani_stone", -2.10, _gy1 - 0.28, _zy1 - 0.2375, +2.10, _gy1, _zy1)
_game_ramp(0.0, 18.78, 0.0, 20.86, 0.0, 1.16, 4.2)
add_panelled_door(0.0, +20.84, 1.16, rot=math.radians(-90.0), w=2.20, h=2.60,
                  open_angle=math.radians(90.0), glass=True)
# South Block Upper Walkable Floors (Z=5.10m & Z=8.95m) over main body Y in [+24.5, +32.8]
for zs_fl in (5.10, 8.95):
    add_box_mm("floor_terrazzo", -22.1, +24.5, zs_fl - 0.20, +22.1, +32.8, zs_fl)
    add_doorway_wall((-22.0, +27.2), (+22.0, +27.2), zs_fl, zs_fl + 3.65, door_positions=[5.5, 16.5, 27.5, 38.5])
    for rx_div in (-11.0, 0.0, +11.0):
        add_doorway_wall((rx_div, +27.2), (rx_div, +32.8), zs_fl, zs_fl + 3.65)
    # Furnish the 4 upper classrooms south of the corridor so no room is left empty!
    # (North strip Y 24.5..27.2 is only 2.7m deep: offices with simple desks)
    for bay_x0, bay_x1 in [(-21.7, -11.3), (-10.7, -0.3), (0.3, 10.7), (11.3, 21.7)]:
        furnish_classroom(bay_x0, +27.6, bay_x1, +32.4, zs_fl, orientation="W")
        # Small office in the shallow north strip: desk + chair + cabinet, all on the floor
        off_cx = 0.5 * (bay_x0 + bay_x1)
        add_box("wood_warm", off_cx, +26.2, zs_fl + 0.74, 1.60, 0.75, 0.05)
        add_box("fence_black", off_cx, +26.2, zs_fl + 0.37, 1.50, 0.65, 0.70)
        add_box("wood_warm", off_cx, +25.6, zs_fl + 0.22, 0.45, 0.45, 0.44)
        add_box("wood_warm", off_cx, +25.6, zs_fl + 0.46, 0.45, 0.45, 0.04)
        add_box("wood_warm", off_cx, +25.35, zs_fl + 0.70, 0.45, 0.04, 0.48)
        add_box("wood_warm", bay_x0 + 0.30, +25.8, zs_fl + 1.05, 0.45, 1.80, 2.10)


# ---------------------------------------------------------------------------
# 6. COURTYARD REGULATION BASKETBALL & VOLLEYBALL COURTS + URBAN SURROUNDINGS
# ---------------------------------------------------------------------------
# Everything from here on is SITE context (courts, trees, street furniture, cars,
# neighbouring blocks) and is deliberately excluded from the SCHOOL triangle budget.
CTX = True
if ISOLATED:
    # v8 "isolato": basamento di marciapiede continuo attorno alla scuola (niente strade)
    add_box_mm("paving_apron", -62.0, -56.0, -0.40, +62.0, +56.0, -0.030)
    # fascia esterna: il basamento non finisce di netto a 50 m ma prosegue in lontananza
    add_box_mm("ground_far", -240.0, -240.0, -0.45, +240.0, +240.0, -0.330)
    # (niente lastra unica di cordolo sopra il piazzale: coprirebbe la pavimentazione)
    # giunti di dilatazione del piazzale + una fila di chiusini e dissuasori
    for _gj in range(-56, 57, 8):
        add_box_mm("kerb_stone", float(_gj), -56.0, -0.036, float(_gj) + 0.05, +56.0, -0.022)
        add_box_mm("kerb_stone", -62.0, float(_gj), -0.036, +62.0, float(_gj) + 0.05, -0.022)
    for _bx0, _by0, _bx1, _by1 in ((-63.0, -57.0, -62.0, +57.0), (+62.0, -57.0, +63.0, +57.0),
                                   (-63.0, -57.0, +63.0, -56.0), (-63.0, +56.0, +63.0, +57.0)):
        add_box_mm("kerb_stone", _bx0, _by0, -0.34, _bx1, _by1, -0.06)
else:
    add_box_mm("asphalt",      -78.0, -70.0, -0.28, +78.0, +68.0, -0.08)
# Distant urban ground so that high/bird's-eye cameras never see the empty sky hemisphere
if not ISOLATED:
    add_box_mm("ground_far", -600.0, -600.0, -0.36, +600.0, +600.0, -0.29)
add_box_mm("paving_light", -47.5, -41.5, -0.079, +47.5, +38.8,  0.00)
add_box_mm("paving_light", -28.4, -17.4,  0.001, +28.4, +20.5,  0.03)

# Crosswalk zebra stripes at the 4 street intersections (verified in SAT_08/09/10 & OSM!)
for cw_x, cw_y, horiz in [(-43.0, -43.5, False), (+43.0, -43.5, False), (-49.5, -36.0, True), (+49.5, +41.5, True)]:
    for st in range(6):
        if horiz:
            add_box("court_line", cw_x, cw_y + (st - 2.5) * 0.95, -0.07, 3.6, 0.45, 0.015)
        else:
            add_box("court_line", cw_x + (st - 2.5) * 0.95, cw_y, -0.07, 0.45, 3.6, 0.015)

# --- Regulation FIP Basketball Court (West side, SAT_04!) ---
c1x, c1y = -13.2, +2.4
cw1, ch1 = 22.0, 12.2
add_box("court_red",   c1x, c1y, 0.04, cw1 + 3.0, ch1 + 2.8, 0.02)
add_box("court_green", c1x, c1y, 0.055, cw1, ch1, 0.02)

# Boundary, half-court, center circle, 3-second keys, free-throw circles & 3-point arcs!
for dy in (-0.5 * ch1, +0.5 * ch1):
    add_box("court_line", c1x, c1y + dy, 0.07, cw1, 0.09, 0.01)
for dx in (-0.5 * cw1, 0.0, +0.5 * cw1):
    add_box("court_line", c1x + dx, c1y, 0.07, 0.09, ch1, 0.01)
for i in range(28):
    a0, a1 = 2 * math.pi * i / 28, 2 * math.pi * (i + 1) / 28
    add_rod("court_line", (c1x + 1.8 * math.cos(a0), c1y + 1.8 * math.sin(a0), 0.07),
            (c1x + 1.8 * math.cos(a1), c1y + 1.8 * math.sin(a1), 0.07), radius=0.04)

for sgn in (-1.0, +1.0):
    bx_base = c1x + sgn * (0.5 * cw1)
    bx_ft = bx_base - sgn * 4.60
    # 3-second key lines
    for ky in (-1.80, +1.80):
        add_box("court_line", 0.5 * (bx_base + bx_ft), c1y + ky, 0.07, 4.60, 0.08, 0.01)
    add_box("court_line", bx_ft, c1y, 0.07, 0.08, 3.60, 0.01)
    # Free-throw semicircle
    for i in range(14):
        a0 = -0.5 * math.pi + math.pi * i / 14
        a1 = -0.5 * math.pi + math.pi * (i + 1) / 14
        add_rod("court_line",
                (bx_ft - sgn * 1.8 * math.cos(a0), c1y + 1.8 * math.sin(a0), 0.07),
                (bx_ft - sgn * 1.8 * math.cos(a1), c1y + 1.8 * math.sin(a1), 0.07), radius=0.035)
    # 3-point arc (radius 5.25m scaled cleanly within court width)
    hoop_x = bx_base - sgn * 1.20
    for i in range(20):
        a0 = -0.44 * math.pi + 0.88 * math.pi * i / 20
        a1 = -0.44 * math.pi + 0.88 * math.pi * (i + 1) / 20
        add_rod("court_line",
                (hoop_x - sgn * 5.1 * math.cos(a0), c1y + 5.1 * math.sin(a0), 0.07),
                (hoop_x - sgn * 5.1 * math.cos(a1), c1y + 5.1 * math.sin(a1), 0.07), radius=0.035)

    # REALISTIC GOOSENECK BASKETBALL HOOP ASSEMBLY (verified from shadow in SAT_04!)
    pole_x = bx_base + sgn * 0.85
    board_x = bx_base - sgn * 0.95
    rim_x = board_x - sgn * 0.32
    # Heavy square steel base & upright post + inclined overhang arm + diagonal struts
    add_box("fence_black", pole_x, c1y, 0.12, 0.38, 0.38, 0.16)
    add_rod("fence_black", (pole_x, c1y, 0.15), (pole_x, c1y, 3.25), radius=0.085, segs=12)
    add_rod("fence_black", (pole_x, c1y, 3.18), (board_x + sgn * 0.06, c1y, 3.35), radius=0.075, segs=12)
    for sy_s in (-0.42, +0.42):
        add_rod("fence_black", (pole_x, c1y, 2.55), (board_x + sgn * 0.06, c1y + sy_s, 3.15), radius=0.028)
        add_rod("fence_black", (pole_x, c1y, 3.22), (board_x + sgn * 0.06, c1y + sy_s, 3.65), radius=0.025)
    # Regulation Backboard (1.80m x 1.05m) with metal frame, white/tempered panel, blue FIP bottom padding & red shooter's square!
    add_box("pv_frame",    board_x + sgn * 0.02, c1y, 3.38, 0.05, 1.84, 1.09)
    add_box("sign_white",  board_x,              c1y, 3.38, 0.04, 1.76, 1.01)
    add_box("desk_blue",   board_x,              c1y, 2.83, 0.09, 1.84, 0.06)
    add_cyl_z("desk_blue", pole_x,               c1y, 0.16, 1.95, 0.115, segs=12)
    # Red outer border & inner shooter's square (0.59m x 0.45m above rim!)
    for ry_b in (-0.86, +0.86):
        add_box("flag_red", board_x - sgn * 0.022, c1y + ry_b, 3.38, 0.01, 0.04, 1.00)
    for rz_b in (2.90, 3.86):
        add_box("flag_red", board_x - sgn * 0.022, c1y, rz_b, 0.01, 1.76, 0.04)
    for ry_sq in (-0.29, +0.29):
        add_box("flag_red", board_x - sgn * 0.024, c1y + ry_sq, 3.30, 0.01, 0.035, 0.45)
    for rz_sq in (3.08, 3.52):
        add_box("flag_red", board_x - sgn * 0.024, c1y, rz_sq, 0.01, 0.61, 0.035)
    # Orange Mounting Bracket + 45cm Circular Rim at Z=3.05m + Tapered 12-Cord White Net!
    add_box("hoop_orange", board_x - sgn * 0.07, c1y, 3.03, 0.12, 0.16, 0.08)
    n_rim = 20
    for ri in range(n_rim):
        a0, a1 = 2 * math.pi * ri / n_rim, 2 * math.pi * (ri + 1) / n_rim
        p_r0 = (rim_x + 0.225 * math.cos(a0), c1y + 0.225 * math.sin(a0), 3.05)
        p_r1 = (rim_x + 0.225 * math.cos(a1), c1y + 0.225 * math.sin(a1), 3.05)
        add_rod("hoop_orange", p_r0, p_r1, radius=0.014, segs=6)
        if ri % 2 == 0:
            p_nb = (rim_x + 0.13 * math.cos(a0 + 0.25), c1y + 0.13 * math.sin(a0 + 0.25), 2.62)
            add_rod("sign_white", p_r0, p_nb, radius=0.006, segs=5)
            add_rod("sign_white", p_r1, p_nb, radius=0.006, segs=5)

# --- Regulation Volleyball Court (East side, North-South, SAT_04!) ---
c2x, c2y = +17.6, +1.5
add_box("court_red",   c2x, c2y, 0.04, 14.8, 22.8, 0.02)
add_box("court_green", c2x, c2y, 0.055, 11.4, 19.6, 0.02)
for dx in (-5.7, +5.7):
    add_box("court_line", c2x + dx, c2y, 0.07, 0.08, 19.6, 0.01)
for dy in (-9.8, -3.0, 0.0, +3.0, +9.8):
    add_box("court_line", c2x, c2y + dy, 0.07, 11.4, 0.08, 0.01)
for dx in (-6.15, +6.15):
    add_rod("fence_black", (c2x + dx, c2y, 0.05), (c2x + dx, c2y, 2.48), radius=0.055, segs=10)
# Detailed mesh net with top/bottom white tape
add_box("sign_white", c2x, c2y, 2.43, 12.2, 0.03, 0.07)
add_box("sign_white", c2x, c2y, 1.45, 12.2, 0.025, 0.04)
for vx_i in range(25):
    vx = c2x - 6.0 + vx_i * 0.50
    add_rod("fence_black", (vx, c2y, 1.45), (vx, c2y, 2.43), radius=0.005, segs=4)
for vz in (1.65, 1.85, 2.05, 2.25):
    add_rod("fence_black", (c2x - 6.0, c2y, vz), (c2x + 6.0, c2y, vz), radius=0.005, segs=4)


# ---------------------------------------------------------------------------
# 7. SURROUNDING MEDITERRANEAN TREES, PALM, PLANTERS, FENCES & STREETLAMPS
# ---------------------------------------------------------------------------
def add_umbrella_pine(x, y, height=10.8, crown_r=4.2, lean_x=0.4, lean_y=-0.3):
    """Aleppo / stone pine as seen along Via d'Aragona & Via Vitrani.

    Tall clean trunk with bark relief, a real branching structure and a light,
    irregular crown built from many small clumps of three different greens —
    never a single solid "lollipop" sphere.
    """
    rng = random.Random(int(abs(x) * 731 + abs(y) * 397 + height * 17))
    # --- Root flare + slightly curved, tapering trunk ---
    for k in range(5):
        a = 2.0 * math.pi * k / 5.0 + rng.uniform(-0.3, 0.3)
        add_rod("tree_bark",
                (x + 0.16 * math.cos(a), y + 0.16 * math.sin(a), 0.02),
                (x + 0.42 * math.cos(a), y + 0.42 * math.sin(a), 0.55),
                radius=0.09, segs=6)
    trunk_pts = []
    n_seg = 6
    for s_i in range(n_seg + 1):
        t = s_i / n_seg
        bend = 0.55 * math.sin(t * math.pi) * rng.uniform(0.6, 1.2)
        trunk_pts.append((
            x + lean_x * t + 0.16 * bend,
            y + lean_y * t + 0.10 * bend,
            0.10 + t * height * 0.62,
        ))
    for s_i in range(n_seg):
        r0 = 0.27 - 0.15 * (s_i / n_seg)
        add_rod("tree_bark", trunk_pts[s_i], trunk_pts[s_i + 1], radius=max(0.10, r0), segs=12)

    crown_base = trunk_pts[-1]
    crown_z = height * 0.855

    # --- Primary boughs radiating from the top of the trunk ---
    bough_ends = []
    n_bough = 9
    for b_i in range(n_bough):
        a = 2.0 * math.pi * b_i / n_bough + rng.uniform(-0.25, 0.25)
        reach = crown_r * rng.uniform(0.34, 0.66)
        rise = rng.uniform(0.55, 1.0) * (crown_z - crown_base[2]) * 0.8
        end = (crown_base[0] + reach * math.cos(a),
               crown_base[1] + reach * math.sin(a),
               crown_base[2] + rise)
        add_rod("tree_bark", crown_base, end, radius=0.085, segs=7)
        bough_ends.append(end)
        # secondary twigs
        for t_i in range(2):
            a2 = a + rng.uniform(-0.8, 0.8)
            r2 = rng.uniform(0.9, 1.6)
            tw = (end[0] + r2 * math.cos(a2) * 0.6, end[1] + r2 * math.sin(a2) * 0.6, end[2] + rng.uniform(-0.2, 0.4))
            add_rod("tree_bark", end, tw, radius=0.045, segs=5)
            bough_ends.append(tw)

    # --- Light, airy crown: many small clumps in a flat umbrella layer ---
    foliage_mats = ("pine_foliage", "pine_foliage_b", "pine_foliage_c")
    _tint = rng.randrange(3)
    # v8: 250 ciuffi piccoli (16-38 cm) invece di 115 "palloni": la chioma legge come
    # un fogliame vero, con orlo irregolare e ciuffi che pendono sotto il piano.
    # nucleo della chioma: qualche massa grande e scura che chiude i vuoti tra i ciuffi
    for _k in range(5):
        _a = 2.0 * math.pi * _k / 5.0 + rng.uniform(-0.4, 0.4)
        _rr = crown_r * rng.uniform(0.10, 0.42)
        add_icosphere("pine_foliage_c",
                      crown_base[0] + _rr * math.cos(_a),
                      crown_base[1] + _rr * math.sin(_a),
                      crown_z - 0.30 + rng.uniform(-0.20, 0.25),
                      crown_r * rng.uniform(0.52, 0.78),
                      crown_r * rng.uniform(0.52, 0.78),
                      crown_r * rng.uniform(0.20, 0.30),
                      subdivisions=2,
                      rot=Matrix.Rotation(rng.uniform(0.0, 6.28), 4, "Z"))
    n_clump = 320
    for c_i in range(n_clump):
        src = bough_ends[c_i % len(bough_ends)]
        off_r = rng.uniform(0.0, crown_r * 0.66)
        off_a = rng.uniform(0.0, 2.0 * math.pi)
        cx = src[0] + off_r * math.cos(off_a)
        cy = src[1] + off_r * math.sin(off_a)
        # nessun ciuffo deve staccarsi dalla chioma (niente "foglie volanti" nel cielo)
        _dx, _dy = cx - crown_base[0], cy - crown_base[1]
        _dd = math.hypot(_dx, _dy)
        _lim = crown_r * 0.92
        if _dd > _lim:
            cx = crown_base[0] + _dx / _dd * _lim
            cy = crown_base[1] + _dy / _dd * _lim
        # lastra sottile di fogliame, cupolata al centro e calante all'orlo
        t_r = off_r / max(0.1, crown_r)
        dome = 0.40 * (1.0 - t_r ** 2)
        droop = -0.55 * max(0.0, t_r - 0.55) ** 1.4
        # tre strati: manto superiore fitto, fascia mediana, ventre scuro sotto
        layer = c_i % 5
        if layer >= 3:      # manto superiore
            zoff, cr, sub, mi = 0.26 + rng.uniform(-0.10, 0.14), rng.uniform(0.13, 0.24), 1, 1
        elif layer == 2:    # ventre ombroso
            zoff, cr, sub, mi = -0.62 + rng.uniform(-0.18, 0.10), rng.uniform(0.12, 0.22), 1, 2
        else:               # fascia mediana piu' morbida
            zoff, cr, sub, mi = rng.uniform(-0.10, 0.12), rng.uniform(0.17, 0.30), 2, 0
        cz = crown_z + dome + droop + zoff
        _rz = rng.uniform(0.0, 2.0 * math.pi)
        _tilt = rng.uniform(-0.45, 0.45)
        _rot = (Matrix.Rotation(_rz, 4, "Z") @ Matrix.Rotation(_tilt, 4, "X"))
        # FIX "pini a piastre": scale più equilibrate sui tre assi per ciuffi
        # di fogliame volume invece di dischi appiattiti; subdivisioni +1 per
        # una forma più organica e meno "piastra".
        sx = cr * rng.uniform(0.85, 1.45)
        sy = cr * rng.uniform(0.85, 1.45)
        sz = cr * rng.uniform(0.70, 1.15)
        add_icosphere(foliage_mats[(mi + _tint) % 3], cx, cy, cz,
                      sx, sy, sz,
                      subdivisions=sub + 1, rot=_rot)


def add_palm_tree(x, y, height=9.4):
    """Phoenix / Washingtonia palm of the Via Vitrani garden, with real ringed
    trunk, crown boot and arcing pinnate fronds (no floating green arrows)."""
    rng = random.Random(int(abs(x) * 613 + abs(y) * 271 + height * 23))
    # Ringed trunk: stacked slightly tapering drums, overlapped so no gaps appear
    n_drum = 22
    step = (height - 1.0) / n_drum
    for s in range(n_drum):
        z0 = 0.08 + s * step
        t = s / n_drum
        px = x + 0.10 * math.sin(t * 2.2)
        py = y + 0.06 * math.cos(t * 1.7)
        add_cyl_z("tree_bark", px, py, z0, z0 + step * 1.12,
                  0.26 - 0.075 * t, segs=12)
    top_z = height - 0.30
    crown = (x + 0.10 * math.sin(2.2), y + 0.06 * math.cos(1.7), top_z)

    # Crown boot (dead frond bases) just under the live crown
    for k in range(9):
        a = 2.0 * math.pi * k / 9.0
        add_rod("tree_bark",
                (crown[0] + 0.16 * math.cos(a), crown[1] + 0.16 * math.sin(a), crown[2] - 0.55),
                (crown[0] + 0.30 * math.cos(a), crown[1] + 0.30 * math.sin(a), crown[2] - 0.30),
                radius=0.07, segs=5)

    # Arcing pinnate fronds
    n_frond = 16
    for f in range(n_frond):
        a = 2.0 * math.pi * f / n_frond + rng.uniform(-0.12, 0.12)
        tilt = rng.uniform(0.15, 0.95)          # 0 = horizontal, 1 = steeply up at first
        L = rng.uniform(2.1, 3.0)
        n_step = 6
        prev = (crown[0], crown[1], crown[2])
        for s_i in range(n_step):
            t0 = s_i / n_step
            t1 = (s_i + 1) / n_step
            r0 = L * t0
            r1 = L * t1
            z0 = crown[2] + 0.55 * math.sin((1.0 - t0 * 0.75) * tilt * math.pi * 0.5) - 0.85 * t0 ** 2
            z1 = crown[2] + 0.55 * math.sin((1.0 - t1 * 0.75) * tilt * math.pi * 0.5) - 0.85 * t1 ** 2
            p1 = (crown[0] + r0 * math.cos(a), crown[1] + r0 * math.sin(a), z0)
            p2 = (crown[0] + r1 * math.cos(a), crown[1] + r1 * math.sin(a), z1)
            add_rod("palm_frond", p1, p2, radius=0.055 - 0.007 * s_i, segs=5)
            # Leaflets fanning off both sides of the rachis
            if s_i >= 1:
                for side in (-1.0, +1.0):
                    la = a + side * (0.95 + 0.15 * rng.uniform(-1, 1))
                    llen = (0.60 - 0.07 * s_i) * (1.0 + 0.15 * rng.uniform(-1, 1))
                    mid = (0.5 * (p1[0] + p2[0]), 0.5 * (p1[1] + p2[1]), 0.5 * (p1[2] + p2[2]) - 0.06)
                    end = (mid[0] + llen * math.cos(la), mid[1] + llen * math.sin(la), mid[2] - 0.16 - 0.05 * s_i)
                    add_rod("palm_frond", mid, end, radius=0.030 - 0.003 * s_i, segs=4)
            prev = p2


def add_streetlamp(x, y, rot_z=0.0):
    add_cyl_z("fence_black", x, y, 0.0, 6.8, 0.07, segs=8)
    dx, dy = math.cos(rot_z), math.sin(rot_z)
    add_rod("fence_black", (x, y, 6.75), (x + 1.35 * dx, y + 1.35 * dy, 7.15), radius=0.045, segs=6)
    add_box("pv_frame", x + 1.45 * dx, y + 1.45 * dy, 7.14, 0.52, 0.24, 0.10, rot_z=rot_z)


# Front Piazzale Planters, Clipped Hedges, Benches & High Umbrella Pines (leaving central Pronaos clear!)
planters_north = [
    (-39.0, -39.2, -27.5, -33.0),
    (-24.8, -39.2, -14.2, -33.2),
    (+14.2, -39.2, +25.5, -33.2),
    (+28.0, -39.2, +39.0, -33.0),
]
for x0, y0, x1, y1 in planters_north:
    add_box_mm("trani_stone", x0, y0, 0.0, x1, y1, 0.24)
    add_box_mm("hedge_green", x0 + 0.22, y0 + 0.22, 0.24, x1 - 0.22, y1 - 0.22, 0.32)
    hw = 0.52
    add_box_mm("hedge_green", x0 + 0.2, y0 + 0.2, 0.24, x1 - 0.2, y0 + 0.2 + hw, 0.78)
    add_box_mm("hedge_green", x0 + 0.2, y1 - 0.2 - hw, 0.24, x1 - 0.2, y1 - 0.2, 0.78)
    add_box_mm("hedge_green", x0 + 0.2, y0 + 0.22 + hw, 0.24, x0 + 0.2 + hw, y1 - 0.22 - hw, 0.78)
    add_box_mm("hedge_green", x1 - 0.2 - hw, y0 + 0.22 + hw, 0.24, x1 - 0.2, y1 - 0.22 - hw, 0.78)

# Umbrella pines in outer planters & along Via Alfredo Casardi (SAT_03 & SAT_07!)
for px, py, ph, pr in [
    # v6.2: chiome ridotte e arretrate di ~1,5 m: prima penetravano nei prospetti
    (-34.0, -37.8, 11.4, 3.6), (-19.5, -37.8, 11.0, 3.3),
    (+19.8, -37.8, 11.2, 3.4), (+33.8, -37.8, 11.5, 3.6),
    (-44.8, -20.0, 10.6, 3.4), (-44.8,  +1.5, 10.8, 3.5), (-44.8, +26.5, 10.5, 3.3),
    (+44.2,  +6.0, 10.4, 3.2),
    # Extra garden pines along Via Ruggiero Vitrani (Street View board 2!)
    (+44.2, -12.0, 10.8, 3.4), (+44.2, +18.0, 11.0, 3.5), (+44.2, +30.0, 10.6, 3.3),
    # Street trees along Via Liberta (Street View board 3!)
    (-30.0, +39.5, 10.2, 3.6), (-12.0, +39.5, 10.6, 3.8), (+8.0, +39.5, 10.4, 3.7), (+30.0, +39.5, 10.2, 3.6),
    # Corner trees on Via d'Aragona (Street View board 1!)
    (-45.4, -37.6, 11.0, 3.4), (+45.4, -37.6, 11.0, 3.4),
]:
    add_umbrella_pine(px, py, height=ph, crown_r=pr)
# v8: viale alberato perimetrale sull'isolato (marciapiede + aiuole + alberi)
_RING_X, _RING_Y = 57.5, 51.5
_perim = []
for _t in range(-48, 49, 12):
    _perim.append((-_RING_X, float(_t)))
    _perim.append((+_RING_X, float(_t)))
for _t in range(-44, 45, 12):
    if abs(_t) < 4:
        continue
    _perim.append((float(_t), -_RING_Y))
    _perim.append((float(_t), +_RING_Y))
for _i, (_qx, _qy) in enumerate(_perim):
    _th = 9.6 + (_i % 5) * 0.34
    add_box_mm("grass_dry", _qx - 1.6, _qy - 1.6, -0.030, _qx + 1.6, _qy + 1.6, 0.05)
    add_box_mm("kerb_stone", _qx - 1.8, _qy - 1.8, -0.030, _qx + 1.8, _qy + 1.8, 0.02)
    add_umbrella_pine(_qx, _qy, height=_th, crown_r=3.3 + (_i % 3) * 0.25)

# Extra palms in the Vitrani garden (Street View board 2!)
add_palm_tree(+42.4, +12.0, height=8.8)
add_palm_tree(+42.4, -2.0, height=9.2)

# Characteristic NE Palm Tree + Institutional Blue Noticeboard at Via d'Aragona / Via Vitrani corner (crop_D!)
add_palm_tree(+42.4, -22.5, height=9.6)
add_box("fence_black", +45.4, -29.0, 0.95, 0.08, 0.08, 1.90)
add_box("fence_black", +45.4, -27.2, 0.95, 0.08, 0.08, 1.90)
add_box("desk_blue",   +45.45,-28.1, 1.45, 0.08, 1.95, 1.25)
add_box("sign_white",  +45.49,-28.1, 1.40, 0.04, 1.75, 0.95)

# Front Benches (on legs, no floating!)
for bx in (-12.5, +12.5):
    add_box("wood_portal", bx, -35.8, 0.45, 1.85, 0.55, 0.08)
    add_box("wood_portal", bx, -35.55, 0.72, 1.85, 0.08, 0.45)
    for lx in (-0.75, +0.75):
        add_box("fence_black", bx + lx, -35.75, 0.24, 0.08, 0.50, 0.48)
# Courtyard benches along the North wing wall (Street View / SAT_04!)
for bx_c in (-20.0, -10.0, +10.0, +20.0):
    add_box("wood_portal", bx_c, -18.6, 0.45, 1.85, 0.55, 0.08)
    add_box("wood_portal", bx_c, -18.35, 0.72, 1.85, 0.08, 0.45)
    for lx in (-0.75, +0.75):
        add_box("fence_black", bx_c + lx, -18.55, 0.24, 0.08, 0.50, 0.48)

# West Side Planters along Via Alfredo Casardi
for y0, y1 in [(-27.0, -12.0), (-9.0, +10.0), (+22.5, +33.0)]:
    add_box_mm("trani_stone", -45.2, y0, 0.0, -41.2, y1, 0.22)
    add_box_mm("hedge_green", -44.9, y0 + 0.25, 0.22, -41.5, y1 - 0.25, 0.72)

# East Side Garden Wall & Black Iron Fence along Via Ruggiero Vitrani
add_box_mm("hedge_green", +39.8, -28.5, 0.0, +45.2, +33.5, 0.12)
add_box_mm("trani_stone", +45.3, -29.5, 0.0, +45.75, +34.5, 0.65)
add_box("fence_black", +45.52, +2.5, 1.95, 0.06, 64.0, 0.06)
add_box("fence_black", +45.52, +2.5, 0.75, 0.06, 64.0, 0.05)
for fy_i in range(128):
    add_box("fence_black", +45.52, -29.2 + fy_i * 0.50, 1.35, 0.035, 0.035, 1.35)

# South Side Rustic Wall + Teal-Green Double-Post Security Fence WITH ANGLED OUTWARD SPIKES (crop_B!)
add_box_mm("rustic_base", -22.8, +35.6, 0.0, +22.8, +36.05, 1.15)
add_box("fence_teal", 0.0, +35.82, 2.75, 45.6, 0.06, 0.06)
add_box("fence_teal", 0.0, +35.82, 1.85, 45.6, 0.05, 0.05)
for fx_i in range(92):
    fx = -22.6 + fx_i * 0.495
    add_box("fence_teal", fx, +35.82, 1.98, 0.04, 0.04, 1.65)
    # Outward-bent security spike at 45 deg!
    add_rod("fence_teal", (fx, +35.82, 2.80), (fx, +36.18, 3.12), radius=0.018, segs=5)

# v8: UN SOLO cancello carrabile su Via Liberta, quello verde a ovest (civ. 45).
# Il secondo varco (cancello nero a est) non esiste: li' il recinto e' continuo.
for gx0, gx1, gmat in [(-28.4, -22.8, "fence_teal")]:
    gcx, gw = 0.5 * (gx0 + gx1), gx1 - gx0
    add_box(gmat, gcx, +34.2, 2.35, gw, 0.07, 0.07)
    add_box(gmat, gcx, +34.2, 0.42, gw, 0.07, 0.68)
    for k in range(18):
        add_box(gmat, gx0 + (k + 0.5) * (gw / 18), +34.2, 1.35, 0.038, 0.038, 2.05)

# Streetlamps around all 4 streets
for lx in (-38.0, -16.0, +16.0, +38.0):
    add_streetlamp(lx, -40.8, rot_z=math.radians(-90.0))
    add_streetlamp(lx, +38.2, rot_z=math.radians(+90.0))
for ly in (-22.0, +4.0, +28.0):
    add_streetlamp(-46.8, ly, rot_z=math.radians(180.0))
    add_streetlamp(+46.8, ly, rot_z=0.0)


# ---------------------------------------------------------------------------
# 8. DETAILED URBAN SURROUNDINGS ALL AROUND (Bike Lanes, Parking, Cars, Bins & Neighboring Blocks!)
# ---------------------------------------------------------------------------
if not ISOLATED:
    # Outer sidewalks across all 4 streets
    add_box_mm("paving_light", -78.0, -70.0, -0.08, +78.0, -54.5,  0.00)  # North outer sidewalk (Via d'Aragona)
    add_box_mm("paving_light", -78.0, +51.5, -0.08, +78.0, +68.0,  0.00)  # South outer sidewalk (Via Liberta)
    add_box_mm("paving_light", -78.0, -54.5, -0.08, -59.5, +51.5,  0.00)  # West outer sidewalk (Via Casardi)
    add_box_mm("paving_light", +58.5, -54.5, -0.08, +78.0, +51.5,  0.00)  # East outer sidewalk (Via Vitrani)

    # --- Kerb stones (cordoli) along every sidewalk edge: the missing 8 cm that made the
    #     street read as a flat grey runway ---
    for ky0, ky1 in [(-54.62, -54.44), (+51.44, +51.62)]:
        for kx in range(-78, 78, 1):
            add_box_mm("kerb_stone", float(kx), ky0, -0.30, float(kx + 0.94), ky1, 0.02)
    for kx0, kx1 in [(-59.68, -59.50), (+58.50, +58.68)]:
        for ky in range(-54, 51, 1):
            add_box_mm("kerb_stone", kx0, float(ky), -0.30, kx1, float(ky + 0.94), 0.02)
    # Kerb around the inner school frontage (piazzale edge on Via d'Aragona)
    for kx in range(-47, 47, 1):
        add_box_mm("kerb_stone", float(kx), -41.62, -0.30, float(kx + 0.94), -41.44, 0.02)

    # --- Manhole covers, gully gratings, asphalt repair patches & bollards ---
    for mx, my in [(-22.0, -47.5), (6.0, -46.0), (34.0, -48.0), (-14.0, +44.2), (18.0, +45.0),
                   (-52.0, -8.0), (-53.0, +22.0), (+51.0, -14.0), (+50.5, +26.0)]:
        add_cyl_z("manhole_iron", mx, my, -0.078, -0.068, 0.34, segs=18)
    for gx, gy, grot in [(-30.0, -54.30, 0.0), (-4.0, -54.30, 0.0), (24.0, -54.30, 0.0),
                         (44.0, -54.30, 0.0), (-10.0, +51.30, 0.0), (+26.0, +51.30, 0.0),
                         (-59.35, -6.0, 90.0), (+58.35, +14.0, 90.0)]:
        add_box("manhole_iron", gx, gy, -0.05, 0.62, 0.34, 0.05, rot_z=math.radians(grot))
        add_box("fence_black", gx, gy, -0.045, 0.54, 0.26, 0.03, rot_z=math.radians(grot))
    for p_i, (px_p, py_p, pw, ph, pr) in enumerate([
            (-18.0, -50.0, 7.0, 3.2, 4.0), (12.0, -52.5, 5.0, 2.4, -3.0),
            (-40.0, -6.0, 2.6, 6.0, 90.0), (52.0, +8.0, 2.6, 7.0, 90.0),
            (-6.0, +48.0, 6.0, 2.6, 8.0), (30.0, +47.0, 5.0, 2.6, -6.0)]):
        add_box("road_patch", px_p, py_p, -0.079, pw, ph, 0.004, rot_z=math.radians(pr))
    # Low bollards protecting the forecourt sidewalk (Via d'Aragona)
    for bx_b in range(-30, 31, 6):
        add_cyl_z("fence_black", float(bx_b), -41.95, -0.08, 0.72, 0.055, segs=10)
        add_cyl_z("trani_joint", float(bx_b), -41.95, 0.72, 0.80, 0.07, segs=10)
    # Bike racks (rastrelliere) beside the main entrance
    for rx in (-17.5, -15.2):
        add_rod("pv_frame", (rx, -40.0, 0.0), (rx, -40.0, 0.74), radius=0.028, segs=8)
        add_rod("pv_frame", (rx, -39.4, 0.0), (rx, -39.4, 0.74), radius=0.028, segs=8)
        add_rod("pv_frame", (rx, -40.0, 0.74), (rx, -39.4, 0.74), radius=0.028, segs=8)


    # Red Asphalt Cycle Lanes along Via Ruggiero Vitrani (crop_D!) & Via Alfredo Casardi
    add_box_mm("bike_lane_red", +47.5, -41.0, -0.078, +49.3, +38.5, -0.068)
    add_box_mm("court_line",    +49.35,-41.0, -0.075, +49.47,+38.5, -0.065)
    add_box_mm("bike_lane_red", -49.3, -41.0, -0.078, -47.5, +38.5, -0.068)
    add_box_mm("court_line",    -49.47,-41.0, -0.075, -49.35,+38.5, -0.065)

    # Dashed Center Road Markings on all 4 surrounding avenues
    for dx_m in range(-52, 54, 7):
        add_box("court_line", float(dx_m), -48.0, -0.072, 3.2, 0.14, 0.01)
        add_box("court_line", float(dx_m), +45.2, -0.072, 3.2, 0.14, 0.01)
    for dy_m in range(-36, 38, 7):
        add_box("court_line", -54.4, float(dy_m), -0.072, 0.14, 3.2, 0.01)
        add_box("court_line", +53.8, float(dy_m), -0.072, 0.14, 3.2, 0.01)


    def add_parked_car(x, y, rot_z=0.0, body_mat="car_silver"):
        """Street-parked hatchback/sedan (4.30 x 1.78 m) with round tyres, glazing,
        lights, mirrors and plates — no floating slabs, wheels touching the asphalt."""
        c, s = math.cos(rot_z), math.sin(rot_z)

        def P(px, py):
            return (x + px * c - py * s, y + px * s + py * c)

        def B(mat, px, py, pz, sx, sy, sz, extra_rot=0.0, rx=0.0):
            bx, by = P(px, py)
            add_box(mat, bx, by, pz, sx, sy, sz, rot_z=rot_z + extra_rot, rot_x=rx)

        # Lower body: one continuous volume from sill to shoulder line (no floating decks)
        B("car_dark", 0.00, 0.0, 0.28, 4.32, 1.80, 0.10)     # underbody shadow line
        B(body_mat, 0.00, 0.0, 0.58, 4.24, 1.78, 0.52)       # 0.32 .. 0.84 sills to shoulder
        B(body_mat, 0.00, 0.0, 0.90, 4.10, 1.74, 0.16)       # 0.82 .. 0.98 shoulder
        B(body_mat, 0.00, 0.0, 0.38, 4.10, 1.70, 0.14)       # rocker / sill trim

        # Greenhouse: glass volume + roof cap, joined to the shoulder (no gap, no open deck)
        B("car_glass", -0.08, 0.0, 1.21, 2.14, 1.62, 0.46)   # 0.98 .. 1.44
        B(body_mat, -0.08, 0.0, 1.46, 2.00, 1.58, 0.07)      # roof skin 1.42 .. 1.50
        B("car_glass", 1.04, 0.0, 1.14, 0.70, 1.50, 0.34, rx=math.radians(26.0))   # raked windscreen
        B("car_glass", -1.22, 0.0, 1.16, 0.64, 1.50, 0.32, rx=math.radians(-30.0)) # backlight
        # A/B/C pillars so the glazing reads as separate panes
        for px_p, pz_p in ((1.12, 1.20), (0.02, 1.22), (-1.26, 1.20)):
            B(body_mat, px_p, 0.0, pz_p, 0.09, 1.64, 0.46)
        B(body_mat, 0.90, 0.84, 1.21, 1.90, 0.05, 0.44)      # side belt line
        B(body_mat, 0.90, -0.84, 1.21, 1.90, 0.05, 0.44)
        # Bonnet and tailgate panel gaps only (thin, flush)
        B(body_mat, 1.62, 0.0, 0.985, 0.03, 1.72, 0.03)
        B(body_mat, -1.70, 0.0, 0.985, 0.03, 1.72, 0.03)

        # Wheels: real round tyres + rims, sitting exactly on the road (Z = 0)
        for wx_o in (1.36, -1.36):
            for wy_o in (-0.86, 0.86):
                a0 = P(wx_o, wy_o - 0.11)
                a1 = P(wx_o, wy_o + 0.11)
                add_rod("car_tyre", (a0[0], a0[1], 0.33), (a1[0], a1[1], 0.33), radius=0.33, segs=16)
                # hub cap as a short fat cylinder on the outer face
                h0 = P(wx_o, wy_o + 0.112)
                h1 = P(wx_o, wy_o + 0.150)
                add_rod("pv_frame", (h0[0], h0[1], 0.33), (h1[0], h1[1], 0.33), radius=0.19, segs=12)
        # Wheel arches (dark trim)
        for wx_o in (1.36, -1.36):
            for wy_o in (-0.89, 0.89):
                ax, ay = P(wx_o, wy_o)
                add_box("car_tyre", ax, ay, 0.42, 0.78, 0.06, 0.36, rot_z=rot_z)

        # Lights, plates and mirrors
        B("sign_white", 2.12, -0.58, 0.80, 0.10, 0.38, 0.16)   # headlight L
        B("sign_white", 2.12, +0.58, 0.80, 0.10, 0.38, 0.16)   # headlight R
        B("car_red", -2.16, -0.62, 0.86, 0.08, 0.30, 0.18)     # tail light L
        B("car_red", -2.16, +0.62, 0.86, 0.08, 0.30, 0.18)     # tail light R
        B("sign_white", 2.18, 0.0, 0.62, 0.05, 0.44, 0.12)     # front plate
        B("sign_white", -2.20, 0.0, 0.66, 0.05, 0.44, 0.12)    # rear plate
        for wy_o in (-0.92, 0.92):
            mx, my = P(0.62, wy_o)
            add_box("car_dark", mx, my, 1.16, 0.16, 0.12, 0.10, rot_z=rot_z)


    # Perpendicular & Parallel Parking Bays + Cars along Via Liberta (SAT_06), Via Casardi (SAT_07) & Via d'Aragona (SAT_03)
    car_mats_cycle = ["car_white", "car_silver", "car_blue", "car_dark", "car_red"]
    for idx_p, px_s in enumerate(range(-24, 24, 5)):
        add_box("court_line", float(px_s) - 1.45, +40.9, -0.072, 0.10, 4.2, 0.01)
        if idx_p % 2 == 0:
            add_parked_car(float(px_s), +40.9, rot_z=math.radians(90.0), body_mat=car_mats_cycle[idx_p % 5])

    for idx_w, py_w in enumerate(range(-30, 32, 9)):
        add_box("court_line", -58.1, float(py_w) - 2.8, -0.072, 2.1, 0.10, 0.01)
        if idx_w % 3 != 1:
            add_parked_car(-58.2, float(py_w), rot_z=math.radians(90.0), body_mat=car_mats_cycle[(idx_w + 2) % 5])

    for idx_n, px_n in enumerate((-38.0, -29.0, +28.0, +37.0)):
        add_parked_car(px_n, -53.0, rot_z=0.0, body_mat=car_mats_cycle[(idx_n + 1) % 5])

    # Parking bay lines + parked cars along Via d'Aragona (Street View board 1!)
    for px_bay in range(-44, 46, 6):
        add_box("court_line", float(px_bay), -50.5, -0.072, 0.10, 4.5, 0.01)
    for idx_a, px_a in enumerate((-32.0, -20.0, -8.0, +16.0, +24.0, +32.0)):
        add_parked_car(float(px_a), -50.5, rot_z=0.0, body_mat=car_mats_cycle[(idx_a + 3) % 5])

    # Parking bay lines + parked cars along Via Ruggiero Vitrani (Street View board 2!)
    for py_bay in range(-36, 38, 5):
        add_box("court_line", +52.0, float(py_bay), -0.072, 4.5, 0.10, 0.01)
    for idx_v, py_v in enumerate((-26.0, -13.0, +9.0, +24.0)):
        add_parked_car(+52.0, float(py_v), rot_z=math.radians(90.0), body_mat=car_mats_cycle[(idx_v + 1) % 5])

    # Traffic signs: blue parking signs, red no-entry discs & bike-lane signs (Street View!)
    def add_traffic_sign(x, y, sign_mat, rot_z=0.0):
        add_cyl_z("fence_black", x, y, 0.0, 2.60, 0.045, segs=8)
        add_box(sign_mat, x, y, 2.85, 0.55, 0.04, 0.55, rot_z=rot_z)
        add_box("sign_white", x, y, 2.85, 0.40, 0.05, 0.40, rot_z=rot_z)

    add_traffic_sign(-42.0, -42.5, "desk_blue")
    add_traffic_sign(+42.0, -42.5, "desk_blue")
    add_traffic_sign(+47.0, +36.0, "desk_blue")
    add_traffic_sign(-47.0, -36.0, "desk_blue")
    add_traffic_sign(-30.0, +38.5, "flag_red")
    add_traffic_sign(+30.0, +38.5, "flag_red")
    add_traffic_sign(+48.5, -20.0, "desk_blue", rot_z=math.radians(90.0))
    add_traffic_sign(-48.5, +20.0, "desk_blue", rot_z=math.radians(90.0))

    # Rooftop antenna mast on the Central Cross roof (SAT_03!)
    add_cyl_z("fence_black", +4.0, -25.6, 13.58, 16.80, 0.05, segs=8)
    for ant_z in (15.20, 15.80, 16.40):
        add_box("fence_black", +4.0, -25.6, ant_z, 1.20, 0.04, 0.04)
    add_box("fence_black", +4.0, -25.6, 16.80, 0.30, 0.30, 0.10)

    # Recycling Bins & Yucca Palms in SE Courtyard/Garden Alley (verified in crop_D bottom-right!)
    for bin_i, bmat in enumerate(("desk_blue", "plaque_yellow", "fence_black")):
        add_box(bmat, +27.4, +30.2 + bin_i * 1.15, 0.58, 0.78, 0.92, 1.10)
    add_palm_tree(+43.0, +24.5, height=5.8)
    add_palm_tree(+43.4, +28.2, height=4.9)

    # Surrounding Neighboring Urban Blocks of Barletta (verified in crop_D & OSM, positioned outside camera cones!)
    def ctx_window_grid(plane, face, u0, u1, u_step, z_list, win_w=1.70, win_h=1.95,
                        facing=+1.0, sill=True):
        """Windows (recessed glass + light frame + stone sill) on a neighbouring facade,
        so the context blocks read as real buildings instead of blank white boxes."""
        u = u0
        while u <= u1 - win_w * 0.5:
            for z_c in z_list:
                if plane == "x":
                    # facade plane normal along +X (facing) at X = face
                    gx = face + facing * 0.06
                    add_box("ctx_window", gx, u, z_c, 0.10, win_w, win_h)
                    add_box("sign_white", gx + facing * 0.02, u, z_c, 0.05, win_w + 0.16, win_h + 0.16)
                    add_box("ctx_window", gx + facing * 0.03, u, z_c, 0.10, win_w, win_h)
                    if sill:
                        add_box("trani_joint", gx + facing * 0.10, u, z_c - win_h * 0.5 - 0.06,
                                0.24, win_w + 0.26, 0.10)
                    # vertical mullion
                    add_box("sign_white", gx + facing * 0.05, u, z_c, 0.04, 0.07, win_h)
                else:
                    gy = face + facing * 0.06
                    add_box("ctx_window", u, gy, z_c, win_w, 0.10, win_h)
                    add_box("sign_white", u, gy + facing * 0.02, z_c, win_w + 0.16, 0.05, win_h + 0.16)
                    add_box("ctx_window", u, gy + facing * 0.03, z_c, win_w, 0.10, win_h)
                    if sill:
                        add_box("trani_joint", u, gy + facing * 0.10, z_c - win_h * 0.5 - 0.06,
                                win_w + 0.26, 0.24, 0.10)
                    add_box("sign_white", u, gy + facing * 0.05, z_c, 0.07, 0.04, win_h)
            u += u_step


    #   1) 2-storey ochre-yellow school building across Via Vitrani (SE): windows, plinth, cornice
    add_box_mm("ctx_ochre",   +60.5,  +4.0, 0.0, +76.5, +46.0,  8.80)
    add_box_mm("rustic_base", +60.4,  +3.9, 0.0, +76.6, +46.1,  1.10)
    add_box_mm("trani_stone", +60.3,  +3.8, 8.80, +76.7, +46.2,  9.15)
    add_box_mm("cornice_red", +60.25, +3.75, 9.15, +76.75, +46.25, 9.38)
    ctx_window_grid("x", +60.5, +8.0, +42.0, 4.6, (2.55, 6.05), facing=-1.0)
    add_box_mm("ctx_cream", +60.5, +20.0, 0.0, +60.42, +24.0, 2.60)   # recessed entrance
    #   2) 5-storey cream apartment block with real balconies across Via Vitrani (NE)
    add_box_mm("ctx_cream",   +60.5, -48.0, 0.0, +76.5, -10.0, 16.50)
    add_box_mm("trani_stone", +60.3, -48.2, 16.50, +76.7, -9.8, 16.90)
    ctx_window_grid("x", +60.5, -44.0, -14.0, 3.6, (2.6, 5.7, 8.8, 11.9, 15.0), facing=-1.0)
    for bz_fl in (4.05, 7.15, 10.25, 13.35):
        for by_bl in (-40.5, -28.5, -16.5):
            add_box("trani_stone", +59.55, by_bl, bz_fl, 1.90, 7.20, 0.22)     # balcony slab
            add_box("pv_frame",    +58.72, by_bl, bz_fl + 0.58, 0.07, 7.20, 1.05)  # handrail
            for by_p in (-3.4, -1.1, 1.1, 3.4):
                add_box("pv_frame", +58.72, by_bl + by_p, bz_fl + 0.30, 0.05, 0.05, 0.62)
            add_box("pv_frame",    +58.72, by_bl - 3.58, bz_fl + 0.30, 0.05, 0.05, 0.62)
            add_box("pv_frame",    +58.72, by_bl + 3.58, bz_fl + 0.30, 0.05, 0.05, 0.62)
    # North-side sidewalk in front of the opposite frontage (with kerb)
    add_box_mm("paving_light", -90.0, -80.0, -0.08, +90.0, -78.0, 0.00)
    for kx in range(-90, 90, 1):
        add_box_mm("kerb_stone", float(kx), -78.18, -0.30, float(kx + 0.94), -78.00, 0.02)

    #   2b) Urban frontage on the NORTH side of Via d'Aragona (opposite the school):
    #       in Street View the street is closed by continuous apartment blocks, not empty sky.
    for nx0, nx1, nh, nmat in [(-84.0, -46.0, 17.2, "ctx_cream"),
                               (-44.0, -12.0, 15.0, "ctx_ochre"),
                               (-10.0, +22.0, 18.4, "ctx_cream"),
                               (+24.0, +58.0, 16.0, "ctx_ochre"),
                               (+60.0, +86.0, 17.8, "ctx_cream")]:
        add_box_mm(nmat, nx0, -90.0, 0.0, nx1, -80.0, nh)
        add_box_mm("trani_stone", nx0 - 0.2, -90.2, nh, nx1 + 0.2, -79.8, nh + 0.45)
        add_box_mm("rustic_base", nx0, -80.1, 0.0, nx1, -79.8, 1.20)
        # Entrance recess at street level
        midx = 0.5 * (nx0 + nx1)
        add_box_mm("ctx_window", midx - 1.5, -80.4, 0.0, midx + 1.5, -79.9, 3.30)
        ctx_window_grid("y", -80.0, nx0 + 3.0, nx1 - 3.0, 4.4,
                        (2.6, 5.9, 9.2, 12.5, 15.6), facing=+1.0)
        # Continuous balcony band on the 2nd floor line
        add_box("trani_stone", 0.5 * (nx0 + nx1), -79.55, 5.15, (nx1 - nx0) - 3.0, 0.70, 0.20)
        add_box("balcony_rail", 0.5 * (nx0 + nx1), -79.25, 5.62, (nx1 - nx0) - 3.0, 0.06, 0.95)

    #   3) Low-rise residential blocks across Via Casardi (West) & Via Liberta (South)
    add_box_mm("ctx_cream",   -76.5, -44.0, 0.0, -61.5,  -6.0, 12.20)
    add_box_mm("trani_stone", -76.7, -44.2, 12.20, -61.3, -5.8, 12.55)
    ctx_window_grid("x", -61.5, -41.0, -9.0, 3.8, (2.5, 5.6, 8.7, 11.4), facing=+1.0)
    for bz_fl in (4.0, 7.1, 10.2):
        for by_bl in (-36.0, -22.0):
            add_box("trani_stone", -60.85, by_bl, bz_fl, 1.10, 5.4, 0.18)
            add_box("balcony_rail", -59.32, by_bl, bz_fl + 0.52, 0.05, 5.4, 0.95)
    add_box_mm("stucco_vitrani",-76.5, +4.0, 0.0, -61.5, +44.0, 10.60)
    add_box_mm("trani_stone", -76.7, +3.8, 10.60, -61.3, +44.2, 10.92)
    ctx_window_grid("x", -61.5, +7.0, +41.0, 4.2, (2.5, 5.4, 8.3), facing=+1.0)
    add_box_mm("ctx_cream",   -36.0, +54.0, 0.0,  -4.0, +66.5, 11.80)
    add_box_mm("trani_stone", -36.2, +53.8, 11.80, -3.8, +66.7, 12.12)
    ctx_window_grid("y", +54.0, -33.0, -7.0, 3.9, (2.6, 5.7, 8.8), facing=-1.0)
    add_box_mm("ctx_ochre",    +4.0, +54.0, 0.0, +38.0, +66.5, 11.20)
    add_box_mm("trani_stone",  +3.8, +53.8, 11.20, +38.2, +66.7, 11.52)
    ctx_window_grid("y", +54.0, +7.0, +35.0, 4.0, (2.6, 5.7, 8.8), facing=-1.0)


# ---------------------------------------------------------------------------
# Finalize Clean Blender Objects & Export GLB / OBJ / .blend
# ---------------------------------------------------------------------------
root_col = bpy.data.collections.new("Liceo_Casardi_Sede_Centrale")
scene.collection.children.link(root_col)

def _emit(bags, suffix):
    """Unisce i blocchi accumulati in un solo oggetto per materiale."""
    tot_v, tot_f = 0, 0
    chunks = _CHUNK_OF.get(id(bags), {})
    for key, bm in list(bags.items()):
        cl = chunks.setdefault(key, [])
        if len(bm.verts):
            me = bpy.data.meshes.new("_tail")
            bm.to_mesh(me)
            bm.free()
            cl.append(me)
        else:
            bm.free()
        if not cl:
            continue
        # unisci a gruppi di al massimo MERGE_MAX blocchi: un solo oggetto per
        # gruppo mantiene la memoria sotto controllo (2 GB di RAM in sandbox)
        MERGE_MAX = 24
        for gi in range(0, len(cl), MERGE_MAX):
            grp = cl[gi:gi + MERGE_MAX]
            if len(grp) == 1:
                mesh = grp[0]
                mesh.name = MATS[key].name + suffix + f"_Mesh{gi//MERGE_MAX}"
            else:
                acc = bmesh.new()
                for me in grp:
                    acc.from_mesh(me)
                    bpy.data.meshes.remove(me)
                mesh = bpy.data.meshes.new(MATS[key].name + suffix + f"_Mesh{gi//MERGE_MAX}")
                acc.to_mesh(mesh)
                acc.free()
            if len(mesh.vertices) < 900000:
                bm2 = bmesh.new()
                bm2.from_mesh(mesh)
                bmesh.ops.remove_doubles(bm2, verts=bm2.verts, dist=1e-4)
                bmesh.ops.recalc_face_normals(bm2, faces=bm2.faces)
                bm2.to_mesh(mesh)
                bm2.free()
            obj = bpy.data.objects.new(MATS[key].name + suffix + (f"_{gi//MERGE_MAX}" if gi else ""), mesh)
            obj.data.materials.append(MATS[key])
            root_col.objects.link(obj)
            tot_v += len(mesh.vertices)
            tot_f += len(mesh.polygons)
        chunks[key] = []
    return tot_v, tot_f


# ===========================================================================
# v6 EXTERIOR DETAIL PASS — lanterne a muro, camini con comignoli in cotto e
# parafulmini, pluviali con bicchiere e staffe, bugnato dei piedritti, lastre
# di pavimentazione del sagrato.
# ===========================================================================
_CTX_SAVED = CTX
CTX = False

# Lanterne a muro lungo le quattro strade e ai lati del pronao
for _lx in (-34.0, -26.0, -18.0, +18.0, +26.0, +34.0):
    add_wall_lantern(_lx, -32.60, 4.55, rot=math.radians(-90.0))
    add_wall_lantern(_lx, +32.90, 4.55, rot=math.radians(90.0))
for _ly in (-14.0, -6.0, +2.0, +10.0, +18.0, +26.0):
    add_wall_lantern(-39.10, _ly, 4.55, rot=math.radians(180.0))
    add_wall_lantern(+39.10, _ly, 4.55, rot=0.0)
for _pp in (-3.30, +3.30):
    add_wall_lantern(_pp, -32.60, 3.90, rot=math.radians(-90.0))

# Camini con comignoli in cotto e parafulmine sulle coperture delle maniche
for _cx_ in (-36.0, -30.0, -24.0, -18.0, +18.0, +24.0, +30.0, +36.0):
    for _cy_ in (-27.0, -21.0, +24.0, +30.0):
        add_chimney_stack(_cx_, _cy_, 10.82, h=1.30, n_pots=3)
for _cx2, _cy2 in ((-9.0, -26.0), (+9.0, -26.0), (0.0, -30.0), (0.0, -19.0)):
    add_chimney_stack(_cx2, _cy2, 13.58, h=1.10, n_pots=2)

# Pluviali con bicchiere, collarini e staffe fino allo scarico a terra
for _sx in (-39.05, +39.05):
    for _dy in (-28.5, -19.5, -10.5, -1.5, +7.5, +16.5, +25.5):
        add_roof_drain(_sx, _dy, 10.60, 0.30)
for _dx in (-33.0, -21.0, +21.0, +33.0):
    add_roof_drain(_dx, -32.58, 10.60, 0.30)
    add_roof_drain(_dx, +32.88, 10.60, 0.30)

# Bugnato dei due piedritti colossali del pronao
for _sgn_p in (-1.0, +1.0):
    add_bugnato_cladding(_sgn_p * 2.18, -32.55, _sgn_p * 3.03, -32.55, 1.16, 7.80,
                         out_n=(0.0, -1.0), block=0.52, row=0.30)
    add_bugnato_cladding(_sgn_p * 2.18, -30.60, _sgn_p * 3.03, -30.60, 1.16, 7.80,
                         out_n=(0.0, +1.0), block=0.52, row=0.30)
    add_corinthian_capital(_sgn_p * 2.605, -32.55, 7.80, 0.85)
    add_corinthian_capital(_sgn_p * 2.605, -30.60, 7.80, 0.85)

# Lastre di pavimentazione del sagrato d'ingresso (con fughe reali)
add_tiled_floor(-13.05, -34.60, +13.05, -32.62, 0.02, tile=0.62, mat="paving_light",
                border_mat="kerb_stone")

CTX = _CTX_SAVED

school_v, school_f = _emit(BMS, "_SCUOLA")
ctx_v, ctx_f = _emit(BMS_CTX, "_CONTESTO")

# --- Fedelta' metrica: l'inviluppo reale del plesso (OSM way 45379408, rilievo 2025-01-18)
# misura 76,60 m x 63,90 m; il modello nasceva 78,10 x 65,43 m (+1,96% / +2,40%).
# Qui si riporta il modello esattamente sulle misure reali (solo asse X e Y, le quote no).
import numpy as _np
_SCALE_X = 76.60 / 78.10
_SCALE_Y = 63.90 / 65.43
for _obj in root_col.objects:
    if "_SCUOLA" not in _obj.name:
        continue
    _me = _obj.data
    _n = len(_me.vertices)
    if not _n:
        continue
    _co = _np.empty(_n * 3, dtype=_np.float32)
    _me.vertices.foreach_get("co", _co)
    _co[0::3] *= _SCALE_X
    _co[1::3] *= _SCALE_Y
    _me.vertices.foreach_set("co", _co)
    _me.update()
print(f"SCALED SCHOOL to {76.60:.2f} x {63.90:.2f} m (x{_SCALE_X:.4f}, y{_SCALE_Y:.4f})", flush=True)

# Real chamfered edges on every element: the single biggest "it looks like a model"
# tell. Angle-limited so flat assemblies stay flat, clamped so 8 mm reveals survive.
import time as _time
_tb = _time.time()
bpy.context.view_layer.objects.active = None
for obj in list(root_col.objects):
    mod = obj.modifiers.new("EdgeChamfer", "BEVEL")
    # v7 LOD: la smussatura e' il moltiplicatore di triangoli piu' forte del modello
    # (x8-12). In light resta un solo segmento: la luce legge comunque lo spigolo.
    mod.width = 0.013
    mod.segments = 1 if LIGHT else 2
    mod.limit_method = "ANGLE"
    mod.angle_limit = math.radians(32.0)
    mod.miter_outer = "MITER_ARC"
    mod.use_clamp_overlap = True
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    try:
        bpy.ops.object.modifier_apply(modifier=mod.name)
    except Exception as exc:
        print("bevel skipped on", obj.name, exc)
    obj.select_set(False)
print(f"BEVEL PASS {_time.time() - _tb:.1f}s on {len(root_col.objects)} objects", flush=True)

# --- v8: ombreggiatura morbida automatica (angolo 38 deg) ---------------------
# Senza questa, cilindri, chiome e pluviali restano sfaccettati: e' il dettaglio che
# piu' di tutti fa leggere un modello come "CG" invece che come edificio reale.
_ts = _time.time()
for obj in list(root_col.objects):
    if obj.type != "MESH" or not len(obj.data.polygons):
        continue
    me = obj.data
    for pg in me.polygons:
        pg.use_smooth = True
    _bm_s = bmesh.new()
    _bm_s.from_mesh(me)
    _ang = math.radians(38.0)
    for e in _bm_s.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > _ang:
            e.smooth = False
    _bm_s.to_mesh(me)
    _bm_s.free()
    me.update()
print(f"SMOOTH PASS {_time.time() - _ts:.1f}s", flush=True)

# --- v8: Via Liberta e' senza persiane ne' avvolgibili ------------------------
# Il corpo palestra ha finestre incassate con cornici lapidee e basta: qualunque
# elemento in legno rimasto sul prospetto sud (ante, guide, cassonetti) va tolto.
if ISOLATED:
    _bad_mats = {"Legno_Arredi_Porte", "Tapparelle_Avvolgibili", "Legno_Portone_Noce"}
    _n_kill = 0
    for obj in list(root_col.objects):
        if obj.type != "MESH":
            continue
        _idx = {i for i, sl in enumerate(obj.material_slots)
                if sl.material and sl.material.name in _bad_mats}
        if not _idx:
            continue
        _bmc = bmesh.new(); _bmc.from_mesh(obj.data)
        _victims = []
        for f in _bmc.faces:
            if f.material_index in _idx:
                c = f.calc_center_median()
                if c.y > 30.60 and abs(c.x) < 24.5 and 0.50 < c.z < 13.60:
                    _victims.append(f)
        if _victims:
            _n_kill += len(_victims)
            bmesh.ops.delete(_bmc, geom=_victims, context="FACES")
            _bmc.to_mesh(obj.data)
        _bmc.free()
    print(f"SOUTH-WOOD CLEANUP: {_n_kill} facce rimosse", flush=True)


def _tris(collections_suffix):
    t = 0
    for obj in root_col.objects:
        if collections_suffix in obj.name:
            me = obj.data
            me.calc_loop_triangles()
            t += len(me.loop_triangles)
    return t


school_tris = _tris("_SCUOLA")
ctx_tris = _tris("_CONTESTO")
print(f"BUILT CASARDI: {len(root_col.objects)} objects")
print(f"SCHOOL   : {school_v} verts / {school_f} faces -> {school_tris} triangles")
print(f"CONTEXT  : {ctx_v} verts / {ctx_f} faces -> {ctx_tris} triangles")

glb_path = OUT_DIR / "casardi_sede_centrale.glb"
obj_path = OUT_DIR / "casardi_sede_centrale.obj"
blend_path = OUT_DIR / "casardi_sede_centrale.blend"

# --- glTF / OBJ cannot carry procedural node graphs ---------------------------------
# When Base Color is driven by nodes the exporter silently writes baseColorFactor
# [1,1,1,1] -> the whole school, the trees and the ground came out WHITE in the GLB.
# So: temporarily unlink the procedural inputs (the Principled defaults already hold the
# exact same colour/roughness), export, then restore the links for the .blend + renders.
def _unlink_procedural_inputs():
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


def _relink_procedural_inputs(removed):
    for nt, from_sock, to_sock in removed:
        nt.links.new(from_sock, to_sock)


# v5: the export is deliberately done AFTER the .blend is saved (see below). Writing the
# 6.4 M-triangle GLB/OBJ needs ~1.4 GB on its own and used to OOM the build before the
# .blend was ever written; `SKIP_EXPORT=1` builds/saves the scene only, then
# `export_glb_obj.py` exports from the saved .blend in a fresh process.


# ---------------------------------------------------------------------------
# Lighting (Exterior Sun + Warm Interior Walkable Illumination) & 8 Renders
# ---------------------------------------------------------------------------
world = bpy.data.worlds.new("CasardiSky")
scene.world = world
world.use_nodes = True
_wn = world.node_tree
# Two backgrounds mixed by "Is Camera Ray": the camera sees a fully bright physical sky,
# while ambient lighting stays at a photographic level (otherwise the sky washes out grey).
bg = _wn.nodes.get("Background")
bg_amb = _wn.nodes.new("ShaderNodeBackground")
bg_amb.location = (bg.location.x, bg.location.y - 220)
mix_env = _wn.nodes.new("ShaderNodeMixShader")
mix_env.location = (bg.location.x + 260, bg.location.y - 60)
lp = _wn.nodes.new("ShaderNodeLightPath")
lp.location = (bg.location.x - 240, bg.location.y + 260)
out_node = _wn.nodes.get("World Output")
# Below the horizon the physical sky returns a dark "ground hemisphere": replace it with
# a soft urban ground tone so high cameras see a continuous horizon instead of a grey slab.
bg_gnd = _wn.nodes.new("ShaderNodeBackground")
bg_gnd.location = (bg.location.x, bg.location.y + 220)
bg_gnd.inputs["Color"].default_value = (0.50, 0.505, 0.49, 1.0)
bg_gnd.inputs["Strength"].default_value = 1.0
geo_w = _wn.nodes.new("ShaderNodeNewGeometry")
geo_w.location = (bg.location.x - 620, bg.location.y + 60)
sep_w = _wn.nodes.new("ShaderNodeSeparateXYZ")
sep_w.location = (bg.location.x - 440, bg.location.y + 60)
_wn.links.new(geo_w.outputs["Incoming"], sep_w.inputs["Vector"])
mr_w = _wn.nodes.new("ShaderNodeMapRange")
mr_w.location = (bg.location.x - 260, bg.location.y + 60)
mr_w.inputs["From Min"].default_value = -0.035
mr_w.inputs["From Max"].default_value = 0.005
mr_w.inputs["To Min"].default_value = 0.0
mr_w.inputs["To Max"].default_value = 1.0
_wn.links.new(sep_w.outputs["Z"], mr_w.inputs["Value"])
mix_hz = _wn.nodes.new("ShaderNodeMixShader")
mix_hz.location = (bg.location.x + 120, bg.location.y + 160)
_wn.links.new(mr_w.outputs["Result"], mix_hz.inputs["Fac"])
# NOTE: in a world shader "Incoming" points *towards* the camera, so upward rays have
# a NEGATIVE Z. Sky must therefore be the fac=0 branch and ground the fac=1 branch.
_wn.links.new(bg.outputs["Background"], mix_hz.inputs[1])
_wn.links.new(bg_gnd.outputs["Background"], mix_hz.inputs[2])

_wn.links.new(lp.outputs["Is Camera Ray"], mix_env.inputs["Fac"])
_wn.links.new(bg_amb.outputs["Background"], mix_env.inputs[1])
_wn.links.new(mix_hz.outputs["Shader"], mix_env.inputs[2])
_wn.links.new(mix_env.outputs["Shader"], out_node.inputs["Surface"])

# Physically-based Mediterranean sky (Nishita): real blue gradient, warm haze band at
# the horizon and correct aerial perspective instead of a flat grey backdrop.
SKY_ELEV = 34.0     # v6: sole basso di tardo pomeriggio, luce che modella i prospetti
SKY_AZIM = -62.0    # sun azimuth measured from +X (deg) -> light rakes the Via d'Aragona front
sky_tex = _wn.nodes.new("ShaderNodeTexSky")
sky_tex.sky_type = "NISHITA"
sky_tex.sun_disc = False
sky_tex.sun_elevation = math.radians(SKY_ELEV)
sky_tex.sun_rotation = math.radians(SKY_AZIM)
sky_tex.altitude = 40.0
sky_tex.air_density = 1.0
sky_tex.dust_density = 0.45
sky_tex.ozone_density = 1.6
_wn.links.new(sky_tex.outputs["Color"], bg.inputs["Color"])
bg.inputs["Strength"].default_value = 0.21
_hs_amb = _wn.nodes.new("ShaderNodeHueSaturation")
_hs_amb.location = (bg.location.x - 200, bg.location.y - 240)
_hs_amb.inputs["Saturation"].default_value = 0.42
_hs_amb.inputs["Value"].default_value = 1.06
_wn.links.new(sky_tex.outputs["Color"], _hs_amb.inputs["Color"])
_wn.links.new(_hs_amb.outputs["Color"], bg_amb.inputs["Color"])
bg_amb.inputs["Strength"].default_value = 0.30

# Main sun matching the sky: crisp, slightly warm, 0.53 deg angular size (real sun)
sun_data = bpy.data.lights.new(name="Sun_Main", type="SUN")
sun_data.energy = 4.60
sun_data.color = (1.0, 0.930, 0.845)
sun_data.angle = math.radians(0.53)
sun_obj = bpy.data.objects.new(name="Sun_Main", object_data=sun_data)
scene.collection.objects.link(sun_obj)
_e, _a = math.radians(SKY_ELEV), math.radians(SKY_AZIM)
_sun_to = Vector((math.cos(_e) * math.cos(_a), math.cos(_e) * math.sin(_a), math.sin(_e)))
sun_obj.rotation_euler = _sun_to.to_track_quat("Z", "Y").to_euler()

# Very soft sky-bounce fill so the shaded south/west elevations are not black
fill_data = bpy.data.lights.new(name="Sky_Fill", type="SUN")
fill_data.energy = 0.55
fill_data.color = (0.93, 0.95, 1.0)
fill_data.angle = math.radians(35.0)
fill_data.use_shadow = False
fill_obj = bpy.data.objects.new(name="Sky_Fill", object_data=fill_data)
scene.collection.objects.link(fill_obj)
fill_obj.rotation_euler = (-_sun_to).to_track_quat("Z", "Y").to_euler()

# Warm interior area/point lights in Atrium, Exedra, Corridors & Featured Classroom for crisp noise-free renders!
for idx_l, (lx, ly, lz, pwr) in enumerate([
    (  0.0, -26.5, 4.7,  750.0),
    ( -6.5, -26.5, 4.7,  500.0),
    ( +6.5, -26.5, 4.7,  500.0),
    (  0.0, -16.8, 4.7,  750.0),
    (  0.0, -16.8, 9.1,  800.0),
    (-30.2, -13.5, 4.6,  520.0),
    (-30.2,  -5.5, 4.6,  520.0),
    (-30.2,  +4.5, 4.6,  520.0),
    (-35.2, -15.0, 4.6,  550.0),
    (-35.2,  -5.5, 4.6,  550.0),
    (+30.2,  -6.0, 4.6,  520.0),
    # --- v6: luci del PIANO PRIMO (corridoi, aule, Aula Magna alta) ---
    (-30.2, -16.0, 8.6,  520.0), (-30.2, -8.0, 8.6,  520.0),
    (-30.2,   0.0, 8.6,  520.0), (-30.2, +8.0, 8.6,  520.0),
    (-30.2, +16.0, 8.6,  520.0), (-30.2, +24.0, 8.6,  520.0),
    (+30.2, -16.0, 8.6,  520.0), (+30.2, -8.0, 8.6,  520.0),
    (+30.2,   0.0, 8.6,  520.0), (+30.2, +8.0, 8.6,  520.0),
    (+30.2, +16.0, 8.6,  520.0), (+30.2, +24.0, 8.6,  520.0),
    (-22.0, -19.3, 8.6,  420.0), (+22.0, -19.3, 8.6,  420.0),
    (-35.2,  -6.0, 8.4,  560.0), (-35.2,  +6.0, 8.4,  560.0),
    (-35.2, +18.0, 8.4,  560.0), (+35.2,  -6.0, 8.4,  560.0),
    (+35.2,  +6.0, 8.4,  560.0), (+35.2, +18.0, 8.4,  560.0),
    (-35.2, -17.8, 8.4,  620.0), (+35.2, -17.8, 8.4,  620.0),
    (-24.0, -24.9, 8.4,  520.0), (+24.0, -24.9, 8.4,  520.0),
    (  0.0, -16.8, 11.6, 900.0), (-6.5, -22.0, 10.6, 500.0),
    (+6.5, -22.0, 10.6, 500.0), (  0.0, +14.0, 8.9,  520.0),
]):
    pt = bpy.data.lights.new(name=f"IntLight_{idx_l}", type="POINT")
    pt.energy = pwr * 0.95   # v6.2: interni leggibili senza bruciare le pareti
    pt.color = (1.0, 0.96, 0.89)
    pt.shadow_soft_size = 1.1
    po = bpy.data.objects.new(name=f"IntLight_{idx_l}", object_data=pt)
    po.location = (lx, ly, lz)
    scene.collection.objects.link(po)

scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.use_denoising = True
try:
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.denoising_prefilter = "FAST"
except Exception:
    pass
scene.cycles.use_adaptive_sampling = True
scene.cycles.adaptive_threshold = 0.012
scene.cycles.max_bounces = 8
scene.cycles.diffuse_bounces = 4
scene.cycles.glossy_bounces = 4
scene.cycles.transmission_bounces = 8
scene.cycles.transparent_max_bounces = 10
scene.cycles.sample_clamp_direct = 24.0
scene.cycles.sample_clamp_indirect = 6.0
scene.cycles.caustics_reflective = False
scene.cycles.caustics_refractive = False
scene.cycles.blur_glossy = 1.0
scene.render.resolution_x = 1440
scene.render.resolution_y = 900
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_depth = "8"
scene.render.film_transparent = False
# "Standard" keeps the real material colours (the AgX/Filmic transforms desaturated the
# whole palette to grey-beige); exposure is calibrated so sunlit travertine still holds.
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Punchy"
scene.view_settings.exposure = 0.55
scene.view_settings.gamma = 1.0

# --- Photographic aerial perspective: depth-driven haze in the compositor ---
scene.view_layers[0].use_pass_z = True
scene.use_nodes = True
_cnt = scene.node_tree
for _n in list(_cnt.nodes):
    _cnt.nodes.remove(_n)
_rl = _cnt.nodes.new("CompositorNodeRLayers")
_rl.location = (-600, 0)
_mapv = _cnt.nodes.new("CompositorNodeMapRange")
_mapv.location = (-380, -180)
_mapv.inputs["From Min"].default_value = 120.0
_mapv.inputs["From Max"].default_value = 900.0
_mapv.inputs["To Min"].default_value = 0.0
_mapv.inputs["To Max"].default_value = 0.16
_cnt.links.new(_rl.outputs["Depth"], _mapv.inputs["Value"])
# Only geometry inside 540 m gets haze: the sky and the far ground stay untouched.
_mask = _cnt.nodes.new("CompositorNodeMath")
_mask.location = (-380, -360)
_mask.operation = "LESS_THAN"
_mask.inputs[1].default_value = 920.0
_cnt.links.new(_rl.outputs["Depth"], _mask.inputs[0])
_fac = _cnt.nodes.new("CompositorNodeMath")
_fac.location = (-250, -260)
_fac.operation = "MULTIPLY"
_fac.inputs[0].default_value = 1.0
_cnt.links.new(_mapv.outputs["Value"], _fac.inputs[0])
_cnt.links.new(_mask.outputs["Value"], _fac.inputs[1])
_mixh = _cnt.nodes.new("CompositorNodeMixRGB")
_mixh.location = (-160, 0)
_mixh.blend_type = "MIX"
_mixh.inputs[2].default_value = (0.62, 0.70, 0.80, 1.0)
_cnt.links.new(_fac.outputs["Value"], _mixh.inputs[0])
_cnt.links.new(_rl.outputs["Image"], _mixh.inputs[1])
_comp = _cnt.nodes.new("CompositorNodeComposite")
_comp.location = (80, 0)
_cnt.links.new(_mixh.outputs["Image"], _comp.inputs["Image"])

cam_data = bpy.data.cameras.new("RenderCam")
cam_obj = bpy.data.objects.new("RenderCam", cam_data)
scene.collection.objects.link(cam_obj)
scene.camera = cam_obj


def look_at(cam, pos, target, lens_mm=30.0):
    cam.location = Vector(pos)
    cam.data.lens = lens_mm
    cam.data.clip_start = 0.15
    cam.data.clip_end = 500.0
    direction = Vector(target) - Vector(pos)
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


import json
VIEWS = [
    ("render_01_front_via_aragona.png",      (-41.0, -68.5, 15.5), ( +3.0, -30.0,  7.2), 34.0, 40),
    ("render_02_pronao_ingresso_100.png",    ( -8.5, -52.5,  7.2), (  0.0, -31.5,  7.8), 34.0, 48),
    ("render_03_birdseye_3q_NE.png",         (+82.0, -86.0, 50.0), (  0.0,  -1.0,  4.5), 31.0, 32),
    ("render_04_birdseye_3q_SW.png",         (-84.0, +88.0, 50.0), (  0.0,  +1.0,  4.5), 31.0, 32),
    ("render_05_cortile_canestri_esedra.png",(  0.0, +14.0,  2.30), (  0.0, -14.0,  6.50), 24.0, 44),
    ("render_06_zenith_coperture.png",       (  0.0,  -1.0,162.0), (  0.0,   0.0,  0.0), 33.0, 32),
    ("render_07_interno_corridoio_aule.png", (-29.35,-18.8,  2.72),(-33.4,  -6.0,  2.42),19.0, 48),
    ("render_08_interno_atrio_esedra.png",   ( -2.2, -29.2,  2.72),( +0.6, -16.8,  2.85),19.0, 48),
    ("render_09_via_vitrani_est.png",        (+56.5, -33.0,  9.0), (+40.5, +6.0,   7.6), 30.0, 40),
    ("render_10_via_liberta_sud.png",        (+23.0, +47.5,  8.6), ( -8.0, +34.5,  7.2), 30.0, 40),
    # --- v6.2: viste aggiunte (retro De Nittis, piano primo, Aula Magna, dettaglio) ---
    ("render_11_via_casardi_ovest.png",      (-72.0, -58.0, 26.0), (-30.0,   0.0,  8.0), 32.0, 48),
    ("render_12_interno_aula_piano_primo.png",(-32.4, -15.8,  7.21),(-38.2, -19.6,  6.90),18.0, 56),
    ("render_13_interno_corridoio_piano_primo.png",(-30.2,-14.0, 7.21),(-30.2, 20.0,  7.00),20.0, 56),
    ("render_14_interno_aula_magna.png",     (  0.0, -12.3,  7.30), (  0.0, -20.0,  6.70), 20.0, 64),
    ("render_15_cortile_retro_de_nittis.png",(  0.0,   2.0,  2.35), (  0.0, +20.9,  6.50), 30.0, 48),
    ("render_16_dettaglio_persiane.png",     (-26.0, -42.0,  7.00), (-32.0, -31.9,  5.80), 85.0, 64),
]

import os
with open(OUT_DIR / "views.json", "w") as fh:
    json.dump([{"file": v[0], "pos": v[1], "target": v[2], "lens": v[3], "samples": v[4]} for v in VIEWS], fh, indent=2)

# Render config is written into the .blend so a single view can be re-rendered in its
# own process (keeps peak RAM under control on small machines).
scene.cycles.samples = 32
look_at(cam_obj, VIEWS[0][1], VIEWS[0][2], lens_mm=VIEWS[0][3])
# ---------------------------------------------------------------------------
# GAME=1: esporta i dati di gioco (template, instanze, rampe, stanze) prima
# del save del blend, così 09_GIOCO/ puo' consumarli direttamente.
# ---------------------------------------------------------------------------
if GAME:
    import sys, json
    sys.path.insert(0, str(OUT_DIR))
    import game_export as _ge
    _ge.export_game_data(
        out_dir=OUT_DIR,
        tpl=GAME_TPL, inst=GAME_INST, ramps=GAME_RAMPS, rooms=GAME_ROOMS,
        glb_path=str(glb_path), blend_path=str(blend_path),
        tri_count=sum(
            len(o.data.loop_triangles) if hasattr(o.data, "loop_triangles")
            else len(o.data.polygons)
            for o in root_col.objects
            if o.type == "MESH" and o.data is not None
        ),
    )
    print(f"GAME EXPORT: {len(GAME_TPL)} template, {len(GAME_INST)} instanze, "
          f"{len(GAME_RAMPS)} rampe, {len(GAME_ROOMS)} stanze")

bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
print("SAVED BLEND WITH CAMERA + RENDER CONFIG")

# ---------------------------------------------------------------------------
# glTF / OBJ export (universal deliverables), from the saved scene
# ---------------------------------------------------------------------------
if os.environ.get("SKIP_EXPORT") != "1":
    _removed_links = _unlink_procedural_inputs()
    bpy.ops.export_scene.gltf(
        filepath=str(glb_path),
        export_format="GLB",
        export_apply=True,
        export_materials="EXPORT",
        export_cameras=False,
        export_lights=False,
    )
    bpy.ops.wm.obj_export(filepath=str(obj_path), export_materials=True)
    _relink_procedural_inputs(_removed_links)
    print(f"EXPORTED GLB/OBJ with {len(_removed_links)} procedural links flattened to flat PBR colours")

else:
    print("SKIP_EXPORT=1 -> GLB/OBJ not written in this run")

only_set = set(os.environ.get("ONLY_RENDERS", "").split(",")) if os.environ.get("ONLY_RENDERS") else None
test_spp = int(os.environ.get("TEST_SAMPLES", "0") or 0)
if os.environ.get("TEST_RES"):
    _rx, _ry = os.environ["TEST_RES"].split("x")
    scene.render.resolution_x, scene.render.resolution_y = int(_rx), int(_ry)
for fname, cpos, ctgt, flens, n_samp in VIEWS:
    if os.environ.get("SKIP_RENDERS") == "1":
        break
    if only_set and not any(tag in fname for tag in only_set):
        continue
    scene.cycles.samples = test_spp if test_spp else n_samp
    look_at(cam_obj, cpos, ctgt, lens_mm=flens)
    out_img = OUT_DIR / fname
    scene.render.filepath = str(out_img)
    bpy.ops.render.render(write_still=True)
    print("Rendered", out_img.name)

print("ALL V2 EXPORTS AND RENDERS COMPLETE!")
