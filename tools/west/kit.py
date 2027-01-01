"""What the Wagon's land is made with. Game axes throughout: x right, y up, -z ahead; b() turns them into Blender's.
Everything repeats every L metres along z, so copies of one piece join up."""
import math, os, random, numpy as np, bpy, bmesh
from mathutils import Vector
def b(p): return Vector((p[0], -p[2], p[1]))
L = 120.0

# ---- noise that repeats every L metres along z (numpy, whole arrays at once)
_rs = np.random.RandomState(11); _perm = _rs.permutation(4096); _grad = _rs.normal(size=(4096, 3)); _grad /= np.linalg.norm(_grad, axis=1)[:, None]
def noise(x, y, z, f, seed=0):
    """-1..1 or so. f: bumps a metre (rounded so that a whole number fit in L)"""
    per = max(1, round(L * f)); fz = per / L; p = np.stack(np.broadcast_arrays(np.asarray(x, float) * f + seed * 7.3, np.asarray(y, float) * f + seed * 3.1, np.asarray(z, float) * fz), -1)
    i = np.floor(p).astype(int); t = p - i; u = t * t * t * (t * (t * 6 - 15) + 10); out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                h = _perm[(_perm[(_perm[(i[..., 0] + dx) & 4095] + i[..., 1] + dy) & 4095] + (i[..., 2] + dz) % per) & 4095]
                g = _grad[h]; d = g[..., 0] * (t[..., 0] - dx) + g[..., 1] * (t[..., 1] - dy) + g[..., 2] * (t[..., 2] - dz)
                out = out + d * (u[..., 0] if dx else 1 - u[..., 0]) * (u[..., 1] if dy else 1 - u[..., 1]) * (u[..., 2] if dz else 1 - u[..., 2])
    return out * 1.6
def fbm(x, y, z, f, n=4, seed=0): return sum(noise(x, y, z, f * 2 ** k, seed + k) * .5 ** k for k in range(n))
def smooth(a, b_, x): t = np.clip((x - a) / (b_ - a), 0, 1); return t * t * (3 - 2 * t)

