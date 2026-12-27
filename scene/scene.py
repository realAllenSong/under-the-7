"""Under the 7, Queens, after rain. scene.py -- OUT.png|OUT.exr [--w 960] [--spp 48] [--t 0] [--save file.blend]"""

import bpy, sys, os, math, random, time

_t = [time.time()]
import resource, numpy as np


def tick(n):
    print(
        f"time {n} {time.time() - _t[0]:.1f}s peak {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2**30:.1f}GB",
        flush=True,
    )
    _t[0] = time.time()


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Matrix, Vector, Euler
import mats as M, street as S, fleet as FL, paths
from street import T, R, Box, obj, bevel, mesh

A = sys.argv[sys.argv.index("--") + 1 :]
opt = lambda k, d: type(d)(A[A.index(k) + 1]) if k in A else d
W, SPP, t = opt("--w", 960), opt("--spp", 48), opt("--t", 0.0)
g = random.Random(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
rz = lambda d: R(math.radians(d), 4, "Z")
steel = M.steel(opt("--wear", 0.0))
brick = M.tex("brick", "red_brick_03", 1.0, dirt=0.7)
brick2 = M.tex("brick2", "red_brick_03", 1.0, M.rgb("a89478"), 0.62, dirt=0.6)
WALLS = [
    brick,
    brick,
    brick2,
    M.tex("brick3", "red_brick_03", 1.0, M.rgb("3b2a26"), 0.55, dirt=0.8),
    M.tex("brick4", "red_brick_03", 1.0, M.rgb("8c8579"), 0.85, 0.8, 0.9),
    M.tex("brick5", "red_brick_03", 1.0, M.rgb("6e3a28"), 0.5, dirt=0.5),
]
shut = M.tex("shut", "worn_shutter", 1.37, M.rgb("70757a"), 0.4, dirt=0.6)
conc = M.walk()
dark = M.flat("dark", (0.02, 0.021, 0.022, 1), 0.45)
alu = M.flat("alu", (0.32, 0.33, 0.34, 1), 0.38, 0.9)
wood = M.flat("wood", (0.028, 0.022, 0.018, 1), 0.75)
rail = M.flat("rail", (0.25, 0.22, 0.2, 1), 0.35, 1.0)
yellow = M.flat("yel", M.rgb("a97a14"), 0.42)
wall_in = M.flat("inwall", (0.55, 0.53, 0.48, 1), 0.8)
glass = M.glass()
M.RINGS[:] = [tuple(float(v) for v in q.split(",")) for q in opt("--rings", "").split(";") if q]
# ground: road, kerbs, sidewalks
L = S.FAR * S.BENT


def grid(x0, x1, y0, y1, z, mat):
    return obj(mesh("g", [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [(0, 1, 2, 3)], mat))


grid(-S.KERB, S.KERB, -90, L, 0, M.road(0.0 if "--dryroad" in A else 1.0))
grid(-90, 90, -2.2, 9.4, -0.004, bpy.data.materials["road"])
for s in (-1, 1):
    for y0, y1, yk in (
        (9.2, L, 9.2),
        (-90, -2, -2),
    ):  # corner sidewalks: along the avenue and round into the cross street
        b = Box()
        b.add((s * (S.KERB + 0.09), (y0 + y1) / 2, 0), (0.18, y1 - y0, 0.30))
        b.add((s * 48.4, yk + (0.09 if yk > 0 else -0.09), 0.07), (83.2, 0.18, 0.16))
        bevel(obj(b.mesh("kerb", conc)), 0.02, 3)
        b = Box()
        b.add((s * (S.KERB + 0.18 + 2.4), (y0 + y1) / 2, 0.065), (4.9, y1 - y0 - 0.36, 0.15))
        b.add((s * 50.6, yk + (1.75 if yk > 0 else -1.75), 0.064), (79, 3.2, 0.15))
        obj(b.mesh("walk", conc))
tick("ground")
# elevated line
Y0 = 11.6
near, far, sn, sf, ti = (
    S.bent(steel, True),
    S.bent(steel, False),
    S.span(steel, True),
    S.span(steel, False),
    S.ties(wood, rail, steel),
)
for k in range(-2, S.FAR):
    m = T((0, Y0 + k * S.BENT, 0))
    for me in (near if -1 <= k < 3 else far) + (sn if -2 <= k < 2 else sf) + ti:
        obj(me, m)
    for s in (-1, 1):
        b = Box()
        b.add((s * S.ROW, Y0 + k * S.BENT, 0.42), (0.62, 0.62, 0.72))
        bevel(obj(b.mesh("foot", conc)), 0.04, 2)
tick("elevated")
# buildings: a shop at street level, two or three brick floors above
F = S.kit("modular_urban_apartments_facade")
esc = S.kit("modular_fire_escape")
for me_, _ in F.values():  # the kit's panes are opaque: put real glass in, so a lit room shows
    for i_, m_ in enumerate(me_.materials):
        if m_ and m_.name.split(".")[0].endswith("facade_glass"):
            me_.materials[i_] = M.glass()
wg = random.Random(23)
CURT = [M.paper("curt", M.rgb(c)) for c in ("cbbfa6", "a8a39a", "8b5a44", "5f6b78", "d8d2c4")]
WB = {}


def midx(nm):
    me, w = F[nm]
    X = [(w.to_3x3() @ v.co).x for v in me.vertices]
    return (min(X) + max(X)) / 2  # the kit's panels hang from one edge, not from their middle


PX = midx("wall_window_centered_small_01")
CX = midx("crown_standard_standard_01")
print("panel middle", round(PX, 2), round(CX, 2))


def bricked(nm, mat):
    """the kit's wall panel with our brick on its plaster, trims kept"""
    if (nm, mat.name) not in WB:
        me, w = F[nm]
        me = me.copy()
        [me.materials.__setitem__(i, mat) for i in range(len(me.materials))]
        F[nm + mat.name] = (me, w)
        WB[nm, mat.name] = nm + mat.name
    return WB[nm, mat.name]


#        name, light inside, sign ground, lettering, small line, lit box or painted board
SHOPS = [
    ("DELI GROCERY", "ffdca0", "7d1713", "f0e6cf", "COLD BEER  *  LOTTO  *  SANDWICHES  *  ATM", 1),
    ("LAUNDROMAT", "e6f0ff", "e4e2d8", "1c3566", "WASH  DRY  FOLD    OPEN 7 DAYS", 1),
    (None,),
    ("PHARMACY", "f2f8ff", "e6e6de", "14603c", "SURGICAL SUPPLIES    SE HABLA ESPANOL", 1),
    ("TAQUERIA", "ffc98a", "3a1a10", "e9b44c", "TACOS  TORTAS  JUGOS", 0),
    (None,),
    ("NAILS & SPA", "ffe4ee", "2a1a22", "e8c9d4", "WALK-INS WELCOME", 0),
    ("99c & UP", "f6f7ff", "d8d3c2", "9a1c1c", "HOUSEWARES  TOYS  PARTY GOODS", 1),
    ("BARBER SHOP", "ffe9cc", "1a2233", "d8d2c4", "", 0),
    (None,),
    ("BAKERY", "ffdaa0", "3b2417", "ecd9b0", "PAN FRESCO  COFFEE", 0),
    ("PIZZA", "ffd796", "e2dccb", "8f1c14", "SLICES  HEROS  FREE DELIVERY", 1),
]
WPOST = [M.paper("ps", M.rgb(c)) for c in ("e4e1d6", "d9cf9a", "cfd6da", "a33a30", "dcdcd4", "c9d2c0")]
font = paths.font("bold")
narrow = paths.font("narrow")


def words(body, size, mat, m, f=None, al="CENTER"):
    cu = bpy.data.curves.new("t", "FONT")
    cu.body = body
    cu.font = f or font
    cu.size = size
    cu.align_x = al
    cu.align_y = "CENTER"
    cu.resolution_u = 4
    cu.materials.append(mat)
    return obj(cu, m @ R(math.pi / 2, 4, "X"))


SIGNF = [paths.font(p) for p in ("impact", "narrow", "condensed")]


def signbox(col, lit):
    """printed acrylic: tubes behind it show as uneven light, dirt streaks from the top edge"""
    n = M.N("sign")
    x, y, z = n.xyz()
    al = n.math("ADD", x, y)
    s = n.noise(1, 6, 0.65, (5, 5, 0.5))
    d = n.ramp(s, 0.4, 0.75, 1.0, 0.35)
    seam = n.math("LESS_THAN", n.math("PINGPONG", n.math("ADD", al, 200.0), 0.92), 0.007)
    tube = n.math(
        "ADD",
        0.62,
        n.math(
            "MULTIPLY",
            0.5,
            n.math(
                "POWER", n.math("ABSOLUTE", n.math("SINE", n.math("MULTIPLY", n.math("SUBTRACT", z, 2.79), 9.52))), 1.6
            ),
        ),
    )  # two rows of tubes glow through, the joints between sheets stay dark
    bay = n.new("ShaderNodeTexWhiteNoise", noise_dimensions="1D")
    n.put(bay, 1, n.math("FLOOR", n.math("DIVIDE", al, 1.84)))
    age = bay.outputs[0]
    u = n.fmix(age, 0.55, 1.25)
    c = n.mix(n.ramp(s, 0.45, 0.8, 0, 0.75), M.rgb(col), (0.02, 0.018, 0.015, 1))
    c = n.mix(seam, c, (0.01, 0.01, 0.01, 1))
    base = tuple(0.82 * v + 0.06 * max(M.rgb(col)[:3]) for v in M.rgb(col)[:3]) + (1,)
    e = n.mix(n.math("MULTIPLY", age, 0.5), base, (1, 0.80, 0.50, 1), "MULTIPLY")
    p = n.math(
        "MULTIPLY",
        n.math("MULTIPLY", n.math("MULTIPLY", d, tube), u),
        n.math("SUBTRACT", 1.0, n.math("MULTIPLY", seam, 0.85)),
    )
    return n.set(
        col=c,
        rough=0.32,
        emit=e,
        power=n.math("MULTIPLY", p, 0.75 if max(M.rgb(col)[:3]) > 4 * min(M.rgb(col)[:3]) else 1.15) if lit else 0.0,
    )


PACK = [
    M.goods("pk", M.rgb(c))
    for c in ("b9a892", "7a2a22", "c9c3b4", "38506b", "b59a3a", "d8d4c8", "5c7b4a", "b5642f", "4b3b5e", "93a3ad")
]
POST = [M.paper("ps", M.rgb(c)) for c in ("d9d5c8", "c7a23a", "b8b8b2", "8e2a22", "cfd6da", "34506e")]
FL.load()
CONE = "cone20"


def fitout(kind, m, iw, c):
    white, stl = M.flat("enamel", (0.62, 0.63, 0.63, 1), 0.28), M.flat("drum", (0.30, 0.31, 0.32, 1), 0.22, 1.0)
    por = M.flat("port", (0.02, 0.025, 0.03, 1), 0.06, 0, 1.0)
    wd = M.flat("counter", (0.16, 0.085, 0.04, 1), 0.4)
    red_ = M.flat("vinyl", (0.22, 0.02, 0.018, 1), 0.35)
    if kind == "wash":
        for y1, a in ((3.75, 0),):
            x = -iw / 2 + 0.5
            while x < iw / 2 - 0.4:
                for z in (0.02, 1.06):
                    obj(FL.D["dryer"], m @ T((x, y1, z)))
                x += 0.76
        b = Box()
        b.add((0, 1.9, 0.82), (iw * 0.6, 0.8, 0.05))
        [b.add((q * iw * 0.27, 1.9, 0.4), (0.05, 0.7, 0.8)) for q in (-1, 1)]
        obj(b.mesh("table", white), m)
        for k in range(5):
            b = Box()
            b.add((g.uniform(-iw * 0.27, iw * 0.27), 1.9 + g.uniform(-0.2, 0.2), 0.93), (0.36, 0.28, 0.17))
            bevel(obj(b.mesh("cloth", g.choice(PACK)), m), 0.05)
        return
    b = Box()
    b.add((0, 2.9, 0.55), (iw * 0.8, 0.6, 1.1))
    obj(b.mesh("counter", wd if kind == "food" else white), m)
    b = Box()
    b.add((0, 2.88, 1.12), (iw * 0.82, 0.7, 0.05))
    obj(b.mesh("top", stl), m)
    if kind == "food":
        n = max(3, int(iw / 1.1))
        for i in range(n):  # lit menu boards, each a different photo-and-price jumble
            x = -iw * 0.4 + (i + 0.5) * iw * 0.8 / n
            b = Box()
            b.add((x, 4.05, 2.12), (iw * 0.8 / n - 0.06, 0.05, 0.62))
            obj(
                b.mesh(
                    "menu",
                    M.glow("menu", g.choice(((0.9, 0.62, 0.30, 1), (0.85, 0.8, 0.7, 1), (0.7, 0.2, 0.1, 1))), 1.4),
                ),
                m,
            )
            for k in range(7):
                b = Box()
                b.add(
                    (x + g.uniform(-0.3, 0.3), 4.01, 2.12 + g.uniform(-0.22, 0.22)),
                    (g.uniform(0.08, 0.3), 0.02, g.uniform(0.02, 0.1)),
                )
                obj(b.mesh("mi", g.choice(PACK + POST)), m)
        for k in range(int(iw * 2)):
            b = Box()
            b.add(
                (g.uniform(-iw * 0.38, iw * 0.38), 2.8 + g.uniform(-0.15, 0.15), 1.22 + g.uniform(0, 0.05)),
                (g.uniform(0.1, 0.3), 0.2, g.uniform(0.08, 0.3)),
            )
            obj(b.mesh("ware", g.choice(PACK)), m)
    for i in range(int(iw / 1.0)):
        x = -iw / 2 + 0.7 + i * 1.0
        b = Box()
        b.add((x, 0.95, 0.46), (0.44, 0.44, 0.07))
        b.add((x, 0.75 if kind == "food" else 1.2, 0.78), (0.44, 0.06, 0.5))
        [b.add((x + q * 0.19, 0.95 + w * 0.19, 0.22), (0.03, 0.03, 0.44)) for q in (-1, 1) for w in (-1, 1)]
        bevel(obj(b.mesh("chair", red_ if g.random() < 0.7 else wd), m), 0.012)
        if kind == "food" and i % 2:
            b = Box()
            b.add((x + 0.5, 1.45, 0.74), (0.7, 0.7, 0.04))
            b.add((x + 0.5, 1.45, 0.36), (0.07, 0.07, 0.72))
            obj(b.mesh("tab", wd), m)
        if kind == "chairs":
            b = Box()
            b.add((x, 4.1, 1.5), (0.7, 0.03, 0.95))
            obj(b.mesh("mirror", M.flat("mirror", (0.8, 0.8, 0.8, 1), 0.03, 1.0)), m)
    for i in range(2):
        person(m @ T((g.uniform(-iw * 0.3, iw * 0.3), 3.4, 0.02)) @ rz(g.uniform(150, 210)))


CLO = [
    M.flat("cl", c, 0.85)
    for c in (
        (0.012, 0.013, 0.017, 1),
        (0.03, 0.035, 0.05, 1),
        (0.06, 0.05, 0.045, 1),
        (0.10, 0.02, 0.02, 1),
        (0.09, 0.09, 0.09, 1),
        (0.02, 0.035, 0.025, 1),
    )
]
SKIN = [M.flat("sk", c, 0.5) for c in ((0.38, 0.22, 0.15, 1), (0.20, 0.105, 0.065, 1), (0.09, 0.045, 0.03, 1))]
HAIR = M.flat("hair", (0.012, 0.009, 0.007, 1), 0.5)
_PM = {}


def person(m, sit=False, tag="p"):
    """a winter coat, a head and hair: only ever seen small, through glass"""
    if sit not in _PM:

        def lathe(prof, sx, sy, dz=0, dy=0):
            V = [
                (rr * sx * math.cos(a * math.pi / 8), rr * sy * math.sin(a * math.pi / 8) + dy + yy, z + dz)
                for z, rr, yy in prof
                for a in range(16)
            ]
            return V, [
                (k * 16 + a, k * 16 + (a + 1) % 16, k * 16 + 16 + (a + 1) % 16, k * 16 + 16 + a)
                for k in range(len(prof) - 1)
                for a in range(16)
            ] + [tuple(range((len(prof) - 1) * 16, len(prof) * 16))]

        d = -0.42 if sit else 0
        _PM[sit] = (
            lathe(
                [
                    (0.0, 0.11, 0),
                    (0.45, 0.16, 0),
                    (0.80, 0.20, 0),
                    (1.05, 0.20, 0),
                    (1.32, 0.235, 0.01),
                    (1.42, 0.20, 0.01),
                    (1.48, 0.09, 0.01),
                    (1.53, 0.065, 0),
                ]
                if not sit
                else [
                    (0.42, 0.24, -0.18),
                    (0.60, 0.25, -0.10),
                    (0.80, 0.21, 0),
                    (0.98, 0.23, 0.01),
                    (1.07, 0.19, 0.01),
                    (1.11, 0.08, 0),
                ],
                1,
                0.68,
            ),
            lathe(
                [(1.49, 0.05, 0), (1.55, 0.075, -0.01), (1.63, 0.085, -0.01), (1.70, 0.07, 0), (1.735, 0.02, 0)],
                0.92,
                1.1,
                d,
            ),
            lathe([(1.58, 0.092, 0.025), (1.66, 0.096, 0.015), (1.72, 0.08, 0.01), (1.752, 0.03, 0.01)], 0.95, 1.12, d),
        )
    out = []
    for (V, F_), mm in zip(_PM[sit], (g.choice(CLO), g.choice(SKIN), HAIR)):
        out.append(
            obj(
                mesh(tag, V, F_, mm, True),
                m @ Matrix.Diagonal((1, 1, 0.96, 1)),
                "TRAIN_" + tag if tag == "rider" else tag,
            )
        )
    return out


TAGF = [paths.font(p) for p in ("marker", "brush", "signpainter")]
tg = random.Random(12)


def tag(iw, m):
    """spray paint on a gate: a quick one-line signature, sometimes a filled throw-up behind it"""
    t = tg.choice(("KESO", "ZEN7", "rift", "MOKE", "Sayo", "VERB", "noel", "ORBIT", "Dust"))
    sz = tg.choice((0.5, 0.75, 1.15))
    c = tg.choice(
        (
            (0.02, 0.02, 0.025, 1),
            (0.5, 0.5, 0.48, 1),
            (0.03, 0.08, 0.30, 1),
            (0.35, 0.03, 0.03, 1),
            (0.05, 0.22, 0.10, 1),
        )
    )
    x, z, a, sh, f = (
        tg.uniform(-iw * 0.28, iw * 0.28),
        tg.uniform(0.7, 1.7),
        tg.uniform(-6, 9),
        tg.uniform(-0.1, 0.45),
        tg.choice(TAGF),
    )
    for lay, (off, cc) in enumerate(
        ((0.028, tuple(min(1, v * 2.2 + 0.10) for v in c[:3]) + (1,)), (0, c)) if sz > 1 else ((0, c),)
    ):
        cu = bpy.data.curves.new("tag", "FONT")
        cu.body = t
        cu.font = f
        cu.size = sz
        cu.shear = sh
        cu.offset = off
        cu.align_x = "CENTER"
        cu.space_character = 0.92
        cu.materials.append(M.flat("spray", cc, 0.55))
        o = bpy.data.objects.new("tag", cu)
        sc.collection.objects.link(o)
        o.matrix_world = (
            m
            @ T((x, -0.0215 - 0.002 * lay, z))
            @ Matrix.Rotation(math.radians(a), 4, "Y")
            @ Matrix.Rotation(math.radians(90), 4, "X")
        )


INSIDE = {
    "DELI GROCERY": ("deli1", "deli0"),
    "LAUNDROMAT": ("wash0", "wash1"),
    "PHARMACY": ("pharm0", "deli0"),
    "TAQUERIA": ("food1", "food2"),
    "NAILS & SPA": ("salon0", "salon1"),
    "99c & UP": ("deli0", "deli1"),
    "BARBER SHOP": ("salon1", "salon0"),
    "BAKERY": ("food0", "food1"),
    "PIZZA": ("food2", "food0"),
}
CROP = {"deli0": 0.74}  # keeps the lower left: there is a blackboard in another language up on the right


def pane():
    """shop window as two sheets of old plate glass: see through, but it gives the street back, slightly wavy"""

    def mk():
        n = M.N("pane")
        t = n.new("ShaderNodeBsdfTransparent")
        t.inputs[0].default_value = (0.86, 0.89, 0.88, 1)
        q = n.new("ShaderNodeBsdfGlossy")
        q.inputs["Roughness"].default_value = 0.015
        n.link(n.bump(n.noise(1.1, 2, 0.4), 0.10, 0.02), q.inputs["Normal"])
        f = n.new("ShaderNodeFresnel")
        f.inputs[0].default_value = 1.52
        k = n.math("ADD", n.math("MULTIPLY", f.outputs[0], 2.6), 0.05, clamp=True)
        x = n.new("ShaderNodeMixShader")
        n.link(k, x.inputs[0])
        n.link(t.outputs[0], x.inputs[1])
        n.link(q.outputs[0], x.inputs[2])
        o = next(v for v in n.t.nodes if v.type == "OUTPUT_MATERIAL")
        n.link(x.outputs[0], o.inputs[0])
        return n.m

    return M._c("pane", mk)


def smear():
    """what sits on a shop window after rain: runs, wiped arcs and dust in the corners"""

    def mk():
        n = M.N("smear")
        f = n.math(
            "ADD",
            n.math("MULTIPLY", n.ramp(n.noise(5, 6, 0.6, (3, 3, 0.25)), 0.50, 0.74), 0.24),
            n.math("MULTIPLY", n.ramp(n.noise(0.9, 5, 0.6), 0.45, 0.75), 0.10),
        )
        n.set(col=(0.55, 0.56, 0.55, 1), rough=0.6)
        t = n.new("ShaderNodeBsdfTransparent")
        x = n.new("ShaderNodeMixShader")
        n.link(f, x.inputs[0])
        n.link(t.outputs[0], x.inputs[1])
        n.link(n.b.outputs[0], x.inputs[2])
        o = next(q for q in n.t.nodes if q.type == "OUTPUT_MATERIAL")
        n.link(x.outputs[0], o.inputs[0])
        return n.m

    return M._c("smear", mk)


def photo(nm, tint, p):
    """a real shop, photographed: seen through the glass it stands a few metres back"""

    def mk():
        n = M.N("in_" + nm)
        i = n.new("ShaderNodeTexImage")
        i.image = bpy.data.images.load(f"{paths.WINDOWS}/{nm}.jpg", check_existing=True)
        u = n.new("ShaderNodeUVMap")
        n.link(u.outputs[0], i.inputs[0])
        n.set(col=(0, 0, 0, 1), rough=1.0)
        z = n.xyz()[2]
        n.link(n.mix(1.0, i.outputs[0], tint, "MULTIPLY"), n.b.inputs["Emission Color"])
        n.link(
            n.math(
                "MULTIPLY",
                p,
                n.math(
                    "MULTIPLY", n.ramp(z, 0.3, 2.5, 0.34, 1.35), n.ramp(n.noise(0.55, 1, 0.4), 0.35, 0.65, 0.38, 1.35)
                ),
            ),
            n.b.inputs["Emission Strength"],
        )
        n.b.inputs["Specular IOR Level"].default_value = 0
        return n.m

    return M._c(("photo", nm, p, tuple(tint)), mk)


def card(nm, x0, x1, y, h, tint, p, m):
    me = mesh("card", [(x0, y, 0.02), (x1, y, 0.02), (x1, y, h), (x0, y, h)], [(0, 1, 2, 3)], photo(nm, tint, p))
    im = bpy.data.images.load(f"{paths.WINDOWS}/{nm}.jpg", check_existing=True)
    a, b_ = im.size[0] / im.size[1], (x1 - x0) / (h - 0.02)
    fu, fv = (1, a / b_) if b_ > a else (b_ / a, 1)
    uv = me.uv_layers.new(name="UVMap")
    v0 = (1 - fv) * 0.45
    zc = CROP.get(nm, 1.0)
    u0 = (0.5 - fu / 2) if zc < 1 else 0
    fu *= zc
    fv *= zc
    cx = u0 + fu / 2 if zc < 1 else 0.5
    q = ((cx - fu / 2, v0), (cx + fu / 2, v0), (cx + fu / 2, v0 + fv), (cx - fu / 2, v0 + fv))
    [setattr(uv.data[i], "uv", q[i]) for i in range(4)]
    obj(me, m)


def shop(F0, near, w, spec):
    """s side of the street, y its near end, w frontage; local x runs along the front, local -y toward the street"""
    name = spec[0]
    m = F0 @ T((0, 0, 0.14))
    b = Box()
    [b.add((q * (w / 2 - 0.15), 0.1, 1.75), (0.3, 0.5, 3.5)) for q in (-1, 1)]
    b.add((0, 0.1, 3.35), (w, 0.5, 0.30))
    obj(b.mesh("frame", brick2 if g.random() < 0.5 else brick), m)
    iw = w - 0.6
    if name is None or (g.random() < 0.12 and not near):
        V, F_ = [], []
        ns = 41  # interlocking curved slats, a bottom bar, side guides, a padlock
        for i in range(ns):
            z0 = 0.06 + i * 0.0765
            for yy, zz in (
                (0.0, 0),
                (-0.012, 0.006),
                (-0.019, 0.026),
                (-0.019, 0.046),
                (-0.010, 0.066),
                (0.004, 0.073),
            ):
                V += [(-iw / 2, yy, z0 + zz), (iw / 2, yy, z0 + zz)]
        for i in range(ns * 6 - 1):
            F_.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
        obj(mesh("sh", V, F_, shut), m)
        b = Box()
        b.add((0, -0.02, 0.04), (iw, 0.06, 0.08))
        [b.add((q * (iw / 2 - 0.03), -0.03, 1.6), (0.07, 0.09, 3.2)) for q in (-1, 1)]
        b.add((iw * 0.2, -0.065, 0.08), (0.05, 0.03, 0.06))
        obj(b.mesh("guide", alu), m)
        for q in range(tg.choice((0, 1, 1, 2, 3))):
            tag(iw, m)
        b = Box()
        b.add((0, -0.15, 3.02), (iw, 0.34, 0.36))
        obj(b.mesh("hood", alu), m)
        return
    b = Box()
    n = max(2, round(iw / 1.25))
    h = 2.55
    for i in range(n + 1):
        b.add((-iw / 2 + i * iw / n, 0, h / 2), (0.055, 0.09, h))
    for z in (0.42, 2.05, h):
        b.add((0, 0, z), (iw, 0.09, 0.055))
    b.add((0, 0.01, 0.2), (iw, 0.06, 0.42))
    obj(b.mesh("mull", alu), m)
    obj(
        mesh(
            "gl",
            [(-iw / 2, 0.02, 0.42), (iw / 2, 0.02, 0.42), (iw / 2, 0.02, h), (-iw / 2, 0.02, h)],
            [(0, 1, 2, 3)],
            pane() if near else M.glass(),
        ),
        m,
    )
    if near:
        obj(
            mesh(
                "smear",
                [(-iw / 2, -0.004, 0.42), (iw / 2, -0.004, 0.42), (iw / 2, -0.004, h), (-iw / 2, -0.004, h)],
                [(0, 1, 2, 3)],
                smear(),
            ),
            m,
        )
    b = Box()
    D = 4.2
    b.add((0, D, 1.3), (iw, 0.05, 2.7))
    b.add((-iw / 2, D / 2, 1.3), (0.05, D, 2.7))
    b.add((iw / 2, D / 2, 1.3), (0.05, D, 2.7))
    b.add((0, D / 2, 2.72), (iw, D, 0.05))
    b.add((0, D / 2, 0), (iw, D, 0.04))
    obj(b.mesh("in", wall_in), m)
    _, lit, sign, ink, small, on = spec
    c = M.rgb(lit)
    em = M.glow("tube", c, 26)
    for y1 in (0.38,):
        b = Box()
        b.add((0, y1, 2.62), (iw * 0.8, 0.16, 0.05))
        o_ = obj(b.mesh("tube", em), m)
        o_.visible_camera = False  # it sits up behind the header
    if near:  # the lit room falls out on to the pavement
        l_ = bpy.data.lights.new("spill", "AREA")
        l_.shape = "RECTANGLE"
        l_.size = iw * 0.92
        l_.size_y = 1.7
        l_.color = c[:3]
        l_.energy = iw * 17
        o_ = bpy.data.objects.new("spill", l_)
        o_.matrix_world = m @ T((0, -0.06, 1.5)) @ Matrix.Rotation(math.radians(-72), 4, "X")
        sc.collection.objects.link(o_)
        o_.visible_camera = o_.visible_glossy = o_.visible_transmission = False
    det = near
    bins = {}
    kind = (
        "wash"
        if "LAUND" in name
        else "food"
        if name in ("TAQUERIA", "PIZZA", "BAKERY")
        else "chairs"
        if name in ("NAILS & SPA", "BARBER SHOP")
        else "goods"
    )
    if name in INSIDE:  # floor and low sill display are built, the room behind is a photograph
        n1, n2 = INSIDE[name]
        mid = iw * g.uniform(-0.06, 0.06)
        yc = 0.72
        card(n1, -iw / 2 + 0.02, mid, yc, 2.69, c, 1.15, m)
        card(n2, mid, iw / 2 - 0.02, yc, 2.69, c, 1.15, m)
        b = Box()
        b.add((mid, yc - 0.03, 1.35), (0.09, 0.08, 2.7))
        obj(b.mesh("post", alu), m)
        det = False
    elif det and kind != "goods":
        fitout(kind, m, iw, c)
    for y1 in (0.62, 1.9, 3.5) if det and kind == "goods" else ():  # shelves: runs of the same packet, like a real shop
        for z in (0.48, 0.84) if y1 < 1 else (0.48, 0.84, 1.20, 1.56, 1.9):
            b = Box()
            b.add((0, y1, z), (iw - 0.4, 0.36, 0.025))
            obj(b.mesh("shelf", alu), m)
            x = -iw / 2 + 0.25
            while x < iw / 2 - 0.35:
                w1, h1, k = g.uniform(0.06, 0.16), g.uniform(0.12, 0.27), g.randint(2, 9)
                b = bins.setdefault(g.randrange(len(PACK)), Box())
                for q in range(k):
                    if x + q * w1 < iw / 2 - 0.25 and g.random() < 0.93:
                        b.add(
                            (x + q * w1, y1 - 0.08 + g.uniform(-0.02, 0.02), z + 0.013 + h1 / 2), (w1 * 0.92, 0.18, h1)
                        )
                x += k * w1 + g.choice((0, 0, 0.04, 0.2))
    for q, b in bins.items():
        if b.V:
            obj(b.mesh("pack", PACK[q]), m)
    taken = []
    for k in range(int(iw * 1.0) if near else 0):  # paper taped inside the glass
        w1, h1 = g.choice(((0.22, 0.28), (0.28, 0.43), (0.45, 0.6), (0.6, 0.4)))
        x, z = g.uniform(-iw / 2 + 0.3, iw / 2 - 0.3), g.uniform(0.75, 1.9)
        b = Box()
        b.add((x, 0.035 + k * 0.002, z), (w1, 0.001, h1), R(g.uniform(-0.04, 0.04), 3, "Y"))
        col_, tx_ = (
            g.choice(WPOST),
            g.choice(("SALE", "OPEN", "ATM", "EBT", "HOY", "2 x $5", "WE ARE\nHIRING", "NO\nREFUNDS")),
        )
        if any(abs(x - a) < (w1 + c_) / 2 + 0.06 and abs(z - b_) < (h1 + d_) / 2 + 0.06 for a, b_, c_, d_ in taken):
            continue
        taken.append((x, z, w1, h1))
        obj(b.mesh("paper", col_), m)
        words(tx_, w1 * 0.26, dark, m @ T((x, 0.029, z)), narrow)
    if g.random() < 0.6:
        words(
            "OPEN",
            0.24,
            M.glow("neon", g.choice(((1, 0.08, 0.05, 1), (0.1, 0.35, 1, 1), (1, 0.2, 0.5, 1))), 14),
            m @ T((g.uniform(-iw / 3, iw / 3), 0.03, 2.25)),
            narrow,
        )
    b = Box()
    b.add((0, -0.13, 2.98), (iw + 0.2, 0.24, 0.74))
    obj(b.mesh("rim", dark), m)
    b = Box()
    b.add((0, -0.255, 2.98), (iw + 0.12, 0.012, 0.66))
    obj(b.mesh("box", signbox(sign, on)), m)
    im = (
        M.glow("inkw", M.rgb(ink), 1.5)
        if on and sum(M.rgb(ink)[:3]) > sum(M.rgb(sign)[:3])
        else M.flat("ink", M.rgb(ink), 0.5)
        if on
        else M.glow("inkl", M.rgb(ink), 1.6)
    )
    f = min(0.36, iw * 0.95 / len(name))
    words(name, f * 1.18, im, m @ T((0, -0.268, 3.05 if small else 2.98)), SIGNF[sum(map(ord, name)) % 3])
    if small:
        words(small, 0.115, im, m @ T((0, -0.268, 2.74)), narrow)
    if g.random() < 0.45:  # canvas awning, faded
        c0 = g.choice(("4a1614", "17301f", "1b2740", "3a3a38"))
        aw = M.tex("awn", "worn_shutter", 3.1, M.rgb(c0), 0.93, 0.7, 0.7)
        o = obj(
            mesh(
                "aw",
                [
                    (-iw / 2 - 0.1, -0.26, 2.62),
                    (iw / 2 + 0.1, -0.26, 2.62),
                    (iw / 2 + 0.1, -1.25, 2.28),
                    (-iw / 2 - 0.1, -1.25, 2.28),
                    (iw / 2 + 0.1, -1.25, 2.08),
                    (-iw / 2 - 0.1, -1.25, 2.08),
                ],
                [(0, 1, 2, 3), (3, 2, 4, 5)],
                aw,
            ),
            m,
        )
        o.modifiers.new("s", "SOLIDIFY").thickness = 0.012


iron = M.flat("iron", (0.022, 0.020, 0.020, 1), 0.55, 0.3)


def escape(m, floors, w):
    """a New York fire escape: a grated balcony under the windows of every floor, rails, a stair between floors, a drop ladder over the pavement"""
    b = Box()
    W = min(4.4, w * 0.52)
    D = 0.95
    bar = lambda p, q, t: b.add(
        tuple((p[i] + q[i]) / 2 for i in range(3)),
        (t, (Vector(q) - Vector(p)).length, t),
        (Vector(q) - Vector(p)).to_track_quat("Y", "Z").to_matrix(),
    )
    for f in range(floors):
        z = f * 3 + 0.42
        hole = (-W / 2 + 0.25, -W / 2 + 1.0) if f else None
        for i in range(12):
            if not (hole and 2 < i < 11):
                b.add((0, -0.08 - i * 0.078, z), (W, 0.012, 0.035))
            else:
                b.add(((hole[1] + 0.9 + W / 2) / 2, -0.08 - i * 0.078, z), (W / 2 - hole[1] - 0.9, 0.012, 0.035))
        for q in (-1, 1):
            b.add((q * W / 2, -D / 2, z), (0.045, D, 0.05))
            [b.add((q * W / 2, -D / 2, z + h), (0.022, D, 0.03)) for h in (0.45, 0.9)]
        b.add((0, -D, z), (W, 0.045, 0.06))
        [b.add((0, -D, z + h), (W, 0.022, 0.03)) for h in (0.45, 0.9)]
        n = round(W / 0.14)
        [b.add((-W / 2 + i * W / n, -D, z + 0.45), (0.014, 0.014, 0.9)) for i in range(n + 1)]
        [b.add((q * W / 2, -D + i * 0.14, z + 0.45), (0.014, 0.014, 0.9)) for q in (-1, 1) for i in range(1, 7)]
        for q in (-1, 0, 1):
            bar((q * (W / 2 - 0.1), 0, z - 0.75), (q * (W / 2 - 0.1), -D + 0.05, z), 0.035)
        if f < floors - 1:  # the stair runs from one end of this balcony up to the hole in the next
            x0, x1 = W / 2 - 0.5, -W / 2 + 0.7
            for yy in (-0.36, -0.80):
                bar((x0, yy, z), (x1, yy, z + 3), 0.05)
                bar((x0, yy, z + 0.8), (x1, yy, z + 3.8), 0.022)
            for i in range(1, 14):
                t = i / 14
                b.add((x0 + (x1 - x0) * t, -0.58, z + 3 * t), (0.17, 0.44, 0.018))
    for yy in (0, 0.42):
        b.add((-W / 2 + 0.35 + yy, -D - 0.03, 1.15), (0.03, 0.03, 2.9))
    for i in range(9):
        b.add((-W / 2 + 0.56, -D - 0.03, -0.15 + i * 0.32), (0.42, 0.02, 0.02))
    obj(b.mesh("escape", iron), m)


def block(F0, near, w, floors, spec, wallmat):
    """F0: middle of the frontage at street level, local -y toward the street"""
    shop(F0, near, w, spec)
    m = F0 @ T((0, 0, 3.64))
    n = max(1, round(w / 3))
    k = w / n / 3
    for f in range(floors):
        for i in range(n):
            q = m @ T((-w / 2 + (i + 0.5) * w / n, 0, f * 3)) @ Matrix.Diagonal((k, 1, 1, 1))
            kind = "01" if f < floors - 1 else "02"
            for nm in (f"wall_window_centered_small_{kind}", f"window_centered_small_{kind}"):
                S.place(F, [bricked(nm, wallmat) if nm.startswith("wall") else nm], q @ T((-PX, 0, 0)))
            on = g.random() < 0.33
            col = g.choice(("ffc27a", "ffd9a0", "cfe2ff"))
            e = M.glow("win", M.rgb(col), g.choice((0.25, 0.45, 0.8))) if on else dark
            obj(
                mesh(
                    "room",
                    [(-0.55, 0.30, 0.5), (0.55, 0.30, 0.5), (0.55, 0.30, 2.6), (-0.55, 0.30, 2.6)],
                    [(0, 1, 2, 3)],
                    e,
                ),
                q,
            )
            if wg.random() < 0.6:  # curtains, drawn by different amounts
                b = Box()
                wl, wr = wg.uniform(0.08, 0.30), wg.uniform(0.08, 0.30)
                [
                    b.add((sd * (0.36 - (j + 0.5) * ww / 6), 0.20 + 0.014 * (j % 2), 1.3), (ww / 6 + 0.004, 0.012, 1.6))
                    for sd, ww in ((-1, wl), (1, wr))
                    for j in range(6)
                ]
                obj(b.mesh("curtain", wg.choice(CURT)), q)
            if g.random() < 0.7:
                zb = g.choice((1.2, 1.6, 1.9, 2.2))
                b = Box()
                b.add((0, 0.24, (zb + 2.6) / 2), (1.1, 0.01, 2.6 - zb))
                obj(
                    b.mesh(
                        "blind",
                        M.glow("bl", (0.55, 0.42, 0.26, 1), 0.22) if on else M.flat("bl", (0.30, 0.28, 0.24, 1), 0.8),
                    ),
                    q,
                )
            if g.random() < 0.3:
                b = Box()
                b.add((0, -0.12, 0.78), (0.62, 0.5, 0.42))
                bevel(obj(b.mesh("ac", alu), q), 0.015)
    for i in range(n):
        S.place(
            F,
            ["crown_standard_standard_01"],
            m @ T((-w / 2 + (i + 0.5) * w / n, 0, floors * 3)) @ Matrix.Diagonal((k, 1, 1, 1)) @ T((-CX, 0, 0)),
        )
    b = Box()
    b.add((0, 5, floors * 1.5 + 0.2), (w, 9.2, floors * 3 + 0.8))
    obj(b.mesh("mass", wallmat), m)
    b = Box()
    [b.add((q * (w / 2 - 0.10), 4.9, -1.92), (0.20, 9.4, 3.44)) for q in (-1, 1)]
    b.add((0, 9.5, -1.92), (w, 0.2, 3.44))
    obj(b.mesh("party", wallmat), m)
    if w > 7.4:
        escape(m, floors, w)


sw = random.Random(31)
patch = [M.flat("buff", M.rgb(c), 0.85) for c in ("6d6a63", "57504a", "7b756b", "4d4a4a")]
wire = M.flat("wire", (0.012, 0.012, 0.013, 1), 0.5)


def sidewall(F0, w, floors):
    """what gathers on a blank side wall: paint-outs, tags, a downpipe, conduit, vents, a meter box, sagging cable, coping"""
    H = floors * 3 + 3.6
    for q in (-1, 1):
        m = F0 @ T((q * (w / 2 + 0.004), 0.35, 0)) @ rz(90 * q)
        sg = lambda u: q * u  # local x runs along the wall, local -y out of it
        for k in range(sw.randint(2, 4)):
            u, z, a, h = sw.uniform(1, 7.5), sw.uniform(0.7, 1.9), sw.uniform(0.8, 2.6), sw.uniform(0.5, 1.5)
            b = Box()
            b.add((sg(u), -0.003 - k * 0.001, z), (a, 0.002, h))
            obj(b.mesh("buffed", sw.choice(patch)), m)
        for k in range(sw.randint(1, 3)):
            tag(4.5, m @ T((sg(sw.uniform(2.6, 6)), 0, 0.2)))
        b = Box()
        u = sw.uniform(0.6, 1.6)
        b.add((sg(u), -0.07, H / 2), (0.10, 0.10, H))
        [b.add((sg(u), -0.06, z), (0.16, 0.12, 0.05)) for z in np.arange(1, H, 1.8)]
        u2 = sw.uniform(3, 7)
        b.add((sg(u2), -0.02, 2.6), (0.035, 0.035, 5))
        b.add((sg(u2 + 0.6), -0.02, 5.1), (1.2, 0.035, 0.035))
        obj(b.mesh("pipe", sw.choice((alu, iron, dark))), m)
        b = Box()
        b.add((sg(u2), -0.09, 1.5), (0.45, 0.18, 0.65))
        [b.add((sg(sw.uniform(1.8, 8.5)), -0.05, sw.uniform(2.4, H - 1)), (0.35, 0.10, 0.28)) for _ in range(4)]
        bevel(obj(b.mesh("vent", alu), m), 0.012)
        b = Box()
        b.add((sg(4.6), -0.02, H + 0.35), (9.6, 0.5, 0.12))
        obj(b.mesh("coping", conc), m)
        z0 = sw.uniform(3.4, 5)
        pts = [(sg(8.8 * t), -0.05, z0 + 0.5 * t - 0.45 * math.sin(math.pi * t)) for t in np.linspace(0, 1, 13)]
        b = Box()
        [
            b.add(
                tuple((p[i] + n_[i]) / 2 for i in range(3)),
                (0.018, (Vector(n_) - Vector(p)).length + 0.01, 0.018),
                (Vector(n_) - Vector(p)).to_track_quat("Y", "Z").to_matrix(),
            )
            for p, n_ in zip(pts, pts[1:])
        ]
        obj(b.mesh("cable", wire), m)


def row(at, a0, a1, i, near):
    """fill a frontage from a0 to a1; at(c) gives the frame at distance c"""
    y = a0
    while y < a1:
        w = g.choice((6.0, 7.5, 9.0))
        block(at(y + w / 2), near(y), w, g.choice((2, 3, 3)), (sp_ := SHOPS[i % 12]), g.choice(WALLS))
        y == a0 and near(a0) and sidewall(at(y + w / 2), w, 3)
        y += w + 0.02
        i += 1


N0, S0 = 12.4, -5.2  # building lines on the cross street (road from -2 to 9.2)
for s in (-1, 1):
    row(lambda c: T((s * S.FRONT, c, 0)) @ rz(90 if s < 0 else -90), N0, L - 20, 0 if s < 0 else 4, lambda y: y < 62)
    row(lambda c: T((s * S.FRONT, S0 - c, 0)) @ rz(90 if s < 0 else -90), 0, 70, 6 if s < 0 else 10, lambda y: y < 20)
    row(lambda c: T((s * (S.FRONT + 9.8 + c), N0, 0)), 0, 60, 2 if s < 0 else 7, lambda y: y < 15)
    row(lambda c: T((s * (S.FRONT + 9.8 + c), S0, 0)) @ rz(180), 0, 60, 5 if s < 0 else 1, lambda y: y < 15)
tick("buildings")
# walkway railing along both edges of the structure, cable trays, a few lamps on brackets
b = Box()
for s in (-1, 1):
    for z in (0.45, 0.80, 1.12):
        b.add((s * (S.ROW + 1.15), L / 2 - 45, S.SOFFIT + 1.40 + z), (0.045, L + 90, 0.045))
    for y in range(-90, int(L), 2):
        b.add((s * (S.ROW + 1.15), y + 0.2, S.SOFFIT + 1.98), (0.06, 0.06, 1.2))
    b.add((s * (S.ROW + 0.75), L / 2 - 45, S.SOFFIT + 1.38), (0.9, L + 90, 0.05))
    b.add((s * (S.ROW + 1.22), L / 2 - 45, S.SOFFIT + 1.22), (0.10, L + 90, 0.16))
obj(b.mesh("railing", steel))
bark = M.flat("bark", (0.035, 0.030, 0.026, 1), 0.8)


def tree(x, y, h):
    """bare street tree"""
    V, F_ = [], []

    def limb(p, d, l, rad, n):
        q = d.to_track_quat("Z", "Y")
        k = len(V)
        e = p + d * l
        r2 = rad * 0.72
        for c0, rr in ((p, rad), (e, r2)):
            V.extend(
                c0 + q @ Vector((rr * math.cos(a * math.pi / 3), rr * math.sin(a * math.pi / 3), 0)) for a in range(6)
            )
        F_.extend((k + a, k + (a + 1) % 6, k + 6 + (a + 1) % 6, k + 6 + a) for a in range(6))
        if n:
            for _ in range(g.choice((2, 3, 3))):
                dd = (d + Vector((g.gauss(0, 0.42), g.gauss(0, 0.42), g.uniform(0, 0.25)))).normalized()
                limb(e, dd, l * g.uniform(0.62, 0.86), r2 * g.uniform(0.6, 0.85), n - 1)

    limb(Vector((0, 0, 0)), Vector((g.gauss(0, 0.04), g.gauss(0, 0.04), 1)).normalized(), h * 0.30, 0.11, 6)
    obj(mesh("tree", V, F_, bark, True), T((x, y, 0.1)))


for x, y, h in ((-19.5, 10.1, 7), (19, 10.2, 7.5), (31, -3, 8), (43, 10.2, 7), (57, -3, 7.5), (27, 10.2, 8)):
    tree(x, y, h)
# street furniture
FL.put("hydrant", 7.7, 13.4, 0.14, 40)
FL.put("hydrant", -13.2, -2.9, 0.14, 200)
FL.put("bin", 7.75, 10.6, 0.14, 200)
FL.put("bin", -7.7, 13.6, 0.14, 170)
FL.put("bin", -15.6, 10.4, 0.14, 90)
for x_, y_, a_ in ():  # two clean cones always looked dropped in
    FL.put(CONE, x_, y_, 0, a_)
bag = S.kit("trashbag")
for me_, _ in bag.values():  # thin dusty plastic, not foil
    for m_ in me_.materials:
        b_ = next((n_ for n_ in m_.node_tree.nodes if n_.type == "BSDF_PRINCIPLED"), None)
        if b_:
            for q_ in ("Roughness", "Metallic"):
                [m_.node_tree.links.remove(l_) for l_ in list(b_.inputs[q_].links)]
            b_.inputs["Roughness"].default_value = 0.42
            b_.inputs["Metallic"].default_value = 0
            b_.inputs["Specular IOR Level"].default_value = 0.35
can = S.kit("metal_trash_can")
box = S.kit("cardboard_box_01")
car = S.kit("covered_car")
ub = S.kit("utility_box_02")
lamp = S.kit("street_lamp_01")
for x, y, a, z in ((-7.6, 27.4, 130, 0.14), (-7.9, 28.1, 250, 0.14), (7.9, 23, 40, 0.14), (7.6, 23.6, 200, 0.14)):
    S.place(bag, list(bag), T((x, y, z)) @ rz(a))
for me_, _ in box.values():  # a carton that has been rained on and trodden flat
    for m_ in me_.materials:
        b_ = next((n_ for n_ in m_.node_tree.nodes if n_.type == "BSDF_PRINCIPLED"), None)
        k_ = b_.inputs["Base Color"].links if b_ else None
        if k_:
            x_ = m_.node_tree.nodes.new("ShaderNodeMix")
            x_.data_type = "RGBA"
            x_.blend_type = "MULTIPLY"
            x_.inputs[0].default_value = 1
            x_.inputs[7].default_value = (0.34, 0.29, 0.24, 1)
            m_.node_tree.links.new(k_[0].from_socket, x_.inputs[6])
            m_.node_tree.links.new(x_.outputs[2], b_.inputs["Base Color"])
S.place(box, list(box), T((-8.5, 16.6, 0.14)) @ rz(24) @ Matrix.Diagonal((1.12, 1.05, 0.30, 1)))
S.place(ub, list(ub), T((10.6, 21.5, 0.14)) @ rz(-90))
man = S.kit("water_manhole_cover")
S.place(man, list(man), T((1.2, 7.4, -0.058)) @ rz(20), origin=(0, 0, 0))
for x, y, a in ():
    S.place(car, list(car), T((x, y, 0)) @ rz(a), origin=(0, 0, 0))
leafm = [M.flat("leaf", M.rgb(c), 0.28) for c in ("44301a", "2c2013", "574420", "241a11")]
pap = [M.flat("lit", M.rgb(c), 0.7) for c in ("b8b4a8", "8a8478", "a89a70", "5a3a2a")]
lk = random.Random(33)
leafm += [M.flat("leaf", M.rgb(c), 0.30) for c in ("5c4119", "46260f", "3a2a16")]


def leaf(a):
    """one wet leaf, `a` long from middle to tip: pointed, saw-edged, folded a little along the rib and lifting at the ends, with its stalk"""
    n = 9
    w = lk.uniform(0.42, 0.62)
    fold = lk.uniform(0.05, 0.30)
    lift = lk.uniform(0.0, 0.22)
    bend = lk.uniform(-0.25, 0.25)
    V = []
    F = []
    for i in range(n + 1):
        q = i / n
        h = w * math.sin(math.pi * q**0.75) ** 0.8 * (1 + (0.10 if i % 2 else -0.06)) if 0 < i < n else 0.0
        x_ = (q * 2 - 1) * a
        c_ = bend * a * (q * 2 - 1) ** 2
        z_ = lift * a * (q * 2 - 1) ** 2 + 0.002
        V += [(x_, c_, z_), (x_, c_ + h * a, z_ + fold * h * a), (x_, c_ - h * a, z_ + fold * h * a * 0.6)]
    for i in range(n):
        k_ = 3 * i
        F += [(k_, k_ + 3, k_ + 4, k_ + 1), (k_, k_ + 2, k_ + 5, k_ + 3)]
    k_ = len(V)
    s_ = a * 0.035
    V += [
        (-a, bend * a - s_, lift * a + 0.002),
        (-a, bend * a + s_, lift * a + 0.002),
        (-a * 1.55, bend * a * 1.7 + s_ * 0.5, 0.003),
        (-a * 1.55, bend * a * 1.7 - s_ * 0.5, 0.003),
    ]
    F.append((k_, k_ + 1, k_ + 2, k_ + 3))
    return V, F


ck = random.Random(21)
heap = [ck.uniform(9.8, 60) for _ in range(34)]
for k in range(520):  # wet leaves and paper lie along the kerb and in corners
    s = g.choice((-1, 1))
    y = g.uniform(3, 60) ** 1.0
    edge = g.random()
    x = (
        s * (6.5 - abs(g.gauss(0, 0.22)))
        if edge < 0.6
        else s * (11.0 - abs(g.gauss(0, 0.3)))
        if edge < 0.8
        else s * g.uniform(1, 10.8)
    )
    if y < 9.3:
        x = g.uniform(-6, 6) if g.random() < 0.3 else x
    elif edge < 0.6 and ck.random() < 0.85:
        y = ck.choice(heap) + ck.gauss(0, 0.30)
        x = s * (6.5 - abs(ck.gauss(0, 0.09)))  # the water leaves them in heaps against the kerb
    z = 0.012 if abs(x) < 6.6 else 0.148
    a = g.uniform(0.025, 0.06) * (1.6 if g.random() < 0.15 else 1)
    e = [
        (
            a * math.cos(q * math.pi / 4) * g.uniform(0.5, 1.1),
            a * math.sin(q * math.pi / 4) * g.uniform(0.4, 0.9),
            g.uniform(0, 0.008),
        )
        for q in range(8)
    ]
    e = [(x_ * (1.25 if i_ % 2 else 0.62), y_ * (1.1 if i_ % 2 else 0.55), z_ * 2) for i_, (x_, y_, z_) in enumerate(e)]
    m_ = g.choice(leafm[:4] if g.random() < 0.93 else pap)
    w_ = rz(g.uniform(0, 360))
    if m_ in pap:
        obj(mesh("leaf", e, [tuple(range(8))], m_), T((x, y, z)) @ w_)
    else:
        obj(mesh("leaf", *leaf(a * 1.15), lk.choice(leafm + leafm[4:])), T((x, y, z - 0.004)) @ w_)
mk = random.Random(9)
butt = [M.flat("butt", (0.55, 0.50, 0.42, 1), 0.8), M.flat("cork", (0.34, 0.20, 0.09, 1), 0.8)]
for k in range(900):
    y = mk.uniform(9.6, 30)
    x = -6.52 + abs(mk.gauss(0, 0.07 if mk.random() < 0.8 else 0.3))
    a = mk.uniform(0.006, 0.028)
    e = [
        (
            a * math.cos(q * math.pi / 3) * mk.uniform(0.4, 1.3),
            a * math.sin(q * math.pi / 3) * mk.uniform(0.3, 1),
            mk.uniform(0, 0.006),
        )
        for q in range(6)
    ]
    obj(
        mesh("muck", e, [tuple(range(6))], (leafm[:4] + leafm[:4] + leafm[:3])[mk.randrange(11)]),
        T((x, y, 0.009)) @ rz(mk.uniform(0, 360)),
    )


def stub(x0, x1, r_=0.0039):
    V = [(x_, r_ * math.cos(q * math.pi / 4), r_ * math.sin(q * math.pi / 4)) for x_ in (x0, x1) for q in range(8)]
    return V, [(q, (q + 1) % 8, 8 + (q + 1) % 8, 8 + q) for q in range(8)] + [tuple(range(8)), tuple(range(8, 16))]


for k in range(40):
    mk.choice(butt)
    w_ = T((mk.choice((-6.45, -6.75, -7.2)) + mk.gauss(0, 0.12), mk.uniform(10, 24), 0.006 if k % 3 else 0.147)) @ rz(
        mk.uniform(0, 360)
    )
    obj(mesh("butt", *stub(0, 0.011), butt[0]), w_)
    obj(mesh("butt", *stub(-0.017, 0), butt[1]), w_)
for k in range(0, 5):
    for s in (-1, 1):
        for j in range(g.randint(2, 6)):
            b = Box()
            w1, h1 = g.choice(((0.10, 0.10), (0.21, 0.28), (0.14, 0.2), (0.28, 0.21)))
            f = g.choice((0, 1))
            b.add((0, 0, 0), (w1, 0.003, h1), R(g.uniform(-0.12, 0.12), 3, "Y"))
            obj(
                b.mesh("bill", g.choice(POST + pap)),
                T((s * S.ROW + g.uniform(-0.06, 0.06), Y0 + k * S.BENT - 0.205, g.uniform(1.1, 2.1))),
            )
for s in (-1, 1):
    for y in (19.4, 30.8, 42.5):
        b = Box()
        b.add((s * 7.25, y, 0.75), (0.07, 0.07, 1.25))
        b.add((s * 7.25, y, 1.5), (0.22, 0.16, 0.42))
        bevel(obj(b.mesh("meter", dark)), 0.02, 3)
tick("furniture")
# signals over the stop line, facing the camera
red, amber, green, off = (
    M.glow("red", (1, 0.025, 0.012, 1), 9),
    M.glow("amb", (1, 0.4, 0.02, 1), 50),
    M.glow("grn", (0.02, 1, 0.45, 1), 45),
    M.flat("off", (0.02, 0.012, 0.008, 1), 0.2),
)
for x, y in ((-2.7, 11.1), (2.9, 11.1), (-2.7, 11.1 + 4 * S.BENT), (2.9, 11.1 + 4 * S.BENT)):
    for o in S.signal(yellow, dark, (red, None, None), off):
        o.matrix_world = T((x, y, 5.02)) @ o.matrix_world
    b = Box()
    b.add((x, y + 0.02, 5.46), (0.05, 0.05, 0.56))
    obj(b.mesh("hang", dark))
tick("signals")


# sodium-free LED street lights under the structure, distant traffic, sky
def lampat(loc, c, p, size=0.25, kind="AREA", aim=None):
    l = bpy.data.lights.new("l", kind)
    l.color = c[:3]
    l.energy = p
    if kind == "AREA":
        l.size = size
    else:
        l.shadow_soft_size = size
    if kind == "SPOT":
        l.spot_size = math.radians(70)
        l.spot_blend = 0.8
    o = bpy.data.objects.new("l", l)
    o.matrix_world = T(loc) @ (
        (Vector(aim) - Vector(loc)).to_track_quat("-Z", "Y").to_matrix().to_4x4() if aim else Matrix()
    )
    sc.collection.objects.link(o)
    return o


for p_, a_, e_ in (
    ((-13.5, 3.2, 0.5), (-6, 3.6, 7), 170),
    ((-13.5, -4.5, 0.5), (-5, 1.0, 7), 90),
    ((-3, 2.5, 0.3), (-2, 3, 8), 110),
):  # what the wet crossing and the shopfronts throw back up at the steel
    o_ = lampat(p_, (1, 0.80, 0.58), e_, 3.2, "AREA", a_)
    o_.visible_camera = o_.visible_glossy = o_.visible_transmission = False
for k in range(0, S.FAR - 1):
    s = 1 if k % 2 else -1
    y = Y0 + k * S.BENT + 0.5
    x = s * (S.ROW - 1.7)
    b = Box()
    b.add((x, y, 5.3), (0.62, 0.26, 0.10))
    bevel(obj(b.mesh("head", alu)), 0.02)
    b = Box()
    b.add((x, y, 5.245), (0.44, 0.18, 0.012))
    obj(b.mesh("led", M.glow("led", (1, 0.74, 0.44, 1), 55)))
    lampat((x, y, 5.2), (1, 0.74, 0.44), 190, 0.3)
hl, tl = M.glow("hl", (1, 0.95, 0.86, 1), 130), M.glow("tl", (1, 0.02, 0.012, 1), 14)
hoff, toff = (
    M.flat("hoff", (0.35, 0.36, 0.37, 1), 0.12, 0.4, 1.0),
    M.flat("toff", (0.12, 0.006, 0.005, 1), 0.15, 0, 1.0),
)
PAINT = [
    M.flat("p", c, 0.32, k, 1.0)
    for c, k in (
        ((0.012, 0.013, 0.015, 1), 0.2),
        ((0.24, 0.25, 0.26, 1), 0.8),
        ((0.55, 0.55, 0.54, 1), 0.0),
        ((0.03, 0.05, 0.09, 1), 0.5),
        ((0.10, 0.012, 0.010, 1), 0.3),
    )
]
RIG = []  # (empty, metres per second along y or x)


def rig(before, v, axis):
    e = bpy.data.objects.new("rig", None)
    sc.collection.objects.link(e)
    for o in [o for o in sc.collection.objects if o.name not in before and o is not e]:
        w = o.matrix_world.copy()
        o.parent = e
        o.matrix_world = w
    RIG.append((e, v, axis))


def names():
    return set(o.name for o in sc.collection.objects)


def drive(kind, col, x, y, coming):
    FL.car(kind, hl if coming else None, None if coming else tl, T((x, y, 0)) @ rz(0 if coming else 180))
    d = -1 if coming else 1
    for q in (-0.62, 0.62):
        lampat((x + q, y + d * 2.5, 0.72), (1, 0.95, 0.86), 420, 0.05, "SPOT", (x + q * 1.3, y + d * 30, -0.1))
    if not coming:
        for q in (-0.7, 0.7):
            lampat((x + q, y - 2.55, 0.85), (1, 0.03, 0.02), 5, 0.12)


for j_, (kind, col, x, y, c0) in enumerate(
    (
        ("suv", 0, -2.5, 49, 1),
        ("sedan", 2, -2.4, 63, 1),
        ("suv", 1, -2.6, 84, 1),
        ("sedan", 0, 2.55, 37, 0),
        ("suv", 2, 2.6, 52, 0),
        ("sedan", 1, 2.4, 77, 0),
        ("suv", 0, -2.4, 120, 1),
        ("sedan", 3, 2.6, 110, 0),
    )
):
    y, v_ = (float(q) for q in opt("--sb", "49,0").split(",")) if j_ == 0 else (y, 0 if y < 95 else (-7 if c0 else 7))
    q0 = names()
    drive(kind, col, x, y, c0)
    rig(q0, v_, 1)  # --sb Y,V: where the first oncoming car is and how fast it comes
if "--hero" in A:  # this car comes close: lacquer, a driver, turning wheels
    import hero

    e_, v_, _ = RIG[0]
    kid = next(o for o in e_.children if o.type == "MESH" and o.data.name.startswith("car_"))
    st_ = g.getstate()
    before = names()
    person(kid.matrix_world @ T((0.42, -0.42, 0.24)), True, "driver")
    g.setstate(st_)
    for o in [o for o in sc.collection.objects if o.name not in before]:
        w_ = o.matrix_world.copy()
        o.parent = e_
        o.matrix_world = w_
    if "--beam" in A:  # dipped beams from the lamps themselves: a pool of light on the wet road ahead
        for o in [o for o in e_.children if o.type == "LIGHT" and o.data.type == "SPOT"]:
            p_ = o.matrix_world.translation.copy()
            p_.y = kid.matrix_world.translation.y - 2.98
            p_.z = 0.86
            o.data.energy = 260
            o.matrix_world = T(p_) @ ((Vector((p_.x, p_.y - 13, 0)) - p_).to_track_quat("-Z", "Y").to_matrix().to_4x4())
    print("hero", kid.data.name, hero.dress(kid, e_, v_, 24, person))
y = 38
for s in (-1, 1):  # parked, bumper to bumper
    y = 20.6 if s < 0 else 25
    while y < 150:
        if y in (20.6, 25):
            FL.car(
                "sedan",
                None,
                None,
                T((s * 5.55, y, 0)) @ rz((0 if s < 0 else 180) + 0.8 * s),
                "sentra" if s < 0 else "impala",
                3 if s < 0 else 4,
            )
        elif g.random() < 0.92:
            FL.car(
                g.choice(("sedan", "sedan", "suv")),
                None,
                None,
                T((s * 5.55 + g.uniform(-0.1, 0.1), y, 0)) @ rz((0 if s < 0 else 180) + g.uniform(-1.5, 1.5)),
            )
        y += g.uniform(5.3, 6.6)
# the avenue bends away in the distance: dusk haze over a dark terrace with a few lamps closes the view
sk = random.Random(41)


def skyline(x, y, along, z0, col):
    """a hazy terrace: stepped roofs, bulkheads, water tanks, and windows in rows on the faces, a few of them lit"""
    b = Box()
    q = Box()
    dk = Box()
    c = -60
    ax = along == "x"
    face = -1 if ax else -math.copysign(1, x)
    put = lambda B_, u, dep, z, wu, wd, hz: B_.add(
        (x + u, y + dep, z) if ax else (x + dep, y + u, z), (wu, wd, hz) if ax else (wd, wu, hz)
    )
    while c < 60:
        w = sk.uniform(5, 13)
        h = z0 * sk.uniform(0.65, 1.35)
        dep = sk.uniform(-3, 3)
        u = c + w / 2
        put(b, u, dep, h / 2, w, 1, h)
        put(b, u, dep, h + 0.2, w + 0.3, 1.3, 0.4)
        f = dep + face * 0.53
        if sk.random() < 0.6:
            put(b, u + sk.uniform(-w / 4, w / 4), dep, h + 1.2, sk.uniform(1.6, 2.6), 1, 2.4)
        if sk.random() < 0.3:
            uu = u + sk.uniform(-w / 4, w / 4)
            put(b, uu, dep, h + 3.6, 1.9, 1.6, 2.2)
            put(b, uu, dep, h + 4.9, 1.1, 1, 0.5)
            [put(b, uu + e, dep, h + 1.4, 0.12, 0.12, 2.6) for e in (-0.8, 0, 0.8)]
        n = max(2, int(w / 1.9))
        z = 4.6
        while z < h - 1.2:
            for i in range(n):
                put(q if sk.random() < 0.16 else dk, c + (i + 0.5) * w / n, f, z, 0.85, 0.04, 1.4)
            z += 3.1
        c += w
    obj(b.mesh("bend", M.glow("haze", col, 1.0)))
    obj(dk.mesh("fardark", M.glow("haze", tuple(v * 0.62 for v in col[:3]) + (1,), 1.0)))
    obj(q.mesh("farwin", M.glow("fw", (1, 0.74, 0.46, 1), 0.30)))


skyline(0, L + 8, "x", 9, (0.020, 0.023, 0.032, 1))
skyline(0, L + 40, "x", 15, (0.040, 0.048, 0.068, 1))
skyline(0, L + 90, "x", 19, (0.07, 0.082, 0.11, 1))
for k in range(26):
    b = Box()
    b.add((g.uniform(-9, 9), L + 5.4, g.choice((0.7, 0.7, 0.7, 3, 5.4))), (0.25, 0.05, 0.2))
    obj(b.mesh("far", M.glow("farl", g.choice(((1, 0.75, 0.45, 1), (1, 0.95, 0.85, 1), (1, 0.05, 0.02, 1))), 18)))
for sx in (-1, 1):  # the cross street closes too
    st_ = g.getstate()
    g.seed(77 + sx)
    row(lambda c, sx=sx: T((sx * 88, c - 14, 0)) @ rz(-90 * sx), 0, 36, 3, lambda y: False)
    g.setstate(st_)  # a real terrace across the end
    for d, z1, c1 in ((118, 8, (0.050, 0.058, 0.080, 1)), (165, 12, (0.105, 0.12, 0.165, 1))):
        skyline(sx * d, 3.6, "y", z1, c1)
    for k in range(14):
        b = Box()
        b.add((sx * 87.3, g.uniform(-2, 9), g.choice((0.7, 0.7, 2.6, 4.5))), (0.05, 0.25, 0.2))
        obj(b.mesh("far", M.glow("farl", (1, 0.8, 0.55, 1), 14)))
    x = 14.5
    while x < 80:
        for yy, a0 in ((8.05, 90), (-0.85, 90)):
            if sx > 0 and g.random() < 0.85:
                FL.car(
                    g.choice(("sedan", "sedan", "suv")), None, None, T((sx * x, yy, 0)) @ rz(a0 + g.uniform(-1.5, 1.5))
                )
        x += g.uniform(5.3, 6.4)
NOSE = (
    3.0 if "--beam" in A else 2.5
)  # lamps sit ahead of the bumper; at 2.5 m they were inside the longer cars and lit nothing
for x, y, k_ in ((38.0, 4.4, "taxi"), (61.0, 4.2, "suburban")):
    q0 = names()
    FL.car("sedan", hl, None, T((x, y, 0)) @ rz(-90), k_, 0)
    for q in (-0.62, 0.62):
        lampat(
            (x - NOSE, y + q, 0.72),
            (1, 0.95, 0.86),
            420,
            0.05,
            "SPOT",
            (x - (18 if "--beam" in A else 30), y + q * 1.3, -0.1),
        )
    rig(q0, opt("--crossv", 0.0), 0)
for x, y, a in (
    (-13.4, 10.0, 0),
    (-13.9, 10.3, 80),
    (-12.9, 10.2, 200),
    (-11.6, -4.7, 120),
    (-11.1, -4.8, 20),
    (-11.9, -4.9, 220),
):
    S.place(bag, list(bag), T((x, y, 0.14)) @ rz(a))
for x in (-20, 24, 46):
    lampat((x, 9.6, 6.6), (1, 0.74, 0.44), 260, 0.3)
    b = Box()
    b.add((x, 10.0, 3.4), (0.12, 0.12, 6.6))
    b.add((x, 9.5, 6.68), (0.08, 1.1, 0.07))
    b.add((x, 9.1, 6.66), (0.26, 0.6, 0.09))
    obj(b.mesh("pole", alu))
    b = Box()
    b.add((x, 9.1, 6.605), (0.18, 0.44, 0.012))
    obj(b.mesh("led", M.glow("led", (1, 0.74, 0.44, 1), 55)))


def tank(x, y):
    """a wooden water tank on whatever roof is under (x, y)"""
    bpy.context.view_layer.update()
    hit, p, *_ = sc.ray_cast(bpy.context.evaluated_depsgraph_get(), Vector((x, y, 60)), Vector((0, 0, -1)))
    z = p.z if hit else 9
    print("tank on", hit, round(z, 2))
    r = 1.75
    n = 28
    V, F = [], []
    for rr, h in ((r, 2.9), (r * 0.97, 6.4), (r * 1.07, 6.4), (0.05, 7.7)):
        V += [(x + rr * math.cos(i * 2 * math.pi / n), y + rr * math.sin(i * 2 * math.pi / n), z + h) for i in range(n)]
    for j in range(3):
        F += [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for i in range(n)]
    F.append(tuple(range(n))[::-1])
    obj(mesh("tank", V, F, wood))
    b = Box()
    for i in range(4):
        b.add((x + (1.2 if i % 2 else -1.2), y + (1.2 if i > 1 else -1.2), z + 1.45), (0.16, 0.16, 2.9))
    b.add((x, y, z + 2.8), (3.3, 3.3, 0.2))
    for s in (-1.2, 1.2):
        b.add((x + s, y, z + 1.4), (0.07, 3.4, 0.07), R(0.86, 3, "X"))
        b.add((x + s, y, z + 1.4), (0.07, 3.4, 0.07), R(-0.86, 3, "X"))
        b.add((x, y + s, z + 1.4), (3.4, 0.07, 0.07), R(0.86, 3, "Y"))
    for k in range(6):
        b.add((x, y, z + 3.2 + k * 0.6), (r * 2 + 0.03, 0.02, 0.04))
    obj(b.mesh("tanklegs", dark))


for q_ in opt("--tanks", "").split(";"):
    if q_:
        tank(*(float(v) for v in q_.split(",")))
tick("cars")


# train: stainless R188, windows lit, passing overhead left to right on the near track
def steam(x, y, w=0.9, h=4.2, dens=1.5):
    """warm vapour from a manhole: a cone of 4D noise that rises, leans left to right and thins out"""
    b = Box()
    b.add((x + 0.6, y, h / 2 + 0.02), (3.2, 2.0, h))
    o = obj(b.mesh("steam", bpy.data.materials.new("steam")))
    m = o.data.materials[0]
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    N = nt.nodes.new
    Lk = nt.links.new

    def mt(op, a, b_=None):
        n = N("ShaderNodeMath")
        n.operation = op
        [
            Lk(v, n.inputs[i]) if hasattr(v, "node") else setattr(n.inputs[i], "default_value", v)
            for i, v in enumerate((a, b_))
            if v is not None
        ]
        return n.outputs[0]

    ge = N("ShaderNodeNewGeometry")
    sp = N("ShaderNodeSeparateXYZ")
    Lk(ge.outputs["Position"], sp.inputs[0])
    X, Y, Z = sp.outputs
    no = N("ShaderNodeTexNoise")
    no.noise_dimensions = "4D"
    no.inputs["Scale"].default_value = 1.5
    no.inputs["Detail"].default_value = 5
    no.inputs["Distortion"].default_value = 0.8
    tv = N("ShaderNodeValue")
    mp = N("ShaderNodeCombineXYZ")
    Lk(mt("SUBTRACT", X, mt("MULTIPLY", Z, 0.30)), mp.inputs[0])
    Lk(Y, mp.inputs[1])
    Lk(mt("SUBTRACT", mt("MULTIPLY", Z, 0.7), tv.outputs[0]), mp.inputs[2])
    Lk(mp.outputs[0], no.inputs["Vector"])
    M.STEAM.append(no)
    STV.append(tv)
    cx = mt("SUBTRACT", X, mt("ADD", x, mt("MULTIPLY", mt("POWER", Z, 1.25), 0.24)))
    rr = mt("SQRT", mt("ADD", mt("MULTIPLY", cx, cx), mt("POWER", mt("SUBTRACT", Y, y), 2.0)))
    wd = mt("ADD", 0.16, mt("MULTIPLY", Z, 0.27))
    fall = mt("MAXIMUM", mt("SUBTRACT", 1.0, mt("DIVIDE", rr, wd)), 0.0)
    top = mt("MAXIMUM", mt("SUBTRACT", 1.0, mt("DIVIDE", Z, h)), 0.0)
    de = mt(
        "MULTIPLY",
        mt("MULTIPLY", mt("MAXIMUM", mt("SUBTRACT", no.outputs[0], 0.40), 0.0), 9.0 * dens),
        mt("MULTIPLY", fall, top),
    )
    v = N("ShaderNodeVolumeScatter")
    Lk(de, v.inputs["Density"])
    v.inputs["Anisotropy"].default_value = 0.35
    o2 = N("ShaderNodeOutputMaterial")
    Lk(v.outputs[0], o2.inputs["Volume"])


STV = []
if "--steam" in A:
    steam(*(float(v) for v in opt("--steam", "").split(",")))
import train as TR

TX = -2.35 - 2.25  # near-left track
if "--train" in A:
    q0 = names()
    TR.train(T((opt("--tx", TX), opt("--train", 0.0), S.SOFFIT + 1.52)))
    cn = random.Random(7)
    wt = M.flat("tw", (0.7, 0.7, 0.7, 1), 0.5)
    blu = M.flat("mta", M.rgb("0f3f96"), 0.4)
    amb_ = M.glow("dst", (1, 0.42, 0.06, 1), 5)
    pur = M.glow("pur", (0.45, 0.06, 0.42, 1), 1.6)
    for k in range(11):
        C_ = T((opt("--tx", TX), opt("--train", 0.0) + k * TR.CAR, S.SOFFIT + 1.52))
        no_ = str(7211 + k * cn.randint(1, 3) + k * 3)
        for sd in (-1, 1):
            F_ = C_ @ T((sd * (TR.HW + 0.034), 0, 0)) @ rz(90 * sd)
            for y_ in (-6.9, 6.9):
                words(no_, 0.15, dark, F_ @ T((y_, 0, 1.72)), narrow)
            for y_ in (-3.4, 3.4):
                b = Box()
                b.add((y_, 0, 1.70), (0.24, 0.004, 0.24))
                obj(b.mesh("logo", blu), F_)
                words("MTA", 0.10, wt, F_ @ T((y_, -0.004, 1.70)), narrow)
                b = Box()
                b.add((y_ + 0.9, 0, 3.02), (1.05, 0.01, 0.17))
                obj(b.mesh("destbox", dark), F_)
                words("7  FLUSHING", 0.13, amb_, F_ @ T((y_ + 0.9, -0.012, 3.02)), narrow)
            for _ in range(cn.randint(3, 6)):
                person(
                    C_
                    @ T((sd * cn.uniform(0.78, 0.98), cn.choice((-5.1, 0, 5.1)) + cn.uniform(-0.5, 0.5), 0.95))
                    @ rz(cn.uniform(0, 360)),
                    False,
                    "rider",
                )
            for _ in range(cn.randint(3, 7)):
                person(
                    C_ @ T((sd * 0.98, cn.choice((-1, 1)) * cn.uniform(1, 4.1), 0.95)) @ rz(sd * -90 + 180),
                    True,
                    "rider",
                )
            for _ in range(cn.randint(5, 10)):
                person(
                    C_ @ T((sd * cn.uniform(0.35, 0.85), cn.uniform(-6.8, 6.8), 0.95)) @ rz(cn.uniform(0, 360)),
                    False,
                    "rider",
                )  # rush hour: people standing the whole length
        for _ in range(g.randint(7, 15)):
            st = g.random() < 0.5
            q = g.choice((-1, 1))
            person(
                T(
                    (
                        opt("--tx", TX) + (g.uniform(-0.55, 0.55) if st else q * 0.98),
                        opt("--train", 0.0) + k * TR.CAR + g.uniform(-6.6, 6.6),
                        S.SOFFIT + 1.52 + 0.95,
                    )
                )
                @ rz(g.uniform(0, 360) if st else q * -90 + 180),
                not st,
                "rider",
            )
    for k in range(11):  # the lit windows slide along the house fronts: one lamp per stretch between the doors
        for sd in (-1, 1):
            for y_, w_ in ((-3.6, 2.6), (3.0, 1.7)):
                p_ = (
                    opt("--tx", TX) + sd * (TR.HW + 0.10),
                    opt("--train", 0.0) + k * TR.CAR + y_,
                    S.SOFFIT + 1.52 + 2.38,
                )
                o_ = lampat(
                    p_,
                    ((1, 0.90, 0.74), (0.92, 0.97, 1))[k * 7 % 3 > 0],
                    opt("--winlight", 30.0) * w_,
                    w_,
                    "AREA",
                    (p_[0] + sd * 3, p_[1], p_[2] - 1.1),
                )
                o_.data.shape = "RECTANGLE"
                o_.data.size_y = 0.8
                o_.data.spread = math.radians(52)
                R_ = Matrix(((0, 0.344 * sd, -sd * 0.939), (1, 0, 0), (0, 0.939, 0.344))).to_4x4()
                o_.matrix_world = T(p_) @ R_
                o_.visible_camera = o_.visible_glossy = o_.visible_transmission = False
    rig(q0, opt("--trainv", 0.0), 1)
ARC = None
if "--arc" in A:  # the shoe skips on a wet third rail: blue-white, a few frames.  --arc FRAME,Y
    af_, ay_ = (float(q) for q in opt("--arc", "").split(","))
    ARC = [
        (lampat((opt("--tx", TX) + 1.45, ay_, S.SOFFIT + 1.80), (0.55, 0.72, 1), 0, 0.10, "POINT"), 1, af_),
        (lampat((opt("--tx", TX) - 1.45, ay_ - 0.4, S.SOFFIT + 1.80), (0.55, 0.72, 1), 0, 0.10, "POINT"), 0.7, af_),
    ]


def world():
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    n = w.node_tree
    e = n.nodes.new("ShaderNodeTexEnvironment")
    e.image = bpy.data.images.load(f"{M.TEX}/qwantani_dusk_2_puresky.hdr")
    b = n.nodes["Background"]
    b.inputs[1].default_value = opt("--sky", 0.42)
    h = n.nodes.new("ShaderNodeMix")
    h.data_type = "RGBA"
    h.blend_type = "MULTIPLY"
    h.inputs[0].default_value = 1
    h.inputs[7].default_value = (0.60, 0.80, 1.06, 1)
    n.links.new(e.outputs[0], h.inputs[6])
    n.links.new(h.outputs[2], b.inputs[0])


world()
if opt("--haze", 0.0022) > 0:  # damp air: lamps get a halo and the far end of the street goes soft
    b = Box()
    b.add((0, 45, 14), (240, 300, 30))
    hz = bpy.data.materials.new("haze_air")
    hz.use_nodes = True
    nt = hz.node_tree
    nt.nodes.clear()
    v = nt.nodes.new("ShaderNodeVolumeScatter")
    v.inputs["Density"].default_value = opt("--haze", 0.0022)
    v.inputs["Anisotropy"].default_value = 0.55
    v.inputs["Color"].default_value = (0.9, 0.94, 1, 1)
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(v.outputs[0], o.inputs["Volume"])
    obj(b.mesh("air", hz))
c = bpy.data.cameras.new("c")
cam = bpy.data.objects.new("c", c)
sc.collection.objects.link(cam)
sc.camera = cam
c.lens = opt("--lens", 28.0)
c.sensor_width = 36
c.clip_end = 600
cam.location = (opt("--px", -1.1), opt("--py", 0.4), opt("--pz", 1.52))
cam.rotation_euler = Euler((math.radians(opt("--pitch", 94.5)), 0, math.radians(opt("--yaw", -3.0))))
c.dof.use_dof = True
c.dof.focus_distance = opt("--focus", 14.0)
c.dof.aperture_fstop = opt("--fstop", 2.0)
sc.render.engine = "CYCLES"
cy = sc.cycles
print("rendering on", paths.use_gpu(sc))
sc.render.use_simplify = True
cy.texture_limit_render = str(int(opt("--texlimit", 2048)))
cy.texture_limit = "2048"  # one copy of the scene, 2K textures: 15 GB was too much for a shared Mac
cy.samples = SPP
cy.denoising_prefilter = "ACCURATE"
cy.use_adaptive_sampling = True
cy.adaptive_threshold = opt("--adapt", 0.02)
cy.use_denoising = True
cy.denoiser = "OPENIMAGEDENOISE"
cy.sample_clamp_indirect = opt("--clamp", 6.0)
cy.max_bounces = 8
cy.volume_bounces = 1
cy.transmission_bounces = 8
cy.caustics_reflective = False
cy.caustics_refractive = False
r = sc.render
r.resolution_x = W
r.resolution_y = W * 9 // 16
r.filepath = os.path.abspath(A[0])
r.image_settings.file_format = "OPEN_EXR" if A[0].endswith("exr") else "PNG"
r.image_settings.color_depth = "16" if A[0].endswith("exr") else "8"
if "--crop" in A:
    q = [float(v) for v in opt("--crop", "").split(",")]
    r.use_border = r.use_crop_to_border = True
    r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = q
STAGE = opt("--stage", "")  # for the making-of: the same street as wire, clay, paint (daylight, dry), lamps (dusk, dry)
if STAGE:
    bg = sc.world.node_tree.nodes["Background"]
    if STAGE != "lamps":
        [setattr(o.data, "energy", 0) for o in bpy.data.objects if o.type == "LIGHT"]
    if STAGE in ("wire", "clay"):
        [sc.world.node_tree.links.remove(k_) for k_ in list(bg.inputs[0].links)]
        bg.inputs[0].default_value = (0.004, 0.007, 0.012, 1) if STAGE == "wire" else (0.80, 0.88, 1, 1)
        bg.inputs[1].default_value = 1.0
        ov = bpy.data.materials.new("stage")
        ov.use_nodes = True
        nt = ov.node_tree
        nt.nodes.clear()
        o = nt.nodes.new("ShaderNodeOutputMaterial")
        if STAGE == "clay":
            q = nt.nodes.new("ShaderNodeBsdfPrincipled")
            q.inputs["Base Color"].default_value = (0.42, 0.41, 0.40, 1)
            q.inputs["Roughness"].default_value = 0.7
        else:
            wf = nt.nodes.new("ShaderNodeWireframe")
            wf.use_pixel_size = True
            wf.inputs[0].default_value = opt("--wirepx", 1.0)
            em = nt.nodes.new("ShaderNodeEmission")
            em.inputs[0].default_value = (0.30, 0.78, 1, 1)
            ds = nt.nodes.new("ShaderNodeEmission")
            ds.inputs[0].default_value = (0.004, 0.007, 0.012, 1)
            q = nt.nodes.new("ShaderNodeMixShader")
            cd = nt.nodes.new("ShaderNodeCameraData")
            mr = nt.nodes.new("ShaderNodeMapRange")
            mr.inputs[1].default_value = 4
            mr.inputs[2].default_value = 110
            mr.inputs[3].default_value = 1.0
            mr.inputs[4].default_value = 0.10
            nt.links.new(cd.outputs[2], mr.inputs[0])
            nt.links.new(mr.outputs[0], em.inputs[1])  # far lines fade, or the end of the street is a solid block
            nt.links.new(wf.outputs[0], q.inputs[0])
            nt.links.new(ds.outputs[0], q.inputs[1])
            nt.links.new(em.outputs[0], q.inputs[2])
        nt.links.new(q.outputs[0], o.inputs[0])
        sc.view_layers[0].material_override = ov
    elif STAGE == "paint":
        bg.inputs[1].default_value = opt("--stagesky", 2.2)
sc.view_settings.view_transform = "AgX"
sc.view_settings.exposure = opt("--ev", 0.0)
tick("setup")
print("objects", len(bpy.data.objects), "tris", sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH"))
if "--glb" in A:  # for the real-time version: meshes once each, modifiers applied, lights listed apart
    import json

    dg = bpy.context.evaluated_depsgraph_get()
    done = {}
    LT = []
    for o in list(bpy.data.objects):
        if o.type == "LIGHT":
            f = o.matrix_world.to_quaternion() @ Vector((0, 0, -1))
            LT.append(
                dict(
                    kind=o.data.type,
                    p=list(o.matrix_world.translation),
                    d=list(f),
                    c=list(o.data.color),
                    e=o.data.energy,
                )
            )
            bpy.data.objects.remove(o)
            continue
        if o.type == "CAMERA":
            continue
        if o.type == "FONT" or o.modifiers:
            k = (
                o.data.name,
                o.type,
                tuple((q.type, getattr(q, "width", 0), getattr(q, "levels", 0)) for q in o.modifiers),
            )
            w = o.matrix_world.copy()
            if k not in done:
                done[k] = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg)
            nm = o.name
            obj(done[k], w, nm + "_g")
            bpy.data.objects.remove(o)
    json.dump(LT, open(opt("--glb", "").replace(".glb", ".lights.json"), "w"))
    bpy.ops.export_scene.gltf(
        filepath=opt("--glb", ""),
        export_format="GLB",
        export_apply=False,
        export_cameras=False,
        export_tangents=False,
        export_image_format="JPEG",
        export_jpeg_quality=88,
    )
    tick("glb")
    sys.exit(0)
if "--save" in A:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(opt("--save", "")))
if "--stat" in A:  # what the scene is made of
    dg = bpy.context.evaluated_depsgraph_get()
    tot = {}
    ins = 0
    for o in sc.collection.objects:
        if o.type in ("MESH", "FONT"):
            k_ = o.data.name.split(".")[0] if not o.modifiers else o.name.split(".")[0] + "+mod"
            key = (k_, o.data.name if not o.modifiers else o.name)
            if key not in tot:
                e = o.evaluated_get(dg).to_mesh()
                tot[key] = len(e.loops) if e else 0
                o.evaluated_get(dg).to_mesh_clear()
    agg = {}
    for (k_, _), v in tot.items():
        q_ = agg.setdefault(k_, [0, 0])
        q_[0] += v
        q_[1] += 1
    print("stat objects", len(sc.collection.objects), "loops", sum(tot.values()))
    [print("stat", k_, v) for k_, v in sorted(agg.items(), key=lambda t: -t[1][0])[:28]]
    print(
        "stat images",
        sum(i.size[0] * i.size[1] * (16 if i.is_float else 4) for i in bpy.data.images) // 10**6,
        "MB",
        len(bpy.data.images),
        "materials",
        len([m for m in bpy.data.materials if m.users]),
    )
    tick("stat")
if "--anim" not in A:
    bpy.ops.render.render(write_still=True)
    tick("render")
    import resource

    print(f"time peak {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2**30:.1f}GB")
    sys.exit(0)
# --anim FIRST,LAST,STEP renders those frames in one process: rigs keyed linearly (so the shutter blurs them), noise seed fixed
f0, f1, fs = (int(v) for v in opt("--anim", "").split(","))
FPS = 24
r.fps = FPS
cy.seed = 5
r.use_persistent_data = False
r.use_motion_blur = True
r.motion_blur_shutter = 0.5
for e, v, ax in RIG:
    if v:
        for f in (0, 600):
            e.location[ax] = v * f / FPS
            e.keyframe_insert("location", index=ax, frame=f)
        for lay in e.animation_data.action.layers:
            for stp in lay.strips:
                for cb in stp.channelbags:
                    for fc in cb.fcurves:
                        fc.extrapolation = "LINEAR"
                        [setattr(kp, "interpolation", "LINEAR") for kp in fc.keyframe_points]
base = os.path.abspath(A[0])[:-4]
for f in range(f0, f1, fs):
    p = f"{base}_{f:04d}.exr"
    if os.path.exists(p):
        continue
    if "--seedf" in A:
        cy.seed = 1000 + f  # new noise every frame: steady.py averages it away
    M.set_time(f / FPS)
    [setattr(v.outputs[0], "default_value", 0.75 * f / FPS) for v in STV]
    sc.frame_set(f)
    for l_, k_, a_ in ARC or ():
        l_.data.energy = 9000 * k_ * {0: 0.5, 1: 1.0, 2: 0.25, 3: 0.8, 4: 0.1, 9: 0.6, 10: 0.2}.get(int(f - a_), 0)
    r.filepath = p + ".part.exr"
    bpy.ops.render.render(write_still=True)
    os.rename(p + ".part.exr", p)
    tick(f"frame {f}")
