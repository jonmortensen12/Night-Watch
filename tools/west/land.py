"""Builds one stage's land and bakes its light: python land.py STAGE PH_DIR FREEASSETS OUT_DIR [--look] [--quick] [--samples N]
STAGE: flats canyon gulch mine gorge pass. Makes OUT/STAGE.glb, OUT/STAGE_light.npy, OUT/STAGE.json; --look only takes pictures."""
import sys, os, math, json, time, random, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); T0 = time.time()
KEY, PH, FA, OUT = sys.argv[1], *[os.path.abspath(a) for a in sys.argv[2:5]]; LOOK = '--look' in sys.argv; QUICK = '--quick' in sys.argv; os.makedirs(OUT, exist_ok=True)
import bpy; bpy.ops.wm.read_factory_settings(use_empty=True)
import kit; from kit import *
NAT = FA + '/quaternius/Ultimate Stylized Nature - May 2022/glTF/'; R = random.Random(hash(KEY) % 1 + sum(map(ord, KEY)))

# what each place is like. sun: towards it, as in web/west.js; w, h: the walls; sky, sunc: light
P = {
 'flats':  dict(sun=(.62, .60, -.50), sunc=(1, .86, .66), se=4.6, sky=(.42, .58, .95), ke=.85, sand=(.56, .36, .19), rock=(.60, .29, .15), pal=[(0, (1, .9, .85)), (.3, (1.15, 1.2, 1.2)), (.55, (.8, .7, .66)), (.8, (1.1, 1, .95)), (1, (1, .9, .85))]),
 'canyon': dict(sun=(.55, .62, -.42), sunc=(1, .84, .64), se=5.0, sky=(.42, .56, .95), ke=.95, w=13, h=15, sand=(.56, .30, .16), rock=(.60, .245, .115), pal=[(0, (1, .9, .85)), (.16, (1.25, 1.5, 1.6)), (.24, (1.05, 1, 1)), (.42, (.72, .6, .56)), (.58, (1.12, 1.05, 1)), (.72, (1.3, 1.65, 1.85)), (.78, (.95, .85, .8)), (1, (1, .9, .85))]),
 'gulch':  dict(sun=(-.60, .62, -.40), sunc=(1, .90, .74), se=4.4, sky=(.55, .64, .85), ke=1.0, w=10, h=12, sand=(.50, .39, .26), rock=(.50, .37, .24), pal=[(0, (1, 1, 1)), (.2, (1.3, 1.35, 1.35)), (.4, (.72, .68, .66)), (.55, (1.1, 1.08, 1.05)), (.75, (.85, .72, .66)), (1, (1, 1, 1))]),
 'pass':   dict(sun=(.22, .20, -1), sunc=(1, .50, .22), se=6.0, sky=(.42, .36, .72), ke=.95, w=16, h=18, sand=(.56, .28, .16), rock=(.62, .22, .11), pal=[(0, (1, .9, .85)), (.2, (1.2, 1.35, 1.4)), (.38, (.7, .58, .55)), (.6, (1.1, 1.05, 1)), (.8, (1.25, 1.45, 1.55)), (1, (1, .9, .85))]),
 'gorge':  dict(sun=(-.55, .55, -.52), sunc=(1, .82, .60), se=5.0, sky=(.42, .56, .95), ke=.95, w=48, h=90, sand=(.50, .30, .17), rock=(.64, .31, .16), pal=[(0, (1, .9, .85)), (.15, (1.25, 1.45, 1.5)), (.3, (.8, .68, .62)), (.5, (1.1, 1.05, 1)), (.66, (.72, .6, .56)), (.8, (1.3, 1.6, 1.75)), (1, (1, .9, .85))]),
 'mine':   dict(sun=None, sky=(.10, .12, .2), ke=.05, w=4.6, h=6.6, sand=(.30, .22, .16), rock=(.36, .26, .19), pal=[(0, (1, 1, 1)), (.5, (.8, .78, .76)), (.7, (1.25, 1.1, .9)), (1, (1, 1, 1))]),
}[KEY]
if KEY == 'mine': kit.L = 40.0
L = kit.L; rock, sand = np.array(P['rock']), np.array(P['sand'])
material('sand', 'sand' if KEY != 'mine' else 'plain', f'{PH}/tex/gravelly_sand_nor.jpg', bump=.8); material('rock', 'rock', f'{PH}/tex/cliff_side_nor.jpg', bump=1.5, pal=P['pal']); material('rockv', 'rock', pal=P['pal']); material('wood', 'plain'); material('props', 'plain'); material('small', 'plain'); material('poster', 'plain')
SAND, ROCK = 2.6, 7.0                                       # metres a picture of sand, of rock, covers
def nz(n): return -np.linspace(0, L, n + 1)                 # rows along the piece, first and last the same place
BANDS = []                                                  # strips of the baked light, each the whole length of the piece
def strip(name, mat, X, Y, Z, tint, uv, weight, flip, across=None):
    """a sheet (rows along z, columns across); across: how the light's picture is shared out over the columns"""
    m, n = X.shape; V = np.stack([X, Y, Z], -1).reshape(-1, 3)
    if across is None: d = np.linalg.norm(np.diff(np.stack([X, Y, Z], -1), axis=1), axis=-1).mean(0); across = np.concatenate([[0], np.cumsum(d)]); across /= across[-1]
    BANDS.append((name, mat, V, grid_faces(m, n, flip), np.broadcast_to(tint, (m * n, 3)) if np.ndim(tint) < 3 else tint.reshape(-1, 3), uv.reshape(-1, 2), np.repeat(np.linspace(0, 1, m)[:, None], n, 1).ravel(), np.repeat(across[None], m, 0).ravel(), weight))
