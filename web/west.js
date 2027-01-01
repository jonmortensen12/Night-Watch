/* Night Watch: Wagon - the West itself: the land, the sky, the wagon and
   everything else Blender made (tools/west/, HANDOFF.md "How the West is
   made"), and the materials they are drawn with.

   Why it is cheap. The land is not lit by the phone at all: sun, shade and
   the glow of one rock on another were worked out once, in Blender, and are
   kept in a picture (light/STAGE.webp) or in the corners' colours. What is
   left to do is two picture look-ups a pixel. A stage is one piece of land,
   120 m long (the mine 40), that joins up with itself, drawn a few times
   over: about five draws a piece.

   Only what moves - people, horses, the wagon - is lit as it goes, by one
   sun, the sky and ONE lamp (this.glow: an explosion, or the nearest mine
   lantern). Never add a second: every lamp is paid for by every pixel of
   everything lit, even at zero brightness.

   Loading is in the background. Until it is in, trail.js draws its own plain
   stand-ins, and carries on with them if a file never comes. */
import * as THREE from 'three';
import {GLTFLoader} from './lib/loaders/GLTFLoader.js';
import {MeshoptDecoder} from './lib/meshopt_decoder.js';
import {clone as skinClone} from './lib/utils/SkeletonUtils.js';

const HOME = new URL('wagon/', import.meta.url).href;
const gltf = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder), pics = new THREE.TextureLoader();
const glb = f => new Promise((yes, no) => gltf.load(HOME + f, yes, undefined, no));
function pic(f, srgb){
  return new Promise((yes, no) => pics.load(HOME + f, t => {
    t.colorSpace = srgb === false ? THREE.NoColorSpace : THREE.SRGBColorSpace;
    yes(t);
  }, undefined, no));
}

/* Each stage's light. sun must match tools/west/land.py, or the shadows on
   the ground point one way and the sun in the sky another. rock: what the
   cover rocks and pillars are dyed. expo: how bright the
   land is; dye: a last touch of colour on it. */
export const SETS = {
  flats:  {top: 0x2f78c8, hor: 0xeccb98, sun: [0.62, 0.60, -0.50], sunCol: 0xffe2b8, fog: 0xe2b984, fogD: 0.0042, amb: 0.85, sunI: 3.1, rock: 0xb0613a, cloud: 0.9, haze: 0.16, expo: 0.72, dye: [1.06, 0.93, 0.76]},
  canyon: {top: 0x2c6cba, hor: 0xf2c49a, sun: [0.55, 0.62, -0.42], sunCol: 0xffdcb0, fog: 0xd99c70, fogD: 0.0062, amb: 1.0, sunI: 2.8, rock: 0xb8552e, cloud: 0.75, haze: 0.22, expo: 1.0},
  gulch:  {top: 0x5f88ae, hor: 0xe2d0ac, sun: [-0.60, 0.62, -0.40], sunCol: 0xffeccc, fog: 0xcfb890, fogD: 0.0085, amb: 1.05, sunI: 2.6, rock: 0xa58258, cloud: 1.0, haze: 0.26, expo: 0.85, dye: [1.03, 0.97, 0.86]},
  mine:   {top: 0x0b0806, hor: 0x120c08, sun: [0, 1, 0], sunCol: 0x000000, fog: 0x0e0906, fogD: 0.026, amb: 1.5, sunI: 0, rock: 0x7a5a40, cloud: 0, haze: 1, expo: 1.3},
  gorge:  {top: 0x2c68b4, hor: 0xf6cf9c, sun: [-0.55, 0.55, -0.52], sunCol: 0xffdcae, fog: 0xe0b084, fogD: 0.0046, amb: 1.0, sunI: 3.0, rock: 0xc06a3c, cloud: 0.9, haze: 0.22, expo: 0.95, dye: [1.05, 0.97, 0.86]},
  pass:   {top: 0x2c2f74, hor: 0xff8c48, sun: [0.22, 0.20, -1], sunCol: 0xff8a44, fog: 0xd0714a, fogD: 0.0062, amb: 0.9, sunI: 3.0, rock: 0xb04628, cloud: 1.0, haze: 0.14, expo: 1.05, dye: [1.08, 0.97, 0.80]},
};

