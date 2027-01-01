"""Everything that moves against the land: python props.py OUT_DIR [--look NAME,..]   -> OUT/props.glb
The wagon and its wheels, the guns and the hands that hold them, vultures, bats, the balloon, the mine cart, dynamite,
the supply crate, tumbleweed, rocks to hide behind, pillars, hats, sacks. Soft shade from all round is baked into the
corners' colours (as a square root, like the land's); the game adds the sun. Each thing is a node by its name; moving
parts are nodes called NAME.part. Materials: wood and rock (with the land's grain), paint, metal, gloss, cloth."""
import sys, os, math, random, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); OUT = os.path.abspath(sys.argv[1])
import bpy, bmesh; bpy.ops.wm.read_factory_settings(use_empty=True)
import kit; from kit import *
from mathutils import Euler, Matrix
R = random.Random(3); MATS = ('wood', 'rock', 'paint', 'metal', 'gloss', 'cloth')
for m in MATS: material(m, 'plain')
THINGS = {}; cur = None
def thing(name, at=(0, 0, 0)):
    """start a new thing; at: where its own middle is (a wheel's hub, a wing's shoulder)"""
    global cur; cur = {m: Shapes() for m in MATS}; cur['at'] = np.array(at, float); cur['more'] = []; THINGS[name] = cur; return cur
def rot(x=0, y=0, z=0): a = Euler([math.radians(v) for v in (x, y, z)]).to_matrix(); return np.array(a)
def bevel(mat, at, size, tint, r=.004, R_=None, seg=2, taper=None):
    """a block with its edges rounded off"""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        k = 1 if taper is None else (taper if v.co.z < 0 else 1); v.co = Vector((v.co.x * size[0] * k, v.co.y * size[1] * k, v.co.z * size[2]))
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(r, min(size) * .45), segments=seg, profile=.6, affect='EDGES'); put_bm(mat, bm, at, tint, R_)
def put_bm(mat, bm, at, tint, R_=None, uv=None):
    bm.verts.ensure_lookup_table(); V = np.array([v.co[:] for v in bm.verts]); V = V if R_ is None else V @ R_.T; F = [[v.index for v in f.verts] for f in bm.faces]; bm.free(); cur[mat].add(V + np.asarray(at, float), F, tint, V[:, [0, 2]] * 2 if uv is None else uv)
def rod(mat, p, q, r0, r1, tint, n=12, caps=True, mid=1):
    p, q = np.array(p, float), np.array(q, float); d = q - p; d /= np.linalg.norm(d); u = np.cross(d, [0, 1, 0] if abs(d[1]) < .9 else [1, 0, 0]); u /= np.linalg.norm(u); w = np.cross(d, u); a = np.linspace(0, math.tau, n + 1); ring = np.cos(a)[:, None] * u + np.sin(a)[:, None] * w; V = np.concatenate([p + (q - p) * t + ring * (r0 + (r1 - r0) * t) for t in np.linspace(0, 1, mid + 1)]); m = n + 1
    F = [[i * m + k, (i + 1) * m + k, (i + 1) * m + k + 1, i * m + k + 1] for i in range(mid) for k in range(n)]; cur[mat].add(V, F, tint, np.stack([np.tile(a, mid + 1) * r0 * 2, np.repeat(np.linspace(0, np.linalg.norm(q - p), mid + 1), m)], 1))
    if caps:
        for c, r, s in ((p, r0, 1), (q, r1, -1)):
            if r > 1e-4: cur[mat].add(np.concatenate([[c], c + ring[:-1] * r]), [[0, 1 + k, 1 + (k + 1) % n][::s] for k in range(n)], tint, out=-d * s)
def lathe(mat, prof, tint, at=(0, 0, 0), R_=None, n=24, shape=None, uvs=(1, 1), flip=False, out=None):
    """a turned thing: prof is (radius, height); shape(a, i) -> how much to push each point out"""
    a = np.linspace(0, math.tau, n + 1); V = []; U = []; run = 0
    for i, (r, y) in enumerate(prof):
        k = np.ones(n + 1) if shape is None else shape(a, i); V.append(np.stack([np.cos(a) * r * k, 0 * a + y, np.sin(a) * r * k], 1)); run += math.hypot(r - prof[i - 1][0], y - prof[i - 1][1]) if i else 0; U.append(np.stack([a / math.tau * uvs[0], 0 * a + run * uvs[1]], 1))
    V = np.concatenate(V); V = V if R_ is None else V @ R_.T; t = np.concatenate([np.broadcast_to(x, (n + 1, 3)) for x in tint]) if np.ndim(tint) == 2 and len(tint) == len(prof) else tint; cur[mat].add(V + np.asarray(at, float), grid_faces(len(prof), n + 1, not flip), t, np.concatenate(U), out=out)
def melt(draw, tint, mat='cloth', ratio=.3, res=.0034):
    """soft shapes melted together, for hands"""
    mb = bpy.data.metaballs.new('mb'); mb.resolution = mb.render_resolution = res; mb.threshold = .35; o = bpy.data.objects.new('mb', mb); bpy.context.collection.objects.link(o)
    def ball(x, y, z, r): e = mb.elements.new(); e.co = b((x, y, z)); e.radius = r * 1.75
    def bar(p, q, r, n=6):
        for i in range(n): t = i / (n - 1); ball(*[p[k] + (q[k] - p[k]) * t for k in range(3)], r)
    draw(bar); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.convert(target='MESH'); o = bpy.context.view_layer.objects.active
    m = o.modifiers.new('s', 'SMOOTH'); m.factor = .5; m.iterations = 3; d = o.modifiers.new('d', 'DECIMATE'); d.ratio = ratio
    for k in ('s', 'd'): bpy.ops.object.modifier_apply(modifier=k)
    V = np.array([(v.co.x, v.co.z, -v.co.y) for v in o.data.vertices]); F = [list(p.vertices) for p in o.data.polygons]; bpy.data.objects.remove(o, do_unlink=True); cur[mat].add(V, F, tint)
OAK, OLD, DARK, IRON = (.36, .235, .135), (.40, .29, .19), (.22, .14, .08), (.11, .11, .12)

# ---- the wagon. Its bed is at y 1, x -1.3..1.3, z -2.4..3.4; seats and cargo are on it
BED, HW, F0, B0 = 1.0, 1.3, -2.4, 3.4; W = thing('wagon'); w = W['wood']
n = 10
for i in range(n): x = -HW + (i + .5) * 2 * HW / n; w.box((x, BED - .035 + R.uniform(-.004, .004), .5), (2 * HW / n - .012, .07, B0 - F0), np.array(OLD) * R.uniform(.82, 1.15), rep=1.25, cuts=5, rng=R)
for s in (-1, 1):
    for k, (y, h) in enumerate(((.135, .2), (.35, .2))): w.box((s * (HW + .02), BED + y, .5), (.045, h, B0 - F0 + .05), np.array(OAK) * R.uniform(.9, 1.15), rep=1.25, cuts=5, rng=R)
    w.box((s * (HW + .02), BED + .475, .5), (.085, .05, B0 - F0 + .08), np.array(OAK) * .9, rep=1.25, cuts=12, rng=R)
    for z in (-2.2, -.75, .7, 2.0, 3.2): w.box((s * (HW + .07), BED + .18, z), (.06, .72, .09), np.array(OAK) * .8, rep=1, cuts=4, rng=R); W['paint'].box((s * (HW + .105), BED + .3, z), (.012, .1, .05), IRON)
    for z in (-1.45, 1.35): W['paint'].box((s * (HW + .048), BED + .23, z), (.012, .46, .06), IRON, cuts=3)
