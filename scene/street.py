"""The street under the elevated line. Metres; the street runs along +y, x is across, z up."""

import bpy, math, random, numpy as np
from mathutils import Matrix, Vector
import mats as M

T, R = Matrix.Translation, Matrix.Rotation
BENT = 14.6
ROW = 7.05
KERB = 6.6
FRONT = 11.2
FAR = 17
SOFFIT = 5.7
COL = {}


def mesh(name, V, F, mat, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in V], [], F)
    me.materials.append(mat)
    me.update()
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    return me


def obj(me, m=Matrix(), name=None):
    o = bpy.data.objects.new(name or me.name, me)
    o.matrix_world = m
    bpy.context.scene.collection.objects.link(o)
    return o


class Box:
    """many boxes in one mesh"""

    def __init__(s):
        s.V, s.F = [], []

    def add(s, c, d, rot=None):
        k = len(s.V)
        for i in range(8):
            v = Vector(
                (d[0] / 2 * (1 if i & 1 else -1), d[1] / 2 * (1 if i & 2 else -1), d[2] / 2 * (1 if i & 4 else -1))
            )
            s.V.append(Vector(c) + (rot @ v if rot else v))
        s.F += [
            tuple(k + j for j in q)
            for q in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5))
        ]
        return s

    def mesh(s, name, mat, bevel=0):
        return mesh(name, s.V, s.F, mat)


def bevel(o, w=0.006, seg=2):
    b = o.modifiers.new("b", "BEVEL")
    b.width = w
    b.segments = seg
    b.limit_method = "ANGLE"
    return o


def rivets(P, N_, mat, r=0.017):
    """domed heads, one mesh: P points, N_ outward normals"""
    V, F = [], []
    ring = 8
    for p, n in zip(P, N_):
        n = Vector(n)
        q = n.to_track_quat("Z", "Y")
        k = len(V)
        for a, h in ((1.0, 0.0), (0.86, 0.45), (0.5, 0.80)):
            V += [
                Vector(p)
                + q
                @ Vector((r * a * math.cos(t * 2 * math.pi / ring), r * a * math.sin(t * 2 * math.pi / ring), r * h))
                for t in range(ring)
            ]
        V.append(Vector(p) + q @ Vector((0, 0, r * 0.92)))
        for j in range(2):
            F += [
                (
                    k + j * ring + t,
                    k + j * ring + (t + 1) % ring,
                    k + (j + 1) * ring + (t + 1) % ring,
                    k + (j + 1) * ring + t,
                )
                for t in range(ring)
            ]
        F += [(k + 2 * ring + t, k + 2 * ring + (t + 1) % ring, k + 3 * ring) for t in range(ring)]
    return mesh("rivets", V, F, mat, True)


def beam(b, x, y0, y1, z0, z1, fl=0.30, rv=None, axis="y", stiff=1.2, tw=0.016):
    """a riveted plate girder: web, four flange angles, cover plates, stiffeners"""
    L = y1 - y0
    c = (y0 + y1) / 2
    h = z1 - z0
    S = (lambda a, l, z: (a, l, z)) if axis == "y" else (lambda a, l, z: (l, a, z))
    b.add(S(x, c, (z0 + z1) / 2), S(tw, L, h))
    for z, s in ((z0, 1), (z1, -1)):
        b.add(S(x, c, z), S(fl, L, 0.028))
        for q in (-1, 1):
            b.add(S(x + q * (tw / 2 + 0.007), c, z + s * 0.075), S(0.014, L, 0.125))
    n = max(2, int(L / stiff))
    for i in range(n + 1):
        y = y0 + 0.04 + i * (L - 0.08) / n
        for q in (-1, 1):
            b.add(S(x + q * (fl * 0.21), y, (z0 + z1) / 2), S(fl * 0.36, 0.014, h - 0.06))
            b.add(S(x + q * 0.02, y + 0.045, (z0 + z1) / 2), S(0.014, 0.09, h - 0.18))
        if rv is not None:
            for z in np.arange(z0 + 0.18, z1 - 0.14, 0.13):
                for q in (-1, 1):
                    rv.append((S(x + q * 0.028, y + 0.05, z), S(q, 0, 0)))
    if rv is not None:
        for y in np.arange(y0 + 0.06, y1 - 0.04, 0.115):
            for q in (-1, 1):
                rv.append((S(x + q * 0.024, y, z0 + 0.095), S(q, 0, 0)))
                rv.append((S(x + q * 0.024, y, z1 - 0.095), S(q, 0, 0)))
                rv.append((S(x + q * fl * 0.33, y, z0 - 0.014), (0, 0, -1)))


