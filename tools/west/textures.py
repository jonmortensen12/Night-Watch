"""The close-up grain of sand, rock and wood: python textures.py PH_DIR FREEASSETS WEB_TEX
Each is evened out to an average of mid grey-ish 0.5 (linear), so the land's own baked colour shows and this only adds the grain."""
import sys, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
PH, FA, OUT = sys.argv[1:4]
lin = lambda a: np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4); srgb = lambda a: np.where(a <= .0031308, a * 12.92, 1.055 * np.maximum(a, 0) ** (1 / 2.4) - .055)
def grain(src, out, size, low=.45, gain=1.0, hue=.6, q=82):
    a = lin(np.asarray(Image.open(f'{PH}/tex/{src}_diff.jpg').convert('RGB')).astype('f') / 255); m = a.mean((0, 1)); a = a / m
    big = np.stack([gaussian_filter(a[..., k], a.shape[0] / 7, mode='wrap') for k in range(3)], -1); a = a / (1 + (big - 1) * (1 - low))      # the large blotches show the repeat: soften them
    g = a.mean(-1, keepdims=True); a = g + (a - g) * hue; a = np.maximum(0, 1 + (a - 1) * gain); a /= a.mean((0, 1))
    Image.fromarray((np.clip(srgb(a * .5), 0, 1) * 255 + .5).astype('u1')).resize((size, size), Image.LANCZOS).save(f'{OUT}/{out}.webp', quality=q, method=6); print(out, a.std().round(3))
grain('gravelly_sand', 'sand', 512, low=.3, gain=1.5); grain('cliff_side', 'rock', 1024, low=.5, gain=.85, hue=.5); grain('weathered_planks', 'wood', 512, low=.8, gain=1.0, hue=.4)