def lay_bands():
    tot = sum(b_[-1] for b_ in BANDS); y = 0; gap = .006
    for name, mat, V, F, T, uv, u, a, w in BANDS: h = w / tot; obj(name, V, F, mat, T, uv, np.stack([u, y + gap + a * (h - 2 * gap)], 1)); y += h
def ground_h(x, z):   # the trail is flat; either side it rolls a little
    a = np.abs(x); return -.035 * np.exp(-((a - 1.3) / .22) ** 2) + smooth(3.5, 12, a) * .16 * fbm(x, 0, z, .12, 3, 5) + smooth(14, 45, a) * 1.1 * fbm(x, 0, z, .035, 3, 9)
def floor(xs, nrow, weight, across=None, tint=sand):
    z = nz(nrow); X, Z = np.meshgrid(xs, z); strip('floor', 'sand', X, ground_h(X, Z), Z, tint, np.stack([X, Z], -1) / [SAND, L / round(L / SAND)], weight, False, across)
def wall(sd, W, H, base=0., rows=24, cols=130, tier=True, rough=1.0, weight=20., seed=0, talus=1.0):
    """a canyon wall of beds of rock: hard ones stand out, soft ones are worn back; cracks run down it; a level rim for bandits at W + 0.4"""
    z = nz(cols)[:, None]; t = np.linspace(0, 1, rows) ** .95; y = base + t[None] * H; yy = y + .9 * noise(seed, 0, z, .05, seed + 3)
    hard = noise(seed * 5, yy, z * 0, .42 / rough, 21 + seed) + .5 * noise(seed * 5, yy, z * 0, 1.1 / rough, 22 + seed); ledge = smooth(-.25, .25, hard)
    big = noise(seed, y * .25, z, .045 / rough, 30 + seed); alcove = smooth(.0, .5, big) * np.sin(np.pi * np.clip(t, 0, 1))[None] ** .7
    crack = np.exp(-(noise(seed, y * .12, z, .16 / rough ** 2, 40 + seed) / .055) ** 2); d = .15 + 3.3 * alcove + .75 * (1 - ledge) + .9 * crack + .45 * (fbm(seed, y, z, .3, 3, 50 + seed) + .3)
    lip = smooth(.86, 1, t)[None]; d = d * (1 - lip) + lip * (.1 + .25 * (1 + noise(0, 0, z, .3, 60 + seed))); d = np.maximum(d, 0) * rough; foot = np.maximum(0, 1 - (y - base) / (2.4 * talus)) ** 1.6 * talus; x = W - .75 + d - foot * (.5 + .35 * noise(0, 0, z, .12, 70 + seed))
    Y = np.broadcast_to(y, x.shape).copy(); Y[:, 0] = base - .25; tint = np.broadcast_to(rock, (*x.shape, 3)) * (1 - .22 * crack[..., None]); tint = tint * (1 - np.minimum(foot, 1)[..., None] * .5) + sand * np.minimum(foot, 1)[..., None] * .5
    # over the rim: a shelf for bandits, then another step or two of cliff, here and there, against the sky
    back = [(1.0, 0), (3.2, 0)] if not tier else [(1.2, 0), (4.6, 0)]; X2 = [W - .6 + a + 0 * z for a, _ in back]; Y2 = [base + H + .3 * noise(k, 9, z, .2, 88 + seed) for k, _ in enumerate(back)]
    if tier:
        hi = smooth(-.12, .02, noise(3, 0, z, .026, 80 + seed)) * (6 + 9 * smooth(-.12, .1, noise(5, 0, z, .034, 81 + seed))) * min(H / 15, 1.9); setb = (4.6 + 3.5 * noise(7, 0, z, .07, 82 + seed)) * (1 if rough == 1 else 2.2)
        for k, (fx, fy) in enumerate(((0, .0), (.4, .42), (1.3, .5), (1.7, .97), (3.5, 1.0), (22, .9))): X2.append(W + setb + fx + .5 * noise(k, 0, z, .25, 83 + seed)); Y2.append(base + H + hi * fy + .3 * noise(k, 1, z, .3, 84))
    X = np.concatenate([x] + X2, 1); Y = np.concatenate([Y] + Y2, 1); T = np.concatenate([tint, np.broadcast_to(rock * [1.05, 1.1, 1.1], (len(z), len(X2), 3))], 1); Z = np.broadcast_to(z + 0, X.shape)
    dx = np.abs(np.diff(X, axis=1)); dy = np.abs(np.diff(Y, axis=1)); v = np.concatenate([0 * z, np.cumsum(np.maximum(dy, dx * .8), 1)], 1); v = np.broadcast_to(v.mean(0), X.shape); reps = round(L / ROCK)
    strip(f'wall{sd}', 'rock', sd * X, Y, Z, T, np.stack([Z / L * reps + .37 * (sd + seed), v / ROCK], -1), weight, sd < 0)
