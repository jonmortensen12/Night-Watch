"""The sky's clouds and the far mesas: python sky.py PH_DIR WEB_TEX [--clouds] [--far KEY,KEY]
clouds.webp: how thick (red) and how bright (green) the cloud is, all round and up to overhead; the game colours it.
far_KEY.webp: everything on the horizon, 360 degrees round, -2 to 20.5 degrees up, drawn with that stage's light."""
import sys, os, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); PH, OUT = [os.path.abspath(a) for a in sys.argv[1:3]]
import bpy; from PIL import Image
from scipy.ndimage import gaussian_filter
bpy.ops.wm.read_factory_settings(use_empty=True)
if '--clouds' in sys.argv:
    h = bpy.data.images.load(f'{PH}/sky/kloofendal_48d_partly_cloudy_puresky.hdr'); p = np.empty(h.size[0] * h.size[1] * 4, 'f'); h.pixels.foreach_get(p); p = p.reshape(h.size[1], h.size[0], 4)[::-1, :, :3][:h.size[1] // 2]
    lum = p.mean(-1); hh, ww = lum.shape; sy, sx = np.unravel_index(np.argmax(gaussian_filter(lum, 3)), lum.shape); print('sun at', sx / ww, sy / hh)
    el = (1 - (np.arange(hh) + .5) / hh) * math.pi / 2; az = (np.arange(ww) + .5) / ww * math.tau; d = np.stack([np.cos(el)[:, None] * np.cos(az), np.sin(el)[:, None] + 0 * az, np.cos(el)[:, None] * np.sin(az)], -1); s = d[sy, sx]; a = np.arccos(np.clip(d @ s, -1, 1)) * 57.3
    r = p[..., 0] / np.maximum(p[..., 2], 1e-5); base = np.array([np.percentile(row, 15) for row in r])[:, None]; base = gaussian_filter(base, (12, 0)); den = np.clip((r - base * 1.06) / np.maximum(.95 - base, .12), 0, 1) ** .8; den *= np.clip((a - 9) / 16, 0, 1)
    l = lum / gaussian_filter(lum, 70, mode=('nearest', 'wrap')); l = np.clip(l * .62, 0, 1); im = np.stack([den, l, l * 0], -1); Image.fromarray((im * 255).astype('u1')).resize((2048, 512), Image.LANCZOS).save(OUT + '/clouds.webp', quality=78, method=6); print('clouds', os.path.getsize(OUT + '/clouds.webp'))
if '--far' in sys.argv:
    import kit; from kit import *; import random
    KEYS = sys.argv[sys.argv.index('--far') + 1].split(',')
    L_ = {'flats': ((.62, .60, -.50), (1, .86, .66), 4.6, (.42, .58, .95), (.60, .29, .15)), 'canyon': ((.55, .62, -.42), (1, .84, .64), 5, (.42, .56, .95), (.60, .245, .115)), 'gulch': ((-.60, .62, -.40), (1, .90, .74), 4.4, (.55, .64, .85), (.50, .37, .24)), 'gorge': ((-.55, .55, -.52), (1, .82, .60), 5, (.42, .56, .95), (.64, .31, .16)), 'pass': ((.22, .20, -1), (1, .50, .22), 6, (.42, .36, .72), (.62, .22, .11))}
    material('rock', 'rock', pal=[(0, (1, .9, .85)), (.16, (1.2, 1.35, 1.4)), (.3, (.95, .9, .88)), (.45, (.74, .62, .58)), (.6, (1.1, 1.05, 1)), (.75, (1.25, 1.5, 1.6)), (.82, (.9, .8, .76)), (1, (1, .9, .85))])
    R = random.Random(5)
    def mesa(x, z, r, h, seed, slab=1.0):
        """straight sides over a skirt of fallen rock, flat on top"""
        k = 150; a = np.linspace(0, math.tau, k + 1)[None]; prof = [(0, 2.3), (.10, 1.95), (.24, 1.62), (.40, 1.36), (.44, 1.14), (.55, 1.10), (.66, 1.07), (.70, 1.01), (.82, .99), (.93, .96), (1.0, .93), (1.0, .0)]; t = np.array([p_[0] for p_ in prof])[:, None]; w = np.array([p_[1] for p_ in prof])[:, None]
        cx, cz = np.cos(a), np.sin(a); n1 = noise(cx * 1.1, cz * 1.1 + seed, 0, .9, seed); n2 = noise(cx * 3, cz * 3 + seed, 0, .9, seed + 1); n3 = noise(cx * 9, cz * 9 + seed, 0, .9, seed + 2); cl = smooth(.40, .46, t); rr = r * w * (1 + .30 * n1 + .16 * n2 * (.5 + .5 * cl) + .09 * n3 * cl + .05 * (1 - cl) * noise(cx * 14, t * 3, 0, .9, seed + 3)); X, Z = x + cx * rr * slab, z + cz * rr; Y = t * h * (1 + .04 * n2 * (t > .9)) - .5
        obj('mesa', np.stack([X, Y, Z], -1).reshape(-1, 3), grid_faces(len(prof), k + 1, True), 'rock', np.broadcast_to(np.array((.60, .29, .15)), (len(prof) * (k + 1), 3)), np.zeros((len(prof) * (k + 1), 2)))
    for i in range(34): a = i / 34 * math.tau + R.uniform(-.06, .06); d = R.choice([95, 130, 175, 230]) * R.uniform(.9, 1.1); big = d / 130; mesa(math.sin(a) * d, -math.cos(a) * d, R.uniform(5, 17) * big, R.uniform(7, 17) * big ** .8, i * 3, R.uniform(.7, 1.9))
    for i in range(9): a = R.random() * math.tau; d = R.uniform(80, 140); mesa(math.sin(a) * d, -math.cos(a) * d, R.uniform(1.2, 2.6), R.uniform(8, 17), 200 + i * 3)      # needles
    for i in range(40): a = i / 40 * math.tau; mesa(math.sin(a) * 330, -math.cos(a) * 330, R.uniform(20, 50), R.uniform(10, 26), 300 + i * 3, 1.6)
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 40; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 3; sc.render.film_transparent = True; w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    c = bpy.data.cameras.new('c'); c.type = 'PANO'; c.panorama_type = 'EQUIRECTANGULAR'; c.latitude_min = math.radians(-2); c.latitude_max = math.radians(20.5); c.longitude_min = -math.pi; c.longitude_max = math.pi; c.clip_end = 3000; o = bpy.data.objects.new('c', c); bpy.context.collection.objects.link(o); o.location = (0, 0, .7); o.rotation_euler = (math.pi / 2, 0, 0); sc.camera = o; sc.render.resolution_x, sc.render.resolution_y = 4096, 256
    sc.view_settings.view_transform = 'Raw'; sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_mode = 'RGBA'; l = bpy.data.lights.new('sun', 'SUN'); l.angle = .02; so = bpy.data.objects.new('sun', l); bpy.context.collection.objects.link(so)
    for k in KEYS:
        sun, sunc, se, sky, rock = L_[k]; so.rotation_euler = (-b(sun)).to_track_quat('-Z', 'Y').to_euler(); l.energy = se; l.color = sunc; w.node_tree.nodes['Background'].inputs[0].default_value = (*sky, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .9; col = [q / p_ for q, p_ in zip(rock, (.60, .29, .15))]
        sc.render.filepath = f'/tmp/far_{k}.exr'; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(sc.render.filepath); p = np.empty(4096 * 256 * 4, 'f'); im.pixels.foreach_get(p); p = p.reshape(256, 4096, 4)[::-1].copy(); os.remove(sc.render.filepath); A = p[..., 3:]; C = p[..., :3] / np.maximum(A, 1e-3) * col / 2.5; C = np.where(A > .02, C, 0)
        for _ in range(3): bl = gaussian_filter(C * (A > .02), (2, 2, 0)) / np.maximum(gaussian_filter((A > .02).astype('f'), (2, 2, 0)), 1e-3); C = np.where(A > .02, C, bl)      # colour past the edges, so they do not go dark when shrunk
        C = np.clip(np.where(C <= .0031308, C * 12.92, 1.055 * np.maximum(C, 1e-9) ** (1 / 2.4) - .055), 0, 1); Image.fromarray((np.concatenate([C, A], -1) * 255 + .5).clip(0, 255).astype('u1')).save(f'{OUT}/far_{k}.webp', quality=80, method=6); print(k, os.path.getsize(f'{OUT}/far_{k}.webp') // 1024, 'KB')
