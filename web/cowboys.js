/* Night Watch: Wagon - cowboys, cowgirls and horses.

   Quaternius's animated characters and horse (CC0), dressed in Blender
   (tools/west/people.py): hats, bandanas, gun belts, boots; saddles, bridles
   and harness. Each is one mesh drawn in one go; what colour each part is
   comes from a palette of sixteen (west.js, personMat), drawn here from
   lists so a gang does not look like clones, and a player's own colour goes
   on their shirt.

   Animations: Idle, Punch, Jump, SitDown; the horse's Idle, Walk, Gallop. A
   pose that none of them has (both hands up on a rope; a gun arm out) is
   made by setting bones after the mixer has run: override(). */
import * as THREE from 'three';
import * as West from './west.js';

export const COWBOYS = ['Cowboy_Hair', 'Cowboy_Female', 'Cowboy_Male'];
/* the parts, in the order people.py numbers them */
export const PART = {Skin: 0, Jacket: 1, Top: 2, Scarf: 3, Hat: 4, Pants: 5, Hair: 6, Boots: 7, Hand: 8, Eye: 9, Leather: 10, Brass: 11, Mask: 12, Kit: 13, Band: 14, Glint: 15};
const COAT = {Main: 0, Dark: 1, Light: 2, Hooves: 3, Hair: 4, Muzzle: 5, EyeW: 6, EyeB: 7, Saddle: 8, Blanket: 9, Harness: 10, Bridle: 11, Brass: 12};

const PAL = {
  Jacket: [0xc8b48c, 0x8c4a30, 0x56687c, 0x6c7450, 0xa8804c, 0x8a3a2a, 0xd8ccb0, 0x94704c],        // the shirt
  Top:    [0x4a2c18, 0x2a2420, 0x5a4024, 0x3a3a34, 0x6a4a2a, 0x3c2a3a, 0x6e6250],                   // the waistcoat
  Scarf:  [0xb02020, 0x2450a0, 0x282828, 0xc89020, 0x2e7a40, 0x7a2a5a, 0xd8d0c0],
  Hat:    [0x6a4424, 0x2c2420, 0x8a7a62, 0xb8945e, 0x4a3020, 0x9a8a78],
  Pants:  [0x34486a, 0x4a3422, 0x2a2a30, 0x7a6a4a, 0x564a3a],
  Hair:   [0x1a1410, 0x4a2a14, 0xb88a40, 0x8a8880, 0x6a2a10],
  Skin:   [0xe0a47c, 0xc88a60, 0xa86c44, 0x8a5838, 0xeab890, 0x6e462c],
  Hand:   [0x6a4422, 0x3a2a1c, 0x8a6434, 0],                                                        // 0: no gloves, bare hands
};
const pick = (list, r) => list[Math.floor(r() * list.length) % list.length];
function rng(seed){ let s = (seed * 2654435761) >>> 0 || 1; return () => ((s = (s * 1103515245 + 12345) >>> 0) / 4294967296); }

/* opts: {model (one of COWBOYS, else picked, or 'Baron'), seed, height,
   jacket (a colour: a player's), outlaw (bandana over the face, cartridge
   belt), ghost (an opacity: see-through)}. Null until the models are in. */