LUMPS = [rocklump(s, t) for s, t in ((1, 65), (2, 65), (3, 45), (4, 45), (5, 30), (6, 30))]
stones, props, wood, small = Shapes(), Shapes(), Shapes(), Shapes()
def stone(x, z, r, sink=.25): i = R.randrange(4) if r > .6 else R.randrange(2, 6); stones.mesh(LUMPS[i], (x, float(ground_h(x, z)), z), np.array([1, R.uniform(.6, .95), R.uniform(.75, 1.1)]) * r, R.random() * 6.28, rock * R.uniform(.85, 1.15), rep=ROCK * .5, sink=r * sink)
def rubble(x, z, n, spread, r):
    for _ in range(n): stone(x + R.gauss(0, spread), z + R.gauss(0, spread), r * R.uniform(.35, 1))
def side(a, b_): return R.choice((-1, 1)) * R.uniform(a, b_)
def zed(): return -R.uniform(0, L)
def scrub(n, lo, hi, f=(.28, .5)):
    for _ in range(n): x, z = side(lo, hi), zed(); bush(small, (x, float(ground_h(x, z)) - .03, z), R.uniform(*f), R)
def grass(n, lo, hi, h=.4):
    for _ in range(n): x, z = side(lo, hi), zed(); tuft(small, (x, float(ground_h(x, z)) - .02, z), h * R.uniform(.7, 1.3), R)
def dead(n, lo, hi, h=(3, 5.5)):
    T = [load(NAT + f'DeadTree_{k}.gltf', 420) for k in (4, 6, 9, 10)]
    for _ in range(n): x, z = side(lo, hi), zed(); V, F, N = R.choice(T); k = R.uniform(*h) / V[:, 1].max(); props.mesh((V, F, N), (x, float(ground_h(x, z)) - .1, z), k, R.random() * 6.28, (.30, .23, .17))
def bones(x, z, ry, ribs=7, s=1.0):
    """a cow's ribs and skull, picked clean"""
    c, q = math.cos(ry), math.sin(ry); B = (.74, .68, .55); w = lambda a, y, d: (x + (c * a + q * d) * s, y * s, z + (-q * a + c * d) * s); props.tube([w(0, .12 + .05 * math.sin(i), -.2 + i * .2) for i in range(ribs + 2)], .05 * s, B, n=5)
    for i in range(ribs):
        for sg in (-1, 1): r = .42 - abs(i - 2.5) * .035; props.tube([w(sg * math.sin(t) * r, .14 + (1 - math.cos(t)) * r * 1.1, i * .2) for t in (0, .7, 1.4, 2.0, 2.45)], [.03 * s, .03 * s, .026 * s, .02 * s, .012 * s], B, n=4)
    props.tube([w(0, .2, -.45), w(0, .2, -.62), w(0, .14, -.85), w(0, .1, -1.02)], [.10 * s, .15 * s, .10 * s, .07 * s], B, n=7)
    for sg in (-1, 1): props.tube([w(sg * .1, .28, -.58), w(sg * .3, .34, -.6), w(sg * .42, .5, -.62)], [.04 * s, .03 * s, .008 * s], (.45, .40, .33), n=5)
