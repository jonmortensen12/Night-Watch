"""Fetches what the Wagon's land and props are made from: python3 fetch.py PH_DIR
Poly Haven (CC0): surfaces and one sky. ~15 MB, not kept in this repo."""
import json, os, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
OUT = sys.argv[1]
TEX = 'cliff_side gravelly_sand weathered_planks'.split()
MOD = []          # no whole models are used; add names here to fetch some
SKY = ['kloofendal_48d_partly_cloudy_puresky']
def get(u): return urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'game-asset-fetch'}), timeout=90).read()
def files(a): return json.loads(get('https://api.polyhaven.com/files/' + a))
def save(u, p):
    if os.path.exists(p): return
    os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(get(u))
def tex(t):
    f = files(t)
    for k, n in (('Diffuse', 'diff'), ('nor_gl', 'nor')): save(f[k]['1k']['jpg']['url'], f'{OUT}/tex/{t}_{n}.jpg')
def mod(m):
    g = files(m)['gltf']['1k']['gltf']; d = f'{OUT}/mod/{m}/'; save(g['url'], d + m + '.gltf')
    for k, v in g['include'].items():
        assert '..' not in k and not k.startswith('/'); save(v['url'], d + k)
def sky(s): save(files(s)['hdri']['2k']['hdr']['url'], f'{OUT}/sky/{s}.hdr')
def safe(a):
    try: a[0](a[1])
    except Exception as e: print('FAIL', a[1], e)
with ThreadPoolExecutor(6) as p: list(p.map(safe, [(tex, t) for t in TEX] + [(mod, m) for m in MOD] + [(sky, s) for s in SKY]))