# ---- materials for the baking: a tint painted at each point, times bands or ruts worked out from where it is
MAT = {}
def material(name, kind, nor=None, rep=6.0, bump=1.0, pal=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; K = nt.links; p = N['Principled BSDF']; p.inputs['Roughness'].default_value = 1; p.inputs['Specular IOR Level'].default_value = 0
    a = N.new('ShaderNodeVertexColor'); a.layer_name = 'Tint'; col = a.outputs[0]
    def math_(op, x, y=None, z=None):
        n = N.new('ShaderNodeMath'); n.operation = op
        for i, v in enumerate((x, y, z)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: K.new(v, n.inputs[i])
        return n.outputs[0]
    def mul(c, f):
        n = N.new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = 'MULTIPLY'; n.inputs[0].default_value = 1; K.new(c, n.inputs[6]); K.new(f, n.inputs[7]); return n.outputs[2]
    g = N.new('ShaderNodeNewGeometry'); s = N.new('ShaderNodeSeparateXYZ'); K.new(g.outputs['Position'], s.inputs[0]); X, Y, Z = s.outputs
    R = L / math.tau; ang = math_('DIVIDE', Y, R); cx = math_('MULTIPLY', math_('COSINE', ang), R); sx = math_('MULTIPLY', math_('SINE', ang), R)
    def noise4(scale, sq=1.0, detail=4):   # round and round, so that it repeats
        c = N.new('ShaderNodeCombineXYZ'); K.new(X, c.inputs[0]); K.new(math_('MULTIPLY', Z, sq), c.inputs[1]); K.new(cx, c.inputs[2]); n = N.new('ShaderNodeTexNoise'); n.noise_dimensions = '4D'; K.new(c.outputs[0], n.inputs['Vector']); K.new(sx, n.inputs['W']); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail; return n.outputs['Fac']
    def ramp(f, stops, mode='LINEAR'):
        r = N.new('ShaderNodeValToRGB'); e = r.color_ramp; e.interpolation = mode
        while len(e.elements) > 1: e.elements.remove(e.elements[-1])
        for i, (q, c) in enumerate(stops):
            k = e.elements[0] if i == 0 else e.elements.new(q); k.position = q; k.color = (*c, 1)
        K.new(f, r.inputs[0]); return r.outputs[0]
    if kind == 'rock':   # beds of sandstone: wavy bands by height, streaks of desert varnish down them
        h = math_('ADD', math_('MULTIPLY', Z, .105), math_('MULTIPLY', noise4(.06), .55)); h = math_('FRACT', h)
        col = mul(col, ramp(h, pal)); fine = noise4(.5, 7.0, 3); col = mul(col, ramp(fine, [(.25, (.72, .68, .66)), (.5, (1, 1, 1)), (.75, (1.16, 1.14, 1.1))]))
        col = mul(col, ramp(noise4(.55, .06, 3), [(.34, (.62, .56, .55)), (.5, (1, 1, 1))]))
    if kind == 'sand':   # two worn ruts, a paler crown between, drifts
        ax = math_('ABSOLUTE', math_('ADD', X, math_('MULTIPLY', math_('SUBTRACT', noise4(.25, 1, 2), .5), .35))); d = math_('ABSOLUTE', math_('SUBTRACT', ax, 1.3)); col = mul(col, ramp(math_('DIVIDE', d, 1.0), [(0, (.56, .50, .46)), (.12, (.66, .61, .57)), (.24, (1.05, 1.03, 1.0)), (.6, (1, 1, 1))]))
        edge = math_('ADD', ax, math_('MULTIPLY', noise4(.8, 1, 3), 2.0)); col = mul(col, ramp(math_('DIVIDE', edge, 6), [(.3, (1.07, 1.05, 1.03)), (.62, (.93, .91, .88)), (.72, (1, 1, 1))])); col = mul(col, ramp(noise4(.12, 1, 4), [(.3, (.74, .70, .66)), (.52, (1, 1, 1)), (.72, (1.16, 1.15, 1.12))]))
    K.new(col, p.inputs['Base Color'])
    if nor:
        im = bpy.data.images.load(nor, check_existing=True).copy(); im.scale(128, 128); im.colorspace_settings.name = 'Non-Color'; u = N.new('ShaderNodeUVMap'); u.uv_map = 'UVMap'
        t = N.new('ShaderNodeTexImage'); t.image = im; K.new(u.outputs[0], t.inputs[0]); q = N.new('ShaderNodeNormalMap'); q.inputs[0].default_value = bump; q.uv_map = 'UVMap'; K.new(t.outputs[0], q.inputs[1]); K.new(q.outputs[0], p.inputs['Normal'])
    MAT[name] = m; return m

# ---- making meshes
PARTS = {}     # material name -> objects
def obj(name, V, F, mat, tint, uv, light=None, flat=False):
    """V (n,3) game axes, F faces, tint (n,3), uv (n,2) for the pictures, light (n,2) 0..1 for the baked light"""
    me = bpy.data.meshes.new(name); V = np.asarray(V, float); me.from_pydata(np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1).tolist(), [], [list(map(int, f)) for f in F]); me.materials.append(MAT[mat])
    li = np.empty(len(me.loops), 'i'); me.loops.foreach_get('vertex_index', li)
    for n, u in (('UVMap', uv), ('light', light)):
        if u is not None: me.uv_layers.new(name=n); me.uv_layers[n].data.foreach_set('uv', np.asarray(u, 'f')[li].ravel())
    t = np.broadcast_to(np.asarray(tint, 'f'), (len(V), 3)); c = me.color_attributes.new('Tint', 'FLOAT_COLOR', 'POINT'); c.data.foreach_set('color', np.concatenate([t, np.ones((len(V), 1), 'f')], 1).ravel())
    me.polygons.foreach_set('use_smooth', [not flat] * len(me.polygons)); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); PARTS.setdefault(mat, []).append(o); return o
def grid_faces(m, n, flip=False):
    i = np.arange((m - 1) * (n - 1)).reshape(m - 1, n - 1); a = np.arange(m * n).reshape(m, n); q = np.stack([a[:-1, :-1], a[:-1, 1:], a[1:, 1:], a[1:, :-1]], -1).reshape(-1, 4); return q[:, ::-1] if flip else q
def box_uv(V, N, rep):
    """pictures laid on from the nearest side; u runs level, v up, so beds of rock stay level"""
    a = np.abs(N); k = np.argmax(a * [1, 1.15, 1], 1); u = np.where(k == 0, V[:, 2], V[:, 0]); v = np.where(k == 1, V[:, 2], V[:, 1]); return np.stack([u, v], 1) / rep

