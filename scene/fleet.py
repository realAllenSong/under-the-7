"""Real car and street models (Objaverse / Sketchfab, CC-BY, see CREDITS.md), brought to one convention.
Run as a script it builds library.blend from the downloaded .glb files; imported, it places them.
Cars: nose to -y, true length in metres, wheels on z = 0, one mesh each, so a street full of them costs one copy per model."""

import bpy, sys, os, json, math, random
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths

LIB = paths.LIBRARY
#        nose, metres, tall body?, paintable
CARS = dict(
    tucson=("-y", 4.48, 1, 1),
    q7=("-y", 5.05, 1, 1),
    suburban=("-x", 5.70, 1, 1),
    sentra=("-x", 4.63, 0, 1),
    impala=("-y", 5.09, 0, 1),
    accord=("+x", 4.88, 0, 0),
    taxi=("-y", 5.39, 0, 0),
    sprinter=("-y", 5.93, 2, 0),
    civic=("-x", 4.63, 0, 1),
    lexus=("-y", 4.96, 0, 1),
    x5=("-y", 4.92, 1, 1),
    saab=("-y", 4.81, 0, 1),
)
TURN = {"-y": 0, "+y": 180, "-x": 90, "+x": -90}


def imp(k):
    B = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=f"{paths.MODELS}/{k}.glb")
    bpy.context.view_layer.update()
    return [o for o in set(bpy.data.objects) - B]


def join(O, name):
    """bake transforms and join; returns the mesh"""
    O = [o for o in O if o.type == "MESH" and len(o.data.polygons)]
    for o in O:
        w = o.matrix_world.copy()
        o.data = o.data.copy()
        o.parent = None
        o.data.transform(w)
        o.matrix_world = Matrix()
        [o.data.flip_normals() for _ in (1,) if w.determinant() < 0]
    bpy.ops.object.select_all(action="DESELECT")
    for o in O:
        o.select_set(True)
    bpy.context.view_layer.objects.active = O[0]
    if len(O) > 1:
        bpy.ops.object.join()
    me = O[0].data
    me.name = name
    me.use_fake_user = True
    return me, O[0]


def box(me):
    V = [v.co for v in me.vertices]
    return Vector(map(min, zip(*V))), Vector(map(max, zip(*V)))


def bsdf(m):
    return next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if m and m.use_nodes else None


def wet(m, s=0.55):
    """beads of rain on a panel: only the highlights notice"""
    b = bsdf(m)
    nt = m.node_tree
    if not b or b.inputs["Normal"].is_linked:
        return
    c = nt.nodes.new("ShaderNodeTexCoord")
    v = nt.nodes.new("ShaderNodeTexVoronoi")
    v.inputs["Scale"].default_value = 62
    r = nt.nodes.new("ShaderNodeMapRange")
    r.inputs[1].default_value = 0.0
    r.inputs[2].default_value = 0.32
    r.inputs[3].default_value = 1
    r.inputs[4].default_value = 0
    u = nt.nodes.new("ShaderNodeBump")
    u.inputs["Strength"].default_value = s
    u.inputs["Distance"].default_value = 0.002
    L = nt.links.new
    L(c.outputs["Object"], v.inputs["Vector"])
    L(v.outputs["Distance"], r.inputs[0])
    L(r.outputs[0], u.inputs["Height"])
    L(u.outputs[0], b.inputs["Normal"])


def paint(name, col, metal):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = bsdf(m)
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = 0.36
    b.inputs["Coat Weight"].default_value = 1
    b.inputs["Coat Roughness"].default_value = 0.05
    wet(m)
    nt = m.node_tree
    N = nt.nodes.new
    L = nt.links.new
    tc = N("ShaderNodeTexCoord")
    sp = N("ShaderNodeSeparateXYZ")
    L(tc.outputs["Object"], sp.inputs[0])
    no = N("ShaderNodeTexNoise")
    no.inputs["Scale"].default_value = 3.2
    no.inputs["Detail"].default_value = 9
    no.inputs["Roughness"].default_value = 0.7
    L(tc.outputs["Object"], no.inputs["Vector"])
    mr = N("ShaderNodeMapRange")
    mr.inputs[1].default_value = 1.05
    mr.inputs[2].default_value = 0.2
    mr.inputs[3].default_value = 0.10
    mr.inputs[4].default_value = 1.0
    L(sp.outputs[2], mr.inputs[0])
    r1 = N("ShaderNodeMapRange")
    r1.inputs[1].default_value = 0.32
    r1.inputs[2].default_value = 0.72
    L(no.outputs[0], r1.inputs[0])
    mu = N("ShaderNodeMath")
    mu.operation = "MULTIPLY"
    mu.use_clamp = True
    L(mr.outputs[0], mu.inputs[0])
    L(r1.outputs[0], mu.inputs[1])  # road spray, thick on the sills
    mx = N("ShaderNodeMix")
    mx.data_type = "RGBA"
    mx.inputs[6].default_value = (*col, 1)
    mx.inputs[7].default_value = (0.075, 0.066, 0.056, 1)
    L(mu.outputs[0], mx.inputs[0])
    L(mx.outputs[2], b.inputs["Base Color"])
    q = N("ShaderNodeMapRange")
    q.inputs[3].default_value = 0.36
    q.inputs[4].default_value = 0.75
    L(mu.outputs[0], q.inputs[0])
    L(q.outputs[0], b.inputs["Roughness"])
    c = N("ShaderNodeMapRange")
    c.inputs[3].default_value = 1
    c.inputs[4].default_value = 0.1
    L(mu.outputs[0], c.inputs[0])
    L(c.outputs[0], b.inputs["Coat Weight"])
    return m


