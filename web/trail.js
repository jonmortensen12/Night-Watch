/* Night Watch: Wagon - the trail, drawn.

   The cowboy game's renderer, for both kinds of screen, built on the same
   pieces as the others (world.js's particles, beams and glows). A phone is
   a first-person camera at its player's seat on the wagon (a grid of
   twelve, three across and four deep), turned
   by the phone's sensors; the TV looks over the wagon from behind and
   above, so left on the TV is left in the room.

   The wagon never moves: the West goes past it. Each stage's land is a
   piece that joins up with itself (west.js), scrolled towards the back and
   sent round again at the wagon's speed, so a bandit's rock (which the
   simulation moves the same way) stays put on the ground.

   The land, the wagon, the guns, the birds and the people come from Blender
   (west.js, cowboys.js). Until they have loaded, and if they never do, the
   plain home-made ones here are drawn instead.

   Fed snapshots from wsim.js through the host; foes are drawn where the
   last snapshot put them plus their velocity times its age, eased.

   No blood: a bandit who is shot loses his hat in a puff of dust. */
import {powered, adaptDpr} from './power.js';
import * as THREE from 'three';
import {Particles, Beam, glowTex, canvasTex, hot} from './world.js';
import {ENEMIES, ENEMY_LIST, STATES, STAGES, SPEED, EYE, BED, WAGON, COLORS, GUN, GUNS, centre} from './wsim.js';
import * as West from './west.js';
import {makeCowboy, makeHorse, holdInHand, HORSES} from './cowboys.js';

/* Poses for the cowboys (cowboys.js): bone rotations set after the mixer.
   Both hands up on a rope - held in the hands, above the head, never
   anything else (HANDOFF.md, "Nothing hanging by the neck"). */
const ARMS_UP = {UpperArmL: [0, 2.9, 0], UpperArmR: [0, -2.9, 0], LowerArmL: [0, 0, 0], LowerArmR: [0, 0, 0]};
const AIM = pitch => ({UpperArmR: [1.45 - (pitch || 0), 0, 0], LowerArmR: [0, 0, 0]});
const SEAT = 0.55;       // a seated cowboy's seat, above his feet
const COWBOY_H = 1.75;

const HORSE_H = 1.7, HORSE_BACK = 1.15;
const _v1 = new THREE.Vector3(), _v2 = new THREE.Vector3(), _v3 = new THREE.Vector3(), _gunHome = new THREE.Vector3(0.17, -0.17, -0.34);
const _smoke = new THREE.Color(0.75, 0.72, 0.68), _white = new THREE.Color(1, 1, 1);
const ST = n => STATES[n] || 'ride';

/* ---------- materials and shapes ---------- */
function mat(color, rough, metal, extra){ return new THREE.MeshStandardMaterial(Object.assign({color, roughness: rough == null ? 0.85 : rough, metalness: metal || 0}, extra || {})); }
function pivot(parent, x, y, z){ const g = new THREE.Group(); g.position.set(x || 0, y || 0, z || 0); parent.add(g); return g; }
function part(parent, geo, m, x, y, z, rx, ry, rz){
  const o = new THREE.Mesh(geo, m);
  o.position.set(x || 0, y || 0, z || 0); o.rotation.set(rx || 0, ry || 0, rz || 0);
  parent.add(o); return o;
}
function tex(size, draw, rx, ry){
  const t = canvasTex(size, draw);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  if(rx) t.repeat.set(rx, ry || rx);
  t.anisotropy = 4;
  return t;
}
/* a lumpy rock: an icosahedron pushed about */
function rockGeo(r, seed, flat){
  const g = new THREE.IcosahedronGeometry(r, 1);
  const p = g.attributes.position;
  let s = seed || 1;
  const rnd = () => ((s = (s * 16807) % 2147483647) / 2147483647);
  const bumps = [];
  for(let i = 0; i < 6; i++) bumps.push([rnd() * 2 - 1, rnd() * 2 - 1, rnd() * 2 - 1, 0.15 + rnd() * 0.25]);
  for(let i = 0; i < p.count; i++){
    const v = new THREE.Vector3(p.getX(i), p.getY(i), p.getZ(i)).normalize();
    let k = 1;
    for(const b of bumps) k += b[3] * Math.max(0, v.x * b[0] + v.y * b[1] + v.z * b[2]) ** 3;
    p.setXYZ(i, v.x * r * k, Math.max(-0.2 * r, v.y * r * k * (flat || 0.75)), v.z * r * k);
  }
  g.computeVertexNormals();
  return g;
}

/* ---------- textures, drawn once ---------- */
function sandTex(base, speck){
  return tex(256, (g, s) => {
    g.fillStyle = base; g.fillRect(0, 0, s, s);
    for(let i = 0; i < 9000; i++){
      const v = Math.random();
      g.fillStyle = v < 0.5 ? `rgba(255,240,210,${Math.random() * 0.12})` : `rgba(${speck},${Math.random() * 0.16})`;
      g.fillRect(Math.random() * s, Math.random() * s, 1 + Math.random() * 2, 1 + Math.random() * 2);
    }
    for(let i = 0; i < 30; i++){
      g.fillStyle = `rgba(${speck},${0.05 + Math.random() * 0.08})`;
      g.beginPath(); g.ellipse(Math.random() * s, Math.random() * s, 10 + Math.random() * 30, 5 + Math.random() * 14, Math.random() * 3, 0, Math.PI * 2); g.fill();
    }
  });
}
function trailTex(){
  // the wagon road: two worn ruts in packed dirt
  return tex(256, (g, s) => {
    g.fillStyle = '#b08a5e'; g.fillRect(0, 0, s, s);
    for(let i = 0; i < 6000; i++){ g.fillStyle = `rgba(${Math.random() < 0.5 ? '80,55,30' : '230,200,160'},${Math.random() * 0.15})`; g.fillRect(Math.random() * s, Math.random() * s, 2, 2); }
    for(const x of [0.27, 0.73]){
      const gr = g.createLinearGradient(s * (x - 0.08), 0, s * (x + 0.08), 0);
      gr.addColorStop(0, 'rgba(70,45,25,0)'); gr.addColorStop(0.5, 'rgba(70,45,25,0.45)'); gr.addColorStop(1, 'rgba(70,45,25,0)');
      g.fillStyle = gr; g.fillRect(s * (x - 0.08), 0, s * 0.16, s);
    }
    const edge = g.createLinearGradient(0, 0, s, 0);
    edge.addColorStop(0, 'rgba(0,0,0,0.25)'); edge.addColorStop(0.12, 'rgba(0,0,0,0)'); edge.addColorStop(0.88, 'rgba(0,0,0,0)'); edge.addColorStop(1, 'rgba(0,0,0,0.25)');
    g.fillStyle = edge; g.fillRect(0, 0, s, s);
  });
}
function plankTex(){
  return tex(256, (g, s) => {
    for(let i = 0; i < 8; i++){
      const shade = 95 + Math.random() * 35;
      g.fillStyle = `rgb(${shade | 0},${shade * 0.68 | 0},${shade * 0.42 | 0})`;
      g.fillRect(0, i * 32, s, 32);
      g.fillStyle = 'rgba(25,14,6,0.85)'; g.fillRect(0, i * 32, s, 2);
      for(let k = 0; k < 14; k++){ g.fillStyle = 'rgba(40,22,10,0.25)'; g.fillRect(Math.random() * s, i * 32 + 4 + Math.random() * 24, 20 + Math.random() * 80, 1); }
      g.fillStyle = 'rgba(30,30,30,0.7)'; g.fillRect(6, i * 32 + 14, 3, 3); g.fillRect(s - 10, i * 32 + 14, 3, 3);
    }
  });
}
function canvasClothTex(){
  return tex(128, (g, s) => {
    g.fillStyle = '#e8dcc0'; g.fillRect(0, 0, s, s);
    for(let i = 0; i < s; i += 3){ g.fillStyle = 'rgba(120,100,70,0.08)'; g.fillRect(i, 0, 1, s); g.fillRect(0, i, s, 1); }
    for(let i = 0; i < 12; i++){ g.fillStyle = 'rgba(140,110,70,0.12)'; g.beginPath(); g.arc(Math.random() * s, Math.random() * s, 4 + Math.random() * 12, 0, 7); g.fill(); }
  });
}
function stripeTex(){
  // the balloon: red and gold gores, patched
  return tex(256, (g, s) => {
    for(let i = 0; i < 8; i++){ g.fillStyle = i % 2 ? '#d9a33a' : '#b8282a'; g.fillRect(i * s / 8, 0, s / 8, s); }
    for(let i = 0; i < 7; i++){
      const x = Math.random() * s, y = s * 0.2 + Math.random() * s * 0.5;
      g.fillStyle = ['#5a4a7a', '#4a6a3a', '#8a6a4a'][i % 3]; g.fillRect(x, y, 22, 18);
      g.strokeStyle = '#222'; g.setLineDash([3, 3]); g.strokeRect(x, y, 22, 18); g.setLineDash([]);
    }
  });
}
/* ---------- the people of the West ---------- */
const SKIN = [0xc8946a, 0xa87250, 0xd8a880, 0x8a5a3a];
function buildHat(color, wide){
  const g = new THREE.Group();
  const m = mat(color, 0.9);
  part(g, new THREE.CylinderGeometry(wide ? 0.27 : 0.22, wide ? 0.27 : 0.22, 0.02, 20), m, 0, 0, 0);
  const crown = part(g, new THREE.CylinderGeometry(0.11, 0.13, 0.15, 14), m, 0, 0.08, 0);
  crown.scale.z = 0.85;
  part(g, new THREE.CylinderGeometry(0.135, 0.135, 0.03, 14), mat(0x2a1a10), 0, 0.02, 0);
  return g;
}
/* a gun for somebody else's hand: 0 the revolver, 1 the sawed-off */
function buildGun(w, scale){
  const real = West.thing(w === 1 ? 'shotlite' : 'gunlite');
  if(!real) return buildRevolver(scale);
  real.scale.setScalar(scale || 1);
  return real;
}
/* the gun in this player's own hand, with the hand and their own sleeve */
function myGun(w, color){
  const g = West.thing(w === 1 ? 'shotgun' : 'revolver');
  if(!g) return null;
  const hand = West.thing('glove'), sleeve = West.thing('sleeve', {cloth: new THREE.Color(COLORS[color] || '#8a6a40').multiplyScalar(0.8)});
  g.add(hand, sleeve);
  g.traverse(o => { if(o.isMesh) o.renderOrder = -3; });
  const P = g.userData.part;
  g.userData.muzzle = w === 1 ? new THREE.Vector3(0, 0.056, -0.36) : new THREE.Vector3(0, 0.060, -0.23);
  g.userData.cyl = P.cyl || null; g.userData.hammer = P.hammer || null; g.userData.barrels = P.barrels || null;
  g.userData.sleeve = sleeve;
  return g;
}
function buildRevolver(scale){
  const g = new THREE.Group();
  const steel = mat(0x4a4e56, 0.45, 0.6), dark = mat(0x22242a, 0.6, 0.4), grip = mat(0x6a3a1a, 0.55);
  part(g, new THREE.CylinderGeometry(0.011, 0.011, 0.19, 10), steel, 0, 0.012, -0.12, Math.PI / 2);
  part(g, new THREE.BoxGeometry(0.018, 0.012, 0.19), steel, 0, 0.026, -0.12);
  const cyl = part(g, new THREE.CylinderGeometry(0.03, 0.03, 0.055, 6), steel, 0, 0.008, -0.005, Math.PI / 2);
  part(g, new THREE.BoxGeometry(0.03, 0.05, 0.09), dark, 0, 0.0, 0.035);
  part(g, new THREE.BoxGeometry(0.028, 0.1, 0.045), grip, 0, -0.06, 0.07, -0.35);
  part(g, new THREE.TorusGeometry(0.02, 0.004, 6, 12, Math.PI), dark, 0, -0.03, 0.02, 0, Math.PI / 2);
  part(g, new THREE.BoxGeometry(0.01, 0.025, 0.012), dark, 0, 0.04, 0.07, -0.5);
  g.userData.muzzle = new THREE.Vector3(0, 0.012, -0.22);
  g.userData.cyl = cyl;
  if(scale) g.scale.setScalar(scale);
  return g;
}
/* an outlaw: duster coat, bandana, hat. Pivot at his feet. */
function buildOutlaw(opts){
  const g = new THREE.Group();
  const coat = mat(opts.coat || 0x5a4430), shirt = mat(opts.shirt || 0x8a2a20), pants = mat(0x3a3028);
  const skin = mat(SKIN[(opts.seed || 0) % SKIN.length], 0.7), band = mat(opts.band || 0xb02020);
  const U = g.userData = {flash: [coat, shirt, pants, band], limbs: {}};
  const legs = [];
  for(const s of [-1, 1]){ const leg = pivot(g, s * 0.1, 0.85, 0); part(leg, new THREE.CylinderGeometry(0.07, 0.06, 0.85, 8), pants, 0, -0.42, 0); part(leg, new THREE.BoxGeometry(0.11, 0.1, 0.22), mat(0x2a1a10), 0, -0.82, -0.04); legs.push(leg); }
  part(g, new THREE.CylinderGeometry(0.2, 0.27, 0.75, 10), coat, 0, 1.18, 0);        // the duster
  part(g, new THREE.CylinderGeometry(0.16, 0.19, 0.5, 10), shirt, 0, 1.3, -0.04);
  const head = pivot(g, 0, 1.68, 0);
  part(head, new THREE.SphereGeometry(0.14, 14, 10), skin, 0, 0, 0);
  part(head, new THREE.ConeGeometry(0.15, 0.16, 12, 1, true), band, 0, -0.06, -0.02, Math.PI);   // bandana over the face
  part(head, new THREE.BoxGeometry(0.16, 0.03, 0.04), mat(0x101010), 0, 0.03, -0.12);            // eyes in shadow
  const hat = buildHat(opts.hat || 0x2a2018, true);
  hat.position.y = 0.11; head.add(hat);
  U.hat = hat; U.head = head;
  const arms = [];
  for(const s of [-1, 1]){
    const arm = pivot(g, s * 0.25, 1.45, 0);
    part(arm, new THREE.CylinderGeometry(0.06, 0.055, 0.55, 8), coat, 0, -0.27, 0);
    part(arm, new THREE.SphereGeometry(0.05, 8, 6), skin, 0, -0.56, 0);
    arms.push(arm);
  }
  U.limbs = {legs, arms};
  if(opts.gun !== false){
    const gun = buildRevolver(2.2);
    gun.position.set(0, -0.55, -0.06); gun.rotation.x = Math.PI / 2;
    arms[1].add(gun); U.gun = gun;
  }
  if(opts.dynamite){
    const stick = new THREE.Group();
    part(stick, new THREE.CylinderGeometry(0.035, 0.035, 0.24, 8), mat(0xc02018, 0.6), 0, 0, 0);
    stick.position.set(0, -0.62, 0); arms[1].add(stick);
    U.stick = stick;
  }
  return g;
}
function buildHorse(color){
  const g = new THREE.Group();
  const hide = mat(color || 0x6a4026, 0.75), dark = mat(0x1a1410), mane = mat(0x2a1a10);
  const U = g.userData = {flash: [hide], legs: []};
  const body = part(g, new THREE.CapsuleGeometry(0.33, 1.15, 4, 12), hide, 0, 1.35, 0, Math.PI / 2);
  const neck = pivot(g, 0, 1.55, -0.65);
  part(neck, new THREE.CylinderGeometry(0.16, 0.24, 0.8, 10), hide, 0, 0.3, -0.18, -0.6);
  const head = part(neck, new THREE.BoxGeometry(0.2, 0.22, 0.55), hide, 0, 0.62, -0.52, 0.35);
  part(neck, new THREE.BoxGeometry(0.06, 0.4, 0.5), mane, 0, 0.42, -0.08, -0.6);
  part(head, new THREE.ConeGeometry(0.05, 0.12, 6), hide, 0.07, 0.15, 0.15);
  part(head, new THREE.ConeGeometry(0.05, 0.12, 6), hide, -0.07, 0.15, 0.15);
  U.neck = neck;
  for(const [x, z] of [[-0.2, -0.6], [0.2, -0.6], [-0.2, 0.6], [0.2, 0.6]]){
    const leg = pivot(g, x, 1.15, z);
    part(leg, new THREE.CylinderGeometry(0.07, 0.05, 1.1, 8), hide, 0, -0.55, 0);
    part(leg, new THREE.CylinderGeometry(0.06, 0.07, 0.1, 8), dark, 0, -1.1, 0);
    U.legs.push(leg);
  }
  const tail = pivot(g, 0, 1.5, 0.85);
  part(tail, new THREE.CylinderGeometry(0.04, 0.09, 0.7, 6), mane, 0, -0.3, 0.12, 0.4);
  U.tail = tail;
  return g;
}
/* gallop: legs in pairs, the body bobbing */
function gallop(h, t, k){
  const U = h.userData;
  U.legs.forEach((l, i) => { l.rotation.x = Math.sin(t * 11 + (i < 2 ? 0 : 1.9) + (i % 2) * 0.5) * 0.65 * k; });
  if(U.neck) U.neck.rotation.x = Math.sin(t * 11) * 0.12 * k;
  if(U.tail) U.tail.rotation.x = 0.3 + Math.sin(t * 11 + 1) * 0.2 * k;
}