BAKE_AT = {}
class Shapes:
    """small things gathered into one mesh: corners split where an edge is sharp, so light baked at the corners stays crisp"""
    def __init__(s): s.V = []; s.F = []; s.T = []; s.U = []; s.B = []; s.n = 0
    def add(s, V, F, tint, uv=None, out=None, bake=None):
        """faces end up pointing away from the middle of the shape, or along out if it is flat (the light is baked on that side)"""
        V = np.asarray(V, float); c = V.mean(0); tot = 0
        for f in F:
            p = V[list(f)]; n = sum(np.cross(p[i] - p[0], p[i + 1] - p[0]) for i in range(1, len(f) - 1)); tot += np.dot(n, out if out is not None else p.mean(0) - c)
        if tot < -1e-9: F = [list(f)[::-1] for f in F]
        s.B.append(V if bake is None else np.asarray(bake, float)); s.V.append(V); s.F += [[i + s.n for i in f] for f in F]; s.T.append(np.broadcast_to(np.asarray(tint, float), (len(V), 3)).copy()); s.U.append(np.zeros((len(V), 2)) if uv is None else np.asarray(uv, float)); s.n += len(V)
    def box(s, at, size, tint, R=None, rep=1.0, cuts=1, jit=0, rng=None):
        """a beam: its picture runs along its longest side"""
        at = np.asarray(at, float); h = np.asarray(size, float) / 2; long = int(np.argmax(h))
        for ax in range(3):
            for sg in (-1, 1):
                u_, v_ = [a for a in range(3) if a != ax]
                if u_ != long and v_ == long: u_, v_ = v_, u_
                nu = max(1, cuts if u_ == long else 1); P = []; U = []; o = (rng or random).random() * 9
                for i in range(nu + 1):
                    for j in (0, 1): q = np.zeros(3); q[ax] = sg * h[ax]; q[u_] = (i / nu * 2 - 1) * h[u_]; q[v_] = (j * 2 - 1) * h[v_]; P.append(q); U.append(((q[v_] / rep) + o, q[u_] / rep + o))
                P = np.array(P); P2 = P @ R.T if R is not None else P; n = np.zeros(3); n[ax] = sg; F = []
                for i in range(nu): F.append([2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1])
                e = np.cross(P[2] - P[0], P[1] - P[0])
                if np.dot(e, n) < 0: F = [f[::-1] for f in F]
                k = 1 + ((rng or random).random() - .5) * jit; q3 = P * np.where(np.arange(3) == v_, .55, .97) + n * .02; s.add(P2 + at, F, np.asarray(tint) * k, U, bake=(q3 @ R.T if R is not None else q3) + at)      # corners are often buried in the next beam: take their light from a little way in
    def tube(s, pts, r, tint, n=8, ribs=0, cap=True, rep=1.0):
        """a round thing along a line of points; ribs: a cactus's pleats"""
        pts = [np.asarray(p, float) for p in pts]; r = np.broadcast_to(np.asarray(r, float), (len(pts),)); d0 = pts[1] - pts[0]; up = np.array([0, 0, 1.]) if abs(d0[1]) > .5 * np.linalg.norm(d0) else np.array([0, 1., 0]); V = []; U = []; run = 0
        for i, p in enumerate(pts):
            d = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]; d = d / np.linalg.norm(d); a = np.cross(up, d); a = a if np.linalg.norm(a) > .05 else np.cross([.6, .5, .62], d); a /= np.linalg.norm(a); c = np.cross(d, a); run += np.linalg.norm(p - pts[i - 1]) if i else 0
            for k in range(n + (0 if ribs else 1)):
                t = k / n * math.tau; q = r[i] * (1 if not ribs else (1.0 if k % 2 else .80)); V.append(p + (a * math.cos(t) + c * math.sin(t)) * q); U.append((k / n * max(1, round(math.tau * max(r) / rep * 2) / 2), run / rep))
        m = n if ribs else n + 1; F = []
        for i in range(len(pts) - 1):
            for k in range(n): a_, b_ = i * m + k, i * m + (k + 1) % m; F.append([a_, b_, b_ + m, a_ + m])
        if cap: V.append(pts[-1] + (pts[-1] - pts[-2]) / np.linalg.norm(pts[-1] - pts[-2]) * r[-1] * .35); U.append(U[-1]); e = (len(pts) - 1) * m; F += [[e + k, e + (k + 1) % m, len(V) - 1] for k in range(n)]
        t = np.broadcast_to(np.asarray(tint, float), (len(V), 3)).copy()
        if ribs:
            for i in range(len(pts)):
                for k in range(0, n, 2): t[i * m + k] *= .62
        s.add(V, F, t, U)
    def mesh(s, src, at, scale, ry, tint, rep=None, sink=0):
        """a copy of a shape (V, F, N)"""
        V, F, N = src; c, q = math.cos(ry), math.sin(ry); R = np.array([[c, 0, q], [0, 1, 0], [-q, 0, c]]); W = (V * scale) @ R.T + np.asarray(at, float) - [0, sink, 0]
        s.add(W, F, tint, box_uv(W, N @ R.T, rep) if rep else None)
    def done(s, name, mat):
        if s.n: BAKE_AT[name] = np.concatenate(s.B)
        return obj(name, np.concatenate(s.V), s.F, mat, np.concatenate(s.T), np.concatenate(s.U)) if s.n else None

