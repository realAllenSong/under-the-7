"""The car that passes close to the camera gets what parked ones do not need: turning wheels, clean black lacquer, someone at the wheel."""

import bpy, math, bmesh
from mathutils import Matrix, Vector


def islands(me):
    """vertex sets of the connected pieces"""
    up = list(range(len(me.vertices)))

    def find(a):
        while up[a] != a:
            up[a] = up[up[a]]
            a = up[a]
        return a

    for e in me.edges:
        a, b = find(e.vertices[0]), find(e.vertices[1])
        if a != b:
            up[a] = b
    out = {}
    for i in range(len(up)):
        out.setdefault(find(i), []).append(i)
    return list(out.values())


def split(me):
    """(body mesh, [(wheel mesh, axle y, side, radius)]): a piece belongs to a wheel when all of it lies in the wheel's drum"""
    V = [v.co for v in me.vertices]
    hy = max(v.y for v in V)
    hx = max(v.x for v in V)
    low = [v for v in V if v.z < 0.03]
    ax = [sum(v.y for v in low if v.y * s > 0) / max(1, sum(1 for v in low if v.y * s > 0)) for s in (-1, 1)]
    R = {}
    W = {}
    r = 0.405
    for I in islands(me):
        x0, x1 = min(V[i].x for i in I), max(V[i].x for i in I)
        q = 1 if x0 + x1 > 0 else -1
        if min(abs(x0), abs(x1)) < hx * 0.52 or x0 * x1 < 0:
            continue
        for a, y in enumerate(ax):
            if all((V[i].y - y) ** 2 + (V[i].z - r) ** 2 < (r * 1.06) ** 2 for i in I):
                W.setdefault((a, q), set()).update(I)

    def keep(name, S, inv):
        m2 = me.copy()
        m2.name = name
        bm = bmesh.new()
        bm.from_mesh(m2)
        bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if (v.index in S) != inv], context="VERTS")
        bm.to_mesh(m2)
        bm.free()
        return m2

    allw = set().union(*W.values()) if W else set()
    body = keep(me.name + "_body", allw, False)
    out = []
    for (a, q), S in W.items():
        w = keep(me.name + f"_w{a}{q}", S, True)
        zs = [v.co.z for v in w.vertices]
        c = (min(zs) + max(zs)) / 2
        ys = [v.co.y for v in w.vertices]
        cy = (min(ys) + max(ys)) / 2
        w.transform(Matrix.Translation((0, -cy, -c)))
        out.append((w, cy, c))
    return body, out


def dress(car, parent, speed, fps, person):
    """swap the car's mesh for body + wheels; wheels hang on the moving rig and turn as far as the car travels"""
    m = car.matrix_world.copy()
    old = car.data
    body, W = split(old)
    mats = [s.material for s in car.material_slots]
    pi = old["paint"]
    car.data = body
    b = bpy.data.materials.new("lacquer")
    b.use_nodes = True
    p = b.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (0.006, 0.0065, 0.008, 1)
    p.inputs["Roughness"].default_value = 0.22
    p.inputs["Coat Weight"].default_value = 1
    import sys

    p.inputs["Coat Roughness"].default_value = (
        float(sys.argv[sys.argv.index("--coat") + 1]) if "--coat" in sys.argv else 0.02
    )  # a mirror coat shows every wet stone of the road as grit
    import fleet as FL

    k = float(sys.argv[sys.argv.index("--beads") + 1]) if "--beads" in sys.argv else 0.30
    if k:
        FL.wet(b, k)  # beads smear into grit on a moving panel: close shots go without
    s = car.material_slots[pi]
    s.link = "OBJECT"
    s.material = b
    for mt in body.materials:  # windows you can see a head through
        q = FL.bsdf(mt)
        if q and abs(q.inputs["Alpha"].default_value - 0.72) < 0.01:
            q.inputs["Alpha"].default_value = 0.50
    for w, y, r in W:
        o = bpy.data.objects.new("wheel", w)
        bpy.context.scene.collection.objects.link(o)
        o.parent = parent
        o.rotation_mode = "XYZ"
        o.location = parent.matrix_world.inverted() @ (m @ Vector((0, y, r)))
        z = m.to_euler().z
        o.rotation_euler = (0, 0, z)
        sg = 1 if speed * math.cos(z) < 0 else -1
        for f in (0, 600):
            o.rotation_euler.x = sg * abs(speed) * f / fps / r
            o.keyframe_insert("rotation_euler", index=0, frame=f)  # forward is -y: the top of the wheel goes to -y
        for lay in o.animation_data.action.layers:
            for st in lay.strips:
                for cb in st.channelbags:
                    for fc in cb.fcurves:
                        fc.extrapolation = "LINEAR"
                        [setattr(k, "interpolation", "LINEAR") for k in fc.keyframe_points]
    return [(round(y, 2), round(r, 3), len(w.polygons)) for w, y, r in W]