for z, hh in ((F0 - .02, .5), (B0 + .02, .45)):
    for k in range(2): w.box((0, BED + .13 + k * hh * .5, z), (2 * HW + .04, hh * .48, .045), np.array(OAK) * R.uniform(.9, 1.1), rep=1.25, cuts=10, rng=R)
    w.box((0, BED + hh + .05, z), (2 * HW + .12, .05, .09), np.array(OAK) * .85, rep=1.25, cuts=8, rng=R)
for z, r in ((-1.6, .6), (2.3, .8)):                                   # axles and what sits on them
    w.box((0, r, z), (2 * HW + .1, .16, .16), DARK, rep=1, cuts=5, rng=R); w.box((0, (r + BED - .07) / 2 + .05, z), (2 * HW - .3, BED - .07 - r - .04, .2), DARK, rep=1, cuts=5, rng=R)
for s in (-1, 1): w.box((s * .75, BED - .14, .5), (.13, .14, B0 - F0), DARK, rep=1.2, cuts=8, rng=R)
w.box((0, .72, .4), (.14, .14, 4.2), DARK, rep=1, cuts=6, rng=R); w.box((0, .92, -5.3), (.11, .12, 6.4), OAK, rep=1, cuts=12, rng=R, R=rot(x=.8))    # the reach and the tongue
for z in (-4.05, -6.75): w.box((0, 1.02, z), (1.9, .08, .1), OAK, rep=1, cuts=6, rng=R); [w.box((s * .8, 1.0, z - .12), (.75, .06, .07), OAK, rep=1, cuts=3, rng=R) for s in (-1, 1)]
W['paint'].tube([(HW + .16, .8, 1.3), (HW + .17, 1.25, 1.22), (HW + .17, 1.62, 1.05)], .018, IRON, n=6); W['gloss'].tube([(HW + .17, 1.6, 1.06), (HW + .17, 1.74, .99)], .026, DARK, n=8)       # the brake
# a lantern on a hook at the front corner, a water keg on the side, a coil of rope, a shovel
W['paint'].tube([(-HW - .02, BED + .4, F0 + .02), (-HW - .02, BED + 1.12, F0 + .02), (-HW - .02, BED + 1.24, F0 - .05), (-HW - .02, BED + 1.24, F0 - .17), (-HW - .02, BED + 1.18, F0 - .2)], .013, IRON, n=6)
def lantern(x, y, z): lathe('paint', [(.05, 0), (.062, .01), (.062, .03), (.045, .045)], IRON, (x, y, z), n=12); lathe('paint', [(.045, .155), (.06, .165), (.05, .19), (.02, .215), (.02, .235), (0, .24)], IRON, (x, y, z), n=12); [rod('paint', (x + c * .05, y + .03, z + q * .05), (x + c * .05, y + .17, z + q * .05), .004, .004, IRON, 5, False) for c, q in ((1, 0), (-1, 0), (0, 1), (0, -1))]; cur['paint'].tube([(x - .05, y + .17, z), (x - .035, y + .26, z), (x, y + .29, z), (x + .035, y + .26, z), (x + .05, y + .17, z)], .004, IRON, n=4, cap=False)
lantern(-HW - .02, BED + .88, F0 - .2)
def barrel(x, y, z, h, r, tint=(.34, .20, .11)):
    k = [(0, .97), (.9, .97), (.9, 1.0), (.93, 1.0)]; prof = [(r * .78, 0), (r * .82, 0), (r * .94, h * .22), (r, h * .5), (r * .94, h * .78), (r * .82, h), (r * .78, h), (r * .77, h * .965), (0, h * .965)]; st = lambda a, i: 1 - .014 * (np.arange(len(a)) % 2); lathe('wood', prof, [np.array(tint) * q for q in (.7, 1, 1.05, 1.1, 1.05, 1, .8, .7, .75)], (x, y, z), n=16, shape=st, uvs=(1.0, 1.0))
    for t, k_ in ((.08, .86), (.27, .965), (.73, .965), (.92, .86)): lathe('paint', [(r * k_ + .003, h * (t - .028)), (r * k_ + .010, h * (t - .024)), (r * k_ + .010, h * (t + .024)), (r * k_ + .003, h * (t + .028))], IRON, (x, y, z), n=16)
barrel(HW + .29, BED - .32, .1, .5, .17, (.30, .19, .11)); W['wood'].box((HW + .24, BED - .36, .1), (.42, .05, .42), DARK, rng=R)
for k in range(4): W['paint'].tube([(-HW - .08 - .012 * k, BED + .24 + math.sin(a) * (.15 - .012 * (k % 2)), .2 + math.cos(a) * (.15 - .012 * (k % 2))) for a in np.linspace(0, math.tau, 15)], .013, (.46, .36, .22), n=5, cap=False)
# the cargo, behind the back row
def crate(x, y, z, s, ry, tint=(.42, .29, .17), h=None):
    h = h or s; Q = rot(y=ry); o = np.array([x, y + h / 2, z]); p = lambda v: o + Q @ np.array(v, float)
    for f in range(4):
        q = Q @ rot(y=f * 90)
        for k in range(4): cur['wood'].box(o + q @ np.array([0, (k - 1.5) * h / 4, s / 2 - .02]), (s - .03, h / 4 - .008, .025), np.array(tint) * R.uniform(.85, 1.15), R=q, rep=1, cuts=3, rng=R)
        for e in (-1, 1): cur['wood'].box(o + q @ np.array([e * (s / 2 - .04), 0, s / 2]), (.075, h, .03), np.array(tint) * .85, R=q, rep=1, cuts=3, rng=R); cur['wood'].box(o + q @ np.array([0, e * (h / 2 - .035), s / 2]), (s - .15, .07, .03), np.array(tint) * .9, R=q, rep=1, cuts=3, rng=R)
        cur['wood'].box(o + q @ np.array([0, 0, s / 2 - .002]), (math.hypot(s - .15, h - .14), .065, .022), np.array(tint) * .88, R=q @ rot(z=math.degrees(math.atan2(h - .14, s - .15))), rep=1, cuts=3, rng=R)
    for k in range(5): cur['wood'].box(p(((k - 2) * s / 5, h / 2 - .01, 0)), (s / 5 - .008, .025, s), np.array(tint) * R.uniform(.85, 1.15), R=Q, rep=1, cuts=3, rng=R)