def load(path, tris, height=None, split=.7):
    """a model as (V, F, N) in game axes, standing on 0, with few enough triangles"""
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=path); new = [o for o in bpy.data.objects if o not in before]; ms = [o for o in new if o.type == 'MESH' and not o.name.startswith('Icosphere')]
    bpy.ops.object.select_all(action='DESELECT')
    for o in ms: o.select_set(True)
    bpy.context.view_layer.objects.active = ms[0]
    if len(ms) > 1: bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active; M = o.matrix_world.copy(); bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(M); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); me = bpy.data.meshes.new('t'); bm.to_mesh(me); bm.free(); t = bpy.data.objects.new('t', me); bpy.context.collection.objects.link(t)
    have = sum(len(p.vertices) - 2 for p in me.polygons)
    if have > tris: d = t.modifiers.new('d', 'DECIMATE'); d.ratio = tris / have; bpy.context.view_layer.objects.active = t; bpy.ops.object.modifier_apply(modifier='d')
    me = t.data; V = np.array([(v.co.x, v.co.z, -v.co.y) for v in me.vertices]); N = np.array([(v.normal.x, v.normal.z, -v.normal.y) for v in me.vertices]); F = [list(p.vertices) for p in me.polygons]
    V[:, [0, 2]] -= (V[:, [0, 2]].max(0) + V[:, [0, 2]].min(0)) / 2; V[:, 1] -= V[:, 1].min()
    if height: V *= height / V[:, 1].max()
    for q in new: 
        if q.name in bpy.data.objects: bpy.data.objects.remove(q, do_unlink=True)
    bpy.data.objects.remove(t, do_unlink=True); return V, F, N
def rocklump(seed, tris=60, flat=.75):
    """a sandstone boulder: a ball pushed about, with faces planed off it"""
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1); r = np.random.RandomState(seed); V = np.array([v.co[:] for v in bm.verts])
    for _ in range(11): n = r.normal(size=3); n /= np.linalg.norm(n); d = r.uniform(.55, .9); over = np.maximum(0, V @ n - d); V -= over[:, None] * n * .94
    V += np.stack([noise(V[:, 0] * 2, V[:, 1] * 2, V[:, 2] * 2 + 50, .8, seed + k) for k in range(3)], 1) * .1; V[:, 2] *= flat
    for v, c in zip(bm.verts, V): v.co = c
    me = bpy.data.meshes.new('r'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('r', me); bpy.context.collection.objects.link(o); d = o.modifiers.new('d', 'DECIMATE'); d.ratio = min(1, tris / 1280); bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='d'); me = o.data
    V = np.array([(v.co.x, v.co.z, -v.co.y) for v in me.vertices]); N = np.array([(v.normal.x, v.normal.z, -v.normal.y) for v in me.vertices]); F = [list(p.vertices) for p in me.polygons]; bpy.data.objects.remove(o, do_unlink=True); V[:, 1] -= V[:, 1].min() * .8; return V, F, N

# ---- plants
SAGE = [(.20, .24, .15), (.26, .27, .15), (.16, .21, .15), (.30, .28, .16)]
def bush(s, at, r, R, tint=None, n=38):
    """sagebrush: blades from a middle, dark inside"""
    tint = np.array(tint or R.choice(SAGE)); at = np.array(at, float)
    for i in range(n):
        a, e = R.random() * 6.283, R.random() ** .7 * 1.5; d = np.array([math.cos(a) * math.sin(e), math.cos(e) * .85 + .1, math.sin(a) * math.sin(e)]); q = np.cross(d, [R.random() - .5, R.random() - .5, R.random() - .5]); q /= np.linalg.norm(q) + 1e-6; w = r * R.uniform(.10, .17); k = r * R.uniform(.7, 1.1)
        P = [at + d * k * .12, at + d * k * .62 + q * w, at + d * k, at + d * k * .62 - q * w]; s.add(P, [[0, 1, 2, 3]], [tint * .35, tint * .9, tint * R.uniform(1.0, 1.5), tint * .9])