def bent(steel, near):
    """two columns with quarter-round brackets and the cross girder between them"""
    b, rv = Box(), [] if near else None
    w = 0.36
    for s in (-1, 1):
        x = s * ROW
        b.add((x, 0, 3.4), (0.018, w, 5.4))
        for q in (-1, 1):
            b.add((x + q * 0.0, q * w / 2, 3.4), (w, 0.024, 5.4))
            b.add((x + q * (0.018), q * (w / 2 - 0.05), 3.4), (0.05, 0.09, 5.4))
            b.add((x + q * w / 2, 0, 3.4), (0.018, w * 0.55, 5.4)) if False else None
            for z in np.arange(0.95, 5.6, 0.30):
                b.add(
                    (x + q * w / 2 * 0.94, 0, z),
                    (0.012, 0.062, 0.40),
                    R(0.95 * (1 if int(z / 0.30) % 2 else -1), 3, "X"),
                )  # lacing bars
            if near:
                for z in np.arange(0.80, 5.9, 0.118):
                    for a in (-0.12, 0.12):
                        rv.append(((x + a, q * (w / 2 + 0.012), z), (0, q, 0)))
        # bracket toward the street: web plus curved flange
        r = 2.15
        n = 22
        V, F = [], []
        for side in (-0.008, 0.008):
            k = len(V)
            for i in range(n + 1):
                t = i / n * math.pi / 2
                V.append((x - s * (0.18 + r - r * math.cos(t)), side, SOFFIT - r + r * math.sin(t)))
                V.append((x - s * 0.18, side, V[-1][2])) if i < n else V.append((x - s * (0.18), side, SOFFIT))
            F += [(k + 2 * i, k + 2 * i + 1, k + 2 * i + 3, k + 2 * i + 2) for i in range(n)]
        k0 = len(b.V)
        b.V += [Vector(v) for v in V]
        b.F += [tuple(k0 + j for j in f) for f in F]
        for i in range(n):
            t = (i + 0.5) / n * math.pi / 2
            b.add(
                (x - s * (0.18 + r - r * math.cos(t)), 0, SOFFIT - r + r * math.sin(t)),
                (0.024, 0.24, r * math.pi / 2 / n * 1.12),
                R(-s * (-t), 3, "Y"),
            )
            if near and i:
                for q in (-1, 1):
                    rv.append(
                        (
                            (
                                x - s * (0.18 + r - r * math.cos(t)) + s * 0.10 * math.cos(t),
                                q * 0.012,
                                SOFFIT - r + r * math.sin(t) + 0.06 * math.sin(t),
                            ),
                            (0, q, 0),
                        )
                    )
    beam(b, 0, -ROW - 1.3, ROW + 1.3, SOFFIT, SOFFIT + 1.05, 0.40, rv, "x", 1.15)
    out = [b.mesh("bent", steel)]
    if near:
        out.append(rivets(*zip(*rv), steel))
    return out


def span(steel, near):
    b, rv = Box(), [] if near else None
    for x in (-ROW + 0.2, -4.6, -1.55, 1.55, 4.6, ROW - 0.2):
        beam(b, x, 0.2, BENT - 0.2, SOFFIT + 0.22, SOFFIT + 1.10, 0.28, rv if abs(x) > 4 else None, "y", 1.35)
    for y in np.arange(2.4, BENT - 1, 3.1):
        for x0, x1 in ((-4.6, -1.55), (1.55, 4.6), (-1.55, 1.55)):
            L = math.hypot(x1 - x0, 0.7)
            a = math.atan2(0.7, x1 - x0)
            for q in (-1, 1):
                b.add(((x0 + x1) / 2, y, SOFFIT + 0.66), (L, 0.07, 0.012), R(q * a, 3, "Y"))
    out = [b.mesh("span", steel)]
    if near and rv:
        out.append(rivets(*zip(*rv), steel, 0.015))
    return out