crate(-.82, BED, 2.96, .74, 0); crate(-.78, BED + .74, 2.98, .55, 17); barrel(.9, BED, 3.0, .86, .31); barrel(.88, BED, 2.34, .86, .31, (.30, .19, .11))
def sack(x, y, z, s, sq=1.0, tint=(.52, .43, .29), ry=0): Q = rot(y=ry); lathe('cloth', [(0, 0), (.20, .0), (.26, .05), (.27, .16), (.245, .30), (.20, .375), (.10, .40), (0, .40)], [np.array(tint) * k for k in (.6, .7, .9, 1, 1.05, 1.1, 1.05, 1)], (x, y, z), Q @ np.diag([s, s * sq, s * .82]), n=18, shape=lambda a, i: 1 + .05 * np.sin(a * 3 + i) + .04 * np.sin(a * 5 - i * 2))
sack(-.2, BED, 3.12, 1.0, .8, ry=20); sack(.32, BED, 3.16, .9, .8, (.48, .39, .27), 70)
# the gold: an iron-bound strongbox, open, and bars stacked in it
bx, by, bz = .05, BED, 2.5; 
for s in (-1, 1): bevel('paint', (bx + s * .36, by + .19, bz), (.03, .36, .46), (.06, .09, .15), .006); bevel('paint', (bx, by + .19, bz + s * .22), (.74, .36, .03), (.06, .09, .15), .006)
bevel('paint', (bx, by + .02, bz), (.74, .04, .46), (.05, .07, .12), .006); bevel('paint', (bx, by + .55, bz + .27), (.74, .44, .035), (.06, .09, .15), .006, rot(x=12))
for s in (-.26, .26): bevel('metal', (bx + s, by + .19, bz - .237), (.05, .37, .012), (.62, .44, .16), .003); bevel('metal', (bx + s, by + .55, bz + .25), (.05, .45, .012), (.62, .44, .16), .003, rot(x=12))
bevel('metal', (bx, by + .3, bz - .24), (.11, .12, .02), (.75, .52, .18), .006)
GOLD = (1.0, .66, .16)
for k in range(13): L_ = k // 6; bevel('metal', (bx - .24 + (k % 3) * .24 + R.uniform(-.015, .015) + .03 * L_, by + .29 + L_ * .055, bz - .09 + (k % 6 // 3) * .17), (.2, .052, .1), GOLD, .012, rot(y=R.uniform(-7, 7)))
for k in range(16): a = R.random() * 6.28; lathe('metal', [(0, 0), (.019, 0), (.019, .005), (0, .005)], GOLD, (bx + R.uniform(-.28, .28), by + .345 + R.uniform(0, .05), bz + R.uniform(-.14, .14)), rot(R.uniform(-30, 30), 0, R.uniform(-30, 30)), n=10)
# a wheel, 1 across the radius; the game scales it
thing('wheel'); 
lathe('wood', [(.90, -.05), (.965, -.05), (.965, .05), (.90, .05), (.90, -.05)], [np.array(OAK) * k for k in (.7, 1, 1, .7, .7)], R_=rot(z=90), n=28, uvs=(5, 1)); lathe('paint', [(.965, -.055), (1, -.055), (1, .055), (.965, .055)], (.17, .15, .14), R_=rot(z=90), n=28)
for k in range(12): a = (k + .5) / 12 * math.tau; rod('wood', (0, math.sin(a) * .12, math.cos(a) * .12), (0, math.sin(a) * .91, math.cos(a) * .91), .038, .028, np.array(OAK) * R.uniform(.9, 1.1), 7, False, 3)
lathe('wood', [(0, -.17), (.07, -.17), (.085, -.12), (.14, -.07), (.15, 0), (.14, .07), (.085, .12), (.07, .17), (0, .17)], np.array(OAK) * .85, R_=rot(z=90), n=18)
for s in (-1, 1): lathe('paint', [(.088, s * .115), (.095, s * .13), (.075, s * .175), (0, s * .18)], IRON, R_=rot(z=90), n=16, flip=s > 0); lathe('paint', [(.147, s * .05), (.153, s * .062), (.140, s * .075)], IRON, R_=rot(z=90), n=16, flip=s > 0)

# ---- the guns. They point to -z; the middle of the palm is at the origin
STEEL, BLUED, BRASS, WALNUT, GLOVE = (.50, .51, .54), (.16, .17, .20), (.80, .55, .20), (.26, .105, .045), (.33, .19, .095)
def grip(pts, mat, tint, n=16):
    """a handle: ovals (x half-width, z half-depth) along a line"""
    V = []; 
    for (y, z, hx, hz, t) in pts: a = np.linspace(0, math.tau, n + 1); c, s = math.cos(t), math.sin(t); q = np.stack([np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .8 * hx, np.sin(a) * hz * s, np.sin(a) * hz * c], 1); V.append(q + [0, y, z])
    cur[mat].add(np.concatenate(V), grid_faces(len(pts), n + 1, True), tint, np.concatenate(V)[:, [2, 1]] * 6); e = V[-1]; cur[mat].add(np.concatenate([[e.mean(0) + [0, -.003, 0]], e[:-1]]), [[0, 1 + (k + 1) % n, 1 + k] for k in range(n)], tint, out=(0, -1, 0))
def guard(y, z, r, tint, sx=1.0): cur['metal'].tube([(0, y + math.sin(a) * r * .9, z + math.cos(a) * r * sx) for a in np.linspace(.15, -math.pi - .15, 13)], .0028, tint, n=6, cap=False)
BY = .060
thing('revolver')
lathe('metal', [(.0, -.215), (.0045, -.215), (.0078, -.215), (.0083, -.212), (.0088, -.08), (.0088, -.072)], [(.01, .01, .01), (.01, .01, .01)] + [BLUED] * 4, (0, BY, 0), rot(x=90) @ np.diag([1, 1, 1]), n=18, flip=False)
rod('metal', (.0065, BY - .0125, -.08), (.0065, BY - .0125, -.178), .0048, .0048, BLUED, 10); rod('metal', (.0065, BY - .0125, -.178), (.0065, BY - .0125, -.186), .003, .003, STEEL, 8); bevel('metal', (.012, BY - .0125, -.172), (.007, .008, .008), STEEL, .002)
bevel('metal', (0, BY + .0125, -.205), (.0025, .011, .016), BLUED, .001, taper=.7)
bevel('metal', (0, BY - .004, -.0735), (.0225, .034, .009), BLUED, .003); bevel('metal', (0, BY + .0235, -.046), (.0155, .007, .062), BLUED, .0025); bevel('metal', (0, BY - .0255, -.046), (.019, .009, .062), BLUED, .003)
rod('metal', (0, BY - .001, -.0235), (0, BY - .001, -.013), .0222, .0205, BLUED, 28); bevel('metal', (0, BY + .004, -.010), (.0165, .040, .022), BLUED, .006, seg=3); bevel('metal', (0, BY - .014, -.001), (.0205, .034, .030), BLUED, .007, seg=3); bevel('metal', (0, BY - .031, -.02), (.0185, .016, .05), BLUED, .004)
for y, z in ((BY - .029, -.032), (BY - .01, .004), (BY - .032, -.006)): rod('metal', (-.0125, y, z), (.0125, y, z), .003, .003, STEEL, 8)
guard(BY - .038, -.030, .0175, BRASS, 1.15); cur['metal'].tube([(0, BY - .037, -.030), (0, BY - .046, -.0325), (0, BY - .052, -.037)], [.003, .0026, .0018], BRASS, n=6)
grip([(BY - .022, .004, .0125, .0150, .25), (BY - .045, .0085, .0135, .0160, .2), (BY - .068, .013, .0142, .0172, .15), (BY - .090, .019, .0150, .0190, .1), (BY - .108, .026, .0152, .0215, 0), (BY - .116, .029, .0135, .0205, 0)], 'gloss', WALNUT); [cur['metal'].tube([(0, BY - .012, .0165), (0, BY - .03, .0205), (0, BY - .052, .0275), (0, BY - .075, .0330), (0, BY - .1, .0455), (0, BY - .117, .049)], .0045, BRASS, n=6)]
thing('revolver.cyl', (0, BY, -.0455))
lathe('metal', [(0, -.0205), (.0185, -.0205), (.0212, -.018), (.0215, -.004), (.0215, .012), (.0218, .0135), (.0218, .0185), (.0212, .020), (0, .020)], STEEL, R_=rot(x=90), n=72, shape=lambda a, i: 1 - (.20 if i in (1, 2) else .17 if i == 3 else .0) * np.exp(-((((a / math.tau * 6) % 1) - .5) / .17) ** 2))
for k in range(6):
    a = k / 6 * math.tau + 0; c, s = math.cos(a) * .0135, math.sin(a) * .0135; rod('metal', (c, s, -.0207), (c, s, -.0195), .0048, .0048, (.01, .01, .01), 10); rod('metal', (c, s, .0195), (c, s, .0213), .0058, .0058, BRASS, 10)