function buildFoe(type, T){
  const g = new THREE.Group();
  let U = g.userData = {flash: [], type};
  const glow = (color, size, parent, x, y, z) => {
    const sp = new THREE.Sprite(new THREE.SpriteMaterial({map: T.glow, color: hot(color, 1.8), blending: THREE.AdditiveBlending, depthWrite: false, transparent: true}));
    sp.scale.set(size, size, 1); sp.position.set(x, y, z); (parent || g).add(sp); return sp;
  };
  if(type === 'bandit' || type === 'thrower'){
    // his rock, and him behind it: he rises to shoot, ducks to hide
    let rock;
    const rm = West.thing('cover' + Math.floor(Math.random() * 4), {rock: T.rockLit});
    if(rm){ rock = rm; rock.position.y = -0.06; g.add(rock); }
    else { rock = part(g, rockGeo(1.1, 7 + Math.floor(Math.random() * 50), 0.85), T.rockMat, 0, 0.35, 0); rock.scale.set(1.25, 1, 0.9); }
    const man = buildOutlaw({coat: type === 'thrower' ? 0x3a3a48 : 0x5a4430, shirt: type === 'thrower' ? 0x405a80 : 0x8a2a20,
      dynamite: type === 'thrower', gun: type !== 'thrower', seed: Math.floor(Math.random() * 9)});
    const lift = pivot(g, 0, 0, 0.55);
    lift.add(man);
    U = Object.assign(g.userData, {flash: man.userData.flash, man, lift, rock, hat: man.userData.hat, arms: man.userData.limbs.arms});
    U.glint = glow(0xffe0a0, 0.6, man.userData.limbs.arms[1], 0, -0.9, -0.2);
    U.glint.visible = false;
    if(type === 'thrower'){ U.fuse = glow(0xffa030, 0.35, man.userData.stick, 0, 0.16, 0); }
  } else if(type === 'rider' || type === 'cart'){
    let mount;
    if(type === 'rider'){
      mount = makeHorse(HORSES[Math.floor(Math.random() * HORSES.length)], HORSE_H, true, [0x9a2a20, 0x2a4a7a, 0xb08030, 0x3a5a3a][Math.floor(Math.random() * 4)]) || buildHorse([0x6a4026, 0x2a1e18, 0x9a7050, 0xd8d0c0][Math.floor(Math.random() * 4)]);
      g.add(mount);
    } else if((mount = West.thing('cart', {rock: T.cartRock || (T.cartRock = West.ready() && West.mat('rock'))}))){
      mount.userData.flash = []; mount.userData.wheels = [-0.5, 0.5].map((z, i) => {
        const w = i ? mount.userData.part.wheels.clone(true) : mount.userData.part.wheels; w.position.z = z; mount.add(w); w.userData.spinX = true; return w; });
      g.add(mount);
    } else {
      mount = new THREE.Group();
      const iron = mat(0x4a4a4e, 0.5, 0.6), rust = mat(0x6a3a22, 0.8, 0.3);
      part(mount, new THREE.BoxGeometry(1.1, 0.7, 1.5), rust, 0, 0.75, 0);
      part(mount, new THREE.BoxGeometry(1.2, 0.08, 1.6), iron, 0, 1.12, 0);
      const wheels = [];
      for(const [x, z] of [[-0.5, -0.5], [0.5, -0.5], [-0.5, 0.5], [0.5, 0.5]]) wheels.push(part(mount, new THREE.CylinderGeometry(0.22, 0.22, 0.08, 12), iron, x, 0.25, z, 0, 0, Math.PI / 2));
      mount.userData = {flash: [rust], wheels};
      g.add(mount);
    }
    const man = buildOutlaw({seed: Math.floor(Math.random() * 9), coat: type === 'cart' ? 0x4a3a2a : 0x5a4430});
    const real = !!mount.userData.mixer;
    man.position.set(0, type === 'rider' ? (real ? HORSE_BACK - 0.85 : 0.75) : 0.25, type === 'rider' ? (real ? 0.1 : 0.05) : 0.1);
    if(type === 'rider') man.userData.limbs.legs.forEach((l, i) => { l.rotation.z = (i ? 1 : -1) * 0.5; l.rotation.x = -0.4; });
    g.add(man);
    U = Object.assign(g.userData, {flash: man.userData.flash.concat(mount.userData.flash), man, mount, hat: man.userData.hat, arms: man.userData.limbs.arms});
    U.glint = glow(0xffe0a0, 0.6, man.userData.limbs.arms[1], 0, -0.9, -0.2);
    U.glint.visible = false;
  } else if(type === 'dynamite' && West.ready()){
    const d = West.thing('dynamite', {paint: 0xffffff}); g.add(d);
    U.fuse = glow(0xffa030, 0.55, g, 0, 0.28, 0);
    U.flash = Object.values(d.userData.dyed);
  } else if((type === 'vulture' || type === 'bat') && West.ready()){
    const b = West.thing(type, {paint: 0xffffff}); g.add(b);
    if(type === 'bat') b.scale.setScalar(1.25);
    U.wings = [b.userData.part.wingL, b.userData.part.wingR]; U.flash = Object.values(b.userData.dyed);
  } else if(type === 'dynamite'){
    const red = mat(0xd02818, 0.5);
    for(const [x, z] of [[-0.05, 0], [0.05, 0], [0, 0.07]]) part(g, new THREE.CylinderGeometry(0.045, 0.045, 0.36, 10), red, x, 0, z);
    part(g, new THREE.TorusGeometry(0.08, 0.012, 6, 16), mat(0x8a7a5a), 0, 0, 0.02, Math.PI / 2);
    U.fuse = glow(0xffa030, 0.55, g, 0, 0.24, 0);
    U.flash = [red];
  } else if(type === 'vulture'){
    const body = mat(0x2a2224, 0.9), head = mat(0xc87a72, 0.7), ruff = mat(0xd8d0c0, 0.9);
    part(g, new THREE.CapsuleGeometry(0.2, 0.45, 4, 10), body, 0, 0, 0, Math.PI / 2);
    part(g, new THREE.SphereGeometry(0.13, 10, 8), ruff, 0, 0.05, -0.34);
    const hd = part(g, new THREE.SphereGeometry(0.09, 10, 8), head, 0, 0.12, -0.46);
    part(hd, new THREE.ConeGeometry(0.035, 0.12, 6), mat(0xe0d0a0), 0, -0.02, -0.1, -Math.PI / 2);
    const wings = [];
    for(const s of [-1, 1]){
      const w = pivot(g, s * 0.15, 0.06, -0.05);
      const wm = part(w, new THREE.BoxGeometry(1.0, 0.04, 0.42), body, s * 0.5, 0, 0);
      part(w, new THREE.BoxGeometry(0.4, 0.03, 0.3), body, s * 1.15, 0, 0.05, 0, s * 0.3, 0);
      wings.push(w);
    }
    part(g, new THREE.BoxGeometry(0.3, 0.03, 0.35), body, 0, 0, 0.42);
    U.wings = wings; U.flash = [body, head];
  } else if(type === 'bat'){
    const body = mat(0x1a1418, 0.9);
    part(g, new THREE.SphereGeometry(0.1, 8, 6), body, 0, 0, 0);
    const wings = [];
    for(const s of [-1, 1]){
      const w = pivot(g, s * 0.06, 0, 0);
      const sh = new THREE.Shape();
      sh.moveTo(0, 0); sh.lineTo(s * 0.35, 0.12); sh.lineTo(s * 0.3, -0.02); sh.lineTo(s * 0.22, 0.02); sh.lineTo(s * 0.15, -0.05); sh.lineTo(0, -0.04);
      part(w, new THREE.ShapeGeometry(sh), new THREE.MeshStandardMaterial({color: 0x2a1e24, side: THREE.DoubleSide, roughness: 0.9}), 0, 0, 0, -Math.PI / 2);
      wings.push(w);
    }
    for(const s of [-1, 1]) glow(0xff4030, 0.08, g, s * 0.035, 0.03, -0.09);
    U.wings = wings; U.flash = [body];
  } else if(type === 'swinger'){
    // a rope bandit: on a rock pillar, rope in both hands, then a swing for the wagon
    const man = buildOutlaw({seed: Math.floor(Math.random() * 9), coat: 0x6a5040, gun: true});
    g.add(man);
    U = Object.assign(g.userData, {flash: man.userData.flash, man, hat: man.userData.hat, arms: man.userData.limbs.arms, legs: man.userData.limbs.legs});
  } else if(type === 'balloon' && West.ready()){
    const b = West.thing('balloon', {cloth: 0xffffff}); g.add(b);
    const baron = new THREE.Group(); baron.position.set(0, -1.98, 0); g.add(baron);
    const who = makeCowboy({model: 'Baron', height: 1.75, seed: 7});
    if(who){ who.userData.pose('Idle'); baron.add(who); U.cbBaron = who; }
    U.flame = glow(0xffa040, 1.6, g, 0, -0.1, 0);
    U.envelope = b.userData.part.envelope; U.flash = Object.values(b.userData.dyed); U.baron = baron;
  } else if(type === 'balloon'){
    const env = new THREE.SphereGeometry(4.2, 28, 20);
    const p = env.attributes.position;
    for(let i = 0; i < p.count; i++){ const y = p.getY(i); if(y < 0) p.setXYZ(i, p.getX(i) * (1 + y / 4.2 * 0.55), y * 1.2, p.getZ(i) * (1 + y / 4.2 * 0.55)); }
    env.computeVertexNormals();
    const cloth = mat(0xffffff, 0.8, 0, {map: T.stripes});
    const envelope = part(g, env, cloth, 0, 3.6, 0);
    const basket = part(g, new THREE.BoxGeometry(1.6, 1.0, 1.6), mat(0x8a6a3a, 0.9, 0, {map: T.wicker}), 0, -1.6, 0);
    const rope = mat(0x6a5a40);
    for(const [x, z] of [[-0.75, -0.75], [0.75, -0.75], [-0.75, 0.75], [0.75, 0.75]]){
      const l = part(g, new THREE.CylinderGeometry(0.02, 0.02, 3.0, 4), rope, x * 1.2, 0, z * 1.2);
      l.rotation.set(z * 0.18, 0, -x * 0.18);
    }
    for(let i = 0; i < 6; i++){ const a = i / 6 * Math.PI * 2; part(g, new THREE.SphereGeometry(0.17, 8, 6), mat(0xb8a070), Math.sin(a) * 0.85, -1.7, Math.cos(a) * 0.85); }
    // the Baron: top hat, big moustache
    const baron = new THREE.Group();
    part(baron, new THREE.CylinderGeometry(0.28, 0.32, 0.6, 12), mat(0x2a1a3a), 0, 0, 0);
    const hd = part(baron, new THREE.SphereGeometry(0.2, 14, 10), mat(0xd8a880, 0.7), 0, 0.48, 0);
    part(hd, new THREE.TorusGeometry(0.1, 0.035, 6, 12, Math.PI), mat(0x1a1010), 0, -0.05, -0.17, 0, 0, Math.PI);
    part(hd, new THREE.CylinderGeometry(0.17, 0.17, 0.36, 14), mat(0x111111), 0, 0.3, 0);
    part(hd, new THREE.CylinderGeometry(0.3, 0.3, 0.025, 16), mat(0x111111), 0, 0.13, 0);
    part(hd, new THREE.CylinderGeometry(0.175, 0.175, 0.06, 14), mat(0xb02020), 0, 0.17, 0);
    baron.position.set(0, -0.9, 0);
    g.add(baron);
    U.flame = glow(0xffa040, 1.6, g, 0, -0.5, 0);
    U.envelope = envelope; U.flash = [cloth]; U.baron = baron;
  } else if(type === 'crate'){
    const c = West.thing('crate');
    if(c) g.add(c); else part(g, new THREE.BoxGeometry(0.8, 0.8, 0.8), mat(0x9a6a3a, 0.8), 0, 0.4, 0);
    U.beacon = glow(0x60ff80, 1.2, g, 0, 1.3, 0);
    U.flash = [];
  } else if(type === 'tumble' && West.ready()){
    const b = West.thing('tumble'), roll = pivot(g, 0, 0.55, 0); b.position.y = -0.55; roll.add(b); U.roll = roll; U.flash = [];
  } else if(type === 'tumble'){
    const twig = new THREE.MeshStandardMaterial({color: 0x9a7a4a, roughness: 1, wireframe: true});
    part(g, new THREE.IcosahedronGeometry(0.55, 1), twig, 0, 0.55, 0);
    part(g, new THREE.IcosahedronGeometry(0.42, 1), twig, 0, 0.55, 0, 0.5, 0.3, 0);
    U.flash = [];
  }
  return g;
}