def post(x, z):
    """a post with a WANTED bill on it, facing whoever is coming"""
    wood.box((x, .95, z), (.13, 2.1, .13), (.34, .24, .16), rep=1, cuts=4, rng=R); wood.box((x, 1.62, z + .09), (.66, .82, .04), (.40, .29, .19), rep=1, rng=R); P_ = np.array([(-.25, 1.3, .117), (.25, 1.3, .117), (.25, 1.94, .117), (-.25, 1.94, .117)]) + [x, 0, z]; obj('bill', P_, [[0, 1, 2, 3]], 'poster', (.9, .85, .75), [(0, 0), (1, 0), (1, 1), (0, 1)])
def wheel(x, z, r, lean, tint=(.33, .25, .18)):
    """an old wagon wheel, half in the sand"""
    c, q = math.cos(lean), math.sin(lean); w = lambda a, d=0: (x + math.cos(a) * r, .55 * r + math.sin(a) * r * c + d * q, z + math.sin(a) * r * q + d * c)
    for d in (-.035, .035): props.tube([w(k / 20 * 6.283, d) for k in range(21)], .035, tint, n=4, cap=False)
    for k in range(5): props.tube([w(k * .628), w(k * .628 + math.pi)], .022, tint, n=4)

if KEY == 'flats':
    xs = np.array(sorted({s * v for s in (-1, 1) for v in (0, .6, 1.0, 1.3, 1.6, 2.1, 3, 4, 6, 9, 13, 18, 25, 34, 50, 75, 110)})); ac = np.interp(np.abs(xs), [0, 5, 20, 40, 110], [0, .13, .32, .43, .5]) * np.sign(xs) + .5
    floor(xs, 60, 1, ac)
    for _ in range(26): rubble(side(4, 40), zed(), R.randint(1, 4), .7, R.uniform(.2, .45))
    for _ in range(12): rubble(side(13, 60), zed(), R.randint(2, 5), 1.6, R.uniform(.8, 1.9))
    for _ in range(26): x, z = side(12, 70), zed(); saguaro(props, (x, float(ground_h(x, z)) - .1, z), R.uniform(2.8, 6.2), R)
    for _ in range(10): x, z = side(4, 20), zed(); barrel_cactus(props, (x, float(ground_h(x, z)) - .05, z), R.uniform(.35, .6), R)
    for _ in range(7): x, z = side(7, 28), zed(); prickly(props, (x, float(ground_h(x, z)), z), R.uniform(.6, 1.0), R)
    for _ in range(9): x, z = side(5, 26), zed(); agave(props, (x, float(ground_h(x, z)) - .04, z), R.uniform(.45, .8), R)
    scrub(70, 3.2, 16); scrub(60, 14, 60, (.35, .7)); grass(150, 2.4, 22); dead(5, 13, 40); bones(-4.2, -22, .7); wheel(4.6, -71, .6, .5); post(3.4, -40); post(-3.3, -101)
elif KEY in ('canyon', 'gulch', 'pass'):
    W, H = P['w'], P['h']; e = W + .6; xs = np.array(sorted({s * v for s in (-1, 1) for v in (0, .6, 1.0, 1.3, 1.6, 2.1, 3, 4.2, 6, 8, e * .8, e)})); floor(xs, 60, 2 * e + 2)
    for s in (-1, 1): wall(s, W, H, seed=2 + s + {'canyon': 0, 'gulch': 7, 'pass': 14}[KEY], weight=H + 7, talus=.8 if KEY == 'gulch' else 1.0)
    for _ in range(34): s = R.choice((-1, 1)); rubble(s * (W - R.uniform(.9, 1.9)), zed(), R.randint(1, 4), .45, R.uniform(.35, .9))
    for _ in range(18): rubble(side(3.4, W - 2), zed(), R.randint(1, 3), .5, R.uniform(.12, .3))
    if KEY == 'canyon': scrub(44, 3.2, W - 1.2); grass(90, 2.5, W - 1); dead(2, W - 2, W - 1.4, (2.6, 3.6)); wheel(-4.8, -55, .6, .8)
    if KEY == 'gulch':
        scrub(14, 3.2, W - 1.2, (.22, .4)); grass(46, 2.6, W - 1); dead(8, W - 2.2, W - 1.3, (3.2, 5.5))
        for k in range(7): bones(side(3.3, 7.0), -L * (k + R.random() * .6) / 7, R.random() * 6, s=R.uniform(.9, 1.5))
    if KEY == 'pass':
        scrub(44, 3.2, W - 1.4); grass(90, 2.5, W - 1); dead(3, W - 3, W - 2, (3, 4.6)); post(3.4, -52); bones(-4.4, -90, 2.4)
        for _ in range(9): x, z = side(11.5, W - 1.8), zed(); saguaro(props, (x, 0, z), R.uniform(2.6, 5), R)