thing('revolver.hammer', (0, BY - .006, -.002)); bevel('metal', (0, .012, .006), (.007, .03, .010), STEEL, .002, rot(x=14)); cur['metal'].tube([(0, .024, .010), (0, .031, .017), (0, .032, .027)], [.0042, .0038, .0028], STEEL, n=6)
def holding(bar):
    for i, y in enumerate((-.008, -.030, -.051)):
        P_ = [(.0215 * math.cos(math.radians(a)), y, .014 + i * .006 + .0265 * math.sin(math.radians(a))) for a in (40, 0, -45, -90, -130, -170)]
        for p_, q_ in zip(P_, P_[1:]): bar(p_, q_, .0094 - .0005 * i, 4)
    bar((.021, .014, .016), (.0205, .022, -.014), .0092, 4); bar((.0205, .022, -.014), (.005, .020, -.036), .0080, 4); bar((.006, .006, .040), (.006, -.045, .054), .0158, 6); bar((-.014, .016, .028), (-.0195, .024, -.008), .0095, 5); bar((.006, -.03, .052), (.012, -.05, .11), .0205, 7); bar((.012, -.05, .11), (.018, -.065, .15), .021, 5)
def sleeve(name, p, q, tint=(1, 1, 1)):
    """a jacket's cuff and forearm; white, for the game to dye"""
    d = np.array(q) - np.array(p); l = np.linalg.norm(d); M = np.array(Vector(d / l).to_track_quat('Y', 'X').to_matrix()); thing(name); lathe('cloth', [(.024, .006), (.031, 0), (.0345, .003), (.0355, .018), (.0365, .045), (.0350, .050), (.036, .054), (.041, .13), (.044, .2), (.046, l)], [np.array(tint) * k for k in (.35, .8, .95, .95, .95, .6, 1, 1, 1, 1)], p, M, n=22, shape=lambda a, i: 1 + (.03 * np.sin(a * 3 + i * 1.7) + .02 * np.sin(a * 5 - i) if i > 5 else 0 * a)); rod('metal', np.array(p) + M @ np.array([0, .03, .0355]), np.array(p) + M @ np.array([0, .03, .0395]), .0055, .005, BRASS, 10)
thing('glove'); melt(holding, GLOVE, ratio=.2); lathe('cloth', [(.0, .0), (.030, 0), (.034, .01), (.037, .05), (.030, .055)], np.array(GLOVE) * .8, (.011, -.046, .105), np.array(Vector((.06, -.15, .35)).to_track_quat('Y', 'X').to_matrix()), n=18); sleeve('sleeve', (.018, -.064, .148), (.062, -.172, .42))
# the sawed-off: two barrels side by side on a hinge, two hammers
SY = .052; thing('shotgun'); 
bevel('metal', (0, SY - .010, -.012), (.040, .040, .070), STEEL, .007, seg=3); bevel('metal', (0, SY + .0135, .006), (.022, .012, .05), BLUED, .004); guard(SY - .034, -.018, .020, BLUED, 1.5); [cur['metal'].tube([(x, SY - .032, z), (x, SY - .044, z - .004), (x, SY - .05, z - .009)], [.003, .0026, .0018], STEEL, n=6) for x, z in ((.004, -.014), (-.004, .0))]
for s in (-1, 1): cur['metal'].tube([(s * .0155, SY + .002, .010), (s * .0155, SY + .018, .014), (s * .0155, SY + .026, .022), (s * .0155, SY + .027, .031)], [.005, .0046, .0042, .003], BLUED, n=6); rod('metal', (s * .0195, SY - .004, -.01), (s * .0215, SY - .004, -.01), .006, .005, BRASS, 10)
grip([(SY - .006, .020, .0165, .0190, .9), (SY - .018, .030, .0165, .0205, .6), (SY - .038, .026, .0158, .0200, .3), (SY - .062, .024, .0155, .0195, .15), (SY - .086, .031, .0165, .0215, .05), (SY - .102, .037, .0165, .0230, 0), (SY - .110, .039, .0145, .0215, 0)], 'gloss', WALNUT)
thing('shotgun.barrels', (0, SY - .014, -.044))
for s in (-1, 1): lathe('metal', [(0, -.30), (.0085, -.30), (.0112, -.30), (.0118, -.296), (.0125, -.10), (.0138, -.005), (.0138, .01), (.0, .01)], [(.01, .01, .01)] * 2 + [BLUED] * 5 + [(.02, .02, .02)], (s * .0128, .018, 0), rot(x=90), n=18); rod('metal', (s * .0128, .018, .0095), (s * .0128, .018, .0115), .0105, .0105, BRASS, 12)
bevel('metal', (0, .0265, -.145), (.007, .006, .29), BLUED, .002); rod('metal', (0, .0295, -.292), (0, .0335, -.292), .0028, .0022, BRASS, 8); bevel('gloss', (0, .004, -.095), (.038, .024, .135), WALNUT, .010, seg=3, taper=.9); [bevel('metal', (0, .004, -.095 + k * .05), (.0395, .0255, .006), BLUED, .003) for k in (-1.25, 1.25)]

# the same two guns for everybody else's hands, a few triangles each
thing('gunlite'); rod('paint', (0, BY, -.05), (0, BY, -.215), .0095, .0085, BLUED, 7); rod('paint', (0, BY, -.068), (0, BY, -.024), .0215, .0215, STEEL, 8); bevel('paint', (0, BY - .008, -.008), (.02, .05, .04), BLUED, .004, seg=1); bevel('paint', (0, -.022, .018), (.026, .09, .034), WALNUT, .007, rot(x=-16), seg=1); bevel('paint', (0, BY - .035, -.03), (.006, .03, .035), BRASS, .002, seg=1)
thing('shotlite'); [rod('paint', (s * .0128, SY + .004, -.03), (s * .0128, SY + .004, -.345), .0135, .012, BLUED, 7) for s in (-1, 1)]; bevel('paint', (0, SY - .012, -.005), (.038, .04, .07), STEEL, .006, seg=1); bevel('paint', (0, SY - .014, -.14), (.036, .022, .13), WALNUT, .006, seg=1); bevel('paint', (0, -.014, .03), (.03, .10, .04), WALNUT, .008, rot(x=-16), seg=1)
# ---- dynamite, the supply crate, tumbleweed
def sticks(pts, h=.30, r=.036):
    for x, z in pts: lathe('paint', [(0, -h / 2), (r * .9, -h / 2), (r, -h / 2 + .006), (r, h / 2 - .006), (r * .9, h / 2), (0, h / 2)], [(.5, .38, .24), (.5, .38, .24), (.62, .055, .035), (.62, .055, .035), (.5, .38, .24), (.5, .38, .24)], (x, 0, z), n=12); cur['paint'].tube([(x, h / 2, z), (x * .6, h / 2 + .03, z * .6), (x * .2, h / 2 + .06, z * .2), (.01, h / 2 + .11, .01)], .005, (.30, .26, .2), n=5)
