#!/usr/bin/env python3
"""Phototextured real 3D facade of the verified Via d'Aragona front.

The front surface is textured with the user-provided/web-registered reference
photograph (n00047.jpg = CAS-0021); the protruding piers, recessed bay and
wings receive independently declared nominal depth.  All depth values are
UNVERIFIED: only the front appearance and the relative arrangement are
supported by at least two photographs.

Coordinate system: X horizontal, Z vertical, Y depth.  The verified front
faces -Y.  Unit U = central bay width = 100 model units (no metres).
"""
from pathlib import Path
import numpy as np
import trimesh
from trimesh.visual.texture import TextureVisuals
from trimesh.visual.material import PBRMaterial
from PIL import Image

HERE = Path(__file__).parent
ROOT = HERE.parents[1]
PHOTO = ROOT / "00_MASTER_INDEX" / "EVIDENZE_FACCIATA" / "n00047.jpg"
OUT = HERE

W, H = 2560, 1440
BACK = 120.0          # nominal, unverified
ROOF_FRONT = 10.0     # behind the textured front faces, so it cannot occlude them
DEPTH = {"wing": -2.0, "pier": -20.0, "bay": 15.0, "lintel": 5.0}

COL = {
    "stone": (206, 202, 194, 255),
    "wall": (235, 218, 192, 255),
    "red": (151, 55, 55, 255),
    "roof": (82, 86, 92, 255),
}


def solid(name, mesh, color):
    m = mesh.copy()
    m.name = name
    arr = np.array(COL[color], dtype=np.uint8)
    m.visual = trimesh.visual.ColorVisuals(mesh=m, face_colors=np.tile(arr, (len(m.faces), 1)))
    return m


def box(name, x0, x1, y0, y1, z0, z1, color):
    m = trimesh.creation.box(extents=(x1-x0, y1-y0, z1-z0))
    m.apply_translation(((x0+x1)/2, (y0+y1)/2, (z0+z1)/2))
    return solid(name, m, color)


def pier_prism(name, profile, y0, y1, color):
    """Extrude an X-Z polygon along Y (X-Z points already in model units)."""
    # Construct prism manually: front and back caps + side quads.
    n = len(profile)
    front = [(x, y0, z) for x, z in profile]
    back = [(x, y1, z) for x, z in profile]
    v = np.array(front + back, float)
    f = []
    # fan triangulation for convex profiles
    for i in range(1, n-1):
        f.append([0, i, i+1])
        f.append([n, n+i+1, n+i])
    for i in range(n):
        j = (i+1) % n
        f.append([i, j, n+j])
        f.append([i, n+j, n+i])
    return solid(name, trimesh.Trimesh(vertices=v, faces=np.array(f)), color)


def photo_texture():
    """Use the registered reference photograph unchanged as facade texture.

    Foliage visible in the photograph is part of the source image, not 3D
    geometry.  Attempted inpainting produced visibly worse smears, so the
    original pixels are preserved and the limitation is declared in reports.
    """
    return Image.open(str(PHOTO)).convert("RGB")


def textured_quad(name, model_pts, photo_pts, texture):
    """model_pts are given as (X, Z, Y); photo_pts as (x_px, y_px).

    Both ordered TL, TR, BR, BL. Trimesh stores vertices as (X, Y, Z).
    """
    verts = np.array([[x, y, z] for x, z, y in model_pts], float)
    uv = np.array([[x/W, 1.0 - y/H] for x, y in photo_pts], float)
    m = trimesh.Trimesh(vertices=verts, faces=np.array([[0, 1, 2], [0, 2, 3]]))
    mat = PBRMaterial(baseColorTexture=texture, baseColorFactor=[255, 255, 255, 255])
    m.visual = TextureVisuals(uv=uv, material=mat)
    m.name = name
    return m


