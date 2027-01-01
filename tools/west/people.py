"""The cowboys, the Baron and the horses, from the free assets, dressed better: python people.py FREEASSETS OUT NAME [--look]
NAME: Cowboy_Male Cowboy_Female Cowboy_Hair Baron Horse. Each comes out as one mesh with one material. A corner's colour is not a
colour: red is the soft shade (square root), green is which part it is (SLOTS, /16), which the game looks up in that person's own palette."""
import sys, os, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); FA, OUT, NAME = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), sys.argv[3]
import bpy, bmesh; from mathutils import Vector; from mathutils.bvhtree import BVHTree; from mathutils.kdtree import KDTree
bpy.ops.wm.read_factory_settings(use_empty=True); HORSE = NAME == 'Horse'
SRC = FA + '/quaternius/' + ('Ultimate Animated Animals - Jul 2021/glTF/Horse.gltf' if HORSE else f"Ultimate Animated Character Pack - Nov 2019/glTF/{'OldClassy_Male' if NAME == 'Baron' else NAME}.gltf")
KEEP = ('Idle', 'Walk', 'Gallop') if HORSE else ('Idle', 'Punch', 'Jump', 'SitDown')
#         0       1       2       3        4       5        6       7        8        9      10      11        12       13      14      15
SLOTS = ['Main', 'Dark', 'Light', 'Hooves', 'Hair', 'Muzzle', 'EyeW', 'EyeB', 'Saddle', 'Blanket', 'Harness', 'Bridle', 'Brass'] if HORSE else ['Skin', 'Jacket', 'Top', 'Scarf', 'Hat', 'Pants', 'Hair', 'Boots', 'Hand', 'Eye', 'Leather', 'Brass', 'Mask', 'Kit', 'Band', 'Glint']
S = {n: i for i, n in enumerate(SLOTS)}
bpy.ops.import_scene.gltf(filepath=SRC); [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o.name.startswith('Icosphere')]
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); body = next(o for o in bpy.data.objects if o.type == 'MESH')
for a in list(bpy.data.actions):
    if a.name.split('|')[-1].split('.')[0] not in KEEP: bpy.data.actions.remove(a)
arm.animation_data.action = None
for t in list(arm.animation_data.nla_tracks): arm.animation_data.nla_tracks.remove(t)
for p in arm.pose.bones: p.matrix_basis.identity()
bpy.context.view_layer.update(); W = body.matrix_world.copy(); me = body.data; groups = [g.name for g in body.vertex_groups]
V = np.array([(W @ v.co)[:] for v in me.vertices]); names = [m.name.split('.')[0] for m in me.materials]; wt = [[(g.group, g.weight) for g in v.groups] for v in me.vertices]
OUTV, OUTF, OUTS, OUTW = [], [], [], []
def add(V_, F_, slot, W_): n = len(OUTV); OUTV.extend([tuple(map(float, v)) for v in V_]); OUTF.extend([[int(i) + n for i in f] for f in F_]); OUTS.extend([slot] * len(F_) if isinstance(slot, int) else slot); OUTW.extend(W_)
def piece(sel, slot, ratio=1.0, move=None):
    """the faces of one part, welded so they shade smoothly, maybe with fewer triangles"""
    F_ = [list(p.vertices) for p, s in zip(me.polygons, sel) if s]; used = sorted({i for f in F_ for i in f}); key = {}; idx = {}; VV = []; WW = []
    for i in used:
        k = tuple(np.round(V[i], 3)); 
        if k not in key: key[k] = len(VV); VV.append(V[i] if move is None else move(V[i])); WW.append(wt[i])
        idx[i] = key[k]
    F_ = [f for f in ([idx[i] for i in f] for f in F_) if len(set(f)) == len(f)]
    if ratio < 1:
        m = bpy.data.meshes.new('p'); m.from_pydata(VV, [], F_); o = bpy.data.objects.new('p', m); bpy.context.collection.objects.link(o); d = o.modifiers.new('d', 'DECIMATE'); d.ratio = ratio; bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='d'); kd = KDTree(len(VV)); [kd.insert(v, i) for i, v in enumerate(VV)]; kd.balance(); NV = [v.co[:] for v in o.data.vertices]; WW = [WW[kd.find(v)[1]] for v in NV]; F_ = [list(p.vertices) for p in o.data.polygons]; VV = NV; bpy.data.objects.remove(o)
    add(VV, F_, slot, WW)
