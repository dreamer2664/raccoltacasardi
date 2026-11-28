import time
import bpy
import bmesh
from mathutils import Matrix, Vector

BMS = {}


def _bm(key):
    if key not in BMS:
        BMS[key] = bmesh.new()
    return BMS[key]


def add_box(mat_key, cx, cy, cz, sx, sy, sz, rot_z=0.0, rot_x=0.0, rot_y=0.0):
    bm = _bm(mat_key)
    ret = bmesh.ops.create_cube(bm, size=1.0)
    vs = ret["verts"]
    m = Matrix.Translation((cx, cy, cz)) @ Matrix.Rotation(rot_z, 4, 'Z') @ Matrix.Diagonal((sx, sy, sz, 1.0))
    bmesh.ops.transform(bm, matrix=m, verts=vs)


t0 = time.time()
for i in range(20000):
    add_box("stucco", i * 0.01, 0.0, 0.0, 0.5, 0.3, 0.2)
dt = time.time() - t0
print(f"20000 boxes in {dt:.1f}s -> {1000*dt/20000:.2f} ms/box, faces={len(BMS['stucco'].faces)}", flush=True)