export function makeCowboy(opts){
  opts = opts || {};
  const r = rng(opts.seed == null ? Math.floor(Math.random() * 1e6) : opts.seed), name = opts.model || pick(COWBOYS, r), look = {};
  for(const k in PAL) look[k] = pick(PAL[k], r);
  if(opts.jacket != null) look.Jacket = look.Scarf = opts.jacket;
  if(!look.Hand) look.Hand = look.Skin;
  Object.assign(look, {Boots: 0x3a2216, Eye: 0x140c0a, Leather: 0x4a2c18, Brass: 0xd8a040, Mask: look.Scarf, Kit: 0x5a3820, Band: opts.jacket != null ? opts.jacket : 0x241610, Glint: 0xffffff});
  if(name === 'Baron') Object.assign(look, {Jacket: 0x5a2a70, Scarf: 0xd0a030, Hat: 0x1c1420, Pants: 0x2a2430, Hair: 0x2a1a14, Skin: 0xe0a47c, Hand: 0xe8e0d0});
  const g = West.person(name, opts.height || 1.8, Object.keys(PART).map(k => look[k]), opts.outlaw ? [] : [PART.Mask, PART.Kit], opts.ghost);
  if(!g) return null;
  const U = g.userData, bones = U.bones;
  U.look = look; U.flash = [U.mat]; U.hatColor = look.Hat; U.hand = bones.FistR || null;
  U.loseHat = () => { U.hide(PART.Hat, true); U.hide(PART.Band, true); };
  U.over = {};
  /* Bone overrides, set after every mixer update: {bone: [x, y, z]} in
     radians, absolute. Pass null to clear. */
  U.override = o => { U.over = o || {}; };
  U.update = dt => {
    U.mixer.update(dt);
    for(const k in U.over){ const b = bones[k]; if(b) b.rotation.set(U.over[k][0], U.over[k][1], U.over[k][2]); }
  };
  /* play a clip; once: stop at its last frame (SitDown) */
  U.pose = (clip, once, speed) => {
    const act = U.play(clip, speed);
    if(act){
      act.setLoop(once ? THREE.LoopOnce : THREE.LoopRepeat);
      act.clampWhenFinished = !!once;
      if(once && U.lastOnce !== clip){ act.reset().play(); U.lastOnce = clip; }
      if(!once) U.lastOnce = null;
    }
    return act;
  };
  U.pose('Idle');
  U.mixer.update(Math.random());
  return g;
}

/* Things to hold, put in the right fist (in the bone's own scale). */
export function holdInHand(g, obj, offset){
  const hand = g.userData.hand;
  if(!hand) return false;
  const s = 1 / g.userData.scale;
  obj.scale.multiplyScalar(s);
  if(offset) obj.position.copy(offset).multiplyScalar(s);
  hand.add(obj);
  return true;
}

const COATS = {
  bay:      {Main: 0x6e3c1e, Dark: 0x3a2012, Light: 0x8a5028, Hair: 0x16100c, Muzzle: 0x1e1410},
  chestnut: {Main: 0x8a4420, Dark: 0x5a2a14, Light: 0xa86034, Hair: 0x9a5a2c, Muzzle: 0x4a2a1c},
  black:    {Main: 0x2c2420, Dark: 0x181412, Light: 0x3c322c, Hair: 0x0e0c0c, Muzzle: 0x141010},
  palomino: {Main: 0xc09050, Dark: 0x8a6234, Light: 0xdab478, Hair: 0xe8dcc0, Muzzle: 0x5a4030},
  grey:     {Main: 0xa8a29a, Dark: 0x6e6a66, Light: 0xccc8c0, Hair: 0x55504c, Muzzle: 0x3a3634},
};
export const HORSES = Object.keys(COATS);
/* A horse of one of the coats, saddled for a rider or harnessed for the
   wagon. Gallops, walks or stands: userData.play. */
export function makeHorse(coat, height, saddled, blanket){
  const c = Object.assign({Hooves: 0x2e2620, EyeW: 0xd0d0d0, EyeB: 0x080606, Saddle: 0x5a3018, Blanket: blanket || 0x9a2a20, Harness: 0x2e1c12, Bridle: 0x2a1810, Brass: 0xd8a040}, COATS[coat] || COATS.bay), pal = Object.keys(COAT).map(k => c[k]);
  while(pal.length < 16) pal.push(0xffffff);
  const h = West.person('Horse', height, pal, saddled ? [COAT.Harness] : [COAT.Saddle, COAT.Blanket]);
  if(!h) return null;
  h.userData.play('Gallop', 1.1);
  h.userData.mixer.update(Math.random() * 2);
  h.userData.flash = [h.userData.mat];
  return h;
}