elif KEY == 'gorge':
    W, H = 48, 90
    for s in (-1, 1): wall(s, W, H, -80, rows=34, cols=100, seed=31 + s, weight=52, rough=1.9, talus=5)
    xs = np.array([-52, -40, -30, -22, -17, -12, -5, 3, 10, 15, 20, 28, 38, 52.]); z = nz(40); X, Z = np.meshgrid(xs, z); bend = 7 * np.sin(Z / L * math.tau) + 3 * np.sin(Z / L * math.tau * 2 + 1); D = np.abs(X - bend); strip('floor', 'sand', X, -81.5 + 3.6 * smooth(9, 24, D) + 1.2 * fbm(X, 0, Z, .05, 3, 6), Z, np.where((D < 15)[..., None], sand * .7, sand), np.stack([X, Z], -1) / [8, 8], 18, False)      # the river bed: the game lays the water at -79.6
    z = nz(48); xs = np.linspace(-2.6, 2.6, 5); X, Z = np.meshgrid(xs, z); strip('deck', 'wood', X, 0 * X, Z, (.40, .28, .18), np.stack([X / 1.25, Z / 1.25], -1)[..., ::-1], 16, False)
    W_ = (.36, .25, .16); n = 48
    for i in range(n):
        z0 = -(i + .5) * L / n
        for s in (-1, 1): wood.box((s * 2.6, .52, z0), (.15, 1.15, .15), W_, rep=1, cuts=2, jit=.25, rng=R); wood.box((s * 2.55, 1.05, z0), (.11, .12, L / n + .02), W_, rep=1, jit=.25, rng=R); wood.box((s * 2.66, .55, z0), (.05, .14, L / n + .02), W_, rep=1, jit=.25, rng=R); wood.box((s * 2.55, -.2, z0), (.3, .34, L / n + .01), W_, rep=1, jit=.2, rng=R)
        wood.box((0, -.2, z0), (.3, .34, L / n + .01), W_, rep=1, rng=R)
    def lean(a): c, q = math.cos(a), math.sin(a); return np.array([[c, -q, 0], [q, c, 0], [0, 0, 1]])
    def tip(a): c, q = math.cos(a), math.sin(a); return np.array([[1, 0, 0], [0, c, -q], [0, q, c]])
    for i in range(8):                                       # trestle towers every 15 m, down into the gorge
        z0 = -(i + .5) * 15
        for s in (-1, 1):
            wood.box((s * (2.3 + 2.6), -40.4, z0), (.42, 80.2, .42), W_, R=lean(s * .065), rep=1.5, cuts=7, rng=R); wood.box((s * .8, -40.4, z0), (.34, 80, .34), W_, R=lean(s * .012), rep=1.5, cuts=7, rng=R)
        for k in range(7):
            y = -1 - k * 9.; w_ = 2.3 + .065 * -y; wood.box((0, y, z0 + .24), (w_ * 2 + .9, .32, .16), W_, rep=1.5, cuts=2, rng=R); a = math.atan2(9, 2 * w_ + .5)
            for s in (-1, 1): wood.box((0, y - 4.5, z0 + s * .26), (math.hypot(9, 2 * w_ + .5), .22, .10), W_, R=lean(s * a), rep=1.5, cuts=2, rng=R)
            if k < 5 and k % 2 == 0:
                for s in (-1, 1): wood.box((s * w_, y, z0 + 7.5), (.18, .26, 15), W_, rep=1.5, cuts=2, rng=R)
        for s in (-1, 1): wood.box((s * 2.35, -2.9, z0 + 3.6), (.2, .24, 7.4), W_, R=tip(.55), rep=1.5, cuts=2, rng=R); wood.box((s * 2.35, -2.9, z0 - 3.6), (.2, .24, 7.4), W_, R=tip(-.55), rep=1.5, cuts=2, rng=R)
    # spires of sandstone standing in the gorge, well clear of the bridge
    def spire(x, z, top, r, sd):
        m, k = 15, 15; a = np.linspace(0, math.tau, k)[None]; y = np.linspace(-80, top, m)[:, None]; rr = r * (1.5 - .62 * smooth(-80, top, y)) * (1 + .22 * (smooth(-.3, .3, noise(sd, y, 0, .16, 90 + sd)) - .5)) * (1 + .22 * noise(np.cos(a) * 2, np.sin(a) * 2 + sd, 0, .5, 91)); rr = np.where(np.arange(m)[:, None] == m - 1, rr * .45, rr)
        V = np.stack([x + np.cos(a) * rr, y + 0 * a, z + np.sin(a) * rr], -1); stones.add(V.reshape(-1, 3), grid_faces(m, k, True), rock * 1.05, np.stack([(a + 0 * y) * 2 / math.tau, (y + 0 * a) / ROCK], -1).reshape(-1, 2)); stones.add(np.concatenate([V[-1], [[x, top + .25, z]]]), [[i + 1, i, k] for i in range(k - 1)], rock * 1.1, out=(0, 1, 0))
    for i in range(7): spire(R.choice((-1, 1)) * R.uniform(19, 36), -(i + R.random() * .7) * L / 7, R.uniform(-22, 9), R.uniform(2.6, 5), i)
    for _ in range(36): x, z = R.choice((-1, 1)) * R.uniform(30, 43), zed(); stones.mesh(LUMPS[R.randrange(4)], (x, -80, z), R.uniform(1.5, 4.5), R.random() * 6, rock, rep=ROCK, sink=.5)
