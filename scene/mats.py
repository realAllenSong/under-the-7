"""Materials. World-space box mapping, so nothing needs UVs and dirt never repeats per object."""

import bpy, os, paths

TEX = paths.TEXTURES


class N:
    def __init__(s, name):
        s.m = bpy.data.materials.new(name)
        s.m.use_nodes = True
        s.t = s.m.node_tree
        s.b = s.t.nodes["Principled BSDF"]
        s.g = s.t.nodes.new("ShaderNodeNewGeometry").outputs["Position"]

    def new(s, k, **a):
        n = s.t.nodes.new(k)
        for q, v in a.items():
            setattr(n, q, v)
        return n

    def link(s, a, b):
        s.t.links.new(a, b)

    def put(s, n, i, v):
        if isinstance(v, bpy.types.NodeSocket):
            s.link(v, n.inputs[i])
        elif v is not None:
            n.inputs[i].default_value = v

    def math(s, op, a, b=None, c=None, clamp=False):
        n = s.new("ShaderNodeMath", operation=op, use_clamp=clamp)
        [s.put(n, i, v) for i, v in enumerate((a, b, c)) if v is not None]
        return n.outputs[0]

    def mix(s, f, a, b, mode="MIX"):
        n = s.new("ShaderNodeMix", data_type="RGBA", blend_type=mode)
        s.put(n, 0, f)
        s.put(n, 6, a)
        s.put(n, 7, b)
        return n.outputs[2]

    def fmix(s, f, a, b):
        n = s.new("ShaderNodeMix")
        s.put(n, 0, f)
        s.put(n, 2, a)
        s.put(n, 3, b)
        return n.outputs[0]

    def ramp(s, v, lo, hi, a=0.0, b=1.0):
        n = s.new("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
        [s.put(n, i, x) for i, x in enumerate((v, lo, hi, a, b))]
        return n.outputs[0]

    def xyz(s):
        n = s.new("ShaderNodeSeparateXYZ")
        s.link(s.g, n.inputs[0])
        return n.outputs

    def noise(s, scale, detail=6, rough=0.6, stretch=(1, 1, 1), off=(0, 0, 0)):
        p = s.new("ShaderNodeMapping")
        s.link(s.g, p.inputs[0])
        p.inputs[3].default_value = stretch
        p.inputs[1].default_value = off
        n = s.new("ShaderNodeTexNoise")
        s.link(p.outputs[0], n.inputs["Vector"])
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = rough
        return n.outputs[0]

    def img(s, tex, kind, size, color=False):
        """flat projection picked by the WORLD normal: ground takes (x, y), any upright face takes (x + y, z). (Blender's own box
        projection picks by the object's normal, so on a wall turned 90 degrees it smears the picture sideways.)"""
        f = [p for p in os.listdir(f"{TEX}/{tex}") if p.startswith(kind + ".")][0]
        if not hasattr(s, "uvw"):
            q = s.new("ShaderNodeSeparateXYZ")
            s.link(s.t.nodes["Geometry"].outputs["True Normal"], q.inputs[0])
            up = s.math("GREATER_THAN", s.math("ABSOLUTE", q.outputs[2]), 0.6)
            x, y, z = s.xyz()
            c = s.new("ShaderNodeCombineXYZ")
            s.put(c, 0, s.fmix(up, s.math("ADD", x, y), x))
            s.put(c, 1, s.fmix(up, z, y))
            s.uvw = c.outputs[0]
        p = s.new("ShaderNodeMapping")
        s.link(s.uvw, p.inputs[0])
        p.inputs[3].default_value = (1 / size,) * 3
        n = s.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(f"{TEX}/{tex}/{f}", check_existing=True)
        n.image.colorspace_settings.name = "sRGB" if color else "Non-Color"
        s.link(p.outputs[0], n.inputs[0])
        return n.outputs[0]

    def bump(s, h, strength=0.4, dist=0.01, nrm=None):
        n = s.new("ShaderNodeBump")
        s.put(n, "Height", h)
        s.put(n, "Strength", strength)
        s.put(n, "Distance", dist)
        s.put(n, "Normal", nrm)
        return n.outputs[0]

    def set(s, **k):
        names = dict(
            col="Base Color",
            rough="Roughness",
            metal="Metallic",
            nrm="Normal",
            coat="Coat Weight",
            crough="Coat Roughness",
            cnrm="Coat Normal",
            spec="Specular IOR Level",
            emit="Emission Color",
            power="Emission Strength",
            trans="Transmission Weight",
            ior="IOR",
            alpha="Alpha",
        )
        for q, v in k.items():
            s.put(s.b, names[q], v)
        return s.m


def rgb(h):
    c = [int(h[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c) + (1,)


def steel(wear=0.0):
    """old green paint over rust: rust creeps from seams and drips down; soot on top"""
    n = N("steel")
    d = n.img("rusty_painted_metal", "Diffuse", 2.2, True)
    r = n.img("rusty_painted_metal", "Rough", 2.2)
    h = n.img("rusty_painted_metal", "Displacement", 2.2)
    zz = n.xyz()[2]
    patch = n.noise(0.23, 3, 0.5, off=(11, 4, 2))
    wetz = n.ramp(
        n.math("PINGPONG", n.math("SUBTRACT", zz, 0.22), 0.45), 0.0, 0.16, 0.055, 0.0
    )  # whole stretches keep their paint; it goes first where water sits, on the flanges
    hs = n.new("ShaderNodeSeparateColor")
    n.link(d, hs.inputs[0])
    redness = n.math("SUBTRACT", hs.outputs[0], hs.outputs[2])
    rust = n.ramp(redness, 0.06, 0.22)
    big = n.noise(0.9, 8, 0.65)
    drip = n.noise(1.0, 6, 0.6, (6, 6, 0.35))
    where = n.ramp(n.math("ADD", n.math("MULTIPLY", big, 0.6), n.math("MULTIPLY", drip, 0.5)), 0.50, 0.68)
    paint = n.mix(n.noise(3.1, 5), rgb("33504a"), rgb("4a6a60"))
    paint = n.mix(n.ramp(drip, 0.45, 0.75, 0, 0.55), paint, rgb("20302e"))
    col = n.mix(
        n.math("MULTIPLY", rust, n.math("MULTIPLY", n.fmix(where, 0.12, 1.0), n.ramp(patch, 0.40, 0.62, 0.15, 0.8))),
        paint,
        n.mix(0.5, d, rgb("5a2f1c"), "MULTIPLY"),
    )
    ch = n.math(
        "ADD",
        n.noise(2.6, 9, 0.68, off=(5, 1, 8)),
        n.math("ADD", n.math("MULTIPLY", n.math("SUBTRACT", patch, 0.60), 0.55), wetz),
    )
    chip = n.ramp(ch, 0.585, 0.60)
    edge = n.math(
        "SUBTRACT", n.ramp(ch, 0.565, 0.58), chip, clamp=True
    )  # paint that let go: bare rust inside, red lead round the rim
    col = n.mix(n.math("MULTIPLY", chip, 0.9), col, n.mix(n.noise(14, 5), rgb("2a1a14"), rgb("4e3020")))
    col = n.mix(n.math("MULTIPLY", edge, 0.7), col, rgb("5c4234"))
    run = n.noise(1.6, 4, 0.55, (7, 7, 0.16), (3, 0, 0))
    col = n.mix(
        n.math(
            "MULTIPLY",
            n.ramp(run, 0.56 - 0.08 * wear, 0.70 - 0.05 * wear, 0, 0.55 + 0.3 * wear),
            n.ramp(patch, 0.42 - 0.12 * wear, 0.62 - 0.08 * wear),
        ),
        col,
        rgb("33231a"),
    )
    col = n.mix(
        n.ramp(
            n.noise(1.9, 4, 0.55, (6, 6, 0.2), (0, 8, 0)), 0.62 - 0.08 * wear, 0.74 - 0.06 * wear, 0, 0.30 + 0.25 * wear
        ),
        col,
        rgb("8b9188"),
    )
    return n.set(
        col=col,
        rough=n.fmix(n.math("MAXIMUM", where, chip), 0.42, 0.80),
        nrm=n.bump(n.math("MULTIPLY", chip, -1.0), 0.6, 0.003, n.bump(h, 0.5, 0.006)),
        coat=n.fmix(chip, 0.25, 0.0),
        crough=0.18,
    )


DROPS, STEAM = [], []


def set_time(t):
    """drips off the structure: every source rings again after its own period; steam drifts"""
    for v, per, ph in DROPS:
        v.outputs[0].default_value = (t + ph) % per
    for w in STEAM:
        w.inputs["W"].default_value = t * 0.35


def rings(n, pts):
    """sum of travelling ring waves, height in arbitrary units"""
    x, y, z = n.xyz()
    tot = None
    for px, py, per, ph in pts:
        v = n.new("ShaderNodeValue")
        v.outputs[0].default_value = 0.35
        DROPS.append((v, per, ph))
        t = v.outputs[0]
        d = n.math(
            "ADD",
            n.math(
                "SQRT",
                n.math(
                    "ADD",
                    n.math("POWER", n.math("SUBTRACT", x, px), 2.0),
                    n.math("POWER", n.math("SUBTRACT", y, py), 2.0),
                ),
            ),
            n.math("MULTIPLY", n.noise(5, 3), 0.035),
        )
        u = n.math("SUBTRACT", d, n.math("MULTIPLY", t, 0.34))
        env = n.math(
            "MULTIPLY",
            n.math("EXPONENT", n.math("MULTIPLY", n.math("MULTIPLY", u, u), -420.0)),
            n.math("EXPONENT", n.math("MULTIPLY", t, -2.6)),
        )
        h = n.math("MULTIPLY", n.math("SINE", n.math("MULTIPLY", u, 150.0)), env)
        tot = h if tot is None else n.math("ADD", tot, h)
    return tot


RINGS = []


def road(wet=1.0):
    """asphalt with patches, cracks, tar seams, oil and shallow standing water; lane paint worn by tyres"""
    n = N("road")
    x, y, z = n.xyz()
    sel = n.ramp(n.noise(0.11, 3), 0.42, 0.60)
    a = n.mix(sel, n.img("asphalt_02", "Diffuse", 3.0, True), n.img("worn_asphalt", "Diffuse", 2.0, True))
    h = n.fmix(sel, n.img("asphalt_02", "Displacement", 3.0), n.img("worn_asphalt", "Displacement", 2.0))

    # aggregate: 9 mm and 4 mm stones, each with its own height and shade, so every stone catches light by itself
    def stones(scale):
        v = n.new("ShaderNodeTexVoronoi")
        n.link(n.g, v.inputs["Vector"])
        v.inputs["Scale"].default_value = scale
        q = n.new("ShaderNodeSeparateColor")
        n.link(v.outputs["Color"], q.inputs[0])
        return n.math(
            "MULTIPLY",
            n.ramp(v.outputs["Distance"], 0.25, 0.62, 1, 0),
            n.math("ADD", 0.35, n.math("MULTIPLY", q.outputs[0], 0.65)),
        ), q.outputs[1]

    g1, c1 = stones(110)
    g2, c2 = stones(240)
    grain = n.math("ADD", n.math("MULTIPLY", g1, 0.65), n.math("MULTIPLY", g2, 0.35))
    # utility cuts: rectangles of newer, darker asphalt with a tar seam round them
    vor = n.new("ShaderNodeTexVoronoi", voronoi_dimensions="2D", distance="CHEBYCHEV")
    mp = n.new("ShaderNodeMapping")
    n.link(n.g, mp.inputs[0])
    mp.inputs[3].default_value = (0.30, 0.13, 1)
    n.link(mp.outputs[0], vor.inputs["Vector"])
    vor.inputs["Scale"].default_value = 1.0
    vor.inputs["Randomness"].default_value = 0.8
    d = vor.outputs["Distance"]
    pick = n.new("ShaderNodeSeparateColor")
    n.link(vor.outputs["Color"], pick.inputs[0])
    isp = n.math("GREATER_THAN", pick.outputs[0], 0.45)
    cut = n.math("MULTIPLY", n.math("LESS_THAN", d, 0.30), isp)
    seam = n.math(
        "MULTIPLY",
        n.math(
            "LESS_THAN",
            n.math("ABSOLUTE", n.math("SUBTRACT", d, n.math("ADD", 0.30, n.math("MULTIPLY", n.noise(3, 3), 0.012)))),
            0.012,
        ),
        isp,
    )
    cr = n.new("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE")
    w = n.new("ShaderNodeVectorMath", operation="ADD")
    n.link(n.g, w.inputs[0])
    nn = n.new("ShaderNodeTexNoise")
    n.link(n.g, nn.inputs["Vector"])
    nn.inputs["Scale"].default_value = 1.7
    nn.inputs["Detail"].default_value = 8
    n.link(nn.outputs["Color"], w.inputs[1])
    n.link(w.outputs[0], cr.inputs["Vector"])
    cr.inputs["Scale"].default_value = 0.42
    crack = n.math(
        "MULTIPLY", n.ramp(cr.outputs[0], 0.004, 0.012, 1, 0), n.ramp(n.noise(0.35, 3, off=(9, 2, 0)), 0.46, 0.56)
    )
    a = n.mix(n.math("MULTIPLY", cut, 0.5), a, (0.022, 0.023, 0.026, 1))
    a = n.mix(n.math("MAXIMUM", seam, n.math("MULTIPLY", crack, 0.9)), a, (0.004, 0.004, 0.005, 1))
    a = n.mix(n.ramp(n.noise(1.1, 7, 0.7), 0.55, 0.75, 0, 0.45), a, (0.012, 0.011, 0.010, 1))
    a = n.mix(n.math("MULTIPLY", n.ramp(c1, 0.72, 0.95), n.ramp(grain, 0.35, 0.7, 0, 0.5)), a, (0.20, 0.19, 0.18, 1))
    wear = n.noise(5, 9, 0.72)
    ax = n.math("ABSOLUTE", x)
    cy = n.math("ABSOLUTE", n.math("SUBTRACT", ax, 0.17))
    yl = n.math("MULTIPLY", n.math("LESS_THAN", cy, 0.055), n.math("GREATER_THAN", y, 11.5))
    bar = n.math("LESS_THAN", n.math("PINGPONG", n.math("ADD", x, 50.0), 0.61), 0.30)
    zeb = n.math("MULTIPLY", bar, n.math("MULTIPLY", n.math("GREATER_THAN", y, 5.6), n.math("LESS_THAN", y, 8.9)))
    zeb2 = n.math(
        "MULTIPLY",
        n.math("LESS_THAN", n.math("PINGPONG", n.math("ADD", y, 50.0), 0.61), 0.30),
        n.math("MULTIPLY", n.math("GREATER_THAN", ax, 7.6), n.math("LESS_THAN", ax, 10.6)),
    )
    zeb = n.math("MAXIMUM", zeb, zeb2)
    stop = n.math(
        "MULTIPLY",
        n.math("LESS_THAN", ax, 6.5),
        n.math("MULTIPLY", n.math("GREATER_THAN", y, 10.3), n.math("LESS_THAN", y, 10.75)),
    )
    keep = n.math(
        "MULTIPLY",
        n.ramp(wear, 0.40, 0.50),
        n.math("MULTIPLY", n.ramp(h, 0.25, 0.5, 0.25, 1), n.math("SUBTRACT", 1.0, n.math("MAXIMUM", cut, crack))),
    )
    low = n.noise(0.42, 6, 0.56, (1.4, 0.6, 1))
    inx = n.math("MULTIPLY", n.math("GREATER_THAN", y, -2.0), n.math("LESS_THAN", y, 9.2))
    gut = n.fmix(
        inx,
        n.ramp(ax, 5.3, 6.5, 0, 0.26),
        n.math(
            "MULTIPLY",
            n.math("GREATER_THAN", ax, 6.6),
            n.ramp(n.math("ABSOLUTE", n.math("SUBTRACT", y, 3.6)), 4.4, 5.5, 0, 0.26),
        ),
    )
    rut = n.math("MULTIPLY", n.ramp(n.math("ABSOLUTE", n.math("SUBTRACT", ax, 2.6)), 0, 0.8, 1, 0), 0.05)
    lvl = n.math(
        "ADD",
        n.math("ADD", low, gut),
        n.math(
            "ADD",
            rut,
            n.math(
                "ADD",
                n.math("MULTIPLY", n.math("SUBTRACT", h, 0.5), -0.22),
                n.math("MULTIPLY", n.math("SUBTRACT", grain, 0.5), -0.06),
            ),
        ),
    )
    pud = n.ramp(lvl, 0.545, 0.635, 0.0, wet)
    a = n.mix(n.ramp(lvl, 0.30, 0.60, 0.58 * wet, 0.80 * wet), a, (0.007, 0.0075, 0.008, 1))
    a = n.mix(n.math("MULTIPLY", yl, keep), a, rgb("8a641c"))
    a = n.mix(n.math("MULTIPLY", n.math("MAXIMUM", zeb, stop), n.math("MULTIPLY", keep, 0.85)), a, rgb("a3a199"))
    a = n.mix(n.math("MULTIPLY", pud, 0.7), a, (0.007, 0.0075, 0.008, 1))
    rip = n.math("MULTIPLY", n.noise(7, 2, 0.5), 0.5)
    if RINGS:
        rip = n.math("ADD", rip, n.math("MULTIPLY", rings(n, RINGS), 3.0))
    hh = n.math("ADD", h, n.math("ADD", n.math("MULTIPLY", grain, 0.55), n.math("MULTIPLY", crack, -0.7)))
    dry = n.math("MULTIPLY", n.ramp(n.noise(0.38, 7, 0.62, off=(3, 6, 0)), 0.48, 0.66), n.ramp(h, 0.35, 0.7, 0.4, 1))
    rough = (
        n.fmix(pud, n.math("ADD", n.ramp(n.noise(1.4, 6), 0.3, 0.7, 0.10, 0.26), n.math("MULTIPLY", dry, 0.22)), 0.015)
        if wet
        else 0.82
    )
    return n.set(
        col=a,
        rough=rough,
        spec=0.5,
        nrm=n.bump(rip, n.math("MULTIPLY", pud, 0.04), 0.01, n.bump(hh, n.fmix(pud, 1.0, 0.03), 0.010)),
    )


def walk():
    n = N("walk")
    x, y, z = n.xyz()
    d = n.img("concrete_pavement", "Diffuse", 1.8, True)
    h = n.img("concrete_pavement", "Displacement", 1.8)
    v = n.ramp(n.noise(0.6, 7), 0.35, 0.65)
    j = n.math("LESS_THAN", n.math("PINGPONG", n.math("ADD", y, 100), 0.76), 0.008)
    k = n.math("LESS_THAN", n.math("PINGPONG", n.math("ADD", x, 100), 0.76), 0.008)
    g = n.math("MAXIMUM", j, k)
    gum = n.ramp(n.noise(11, 2), 0.72, 0.75)
    c = n.mix(n.fmix(v, 0.35, 0.70), d, (0.02, 0.021, 0.022, 1))
    c = n.mix(n.math("MULTIPLY", gum, 0.6), c, (0.01, 0.01, 0.01, 1))
    vs = n.new("ShaderNodeTexWhiteNoise")
    cb = n.new("ShaderNodeCombineXYZ")
    n.put(cb, 0, n.math("FLOOR", n.math("DIVIDE", n.math("ADD", x, 100.76), 1.52)))
    n.put(cb, 1, n.math("FLOOR", n.math("DIVIDE", n.math("ADD", y, 100.76), 1.52)))
    n.link(cb.outputs[0], vs.inputs[0])
    c = n.mix(n.math("MULTIPLY", vs.outputs[0], 0.5), c, (0.13, 0.125, 0.115, 1))  # every flag its own age
    spot = n.ramp(n.noise(27, 1, 0.3, off=(4, 4, 0)), 0.74, 0.76)
    c = n.mix(n.math("MULTIPLY", spot, 0.85), c, (0.008, 0.008, 0.009, 1))
    sp2 = n.math("MULTIPLY", n.ramp(n.noise(1.3, 8, 0.72, off=(2, 9, 0)), 0.56, 0.70), 0.6)
    c = n.mix(sp2, c, (0.018, 0.016, 0.013, 1))
    c = n.mix(g, c, (0.006, 0.006, 0.006, 1))
    pud = n.ramp(n.noise(0.7, 4), 0.60, 0.63)
    return n.set(
        col=c,
        rough=n.fmix(pud, n.fmix(v, 0.45, 0.22), 0.03),
        nrm=n.bump(n.math("SUBTRACT", h, g), n.fmix(pud, 0.5, 0.05), 0.01),
    )


def tex(*a, **k):
    return _c(("t", a, tuple(k.items())), lambda: _tex(*a, **k))


def _tex(name, t, size, tint=None, k=0.5, rough=None, dirt=0.5, metal=0):
    n = N(name)
    d = n.img(t, "Diffuse", size, True)
    z = n.xyz()[2]
    if tint:
        d = n.mix(k, d, tint)
    s = n.noise(1.0, 7, 0.65, (4, 4, 0.4))
    d = n.mix(n.math("MULTIPLY", n.ramp(s, 0.45, 0.75), dirt), d, (0.012, 0.011, 0.010, 1))
    d = n.mix(n.ramp(z, 0.0, 1.1, 0.6 * dirt, 0), d, (0.014, 0.013, 0.012, 1))
    if "brick" in t:  # lime bloom, repointed patches, drips under the sills
        xx, yy, zz = n.xyz()
        u = n.math("ADD", xx, yy)
        fl = n.math("MODULO", n.math("ADD", n.math("SUBTRACT", zz, 4.3), 30.0), 3.0)
        dr = n.math("MULTIPLY", n.ramp(fl, 1.2, 2.95), n.ramp(n.noise(2.2, 3, 0.5, (3, 3, 0.12)), 0.52, 0.68))
        d = n.mix(n.math("MULTIPLY", dr, 0.55), d, (0.016, 0.014, 0.013, 1))
        ef = n.math(
            "MULTIPLY", n.ramp(n.noise(0.55, 5, 0.6), 0.52, 0.70), n.ramp(n.noise(6, 8, 0.7, (1, 1, 0.35)), 0.42, 0.66)
        )
        d = n.mix(n.math("MULTIPLY", ef, 0.42), d, (0.34, 0.31, 0.28, 1))
        d = n.mix(
            n.math("MULTIPLY", n.math("GREATER_THAN", n.noise(0.33, 1, 0.3, off=(7, 3, 1)), 0.60), 0.35),
            d,
            (0.20, 0.15, 0.125, 1),
        )
    return n.set(
        col=d,
        rough=rough or n.img(t, "Rough", size),
        nrm=n.bump(n.img(t, "Displacement", size), 0.5, 0.012),
        metal=metal,
    )


_C = {}


def _c(key, f):
    if key not in _C:
        _C[key] = f()
    return _C[key]


def flat(name, c, rough=0.5, metal=0.0, coat=0.0):
    return _c(("f", c, rough, metal, coat), lambda: N(name).set(col=c, rough=rough, metal=metal, coat=coat))


def goods(name, c):
    """packets with something printed on them: blocks of a second and third colour that change from packet to packet"""

    def mk():
        n = N(name)
        a = n.noise(9, 0, 0.5, (1, 0.2, 1))
        b = n.noise(23, 1, 0.5, (1, 0.2, 1.6), (3, 1, 7))
        d = n.mix(n.ramp(a, 0.52, 0.56), c, tuple(min(1, 0.25 + v * 0.8) for v in (c[2], c[0], c[1])) + (1,))
        d = n.mix(n.ramp(b, 0.58, 0.61, 0, 0.85), d, (0.75, 0.73, 0.66, 1))
        return n.set(col=n.mix(n.ramp(b, 0.36, 0.39, 0.8, 0), d, (0.03, 0.03, 0.035, 1)), rough=0.38)

    return _c(("goods", c), mk)


def paper(name, c):
    """a thin sheet: lit from behind it glows"""

    def mk():
        n = N(name)
        n.set(col=c, rough=0.6)
        t = n.new("ShaderNodeBsdfTranslucent")
        t.inputs[0].default_value = tuple(v * 0.8 for v in c[:3]) + (1,)
        x = n.new("ShaderNodeMixShader")
        x.inputs[0].default_value = 0.5
        o = next(q for q in n.t.nodes if q.type == "OUTPUT_MATERIAL")
        n.link(n.b.outputs[0], x.inputs[1])
        n.link(t.outputs[0], x.inputs[2])
        n.link(x.outputs[0], o.inputs[0])
        return n.m

    return _c(("paper", c), mk)


def glow(name, c, p):
    return _c(("g", c, p), lambda: N(name).set(col=(0, 0, 0, 1), emit=c, power=p))


def glass():
    return _c("glass", lambda: N("glass").set(col=(0.9, 0.95, 0.95, 1), rough=0.02, trans=1.0, ior=1.45))