/* ---------- materials ---------- */
const boom = {value: new THREE.Vector4(0, 0, 0, 0)}, torch = {value: 0}, half = {value: new THREE.Vector2(1, 1)};
/* corners' colours are kept as square roots, which eight bits can hold */
const ROOT = s => s.replace('#include <color_fragment>', 'diffuseColor.rgb *= vColor.rgb * vColor.rgb;');
/* baked land: light already in it. An explosion near by lifts it; in the mine, so does where the phone looks. */
function landMat(o, key){
  const m = new THREE.MeshBasicMaterial(o);
  m.onBeforeCompile = s => {
    s.uniforms.uBoom = boom; s.uniforms.uTorch = torch; s.uniforms.uHalf = half;
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nuniform vec4 uBoom; varying float vBoom;')
      .replace('#include <fog_vertex>', '#include <fog_vertex>\nvec3 bd = (modelMatrix * vec4(transformed, 1.0)).xyz - uBoom.xyz; vBoom = uBoom.w / (1.0 + dot(bd, bd) * 0.06);');
    s.fragmentShader = (o.vertexColors ? ROOT(s.fragmentShader) : s.fragmentShader).replace('#include <common>', '#include <common>\nvarying float vBoom; uniform float uTorch; uniform vec2 uHalf;')
      .replace('#include <opaque_fragment>', 'outgoingLight *= 1.0 + vBoom * vec3(1.0, 0.55, 0.22) + uTorch * smoothstep(0.85, 0.0, length((gl_FragCoord.xy - uHalf) / min(uHalf.x, uHalf.y)));\n#include <opaque_fragment>');
  };
  m.customProgramCacheKey = () => 'land' + key;
  return m;
}
/* things that move */
function lit(Kind, o, key){
  const m = new Kind(Object.assign({vertexColors: true}, o));
  m.onBeforeCompile = s => { s.fragmentShader = ROOT(s.fragmentShader); };
  m.customProgramCacheKey = () => 'root' + key;
  return m;
}
/* People and horses: one material each, whose corners say how shaded they
   are (red) and which part they are (green, /16). The part's colour comes
   from this one's own palette, and a part whose bit is set in hide is folded
   away to nothing: a hat shot off, a player's missing bandana. */
export function personMat(pal, hide){
  const m = new THREE.MeshLambertMaterial({vertexColors: true});
  m.userData.pal = {value: pal}; m.userData.hide = {value: new Float32Array(16)};
  (hide || []).forEach(i => { m.userData.hide.value[i] = 1; });
  m.onBeforeCompile = s => {
    s.uniforms.uPal = m.userData.pal; s.uniforms.uHide = m.userData.hide;
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nuniform vec3 uPal[16]; uniform float uHide[16];')
      .replace('#include <color_vertex>', 'int part = int(color.g * 16.0 + 0.5); vColor.rgb = uPal[part] * color.r * color.r;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nif(uHide[int(color.g * 16.0 + 0.5)] > 0.5) transformed = vec3(0.0);');
  };
  m.customProgramCacheKey = () => 'person';
  return m;
}

/* ---------- what is loaded ---------- */
const W = {ready: false, tex: {}, props: {}, people: {}, land: {}, info: null, mats: {}};
let asked = null;
export function load(){
  if(!asked) asked = Promise.all([glb('west.glb'), fetch(HOME + 'land/land.json').then(r => { if(!r.ok) throw new Error('land.json'); return r.json(); }),
    pic('tex/sand.webp'), pic('tex/rock.webp'), pic('tex/wood.webp'), pic('tex/cap_metal.webp'), pic('tex/cap_gloss.webp'), pic('tex/clouds.webp', false), pic('tex/wanted.webp')])
    .then(([g, info, sand, rock, wood, metal, gloss, clouds, wanted]) => {
      for(const t of [sand, rock, wood, clouds]) t.wrapS = t.wrapT = THREE.RepeatWrapping;
      clouds.wrapT = THREE.ClampToEdgeWrapping;
      sand.anisotropy = 4; rock.anisotropy = 2; wood.anisotropy = 4;
      wanted.flipY = false; wanted.needsUpdate = true;
      for(const t of [sand, rock, wood]){ t.flipY = false; t.needsUpdate = true; }
      W.tex = {sand, rock, wood, metal, gloss, clouds, wanted}; W.info = info;
      for(const s of g.scenes){
        if(s.name === 'props') for(const o of [...s.children]) W.props[o.userData.name || o.name] = o;
        else W.people[s.name] = {scene: s, clips: Object.fromEntries(g.animations.filter(a => a.name.startsWith(s.name + '|')).map(a => [a.name.split('|').pop(), a]))};
      }
      for(const k of ['wood', 'rock', 'paint', 'metal', 'gloss', 'cloth']) W.mats[k] = mat(k);
      W.ready = true;
      return W;
    });
  return asked;
}
export const ready = () => W.ready;
export const tex = k => W.tex[k];