mat = np.array([p.material_index for p in me.polygons]); C = np.array([V[list(p.vertices)].mean(0) for p in me.polygons]); part = lambda *n: np.isin(mat, [i for i, m in enumerate(names) if m in n]); tree = BVHTree.FromPolygons(V.tolist(), [list(p.vertices) for p in me.polygons])
kd = KDTree(len(V)); [kd.insert(v, i) for i, v in enumerate(V)]; kd.balance(); near = lambda v: wt[kd.find(v)[1]]; bone = lambda n: [(groups.index(n), 1.0)]
def strap(points, n_out, w, t, slot, closed=True, weight=None):
    """a flat strap along points, standing off along n_out"""
    P = np.array(points); N = np.array(n_out); k = len(P); T = np.roll(P, -1, 0) - np.roll(P, 1, 0) if closed else np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; B = np.cross(T, N); B /= np.linalg.norm(B, axis=1)[:, None]; rows = [P - B * w / 2, P - B * w / 2 * .9 + N * t, P + B * w / 2 * .9 + N * t, P + B * w / 2]; VV = np.concatenate(rows); F_ = []
    for r in range(3):
        for i in range(k if closed else k - 1): j = (i + 1) % k; F_.append([r * k + i, r * k + j, (r + 1) * k + j, (r + 1) * k + i])
    add(VV, F_, slot, [weight or near(v) for v in VV])
def around(c, axis, n=28, off=.012, far=3.0, span=(0, math.tau)):
    """where a loop round the body (centre c, seen along axis) touches it, from outside in"""
    a = Vector(axis).normalized(); u = a.orthogonal().normalized(); w = a.cross(u); P, N = [], []
    for i in range(n):
        t = span[0] + (span[1] - span[0]) * i / n; d = u * math.cos(t) + w * math.sin(t); hit = tree.ray_cast(Vector(c) + d * far, -d, far)
        if hit[0] is None: continue
        P.append(hit[0] + d * off); N.append(d)
    R_ = np.array([(Vector(p) - Vector(c)).length for p in P]); R2 = np.maximum(R_, (np.roll(R_, 1) + np.roll(R_, -1)) / 2); return [Vector(c) + n_ * float(r) for n_, r in zip(N, R2)], N
def block(at, size, slot, weight, R_=None, r=.25):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); [setattr(v, 'co', Vector([v.co[i] * size[i] for i in range(3)])) for v in bm.verts]; bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(size) * r, segments=1, affect='EDGES'); bm.verts.ensure_lookup_table(); VV = [((R_ @ v.co) if R_ else v.co) + Vector(at) for v in bm.verts]; F_ = [[v.index for v in f.verts] for f in bm.faces]; bm.free(); add(VV, F_, slot, [weight] * len(VV))
def hat(z, k, tilt=-.06):
    """the same hat as props.py's, on the head; the brim's front is -y"""
    n = 18; cuts = [(.118, .0), (.19, -.004), (.245, .012), (.251, .018), (.245, .022), (.19, .010), (.128, .012)]; W_ = bone('Head'); M = np.array([[1, 0, 0], [0, math.cos(tilt), -math.sin(tilt)], [0, math.sin(tilt), math.cos(tilt)]])
    def rings(rows, slot):
        VV = []; 
        for i, (r, y) in enumerate(rows):
            a = np.linspace(0, math.tau, n + 1)[:-1]; side = np.abs(np.cos(a)); q = max(0, (r - .15) / .095); up = (.085 * side ** 2 * q ** 1.6 - .02 * (1 - side) ** 2 * min(q, 1)) if r > .15 else 0 * a; kk = min(1, max(0, (y - .05) / .08)); f = np.exp(-((a - math.pi * 1.5 + .55) / .35) ** 2) + np.exp(-((a - math.pi * 1.5 - .55) / .35) ** 2); dent = .035 * np.exp(-(np.cos(a) * r / .035) ** 2) if y > .14 else 0 * a; VV.append(np.stack([np.cos(a) * r * (1 - .1 * min(q, 1) * side) * (1 - .22 * kk * f), np.sin(a) * r * 1.1, y + up - dent], 1))
        VV = np.concatenate(VV) * k @ M.T + [0, .02, z]; m = len(rows); F_ = [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(m - 1) for j in range(n)]; add(VV, F_, slot, [W_] * len(VV))
    rings(cuts, S['Hat']); rings([(.128, .012), (.126, .05), (.120, .10), (.112, .135), (.098, .16), (.06, .151), (.02, .141), (.0005, .138)], S['Hat']); rings([(.131, .013), (.132, .018), (.1305, .042), (.126, .046)], S['Band'])