def build():
    tex = photo_texture()
    parts = []
    # Plain volumes: back/side/top/bottom geometry. Textured fronts are overlaid.
    parts.append(box("left_wing_volume", -270, -190, DEPTH["wing"]+0.5, BACK, 0, 253, "wall"))
    parts.append(box("right_wing_volume", 190, 270, DEPTH["wing"]+0.5, BACK, 0, 253, "wall"))
    parts.append(pier_prism("left_pier_volume",
                            [(-190, 0), (-50, 0), (-50, 290), (-62, 310), (-178, 310), (-190, 290)],
                            DEPTH["pier"]+0.5, BACK, "stone"))
    parts.append(pier_prism("right_pier_volume",
                            [(50, 0), (190, 0), (190, 290), (178, 310), (62, 310), (50, 290)],
                            DEPTH["pier"]+0.5, BACK, "stone"))
    parts.append(box("central_bay_volume", -50, 50, DEPTH["bay"]+0.5, BACK, 0, 253, "stone"))
    parts.append(box("lintel_volume", -50, 50, DEPTH["lintel"]+0.5, BACK, 253, 290, "stone"))
    parts.append(box("roof_slab", -270, 270, ROOF_FRONT, BACK, 253, 260, "roof"))

    # Textured front faces, each mapped to its own region of the registered photo.
    quads = [
        ("tex_left_wing", (-270, 253, -2.2), (-190, 253, -2.2), (-190, 0, -2.2), (-270, 0, -2.2),
         (0, 400), (410, 230), (410, 1440), (0, 1440)),
        ("tex_left_pier", (-190, 310, -20.2), (-50, 310, -20.2), (-50, 0, -20.2), (-190, 0, -20.2),
         (780, 0), (1000, 0), (1000, 1440), (410, 1440)),
        ("tex_lintel", (-50, 290, 4.8), (50, 290, 4.8), (50, 253, 4.8), (-50, 253, 4.8),
         (1000, 150), (1480, 150), (1480, 320), (1000, 320)),
        ("tex_central_bay", (-50, 253, 14.8), (50, 253, 14.8), (50, 0, 14.8), (-50, 0, 14.8),
         (1000, 320), (1480, 320), (1480, 1440), (1000, 1440)),
        ("tex_right_pier", (50, 310, -20.2), (190, 310, -20.2), (190, 0, -20.2), (50, 0, -20.2),
         (1480, 0), (1680, 0), (2020, 1440), (1480, 1440)),
        ("tex_right_wing", (190, 253, -2.2), (270, 253, -2.2), (270, 0, -2.2), (190, 0, -2.2),
         (2020, 450), (2560, 560), (2560, 1440), (2020, 1440)),
    ]
    for name, a, b, c, d, pa, pb, pc, pd in quads:
        parts.append(textured_quad(name, [a, b, c, d], [pa, pb, pc, pd], tex))

    # Steps: existence verified, exact height/number nominal.
    parts.append(box("step_1", -55, 55, -35, -20, -8, 0, "stone"))
    parts.append(box("step_2", -62, 62, -50, -35, -16, -8, "stone"))
    return trimesh.Scene(parts), tex