/* A fresh material of one of the six kinds (to dye, or to flash when hit). */
export function mat(kind, color){
  const c = new THREE.Color(color == null ? 0xffffff : color), L = THREE.MeshLambertMaterial;
  // the grain pictures average a half, so twice them is none at all
  if(kind === 'wood') return lit(L, {map: W.tex.wood, color: c.multiply(new THREE.Color().setRGB(2.9, 2.2, 1.6))}, 'm');      // seasoned, not grey
  if(kind === 'rock') return lit(L, {map: W.tex.rock, color: c.multiplyScalar(2)}, 'm');
  if(kind === 'metal') return lit(THREE.MeshMatcapMaterial, {matcap: W.tex.metal, color: c.multiplyScalar(2.2)}, 'c');
  if(kind === 'gloss') return lit(THREE.MeshMatcapMaterial, {matcap: W.tex.gloss, color: c.multiplyScalar(2.2)}, 'c');
  return lit(L, {color: c, side: THREE.DoubleSide}, 'p');
}

/* A copy of a thing by name, in a group of its own; its moving parts hang
   from it as userData.part.NAME, each turning about its own middle.
   dye: {kind: colour or material} in place of the shared ones. */
export function thing(name, dye){
  if(!W.props[name]) return null;
  const made = {}, use = k => dye && dye[k] != null ? dye[k].isMaterial ? dye[k] : made[k] || (made[k] = mat(k, dye[k])) : W.mats[k];
  const copy = src => { const o = src.clone(true); o.traverse(q => { if(q.isMesh) q.material = use((q.material.name || '').replace('P_', '')) || q.material; }); const g = new THREE.Group(); g.add(o); return g; };
  const g = copy(W.props[name]);
  g.userData.part = {};
  for(const k in W.props) if(k.startsWith(name + '.')){
    const p = copy(W.props[k]), at = W.props[k].userData.at;
    if(at) p.position.fromArray(at);
    g.add(p); g.userData.part[k.slice(name.length + 1)] = p;
  }
  g.userData.dyed = made;
  return g;
}

/* ---------- people and horses ---------- */
const lin = c => new THREE.Color(c);
/* A person or a horse: {name, height, pal: [16 colours], hide: [parts]}.
   They face -z and stand on y 0. userData has mixer, play, bones, mat. */
export function person(name, height, pal, hide, ghost){
  const P = W.people[name];
  if(!P) return null;
  const inner = skinClone(P.scene), m = personMat(pal.map(lin), hide), bones = {}, g = new THREE.Group();
  let skins = [];
  inner.traverse(o => {
    if(o.isBone){ const k = o.name.replace(/[._]/g, '').replace(/\d+$/, ''); if(!bones[k]) bones[k] = o; }
    if(o.isSkinnedMesh) skins.push(o);
  });
  for(const o of skins){
    o.material = m; o.frustumCulled = false; o.renderOrder = -1;
    if(ghost){      // see-through, but not through to their own far side: depth first, then the picture
      m.transparent = true; m.opacity = ghost;
      const d = o.clone(); d.skeleton = o.skeleton; d.bindMatrix = o.bindMatrix; d.material = personMat(m.userData.pal.value, hide);
      d.material.userData.hide = m.userData.hide; d.material.colorWrite = false; d.material.transparent = true; d.renderOrder = -2; o.parent.add(d);
    }
  }
  const s = height / (name === 'Horse' ? 4.81 : 3.45);      // how tall they stand in the file
  inner.scale.multiplyScalar(s); inner.rotation.y += Math.PI;
  g.add(inner);
  const mixer = new THREE.AnimationMixer(inner), U = g.userData;
  Object.assign(U, {mixer, bones, mat: m, scale: s, model: inner, skins});
  U.play = (clip, speed) => {
    const a = P.clips[clip];
    if(!a) return null;
    if(U.action && U.action.getClip() === a){ U.action.timeScale = speed || 1; return U.action; }
    const act = mixer.clipAction(a);
    act.reset().setEffectiveTimeScale(speed || 1).play();
    if(U.action) U.action.crossFadeTo(act, 0.25, false);
    return (U.action = act);
  };
  U.hide = (part, on) => { m.userData.hide.value[part] = on ? 1 : 0; };
  return g;
}
/* Give back what one person, horse or dyed thing had of its own on the
   graphics chip: shapes and pictures are shared and stay. */