elif KEY == 'mine':
    W, H = P['w'], P['h']; xs = np.array([-5, -4.2, -3, -2, -1.3, -.7, 0, .7, 1.3, 2, 3, 4.2, 5]); z = nz(40); X, Z = np.meshgrid(xs, z); strip('floor', 'sand', X, .05 * fbm(X, 0, Z, .4, 2, 4) * smooth(1, 4, np.abs(X)), Z, sand, np.stack([X, Z], -1) / [SAND, L / round(L / SAND)], 10, False)
    a = np.linspace(0, 1, 27)[None]; zz = nz(64)[:, None]; px = np.interp(a, [0, .28, .36, .64, .72, 1], [-1, -1, -.82, .82, 1, 1]) * (W + .35); py = np.interp(a, [0, .28, .36, .5, .64, .72, 1], [-.2, 5.3, 6.5, 6.75, 6.5, 5.3, -.2]); ang = np.arctan2(py - 3, px); n = .42 * fbm(px, py, zz, .35, 4, 7) + .22 * np.maximum(0, noise(px, py, zz, .9, 8)); k = 1 + (n + .05) / np.hypot(px, py - 3); X = px * k; Y = 3 + (py - 3) * k; Z = zz + 0 * X
    per = np.cumsum(np.concatenate([[0], np.hypot(np.diff(px[0]), np.diff(py[0]))])); strip('tunnel', 'rock', X, Y, Z, rock, np.stack([Z / L * 9, (per[None] + 0 * X) / 4.4], -1), 24, True)
    TW = (.36, .24, .14)
    for i in range(4):
        z0 = -(i + .5) * 10
        for s in (-1, 1): wood.box((s * 4.3, 3.0, z0), (.36, 6.2, .36), TW, rep=1, cuts=10, jit=.2, rng=R); q = np.array([[math.cos(.78), s * math.sin(.78), 0], [-s * math.sin(.78), math.cos(.78), 0], [0, 0, 1]]); wood.box((s * 3.75, 5.55, z0), (.24, 1.7, .24), TW, R=q, rep=1, cuts=3, rng=R)
        wood.box((0, 6.18, z0), (9.0, .42, .4), TW, rep=1, cuts=12, rng=R)
        for s in (-1, 1): wood.box((s * 2.2, 6.45, z0 + 5), (.3, .1, 10), TW, rep=1, cuts=6, jit=.3, rng=R)
    for s in (-1, 1):
        for k in range(50): wood.box((s * 3.4, .04, -(k + .5) * L / 50), (1.35, .1, .2), (.26, .18, .12), rep=1, jit=.3, rng=R)
        for r in (-.45, .45):
            for k in range(10): props.box((s * 3.4 + r, .14, -(k + .5) * 4), (.07, .11, 4), (.34, .32, .31), cuts=8)
    for s, z0 in ((-1, -5), (1, -25)):                       # lanterns on the posts: the glass is the brightest thing here
        props.box((s * 3.98, 4.55, z0 + .0), (.05, .05, .5), (.1, .1, .1)); props.box((s * 3.9, 4.45, z0 + .28), (.2, .05, .2), (.08, .08, .08)); props.box((s * 3.9, 4.82, z0 + .28), (.22, .07, .22), (.08, .08, .08)); props.box((s * 3.9, 4.63, z0 + .28), (.13, .3, .13), (9, 9, 9))
    for _ in range(10): x, z = side(4.1, 4.5), zed(); stone(x, z, R.uniform(.25, .6), .3)
    G = (1.0, .62, .10)                                      # a seam of gold
    for zc, s in ((-14, 1), (-33, -1)):
        for _ in range(26): stones_z, yy = zc + R.gauss(0, 1.3), 2.6 + R.gauss(0, .5); j = int(np.argmin(np.abs(z_ - stones_z))) if (z_ := nz(64)) is not None else 0; col = (np.abs(Y[j] - yy) + 9 * (np.sign(X[j]) != s)).argmin(); props.mesh(LUMPS[5], (X[j, col] * 1.0 - s * .02, yy, stones_z), R.uniform(.03, .09), R.random() * 6, G)