def render(scene, path, yaw=0.0, pitch=0.0, width=1400, height=900):
    """Texture-aware orthographic rasteriser with a z-buffer (front = -Y)."""
    from PIL import ImageDraw

    a = np.radians(yaw)
    Ry = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
    b = np.radians(pitch)
    Rx = np.array([[1, 0, 0], [0, np.cos(b), -np.sin(b)], [0, np.sin(b), np.cos(b)]])

    prims = []
    allxy = []
    for g in scene.geometry.values():
        vis = g.visual
        uv = getattr(vis, "uv", None)
        tex = None
        if uv is not None and getattr(vis, "material", None) is not None:
            tex = getattr(vis.material, "baseColorTexture", None)
        if tex is not None:
            tex = np.asarray(tex.convert("RGB"))
        else:
            fc = np.asarray(vis.face_colors[0][:3], dtype=float)
        vv = np.asarray(g.vertices, float) @ Ry.T @ Rx.T
        for fi, f in enumerate(g.faces):
            p = vv[f]
            prims.append((p, uv[f] if uv is not None else None, tex, fc if tex is None else None))
            allxy.extend([(q[0], q[2]) for q in p])
    allxy = np.array(allxy)
    xmin, xmax = allxy[:, 0].min(), allxy[:, 0].max()
    zmin, zmax = allxy[:, 1].min(), allxy[:, 1].max()
    scale = min((width-100)/(xmax-xmin), (height-100)/(zmax-zmin))
    xc, zc = (xmin+xmax)/2, (zmin+zmax)/2
    def proj(p):
        return np.column_stack([(p[:, 0]-xc)*scale + width/2,
                                height/2 - (p[:, 2]-zc)*scale])

    color = np.full((height, width, 3), 248, dtype=np.float32)
    zbuf = np.full((height, width), 1e9, dtype=np.float32)

    for p, uv_t, tex, flat in prims:
        s = proj(p)
        x0 = max(0, int(np.floor(s[:, 0].min()))); x1 = min(width-1, int(np.ceil(s[:, 0].max())))
        y0 = max(0, int(np.floor(s[:, 1].min()))); y1 = min(height-1, int(np.ceil(s[:, 1].max())))
        if x1 < x0 or y1 < y0:
            continue
        yy, xx = np.mgrid[y0:y1+1, x0:x1+1]
        q = np.stack([xx.ravel(), yy.ravel()], 1).astype(float)
        v0, v1, v2 = s[0], s[1], s[2]
        den = (v1[1]-v2[1])*(v0[0]-v2[0]) + (v2[0]-v1[0])*(v0[1]-v2[1])
        if abs(den) < 1e-9:
            continue
        w0 = ((v1[1]-v2[1])*(q[:,0]-v2[0]) + (v2[0]-v1[0])*(q[:,1]-v2[1]))/den
        w1 = ((v2[1]-v0[1])*(q[:,0]-v2[0]) + (v0[0]-v2[0])*(q[:,1]-v2[1]))/den
        w2 = 1-w0-w1
        inside = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
        if not inside.any():
            continue
        idx = np.where(inside)[0]
        nx = x1 - x0 + 1
        pix = (y0 + idx // nx) * width + (x0 + idx % nx)
        zz = w0*p[0,1] + w1*p[1,1] + w2*p[2,1]
        upd = zz[idx] < zbuf.flat[pix]
        if not upd.any():
            continue
        sel = pix[upd]
        if tex is not None:
            uu = w0[idx][upd]*uv_t[0,0] + w1[idx][upd]*uv_t[1,0] + w2[idx][upd]*uv_t[2,0]
            vv = w0[idx][upd]*uv_t[0,1] + w1[idx][upd]*uv_t[1,1] + w2[idx][upd]*uv_t[2,1]
            tx = np.clip((uu*(tex.shape[1]-1)).astype(int), 0, tex.shape[1]-1)
            ty = np.clip(((1-vv)*(tex.shape[0]-1)).astype(int), 0, tex.shape[0]-1)
            cols = tex[ty, tx].astype(np.float32)
        else:
            cols = np.tile(flat, (len(sel), 1))
        # simple directional shading from vertex normals
        n = np.cross(p[1]-p[0], p[2]-p[0]); nn = np.linalg.norm(n)
        shade = 0.72 + 0.28*abs(np.dot(n/nn, np.array([-0.3,-0.6,0.75]))) if nn else 1.0
        cols = np.clip(cols*shade, 0, 255)
        zbuf.flat[sel] = zz[idx][upd]
        color.reshape(-1,3)[sel] = cols
    img = Image.fromarray(color.astype(np.uint8), "RGB")
    img.save(path)
    print("rendered", path)


if __name__ == "__main__":
    scene, tex = build()
    for name, s in [("facade_photo_textured", scene)]:
        s.export(str(OUT / (name + ".glb")))
        from trimesh.resolvers import FilePathResolver
        try:
            s.export(str(OUT / (name + ".obj")),
                     resolver=FilePathResolver(str(OUT)),
                     mtl_name=(name + ".mtl"), include_texture=True)
        except TypeError:
            s.export(str(OUT / (name + ".obj")))
        print("wrote", name, len(s.geometry), "geometries")
    render(scene, OUT / "facade_photo_textured_front.png", yaw=0, pitch=0)
    render(scene, OUT / "facade_photo_textured_3q.png", yaw=-22, pitch=6)