/* a name on a dark plate: one that only glowed could not be read against a bright desert */
function nameTag(text, color, h){
  const c = document.createElement('canvas'), g = c.getContext('2d'), font = '700 52px system-ui, sans-serif';
  g.font = font;
  const w = c.width = Math.ceil(g.measureText(text).width) + 48; c.height = 80;
  g.fillStyle = 'rgba(28,16,8,0.78)'; g.beginPath(); g.roundRect(2, 2, w - 4, 76, 20); g.fill();
  g.font = font; g.textBaseline = 'middle'; g.textAlign = 'center'; g.fillStyle = color; g.fillText(text, w / 2, 43);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
  const sp = new THREE.Sprite(new THREE.SpriteMaterial({map: t, transparent: true, depthWrite: false, toneMapped: false, fog: false}));
  sp.scale.set(h * w / 80, h, 1); sp.renderOrder = 3;
  return sp;
}
/* a friend on the bench: hat, coat in their colour */
function buildPartner(color, name, ghost){
  const g = new THREE.Group();
  const c = new THREE.Color(COLORS[color] || '#fff');
  const coat = new THREE.MeshStandardMaterial({color: c.clone().multiplyScalar(0.75), roughness: 0.7, emissive: c, emissiveIntensity: 0.1});
  part(g, new THREE.CylinderGeometry(0.2, 0.24, 0.62, 10), coat, 0, 0.36, 0);
  // what they sit on: a sack of flour on the wagon bed
  const real = West.thing('sack');
  const sack = g.userData.sack = real || part(g, new THREE.CylinderGeometry(0.24, 0.27, 0.44, 10), mat(0xb8a078, 1), 0, -0.25, 0.05);
  if(real){ sack.position.set(0, -0.47, 0.05); sack.scale.setScalar(1.05); g.add(sack); } else sack.scale.z = 0.8;
  for(const s of [-1, 1]) part(g, new THREE.CylinderGeometry(0.07, 0.07, 0.5, 8), mat(0x3a4a6a), s * 0.1, 0.05, -0.25, Math.PI / 2);
  const head = part(g, new THREE.SphereGeometry(0.14, 14, 10), mat(0xd8b090, 0.7), 0, 0.78, 0);
  const hat = buildHat(c.clone().multiplyScalar(0.55).getHex(), true);
  hat.position.y = 0.1; head.add(hat);
  const arm = pivot(g, 0.2, 0.6, 0);
  const gun = buildRevolver(1.2); gun.position.set(0, 0, -0.32); arm.add(gun);
  part(arm, new THREE.CylinderGeometry(0.06, 0.06, 0.32, 8), coat, 0, 0, -0.16, Math.PI / 2);
  g.userData.arm = arm;
  const tag = nameTag(name, COLORS[color], ghost ? 0.15 : 0.34);
  tag.position.y = ghost ? 1.36 : 1.62; g.add(tag);
  g.userData.tag = tag; g.userData.color = color;
  // on a phone, the person beside you is right beside you: see through them
  if(ghost) g.traverse(o => { if(o.isMesh && !real){ o.material = o.material.clone(); o.material.transparent = true; o.material.opacity = 0.35; o.material.depthWrite = false; } });
  return g;
}

