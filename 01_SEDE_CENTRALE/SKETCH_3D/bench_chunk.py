import time
import bpy
import bmesh
from mathutils import Matrix

N = 6000


def bench_direct():
    bm = bmesh.new()
    t0 = time.time()
    for i in range(N):
        ret = bmesh.ops.create_cube(bm, size=1.0)
        m = Matrix.Translation((i * 0.01, 0, 0)) @ Matrix.Diagonal((0.5, 0.3, 0.2, 1.0))
        bmesh.ops.transform(bm, matrix=m, verts=ret["verts"])
    return time.time() - t0, len(bm.faces)


def bench_chunked(chunk=250):
    t0 = time.time()
    accum = bmesh.new()
    buf = bmesh.new()
    n = 0
    for i in range(N):
        ret = bmesh.ops.create_cube(buf, size=1.0)
        m = Matrix.Translation((i * 0.01, 0, 0)) @ Matrix.Diagonal((0.5, 0.3, 0.2, 1.0))
        bmesh.ops.transform(buf, matrix=m, verts=ret["verts"])
        n += 1
        if n % chunk == 0:
            me = bpy.data.meshes.new("cbuf")
            buf.to_mesh(me)
            accum.from_mesh(me)
            bpy.data.meshes.remove(me)
            buf.free()
            buf = bmesh.new()
    me = bpy.data.meshes.new("cbuf2")
    buf.to_mesh(me)
    accum.from_mesh(me)
    bpy.data.meshes.remove(me)
    return time.time() - t0, len(accum.faces)


d = bench_direct()
print(f"direct   {N} boxes: {d[0]:.1f}s faces={d[1]}", flush=True)
c = bench_chunked(250)
print(f"chunked  {N} boxes: {c[0]:.1f}s faces={c[1]}", flush=True)
