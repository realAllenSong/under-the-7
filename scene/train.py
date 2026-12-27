"""An eleven-car stainless subway train, IRT size. Built along +y, rail top at z=0, near side is both sides."""

import numpy as np, math, random, mats as M
from street import Box, obj, T, R

CAR = 15.65
HW = 1.33
g = random.Random(11)


def lamps():
    """tubes of different ages: every car its own warmth and strength"""
    n = M.N("tlamp")
    i = n.new("ShaderNodeObjectInfo").outputs["Random"]
    j = n.math("FRACT", n.math("MULTIPLY", i, 7.31))
    return n.set(col=(0, 0, 0, 1), emit=n.mix(i, (1, 0.88, 0.70, 1), (0.90, 0.98, 1, 1)), power=n.fmix(j, 1.3, 2.4))


def film():
    """dirt on the outside of the windows, each pane a little different, thicker in the corners"""
    n = M.N("tfilm")
    n.g = n.new("ShaderNodeTexCoord").outputs["Object"]
    x, y, z = n.xyz()
    w = n.new("ShaderNodeTexWhiteNoise")
    c = n.new("ShaderNodeCombineXYZ")
    n.put(c, 0, n.math("SIGN", x))
    n.put(c, 1, n.math("FLOOR", n.math("DIVIDE", y, 1.27)))
    n.put(c, 2, n.new("ShaderNodeObjectInfo").outputs["Random"])
    n.link(c.outputs[0], w.inputs[0])
    f = n.math(
        "ADD",
        n.math("MULTIPLY", w.outputs[0], 0.22),
        n.math(
            "ADD",
            n.math("MULTIPLY", n.ramp(n.noise(2.2, 6, 0.6, (3, 3, 0.4)), 0.45, 0.72), 0.30),
            n.ramp(z, 1.9, 2.25, 0.22, 0),
        ),
        clamp=True,
    )
    n.set(col=(0.16, 0.145, 0.12, 1), rough=0.7)
    t = n.new("ShaderNodeBsdfTransparent")
    s = n.new("ShaderNodeMixShader")
    n.link(f, s.inputs[0])
    n.link(t.outputs[0], s.inputs[1])
    n.link(n.b.outputs[0], s.inputs[2])
    n.link(s.outputs[0], next(q for q in n.t.nodes if q.type == "OUTPUT_MATERIAL").inputs[0])
    return n.m


def materials():
    n = M.N("steelcar")
    n.g = n.new("ShaderNodeTexCoord").outputs["Object"]
    x, y, z = n.xyz()
    fl = n.math(
        "MULTIPLY", n.ramp(n.math("PINGPONG", z, 0.032), 0.008, 0.024), n.math("LESS_THAN", z, 1.84)
    )  # coordinates ride with the car: grime must not slide along a moving train
    st = n.noise(1, 5, 0.6, (0.4, 0.4, 14))
    run = n.math("MULTIPLY", n.ramp(n.noise(1.5, 5, 0.6, (5, 5, 0.18)), 0.48, 0.68), n.ramp(z, 1.0, 3.2, 0.35, 0.85))
    low = n.ramp(z, 0.9, 1.5, 0.55, 0)  # soot washed down from the roof, brake dust thrown up from below
    ss = n.set(
        col=n.mix(
            n.math("MAXIMUM", run, low),
            n.mix(n.ramp(n.noise(0.8, 6), 0.4, 0.7), (0.42, 0.43, 0.44, 1), (0.25, 0.25, 0.25, 1)),
            (0.075, 0.062, 0.05, 1),
        ),
        metal=n.fmix(n.math("MAXIMUM", run, low), 1.0, 0.35),
        rough=n.math("ADD", n.fmix(st, 0.22, 0.42), n.math("MULTIPLY", run, 0.25)),
        nrm=n.bump(fl, 0.6, 0.012),
    )
    return dict(
        ss=ss,
        film=film(),
        roof=M.flat("troof", (0.10, 0.10, 0.10, 1), 0.6),
        blk=M.flat("tblk", (0.01, 0.01, 0.011, 1), 0.35),
        inn=M.flat("tin", (0.55, 0.54, 0.51, 1), 0.45),
        floor=M.flat("tfl", (0.05, 0.05, 0.055, 1), 0.4),
        seat=M.flat("tseat", (0.03, 0.08, 0.22, 1), 0.35),
        lamp=lamps(),
        pole=M.flat("tpole", (0.6, 0.6, 0.6, 1), 0.15, 1.0),
        glass=M.N("tglass").set(col=(0.75, 0.8, 0.8, 1), rough=0.03, trans=1.0, ior=1.38),
        red=M.glow("tred", (1, 0.02, 0.01, 1), 10),
        dest=M.glow("tdest", (1, 0.25, 0.02, 1), 5),
        ad=[M.flat("ad", M.rgb(c), 0.4) for c in ("c9b27a", "7f9fb8", "b0584a", "d8d8d0", "5a7d5e")],
    )