/* ================================================================ */
export class Trail {
  constructor(canvas, opts){
    this.opts = opts;
    this.tv = opts.mode === 'tv';
    this.low = !!opts.low;
    this.canvas = canvas;
    this.myColor = -1;
    this.onEvent = null;
    this.foes = new Map();
    this.partners = new Map();
    this.time = 0; this.last = performance.now(); this.dist = 0;
    this.players = [];
    this.recoil = 0; this.spin = 0; this.hp = 100; this.hurtT = 0;
    this.frameTimes = [];
    this.pillars = [];
    this.set = null; this.stage = -1; this.lap = 0; this.fade = 0; this.phase = 'lobby';

    const r = this.renderer = new THREE.WebGLRenderer({canvas, antialias: true, powerPreference: 'high-performance'});
    r.toneMapping = THREE.ACESFilmicToneMapping;
    r.toneMappingExposure = 1.2;
    r.outputColorSpace = THREE.SRGBColorSpace;
    this.maxDpr = Math.min(window.devicePixelRatio || 1, this.low ? 1.25 : 2);
    this.dpr = this.maxDpr;
    r.setPixelRatio(this.dpr);

    const scene = this.scene = new THREE.Scene();
    scene.fog = new THREE.FogExp2(0xe9cf9e, 0.0065);
    this.baseFov = this.tv ? 50 : 70;
    this.cam = new THREE.PerspectiveCamera(this.baseFov, 1, 0.05, 1200);
    this.cam.rotation.order = 'YXZ';
    scene.add(this.cam);
    this.T = {glow: glowTex(), stripes: stripeTex(),
      wicker: tex(64, (g, s) => { g.fillStyle = '#9a7a4a'; g.fillRect(0, 0, s, s); for(let i = 0; i < s; i += 6){ g.fillStyle = 'rgba(60,40,20,0.5)'; g.fillRect(0, i, s, 2); g.fillRect(i, 0, 1, s); } })};
    this.T.rockMat = mat(0xa85a38, 0.95);

    this.sun = new THREE.DirectionalLight(0xfff0d0, 2.2);
    this.sun.position.set(30, 50, -40);
    scene.add(this.sun);
    this.hemi = new THREE.HemisphereLight(0xbfd8ff, 0x8a6a4a, 1.0);
    scene.add(this.hemi);

    this.sky = new West.Sky(scene);
    this.buildGround();
    this.buildWagon();
    this.blobs = new West.Blobs(scene, 40);
    this.dust = new West.Dust(scene, this.low ? 90 : 150);

    this.parts = new Particles(this.low ? 2000 : 4000);
    scene.add(this.parts.points);
    this.beams = [];
    for(let i = 0; i < 30; i++) this.beams.push(new Beam(scene));
    // hats knocked off, tumbling away
    this.hats = [];
    // the one lamp: an explosion, or the nearest lantern (west.js says why only one)
    this.glow = new THREE.PointLight(0xff9a40, 0, 26, 1.5);
    scene.add(this.glow);
    this.blast = {p: new THREE.Vector3(), k: 0};
    // the shine round the mine's lanterns
    this.shine = [0, 1, 2, 3, 4].map(() => {
      const sp = new THREE.Sprite(new THREE.SpriteMaterial({map: this.T.glow, color: hot(0xffa850, 1.1), blending: THREE.AdditiveBlending, depthWrite: false, transparent: true}));
      sp.scale.set(2.2, 2.2, 1); sp.visible = false; scene.add(sp); return sp;
    });

    if(!this.tv){
      // the revolver in this player's hand
      this.gun = buildRevolver(1);
      this.gun.position.set(0.17, -0.17, -0.34);
      this.cam.add(this.gun);
      this.muzzleFlash = new THREE.Sprite(new THREE.SpriteMaterial({map: this.T.glow, color: hot(0xffc060, 3), blending: THREE.AdditiveBlending, depthWrite: false, transparent: true}));
      this.muzzleFlash.visible = false;
      this.cam.add(this.muzzleFlash);
    }

    // no bloom: glows are drawn as glows, and the edges are smoothed by the
    // screen's own anti-aliasing, which a phone does nearly for nothing
    this.composer = null;
    this.resize();
    this._resize = () => this.resize();
    addEventListener('resize', this._resize);
    powered(this);
    this.setStage(0, 0, true);
    West.load().then(() => this.useWest()).catch(() => {});
    if(this.tv){ this.cam.position.set(0, 7.5, 12); this.cam.lookAt(0, 1.5, -10); }
  }

  dispose(){
    this.dead = true;
    removeEventListener('resize', this._resize);
    this.renderer.dispose();
    try { this.renderer.forceContextLoss(); } catch(e){}
  }
  resize(){
    const w = this.canvas.clientWidth || innerWidth, h = this.canvas.clientHeight || innerHeight;
    this.renderer.setPixelRatio(this.dpr);
    this.renderer.setSize(w, h, false);
    if(this.composer){ this.composer.setPixelRatio(this.dpr); this.composer.setSize(w, h); }
    this.cam.aspect = w / h;
    if(!this.tv) this.baseFov = w < h ? 72 : 56;
    this.cam.fov = this.baseFov;
    this.cam.updateProjectionMatrix();
    const px = h * this.dpr / (2 * Math.tan(this.cam.fov * Math.PI / 360));
    if(this.parts.mat) this.parts.mat.uniforms.uScale.value = px;
    this.dust.u.uScale.value = px;
    West.setTorch(this.key === 'mine' && !this.tv ? 1.6 : 0, w * this.dpr, h * this.dpr);
    this.w = w; this.h = h;
  }

  /* ---------- the land ---------- */
  buildGround(){
    this.groundTex = sandTex('#ffffff', '120,80,40');
    this.groundTex.repeat.set(90, 90);
    this.groundMat = new THREE.MeshBasicMaterial({color: 0xd4ad74, map: this.groundTex});
    const ground = this.ground = new THREE.Mesh(new THREE.PlaneGeometry(1200, 1200), this.groundMat);
    ground.rotation.x = -Math.PI / 2; ground.position.y = -0.9;
    this.scene.add(ground);
    // the trail: a strip of road under the wagon
    this.trailTex = trailTex(); this.trailTex.repeat.set(1, 60);
    const road = this.road = new THREE.Mesh(new THREE.PlaneGeometry(4.2, 600), mat(0xffffff, 1, 0, {map: this.trailTex, transparent: true, opacity: 0.95}));
    road.rotation.x = -Math.PI / 2; road.position.set(0, 0.01, -200);
    this.scene.add(road);
  }

  buildWagon(){
    const g = this.wagon = new THREE.Group();
    const woodTex = plankTex(); woodTex.repeat.set(2, 2);
    const wood = mat(0xffffff, 0.85, 0, {map: woodTex}), dark = mat(0x4a3018, 0.9), iron = mat(0x3a3a3e, 0.5, 0.6);
    const L = WAGON.back - WAGON.front, hw = WAGON.hw;
    part(g, new THREE.BoxGeometry(hw * 2, 0.15, L), wood, 0, BED - 0.08, (WAGON.back + WAGON.front) / 2);
    for(const s of [-1, 1]) part(g, new THREE.BoxGeometry(0.08, 0.4, L), wood, s * hw, BED + 0.2, (WAGON.back + WAGON.front) / 2);
    part(g, new THREE.BoxGeometry(hw * 2, 0.4, 0.08), wood, 0, BED + 0.2, WAGON.back);
    part(g, new THREE.BoxGeometry(hw * 2, 0.45, 0.08), wood, 0, BED + 0.22, WAGON.front);
    // wheels
    this.wheels = [];
    const wheel = (x, z, r) => {
      const w = pivot(g, x, r, z);
      part(w, new THREE.TorusGeometry(r, 0.06, 6, 20), dark, 0, 0, 0, 0, Math.PI / 2, 0);
      part(w, new THREE.CylinderGeometry(0.12, 0.12, 0.2, 8), iron, 0, 0, 0, 0, 0, Math.PI / 2);
      for(let i = 0; i < 6; i++) part(w, new THREE.BoxGeometry(0.04, r * 2, 0.05), dark, 0, 0, 0, i * Math.PI / 6, 0, 0);
      w.userData.r = r;
      this.wheels.push(w);
    };
    for(const s of [-1, 1]){ wheel(s * (hw + 0.08), -1.6, 0.6); wheel(s * (hw + 0.08), 2.3, 0.8); }
    // cargo: crates, barrels and the gold
    const crateMat = mat(0x9a6a3a, 0.85), barrel = mat(0x7a4a28, 0.8), hoop = mat(0x3a3a3a, 0.5, 0.5);
    // behind the back row: what the gang is after
    const cargo = this.cargo = new THREE.Group();
    g.add(cargo);
    part(cargo, new THREE.BoxGeometry(0.8, 0.7, 0.7), crateMat, -0.75, BED + 0.35, 2.95);
    part(cargo, new THREE.BoxGeometry(0.7, 0.55, 0.6), crateMat, -0.7, BED + 0.97, 2.95, 0, 0.2, 0);
    for(const [x, z] of [[0.75, 2.95], [0.75, 2.35]]){
      part(cargo, new THREE.CylinderGeometry(0.3, 0.3, 0.8, 12), barrel, x, BED + 0.4, z);
      part(cargo, new THREE.TorusGeometry(0.3, 0.02, 4, 16), hoop, x, BED + 0.2, z, Math.PI / 2);
      part(cargo, new THREE.TorusGeometry(0.3, 0.02, 4, 16), hoop, x, BED + 0.6, z, Math.PI / 2);
    }
    const box = pivot(g, 0, BED + 0.25, 2.9);
    part(box, new THREE.BoxGeometry(0.7, 0.4, 0.45), mat(0x2a3a5a, 0.6, 0.3), 0, 0, 0);
    part(box, new THREE.BoxGeometry(0.72, 0.06, 0.47), mat(0xd8b040, 0.3, 0.8), 0, 0.12, 0);
    const gold = part(box, new THREE.BoxGeometry(0.12, 0.12, 0.05), new THREE.MeshBasicMaterial({color: hot(0xffc040, 1.2)}), 0, 0, -0.24);
    this.goldBox = box;
    // no driver: the reins are tied off to the front board
    // the team: four horses
    this.team = [];
    for(const [x, z] of [[-0.8, -5.2], [0.8, -5.2], [-0.8, -7.9], [0.8, -7.9]]){
      const h = buildHorse([0x7a4a2a, 0x5a3420, 0x8a5a3a, 0x3a2418][this.team.length]);
      h.position.set(x, 0, z);
      h.userData.ph = Math.random();
      g.add(h); this.team.push(h);
    }
    part(g, new THREE.BoxGeometry(0.12, 0.12, 6), dark, 0, 1.0, -5.4);     // the tongue
    // reins
    const rein = mat(0x3a2a1a);
    for(const s of [-1, 1]) part(g, new THREE.CylinderGeometry(0.012, 0.012, 3.6, 4), rein, s * 0.4, 1.5, -4.2, Math.PI / 2 - 0.08);
    this.scene.add(g);
  }