lay_bands()
for s_, n_ in ((stones, 'rockv'), (props, 'props'), (small, 'small'), (wood, 'wood')): s_.done(n_, n_)
def facing(o):
    """light is baked on the side a face points to: every strip has to face the trail"""
    c = (0, 0, 3 if KEY == 'mine' else 8 if KEY != 'gorge' else 0); good = sum(1 for p in o.data.polygons if p.normal.x * (c[0] - p.center.x) + p.normal.z * (c[2] - p.center.z) > 0) / len(o.data.polygons); print('facing', o.name, round(good, 2)); assert good > .6 or o.name.startswith(('floor', 'deck')) and o.data.polygons[0].normal.z > 0, o.name
def join(k):
    obs = PARTS[k]; bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    if len(obs) > 1: bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active; o.name = o.data.name = k; return o
# the strips whose light goes in the picture, and the rest, whose light goes in their corners
if KEY == 'gorge': deck = next(o for o in PARTS['wood'] if o.name.startswith('deck')); PARTS['wood'].remove(deck); PARTS['deck'] = [deck]
for k, obs in PARTS.items():
    for o in obs: k in ('rock', 'sand', 'deck') and facing(o)
G = {k: join(k) for k in PARTS}; tris = {k: sum(len(p.vertices) - 2 for p in o.data.polygons) for k, o in G.items()}; print(KEY, tris, sum(tris.values()), round(time.time() - T0), 's')
for o in G.values():
    for d in (-1, 1): c = bpy.data.objects.new(o.name + '+', o.data); c.location.y = d * L; bpy.context.collection.objects.link(c)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.max_bounces = 6; sc.cycles.diffuse_bounces = 4; sc.cycles.sample_clamp_indirect = 6; w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (*P['sky'], 1); w.node_tree.nodes['Background'].inputs[1].default_value = P['ke']
if P['sun']: l = bpy.data.lights.new('sun', 'SUN'); l.energy = P['se']; l.color = P['sunc']; l.angle = .02; o = bpy.data.objects.new('sun', l); bpy.context.collection.objects.link(o); o.rotation_euler = (-b(P['sun'])).to_track_quat('-Z', 'Y').to_euler()
if KEY == 'mine':
    for d in (-1, 0, 1):
        for s, z0 in ((-1, -5), (1, -25)):
            for q, e in ((.28, 260), (-.9, 90)): l = bpy.data.lights.new('lamp', 'POINT'); l.energy = e; l.color = (1, .56, .22); l.shadow_soft_size = .12; o = bpy.data.objects.new('lamp', l); bpy.context.collection.objects.link(o); o.location = b((s * 3.72, 4.6, z0 + q + d * L))
def camera(at, aim, lens):
    c = bpy.data.cameras.new('c'); o = bpy.data.objects.new('c', c); bpy.context.collection.objects.link(o); o.location = b(at); c.lens = lens; c.clip_end = 2000; o.rotation_euler = (b(aim) - b(at)).to_track_quat('-Z', 'Y').to_euler(); sc.camera = o