thing('dynamite'); sticks([(math.cos(a) * .042, math.sin(a) * .042) for a in (.5, 2.6, 4.7)]); [lathe('paint', [(.079, y), (.085, y + .006), (.085, y + .022), (.079, y + .028)], (.40, .32, .2), n=18) for y in (-.085, .055)]
thing('stick'); sticks([(0, 0)], .24, .03)
thing('crate'); crate(0, 0, 0, .8, 0, (.45, .31, .18))
for f in range(4):
    q = rot(y=f * 90); [cur['paint'].box(np.array([0, .4, 0]) + q @ np.array([0, 0, .425]), sz, c, R=q, cuts=2) for sz, c in (((.44, .44, .012), (.82, .78, .68)),)]; [cur['paint'].box(np.array([0, .4, 0]) + q @ np.array([0, 0, .433]), sz, (.06, .34, .12), R=q, cuts=2) for sz in ((.34, .11, .012), (.11, .34, .0125))]
thing('tumble')
for k in range(46):
    d = np.array([R.gauss(0, 1) for _ in range(3)]); d /= np.linalg.norm(d); e = np.cross(d, [R.gauss(0, 1) for _ in range(3)]); e /= np.linalg.norm(e); r = .55 * R.uniform(.55, 1); a0 = R.random() * 6.28; span = R.uniform(1.8, 3.6); cur['paint'].tube([np.array([0, .55, 0]) + (d * math.cos(a0 + t * span) + e * math.sin(a0 + t * span)) * r * (1 - .25 * t) for t in np.linspace(0, 1, 7)], [.012, .012, .011, .010, .008, .006, .003], np.array((.42, .30, .16)) * R.uniform(.7, 1.2), n=3, cap=False)

# ---- vulture and bat. They face -z
BLACK, BROWN = (.045, .035, .035), (.10, .07, .05)
def oval(mat, pts, tint, n=12):
    """a body: rings (z, y, half width, half height)"""
    V = [np.stack([np.cos(a) * hx, y + np.sin(a) * hy, 0 * a + z], 1) for z, y, hx, hy in pts for a in [np.linspace(0, math.tau, n + 1)]]; cur[mat].add(np.concatenate(V), grid_faces(len(pts), n + 1, False), np.concatenate([np.broadcast_to(t, (n + 1, 3)) for t in tint]) if np.ndim(tint) == 2 else tint)
def feather(root, tip, wid, tint, lift=.0, mat='paint'):
    r, t = np.array(root, float), np.array(tip, float); d = t - r; q = np.cross(d, [0, 1, 0]); q /= np.linalg.norm(q); up = np.array([0, lift, 0]); V = [r - q * wid * .3, r + q * wid * .3, r + d * .45 + q * wid * .5 + up, r + d * .85 + q * wid * .42 + up, t, r + d * .85 - q * wid * .42 + up, r + d * .45 - q * wid * .5 + up]; c = np.array(tint); cur[mat].add(V + [v - [0, .006, 0] for v in V], [[0, 1, 2, 6], [6, 2, 3, 5], [5, 3, 4], [9, 8, 7, 13][::1], [13, 9, 10, 12][::-1], [12, 10, 11][::-1]], [c * 1.1] * 2 + [c] * 4 + [c * .8] + [c * 1.1] * 2 + [c] * 4 + [c * .8])
thing('vulture'); oval('paint', [(.55, .02, .03, .02), (.40, .01, .13, .07), (.18, -.01, .20, .15), (-.05, 0, .22, .18), (-.25, .03, .17, .15), (-.36, .06, .10, .10)], BLACK); oval('paint', [(-.30, .05, .13, .12), (-.36, .07, .15, .13), (-.42, .09, .11, .10), (-.43, .09, .06, .06)], (.60, .52, .42)); cur['paint'].tube([(0, .08, -.38), (0, .13, -.47), (0, .15, -.54)], [.045, .042, .045], (.50, .20, .16), n=9); oval('paint', [(-.50, .17, .03, .03), (-.54, .17, .062, .058), (-.60, .165, .055, .05), (-.66, .155, .034, .032)], (.56, .20, .16)); oval('paint', [(-.64, .158, .033, .030), (-.71, .15, .022, .022), (-.75, .128, .010, .016), (-.755, .10, .002, .004)], [(.62, .52, .36), (.62, .52, .36), (.25, .2, .15), (.2, .15, .1)])
for s in (-1, 1): oval('paint', [(-.602, .185, .0, .0)] * 2, BLACK); rod('paint', (s * .05, .18, -.59), (s * .060, .181, -.592), .012, .010, (.9, .7, .1), 7)
for k in range(7): a = (k - 3) * .17; feather((math.sin(a) * .06, 0, .42), (math.sin(a) * .34, -.02, .42 + math.cos(a) * .36), .12, np.array(BLACK) * 1.3)
for side_, s in (('L', -1), ('R', 1)):
    thing('vulture.wing' + side_, (s * .15, .06, -.05)); n_ = 9
    V = []; T = []
    for i in range(n_): t = i / (n_ - 1); x = t * 1.12; lead = -.20 - .10 * math.sin(t * math.pi) + .16 * t * t; trail = .30 - .06 * t; up = .05 * math.sin(t * math.pi); V += [(s * x, up, lead), (s * x, up + .028 * (1 - t * .6), lead + .07), (s * x, up + .012, (lead + trail) / 2), (s * x, up, trail)]; T += [BROWN, BROWN, np.array(BROWN) * .8, BLACK]
    F = grid_faces(n_, 4, s > 0); cur['paint'].add(V, F, T, out=(0, 1, 0)); cur['paint'].add(np.array(V) - [0, .008, 0], F[:, ::-1], np.array(T) * 1.5, out=(0, -1, 0))
    for i in range(11): t = i / 10; feather((s * (.08 + t * .98), .0, .20), (s * (.10 + t * 1.04), -.01, .47 - .06 * t), .135, np.array(BLACK) * (1.2 + .5 * (i % 2)))
    for i in range(6): a = .15 + i * .24; feather((s * 1.05, .01, -.12 + i * .055), (s * (1.05 + math.cos(a) * .50), .07 - i * .012, -.12 + i * .05 + math.sin(a) * .42), .085, np.array(BLACK) * 1.1)