if HORSE:
    for n, s in (('Main', 'Main'), ('Main_Dark', 'Dark'), ('Main_Light', 'Light'), ('Hooves', 'Hooves'), ('Hair', 'Hair'), ('Muzzle', 'Muzzle'), ('Eye_White', 'EyeW'), ('Eye_Black', 'EyeB')): piece(part(n), S[s])
    top = lambda x, y, lo=1.6: tree.ray_cast(Vector((x, y, 9)), Vector((0, 0, -1)), 9)[0]; yy = C[part('Main') & (np.abs(C[:, 0]) < .3) & (C[:, 2] > 2.6), 1]; 
    hips, chest = body.vertex_groups, None; zs = [(y, top(0, y).z) for y in np.linspace(-2.2, 2.6, 25) if top(0, y)]; print('back', [(round(float(a), 2), round(b_, 2)) for a, b_ in zs])
    mid = .10; 
    def drape(y0, y1, half, off, slot, m=9, k=13, curl=0.0):   # cloth over the back: from above at the middle, from the side lower down
        VV = []
        for j in range(m):
            y = y0 + (y1 - y0) * j / (m - 1)
            for i in range(k):
                t = (i / (k - 1) * 2 - 1) * half; c = Vector((0, y, 2.75)); d = Vector((math.sin(t), 0, math.cos(t))); h = tree.ray_cast(c + d * 3, -d, 3); p = (h[0] if h[0] else c + d * .6) + d * off; VV.append(p)
        add(VV, [[j * k + i, j * k + i + 1, (j + 1) * k + i + 1, (j + 1) * k + i] for j in range(m - 1) for i in range(k - 1)], slot, [near(v) for v in VV])
    drape(mid - .62, mid + .62, 1.75, .05, S['Blanket']); drape(mid - .42, mid + .48, 1.15, .11, S['Saddle'], 7, 11)
    zt = top(0, mid).z; sw = near((0, mid, zt))
    VV = []; k = 9                                             # the seat: high at the back and front
    for j, (y, z, w_) in enumerate(((-.42, .30, .10), (-.36, .34, .20), (-.26, .20, .30), (0, .14, .36), (.26, .20, .38), (.40, .38, .36), (.48, .42, .30), (.52, .30, .30), (.52, .1, .34))):
        for i in range(k): t = i / (k - 1) * 2 - 1; VV.append((t * w_, mid + y - .04 * (1 - t * t), zt + z - .20 * t * t))
    add(VV, [[j * k + i, j * k + i + 1, (j + 1) * k + i + 1, (j + 1) * k + i] for j in range(8) for i in range(k - 1)], S['Saddle'], [sw] * len(VV)); block((0, mid - .42, zt + .40), (.10, .10, .20), S['Saddle'], sw); block((0, mid - .44, zt + .51), (.16, .16, .06), S['Saddle'], sw)
    for sg in (-1, 1): block((sg * .72, mid - .05, 2.35), (.05, .16, .9), S['Saddle'], sw); block((sg * .76, mid - .05, 1.86), (.20, .24, .07), S['Saddle'], sw); block((sg * .62, mid + .68, 3.0), (.26, .42, .44), S['Saddle'], sw)
    P, N = around((0, mid + .05, 2.75), (0, 1, 0), 26, .03); strap(P, N, .13, .03, S['Saddle'])
    # the team's harness: a padded collar, a strap round the barrel, two along the sides; a bridle on them all
    cy = -1.02; P, N = around((0, cy, 2.95), (0, 1, .55), 26, .07); strap(P, N, .26, .12, S['Harness']); P, N = around((0, -.35, 2.7), (0, 1, 0), 26, .03); strap(P, N, .12, .035, S['Harness'])
    for sg in (-1, 1):
        for z in (2.62,):
            P = []; 
            for y in np.linspace(-1.1, 1.75, 12): h = tree.ray_cast(Vector((sg * 3, y, z)), Vector((-sg, 0, 0)), 3); P.append((h[0] if h[0] else Vector((sg * .6, y, z))) + Vector((sg * .05, 0, 0)))
            strap(P, [Vector((sg, 0, 0))] * len(P), .12, .03, S['Harness'], False)
    hb = bone('Head'); hv = C[part('Main_Light', 'Muzzle')]; a0 = C[part('Muzzle')].mean(0); a1 = C[part('Eye_Black')].mean(0); a1[0] = a0[0] = 0; d = a1 - a0; print('head', a0, a1)
    for t, w_ in ((.34, .09), (1.28, .09)): c = a0 + d * t; c = c + [0, 0, -.02]; P, N = around(c, d, 18, .02, 1.4); strap(P, N, w_, .03, S['Bridle'], weight=hb)
    for sg in (-1, 1):
        P = []
        for t in np.linspace(.34, 1.28, 6): c = Vector(a0 + d * t); h = tree.ray_cast(c + Vector((sg * 2, 0, 0)), Vector((-sg, 0, 0)), 2); P.append((h[0] or c) + Vector((sg * .025, 0, 0)))
        strap(P, [Vector((sg, 0, 0))] * 6, .08, .03, S['Bridle'], False, hb); block(P[0], (.06, .12, .12), S['Brass'], hb)