if LOOK:
    sc.cycles.samples = 24; sc.cycles.use_denoising = True; sc.view_settings.view_transform = 'AgX'; sc.render.resolution_x, sc.render.resolution_y = 900, 560
    for n, a, t in (('a', (0, 2.2, 0), (0, 2.6, -20)), ('b', (0, 2.2, -50), (12, 4, -62)), ('c', (0, 8.5, 12), (0, 1, -14))): camera(a, t, 20); sc.render.filepath = f'{OUT}/look_{KEY}_{n}.png'; bpy.ops.render.render(write_still=True)
    print('looked', round(time.time() - T0), 's'); sys.exit()

SP = int(sys.argv[sys.argv.index('--samples') + 1]) if '--samples' in sys.argv else 12 if QUICK else 96; SW, SH = (768, 512) if QUICK else {'mine': (1024, 1024), 'flats': (2048, 1024)}.get(KEY, (1536, 1024)); bk = sc.render.bake; bk.use_pass_direct = bk.use_pass_indirect = bk.use_pass_color = True; bk.margin = 4; bk.use_clear = False
LM = [k for k in ('sand', 'rock', 'deck') if k in G]; VC = [k for k in ('rockv', 'props', 'small', 'wood', 'poster') if k in G]; im = bpy.data.images.new('light', SW, SH, float_buffer=True, alpha=True); im.generated_color = (0, 0, 0, 0)
def active(o): bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
sc.cycles.samples = SP
for k in LM:
    o = G[k]; active(o); o.data.uv_layers.active = o.data.uv_layers['light']; o.data.uv_layers['UVMap'].active_render = True; nt = o.data.materials[0].node_tree; t = nt.nodes.get('bake') or nt.nodes.new('ShaderNodeTexImage'); t.name = 'bake'; t.image = im; nt.nodes.active = t; bpy.ops.object.bake(type='DIFFUSE', target='IMAGE_TEXTURES'); print('baked', k, round(time.time() - T0), 's', flush=True)
a = np.empty(SW * SH * 4, 'f'); im.pixels.foreach_get(a); np.save(f'{OUT}/{KEY}_light.npy', a.reshape(SH, SW, 4)[::-1].astype('f2'))
sc.cycles.samples = SP * 3
for k in VC:
    o = G[k]; active(o); was = np.empty(len(o.data.vertices) * 3, 'f'); o.data.vertices.foreach_get('co', was)
    if k == 'wood': B = BAKE_AT[k]; o.data.vertices.foreach_set('co', np.stack([B[:, 0], -B[:, 2], B[:, 1]], 1).ravel().astype('f')); o.data.update()
    c = o.data.color_attributes.new('Baked', 'FLOAT_COLOR', 'POINT'); o.data.color_attributes.active_color = c; bpy.ops.object.bake(type='DIFFUSE', target='VERTEX_COLORS'); v = np.empty(len(c.data) * 4, 'f'); c = o.data.color_attributes['Baked']; c.data.foreach_get('color', v); v = v.reshape(-1, 4); o.data.vertices.foreach_set('co', was); o.data.update(); np.save(f'{OUT}/{KEY}_{k}.npy', v); print('baked', k, round(time.time() - T0), 's', flush=True)
for o in list(bpy.data.objects):
    if o not in G.values(): bpy.data.objects.remove(o, do_unlink=True)
# one scale for all its light, so that 1 is as bright as it gets; the corners' light is kept as a square root, which 8 bits can hold
lit = np.concatenate([a.reshape(-1, 4)[a.reshape(-1, 4)[:, 3] > .5][:, :3].max(1)] + [np.load(f'{OUT}/{KEY}_{k}.npy')[:, :3].max(1) for k in VC if k not in ('props', 'small')]); S = float(np.percentile(lit, 99.7)); print('scale', S)
for k, o in G.items():
    me = o.data
    if k in VC: v = np.load(f'{OUT}/{KEY}_{k}.npy'); v[:, :3] = np.sqrt(np.clip(v[:, :3] / S, 0, 1)); v[:, 3] = 1; me.color_attributes['Baked'].data.foreach_set('color', v.ravel().astype('f'))
    me.color_attributes.remove(me.color_attributes['Tint'])
    for m in me.materials: m.node_tree.nodes.clear(); m.name = 'L_' + k
bpy.ops.object.select_all(action='SELECT'); bpy.ops.export_scene.gltf(filepath=f'{OUT}/{KEY}.glb', export_format='GLB', export_normals=False, export_vertex_color='ACTIVE', export_all_vertex_colors=True, export_animations=False, use_selection=True, export_materials='EXPORT')
json.dump({'scale': S, 'L': L, 'tris': tris, 'sun': P['sun']}, open(f'{OUT}/{KEY}.json', 'w')); print('done', KEY, round(time.time() - T0), 's')