thing('bat'); oval('paint', [(.13, 0, .01, .01), (.08, 0, .055, .05), (0, .005, .078, .072), (-.07, .01, .062, .06), (-.10, .02, .055, .05), (-.15, .025, .060, .055), (-.19, .018, .035, .032), (-.205, .012, .012, .012)], (.085, .05, .045))
for s in (-1, 1): cur['paint'].add([(s * .015, .065, -.14), (s * .058, .055, -.14), (s * .055, .15, -.13), (s * .035, .06, -.115)], [[0, 1, 2], [1, 3, 2], [3, 0, 2], [2, 1, 0], [2, 3, 1], [2, 0, 3]], (.16, .07, .06)); rod('paint', (s * .024, .038, -.185), (s * .026, .039, -.196), .011, .009, (3, .5, .1), 7)
for side_, s in (('L', -1), ('R', 1)):
    thing('bat.wing' + side_, (s * .06, 0, 0)); E_ = [(0, -.06), (.17, -.13), (.40, -.10), (.52, .02)]; T_ = [(.0, .09), (.10, .07), (.17, .14), (.26, .075), (.34, .13), (.42, .06), (.52, .02)]; W_ = lambda p, y=0: (s * p[0], y + .035 * math.sin(p[0] * 6), p[1]); c = (.20, .075, .065); hub = (.17, -.13)
    V = [W_(p) for p in [(0, -.06), hub] + T_]; F = [[0, 1, 3], [0, 3, 2]] + [[1, k + 1, k] for k in range(3, 8)]; cur['paint'].add(V + V, [f if s > 0 else f[::-1] for f in F] + [[i + 9 for i in (f[::-1] if s > 0 else f)] for f in F], [c] * 2 + [np.array(c) * .7] * 7 + [c] * 2 + [np.array(c) * .7] * 7)
    for p, q in ((E_[0], hub), (hub, E_[2]), (E_[2], E_[3]), (hub, T_[2]), (hub, T_[4])): cur['paint'].tube([W_(p, .004), W_(q, .004)], [.011, .005], (.07, .035, .03), n=5)

# ---- the Baron's balloon. Its middle is the basket's ropes: envelope above, basket 1.6 below
thing('balloon.envelope', (0, 3.6, 0)); G_ = 16; prof = [(.02, 4.25), (.9, 4.2), (1.9, 3.9), (2.9, 3.25), (3.7, 2.3), (4.15, 1.15), (4.25, 0), (4.0, -1.1), (3.45, -2.2), (2.7, -3.2), (1.9, -4.05), (1.25, -4.7), (.95, -5.1), (.9, -5.25)]; RED, YEL, PUR = (.55, .045, .035), (.80, .50, .10), (.20, .06, .22)
a = np.linspace(0, math.tau, G_ * 5 + 1); V, F, T, U = [], [], [], []
for g in range(G_):
    base = len(V); a = np.linspace(g / G_ * math.tau, (g + 1) / G_ * math.tau, 6); col = np.array((RED, YEL)[g % 2])
    for i, (r, y) in enumerate(prof):
        for j, t in enumerate(a): k = 1 + .035 * math.sin(j / 5 * math.pi); V.append((math.cos(t) * r * k, y, math.sin(t) * r * k)); band = np.array(PUR) if i in (7, 8) else col; T.append(band * (.8 if j in (0, 5) else 1))
    F += (grid_faces(len(prof), 6, False) + base).tolist()
cur['cloth'].add(V, F, T)
for t, y, s_, c in ((.5, 1.0, .55, (.16, .22, .11)), (1.7, -.6, .7, (.38, .27, .16)), (3.1, 1.9, .6, (.15, .16, .3)), (4.4, .3, .65, (.4, .36, .28)), (5.5, -1.3, .5, (.16, .22, .11))):      # patches, stitched on
    rr = np.interp(-y, [-p_[1] for p_ in prof], [p_[0] for p_ in prof]) * 1.045; P_ = lambda u, v: (math.cos(t + u) * np.interp(-(y + v), [-p_[1] for p_ in prof], [p_[0] for p_ in prof]) * 1.05, y + v, math.sin(t + u) * np.interp(-(y + v), [-p_[1] for p_ in prof], [p_[0] for p_ in prof]) * 1.05); g_ = [P_(u * s_ / rr, v * s_) for v in (-.5, 0, .5) for u in (-.6, 0, .6)]; cur['cloth'].add(g_, grid_faces(3, 3, True), c)
lathe('cloth', [(.9, -5.25), (1.0, -5.3), (1.0, -5.45), (.9, -5.5)], PUR, n=32)
thing('balloon'); wk = (.42, .28, .14)
for k in range(8):                                                     # wicker: bands that bulge in and out
    y = -2.1 + k * .125; lathe('wood', [(.80, y), (.83, y + .03), (.83, y + .095), (.80, y + .125)], np.array(wk) * (1 if k % 2 else .8), R_=rot(y=0), n=40, shape=lambda a, i, k=k: 1 / np.maximum(np.abs(np.cos(a)) ** 5 + np.abs(np.sin(a)) ** 5, 1e-3) ** .2 * (1 + .018 * np.sin(a * 20 + k * math.pi)))
lathe('wood', [(0, -2.1), (.82, -2.1)], DARK, n=40, shape=lambda a, i: 1 / np.maximum(np.abs(np.cos(a)) ** 5 + np.abs(np.sin(a)) ** 5, 1e-3) ** .2, out=(0, -1, 0)); lathe('wood', [(0, -1.98), (.80, -1.98)], DARK, n=40, shape=lambda a, i: 1 / np.maximum(np.abs(np.cos(a)) ** 5 + np.abs(np.sin(a)) ** 5, 1e-3) ** .2, out=(0, 1, 0)); lathe('gloss', [(.80, -1.11), (.84, -1.13), (.88, -1.10), (.85, -1.06), (.80, -1.08)], (.25, .12, .05), n=40, shape=lambda a, i: 1 / np.maximum(np.abs(np.cos(a)) ** 5 + np.abs(np.sin(a)) ** 5, 1e-3) ** .2)
for k in range(12): a = k / 12 * math.tau; rod('paint', (math.cos(a) * .84, -1.1, math.sin(a) * .84), (math.cos(a) * .95, 3.6 - 5.45, math.sin(a) * .95), .014, .014, (.45, .36, .22), 5)
for k in range(8): a = (k + .25) / 8 * math.tau; sack(math.cos(a) * 1.08, -2.05, math.sin(a) * 1.08, .5, 1.5, (.50, .40, .25), k * 45)

# ---- the mine cart (rails at x +-0.45)
thing('cart'); RUST = (.24, .115, .065); q = [(-.42, .42, -.62), (.42, .42, -.62), (.42, .42, .62), (-.42, .42, .62)]; u = [(-.56, 1.12, -.78), (.56, 1.12, -.78), (.56, 1.12, .78), (-.56, 1.12, .78)]
for k in range(4):
    A, B, C, D = [np.array(v) for v in (q[k], q[(k + 1) % 4], u[(k + 1) % 4], u[k])]; m = 5; P_ = np.array([(A + (B - A) * i / m) * (1 - j / 3) + (D + (C - D) * i / m) * j / 3 for j in range(4) for i in range(m + 1)]); n_ = np.cross(B - A, D - A); n_ /= np.linalg.norm(n_); F = grid_faces(4, m + 1, False); t = np.array([np.array(RUST) * R.uniform(.75, 1.3) for _ in P_]); cur['rock'].add(P_, F, t, P_[:, [0, 1]] + P_[:, [2, 1]], out=n_ * np.sign(np.dot(n_, A + B))); cur['rock'].add(P_ - n_ * np.sign(np.dot(n_, A + B)) * .03, F, t * .7, P_[:, [0, 1]], out=-n_ * np.sign(np.dot(n_, A + B)))
    for i in range(1, m): p_ = D + (C - D) * i / m; rod('metal', p_ + n_ * .0 + [0, -.1, 0], p_ + n_ * .02 + [0, -.1, 0], .016, .012, (.25, .2, .17), 7)
    for w0, w1, s_ in ((D, C, .05),): rod('paint', w0, w1, .035, .035, (.13, .11, .10), 8)
    rod('paint', A, D, .028, .028, (.13, .11, .10), 7)