export function forget(obj){
  obj.traverse(o => {
    if(o.isSkinnedMesh){ o.skeleton.dispose(); o.material.dispose(); }
    for(const k in o.userData.dyed || {}) o.userData.dyed[k].dispose();
  });
}

/* ---------- the land ---------- */
/* Cut a mesh into lengths along the trail, sharing its corners, so that the
   ones behind a phone or off to the side are not drawn. */
function slice(o, size){
  const g = o.geometry, pos = g.attributes.position, ix = g.index.array, bins = new Map(), v = new THREE.Vector3(), toPiece = new THREE.Matrix4();
  o.updateMatrix(); toPiece.copy(o.matrix);
  const zs = new Float32Array(pos.count);
  for(let i = 0; i < pos.count; i++) zs[i] = v.fromBufferAttribute(pos, i).applyMatrix4(toPiece).z;
  for(let i = 0; i < ix.length; i += 3){
    const k = Math.floor((zs[ix[i]] + zs[ix[i + 1]] + zs[ix[i + 2]]) / 3 / size);
    if(!bins.has(k)) bins.set(k, []);
    bins.get(k).push(ix[i], ix[i + 1], ix[i + 2]);
  }
  for(const [k, list] of bins){
    const c = new THREE.BufferGeometry();
    for(const a in g.attributes) c.setAttribute(a, g.attributes[a]);
    c.setIndex(list);
    const b = new THREE.Box3(); for(const i of list) b.expandByPoint(v.fromBufferAttribute(pos, i));
    c.boundingBox = b; c.boundingSphere = b.getBoundingSphere(new THREE.Sphere());
    const m = new THREE.Mesh(c, o.material); m.applyMatrix4(toPiece); m.userData = {small: o.userData.small, far: o.userData.far, z: (k + 0.5) * size};
    o.parent.add(m);
  }
  o.parent.remove(o);
}
const partsOf = p => { const l = []; p.traverse(o => { if(o.isMesh) l.push(o); }); return l; };
const AHEAD = 300, LEN = 600;       // pieces run from 300 m ahead to 300 m behind, and go round
/* One stage's land: {group, move(dist), tint(colour)}. Fetched once. */
export function land(key){
  if(W.land[key]) return W.land[key];
  return (W.land[key] = Promise.all([load(), glb('land/' + key + '.glb'), pic('light/' + key + '.webp')]).then(([, g, light]) => {
    const I = W.info[key], S = I.scale, t = W.tex, X = SETS[key].expo;
    light.wrapS = THREE.RepeatWrapping; light.channel = 1; light.flipY = false; light.anisotropy = 2; light.needsUpdate = true;
    const lm = {lightMap: light, lightMapIntensity: Math.PI * 2 * S * X}, vc = (o, k) => landMat(Object.assign({vertexColors: true}, o), k);
    const M = {
      sand: landMat({map: t.sand, ...lm}, 'l'), rock: landMat({map: t.rock, ...lm}, 'l'), deck: landMat({map: t.wood, ...lm}, 'l'),
      rockv: vc({map: t.rock}, 'v'), wood: vc({map: t.wood}, 'v'), poster: vc({map: t.wanted}, 'v'), props: vc({side: THREE.DoubleSide}, 'p'), small: vc({side: THREE.DoubleSide}, 'p'),
    };
    const base = {sand: 1, rock: 1, deck: 1, rockv: 2 * S * X, wood: 2 * S * X, poster: S * X, props: S * X, small: S * X};
    const group = new THREE.Group(), pieces = [], src = g.scene, dye = new THREE.Color().setRGB(...(SETS[key].dye || [1, 1, 1]));
    const all = []; src.traverse(o => { if(o.isMesh) all.push(o); });
    for(const o of all){ const [k, off] = (o.material.name || '').replace('L_', '').split('~'); o.material = M[k] || M.props; o.userData.far = k === 'small' || k === 'poster' || k === 'deck' ? 0 : off ? 2 : 1; o.userData.small = k === 'small'; slice(o, 40); }
    const n = key === 'mine' ? 5 : Math.round(LEN / I.L), run = n * I.L, ahead = key === 'mine' ? 120 : AHEAD;
    for(let i = 0; i < n; i++){ const p = i ? src.clone(true) : src; p.userData.z0 = i * I.L; group.add(p); pieces.push(p); }
    const water = key === 'gorge' ? river(group) : null;
    group.visible = false;
    return {key, group, light, L: I.L, run,
      move(dist){ for(const p of pieces){
        const z = p.position.z = ((p.userData.z0 + dist) % run + run) % run - ahead + I.L;
        // grass and sage are only worth drawing near by; far off, the plainer version of the rest will do
        for(const o of p.userData.parts || (p.userData.parts = partsOf(p))){ const u = o.userData, at = Math.abs(z + u.z); o.visible = u.small ? at < 100 : u.far ? at < 75 === (u.far === 1) : true; }
      } if(water){ water.uAt.value = dist; water.uT.value = performance.now() / 1000; } },
      tint(c){ for(const k in M) M[k].color.copy(c).multiplyScalar(base[k]).multiply(dye); if(water) water.uTint.value.copy(c); }};
  }));
}
/* The river at the bottom of the gorge: a flat sheet that glints, over the bed Blender made. */
function river(group){
  const u = THREE.UniformsUtils.merge([THREE.UniformsLib.fog, {uAt: {value: 0}, uT: {value: 0}, uTint: {value: new THREE.Color(1, 1, 1)}, tN: {value: null}}]);
  u.tN.value = W.tex.clouds;
  const m = new THREE.Mesh(new THREE.PlaneGeometry(90, LEN, 1, 12).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({uniforms: u, fog: true,
    vertexShader: '#include <common>\n#include <fog_pars_vertex>\nvarying vec3 vP; void main(){ vec4 w = modelMatrix * vec4(position, 1.0); vP = w.xyz; vec4 mvPosition = viewMatrix * w; gl_Position = projectionMatrix * mvPosition;\n#include <fog_vertex>\n}',
    fragmentShader: `#include <common>\n#include <fog_pars_fragment>\nvarying vec3 vP; uniform float uAt, uT; uniform vec3 uTint; uniform sampler2D tN;
      void main(){ vec2 p = vec2(vP.x, vP.z - uAt) / 60.0; p.y = fract(p.y / 10.0) * 10.0;
      float a = texture2D(tN, vec2(p.x * 1.3, p.y * 0.5 + uT * 0.02)).g, b = texture2D(tN, vec2(p.x * 2.9 + 0.3, p.y * 1.5 + uT * 0.045)).g, k = a * b;
      vec3 v = normalize(vP - cameraPosition); float f = 0.12 + 0.75 * pow(1.0 - abs(v.y), 3.0);
      vec3 c = mix(vec3(0.03, 0.13, 0.13), vec3(0.34, 0.50, 0.62), clamp(f + (k - 0.25) * 0.9, 0.0, 1.0)) + vec3(1.0, 0.85, 0.6) * smoothstep(0.52, 0.75, k) * 0.7;
      gl_FragColor = vec4(c * uTint, 1.0);\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n#include <fog_fragment>\n}`}));
  m.position.set(0, -78.7, 0); group.add(m);
  return u;
}
/* light on the land from a blast: where, how strong (0 is none) */
export function setBoom(p, k){ boom.value.set(p.x, p.y, p.z, k); }
export function setTorch(k, w, h){ torch.value = k; half.value.set(w / 2, h / 2); }