def car(mt, lead=False):
    """list of (mesh, bevel) for one car, centred on y=0"""
    B = {k: Box() for k in ("ss", "roof", "blk", "inn", "floor", "seat", "lamp", "pole", "glass", "red", "film")}
    L = CAR - 0.55
    z0, zs, zt, zr = 0.95, 1.90, 2.86, 3.25
    D = [-5.1, 0.0, 5.1]
    dw = 1.36
    for s in (-1, 1):
        x = s * HW
        e = [-L / 2]
        [e.extend((d - dw / 2, d + dw / 2)) for d in D]
        e.append(L / 2)
        B["ss"].add((x, 0, (zt + zr) / 2), (0.05, L, zr - zt))
        B["ss"].add((x, 0, z0 + 0.03), (0.06, L, 0.12))
        for i in range(0, len(e), 2):  # wall bays between the doors: sill, window, posts
            a, b = e[i], e[i + 1]
            B["ss"].add((x, (a + b) / 2, (z0 + zs) / 2), (0.05, b - a, zs - z0))
            m = max(1, round((b - a) / 1.7))
            w = (b - a - 0.24) / m
            B["ss"].add((x, a + 0.06, (zs + zt) / 2), (0.05, 0.12, zt - zs))
            B["ss"].add((x, b - 0.06, (zs + zt) / 2), (0.05, 0.12, zt - zs))
            for q in range(m):
                c = a + 0.12 + (q + 0.5) * w
                B["glass"].add((x, c, (zs + zt) / 2), (0.012, w - 0.10, zt - zs))
                B["film"].add((x + s * 0.010, c, (zs + zt) / 2), (0.002, w - 0.12, zt - zs - 0.06))
                B["blk"].add((x + s * 0.012, c - w / 2 + 0.05, (zs + zt) / 2), (0.03, 0.07, zt - zs))
                B["blk"].add((x + s * 0.012, c + w / 2 - 0.05, (zs + zt) / 2), (0.03, 0.07, zt - zs))
                B["blk"].add((x + s * 0.012, c, zt - 0.02), (0.03, w, 0.05))
                B["blk"].add((x + s * 0.012, c, zs + 0.02), (0.03, w, 0.05))
            B["seat"].add((x - s * 0.30, (a + b) / 2, z0 + 0.47), (0.48, b - a - 0.2, 0.07))
            B["seat"].add((x - s * 0.08, (a + b) / 2, z0 + 0.75), (0.05, b - a - 0.2, 0.45))
        for d in D:  # two leaves, each with its window
            for q in (-1, 1):
                c = d + q * dw / 4
                xx = x - s * 0.022
                B["ss"].add((xx, c, z0 + 0.48), (0.035, dw / 2 - 0.012, 0.96))
                B["ss"].add((xx, c, zt - 0.02), (0.035, dw / 2 - 0.012, 0.18))
                B["glass"].add((xx, c, (z0 + 0.96 + zt) / 2), (0.012, dw / 2 - 0.18, zt - z0 - 1.0))
                for r in (-1, 1):
                    B["ss"].add((xx, c + r * (dw / 4 - 0.055), (z0 + 0.96 + zt) / 2), (0.035, 0.10, zt - z0 - 1.0))
            B["blk"].add((xx, d, (z0 + zt) / 2), (0.045, 0.014, zt - z0))
            B["pole"].add((x - s * 0.55, d + 0.75, 2.05), (0.035, 0.035, 2.2))
        [
            B["lamp"].add((s * 0.62, q_, zr - 0.10), (0.085, 1.12, 0.03))
            for q_ in np.arange(-L / 2 + 0.9, L / 2 - 0.5, 1.34)
        ]
        B["inn"].add((x - s * 0.17, 0, zr - 0.18), (0.02, L - 0.3, 0.28), R(s * 0.5, 3, "Y"))
    for a in np.linspace(-1.42, 1.42, 13):
        B["roof"].add((HW * 0.98 * math.sin(a), 0, zr + 0.42 * (math.cos(a) - 0.15)), (0.32, L, 0.03), R(a, 3, "Y"))
    B["inn"].add((0, 0, zr - 0.04), (2 * HW, L, 0.03))
    B["floor"].add((0, 0, z0 - 0.02), (2 * HW, L, 0.06))
    B["roof"].add((0, 3.2, zr + 0.42), (1.5, 3.4, 0.16))
    B["roof"].add((0, -3.2, zr + 0.42), (1.5, 3.4, 0.16))
    for q in (-1, 1):
        B["ss"].add((0, q * L / 2, (z0 + zr) / 2), (2 * HW, 0.05, zr - z0))
        B["blk"].add((0, q * (L / 2 + 0.2), 1.9), (0.95, 0.35, 2.0))
        B["blk"].add((0, q * 5.3, 0.42), (2.1, 2.5, 0.5))
        for ax in (-0.9, 0.9):
            for s in (-1, 1):
                B["blk"].add((s * 0.72, q * 5.3 + ax, 0.40), (0.13, 0.72, 0.74))
    for y, w in ((-2.2, 1.8), (0.2, 2.2), (2.5, 1.4)):
        B["blk"].add((0, y, 0.62), (2.3, w, 0.5))
    return [(b.mesh("t" + k, mt[k]), k in ("blk", "roof")) for k, b in B.items() if b.V]


def train(m, n=11):
    """returns the parent-free objects; move them by adding to location"""
    mt = materials()
    C = car(mt)
    out = []
    for k in range(n):
        for me, bv in C:
            out.append(obj(me, m @ T((0, k * CAR, 0)), "TRAIN_" + me.name))
        for q in range(9):
            b = Box()
            s = g.choice((-1, 1))
            b.add((s * (HW - 0.22), g.uniform(-6.5, 6.5), 3.0), (0.01, 0.7, 0.26), R(-s * 0.5, 3, "Y"))
            out.append(obj(b.mesh("ad", g.choice(mt["ad"])), m @ T((0, k * CAR, 0)), "TRAIN_ad"))
    return out