else:
    if NAME == 'Baron':
        for n, s in (('Pants', 'Pants'), ('Shirt', 'Jacket'), ('Detail', 'Scarf'), ('Belt', 'Leather'), ('Hat', 'Hat')): piece(part(n), S[s])
        piece(part('Hair'), S['Hair'], .3)
    else:
        piece(part('Jacket'), S['Jacket']); piece(part('Top'), S['Top']); piece(part('Scarf'), S['Scarf']); piece(part('HatBrown') & (C[:, 2] < 2), S['Top']); piece(part('Pants') & (C[:, 2] > .46), S['Pants'])
        piece(part('Pants') & (C[:, 2] <= .46), S['Boots'], 1, lambda v: np.array([(v[0] - math.copysign(.21, v[0])) * 1.16 + math.copysign(.21, v[0]), v[1] * 1.1, v[2]]))
        def squash(v):      # hair under the hat
            v = v.copy(); r = math.hypot(v[0], v[1]); t = max(0, min(1, (v[2] - 2.90) / .12)); k = min(1, .415 / max(r, 1e-6)); v[:2] *= 1 + (k - 1) * t; v[2] = min(v[2], 2.96 + (v[2] - 2.96) * .3) if v[2] > 2.96 else v[2]; return v
        piece(part('Hair'), S['Hair'], 1 if NAME == 'Cowboy_Male' else .2, squash); hat(2.93, 3.3)
    skin = part('Skin'); foot = skin & (C[:, 2] < .6); arm_ = np.abs(C[:, 0]); piece(foot, S['Boots'], 1, lambda v: np.array([(v[0] - math.copysign(.21, v[0])) * 1.22 + math.copysign(.21, v[0]), v[1] * 1.18 - .02, v[2] * 1.05]))
    body_ = skin & ~foot; low = C[:, 2] < 2.15; piece(body_ & low & (arm_ > 1.12), S['Hand']); piece(body_ & low & (arm_ <= 1.12), S['Jacket']); piece(body_ & ~low, S['Skin'])
    for sg in (-1, 1):     # a cuff where the glove ends
        q = V[(np.abs(V[:, 0] - sg * 1.12) < .2) & (V[:, 2] > 1.5)].mean(0); P, N = around((sg * 1.10, q[1], q[2]), (sg, 0, 0), 14, .012, .5); strap(P, N, .13, .035, S['Hand'], weight=bone('LowerArm.L' if sg > 0 else 'LowerArm.R') if 'LowerArm.L' in groups else None)
    face = part('Face'); piece(face & (C[:, 2] > 2.655), S['Hair'], .4); piece(face & (C[:, 2] <= 2.655), S['Eye'], .4)
    for sg in (-1, 1):     # a glint in each eye
        e = V[[i for p, s in zip(me.polygons, face & (C[:, 2] <= 2.655) & (C[:, 0] * sg > 0)) if s for i in p.vertices]]; c = e.mean(0); block((c[0] + .012, e[:, 1].min() - .004, c[2] + .035), (.028, .02, .04), S['Glint'], bone('Head'))
    if NAME != 'Baron':
        # a gun belt with a buckle and a holster; for outlaws (Mask, Kit: the game folds these away on players) a bandana over the face and a belt of cartridges
        P, N = around((0, 0, 1.17), (0, .1, 1), 24, .03, 1.2); strap(P, N, .13, .04, S['Leather'], weight=bone('Hips')); f = min(P, key=lambda p: p[1]); block((f[0], f[1] - .05, f[2]), (.16, .05, .13), S['Brass'], bone('Hips')); r = max((p for p in P if p[0] < 0), key=lambda p: -p[0]); block((r[0] - .07, r[1], .98), (.10, .20, .42), S['Leather'], bone('Hips')); block((r[0] - .08, r[1] + .05, 1.24), (.07, .09, .16), S['Band'], bone('Hips'))
        P, N = around((0, 0, 1.68), (.72, .1, 1), 26, .035, .62); P2, N2 = zip(*[(p, n) for p, n in zip(P, N)]); strap(P2, N2, .13, .03, S['Kit'])
        for i, (p, n_) in enumerate(zip(P, N)):
            if p[1] < 0 and i % 2 == 0: q = Vector(p) + Vector(n_) * .05; block(q, (.07, .06, .15), S['Kit'], near(p), Vector((.72, .1, 1)).normalized().to_track_quat('Z', 'Y').to_matrix())
        hd = [list(p.vertices) for p, s in zip(me.polygons, body_ & ~low) if s and C[p.index][2] > 2.2 and C[p.index][2] < 2.56]; VV = []; F_ = []; k = 22
        for j, (z, out) in enumerate(((2.50, .035), (2.40, .05), (2.28, .05), (2.16, .04), (1.98, .05))):
            for i in range(k):
                t = i / k * math.tau; d = Vector((math.sin(t), -math.cos(t), 0)); fr = max(0, math.cos(t)); zz = z - (.10 * fr ** 3 if j == 4 else 0) + (.05 * fr if j == 0 else 0); h = tree.ray_cast(Vector((0, 0, zz)) + d * 1.3, -d, 1.3); q = h[0] or Vector((0, 0, zz)) + d * .4; l = math.hypot(q[0], q[1]); l = max(l, .30) if j == 3 else min(l, .36) if j == 4 else l; l += .10 * fr ** 2 * (j in (1, 2, 3)) * (NAME == 'Cowboy_Male'); VV.append(Vector((d[0] * (l + out), d[1] * (l + out), zz)))
        F_ = [[j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i] for j in range(4) for i in range(k)]; add(VV, F_, S['Mask'], [bone('Head')] * len(VV))