/* ---------- the sky ---------- */
const FAR_Z = 'gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);';
const SKY_FRAG = `
varying vec3 vDir; varying vec2 vUv;
uniform vec3 uTop, uHor, uSun, uSunCol, uFog; uniform float uStars, uCloud, uDrift; uniform sampler2D tCloud;
float h(vec3 p){ p = fract(p * vec3(0.1031, 0.1030, 0.0973)); p += dot(p, p.yxz + 33.33); return fract((p.x + p.y) * p.z); }
void main(){
  vec3 d = normalize(vDir);
  float up = max(d.y, 0.0), s = max(0.0, dot(d, uSun)), s2 = s * s, s8 = s2 * s2 * s2 * s2;
  vec3 col = mix(uHor, uTop, 1.0 - pow(1.0 - up, 3.2));
  float s64 = pow(s8, 8.0);
  col += uSunCol * (s8 * 0.07 + s64 * 0.30 + pow(s64, 12.0) * 1.1);
  if(uStars > 0.01) col += step(0.998, h(floor(d * 300.0))) * uStars * smoothstep(0.05, 0.4, up);
  vec2 c = texture2D(tCloud, vec2(vUv.x + uDrift, max(0.0, vUv.y * 2.0 - 1.0))).rg;
  float den = c.r * uCloud * smoothstep(0.0, 0.10, d.y);
  vec3 lit = mix(mix(uTop, uHor, 0.55) * 0.95, (uSunCol * 0.55 + uHor * 0.45 + 0.12) * 1.25, smoothstep(0.30, 0.95, c.g)) + uSunCol * s8 * 0.35;
  col = mix(col, lit, den * 0.92);
  col += uSunCol * smoothstep(0.99972, 0.99982, s) * 6.0 * (1.0 - den);
  col = mix(uFog, col, smoothstep(-0.03, 0.02, d.y));      // under the horizon: where the land has faded to
  gl_FragColor = vec4(col, 1.0);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;
const FAR_FRAG = `
varying vec2 vUv; uniform sampler2D tFar; uniform vec3 uHaze, uTint; uniform float uHazeK;
void main(){
  vec4 t = texture2D(tFar, vec2(1.25 - vUv.x, vUv.y));
  // thicker near the ground, where the land runs out into it
  gl_FragColor = vec4(mix(t.rgb * 2.5 * uTint, uHaze, clamp(uHazeK + (1.0 - uHazeK) * smoothstep(0.20, 0.07, vUv.y), 0.0, 1.0)), t.a);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;
export class Sky {
  constructor(scene){
    const none = new THREE.DataTexture(new Uint8Array([0, 0, 0, 0]), 1, 1); none.needsUpdate = true;
    const C = () => ({value: new THREE.Color()});
    this.u = {uTop: C(), uHor: C(), uSun: {value: new THREE.Vector3(0, 1, 0)}, uSunCol: C(), uFog: C(), uStars: {value: 0}, uCloud: {value: 0}, uDrift: {value: 0}, tCloud: {value: none}};
    // drawn last of the solid things, as far off as can be: only where nothing else is
    this.dome = new THREE.Mesh(new THREE.SphereGeometry(900, 48, 32), new THREE.ShaderMaterial({uniforms: this.u, fragmentShader: SKY_FRAG, side: THREE.BackSide, depthWrite: false, fog: false,
      vertexShader: `varying vec3 vDir; varying vec2 vUv; void main(){ vDir = position; vUv = uv; ${FAR_Z} gl_Position.z = gl_Position.w * 0.99999; }`}));
    this.dome.renderOrder = 20; this.dome.frustumCulled = false; scene.add(this.dome);
    this.f = {tFar: {value: none}, uHaze: C(), uTint: {value: new THREE.Color(1, 1, 1)}, uHazeK: {value: 0.4}};
    const lo = -2, hi = 20.5, rad = Math.PI / 180;
    this.far = new THREE.Mesh(new THREE.SphereGeometry(700, 72, 4, 0, Math.PI * 2, (90 - hi) * rad, (hi - lo) * rad), new THREE.ShaderMaterial({uniforms: this.f, fragmentShader: FAR_FRAG, side: THREE.BackSide, transparent: true, depthWrite: false, fog: false,
      vertexShader: `varying vec2 vUv; void main(){ vUv = uv; ${FAR_Z} gl_Position.z = gl_Position.w * 0.9999; }`}));
    this.far.renderOrder = -10; this.far.frustumCulled = false; this.far.visible = false; scene.add(this.far);
    this.pics = {};
  }
  /* the mesas on the horizon for a stage (none for the mine) */
  async horizon(key){
    this.want = key;
    if(!this.pics[key]) this.pics[key] = pic('tex/far_' + key + '.webp').then(t => { t.wrapS = THREE.RepeatWrapping; t.anisotropy = 2; return t; }, () => null);
    const t = await this.pics[key];
    if(this.want !== key) return;
    if(t) this.f.tFar.value = t;
    this.far.visible = !!t;
  }
  place(cam){ this.dome.position.copy(cam.position); this.far.position.copy(cam.position); }
}

/* ---------- soft shadows under things, all in one draw ---------- */
export class Blobs {
  constructor(scene, n){
    const s = 64, c = document.createElement('canvas'); c.width = c.height = s;
    const g = c.getContext('2d'), r = g.createRadialGradient(s / 2, s / 2, 0, s / 2, s / 2, s / 2);
    r.addColorStop(0, 'rgba(0,0,0,1)'); r.addColorStop(0.45, 'rgba(0,0,0,0.75)'); r.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = r; g.fillRect(0, 0, s, s);
    this.mesh = new THREE.InstancedMesh(new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({map: new THREE.CanvasTexture(c), color: 0x1a0e08, transparent: true, opacity: 0.5, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2, toneMapped: false}), n);
    this.mesh.frustumCulled = false; this.mesh.renderOrder = -5; this.max = n; this.n = 0; scene.add(this.mesh);
    this.o = new THREE.Object3D();
  }
  start(){ this.n = 0; }
  add(x, y, z, w, l, turn){
    if(this.n >= this.max) return;
    const o = this.o; o.position.set(x, y + 0.03, z); o.rotation.set(0, turn || 0, 0); o.scale.set(w, 1, l); o.updateMatrix(); this.mesh.setMatrixAt(this.n++, o.matrix);
  }
  done(k){ this.mesh.count = this.n; this.mesh.instanceMatrix.needsUpdate = true; this.mesh.material.opacity = k; }
}

/* ---------- dust and smoke, all in one draw ---------- */
export class Dust {
  constructor(scene, n){
    this.n = n; this.next = 0; this.p = [];
    const geo = new THREE.BufferGeometry(), at = (k, s) => { const a = new THREE.BufferAttribute(new Float32Array(n * s), s).setUsage(THREE.DynamicDrawUsage); geo.setAttribute(k, a); return a; };
    this.pos = at('position', 3); this.col = at('aCol', 4); this.size = at('aSize', 1);
    for(let i = 0; i < n; i++) this.p.push({t: 1, life: 1, v: new THREE.Vector3(), s: 1, a: 0, grow: 1});
    this.u = {uScale: {value: 500}};
    this.points = new THREE.Points(geo, new THREE.ShaderMaterial({uniforms: this.u, transparent: true, depthWrite: false,
      vertexShader: 'attribute vec4 aCol; attribute float aSize; varying vec4 vC; varying float vR; uniform float uScale; void main(){ vC = aCol; vec4 m = modelViewMatrix * vec4(position, 1.0); gl_Position = projectionMatrix * m; gl_PointSize = min(uScale * aSize / max(0.3, -m.z), uScale * 0.5); vC.a *= smoothstep(0.6, 2.0, -m.z); vR = fract(position.x * 7.3 + aSize); }',
      fragmentShader: 'varying vec4 vC; varying float vR; void main(){ vec2 p = gl_PointCoord * 2.0 - 1.0; float a = atan(p.y, p.x) + vR * 6.28, r = length(p) * (1.0 + 0.12 * sin(a * 3.0) + 0.08 * sin(a * 5.0 + vR * 9.0)); float d = 1.0 - smoothstep(0.15, 1.0, r); if(d < 0.01) discard; gl_FragColor = vec4(vC.rgb * (0.86 - 0.22 * p.y), vC.a * d);\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}'}));
    this.points.frustumCulled = false; this.points.renderOrder = 2; scene.add(this.points);
  }
  puff(x, y, z, vx, vy, vz, c, size, life, alpha, grow){
    const i = this.next, q = this.p[i]; this.next = (i + 1) % this.n;
    this.pos.setXYZ(i, x, y, z); this.col.setXYZ(i, c.r, c.g, c.b);
    q.t = 0; q.life = life; q.v.set(vx, vy, vz); q.s = size; q.a = alpha; q.grow = grow == null ? 1.6 : grow;
  }
  update(dt){
    let any = false;
    for(let i = 0; i < this.n; i++){
      const q = this.p[i];
      if(q.t >= q.life){ if(this.size.array[i]){ this.size.array[i] = 0; any = true; } continue; }
      any = true; q.t += dt;
      const k = Math.min(1, q.t / q.life), a = this.pos.array, j = i * 3;
      a[j] += q.v.x * dt; a[j + 1] += q.v.y * dt; a[j + 2] += q.v.z * dt;
      this.size.array[i] = k >= 1 ? 0 : q.s * (0.6 + k * q.grow); this.col.array[i * 4 + 3] = q.a * (1 - k) * Math.min(1, k * 8);
    }
    this.points.visible = any;
    if(any){ this.pos.needsUpdate = this.col.needsUpdate = this.size.needsUpdate = true; }
  }
}