  /* ---------- what Blender made, once it has loaded ---------- */
  useWest(){
    if(this.dead) return;
    this.sky.u.tCloud.value = West.tex('clouds');
    this.T.rockLit = West.mat('rock'); this.T.rockLit.color.set(West.SETS[this.key].rock).multiplyScalar(5);
    // the wagon, its wheels and the team
    const old = this.wagon, g = this.wagon = new THREE.Group();
    this.scene.remove(old);
    const body = West.thing('wagon');
    body.traverse(o => { if(o.isMesh) o.renderOrder = -2; });
    g.add(body);
    this.wheels = [];
    for(const s of [-1, 1]) for(const [z, r] of [[-1.6, 0.6], [2.3, 0.8]]){
      const w = West.thing('wheel');
      w.position.set(s * (WAGON.hw + 0.17), r, z); w.scale.set(s * 0.8, r, r); w.userData.r = r;
      g.add(w); this.wheels.push(w);
    }
    this.team = [[-0.8, -5.2], [0.8, -5.2], [-0.8, -7.9], [0.8, -7.9]].map(([x, z], i) => {
      const h = makeHorse(['bay', 'chestnut', 'black', 'palomino'][i], HORSE_H, false);
      h.position.set(x, 0, z); g.add(h);
      return h;
    });
    const rein = mat(0x2e1c12);
    for(const s of [-1, 1]) for(const [x, z] of [[0.62, -6.35], [0.62, -9.05]]){
      // from the front board to each horse's bridle
      const a = new THREE.Vector3(s * 0.25, BED + 0.55, WAGON.front), b = new THREE.Vector3(s * x, 1.42, z), d = b.clone().sub(a);
      const l = part(g, new THREE.CylinderGeometry(0.007, 0.007, d.length(), 4), rein, 0, 0, 0);
      l.position.copy(a).addScaledVector(d, 0.5); l.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.normalize());
    }
    this.scene.add(g);
    if(this.gun){ this.cam.remove(this.gun); this.gun = null; }
    if(!this.tv) this.armMe();
    // anybody already here is drawn again, properly, from the next snapshot
    for(const [id, e] of this.foes) this.remove(id, e);
    for(const a of this.partners.values()) this.scene.remove(a.mesh);
    this.partners.clear();
    this.fetchLand(this.key);
  }
  /* this player's guns, in their own sleeve */
  armMe(){
    if(!West.ready() || this.tv) return;
    if(this.gun) this.cam.remove(this.gun);
    this.guns = [myGun(0, this.myColor), myGun(1, this.myColor)];
    this.gunHome = new THREE.Vector3(0.155, -0.185, -0.42);
    this.gun = null;
    this.useGun(this.weapon || 0, true);
  }
  /* The land for this stage, then the rest one at a time while there is time. */
  fetchLand(key){
    const show = L => {
      if(this.dead || this.key !== key) return;
      if(this.land && this.land !== L) this.land.group.visible = false;
      this.land = L;
      if(L.group.parent !== this.scene) this.scene.add(L.group);
      L.group.visible = true; L.move(this.dist); L.tint(this.landTint);
      this.ground.visible = key === 'flats';
      this.road.visible = false;
    };
    return West.land(key).then(show, () => {}).then(() => {
      if(this.dead || this.fetching) return;
      this.fetching = true;
      let wait = Promise.resolve();
      for(const st of STAGES) wait = wait.then(() => this.dead ? null : West.land(st.key)).then(L => { if(L && !this.dead) this.renderer.initTexture(L.light); }, () => {});
    });
  }

  /* ---------- the stage: which land, which sky ---------- */
  setStage(i, lap, now){
    if(i === this.stage && lap === this.lap) return;
    const st = STAGES[i] || STAGES[0], P = West.SETS[st.key], mine = st.key === 'mine';
    this.stage = i; this.lap = lap;
    const dusk = lap > 0 && !mine ? Math.min(1, 0.55 + 0.15 * (lap - 1)) : 0;
    const top = new THREE.Color(P.top), hor = new THREE.Color(P.hor), sunCol = new THREE.Color(P.sunCol), fog = new THREE.Color(P.fog);
    if(dusk){
      top.lerp(new THREE.Color(0x10143a), dusk); hor.lerp(new THREE.Color(0xb8583c), dusk * 0.8);
      sunCol.lerp(new THREE.Color(0xff7040), dusk); fog.lerp(new THREE.Color(0x5e3a4a), dusk * 0.8);
    }
    const u = this.sky.u;
    u.uTop.value.copy(top); u.uHor.value.copy(hor); u.uSunCol.value.copy(sunCol); u.uFog.value.copy(fog);
    this.sunDir = new THREE.Vector3(...P.sun).normalize();
    u.uSun.value.copy(this.sunDir); u.uStars.value = dusk * 0.8; u.uCloud.value = P.cloud;
    this.sky.dome.visible = !mine;
    if(mine){ this.sky.want = null; this.sky.far.visible = false; }
    else {
      this.sky.horizon(st.key);
      this.sky.f.uHaze.value.copy(fog); this.sky.f.uHazeK.value = P.haze;
    }
    this.scene.fog.color.copy(fog); this.scene.fog.density = P.fogD * (this.tv ? 0.85 : 1);
    this.renderer.setClearColor(fog);
    this.sun.position.copy(this.sunDir).multiplyScalar(100);
    this.sun.color.copy(sunCol);
    this.sun.intensity = P.sunI * (1 - dusk * 0.45);
    // (at zero in the mine, not taken away: a change in how many lights there are makes every shader again, a stall)
    this.hemi.intensity = P.amb * 2.2 * (1 - dusk * 0.35);
    this.hemi.color.set(mine ? 0x8a6038 : 0xe2e6f4); this.hemi.groundColor.set(mine ? 0x4a2e1a : 0xb4804f);
    // the land's light was worked out by day: at dusk it is turned down and reddened
    this.landTint = new THREE.Color(1, 1, 1).lerp(new THREE.Color(0.62, 0.40, 0.46), dusk);
    this.sky.f.uTint.value.copy(this.landTint);
    this.groundMat.color.setRGB(0.53, 0.30, 0.142).multiply(this.landTint);      // what the flats' own ground comes out as at its edge
    this.T.rockMat.color.set(P.rock);
    if(this.T.rockLit) this.T.rockLit.color.set(P.rock).multiplyScalar(5);
    this.ground.visible = this.road.visible = true;
    this.key = st.key;
    West.setTorch(mine && !this.tv ? 1.6 : 0, this.w * this.dpr, this.h * this.dpr);
    if(this.land && this.land.key !== st.key){ this.land.group.visible = false; this.land = null; }
    if(West.ready()) this.fetchLand(st.key);
    if(!now) this.fade = 1;
  }

  /* ---------- snapshots ---------- */
  setMe(color){
    if(color === this.myColor) return;
    this.myColor = color;
    this.armMe();
  }
  feed(s){
    const now = performance.now();
    this.players = s.pl || [];
    this.phase = s.ph;
    this.hold = !!s.hold;
    if(Number.isFinite(s.hp)) this.hp = s.hp;
    if(Number.isFinite(s.dist)) this.distSnap = s.dist, this.distAt = now;
    // the scenery: during the stop between stages, the next stage comes up
    if(Number.isFinite(s.sg)){
      const w = s.w || 1;
      const next = s.ph === 'break' ? (s.sg + 1) % STAGES.length : s.ph === 'lobby' || s.ph === 'count' ? 0 : s.sg;
      const lap = Math.floor((s.ph === 'break' ? w : Math.max(0, w - 1)) / STAGES.length);
      this.setStage(next, s.ph === 'lobby' ? 0 : lap);
    }
    const seen = new Set();
    const m = s.m || [];
    for(let i = 0; i < m.length; i += 11){
      const id = m[i], type = ENEMY_LIST[m[i + 1]];
      if(!type) continue;
      seen.add(id);
      let e = this.foes.get(id);
      const p = new THREE.Vector3(m[i + 2], m[i + 3], m[i + 4]);
      if(!e){
        const mesh = buildFoe(type, this.T);
        if(this.tv && type !== 'balloon') mesh.scale.setScalar(1.15);
        mesh.position.copy(p);
        this.scene.add(mesh);
        e = {id, type, mesh, d: p.clone(), sp: p.clone(), sv: new THREE.Vector3(), at: now, face: m[i + 5] / 100, hp: 1, st: 'ride', aux: 0, flash: 0, ph: Math.random() * 10, rise: 0};
        if(type === 'swinger') e.anchor = null;
        this.foes.set(id, e);
        if(type === 'bandit' || type === 'thrower' || type === 'rider' || type === 'cart' || type === 'swinger') this.dressFoe(e);
      } else {
        // velocity from the last two snapshots: dynamite and diving birds move in 3D
        const dt = (now - e.at) / 1000;
        if(dt > 0.02 && dt < 0.5) e.sv.lerp(_v1.subVectors(p, e.sp).divideScalar(dt), 0.6);
      }
      e.sp.copy(p); e.at = now;
      e.faceT = m[i + 5] / 100;
      e.hp = m[i + 6] / 100; e.st = ST(m[i + 7]);
      const aux = m[i + 8];
      e.side = aux >= 1000 ? -1 : 1; e.aux = (aux % 1000) / 100;
    }
    for(const [id, e] of this.foes) if(!seen.has(id)) this.remove(id, e);
    // friends on the bench
    const want = new Set();
    for(const p of this.players){
      if(p.aw || (!this.tv && p.c === this.myColor)) continue;
      want.add(p.c);
      let a = this.partners.get(p.c);
      if(!a){
        const mesh = buildPartner(p.c, p.n, !this.tv);
        this.scene.add(mesh);
        a = {mesh, x: p.x, z: p.z, aim: new THREE.Vector3(0, 0, -1)};
        this.partners.set(p.c, a);
        this.dressPartner(a, p.c);
      }
      a.xT = p.x; a.zT = p.z; a.aimT = p.a; a.f = p.f;
      if((p.w || 0) !== a.w){ a.w = p.w || 0; this.partnerGun(a); }
    }
    for(const [c, a] of this.partners) if(!want.has(c)){ this.scene.remove(a.mesh); West.forget(a.mesh); this.partners.delete(c); }
    for(const ev of s.ev || []) this.event(ev);
  }
  remove(id, e){ this.scene.remove(e.mesh); West.forget(e.mesh); if(e.onRemove) e.onRemove(); this.foes.delete(id); }
  posOf(id){ const e = this.foes.get(id); return e ? e.d : null; }

  event(ev){
    const k = ev[0];
    if(k === 'shot'){
      const [, color, ox, oy, oz, dx, dy, dz, dist] = ev;
      if(color !== this.myColor || this.tv){
        const from = new THREE.Vector3(ox, oy, oz).add(_v1.set(dx, dy, dz).multiplyScalar(0.5));
        const to = new THREE.Vector3(dx, dy, dz).multiplyScalar(dist).add(_v2.set(ox, oy, oz));
        this.tracer(from, to);
        this.parts.burst(from, 4, 1.5, new THREE.Color(2.5, 1.8, 0.8), 0.1, 0.15);
      }
    } else if(k === 'hit'){
      const e = this.foes.get(ev[1]);
      if(e){ e.flash = 1; this.parts.burst(this.centreOf(e), 8, 3, new THREE.Color(2.4, 1.6, 0.6), 0.1, 0.3); }
    } else if(k === 'poof'){
      const e = this.foes.get(ev[1]);
      const p = e ? this.centreOf(e) : new THREE.Vector3(ev[3], ev[4], ev[5]);
      this.poof(p, ev[2], e);
      if(e) this.remove(ev[1], e);
    } else if(k === 'blast'){
      const p = new THREE.Vector3(ev[1], ev[2], ev[3]);
      this.parts.burst(p, 60, 7, new THREE.Color(3, 1.5, 0.4), 0.45, 0.8, true);
      this.parts.burst(p, 30, 4, new THREE.Color(2.5, 0.7, 0.2), 0.3, 1.0, true);
      this.puff(p, 8, new THREE.Color(0.35, 0.3, 0.27), 2.4, 1.4);
      this.boom(p, 80);
      this.shake = 0.6;
    } else if(k === 'bang'){
      // an outlaw's shot: a flash at his gun, and a puff at the wagon
      const e = this.foes.get(ev[1]);
      if(e){
        const c = this.centreOf(e);
        this.parts.burst(c, 10, 2, new THREE.Color(3, 2.2, 0.8), 0.2, 0.2);
        const to = _v2.set((Math.random() - 0.5) * 1.6, BED + 0.4 + Math.random() * 0.6, (Math.random() - 0.5) * 3);
        this.tracer(c, to.clone(), true);
        this.parts.burst(to, 6, 2, new THREE.Color(1.8, 1.4, 1.0), 0.08, 0.3);
      }
    } else if(k === 'headshot'){
      const e = this.foes.get(ev[1]);
      if(e){ const c = this.centreOf(e); this.parts.burst(c.add(_v1.set(0, 0.5, 0)), 14, 3.5, new THREE.Color(3, 2.2, 0.9), 0.12, 0.35); this.flyHat(e, c, 1.2); }
    } else if(k === 'ouch'){
      this.hurtT = 0.4;
    } else if(k === 'torn'){
      for(const e of this.foes.values()) if(e.type === 'balloon'){ this.puff(this.centreOf(e).add(_v1.set(0, 3, 0)), 6, new THREE.Color(0.5, 0.45, 0.4), 2.5, 1.5); e.torn = ev[1]; }
    }
    if(this.onEvent) this.onEvent(ev);
  }

  /* ---------- effects ---------- */
  tracer(from, to, enemy){
    const b = this.beams.find(x => x.t <= 0) || this.beams[0];
    b.set(from, to, enemy ? new THREE.Color(2.6, 1.2, 0.6) : new THREE.Color(2.6, 2.0, 1.0), 0.014, 0.06);
  }
  localShot(dir, hitPoint, pellet){
    const g = this.gun;
    const muzzle = g.userData.muzzle.clone().applyMatrix4(g.matrixWorld);
    const W = GUNS[this.weapon || 0] || GUN;
    const to = hitPoint || dir.clone().multiplyScalar(W.range).add(this.cam.position);
    this.tracer(muzzle, to);
    if(hitPoint) this.parts.burst(hitPoint, pellet ? 3 : 6, 3, new THREE.Color(2.4, 1.6, 0.6), 0.1, 0.3);
    if(pellet) return;    // the shotgun's other pellets: just their streaks
    this.parts.burst(muzzle, 6, 1.2, new THREE.Color(1.2, 1.1, 1.0), 0.06, 0.4);
    this.recoil = 1;
    this.muzzleFlash.visible = true;
    this.muzzleFlash.position.copy(g.userData.muzzle).applyEuler(g.rotation).add(g.position);
    if(g.userData.cyl && g.userData.hammer) this.cylAt = (this.cylAt || 0) + Math.PI / 3;
    this.muzzleFlash.scale.setScalar(W.pellets > 1 ? 0.4 : 0.22);
    this.flashT = 0.05;
    this.dust.puff(muzzle.x, muzzle.y, muzzle.z, dir.x * 1.2, 0.35, dir.z * 1.2 + SPEED * 0.1, _smoke, W.pellets > 1 ? 0.5 : 0.3, 0.7, 0.34, 1.8);
  }
  boom(p, k){ this.blast.p.copy(p); this.blast.k = k; }
  /* the reload: the gun flips up and the cylinder spins */
  reloading(on){ this.reload = on; }
  /* which gun is in this player's hand: 0 the revolver, 1 the shotgun */
  useGun(w, force){
    if(w === this.weapon && !force) return;
    this.weapon = w;
    if(!this.guns) return;
    const g = this.guns[w] || this.guns[0];
    if(this.gun === g) return;
    if(this.gun) this.cam.remove(this.gun);
    this.gun = g; this.gun.position.copy(this.gunHome);
    this.cam.add(this.gun);
    this.recoil = 0; this.spin = 1;
  }

  poof(p, type, e){
    const dusty = new THREE.Color(0.9, 0.75, 0.55);
    if(type === 'dynamite'){
      this.parts.burst(p, 40, 6, new THREE.Color(3, 1.6, 0.4), 0.3, 0.6, true);
      this.puff(p, 4, new THREE.Color(0.4, 0.38, 0.35), 1.4, 1.0);
      this.boom(p, 40);
      return;
    }
    if(type === 'crate'){
      this.parts.burst(p, 40, 4, new THREE.Color(0.6, 3, 0.9), 0.2, 0.9, true);
      for(let i = 0; i < 10; i++) this.parts.emit(p.x, p.y, p.z, (Math.random() - 0.5) * 4, Math.random() * 5 + 1, (Math.random() - 0.5) * 4, 1.8, 1.2, 0.6, 0.12, 1.0, 0.5, 0);
      return;
    }
    if(type === 'vulture' || type === 'bat'){
      // feathers
      for(let i = 0; i < 24; i++) this.parts.emit(p.x, p.y, p.z, (Math.random() - 0.5) * 4, Math.random() * 2, (Math.random() - 0.5) * 4, 0.5, 0.45, 0.45, 0.12, 1.6, 1.2, 0.3);
      this.puff(p, 2, new THREE.Color(0.5, 0.45, 0.4), 0.8, 0.8);
      return;
    }
    if(type === 'balloon'){
      this.parts.burst(p, 160, 10, new THREE.Color(3, 1.6, 0.5), 0.5, 1.4, true);
      this.parts.burst(p, 80, 6, new THREE.Color(3, 0.6, 0.4), 0.4, 1.6, true);
      this.puff(p, 12, new THREE.Color(0.5, 0.45, 0.4), 4, 2);
      this.boom(p, 160);
      if(e) this.flyHat(e, p, 3);
      return;
    }
    // an outlaw: a puff of dust, and away goes his hat
    this.parts.burst(p, 26, 3, dusty, 0.22, 0.9, true);
    this.puff(p, 4, new THREE.Color(0.7, 0.62, 0.5), 1.3, 1.1);
    for(let i = 0; i < 6; i++) this.parts.emit(p.x, p.y, p.z, (Math.random() - 0.5) * 3, Math.random() * 3 + 1, (Math.random() - 0.5) * 3, 3, 2.4, 0.4, 0.08, 0.8, 0.8, 0);   // stars
    if(e) this.flyHat(e, p, 1);
  }
  flyHat(e, p, big){
    const felt = (e.mesh.userData && e.mesh.userData.hatColor) || 0x2a2018;
    const h = West.thing('hat', {cloth: new THREE.Color(felt).multiplyScalar(2)}) || buildHat(felt, true);
    if(h.userData.dyed) big *= 1.75;      // the cowboys have big heads
    if(e.mesh.userData.cb) e.mesh.userData.cb.userData.loseHat();
    h.scale.setScalar(big * (this.tv ? 1.3 : 1));
    h.position.copy(p).add(_v1.set(0, 0.5, 0));
    this.scene.add(h);
    this.hats.push({mesh: h, v: new THREE.Vector3((Math.random() - 0.5) * 3, 5 + Math.random() * 2, (Math.random() - 0.5) * 3 + SPEED * 0.3), spin: new THREE.Vector3(Math.random() * 8, Math.random() * 10, Math.random() * 6), t: 0});
  }
  puff(p, n, color, size, life){
    for(let i = 0; i < n; i++){
      this.dust.puff(p.x + (Math.random() - 0.5) * 0.5, p.y + Math.random() * 0.4, p.z + (Math.random() - 0.5) * 0.5,
        (Math.random() - 0.5) * 0.8, 0.4 + Math.random() * 0.6, (Math.random() - 0.5) * 0.8 + SPEED * 0.6, color, size * (0.6 + Math.random() * 0.6), life * (0.7 + Math.random() * 0.6), 0.62);
    }
  }

  /* ---------- the phone ---------- */
  setView(q, x, z, y){
    this.cam.quaternion.copy(q);
    this.cam.position.set(x, y == null ? EYE : y, z);
    // a little jolt from the trail
    this.cam.position.y += Math.sin(this.time * 9) * 0.012 + (this.shake || 0) * (Math.random() - 0.5) * 0.08;
  }
  /* What the sight is on (as the host judges it). */
  pick(dir){
    const o = this.cam.position;
    let best = null, bs = 1;
    for(const e of this.foes.values()){
      if(!this.canHit(e)) continue;
      const c = this.centreOf(e);
      const vx = c.x - o.x, vy = c.y - (o.y - 0.1), vz = c.z - o.z;
      const t = vx * dir.x + vy * dir.y + vz * dir.z;
      if(t <= 0 || t > GUN.range) continue;
      const miss = Math.hypot(vx - dir.x * t, vy - dir.y * t, vz - dir.z * t);
      const r = ENEMIES[e.type].r * GUN.assist + 0.15 + t * 0.007;
      const s = miss / r;
      if(s < bs){ bs = s; best = e; best.t = t; }
    }
    return best;
  }
  /* A rock pillar out of the gorge for a rope bandit to stand on, with an
     arm of rock overhanging the bridge side, high above him, where his rope
     is tied. Its position is his feet; userData.tip is the rope's knot. */
  ropePillar(feet){
    const g = new THREE.Group(), s = feet.x < 0 ? -1 : 1, H = feet.y + 80, real = West.thing('ropepillar', {rock: this.T.rockLit});
    if(real){      // its arm reaches to -x: turned about for the left side
      if(s < 0) real.rotation.y = Math.PI;
      g.add(real);
      const tip = g.userData.tip = new THREE.Object3D(); tip.position.set(-s * 2.6, 8.0, 0); g.add(tip);
      g.position.copy(feet); this.scene.add(g);
      return g;
    }
    part(g, new THREE.CylinderGeometry(1.1, 1.5, H, 7), this.T.rockMat, 0, -H / 2 - 0.05, 0);
    // the spire behind him, and the overhang reaching out over the drop
    const reach = Math.max(1.5, (Math.abs(feet.x) - 1.2) / 2);
    part(g, new THREE.CylinderGeometry(0.7, 1.0, 9, 6), this.T.rockMat, s * 1.4, 4.4, 0);
    const arm = part(g, new THREE.BoxGeometry(reach + 1.6, 0.9, 1.3), this.T.rockMat, s * 1.4 - s * (reach + 1.6) / 2, 8.5, 0);
    arm.rotation.z = s * 0.06;
    const tip = new THREE.Object3D();
    tip.position.set(-s * reach, 8.0, 0);
    g.add(tip);
    g.userData.tip = tip;
    g.position.copy(feet);
    this.scene.add(g);
    return g;
  }
  /* a pillar some bandit is still standing on */
  foesOn(p){ for(const e of this.foes.values()) if(e.mesh.userData.pillar === p && e.st === 'wait') return true; return false; }
  canHit(e){ return !((e.type === 'bandit' || e.type === 'thrower') && e.st === 'hide' && e.rise < 0.5); }
  centreOf(e){ const c = centre({type: e.type, x: e.d.x, y: e.d.y, z: e.d.z}); return new THREE.Vector3(c[0], c[1], c[2]); }
  /* how wide an angle (radians) looks on this screen, in CSS pixels */
  spreadPx(a){ return innerHeight / 2 / Math.tan(this.cam.fov * Math.PI / 360) * Math.tan(a); }
  project(p){
    const v = _v1.copy(p).project(this.cam);
    const inFront = _v2.copy(p).sub(this.cam.position).dot(_v3.set(0, 0, -1).applyQuaternion(this.cam.quaternion)) > 0;
    return {x: (v.x + 1) / 2 * this.w, y: (1 - v.y) / 2 * this.h, front: inFront, on: inFront && Math.abs(v.x) <= 1 && Math.abs(v.y) <= 1};
  }
  screenDir(p){
    const v = _v1.copy(p).applyMatrix4(this.cam.matrixWorldInverse);
    return {x: v.x, y: -v.y, behind: v.z > 0};
  }

  /* ---------- every frame ---------- */
  render(){
    const now = performance.now();
    const dt = Math.min(0.1, (now - this.last) / 1000);
    this.last = now;
    this.time += dt;
    const t = this.time, ease = 1 - Math.exp(-dt * 12);
    // pulled up between stages, the wagon stands until somebody rides on
    const rolling = this.phase !== 'lobby' && this.phase !== 'over' && !this.hold;
    const v = rolling ? SPEED : this.phase === 'lobby' ? 2.5 : 0;
    this.dist += v * dt;
    this.shake = Math.max(0, (this.shake || 0) - dt);

    // the land going by
    this.groundTex.offset.y = this.dist / (1200 / 90);
    this.trailTex.offset.y = this.dist / (600 / 60);
    if(this.land) this.land.move(this.dist);
    this.sky.place(this.cam);
    this.sky.u.uDrift.value = t * 0.0004;
    // the one lamp: whatever is loudest just now
    const B = this.blast;
    if(B.k > 2 || this.key !== 'mine'){ this.glow.position.copy(B.p); this.glow.color.set(0xff9a40); this.glow.intensity = B.k > 2 ? B.k : 0; }
    else {
      // in the mine, lanterns hang 20 m apart, left and right by turns (land.py)
      const z = ((this.dist - 5) % 20 + 20) % 20, near = z > 10 ? z - 20 : z, left = ((Math.round((this.dist - 5 - near) / 20) % 2) + 2) % 2 === 0;
      this.glow.position.set(left ? -3.2 : 3.2, 4.3, near); this.glow.color.set(0xffb878);
      this.shine.forEach((sp, i) => { const m = i - 3, odd = ((m % 2) + 2) % 2; sp.position.set((left ? -3.75 : 3.75) * (odd ? -1 : 1), 4.63, near + m * 20 + 0.28); });
      this.glow.intensity = 26 * (1 - Math.abs(near) / 14) * (0.92 + 0.08 * Math.sin(t * 9));
    }
    const inMine = this.key === 'mine' && !!this.land;
    for(const sp of this.shine) sp.visible = inMine;
    West.setBoom(B.p, B.k > 2 ? B.k / 22 : 0);

    // the wagon and the team
    for(const w of this.wheels) w.rotation.x -= v * dt / w.userData.r;
    for(const h of this.team){
      if(h.userData.mixer){
        h.userData.play(v > 3 ? 'Gallop' : v > 0.5 ? 'Walk' : 'Idle', v > 3 ? 1.1 : 1);
        h.userData.mixer.update(dt);
        continue;
      }
      gallop(h, t + h.userData.ph, v > 1 ? 1 : 0.15); h.position.y = v > 1 ? Math.abs(Math.sin((t + h.userData.ph) * 11)) * 0.06 : 0;
    }
    this.wagon.position.y = v > 1 ? Math.sin(t * 13) * 0.015 : 0;
    this.wagon.rotation.z = v > 1 ? Math.sin(t * 2.3) * 0.006 : 0;
    // dust off the wheels and hooves
    if(v > 1 && this.key !== 'gorge' && Math.random() < dt * 20){
      const wheel = Math.random() < 0.6, x = (Math.random() < 0.5 ? -1 : 1) * (wheel ? WAGON.hw + 0.15 : 0.3 + Math.random()), z = wheel ? 2.6 : -5 - Math.random() * 3.4;
      this.dust.puff(x, 0.15, z, (Math.random() - 0.5) * 0.7, 0.35 + Math.random() * 0.5, SPEED * 0.75, this.dustCol(), 0.7 + Math.random() * 0.6, 1.3, 0.30, 2.0);
    }

    // foes
    for(const e of this.foes.values()){
      const age = Math.min(0.25, (now - e.at) / 1000);
      _v1.copy(e.sp).addScaledVector(e.sv, age);
      e.d.lerp(_v1, ease);
      e.mesh.position.copy(e.d);
      let df = e.faceT - e.face;
      while(df > Math.PI) df -= Math.PI * 2;
      while(df < -Math.PI) df += Math.PI * 2;
      e.face += df * ease;
      e.mesh.rotation.y = e.face + Math.PI;
      e.flash = Math.max(0, e.flash - dt * 5);
      for(const m of e.mesh.userData.flash || []) if(m.emissive) m.emissive.setRGB(e.flash * 1.5, e.flash * 0.9, e.flash * 0.4);
      this.animate(e, dt, t);
    }
    this.shadows();
    // hats in the air
    for(let i = this.hats.length - 1; i >= 0; i--){
      const h = this.hats[i];
      h.t += dt; h.v.y -= 9 * dt;
      h.mesh.position.addScaledVector(h.v, dt);
      h.mesh.rotation.x += h.spin.x * dt; h.mesh.rotation.y += h.spin.y * dt; h.mesh.rotation.z += h.spin.z * dt;
      if(h.mesh.position.y < 0.05 && h.v.y < 0){ h.mesh.position.y = 0.05; h.v.set(0, 0, SPEED); h.spin.set(0, 0, 0); }
      if(h.t > 4){ this.scene.remove(h.mesh); this.hats.splice(i, 1); }
    }
    // friends on the bench
    for(const a of this.partners.values()){
      a.x += (a.xT - a.x) * ease;
      a.z += (a.zT - a.z) * ease;
      a.mesh.position.set(a.x, BED + 0.47, a.z);
      if(a.aimT){
        _v1.set(a.aimT[0], a.aimT[1], a.aimT[2]);
        a.aim.lerp(_v1, ease).normalize();
        a.mesh.rotation.y = Math.atan2(-a.aim.x, -a.aim.z);
        const pitch = Math.asin(Math.max(-1, Math.min(1, a.aim.y)));
        a.mesh.userData.arm.rotation.x = pitch;
        if(a.cb){ a.cb.userData.pose('SitDown', true); a.cb.userData.override(AIM(pitch)); }
      }
      if(a.cb) a.cb.userData.update(dt);
    }
    // the gun
    if(this.gun){
      this.recoil = Math.max(0, this.recoil - dt * 7);
      const rl = this.reload ? 1 : 0;
      this.spin += ((rl ? 1 : 0) - this.spin) * Math.min(1, dt * 10);
      const home = this.gunHome || _gunHome;
      // kept on screen when the phone is upright: as far right as a narrow view allows
      const half = -home.z * Math.tan(this.cam.fov * Math.PI / 360) * this.cam.aspect;
      const gx = Math.min(home.x, half * (this.weapon === 1 ? 0.45 : 0.6));
      this.gun.position.set(gx, home.y + this.recoil * 0.02 + this.spin * 0.05, home.z + this.recoil * 0.05);
      this.gun.rotation.set(this.recoil * 0.4 + this.spin * 0.9, this.gunTurn || 0, this.spin * 0.6);
      const G = this.gun.userData;
      if(G.cyl){
        if(G.hammer){ this.cylAt = this.reload ? (this.cylAt || 0) + dt * 20 : this.cylAt || 0; G.cyl.rotation.z = this.cylAt; G.hammer.rotation.x = Math.max(0, 1 - this.recoil * 1.6) * (this.recoil > 0 ? 0.55 : 0); }
        else if(this.reload) G.cyl.rotation.y += dt * 20;
      }
      if(G.barrels) G.barrels.rotation.x = -this.spin * 0.75;      // broken open to load
      if(this.flashT > 0){ this.flashT -= dt; if(this.flashT <= 0) this.muzzleFlash.visible = false; }
    }
    this.blast.k *= Math.exp(-dt * 6);
    this.hurtT = Math.max(0, this.hurtT - dt);
    // the TV: over the wagon from behind, drifting a little
    if(this.tv){
      if(this.key === 'mine'){      // under the roof, not through it
        this.cam.position.set(Math.sin(t * 0.1) * 0.9, 5.0 + Math.sin(t * 0.13) * 0.2, 11.5);
        this.cam.lookAt(0, 1.9, -8);
      } else {
        this.cam.position.set(Math.sin(t * 0.1) * 1.5, 8.5 + Math.sin(t * 0.13) * 0.4, 12.5);
        this.cam.lookAt(0, 1.6, -10);
      }
    }
    // the bits that fade
    for(const b of this.beams){ if(b.t > 0){ b.t -= dt; b.mat.uniforms.uAlpha.value = Math.max(0, b.t / b.life); b.place(this.cam); if(b.t <= 0) b.mesh.visible = false; } }
    // pillars left behind by bandits who have jumped go by with the land
    for(let i = this.pillars.length - 1; i >= 0; i--){
      const p = this.pillars[i];
      if(!this.foesOn(p)) p.position.z += SPEED * dt;
      if(p.position.z > 60){ this.scene.remove(p); this.pillars.splice(i, 1); }
    }
    this.parts.update(dt);
    this.dust.update(dt);
    this.adapt(dt);
    this.renderer.render(this.scene, this.cam);
  }
  dustCol(){ return this._dust && this._dustKey === this.key ? this._dust : (this._dustKey = this.key, this._dust = new THREE.Color(this.scene.fog.color).lerp(_white, this.key === 'mine' ? 0.05 : 0.12)); }
  /* Soft shadows under everything that stands on the ground, leaning away
     from the sun. The land's own are already in its picture. */
  shadows(){
    const B = this.blobs, S = this.sunDir, mine = this.key === 'mine', low = Math.max(0.35, S.y), ax = mine ? 0 : -S.x / low, az = mine ? 0 : -S.z / low, turn = Math.atan2(ax, az), reach = Math.min(1.6, Math.hypot(ax, az));
    const put = (x, y, z, w, tall, face) => { if(face != null) B.add(x, y, z, w, tall, face); else B.add(x + ax * tall * 0.28, y, z + az * tall * 0.28, w, w + tall * 0.62 * reach, turn); };
    B.start();
    B.add(ax * 0.5, 0, 0.5 + az * 0.5, 4.2, 8.2, 0);
    for(const h of this.team) B.add(h.position.x + ax * 0.45, 0, h.position.z + az * 0.45, 1.5, 3.0, 0);
    for(const e of this.foes.values()){
      const p = e.d;
      if(e.type === 'rider' && e.st !== 'aboard') B.add(p.x + ax * 0.45, 0, p.z + az * 0.45, 1.5, 3.1, e.face);
      else if(e.type === 'cart') put(p.x, 0, p.z, 1.7, 2.4, e.face);
      else if(e.type === 'crate') put(p.x, 0, p.z, 1.3, 0.9);
      else if(e.type === 'tumble') put(p.x, 0, p.z, 1.2, 0.9);
      else if((e.type === 'bandit' || e.type === 'thrower') && p.y < 0.5) put(p.x, 0, p.z, 2.9, 1.5);
      if(e.st === 'aboard') put(p.x, BED, p.z, 0.9, 0.5);
    }
    if(this.tv) for(const a of this.partners.values()) put(a.x, BED, a.z, 0.95, 0.4);
    B.done(mine ? 0.55 : 0.5);
  }

  /* The real cowboys, once the bundle is in: each outlaw is dressed as one
     (the home-made figure is kept, hidden, as the fallback). */
  dressFoe(e){
    const U = e.mesh.userData;
    if(!U.man) return;
    const c = makeCowboy({seed: e.id * 13 + 5, height: COWBOY_H, outlaw: true});
    if(c){
      const man = U.man;
      man.visible = false;
      c.position.copy(man.position);
      if(e.type === 'rider') c.position.y = (U.mount.userData.mixer ? HORSE_BACK : 1.35) - SEAT;
      if(e.type === 'cart') c.position.y = 1.15 - SEAT;
      man.parent.add(c);
      U.cb = c;
      U.hatColor = c.userData.hatColor;
      U.flash = c.userData.flash.concat(U.mount ? U.mount.userData.flash || [] : []);
      if(e.type !== 'thrower'){ const gun = buildGun(0, 1.35); gun.rotation.set(Math.PI / 2, 0, 0); holdInHand(c, gun, new THREE.Vector3(0, 0.05, 0)); }
      else {
        const stick = West.thing('stick');
        holdInHand(c, stick, new THREE.Vector3(0, 0.1, 0));
      }
      // the glint of an aimed gun and the fuse follow the hand (handPos)
      for(const k of ['glint', 'fuse']) if(U[k]){ U[k].parent && U[k].parent.remove(U[k]); e.mesh.add(U[k]); }
    }
  }
  dressPartner(a, color){
    const P = a.mesh.userData;
    const c = makeCowboy({seed: color * 31 + 7, height: COWBOY_H, jacket: new THREE.Color(COLORS[color] || '#fff').multiplyScalar(0.85).getHex(), ghost: this.tv ? 0 : 0.42});
    if(c){
      for(const ch of a.mesh.children) if(ch !== P.tag && ch !== P.sack) ch.visible = false;
      c.position.y = -SEAT + 0.02;
      if(!this.tv) P.sack.visible = false;
      a.mesh.add(c);
      a.cb = c;
      this.partnerGun(a);
    }
  }
  partnerGun(a){
    if(!a.cb) return;
    if(a.gun && a.gun.parent) a.gun.parent.remove(a.gun);
    a.gun = buildGun(a.w || 0, 1.35); a.gun.rotation.set(Math.PI / 2, 0, 0);
    holdInHand(a.cb, a.gun, new THREE.Vector3(0, 0.05, 0));
  }
  cowboyPose(e, U, dt){
    const C = U.cb.userData;
    if(e.type === 'bandit' || e.type === 'thrower'){
      if(e.type === 'thrower') C.pose(e.st === 'up' ? 'Punch' : 'Idle');
      else { C.pose('Idle'); C.override(e.st === 'up' ? AIM(0.1) : null); }
    } else if(e.type === 'rider' || e.type === 'cart'){
      if(e.st === 'aboard'){ C.pose('Punch'); C.override(null); U.cb.position.y = 0; }
      else { C.pose('SitDown', true); C.override(e.st === 'aim' ? AIM(0) : null); }
    } else if(e.type === 'swinger'){
      if(e.st === 'aboard'){ C.pose('Punch'); C.override(null); }
      else { C.pose(e.st === 'swing' ? 'Jump' : 'Idle'); C.override(ARMS_UP); }
    }
    C.update(dt);
    if(C.hand && (U.glint || U.fuse)){
      C.hand.getWorldPosition(_v1);
      e.mesh.worldToLocal(_v1);
      if(U.glint) U.glint.position.copy(_v1);
      if(U.fuse) U.fuse.position.copy(_v1).add(_v2.set(0, 0.2, 0));
    }
  }

  animate(e, dt, t){
    const U = e.mesh.userData;
    if(U.cb) this.cowboyPose(e, U, dt);
    switch(e.type){
      case 'bandit': case 'thrower': {
        // up off the ground with no canyon rim to stand on (the gorge's
        // cliff throwers): a rock pillar under him, so he is never seen in
        // mid-air - and never dangling below his rock when he ducks
        if(!U.column && e.d.y > 0.5 && this.key === 'gorge'){
          U.column = West.thing('column', {rock: this.T.rockLit});
          if(U.column){ U.column.position.set(0, -0.05, 0.3); e.mesh.add(U.column); }
          else U.column = part(e.mesh, new THREE.CylinderGeometry(1.5, 2.0, 90, 7), this.T.rockMat, 0, -45 - 0.2, 0.3);
        }
        const up = e.st === 'up' ? 1 : 0;
        e.rise += (up - e.rise) * Math.min(1, dt * 9);
        // (a cowboy is shorter, and has to stand up higher to shoot over it)
        U.lift.position.y = U.cb ? -1.9 + e.rise * 2.45 : -1.5 + e.rise * 1.5;
        // the rock looks at the wagon so he is behind it
        U.lift.position.z = 0.55;
        U.arms[1].rotation.x = e.type === 'thrower' ? -2.5 + e.aux * 2.5 * up : -1.5 * e.rise;
        U.glint.visible = e.type === 'bandit' && e.st === 'up' && e.aux > 0.45;
        if(U.glint.visible) U.glint.scale.setScalar(0.4 + e.aux * 0.8 + Math.sin(t * 30) * 0.1);
        if(U.fuse) U.fuse.material.opacity = 0.6 + Math.random() * 0.4;
        break;
      }
      case 'rider': case 'cart': {
        if(e.type === 'rider'){ if(U.mount.userData.mixer) U.mount.userData.mixer.update(dt); else gallop(U.mount, t + e.ph, 1); }
        else for(const w of U.mount.userData.wheels){ if(w.userData.spinX) w.rotation.x -= dt * 10; else w.rotation.y += dt * 10; }
        const aiming = e.st === 'aim';
        U.arms[1].rotation.x = aiming ? -1.5 : -0.3;
        U.glint.visible = aiming && e.aux > 0.35;
        if(U.glint.visible) U.glint.scale.setScalar(0.4 + e.aux * 0.8 + Math.sin(t * 30) * 0.1);
        if(e.st === 'board' || e.st === 'aboard'){
          // up and over the side: once aboard the horse runs off
          if(e.st === 'aboard' && U.mount.visible && e.type === 'rider') U.mount.visible = false;
          U.man.position.y = e.st === 'aboard' ? 0 : 0.75;
          U.arms.forEach(a => { a.rotation.x = -2.6 + Math.sin(t * 8) * 0.4; });
        }
        if(e.type === 'rider' && !U.mount.userData.mixer) e.mesh.position.y += Math.abs(Math.sin((t + e.ph) * 11)) * 0.08;
        break;
      }
      case 'dynamite':
        e.mesh.rotation.x += dt * 9; e.mesh.rotation.z += dt * 5;
        U.fuse.scale.setScalar(0.4 + Math.random() * 0.3);
        if(Math.random() < 0.6) this.parts.emit(e.d.x, e.d.y + 0.2, e.d.z, (Math.random() - 0.5), Math.random() * 1.5, (Math.random() - 0.5), 3, 1.8, 0.4, 0.06, 0.25, 1, 0);
        break;
      case 'vulture': {
        const flap = e.st === 'circle' ? Math.sin(t * 2 + e.ph) * 0.15 : Math.sin(t * 8 + e.ph) * 0.6;
        U.wings[0].rotation.z = flap + (e.st === 'dive' ? 0.6 : 0); U.wings[1].rotation.z = -flap - (e.st === 'dive' ? 0.6 : 0);
        e.mesh.rotation.z = e.st === 'circle' ? 0.35 : 0;
        if(e.st === 'peck') e.mesh.rotation.x = Math.sin(t * 14) * 0.4;
        break;
      }
      case 'bat': {
        const flap = Math.sin(t * 28 + e.ph) * 0.9;
        U.wings[0].rotation.z = flap; U.wings[1].rotation.z = -flap;
        break;
      }
      case 'swinger': {
        /* A rope bandit, Tarzan-style. The rope is ALWAYS held in both hands
           above his head and runs from his hands up to where it is tied - an
           overhanging arm of his rock pillar, or the Baron's basket. Never
           near the head or neck, nobody ever shown dangling, no gallows
           (asked for: HANDOFF.md, "Nothing hanging"). Waiting, he stands on
           top of his pillar; the pillar stays in the gorge as the land goes by. */
        let balloon = null;
        for(const o of this.foes.values()) if(o.type === 'balloon') balloon = o;
        const nearBalloon = balloon && Math.hypot(balloon.d.x - e.d.x, balloon.d.z - e.d.z) < 6;
        if(e.st === 'wait' && !U.pillar && e.d.y > 1.5 && !nearBalloon){
          U.pillar = this.ropePillar(e.d);
          this.pillars.push(U.pillar);
        }
        if(U.pillar && e.st === 'wait') U.pillar.position.set(e.d.x, U.pillar.position.y, e.d.z);
        const swing = e.st === 'swing', aboard = e.st === 'aboard';
        // the rope: hands to anchor
        const anchor = U.pillar && !aboard ? U.pillar.userData.tip.getWorldPosition(_v3) : balloon && !aboard && (U.fromBalloon || nearBalloon) ? _v3.copy(balloon.d).add(_v1.set(0, -1.7, 0)) : null;
        if(balloon && nearBalloon) U.fromBalloon = true;
        if(!U.rope){
          U.rope = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.03, 1, 5).translate(0, 0.5, 0), mat(0x8a7a5a));
          this.scene.add(U.rope);
          e.onRemove = () => this.scene.remove(U.rope);
        }
        U.rope.visible = !!anchor;
        if(anchor){
          const hand = _v2.copy(e.d).add(_v1.set(0, 2.15, 0));
          const d = _v1.subVectors(anchor, hand);
          U.rope.position.copy(hand);
          U.rope.scale.set(1, Math.max(0.01, d.length()), 1);
          U.rope.quaternion.setFromUnitVectors(_v2.set(0, 1, 0), d.normalize());
        }
        // both hands up on the rope; legs out in the swing; fists up once aboard
        U.man.position.y = 0;
        U.arms[0].rotation.x = aboard ? -1.2 + Math.sin(t * 8) * 0.4 : Math.PI;
        U.arms[1].rotation.x = aboard ? -2.4 + Math.cos(t * 8) * 0.4 : Math.PI;
        U.arms[0].rotation.z = U.arms[1].rotation.z = 0;
        U.legs.forEach(l => { l.rotation.x = swing ? -0.7 : 0; });
        e.mesh.rotation.x = 0;
        break;
      }
      case 'balloon': {
        U.flame.scale.setScalar(1.2 + Math.random() * 0.8);
        e.mesh.rotation.z = Math.sin(t * 0.7) * 0.05 + (e.torn || 0) * 0.08;
        U.envelope.scale.set(1, 1 - (e.torn || 0) * 0.07, 1);
        U.baron.rotation.y = Math.sin(t * 0.8) * 0.8;
        if(U.cbBaron) U.cbBaron.userData.update(dt);
        break;
      }
      case 'crate': U.beacon.material.opacity = 0.5 + 0.5 * Math.sin(t * 5); break;
      case 'tumble':
        if(U.roll){ e.mesh.rotation.y = 0; U.roll.rotation.z = -t * 4 * e.side; U.roll.position.y = 0.55 + Math.abs(Math.sin(t * 3.1 + e.ph)) * 0.3; }
        else { e.mesh.rotation.y = 0; e.mesh.rotation.z = -t * 4 * e.side; }
        break;
    }
  }

  /* hold the frame rate up on a slow phone */
  adapt(dt){ adaptDpr(this, dt); }
}