def ties(wood, rail, steel):
    b, r = Box(), Box()
    g = random.Random(3)
    for y in np.arange(0, BENT, 0.47):
        for x in (-4.6, 0, 4.6):
            b.add(
                (x + g.uniform(-0.03, 0.03), y + g.uniform(-0.02, 0.02), SOFFIT + 1.24),
                (2.62, 0.23, 0.22),
                R(g.uniform(-0.012, 0.012), 3, "Z"),
            )
    for x in (-4.6, 0, 4.6):
        for q in (-0.72, 0.72):
            r.add((x + q, BENT / 2, SOFFIT + 1.44), (0.07, BENT, 0.16))
    for x in (-2.32, 2.32, -6.3, 6.3):  # walkway boards laid across, some gaps
        for y in np.arange(0, BENT, 0.19):
            if g.random() < 0.93:
                b.add(
                    (x, y + g.uniform(-0.01, 0.01), SOFFIT + 1.38 + g.uniform(0, 0.015)),
                    (1.94 if abs(x) < 3 else 0.8, 0.165, 0.05),
                    R(g.uniform(-0.01, 0.01), 3, "Z"),
                )
    for x in (-2.95, -1.7, 1.7, 2.95):
        b.add((x, BENT / 2, SOFFIT + 1.30), (0.10, BENT, 0.12))
    return [b.mesh("ties", wood), r.mesh("rails", rail)]


def signal(housing, dark, lit, off):
    """New York's horizontal hanging signal: three heads side by side"""
    b, v = Box(), Box()
    b.add((0, 0, 0), (1.12, 0.22, 0.37))
    for i in (-1, 0, 1):
        b.add((i * 0.365, -0.12, 0), (0.33, 0.05, 0.33))
    out = [bevel(obj(b.mesh("sig", housing)), 0.02, 3)]
    for i, m in zip((-1, 0, 1), lit):
        V = [
            (i * 0.365 + 0.138 * math.cos(t * math.pi / 16), -0.150 - 0.02 * 0, 0.138 * math.sin(t * math.pi / 16))
            for t in range(32)
        ]
        out.append(obj(mesh("lens", V, [tuple(range(32))[::-1]], m or off)))
        VV, FF = [], []
        for t in range(25):
            a = (-0.18 + 1.36 * t / 24) * math.pi
            d = 0.27 if 0.0 < a < math.pi else 0.27 * max(0.25, 1 - abs(a if a < 0 else a - math.pi) * 1.1)
            VV += [
                (i * 0.365 + 0.152 * math.cos(a), -0.14, 0.152 * math.sin(a)),
                (i * 0.365 + 0.152 * math.cos(a), -0.14 - d, 0.152 * math.sin(a) - 0.02),
            ]
        FF = [(2 * t, 2 * t + 1, 2 * t + 3, 2 * t + 2) for t in range(24)]
        o = obj(mesh("visor", VV, FF, housing, True))
        o.modifiers.new("s", "SOLIDIFY").thickness = 0.004
        out.append(o)
    return out


def kit(name):
    """import one CC0 asset; returns {object name: (mesh, local matrix)} and removes the originals"""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=f"{M.TEX}/{name}/{name}.gltf")
    bpy.context.view_layer.update()
    D = {}
    for o in set(bpy.data.objects) - before:
        if o.type == "MESH":
            D[o.name] = (o.data, o.matrix_world.copy())
        bpy.data.objects.remove(o)
    return D


def place(D, names, m, origin=None, tag=""):
    out = []
    for n in names:
        me, w = D[n]
        o0 = T(-Vector(origin)) if origin else T(-w.translation)
        out.append(obj(me, m @ o0 @ w, tag + n))
    return out