def grime(m):
    """brake dust and road film on bare metal parts below the sill line; higher trim stays bright"""
    b = bsdf(m)
    nt = m.node_tree
    if not b or b.inputs["Base Color"].is_linked:
        return
    N = nt.nodes.new
    L = nt.links.new
    c = N("ShaderNodeTexCoord")
    sp = N("ShaderNodeSeparateXYZ")
    L(c.outputs["Object"], sp.inputs[0])
    h = N("ShaderNodeMapRange")
    h.inputs[1].default_value = 0.95
    h.inputs[2].default_value = 0.55
    L(sp.outputs[2], h.inputs[0])
    no = N("ShaderNodeTexNoise")
    no.inputs["Scale"].default_value = 9
    no.inputs["Detail"].default_value = 8
    L(c.outputs["Object"], no.inputs["Vector"])
    r = N("ShaderNodeMapRange")
    r.inputs[1].default_value = 0.3
    r.inputs[2].default_value = 0.7
    r.inputs[3].default_value = 0.55
    r.inputs[4].default_value = 0.95
    L(no.outputs[0], r.inputs[0])
    u = N("ShaderNodeMath")
    u.operation = "MULTIPLY"
    L(h.outputs[0], u.inputs[0])
    L(r.outputs[0], u.inputs[1])
    x = N("ShaderNodeMix")
    x.data_type = "RGBA"
    x.inputs[6].default_value = b.inputs["Base Color"].default_value
    x.inputs[7].default_value = (0.05, 0.043, 0.036, 1)
    L(u.outputs[0], x.inputs[0])
    L(x.outputs[2], b.inputs["Base Color"])
    for k, hi in (("Roughness", 0.7), ("Metallic", 0.1)):
        if not b.inputs[k].is_linked:
            q = N("ShaderNodeMapRange")
            q.inputs[3].default_value = b.inputs[k].default_value
            q.inputs[4].default_value = hi
            L(u.outputs[0], q.inputs[0])
            L(q.outputs[0], b.inputs[k])