cur['wood'].box((0, .40, 0), (.8, .06, 1.24), DARK, rep=1, cuts=4, rng=R); [cur['wood'].box((s * .33, .33, 0), (.1, .1, 1.5), DARK, rep=1, cuts=4, rng=R) for s in (-1, 1)]
for _ in range(16): V, F, N = rocklump(R.randrange(1, 7), 24); k = R.uniform(.09, .2); cur['rock'].add(V * k + [R.uniform(-.32, .32), R.uniform(.5, .66), R.uniform(-.5, .5)], F, np.array((.30, .22, .16)) * R.uniform(.7, 1.3), V[:, [0, 1]] * .1)
thing('cart.wheels', (0, .22, 0))
for s in (-1, 1): lathe('paint', [(0, .0), (.05, .0), (.06, .025), (.16, .02), (.17, .035), (.215, .035), (.22, .0), (.19, -.03), (.0, -.03)], (.16, .15, .15), (s * .47, 0, 0), rot(z=90 * s), n=20, shape=None); [cur['paint'].box((s * .475, math.sin(a) * .1, math.cos(a) * .1), (.05, .2, .028), (.09, .085, .085), R=rot(x=90 - math.degrees(a))) for a in (0, 1.05, 2.09)]
rod('paint', (-.45, 0, 0), (.45, 0, 0), .03, .03, IRON, 8)

# ---- rocks to hide behind (2.1 wide, 1.45 high, 1.3 deep), a pillar with an arm of rock, a plain pillar. Paler than life: the game dyes them
def banded(V, t=(.5, .5, .5)): h = V[:, 1] * 2.3 + .35 * noise(V[:, 0], V[:, 1], V[:, 2], .5, 3); return np.array(t) * (1 + .16 * np.sin(h * 2.4) + .10 * np.sin(h * 6.1 + 1))[:, None]
for k in range(4):
    thing(f'cover{k}'); V, F, N = rocklump(20 + k * 3, 460, .8); V = V * (np.array([2.25, 1.5, 1.4]) / (V.max(0) - np.array([V[:, 0].min(), 0, V[:, 2].min()]))); V[:, [0, 2]] -= (V[:, [0, 2]].max(0) + V[:, [0, 2]].min(0)) / 2; cur['rock'].add(V, F, banded(V), box_uv(V, N, 2.6))
    for _ in range(5): A, B_, C_ = LUMP = rocklump(40 + k * 5 + _, 50); r = R.uniform(.14, .34); p_ = np.array([R.choice((-1, 1)) * R.uniform(.7, 1.25), -.05, -R.uniform(.1, .7)]); cur['rock'].add(A * r + p_, B_, banded(A * r + p_), box_uv(A * r, C_, 2.6))
def column(top, r, seed, x=0., z=0., down=96., m=26, k=21, flare=.9):
    a = np.linspace(0, math.tau, k)[None]; t = np.linspace(0, 1, m) ** 2.2; y = top - t[:, None] * down; led = smooth(-.25, .25, noise(seed, y, 0, .35, seed)) ; rr = r * (1 + flare * np.clip(t[:, None], 0, 1)) * (1 + .18 * (led - .5)) * (1 + .26 * noise(np.cos(a) * 1.3 + seed, np.sin(a) * 1.3, 0, .6, seed)) * (1 + .1 * noise(np.cos(a) * 4, y * .5, np.sin(a) * 4, .6, seed + 1)); V = np.stack([x + np.cos(a) * rr, y + 0 * a, z + np.sin(a) * rr], -1); cur['rock'].add(V.reshape(-1, 3), grid_faces(m, k, False), banded(V.reshape(-1, 3)), np.stack([(a + 0 * y) * 2 / math.tau, (y + 0 * a) / 7], -1).reshape(-1, 2)); cap = np.concatenate([V[0], [[x, top + .04, z]]]); cur['rock'].add(cap, [[i, i + 1, k] for i in range(k - 1)], banded(cap) * 1.1, cap[:, [0, 2]] / 3, out=(0, 1, 0))
thing('column'); column(0, 1.9, 5)
thing('ropepillar'); column(0, 1.55, 9); column(9.6, .95, 12, 1.55, .1, 10.2, 12, 15, .5)
# the arm reaches out over the drop, to -x, and the rope is tied at its end (-2.6, 8, 0)
V = []; n_ = 11; k = 13
for i in range(n_): t = i / (n_ - 1); a = np.linspace(0, math.tau, k); r = (.85 - .42 * t ** 1.5) * (1 + .12 * math.sin(i * 1.9)); c = np.array([2.1 - 5.1 * t, 8.55 + .35 * math.sin(t * 2.6), .05]); V.append(c + np.stack([0 * a, np.sin(a) * r * .72, np.cos(a) * r * .95], 1) * (1 + .12 * np.sin(a * 3 + i))[:, None])
V = np.concatenate(V); cur['rock'].add(V, grid_faces(n_, k, True), banded(V), V[:, [0, 1]] / 3.5); e = np.concatenate([V[-k:], [V[-k:].mean(0) + [-.18, 0, 0]]]); cur['rock'].add(e, [[i + 1, i, k] for i in range(k - 1)], banded(e), e[:, [2, 1]] / 3.5, out=(-1, 0, 0))
for y in (7.98, 8.06): cur['paint'].tube([(-2.6 + 0 * a, 8.62 + math.cos(a) * .52, .05 + math.sin(a) * .58) for a in np.linspace(0, math.tau, 13)], .035, (.42, .33, .2), n=5, cap=False) if y < 8 else None

# ---- hats and the flour sack a player sits on. White where the game dyes them
def hat(name, brim, curl, crown, pinch):
    thing(name); n = 30
    def sh(a, i): return np.ones_like(a)
    V = []; rows = [(.118, .0), (.17, -.004), (.22, -.002), (brim, .012), (brim + .006, .018), (brim, .022), (.22, .010), (.17, .008), (.128, .012)]
    for r, y in rows: a = np.linspace(0, math.tau, n + 1); side_ = np.abs(np.cos(a)); up = curl * side_ ** 2 * max(0, (r - .15) / (brim - .15)) ** 1.6 - .02 * (1 - side_) ** 2 * max(0, (r - .15) / .1); V.append(np.stack([np.cos(a) * r * (1 - .10 * max(0, r - .15) / .1 * side_), y + up, np.sin(a) * r * 1.08], 1))
    cur['cloth'].add(np.concatenate(V), grid_faces(len(rows), n + 1, True), (.5, .5, .5)); V = []
    for i, (r, y) in enumerate([(.128, .012), (.126, .05), (.120, .10), (.112, crown - .02), (.098, crown + .005), (.06, crown - .004), (.03, crown - .014), (0, crown - .02)]): a = np.linspace(0, math.tau, n + 1); f = np.exp(-((a - math.pi * 1.5 + .55) / .35) ** 2) + np.exp(-((a - math.pi * 1.5 - .55) / .35) ** 2); k_ = np.clip((y - .05) / .08, 0, 1); dent = pinch * np.exp(-(np.cos(a) * r / .035) ** 2) * (i >= 4); V.append(np.stack([np.cos(a) * r * (1 - .22 * k_ * f), 0 * a + y - dent, np.sin(a) * r * 1.18], 1))
    cur['cloth'].add(np.concatenate(V), grid_faces(8, n + 1, True), (.5, .5, .5)); a = np.linspace(0, math.tau, n + 1); V = [np.stack([np.cos(a) * r, 0 * a + y, np.sin(a) * r * 1.18], 1) for r, y in ((.131, .014), (.1315, .018), (.130, .038), (.127, .042))]; cur['paint'].add(np.concatenate(V), grid_faces(4, n + 1, True), (.09, .05, .03))