# one mesh of it all, on the same bones
m = bpy.data.meshes.new(NAME); inv = W.inverted(); m.from_pydata([(inv @ Vector(v))[:] for v in OUTV], [], OUTF); M_ = bpy.data.materials.new('P_person'); m.materials.append(M_); sl = np.array(OUTS)
bm = bmesh.new(); bm.from_mesh(m); dl = bm.verts.layers.deform.new('d'); sp_ = bm.verts.layers.int.new('slot'); bm.verts.ensure_lookup_table()
for v, w_ in zip(bm.verts, OUTW):
    tot = sum(x for _, x in w_) or 1
    for g, x in sorted(w_, key=lambda q: -q[1])[:4]: v[dl][g] = x / tot
for f, s in zip(bm.faces, OUTS):
    f.smooth = True
    for v in f.verts: v[sp_] = int(s)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(m); slot = np.array([v[sp_] for v in bm.verts]); bm.free(); m.set_sharp_from_angle(angle=1.0)
new = bpy.data.objects.new(NAME, m); bpy.context.collection.objects.link(new); [new.vertex_groups.new(name=g) for g in groups]; new.parent = body.parent; new.matrix_world = W; md = new.modifiers.new('a', 'ARMATURE'); md.object = arm; bpy.data.objects.remove(body); print(NAME, 'tris', sum(len(p.vertices) - 2 for p in m.polygons), 'verts', len(m.vertices))
PAL = {'Skin': (.62, .36, .2), 'Jacket': (.2, .1, .05), 'Top': (.5, .4, .28), 'Scarf': (.5, .04, .03), 'Hat': (.16, .09, .05), 'Pants': (.07, .1, .18), 'Hair': (.12, .05, .02), 'Boots': (.08, .04, .025), 'Hand': (.28, .16, .08), 'Eye': (.015, .01, .01), 'Leather': (.1, .045, .02), 'Brass': (.8, .5, .15), 'Mask': (.5, .04, .03), 'Kit': (.16, .08, .04), 'Band': (.04, .025, .02), 'Glint': (1, 1, 1),
       'Main': (.26, .11, .045), 'Dark': (.12, .05, .025), 'Light': (.36, .17, .07), 'Hooves': (.1, .08, .07), 'Muzzle': (.08, .05, .04), 'EyeW': (.5, .5, .5), 'EyeB': (.01, .01, .01), 'Saddle': (.2, .08, .035), 'Blanket': (.5, .06, .04), 'Harness': (.07, .035, .02), 'Bridle': (.06, .03, .02)}