LAMPY = ("light", "lamp", "hl_", "tl_", "phare", "blink", "refraction", "red", "orange", "emiter", "kuning", "belakang")


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for k, (nose, long, tall, canpaint) in CARS.items():
        O = imp(k)
        O = [o for o in O if not (o.type == "MESH" and k == "impala" and max(o.dimensions) > 30)]
        me, ob = join(O, "car_" + k)
        me.transform(Matrix.Rotation(math.radians(TURN[nose]), 4, "Z"))
        lo, hi = box(me)
        s = long / (hi.y - lo.y)
        me.transform(Matrix.Scale(s, 4) @ Matrix.Translation((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z)))
        lo, hi = box(me)
        if (
            len(me.polygons) > 130000 and k != "sentra"
        ):  # six of them held two thirds of the scene's triangles, parked 15 m away
            bpy.context.view_layer.objects.active = ob
            ob.select_set(True)
            bpy.ops.mesh.customdata_custom_splitnormals_clear()
            import bmesh

            bm = bmesh.new()
            bm.from_mesh(me)
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0002)
            bm.to_mesh(me)
            bm.free()
            d = ob.modifiers.new("d", "DECIMATE")
            d.ratio = 120000 / len(me.polygons)
            bpy.ops.object.modifier_apply(modifier="d")
            bpy.ops.object.shade_smooth_by_angle(angle=math.radians(32))
            me = ob.data
        area = [0] * max(1, len(me.materials))
        for p in me.polygons:
            area[p.material_index] += p.area
        tag = []
        for i, m in enumerate(me.materials):
            b = bsdf(m)
            n = (m.name if m else "").lower()
            t = ""
            if b:
                clear = (
                    b.inputs["Alpha"].default_value < 0.95
                    or b.inputs["Transmission Weight"].default_value > 0.2
                    or any(q in n for q in ("glass", "vitre", "kaca"))
                )
                if clear and not any(q in n for q in LAMPY):
                    t = "glass"
                    for q in ("Base Color", "Alpha", "Roughness", "Metallic", "Transmission Weight"):
                        [m.node_tree.links.remove(l) for l in list(b.inputs[q].links)]
                    b.inputs["Base Color"].default_value = (0.008, 0.010, 0.011, 1)
                    b.inputs["Alpha"].default_value = 0.72
                    b.inputs["Roughness"].default_value = 0.03
                    b.inputs["Metallic"].default_value = 0
                    b.inputs["Transmission Weight"].default_value = 0
                    wet(m, 0.16)
                b.inputs["Emission Strength"].default_value = 0
            tag.append(t)
        body = [
            (a, i)
            for i, a in enumerate(area)
            if not tag[i]
            and me.materials[i]
            and not any(
                q in me.materials[i].name.lower()
                for q in ("inter", "bottom", "tire", "tyre", "rubber", "black", "chrom", "sits", "wheel")
            )
        ]
        pi = max(body)[1]
        me["paint"] = pi if canpaint else -1
        if not canpaint and me.materials[pi]:
            b = bsdf(me.materials[pi])
            b.inputs["Coat Weight"].default_value = 0.8
            b.inputs["Coat Roughness"].default_value = 0.05
        bv = BVHTree.FromPolygons([v.co for v in me.vertices], [p.vertices for p in me.polygons])
        W = (hi.x - lo.x) * (0.90 if k != "accord" else 0.88)
        zh, zt = {0: (0.66, 0.86), 1: (0.84, 1.02), 2: (0.86, 1.05)}[tall]
        L = {}
        for nm, z, y, d in (("head", zh, -9, 1), ("tail", zt, 9, -1)):
            h = bv.ray_cast(Vector((W * 0.375, y, z)), Vector((0, d, 0)))
            L[nm] = [W * 0.375, (h[0].y if h[0] else -d * long / 2) - d * 0.012, z]
        me["lamps"] = json.dumps(L)
        bpy.data.objects.remove(ob)
        print(
            "## car",
            k,
            [round(v, 2) for v in hi - lo],
            "paint",
            me.materials[pi].name if me.materials[pi] else None,
            "glass",
            [me.materials[i].name for i, t in enumerate(tag) if t],
            "lamps",
            L,
            "polys",
            len(me.polygons),
            flush=True,
        )

    def prop(name, O, h=None, turn=0, scale=None):
        me, ob = join(O, name)
        me.transform(Matrix.Rotation(math.radians(turn), 4, "Z"))
        lo, hi = box(me)
        s = scale or h / (hi.z - lo.z)
        me.transform(Matrix.Scale(s, 4) @ Matrix.Translation((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z)))
        lo, hi = box(me)
        bpy.data.objects.remove(ob)
        print("## prop", name, [round(v, 2) for v in hi - lo], flush=True)

    prop("bin", imp("bin"), 0.92)
    prop("dryer", imp("dryer"), 1.02, 90)
    for i, o in enumerate(sorted((o for o in imp("cones") if o.type == "MESH"), key=lambda o: o.name)):
        prop(f"cone{i}", [o], None, 0, 1.0)
    H = [o for o in imp("hydrants") if o.type == "MESH"]
    prop("hydrant", [o for o in H if sum((o.matrix_world @ Vector(c)).x for c in o.bound_box) < 0], 0.84)
    for i in bpy.data.images:
        if max(i.size) > 1024:
            q = 1024 / max(i.size)
            i.scale(int(i.size[0] * q), int(i.size[1] * q))
            i.pack()
    for me in bpy.data.meshes:
        me.use_fake_user = me.name[:4] in ("car_", "bin", "drye", "cone", "hydr")
    bpy.ops.wm.save_as_mainfile(filepath=LIB, compress=True)
    print("## saved", os.path.getsize(LIB) // 10**6, "MB", flush=True)


D = {}
PAINTS = []


def load(keep=("car_", "bin", "dryer", "cone20", "hydrant")):
    with bpy.data.libraries.load(LIB, link=False) as (a, b):
        b.meshes = [n for n in a.meshes if n.startswith(keep)]
    for m in b.meshes:
        D[m.name] = m
    for m in {
        q for n, me in D.items() if n.startswith("cone") for q in me.materials if q
    }:  # cones that have lived in the road
        b_ = bsdf(m)
        nt = m.node_tree
        l = b_.inputs["Base Color"].links
        i = nt.nodes.new("ShaderNodeMix")
        i.data_type = "RGBA"
        no = nt.nodes.new("ShaderNodeTexNoise")
        no.inputs["Scale"].default_value = 7
        no.inputs["Detail"].default_value = 8
        rr = nt.nodes.new("ShaderNodeMapRange")
        rr.inputs[1].default_value = 0.35
        rr.inputs[2].default_value = 0.7
        rr.inputs[3].default_value = 0.42
        rr.inputs[4].default_value = 0.95
        gc = nt.nodes.new("ShaderNodeTexCoord")
        nt.links.new(gc.outputs["Object"], no.inputs["Vector"])
        nt.links.new(no.outputs[0], rr.inputs[0])
        nt.links.new(rr.outputs[0], i.inputs[0])
        i.inputs[7].default_value = (0.045, 0.035, 0.028, 1)
        if l:
            nt.links.new(l[0].from_socket, i.inputs[6])
            nt.links.new(i.outputs[2], b_.inputs["Base Color"])
    for i, (c, k) in enumerate(
        (
            ((0.010, 0.011, 0.012), 0.3),
            ((0.62, 0.62, 0.60), 0),
            ((0.30, 0.31, 0.32), 0.85),
            ((0.085, 0.09, 0.095), 0.8),
            ((0.018, 0.035, 0.075), 0.6),
            ((0.14, 0.012, 0.010), 0.3),
            ((0.010, 0.011, 0.012), 0.3),
            ((0.05, 0.055, 0.045), 0.5),
        )
    ):
        PAINTS.append(paint(f"paint{i}", c, k))
    for m in {
        q
        for n, me in D.items()
        if n.startswith("car_")
        for q in me.materials
        if q and any(k in q.name.lower() for k in ("wheel", "metal", "chrome.001", "exhaust", "rim"))
    }:
        grime(m)
    for m in {
        q for q in D["car_sentra"].materials if q and q.name.startswith(("wire_008008136_2", "wire_087224198_18"))
    }:
        bsdf(m).inputs["Base Color"].default_value = (0.07, 0.07, 0.072, 1)
        bsdf(m).inputs["Roughness"].default_value = 0.4


_g = random.Random(77)
_last = [None]


def car(kind, front, back, m, model=None, col=None):
    """kind sedan / suv picks a model that is not the one just used; front/back: glowing material or None"""
    from street import obj, mesh

    P = (
        ("sentra", "impala", "accord", "civic", "lexus", "saab", "accord", "sentra")
        if kind == "sedan"
        else ("tucson", "q7", "suburban", "q7", "tucson", "sprinter")
    )
    k = model or _g.choice([p for p in P if p != _last[0]])
    _last[0] = k
    me = D["car_" + k]
    o = obj(me, m)
    if me["paint"] >= 0:
        s = o.material_slots[me["paint"]]
        s.link = "OBJECT"
        s.material = PAINTS[_g.randrange(len(PAINTS)) if col is None else col]
    L = json.loads(me["lamps"])
    if k not in ("taxi", "saab"):  # plates, front and back
        Y = [v[1] for v in me.bound_box] if hasattr(me, "bound_box") else [c.co.y for c in me.vertices]
        import mats as M, street as S_

        for y, d in ((min(Y), -1), (max(Y), 1)):
            b = S_.Box()
            b.add((0, y + d * 0.006, 0.47), (0.305, 0.012, 0.152))
            obj(b.mesh("plate", M.flat("plate", (0.62, 0.60, 0.52, 1), 0.4)), m)
            cu = bpy.data.curves.new("pl", "FONT")
            cu.body = "".join(_g.choice("ABCDFGHJKLR") for _ in range(3)) + " " + str(_g.randint(1000, 9999))
            cu.font = paths.font("narrow")
            cu.size = 0.092
            cu.align_x = cu.align_y = "CENTER"
            cu.resolution_u = 2
            cu.materials.append(M.flat("plink", (0.02, 0.03, 0.10, 1), 0.5))
            obj(
                cu,
                m
                @ Matrix.Translation((0, y + d * 0.0135, 0.47))
                @ Matrix.Rotation(0 if d < 0 else math.pi, 4, "Z")
                @ Matrix.Rotation(math.pi / 2, 4, "X"),
            )
    for nm, mat, d, w, h in (("head", front, -1, 0.075, 0.045), ("tail", back, 1, 0.13, 0.045)):
        if mat:
            for q in (-1, 1):
                x, y, z = L[nm]
                obj(
                    mesh(
                        "lens",
                        [
                            (q * x + w * math.cos(a * math.pi / 8), y + d * 0.01, z + h * math.sin(a * math.pi / 8))
                            for a in range(16)
                        ],
                        [tuple(range(16))],
                        mat,
                    ),
                    m,
                )
    return L


def put(name, x, y, z=0, a=0, s=1):
    from street import obj

    return obj(D[name], Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(a), 4, "Z") @ Matrix.Scale(s, 4))


if __name__ == "__main__":
    build()