def tuft(s, at, h, R, n=9, tint=(.52, .42, .22)):
    at = np.array(at, float); tint = np.array(tint)
    for i in range(n):
        a = R.random() * 6.283; l = R.uniform(.25, .75); d = np.array([math.cos(a) * l, 1, math.sin(a) * l]); q = np.array([-math.sin(a), 0, math.cos(a)]) * h * .035; k = h * R.uniform(.6, 1.1); s.add([at - q, at + q, at + d * k], [[0, 1, 2]], [tint * .5, tint * .5, tint * 1.25])
def saguaro(s, at, h, R, n=14, tint=(.15, .22, .10)):
    at = np.array(at, float); r = .13 + h * .028
    def limb(P, r_): k = len(P); s.tube(P, [r_ * (.86 if i == 0 else 1.0 if i < k - 2 else .93 if i == k - 2 else .62) for i in range(k)], np.array(tint) * R.uniform(.9, 1.15), n=n, ribs=1)
    limb([at + [0, h * t, 0] for t in (0, .2, .45, .7, .9, .975)], r); a0 = R.random() * 6.28
    for k in range(R.choice([0, 1, 2, 2, 3]) if h > 2.4 else 0):
        a = a0 + k * R.uniform(1.9, 3.2); y = h * R.uniform(.34, .56); out = r + h * .12; up = h * R.uniform(.2, .36); c, q = math.cos(a), math.sin(a); limb([at + [c * o, y + v, q * o] for o, v in ((r * .5, 0), (out * .72, .02 * h), (out, .07 * h), (out, .07 * h + up * .6), (out, .07 * h + up * .93), (out, .07 * h + up))], r * .66)
def barrel_cactus(s, at, h, R): at = np.array(at, float); s.tube([at + [0, h * t, 0] for t in (0, .3, .65, .9, 1)], [h * .36, h * .48, h * .47, h * .3, h * .12], (.17, .23, .11), n=16, ribs=1)
def prickly(s, at, h, R):
    at = np.array(at, float)
    def pad(p, d, k, depth):
        a = R.random() * 3.14; q = np.cross(d, [math.cos(a), 0, math.sin(a)]); q /= np.linalg.norm(q); n = np.cross(d, q); V = [p]; c = p + d * k * .5
        for i in range(8): t = i / 8 * 6.283; V.append(c - d * math.cos(t) * k * .5 + q * math.sin(t) * k * .36)
        V[0] = c + n * k * .09; V.append(c - n * k * .09); F = [[0, 1 + i, 1 + (i + 1) % 8] for i in range(8)] + [[9, 1 + (i + 1) % 8, 1 + i] for i in range(8)]; t = np.array((.20, .27, .13)) * R.uniform(.8, 1.2); s.add(V, F, t)
        if depth:
            for _ in range(R.choice([1, 2, 2])): e = d + np.array([R.uniform(-.8, .8), R.uniform(0, .4), R.uniform(-.8, .8)]); e /= np.linalg.norm(e); pad(p + d * k * .93, e, k * .82, depth - 1)
    for _ in range(3): d = np.array([R.uniform(-.6, .6), 1, R.uniform(-.6, .6)]); pad(at + [R.uniform(-.2, .2) * h, -.02, R.uniform(-.2, .2) * h], d / np.linalg.norm(d), h * .42, 2)
def agave(s, at, h, R, tint=(.22, .28, .20)):
    at = np.array(at, float)
    for i in range(18):
        a = i * 2.4; e = .25 + i / 18 * 1.0; d = np.array([math.cos(a) * math.sin(e), math.cos(e), math.sin(a) * math.sin(e)]); q = np.array([-math.sin(a), 0, math.cos(a)]) * h * .07; k = h * (1 - i * .012); s.add([at - q, at + d * k * .5 - q * 1.25 + [0, -.03 * h, 0], at + d * k, at + d * k * .5 + q * 1.25 + [0, -.03 * h, 0], at + q], [[0, 1, 2, 3, 4]], np.array(tint) * R.uniform(.8, 1.15))