hat('hat', .245, .075, .155, .035); thing('sack'); sack(0, 0, 0, 1, 1.0)

# ---- done making; now the shade
objs = []; made = {}; gap = 0
for name, c in THINGS.items():
    for m in MATS:
        if c[m].n: o = c[m].done(f'{name}|{m}', m); made.setdefault(name, []).append(o); objs.append((name, m, o, c['at']))
order = {}; 
for name, m, o, at in objs: base = name.split('.')[0]; order.setdefault(base, len(order)); o.location = b(at) + Vector((order[base] * 260 if base in ('column', 'ropepillar') else order[base] * 30, 0, 0)) if '.' in name else Vector((order[base] * 260 if base in ('column', 'ropepillar') else order[base] * 30, 0, 0))
# a gun's hand keeps its shade off the rest: they are baked side by side, each alone
for name, m, o, at in objs:
    o.data.set_sharp_from_angle(angle=.7)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 3; w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (1, 1, 1, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .72; up = bpy.data.lights.new('up', 'SUN'); up.energy = 1.1; up.angle = 2.4; bpy.context.collection.objects.link(bpy.data.objects.new('up', up))      # a little more from above than below
def active(o): bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
if '--look' in sys.argv:
    want = sys.argv[sys.argv.index('--look') + 1].split(','); sun = bpy.data.lights.new('s', 'SUN'); sun.energy = 3; so = bpy.data.objects.new('s', sun); bpy.context.collection.objects.link(so); so.rotation_euler = (.7, .3, .6); sc.cycles.samples = 24; sc.cycles.use_denoising = True; sc.view_settings.view_transform = 'AgX'; sc.render.resolution_x, sc.render.resolution_y = 800, 560
    for nm in want:
        os_ = [o for n_, m, o, a in objs if n_.split('.')[0] == nm]; bpy.context.view_layer.update(); P_ = np.array([(o.matrix_world @ Vector(c))[:] for o in os_ for c in o.bound_box]); lo, hi = P_.min(0), P_.max(0); mid = (lo + hi) / 2; rad = np.linalg.norm(hi - lo) / 2; c = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', c); bpy.context.collection.objects.link(co); c.lens = 50; c.clip_start = .005; d = Vector((.75, -.9 if '--front' not in sys.argv else .9, .5)).normalized(); co.location = Vector(mid) + d * rad * 2.9; co.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); sc.camera = co; sc.render.filepath = f'{OUT}/prop_{nm}.png'; bpy.ops.render.render(write_still=True)
    print({n_: sum(len(p.vertices) - 2 for o in os_ for p in o.data.polygons) for n_, os_ in made.items()}); sys.exit()
# Shade from all round, worked out here and not by Cycles: these things are made of boards that touch, so a corner is nearly
# always buried in its neighbour and would bake black. So look from a little way in along each face instead, and only as far as `reach`.
from mathutils.bvhtree import BVHTree
def shade(base):
    mine = [(n_, m, o, at) for n_, m, o, at in objs if n_.split('.')[0] == base]; VV, FF = [], []
    for n_, m, o, at in mine: k = len(VV); VV += [v.co + b(at) for v in o.data.vertices]; FF += [[i + k for i in p.vertices] for p in o.data.polygons]
    tree = BVHTree.FromPolygons(VV, FF); A = np.array([v[:] for v in VV]); reach = min(.6, .3 * np.linalg.norm(A.max(0) - A.min(0)) / 2) if base not in ('column', 'ropepillar') else 2.5; rs = np.random.RandomState(4); K = 44; u = (np.arange(K) + .5) / K; ph = np.arange(K) * 2.39996; rr = np.sqrt(u); D = np.stack([np.cos(ph) * rr, np.sin(ph) * rr, np.sqrt(1 - u)], 1)
    for n_, m, o, at in mine:
        me = o.data; lit = np.zeros(len(me.vertices)); cnt = np.zeros(len(me.vertices)); off = b(at)
        for p in me.polygons:
            n = p.normal
            if n.length < .5: continue
            q = n.to_track_quat('Z', 'Y').to_matrix(); W_ = D @ np.array(q).T; W_ = [Vector(w_) for w_ in W_]; c = p.center + off; e = reach * .004
            for i in p.vertices:
                v = me.vertices[i].co + off; o_ = v.lerp(c, .22) + n * e; tot = 0
                for w_ in W_[int(cnt[i]) % 2::2]:
                    h = tree.ray_cast(o_, w_, reach); sky = .86 + .26 * w_.z; tot += sky if h[0] is None else sky * .18 + .82 * sky * (h[3] / reach) ** 1.3
                lit[i] += tot / (K // 2) * p.area; cnt[i] += 1; AREA[i] = AREA.get(i, 0) + p.area
        w_ = np.array([AREA.get(i, 1e-9) for i in range(len(lit))]); AREA.clear(); a = np.clip(lit / np.maximum(w_, 1e-12), .04, 1.15); t = np.empty(len(a) * 4, 'f'); me.color_attributes['Tint'].data.foreach_get('color', t); t = t.reshape(-1, 4); t[:, :3] = np.sqrt(np.clip(t[:, :3] * a[:, None], 0, 1)); t[:, 3] = 1
        c = me.color_attributes.new('Baked', 'FLOAT_COLOR', 'POINT'); c.data.foreach_set('color', t.ravel()); me.color_attributes.remove(me.color_attributes['Tint']); me.color_attributes.active_color = me.color_attributes['Baked']
AREA = {}
for base in order: shade(base)
tris = {}
for name, os_ in made.items():      # one node a thing, at the origin
    for o in os_: o.location = (0, 0, 0); tris[name] = tris.get(name, 0) + sum(len(p.vertices) - 2 for p in o.data.polygons)
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in os_]; bpy.context.view_layer.objects.active = os_[0]; len(os_) > 1 and bpy.ops.object.join(); o = bpy.context.view_layer.objects.active; o.name = o.data.name = name; o['at'] = [float(x) for x in THINGS[name]['at']]
for m in MATS: bpy.data.materials[m].node_tree.nodes.clear(); bpy.data.materials[m].name = 'P_' + m
bpy.ops.object.select_all(action='SELECT'); bpy.ops.export_scene.gltf(filepath=f'{OUT}/props.glb', export_format='GLB', export_normals=True, export_extras=True, export_vertex_color='ACTIVE', export_all_vertex_colors=True, export_animations=False, use_selection=True, export_materials='EXPORT'); print(tris, os.path.getsize(f'{OUT}/props.glb'))