if HORSE: PAL['Hair'] = (.04, .025, .02)
# the soft shade, from all round
c = m.color_attributes.new('Tint', 'FLOAT_COLOR', 'POINT'); lk = '--look' in sys.argv; c.data.foreach_set('color', np.concatenate([np.array([PAL[SLOTS[s]] for s in slot]) if lk else np.full((len(slot), 3), .8), np.ones((len(slot), 1))], 1).ravel().astype('f')); M_.use_nodes = True; nt = M_.node_tree; a = nt.nodes.new('ShaderNodeVertexColor'); a.layer_name = 'Tint'; nt.links.new(a.outputs[0], nt.nodes['Principled BSDF'].inputs['Base Color']); nt.nodes['Principled BSDF'].inputs['Roughness'].default_value = .8
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.max_bounces = 3; w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[1].default_value = 1; w.node_tree.nodes['Background'].inputs[0].default_value = (1, 1, 1, 1)
if lk:
    w.node_tree.nodes['Background'].inputs[1].default_value = .5; l = bpy.data.lights.new('s', 'SUN'); l.energy = 3.5; o = bpy.data.objects.new('s', l); bpy.context.collection.objects.link(o); o.rotation_euler = (.9, 0, .5); cd = bpy.data.cameras.new('c'); o = bpy.data.objects.new('c', cd); bpy.context.collection.objects.link(o); cd.lens = 50; at, aim = ((9, -7.5, 5), (0, 0, 2.6)) if HORSE else ((2.6, -6.6, 3.1), (0, 0, 1.9)); o.location = at; o.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat('-Z', 'Y').to_euler(); sc.camera = o; sc.cycles.samples = 24; sc.cycles.use_denoising = True; sc.render.resolution_x = sc.render.resolution_y = 640; sc.view_settings.view_transform = 'AgX'; sc.render.filepath = f'{OUT}/who_{NAME}.png'; bpy.ops.render.render(write_still=True); sys.exit()
bpy.ops.object.select_all(action='DESELECT'); new.select_set(True); bpy.context.view_layer.objects.active = new; c = m.color_attributes.new('Baked', 'FLOAT_COLOR', 'POINT'); m.color_attributes.active_color = c; sc.cycles.samples = 160; bpy.ops.object.bake(type='DIFFUSE', target='VERTEX_COLORS', pass_filter={'DIRECT', 'INDIRECT'}); c = m.color_attributes['Baked']; v = np.empty(len(c.data) * 4, 'f'); c.data.foreach_get('color', v); ao = np.sqrt(np.clip(v.reshape(-1, 4)[:, 0], 0, 1))
if not HORSE: ao = np.where(slot == S['Eye'], 1, ao)
hid = np.isin(slot, [S['Skin'], S['Scarf']]) if not HORSE else np.zeros(len(slot), bool); ao = np.maximum(ao, np.where(hid, .62, .3))      # what the bandana covers is not black on those without one
c.data.foreach_set('color', np.stack([ao, slot / 16, 0 * ao, 0 * ao + 1], 1).ravel().astype('f')); m.color_attributes.remove(m.color_attributes['Tint']); nt.nodes.clear()
bpy.ops.object.select_all(action='SELECT'); bpy.ops.export_scene.gltf(filepath=f'{OUT}/who_{NAME}.glb', export_format='GLB', export_normals=True, export_vertex_color='ACTIVE', export_all_vertex_colors=True, export_animations=True, export_animation_mode='ACTIONS', export_force_sampling=True, export_optimize_animation_size=True, use_selection=True, export_materials='EXPORT'); print('done', NAME, os.path.getsize(f'{OUT}/who_{NAME}.glb'), [a.name for a in bpy.data.actions])
