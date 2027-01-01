"""Cleans the baked light and writes web/wagon/light/STAGE.webp: python pack_light.py OUT_DIR WEB_DIR STAGE..."""
import sys, os, json, numpy as np, pyoidn
from PIL import Image
from scipy import ndimage as nd
IN, OUT, *KEYS = sys.argv[1:]; os.makedirs(OUT, exist_ok=True)
srgb = lambda x: np.where(x <= .0031308, x * 12.92, 1.055 * np.maximum(x, 1e-9) ** (1 / 2.4) - .055)
for k in KEYS:
    a = np.load(f'{IN}/{k}_light.npy').astype('f4'); have = a[..., 3] > .5; c = np.nan_to_num(a[..., :3]); S = json.load(open(f'{IN}/{k}.json'))['scale']
    fill = lambda c: c[tuple(nd.distance_transform_edt(~have, return_distances=False, return_indices=True))]
    w = 32; c = fill(c); c = np.concatenate([c[:, -w:], c, c[:, :w]], 1); c = pyoidn.denoise(np.ascontiguousarray(c), hdr=True, filter_type='RTLightmap')[:, w:-w]; c = fill(c)      # it goes round and round: clean it as if it did
    f = f'{OUT}/{k}.webp'; Image.fromarray((np.clip(srgb(np.clip(c / S, 0, 1)), 0, 1) * 255 + .5).astype('u1')).save(f, quality=86, method=6); print(k, c.shape, os.path.getsize(f) // 1024, 'KB')
