/* Squeezes what Blender made into web/wagon/: node tools/west/pack.mjs OUT_DIR
   land/STAGE.glb one a stage; west.glb: the props (scene "props") and one scene for each of the cowboys, the Baron and the horse. */
import {NodeIO} from '@gltf-transform/core';
import {ALL_EXTENSIONS} from '@gltf-transform/extensions';
import {mergeDocuments, meshopt, prune, resample, unpartition, weld} from '@gltf-transform/functions';
import {MeshoptEncoder, MeshoptDecoder, MeshoptSimplifier} from 'meshoptimizer';
import {existsSync, mkdirSync, readFileSync, statSync, writeFileSync, copyFileSync} from 'fs';
import {join, dirname} from 'path';
import {fileURLToPath} from 'url';
const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..', '..'), IN = process.argv[2], W = join(ROOT, 'web', 'wagon');
await MeshoptSimplifier.ready; await MeshoptEncoder.ready; await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder});
mkdirSync(join(W, 'land'), {recursive: true});
function tidy(d){
  for(const m of d.getRoot().listMeshes()) for(const p of m.listPrimitives()){
    const c = p.getAttribute('COLOR_1'); if(c) p.setAttribute('COLOR_0', c);      // Blender writes a blank one first
    for(const s of p.listSemantics()) if(/^COLOR_[1-9]|TANGENT|^_/.test(s)) p.setAttribute(s, null);
    const k = p.getAttribute('COLOR_0');
    if(k && k.getElementSize() === 4){ const a = k.getArray(), n = k.getCount(), f = a instanceof Uint16Array ? 65535 : a instanceof Uint8Array ? 255 : 1, o = new Float32Array(n * 3); for(let i = 0; i < n; i++) for(let j = 0; j < 3; j++) o[i * 3 + j] = a[i * 4 + j] / f; k.setNormalized(false).setType('VEC3').setArray(o); }
  }
}
const tris = d => { let t = 0; for(const m of d.getRoot().listMeshes()) for(const p of m.listPrimitives()) t += p.getIndices().getCount() / 3; return t; };
const squeeze = (d, pos) => d.transform(weld(), prune({keepAttributes: true, keepExtras: true, keepLeaves: true}), meshopt({encoder: MeshoptEncoder, level: 'medium', quantizePosition: pos, quantizeTexcoord: 14, quantizeNormal: 8, quantizeColor: 8}));
/* A plainer version of each part of the land, on the same corners, for anything far off: material NAME~far */
function far(d){
  for(const m of d.getRoot().listMeshes()) for(const p of m.listPrimitives()){
    const mt = p.getMaterial(), name = mt.getName(); if(/small|poster|deck/.test(name)) continue;
    const pos = p.getAttribute('POSITION'), n = pos.getCount(), V = new Float32Array(n * 3), e = [], ix = new Uint32Array(p.getIndices().getArray());
    for(let i = 0; i < n; i++){ pos.getElement(i, e); V.set(e, i * 3); }
    const [out] = MeshoptSimplifier.simplify(ix, V, 3, Math.floor(ix.length * 0.3 / 3) * 3, 0.01, ['LockBorder']);
    const q = p.clone().setMaterial(mt.clone().setName(name + '~far')).setIndices(d.createAccessor().setType('SCALAR').setArray(n > 65535 ? out : new Uint16Array(out)).setBuffer(d.getRoot().listBuffers()[0]));
    m.addPrimitive(q); console.log('  ', name, ix.length / 3, '->', out.length / 3, 'far off');
  }
}
const stages = {};
for(const k of ['flats', 'canyon', 'gulch', 'mine', 'gorge', 'pass']){
  if(!existsSync(`${IN}/${k}.glb`)) continue;
  const d = await io.read(`${IN}/${k}.glb`), f = join(W, 'land', k + '.glb'); tidy(d);
  // each part its own material, by its own name (the bridge's deck and its timber start out sharing one)
  for(const n of d.getRoot().listNodes()) if(n.getMesh()) for(const p of n.getMesh().listPrimitives()) p.setMaterial(d.createMaterial('L_' + n.getName()));
  await squeeze(d, 14); far(d); await io.write(f, d);
  const j = JSON.parse(readFileSync(`${IN}/${k}.json`)); stages[k] = {scale: +j.scale.toFixed(4), L: j.L, sun: j.sun};
  console.log(k, (statSync(f).size / 1024 | 0) + ' KB', tris(d), 'triangles');
}
writeFileSync(join(W, 'land', 'land.json'), JSON.stringify(stages));
const all = await io.read(`${IN}/props.glb`); all.getRoot().listScenes()[0].setName('props'); tidy(all);
for(const k of ['Cowboy_Male', 'Cowboy_Female', 'Cowboy_Hair', 'Baron', 'Horse']){
  const d = await io.read(`${IN}/who_${k}.glb`); tidy(d); d.getRoot().listScenes()[0].setName(k);
  for(const a of d.getRoot().listAnimations()) a.setName(k + '|' + a.getName().split('|').pop());
  mergeDocuments(all, d);
}
await all.transform(unpartition(), resample()); await squeeze(all, 14); await io.write(join(W, 'west.glb'), all);
console.log('west.glb', (statSync(join(W, 'west.glb')).size / 1024 | 0) + ' KB', tris(all), 'triangles', all.getRoot().listAnimations().map(a => a.getName()).join(' '));
copyFileSync(join(ROOT, 'node_modules/meshoptimizer/meshopt_decoder.mjs'), join(ROOT, 'web/lib/meshopt_decoder.js'));
