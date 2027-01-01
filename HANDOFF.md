# Night Watch — handoff

A co-op space shooter where every phone is a window into one shared sky.
Players sit or lie on the floor, turn their phones in every direction to
find enemy ships, and hold a finger on the screen to shoot. A TV, if there
is one, shows the whole battle from behind the players for everyone else
in the room. Waves get harder; every fifth is a dreadnought. Score is per
player; the wave reached is the family's record.

Built from the request on 2026-10-30: "like the constellation app, but a
space shooter in a shared 3D space between phones ... aim by moving your
phone ... an option for one phone [or the TV] to give a view of the whole
battlefield". Then: full sphere ("people playing on the floor more than
just on the couch; trying to find the bad guys is part of the fun"), lock
on the TV or an agreed object, graphics as good as possible (not
Fire-Stick-bound), a full working game. Working title.

## Files

| File | What it is |
|---|---|
| `web/index.html` | The front page: a menu, Space or Bunker, play or show on a TV, print markers. |
| `web/space/`, `web/bunker/` | Each game's own link. A phone goes to `play.html?game=…`, a big screen to `tv.html?game=…` (`?tv=1` makes a phone or tablet the TV). |
| `web/party.html`, `web/gameday/` | The Game Day party printout: one QR code to `/gameday/?party=NAME`, which opens the Game Day Bunker in a fixed room with no codes and no markers. See "The party link" below. |
| `web/wsim.js`, `web/trail.js`, `web/wagon-phone.js`, `web/wagon-tv.js`, `web/wagon/` | The Wagon (cowboy game): its simulation, its renderer, its phone controls and TV view, its link. See "The Wagon" below. |
| `web/west.js`, `web/cowboys.js`, `web/wagon/` (`west.glb`, `land/`, `light/`, `tex/`), `tools/west/` | What the Wagon looks like: made in Blender, drawn cheaply. See "How the West is made". |
| `web/models/models.glb`, `models-src/`, `tools/bundle-models.mjs`, `web/models.js`, `web/cowboys.js`, `web/lib/loaders/`, `web/lib/utils/` | Quaternius's CC0 low-poly models, bundled into one file, and the loader; the cowboys. The Wagon's horses, revolver, cacti, rocks, dead trees, bones, crates and barrels. `ASSETS.md` lists every free pack the owner has in Google Drive and how to get the files. |
| `web/tv.html` | The TV. Hosts the room (or, with `?watch=CODE`, watches a phone's game), draws the battle, plays the music. `?game=` fixes the game. |
| `web/play.html` | The phone. Joins a room, or hosts one itself ("START A GAME ON THIS PHONE"). `?game=` fixes the game. |
| `web/markers/` | Printed markers, an option in both games: `kit.js` (the phone side), `markers.js` (find them), `room.js` (the survey, the boundary, finding yourself), `print.html`, `simcam.js` (a pretend camera for the checks). See "Printed markers" below. |
| `web/sim.js` | The space simulation. Pure, deterministic, no drawing. Used by the host and by `simcheck`. |
| `web/zsim.js` | The bunker (zombie mode) simulation, the same shape as `sim.js`. |
| `web/yard.js` | The bunker's renderer: the graveyard, the fence, the monsters, the guns. |
| `web/zombie-phone.js`, `web/zombie-tv.js` | The bunker's controls and overlay on a phone, and its view on the TV. `play.html` and `index.html` hand over to them in zombie mode. |
| `web/host.js` | Runs a room: the people, the 60 Hz clock, snapshots to every screen, which game (space or bunker). The TV and a hosting phone both use it. |
| `web/world.js` | The three.js renderer for both kinds of screen: sky, ships, effects, interpolation, the phone's aim pick. |
| `web/sound.js` | Synthesised effects (3D on phones) and the music player. |
| `web/net.js` | PeerJS (WebRTC) normally, BroadcastChannel with `?local=1`. Ported from Mission Control. |
| `web/qr.js` | QR encoder, copied from Mission Control. |
| `web/lib/` | three.js r170 and its bloom passes, vendored so the game does not depend on a CDN for its 3D. |
| `web/music/` | Rendered by `tools/music.py`. |
| `worker.js`, `wrangler.jsonc` | Serves `web/` and `/relay` (Cloudflare TURN), exactly as Mission Control. |
| `web/haunt/` | The Haunted House (AR with printed markers), shelved: still at `/haunt/`, linked from nowhere. See its section below. |
| `simcheck.mjs`, `netcheck.mjs`, `markcheck.mjs`, `hauntcheck.mjs` | The checks. `tools/art.mjs` draws the icons and link preview. |

## Playing alone

The front page is a menu. `/space/` and `/bunker/` send a phone straight to
`play.html` (a coarse pointer and a screen under 600 px; `?tv=1` keeps a
phone or tablet as the TV) and anything bigger to `tv.html`, with
`?game=` fixing the game: no game picker, and the host ignores requests to
switch (`createHost({mode})`). There, START A GAME ON THIS PHONE hosts on the phone itself
and READY (or START NOW) begins a solo game. The TV lobby says so, and
links a laptop to the same page.

## Playing it without phones

- `play.html?local=1`, START A GAME ON THIS PHONE: on a laptop there are no
  motion sensors, so it falls back to drag-to-look. **Space** fires, **M**
  fires a missile when locked, **F** resets front.
- `tv.html?local=1` plus `play.html?local=1#CODE` in other tabs of the
  same browser: a TV and phones with no internet. This is what `netcheck`
  drives.
- `?q=low` on either page: no bloom, fewer particles, smaller sky.

## Two games, one room

The game is **Space** or **Bunker**, picked in three places, all between
games only (the results screen has a LOBBY button to get back):
- the **TV lobby** (buttons, or keys 1 and 2) — before anybody has joined;
- the **phone's join screen**, before joining: START A GAME ON THIS PHONE
  uses it, and JOIN switches the TV's room to it — but only if it was
  actually tapped on that screen, so a late joiner does not flip everybody
  (remembered per phone as `nwatch_mode`);
- the **phone's lobby sheet** once in (`mode` message).
The host swaps `sim.js` for `zsim.js`, everybody keeps their colour, and
each game keeps its own music choice and record (`nwatch_save`: `mode`,
`themes`, `bests`). Every snapshot says which game it is (`s.mode`), and
the pages switch renderer when it changes: in bunker mode the space canvas
is hidden and `zombie-phone.js` / `zombie-tv.js` draw on their own.

## The shared sky (the idea everything rests on)

Everybody is at the centre of the world, the way a star map puts you at the
centre of the sky. A phone reports only which way it points, not where it
is — and that is fine, because enemies are 40 to 150 units out and the
players are a metre apart: everybody sees the same ship in the same
direction. One person can shout "behind us, high!" and everyone turns and
finds it.

Axes are three.js's: **y is up** (gravity, which every phone agrees on
without help) and **−z is FRONT**.

**Locking front.** A phone's sensor yaw means nothing (it is wherever the
phone was pointing when the sensor started). LOCK FRONT takes the phone's
current heading and turns the whole sky so that heading becomes −z
(`lockFront` in `play.html`: `yawQ` about y by `atan2(f.x, −f.z)`). With a
TV, everyone points at the TV; without one, the room agrees on a door or a
lamp. It refuses if the phone is pointing nearly straight up or down
(the heading is meaningless there).

**Drift.** Up and down never drift. Left and right come from the gyro and
drift a few degrees a minute on some phones. The cure is to lock again:
the ⌖ FRONT button is always on screen, the break between waves says so,
and the FRONT label on the phone's horizon makes drift visible (point at
the TV; if FRONT is not on it, re-lock).

**Orientation maths.** `deviceorientation` → quaternion exactly as three.js's
old DeviceOrientationControls did (Euler `beta, alpha, −gamma` in YXZ, a
−90° turn about x so the camera looks out of the back of the phone, then
the screen's own rotation). Smoothed with a slerp of 0.65 a frame.

**iOS** asks for motion permission once, and only from inside a tap: the
JOIN and START buttons call `DeviceOrientationEvent.requestPermission()`
before anything else. No events within 1.5 s (a laptop, a refusal) means
drag-to-look with a FIRE button.

**Rotation.** A phone pointed at the ceiling thinks it has been turned
sideways and flips the screen. On Android the page goes fullscreen and
locks portrait; iPhones cannot do that from a web page, so the lock screen
tells iPhone users to turn on Rotation Lock. **Untested on a real phone —
check this first.**

## The game

- **The station** is at the origin, a hull ball of radius 3, 100 hull.
  Bolts and torpedoes that reach it do damage; a wave cleared repairs 10.
- **Waves**: a budget spent on groups of 1–3 ships that arrive every few
  seconds, each from its own direction. Wave 1's first groups come from in
  front (easy to find); wave 2 stays above the floor; from wave 3 they come
  from anywhere on the sphere, including below. More players, bigger
  waves (`crowd = 0.7 + 0.3 × players`). A 9 s break between waves.
- **Enemies** (`TYPES` in `sim.js`):
  - **Dart** — wanders between waypoints 45–85 out, potshots.
  - **Raider** (wave 2+) — strafing runs past the station with a three-shot burst, then breaks away.
  - **Bomber** (wave 3+) — tough, stands off at ~80 and launches torpedoes.
  - **Torpedo** — heads straight in, speeding up. 12+ damage if it lands. The phone beeps from its direction and calls it out in words ("TORPEDO – behind left, low").
  - **Phantom** (wave 4+) — cloaked (a faint shimmer) except while charging a shot, just after, and when hit.
  - **Dreadnought** (every 5th wave) — parks ~115 out and orbits slowly; four turrets must die before its core's shield drops. Launches darts and torpedoes.
  - **Supply drone** — drifts past every 22–34 s; shoot it for hull repair, 10 s of rapid fire for everyone (no heat), or missiles refilled.
- **Laser**: hold a finger anywhere on the sky. 7 shots a second, heat 7 a
  shot, overheats at 100 and locks until it cools to 35.
- **Missiles**: hold the crosshair on one ship for 0.6 s to lock; the
  MISSILE button fires a homing missile (7 damage). Three, one back every
  12 s.
- **Score**: 10 a hit plus the kill's points. Results show score, kills,
  torpedoes stopped and accuracy, with awards (Top Gun, Sharpshooter,
  Torpedo Catcher, Giant Slayer).

## Who decides a hit

The host owns the gun: cadence, heat, damage. But a phone draws the world a
little in the past, so the phone says what its crosshair is on (`tg`, from
`world.pick`, which allows a cone that widens with distance), and the host
accepts it if that enemy is within 15° of the aim on the host's own copy —
else it casts its own ray (`resolveShot`). Co-op, so nobody is cheating;
the tolerance is about lag. The phone draws its own beam the instant the
trigger fires (predicting heat the same way the host does) and leaves the
host's verdict to the sparks and the score.

## Drawing it (`world.js`)

- **The sky is baked once**: an fbm shader (galaxy band with dust lanes,
  blue and violet clouds, the red nebula, the sun's glow) rendered into a
  cube map at start-up, so the phone pays nothing per frame for it. Stars
  are real points so they stay sharp. The **ringed planet** (front right,
  low), **sun** (behind left, high), **red nebula** (front left, high) and
  **moon** (behind right, low) are fixed landmarks for calling things out.
  A faint horizon with FRONT / RIGHT / BEHIND / LEFT, UP and DOWN.
- **Ships** are built from primitives (nose along +z), lit by the sun, a
  cool fill, the planet's bounce, and a brightened environment map. Every
  glowing part is a colour brighter than white, which is what the bloom
  catches.
- **Interpolation**: each thing is drawn at its last snapshot position plus
  velocity × age, eased towards that. No 100 ms buffer, so a phone's view
  is a frame or two behind the host, which keeps its picks honest.
- **Effects**: one pooled particle system (trails, sparks, explosions),
  camera-facing beams for lasers and bolts, flash sprites, shockwave rings,
  two pooled point lights. The station's shield ripples where it is hit
  (from inside, on a phone, only the ripple shows — kept small, or a hit
  straight ahead whites the view out).
- **The TV**: a camera drifting slowly behind and above the players, so left
  on the TV is left in the room. Range rings on the floor plane and a line
  from every ship down to it (height), the station with a turret per
  player, and each player's aim as a line in their colour. Ships are drawn
  3.4× bigger and bracketed.
- **The phone**: brackets round everything on screen (labelled for
  torpedoes and drones, health bars on the big ones), arrows at the edge for
  everything else (torpedoes bigger and pulsing), red arcs from the side a
  hit came from, the heat arc round the crosshair, the missile lock.
  Other players' aim shows as faint lines in their colour.
- **Adaptive**: a slow device lowers its pixel ratio in steps of 0.25, and
  drops the bloom as a last resort.

## Sound

Effects are synthesised (`sound.js`). On a phone they are HRTF-panned and
the listener turns with the phone, so an explosion behind you sounds
behind you — with headphones it is a real help finding things. Enemy shots
are sounded when a new bolt appears; torpedoes beep from where they are.

**Music** is Mission Control's pipeline: `tools/samples.py` fetches the
FluidR3 recordings, `tools/music.py` renders the notes written in it to
`web/music/*.mp3` with seamless loops. Pieces: **Night Watch** (D minor,
116 bpm, spiccato strings, horn tune, celesta stars, taiko — the main
theme), **Constellation** (E Lydian, 100 bpm, harp and celesta, flute,
pizzicato and timpani), **Red Shift** (C minor, 138 bpm, taiko, low brass
riff, trumpets), chosen from any phone in the lobby (it plays straight
away), plus **lobby** (A minor piano and celesta) and **boss** (F♯ minor,
140 bpm, limping low brass, choir). Cues: count, wave, clear, bosswarn,
victory, gameover, record, pickup.

Music plays on the TV. With no TV, on the hosting phone; other phones can
turn it on with ♪. A browser keeps a page silent until somebody touches
that device: the TV shows "tap this screen for sound" until it has had a
tap or a key (Mission Control's lesson).

## How each phone is connected

Asked for: "a small notification that tells you how players connected -
WiFi, or over Cloudflare". Each phone reads WebRTC's own statistics
(`NWNet.route` in `net.js`: the candidate pair the connection settled on)
1.5, 3, 4.5 s after joining and every 20 s after, and tells the host
(`net {k}`) when it changes:

- **📶 Wi-Fi** — both ends are addresses on the local network (`host`
  candidates, private or `.local` addresses): straight across the wifi.
- **🌐 Internet** — direct, but across the internet (a phone on mobile
  data, or a different network).
- **☁️ Cloudflare relay** — either end is a `relay` candidate: through
  the TURN relay in `worker.js` (only once its secrets are set).
- **📱 hosting** — the phone running the room itself.

The phone shows it beside its connection dot and as a toast when it
changes; the lobbies (TV and phone) show it on each player's chip, the TV
scoreboard beside each name, and the TV lobby sums it up ("Every phone is
on this Wi-Fi."). With `?local=1` there is no WebRTC, so nothing is shown.
Verified headless over real PeerJS (two pages on one machine: Wi-Fi); the
relay case cannot be tried until the TURN secrets exist.

## The phone ↔ host protocol (`PROTO` 1)

Phone → host: `hello {name, dev, proto, role: player|watch}`,
`in {a: [x,y,z], tg, f}` (aim, what the crosshair is on, trigger; every
50 ms and on change), `msl {tg}`, `ready {v}`, `go` (start now),
`again`, `theme {key}`, `ping` (a watching TV), `net {k}` (how it is connected).

Host → phone: `host {proto, min, tv, code}`, `you {id, c}` (your colour),
and `s` twenty times a second: phase, wave, hull, enemies (ten numbers
each: id, type, position, velocity, health %, and cloak / shield / crate
kind), bolts, missiles, players (aim, heat, missiles, score, kills, shots,
hits...), events since the last one (`zap`, `hit`, `boom`, `hull`, `torp`,
`wave`, `clear`, `boss`, `shield`, `pick`, `crate`, `msl`, `mhit`, `hot`,
`over`, `count`), and every second or on change `ro` (the room: code,
people, ready, theme, record).

A phone below the host's `min` reloads. Bump `PROTO` (in `sim.js`) and
`PROTO_MIN` (in `host.js`) together when a message changes shape.

Carried over from Mission Control: a phone silent for 6 s is away, gone
after 30 s, and one that comes back with the same device id gets its seat,
colour and score back. `?local=1` keeps a phone's identity per tab.

## Tuning (first build)

`node simcheck.mjs` plays whole games with computer gunners (turn rate,
reaction time and hand shake set to roughly a person's). They know where
everything is, which people will not — finding things is the game — so
real games will end sooner than this:

- One average gunner: about wave 5–9, ~4 minutes. Two: wave 10. Four:
  wave 10–15. The dreadnought waves (5, 10, 15, 20) are the walls.
- Waves take 30–45 s plus the 9 s break.

These are a starting point to retune after the first family game.

## The bunker (zombie mode)

Asked for on 2026-10-30: "using your living room like a bunker with
zombies coming from all sides (no up or down) ... controls for walking
around (forward, back, strafing) ... the bunker can be fairly small ... no
blood and gore ... several Halloween themed monsters ... if they get in, we
lose ... health indicators on the different sections they attack ...
switch between weapons that all have their strengths and weaknesses. A
sniper rifle that can zoom in, a shotgun and a pistol." No ammunition
(asked). AR was discussed and deliberately left out for now: a phone can
only know where it is in a room through the camera (ARCore/ARKit), and
iPhone browsers — Chrome included, which is Safari underneath — have no
web AR.

**The place.** A 9 m square wooden bunker in a graveyard at night (moon,
fog, gravestones, dead trees, jack-o'-lanterns, mist, wisps). Its fence is
**eight sections**, two to a side, named for the room: front left, front
right, right front, right back, back right, back left, left back, left
front (`SECTIONS` in `zsim.js`). Each has 100 health, shown as a bar over
it, as planks falling off (one per 25), a red glow when it is down, its
colour on the phone's minimap and its name on the TV.

**Moving.** The phone still looks by turning (same LOCK FRONT, same shared
frame — the TV is front). A floating stick under the left thumb walks you,
relative to where the phone points: up is forward, sideways strafes
(3.2 m/s; a third of that zoomed in). The phone is trusted with its own
position (no lag on your own feet) and the host clamps it inside. Laptops:
WASD, drag to look, Space fires, 1/2/3 guns, Z zoom, R repair.

**Monsters** (`MONSTERS`), all walking across the field from every
direction to the section nearest where they came from:
- **Pumpkinhead** — a scarecrow with a carved, glowing pumpkin head. The basic one.
- **Skeleton** — fast and fragile, jaw chattering.
- **Bat** (wave 2+) — come five at a time, flitting, nibbling the fence. The shotgun's job.
- **Ghost** (wave 3+) — floats straight *through* the fence, slowly. Must be shot before it is inside.
- **Brute** (wave 4+) — a big green stitched-together monster; slow, 18 health, hits the fence hardest, cannot be knocked back.
- **The Witch** (every 5th wave) — circles on her broom, drops **pumpkin bombs** on the weakest section near her (shootable on the way down; 25 to that section and 8 to each neighbour) and raises skeletons.

At its section a monster batters it; once it is broken (0) monsters
**climb through** (2.2 s, longer for the brute) and **the first one inside
ends the game** ("A skeleton got in through the front left wall on wave
6"). Repairing a broken section under a climber pushes it back out.
Shooting one off the wall mid-climb is a "save".

**Guns** (`WEAPONS`) — no ammo; each is held back by rate, spread and reach:
- **Pistol**: 3.5 shots/s, 1 damage, accurate, 60 m. The all-rounder.
- **Shotgun**: 8 pellets in a 7° cone every 0.85 s, damage falls off to
  nothing by 20 m, knocks things back. Murderous close, useless far.
- **Sniper**: one shot every 1.25 s, 7 damage, goes through three in a
  line, 140 m, a little spread unless **zoomed** (14° field of view, a
  scope overlay, slow walking).
Shots are resolved like space (the phone's pick, trusted within ~10°, else
the host's own rays from the player's eye). The phone draws its tracers
and muzzle flash the moment it fires.

**Repair.** Within 1.7 m of a damaged section a big HOLD TO REPAIR button
appears: 24 health a second, no shooting while hammering. A cleared wave
gives every section 20. Results credit it ("Carpenter").

**On the phone**: three gun buttons at the top, ZOOM for the sniper, the
minimap (FRONT up, sections coloured by health, everybody, monsters) top
right, arrows at the screen edge for anything at the fence or a ghost
close in (red and pulsing when it is climbing in), hit markers, a
reload ring for the slow guns. A **torch** on every phone lights what you
point at — the fence and monsters are dark otherwise. Callouts for weak
and broken walls, climbers, bombs, the witch.

**On the TV**: the bunker from behind and above (left is left in the
room), section names over their bars, rings round anything climbing in,
each player as a figure in their colour, the scoreboard showing each
player's gun or the wall they are fixing.

**Sound**: three guns, groans, rattling bones, ghostly "wooo", bat
squeaks, the witch's cackle, thuds on the fence, cracking planks, a bomb's
whistle, hammering — placed around the listener, who walks with the
player. Music (same pipeline, new instruments fetched by `samples.py`:
church organ, xylophone, harpsichord, bassoon, oboe, tubular bells, music
box): **Danse of the Dead** (D minor waltz, 168 bpm — xylophone,
harpsichord, pizzicato, bassoon, organ), **Hollow Hill** (E minor, 92 bpm —
music box, taiko heartbeat, bells, oboe, choir), lobby **zlobby** (music
box), the witch's **witchboss** (G minor, 3/4 at 180), cues **zwave**
(a bell tolls), **zclear**, **witchwarn**, **zover**.

**Tuning** (`simcheck`, computer defenders who see all round at once —
people have to turn round, so real games will be shorter): one average
defender ~wave 6–10, two ~11–13, four ~13–14; waves 40–60 s; walls get
broken a few times a game; brutes and bats end most games. Four people
get proportionally more monsters (`crowd = 0.55 + 0.45 × players`).

**Protocol additions**: phone → host `in {a, tg, f, w, x, z, r, zm}` (aim,
pick, trigger, gun, position, repair, zoom), `mode {key}`, `lobby`. Host →
phone `s` in bunker mode carries `sec` (eight healths, −1 broken), `hit`
(which sections are being hit), `m` (11 numbers a monster: id, type, x, y,
z, facing, health %, state, section, vx, vz), `pl` (with x, z, gun, repair,
zoom), `why` (what got in, where) and events `shot`, `hit`, `poof`, `weak`,
`broken`, `fixed`, `climb`, `bomb`, `blast`, `witch`, `summon`,
`witchdown`, plus the shared `wave`, `clear`, `count`, `over`.

## The Bunker's Game Day look (BYU vs Utah, `web/gameday.js`)

Asked for 2026-11-03, for a BYU-Utah party: a toggle that themes the
Bunker - every monster something Utah football, the witch as Swoop (the
red-tailed hawk), and the guns firing miniature BYU players or Cosmo. Only
the look changes; every rule is the same.

- **The toggle** is the room's (`{t: 'look', key: 'halloween'|'gameday'}`,
  kept by the host as `nwatch_save.look`, shown in `room.look`): the phone
  lobby's "Look" row and the TV lobby's (Bunker only). It can change any
  time; every screen follows the next room message (`Yard.setLook`, which
  drops the monster meshes so they are rebuilt in the new look).
- **The monsters** (`buildGameDayMonster`, same rigs as `yard.js`'s:
  legL/legR/armL/armR/head, facing +z): pumpkinhead -> Utah lineman (#7x,
  wide), skeleton -> Utah receiver (carries a ball), brute -> Utah nose
  tackle (#99, 2.6 m), ghost -> a giant red foam finger ("#1 UTES") that
  drifts through the fence, bat -> flying footballs with red wings, witch ->
  Swoop, pumpkin bomb -> a red football bomb. Jerseys are canvas textures
  (number front and back, sleeve stripes), Utah helmets carry the
  interlocking UU.
- **Swoop and Cosmo from their photos** (swoop.utah.edu; Deseret News,
  2026-11): Swoop is a *brown* hawk mascot - rust-brown feathered head and
  wings, a big open gold beak with a dark tip and a red mouth, gold round
  the eyes, a white ruff, Utah's red No. 96 with white pants and gloves;
  flying, he dives belly-down so the 96 faces the players below. Cosmo is
  golden-tan and shaggy with a big cream muzzle and beard, white bushy
  brows over squinting eyes, a pink nose, round ears, navy No. 00 with
  white sleeve stripes, blue pants, white gloves.
- **The shots**: the guns are t-shirt cannons (`buildCannon`: navy
  barrels with a white stripe, a flared silver mouth with a rolled shirt
  in it; one barrel, three for the O-LINE, a long one with a scope for
  COSMO). Every tracer also launches a miniature (`launchMini`): a BYU
  player flying Superman-style (PLAYER, O-LINE - a spread of them), or
  Cosmo (COSMO). They fly tipped up 45 degrees off their line, with a
  wobble and no roll, so from behind the cannon you see the jersey and the
  face, not the shoes; 26-40 m/s (the hit is still decided at once).
- **Friends** are BYU players (number by colour, helmet stripe in their
  colour) holding a t-shirt cannon (`buildByuAvatar`). A knocked-out monster bursts into blue,
  white and yellow confetti instead of Halloween sweets.
- **On a phone the fence is waist-high and see-through** (all looks; the
  TV keeps it tall and solid), and each section's health bar is painted on
  the ground just inside it instead of floating at eye height.
- **The yard**: a striped football field with yard lines every 5 yards,
  COUGARS and UTES painted in the end zones, goal posts, four floodlight
  towers, a floodlight; the graveyard (gravestones, trees, jack-o'-lanterns,
  wisps, mist) hidden; the fence painted BYU blue.
- **The words**: "SWOOP!", "Football bomb", "Swoop calls in receivers",
  the guns relabelled PLAYER / O-LINE / COSMO, results naming the Utah
  monster that got in.
- **Who plays music**: the TV, or the phone running the game (the first
  in); other phones play their sound effects but no music or cues (phones
  cannot keep music in step), unless somebody turns ♪ back on.
- **The music** (`tools/music.py`, mode `gameday`): two pieces to pick in
  the lobby, Pep Band (a B-flat march: trumpets, trombone and horn
  off-beats, tuba, a snare cadence, glockenspiel) and Drumline (F minor,
  snares and bass drums with brass shouting back); `globby` (the stadium
  organ before kick-off); `swoopboss` (D minor brass and timpani while
  Swoop is up); cues `gwave` ("Charge!", the stadium bugle call), `gclear`
  (a touchdown fanfare), `swoopwarn`, `gover` (the sad trombone).
  `SND.pick(kind, phase, theme, picked, boss)` chooses for both pages.
  **A real fight song** is not made here (and not transcribed - it is
  somebody's): put a recording at `web/music/fightsong.mp3`, run
  `python3 tools/music.py gclear` (which lists it in music.json), and it
  plays in place of the fanfare when a Game Day wave is cleared. Trim it
  to the bit you want first (ffmpeg -ss/-t); a cue ducks the music for its
  length.
- `node tools/lookshots.mjs gameday` puts the monsters, the minis, a phone
  and a TV mid-game (and a Swoop wave) in `shots/look-gameday-*.png`;
  `tools/gallery.html` is the portrait page it uses.

### The party link (`party.html`, `/gameday/?party=NAME`)

For the game-day party: a printed QR code and nothing to type. `party.html`
prints one page (party name kept in localStorage, editable; anyone using the
same name lands in the same game, so it is GAMEDAY + four random letters).
`/gameday/` sends a phone to `play.html?game=zombie&party=NAME`, a big screen
to `tv.html?...&tv=1`. Both use the fixed PeerJS id `party-NAME`:

- The first device in hosts it (`createHost({code: 'party-NAME'})`), and
  sets the look to Game Day and markers to Off (`setLook`, `setMarkers`,
  sent again by each new host so a stale saved setting can't win).
- A phone joins first; a room nobody holds (`peer-unavailable` or a 9 s
  timeout) is hosted by this phone. Two at once: the loser gets `taken`
  (`onTaken`) and joins the winner.
- The phone running it leaves: the others reconnect, fail twice, and the
  first to try hosts afresh (a new game from the lobby - the old game is
  not carried over).
- A TV opening the link hosts if it is first (best: it plays the music); if
  a phone already runs it, the TV watches that game, and takes over when
  that phone goes.
- Party pages hide the code box, "start a game on this phone", the look and
  the marker rows. LOCK FRONT is the only setup.
- `node partycheck.mjs` runs all of this over `?local=1`.

## The Wagon (`web/wsim.js`, `/wagon/`)

Asked for 2026-11-19: "a cowboy one. Everyone sits in a line on the floor,
and marks what position they are in before starting. We're on a wagon
defending it from bandits ... a canyon ... the music should feel like an
old western and everyone has revolvers ... enemies other than hiding behind
rocks or riding up on horses? Does anything flying make sense?"

**The idea.** The patch of floor the room sits on, facing the TV, *is* the
wagon's bed. Seats are a grid **three across and four deep** (asked for
2026-11-19: "both vertically and horizontally ... up to a 3x4 grid"):
seat 1 front left as the room faces the TV, 3 front right, 4 second-row
left ... 12 back right (`seatPos`, `seatName` - "back middle"). The lobby
shows the grid with the TV at the top; each phone taps the spot it is
sitting in (`{t: 'seat', i}`, between games only; taking a taken spot
swaps). Seats are placed for real, 0.8 m apart across and 1.1 m front to
back (rows at z = -1.75, -0.65, 0.45, 1.55), so somebody behind you on
the floor is behind you on the wagon, and a rider on the left is nearer
whoever sits on the left. The cargo and the gold ride behind the back row
(the bed runs to z = 3.4), which is where the vultures dive. Friends are
drawn see-through on a phone, each on a flour sack; empty spots are bare
boards so the view is clear. Setup is LOCK FRONT, as always (no markers:
everybody sits still). Nobody walks.

**The wagon stands still; the West goes by** at 9 m/s (`SPEED`). The
simulation moves everything that belongs to the ground (rocks, crates)
towards +z at that speed; `trail.js` scrolls its scenery the same way
(strips of props and 40 m canyon-wall segments that wrap round) and the
ground and road textures, so a bandit's rock stays put on the ground.

**Stages** (`STAGES`), one a wave, then round again at dusk, harder:
1. **Dusty Flats** - riders on the open plain, tumbleweeds.
2. **Red Rock Canyon** - bandits behind boulders and up on the rim, dynamite throwers.
3. **Vulture Gulch** - vultures circling overhead that dive for the cargo.
4. **The Old Mine** - a timbered tunnel, dark but for lanterns: bat swarms, bandits in mine carts on rails alongside.
5. **Hangman's Gorge** - a trestle bridge over a river far below: rope bandits swing onto the wagon from sandstone pillars beside it, cliff throwers, vultures.
6. **Outlaw's Pass** - sunset, the boss: **the Balloon Baron** in a patched hot-air balloon, dropping dynamite, his gang swinging down from the basket on ropes. Torn at 2/3 and 1/3.

Between stages the wagon **pulls up and waits** (`S.hold`): the horses
stand, the next stage's scenery comes up, every gun is loaded again, and
nothing happens until somebody taps **RIDE ON** on a phone (`{t:'next'}`,
or Enter on the TV / a keyboard phone) - then a 4 s count (`BREAK_TIME`)
and the next stage. `wsim.next(S, id)` does it; the computer players in
`simcheck` ride on after 3 s. Every stage also has a supply crate or two
by the trail: shoot it, +15 to the wagon (a cleared stage gives +20).

**Trouble** (`ENEMIES`): **riders** gallop up beside the wagon, keep pace
and fire (a glint as they aim), and jump aboard if left alone ~15 s;
**bandits** behind rocks pop up, aim (glint), fire and duck - only
hittable while up; **dynamite** is thrown (or dropped by the Baron) in an
arc and can be shot out of the air; **vultures** circle then dive and peck;
**bats** flutter down the mine; **carts** keep pace on the mine rails and
fire; **rope bandits** swing in from rock pillars (or the Baron's basket) and land on the wagon. Anybody aboard
hurts the wagon steadily until shot off. The wagon has 100 health; at 0
the gang gets the gold.

**Guns** (`GUNS`, the player's `w`; `GUN` is the revolver). The
**revolver**: six shots, 2 damage, 90 m. The **sawed-off shotgun** (the
SWAP button above RELOAD, or Q/E): two shells, eight pellets of 1.7
damage in a wide cone, falling off past 30 m and gone at 40 - one blast
drops most things close up, but it reloads slower (1.9 s). The host
keeps each gun's rounds (`p.bag`), so swapping back finds the revolver as
it was left; no swapping mid-reload. **Headshots** (revolver only): a ray
through the head sphere (`headOf`, `HEAD_R` 0.3) kills anything with a
head in one shot, +50 score, a `headshot` event (HEADSHOT! on the
shooter's phone, the hat flies); two or more earns the *Dead Shot* award.
The Balloon Baron's balloon has 80 health to suit.

A tap is one shot (it
fires on the press itself, so a quick tap is never lost to a slow frame);
held, it fans the hammer at ~3/s. The phone counts its shots (`in.sh`) and
the host fires once per new count, so the host fires exactly what the
phone showed. Reload: **flick the phone** (`devicemotion` rotation rate
over 560°/s), the cylinder button, or R; an empty gun reloads itself
after 1.6 s. The phone defers to the host's count (`pl.am`) whenever it
has not just fired.

**On the phone**: the revolver in hand (it flips up and the cylinder spins
to reload), the cylinder on the RELOAD button (brass = loaded, red and
pulsing when empty), the wagon's health and the stage at the top, arrows
at the edge for anything close or dangerous (red for dynamite, anybody
aiming, aboard, diving), red arcs for where the wagon was hit from,
callouts ("DYNAMITE - ahead left - shoot it!"). Friends on the wagon are
drawn see-through on a phone (they are right beside you).

**On the TV**: over the wagon from behind and above, everybody in their
spots in their colour, rings round anything urgent, the Baron's health,
the wagon's health and the stage at the bottom, each player's spot
("second left") and bullets on the scoreboard.

**Sound**: the revolver is a shot made once into a buffer (`gunshot` in
sound.js, three variations): a millisecond edge and a ~10 ms crack, a
blast and a falling 255 -> 95 Hz boom gone in a tenth of a second (nothing
below ~100 Hz: phone speakers do not play it), canyon echoes 20-30 dB down
and a short rumble - it used to be steady noise, which sounded like a
hiss. Outlaws' shots are the same, further off (duller, more echo); the
Bunker's pistol and shotgun use it too, pitched up and down. Also: outlaws' shots with ricochets, the
cylinder spin and the hammer cocking, fuse hiss, blasts, hooves, a
"yee-haw" yell, vulture screech, the balloon's burner, cloth ripping.
**Music** (new instruments in `samples.py`: steel and nylon guitar,
harmonica, banjo, whistle, fiddle, honky-tonk piano, woodblock): **Dust
Devil** (A minor gallop, 150 bpm: trumpet, strummed guitar on the gallop,
woodblock hooves), **Lonesome Mesa** (D minor, 76: whistle over nylon
guitar), **Saloon Shuffle** (G, 138: honky-tonk piano, banjo, fiddle),
lobby **wlobby** (campfire guitar and harmonica), **baronboss** (D minor
showdown, 160), cues **wwave** (a bugle call over the gallop), **wclear**
("shave and a haircut" on the honky-tonk), **baronwarn**, **wover** (a
sliding harmonica).

**Tuning** (`simcheck`, computer gunslingers who see all round and tap ~4
shots a second, aiming at the body): one average ~stage 5, two ~6, four ~7, two good ~8;
stages ~50-70 s. The Pass (wave 6) is where most average games end;
good players get past the Baron.

**Protocol additions**: phone -> host `in {a, tg, sh, rl, w}` (aim, pick,
shot count, reload, gun), `seat {i}`, `next` (ride on). Host -> phone `s` in wagon mode carries
`hp`, `sg` (stage), `dist`, `hold`, `m` (11 numbers a foe: id, type, x, y, z,
facing, health %, state, aux - a progress % plus 1000 if on the left - vx,
vz), `pl` (seat, rk, am, rl, w, hd - headshots) and events `shot` (one per pellet; the 12th number is the gun), `headshot`, `rideon`, `hit`, `poof`, `bang`,
`ouch`, `toss`, `blast`, `dive`, `swing`, `aboard`, `supplies`, `baron`,
`crew`, `torn`, `barondown`, `loaded`.

**Screenshots**: `node tools/wagonshots.mjs` puts every stage from a seat
and from the TV, the outlaws lined up and the Baron in
`shots/wagon-*.png` (`tools/wagongallery.html` runs the simulation in the
page, no host).

**How the West is made** (2027-01-01: "use blender and my free asset
repository to give the cowboy wagon ride game a visual overhaul ... but
don't let framerate suffer or my devices overheat"). Everything in the
Wagon now comes out of Blender, by scripts in `tools/west/`; nothing in
`web/wagon/` is edited by hand.

- **The land is not lit by the phone.** Each stage is one piece of land
  that joins up with itself (120 m; the mine 40 m). Cycles works out its sun,
  shade and bounced light once, into a picture (`web/wagon/light/STAGE.webp`)
  for the ground and walls and into the corners' colours (as square roots)
  for boulders, plants and timber. `west.js` draws it with unlit materials:
  baked light x a grain picture (`tex/sand|rock|wood.webp`, evened out to an
  average of a half, so the land's own colour shows).
- **One lamp.** Only what moves is lit as it goes: a sun, the sky, and ONE
  point light (`trail.js` `this.glow`: a blast, or the nearest mine lantern).
  There used to be seven and a spotlight, all at zero most of the time, and
  every pixel paid for all of them. Never add a second; use a glow sprite.
- **No bloom** in this game: glows are sprites, edges are the screen's own
  anti-aliasing. Smoke and dust are one draw (`Dust`), shadows under things
  one draw (`Blobs`).
- **Few draws.** `slice()` cuts the land into 40 m lengths so the ones out of
  sight are skipped; grass and sage (`small`) only show near by. A person or
  a horse is one mesh and one draw: a corner's colour holds its shade and
  *which part it is*, and `personMat` looks that part up in the person's own
  palette of 16. `hide` folds a part away (a shot-off hat, a player's
  missing bandana, harness or saddle).
- **The sun must agree**: `SETS` in `west.js` and `P` in `land.py` each hold
  a stage's sun direction. Change one, change both, and bake again.
- At dusk (second lap) the baked light is dimmed and reddened (`landTint`);
  its shadows stay where they were.
- The rim is level at `walls + 0.4` because the sim stands bandits there.
  Nothing tall goes between 4 and 11 m from the trail, where riders ride and
  bandits hide.
- On the TV the mine is seen from inside the tunnel, lower than elsewhere.

People and horses are still Quaternius's (FreeAssets), dressed by
`people.py`: hats, bandanas and cartridge belts for outlaws, gun belts,
boots, gloves; saddles for riders, harness for the team. The Baron is his
OldClassy_Male. Animations kept: Idle, Punch, Jump, SitDown; the horse's
Idle, Walk, Gallop. Poses no clip has are bone overrides after the mixer
(`cowboys.js`). A player's colour is on their shirt, scarf and hatband.

**What it costs**: 58-122 draws (it was 200-770) and 90,000-155,000
triangles (it was 70,000-145,000). Drawn in software at a phone's 1.5x with
everything on, a phone's frame takes 12-23% less time than before; the TV's
is 9-19% less on four stages and 3-18% more on the flats and the gorge. Not yet timed
on a real phone. `tools/west/cost.mjs` holds the budget.

**Loading**: `west.glb` (1.2 MB) and the first stage, then the other stages
one at a time in the background. Until then, and if a file never comes,
`trail.js` draws its plain home-made figures on a plain desert.

**Building it again** (about 15 minutes on 4 cores, nearly all of it light):

    python3 -m venv ENV && ENV/bin/pip install bpy pillow numpy scipy pyoidn
    cd tools/west
    python3 fetch.py PH                                  # Poly Haven, ~15 MB, not kept here
    python textures.py PH FREEASSETS ../../web/wagon/tex
    python bits.py ../../web/wagon/tex                   # metal and wood reflections, the WANTED bill
    python sky.py PH ../../web/wagon/tex --clouds --far flats,canyon,gulch,gorge,pass
    python land.py STAGE PH FREEASSETS OUT --samples 64  # each stage, 2-4 min; --look for quick pictures
    python people.py FREEASSETS OUT NAME                 # Cowboy_Male Cowboy_Female Cowboy_Hair Baron Horse
    python props.py OUT                                  # wagon, guns, birds, balloon ... (seconds; --look NAME,..)
    python pack_light.py OUT ../../web/wagon/light flats canyon gulch mine gorge pass
    cd ../.. && npm install && node tools/west/pack.mjs OUT

(`python` is ENV's.) Traps met on the way: light is baked on the side a face
points to, so a wall facing away comes out black (`facing()` checks); things
built of boards that touch bake black at the corners, so `props.py` works
out its own soft shade; Blender's "recalculate normals" turns loose faces
over at random.

The older bundle (`web/models/models.glb`, `models-src/`, `models.js`,
`tools/bundle-models.mjs`) is no longer used by any game.

**Nothing hanging by the neck** (asked 2026-11-19): swinging in on ropes is
fun and stays, but no gallows, no noose, no imagery of anybody hanging by
the neck, ever. So a rope bandit holds his rope in **both hands above his
head**; it runs from his hands up to an overhanging arm of rock on his
pillar (`ropePillar`) or to the Baron's basket; waiting, he *stands* on the
pillar top. (The first version had them dangling under gallows posts - it
looked like a hanging.) The level name may say "Hangman's"; nothing on
screen may look like one.

**Host fix found on the way**: a phone that went quiet for 6 s in the
lobby was dropped and, coming back, could be given a different colour
without being told - it then read somebody else's player (the wrong
bullets, the wrong score). The host now says `you` again on every return.

## Not cooking the phone (`web/power.js`)

Asked 2026-11-19: "my phone gets really warm". All three renderers
(world.js, yard.js, trail.js) register with `power.js`:
- **Resolution**: a phone draws at most 1.5x its CSS pixels (it was 2x; a
  TV may still do 2x). Each renderer still steps down by itself when
  frames run slow (`adaptDpr`), judged against the frame rate it is meant
  to keep (`budget`), so a deliberate cap is not taken for a slow phone.
- **Frame rate**: play.html draws at most 60 fps (120 Hz phones would
  otherwise draw 120), and 20 while the join screen, lobby, results or
  LOCK FRONT cover it.
- **Battery saver** (the lobby's switch, `nwatch_saver` on the phone): 30
  fps, 1x, no bloom. The TV page never saves - it is plugged in.
The camera (printed markers) and the sensors are untouched by the cap.

## The page must never zoom

Reported from Brave: a player got zoomed in during the bunker and could not
get back out. The viewport tag says `user-scalable=no`, but browsers may
ignore it (Brave or Safari on an iPhone; Brave/Chrome on Android with
"force enable zoom"), and the bunker is played with two thumbs at once -
which is a pinch. A script at the top of `play.html` cancels two-finger
`touchmove`/`touchstart`, Safari's `gesture*` events and double-taps, and
if `visualViewport.scale` still goes above 1 it rewrites the viewport tag,
which snaps the page back. Pointer events (what the game reads) arrive
before touch events and are not affected: checked with real multi-touch
from Chromium's DevTools protocol, walking and firing at once (with
`NW_TEST.sensors()` standing in for motion sensors). The sniper's button
reads "✕ UNZOOM" while the scope is up.

## AR Bunker (shelved): our own camera tracker

Superseded by the Haunted House (below), which uses printed markers
instead. Kept because it works in places and taught a lot; nothing in the
game loads it except `haunt/simcam.js`, which borrows its pretend room.

Asked for: monsters anchored in the real room so they do not slide as you
walk, the map shared between phones, no TV and no printed marker, and no
third-party tracking code ("let's write it ourselves"), one phone first.
Nothing of it is in the game yet; the tracker and a test page are.

**`web/ar/track.js`** - the tracker, all our own code. The idea that makes
it small: the motion sensors already give the phone's rotation, so the
camera only has to give its position.
- FAST corners, remembered as raw 17x17 snapshots (and half-size), so a
  template can be made at any scale: walking up to something makes it
  bigger, and matching an old small patch makes it slip.
- Each frame every landmark that should be on screen is looked for near
  where the sensor rotation and the predicted position put it (normalised
  cross-correlation, coarse then fine, sub-pixel), with a uniqueness test:
  on a repeating pattern (floorboards) the runner-up is nearly as good and
  the match is thrown away.
- Position: RANSAC on pairs of rays (two landmarks fix the position when
  the rotation is known), then Gauss-Newton on reprojection error over
  position, a small rotation correction and the focal length.
- **The floor gives the scale.** The phone is held at chest height
  (`eye`, 1.35 m) and gravity says which way is down, so a corner seen
  steeply below the horizon is put on the floor at once, in metres. These
  are on probation until the phone has moved: a real floor point turns up
  where the floor says; a table top does not, and becomes an ordinary
  corner.
- Other corners are followed until seen from far enough apart (4 degrees,
  22 cm), and all the sightings must agree, before becoming landmarks.
- **Bundle adjustment:** a sliding window of ten keyframes (every 15 cm,
  12 degrees or second); their positions and every landmark they saw are
  adjusted together. Rotations come from the sensors, so it is three
  numbers a camera and three a landmark, the cameras' system reduced with
  the Schur complement. Floor landmarks are pulled gently to y = 0.
- Learnt as it goes: the sensors' steady rotation error (while still),
  their timing relative to the camera (while turning), the lens.
- Lost (nothing agrees): hold still; look for landmarks by appearance alone
  (relocate); after 0.6 s carry on with new landmarks from where it is, and
  every 20 frames try to snap back on to old landmarks (reanchor).
- The accelerometer, if given (world frame, gravity out), carries the
  position between frames.

**`trackcheck.mjs`** - the tracker against the truth: a pretend living room
(`web/ar/fakeroom.js`) drawn in headless Chromium, walked through with
sensors that are late, noisy and drifting and a lens 8% misjudged. Two
walks: the game's (stand, scan by turning while stepping in a small circle,
walk to the front window, to the left window, back) and a hard one (brisk,
looking all over). `IDEAL=1`, `WALK=game`, `AUDIT=1` (each landmark checked
against the real room surface), `DBG=1 T0= T1=`, `VERBOSE=1`, `SHOT=1`.

**First real phone test (an iPhone, a carpeted room, 2026-10-31):** 30 fps
with the tracker taking 9 ms a frame; ~640 landmarks, ~90 agreeing; it
learnt the lens (270 px at 240x320) and that the camera runs ~40 ms behind
the sensors. The pumpkin stayed put walking slowly round it, but **moved
after turning away and back.** Cause: drifted a little while facing away,
then the old landmarks were not found where it looked and, after ten
misses, were thrown away. Fixed: landmarks coming back into view after a
while are searched for further and not held to account straight away, and
a confirmed, often-seen landmark survives a long run of misses. In the
pretend room a point pinned before turning all the way round and back now
moves ~4 cm (it is a check in `trackcheck`).

**Walls, like the floor.** Play is mostly looking at walls, and painted
walls have few corners. Upright planes are fitted to the confirmed
landmarks (`findWalls`, RANSAC on pairs, up to six, each with its extent),
and a new corner on a known wall is placed on it at once (`wallHit`) - on
probation, like floor guesses, since a chair in front of a wall is not on
it. When short of corners the FAST threshold drops (16 to 9). The test page
draws found walls as faint blue grids. `trackcheck` has a plain-painted
room (`plain=1`).

**Steady mode (the test page's default; the plan for AR Bunker).** Asked
for after the first tests ("maybe we're expecting too much from the camera
- the monsters stay put really well with just rotation"). With the camera
feed behind the monsters every error shows, so: turning comes from the
motion sensors alone, with only the slow learnt corrections
(`sensorRotation()`: steady error and timing, no frame-by-frame nudge);
position follows the tracker only while it is sure (tracking, 20+
agreeing), glides there at most walking pace with a 1 cm dead band, and
holds still otherwise (the bar says HOLDING). In the pretend room the
biggest single-frame jump goes from 60-80 cm (raw) to 6 cm; `trackcheck`
checks it stays under 8 cm. STEADY on the test page switches back to raw
for comparison.

**Where it stands (honestly):** standing, scanning and walking to the first
window track to within roughly 10 to 50 cm in the pretend room; longer walks
drift by a metre or more and do not always snap back; with the sensors'
timing off by 50 ms it is worse. `trackcheck` does not pass all its bounds
yet - it is a progress report, not a gate. Runs are repeatable (seeded).

**`web/artest.html`** - try it on a phone: the camera, the tracked points as
dots, a pumpkin pinned on the floor two metres ahead (or where you tap
PLACE), and the numbers (state, landmarks, position, frame rate, tracker
time, learnt sensor timing and lens). Not linked from the game. The real
room will say more than the pretend one: lighting, blur, real sensors.

After the second phone test ("the blue walls didn't stay put very well and
the pumpkin still moved around if you turned your back") the camera-only
approach was set aside for printed markers: the Haunted House.

## Printed markers (Space and the Bunker, `web/markers/`)

Asked for (2026-11-02), after the Haunted House's AR test ("the windows
would noticeably snap into place ... the boards were very much in the way
... I couldn't peek out around the windows"): drop AR, and use the printed
markers as an option in the normal games, so nobody needs the stick and
everybody faces the same way. Separate links for Space and the Bunker,
markers optional in both, "Off" exactly the game as before; no camera
fade-in; in Space the camera only between waves; several markers so nobody
has to turn to the front; a boundary drawn on the floor, Quest-style,
instead of markers as walls; position corrections glide gently.

**The lobby setting** (`{t: 'markers', mode}`, kept by the host per game in
`nwatch_save.mk`, shown in `room.mk`):
- **Off** - LOCK FRONT and (Bunker) the stick, as always.
- **Face the same way** - the camera looks for markers in the lobby, the
  countdown and between waves, and is switched off during a wave (the
  battery). Any marker in view gives the room's yaw (`kit.yaw()`), which
  replaces LOCK FRONT; the lock screen closes itself the first time
  ("Squared up from the markers"). The Bunker's stick still walks.
- **Walk the room** (Bunker only) - the camera is on all the time at
  640x480, 15 fps, looked at about eight times a second and never shown.
  The phone's position in the room is its position in the bunker
  (`kit.pos()`, null when unknown - then the stick walks). The bunker is the
  shape drawn on the floor.

**Setting up** (`kit.startSetup`, one phone for everybody; the layout goes to
the host as `{t: 'layout', L}`, which keeps it, sends it to every phone that
joins and to the TV): (1) point at FRONT, tap LOCK - the room's frame is
this phone's sensors turned so that is -z; (2) stand in the middle and
turn slowly round until every marker is ticked (`Survey.buildMarkers`:
markers at any angle - a couch back is fine - plus the focal length
self-calibration); (3) for walking, the corners: aim the cross at the floor
and tap CORNER (the floor point is the phone's position plus its pointing
ray down to y = 0; it wants a marker seen in the last 10 s), going round
the space; MAP shows it from above to drag corners, tap + to add one, tap
a corner twice to remove it. `boundaryProblem` refuses fewer than three
corners, under 2 m², or crossing sides. `fenceLayout` turns the ring into
fence sections of about 1.8 m facing out, named by side ("front left").

**The bunker on a drawn boundary**: `zsim.create(seed, layout)` with
`layout.fence` - the Haunted House's layout rules, but every section is a
target every wave (monsters from all sides, as in the square bunker), no
"coming through" callouts. `Yard.buildBunker` now builds any ring of
sections: a post at every section end (taller, with a lantern, where the
fence turns), planks, a floor in the ring's shape, the TV camera pulled
back to fit (`Yard.setSections` swaps it). The phone's stick is kept inside
the drawn fence (`inside`), sliding along it.

**Finding yourself** is the Haunted House's `Locator` with `smooth`:
after the first real test ("my position was still kind of jumpy") the
fixes feed an alpha-beta filter (place and speed; a fix inside the markers'
own wobble - 2.5 cm plus 1.2 cm a metre of distance - barely moves it, so
standing still is still), it coasts at its speed for up to 0.6 s between
fixes, and what is shown glides to it every frame (0.12 s) instead of
stepping at each fix. Markers are looked for 20 times a second from a
640x480, 30 fps camera. In a simulated walk (3 cm noise, fixes at 15 Hz)
the biggest frame-to-frame jump went from 7 cm to 2 cm and the error from
24 to 14 cm. A jump of over 1.5 m is believed after three agreeing fixes.
More markers, spread round the room, still help most.

Second real test ("the position moves when I'm not moving and snaps back
and forth between two solutions"), with 9 markers up. Until then the gyro
only turned the view, the camera alone placed you, and the accelerometer
was not used. Now:
- **The heading is held, once sure.** The first heading needs readings
  that agree (six walking, three for a glance between waves). It becomes
  *sure* when two different markers, or two in view at once, agree (one
  marker seen from one place can be read two ways, and the wrong way can
  look consistent). Until sure it follows the evidence briskly; once sure,
  a marker whose two readings differ by over 5° is ignored, so are readings
  over 11° from the heading held, and it leans towards new evidence slowly
  (0.4/s) with the gyro carrying it between times. `solvePose` now returns
  the other answer (`R2`) for this. A wrong heading by a few degrees was
  moving you tens of cm about the marker in view.
- **Each marker's own error is learnt** (`bias`), while standing still with
  the place held: what each marker says minus the held place, smoothed. It
  is taken off what that marker says next time, so looking from one
  marker to another no longer moves you.
- **The step gate.** What is shown holds still until you have moved: the
  accelerometer says walking (`devicemotion` acceleration, averaged; on
  above 0.9 m/s^2, off below 0.45 - turning or tilting on the spot barely
  registers), or the camera has had you over 40 cm away for 0.4 s. Then it
  follows, no faster than 1.8 m/s, and settles again once you stop and the
  place stays within 25 cm (0.5 s with the accelerometer saying still,
  1 s without). In a simulation with markers disagreeing by 15 cm,
  standing moves under 2 cm a second (it was 24 cm).
- `?debug=1` on the phone shows: markers in view, HOLD or MOVING, the
  accelerometer's walking reading, the heading, the position, and each
  marker's learnt error in cm. Positions from
markers are held between sightings; `kit.pos()` gives up 20 s after the
last one (back to the stick).

**`markcheck.mjs`**: the Bunker hosted by a TV: Walk the room picked on a
phone; no game before a bunker is drawn; the turn round finds all five
markers (3 cm); four corners tapped on the pretend floor (within 8 cm);
the host plays on the drawn fence and the TV draws it; the phone knows
where it is walking about (a few cm); a phone with no camera walks with
the stick and is stopped by the fence; a game: monsters at six different
sections, the walking phone shoots them through the pretend camera;
walking to a damaged section offers REPAIR and it works. Space: Off and
Face the same way only; set up; a second phone, sensors turned 1.8 rad
differently and never locked, squares up from one marker in the lobby
(under 1° from the first phone); FRONT is -z; the camera off in a wave and
on between waves. The pretend phones render at a few frames a second in
software, so the checks give them time; `ONLY_SPACE=1` runs just Space.

## The Haunted House (`web/haunt/`, shelved)

Shelved 2026-11-02 for the markers in Space and the Bunker (above); the
code stays, `/haunt/` still works, nothing links to it. Its markers,
survey and print page moved to `web/markers/`.

The bunker's game in your own living room, through the phone's camera.
Asked for (2026-10-31): printed markers, one per sheet, at least eight; a
printed join QR code per set that keeps its code for good; the first phone
in hosts and the next takes over if it drops; a marker on a wall marks
where monsters break through, at its height; one on the floor is a door or
threshold; furniture ignored, and monsters never come through the room
itself; its own link, not a tab; the same aim assist as the other games; a
full-immersion toggle; battery saving not yet.

**Playing it.** `print.html` makes a set: a six-letter code (kept in the
browser, `#CODE` reprints it), a cover sheet with the join QR code
(`/haunt/#CODE`) and the rules, then one marker per sheet: 0-11 singles,
12-17 three pairs (A, B, C: left and right edges of a wide opening). The
black square prints at exactly 16 cm (a 10 cm line on the cover checks the
printer's scaling). **Ink:** three styles (`STYLES` in `markers.js`), picked
on the print page. The default, Ink saver, prints the black as diagonal
hatching (2.2 mm apart, 1 mm lines) inside a 12 mm solid frame: 51% of the
square is ink against 79% solid, about a third less. Lightest has a 3 mm
frame (40%, about half). From more than an arm's length the camera sees
hatching as dark grey, which is all the cells need; the solid frame keeps
the outer edge, which gives the distance, sharp. In a synthetic test
(blur, noise, dim light, at angles, 1.5-4.5 m) all three are found about
equally often; median position error is 0.2-0.5% of the distance for solid,
0.3% (to 2.5 m) to ~1% (3.5 m) for Ink saver, 2-3% for Lightest (a thin
frame lets the grey soften the edge). The pretend room in `hauntcheck` uses
Ink saver markers. Everybody scans the cover. Once per room, somebody taps
SET UP THE ROOM, stands in the middle and turns slowly round pointing at
every marker; the plan is kept (per set, on every phone) until it is set up
again. Then READY. Shoot from anywhere; to repair a hole you walk over to
it (within 1.25 m) and hold REPAIR.

**Files.**
| File | What it is |
|---|---|
| `haunt/index.html` | The page: join-or-host, the survey, the lobby, the game, the results. |
| `haunt/markers.js` | The markers: the dictionary, drawing them, finding them in a frame, and the camera's pose from one. |
| `haunt/room.js` | The survey, the room plan (portals from markers), finding yourself (`Locator`), the focal length. Plain arrays, no three.js. |
| `haunt/view.js` | `Haunt extends Yard`: the camera picture, stencilled holes into the graveyard, the planks, the ceiling, full immersion. |
| `haunt/print.html` | The printable set. |
| `haunt/simcam.js` | A pretend camera for testing (`?sim=1`): `ar/fakeroom.js` with markers taped up. |

**The markers.** 6x6 cells: a black border and 4x4 bits, eighteen codes
picked so any two differ in at least five bits however either is turned
(so the way up is never in doubt, and a bit or two misread is never
another marker). Found by an adaptive threshold (integral image), dark
blobs, each blob's convex hull cut down to four corners, the edges pulled
onto the exact light-dark step (sub-pixel, line fits), then the cells read
through the homography (16 points a cell, so hatching seen close averages
out). Black and white for the bits are split from the bits themselves (they
always have some of each), not from the border, which on an ink-saver
marker is darker than its hatched bits. Every bit has to be clearly one or
the other, or a picture on the wall would now and then read as a marker. A
blob's outline may overshoot its four corners by more when it is small
(blur rounds them off): that rule was what lost markers beyond ~3 m. About 5-10 ms
a frame at 640 px on a laptop; a phone that takes over 14 ms looks every
other frame. Pose: homography, then Levenberg-Marquardt on the corners'
reprojection, from both of the two answers a flat square allows; `amb` says
how close the other came (near 1: do not trust the turn).

**The room plan.** The survey phone's own sensors are the room's frame
(so its yaw offset is 0 by definition): y up from the floor, the middle
where the survey stood. Each sighting gives a marker's position (sensor
rotation x the marker's offset from the camera, plus where the camera is -
corrected by markers already placed, so stepping about does little harm)
and how it lies. Walls stand straight and the floor is level (gravity), so
orientations are squared up. The floor is at the floor markers' height, or
1.35 m below the phone if there are none. Portals (`makeLayout`): a wall
marker is a 1.2 m square hole centred on it (down to the floor if that
would leave less than 30 cm of wall); a floor marker a 1 m x 2.05 m doorway
standing on it, its way out where the printed arrow points; a pair spans
the gap between its two. The layout is `{markers: {id: {p, q, kind}},
portals: [{name, kind, a, b, n, y0, y1, ids}], ceil}`.

**The focal length** matters more than anything else: every distance
scales with it. The survey works it out for itself (`Survey.calibrate`):
turning on the spot, a marker sweeps across the picture, and with the wrong
focal length its direction (sensor rotation x its pixel's ray) wanders as
it goes - the right one holds every marker still. 444 px against a true 448
in the pretend room. The survey is then gone over again with it. Other
phones use what they kept from before (`nwatch_focal`), else a guess (0.76
x the long side), nudged by markers seen well askew (homography focal,
weighted median) and by pairs of markers in view at once (the focal length
that puts the phone in the same place by both).

**Finding yourself** (`Locator`, every phone, every frame): the yaw between
this phone's sensors and the room from each marker's turn (robust: a
circular median of the last 20 s, weighted against ambiguous poses) and,
better, from two markers in view at once (the line between them). Then the
position: each marker's known place minus (yaw x sensor rotation x its
offset from the camera) - only the marker's centre and distance, which are
solid, and the sensors' rotation, which is smooth. A leap of over 1.5 m is
believed only after three agreeing sightings; otherwise the position glides
to each new fix over about 0.1 s (by time, not frames - per-frame smoothing
crept for seconds when frames were slow). Between sightings the phone
stays where it was last seen to be; the view still turns freely with the
sensors. "Point the camera at a marker" shows until the first fix, and
"Lost track" after 8 s without one mid-game.

**The view** (`Haunt`, built on `Yard`, so the monsters, guns, effects and
the phone controller `zombie-phone.js` are shared with the bunker). The
camera's picture is a full-screen quad drawn first, cropped to cover the
screen; the 3D camera's field of view is worked out from the focal length
and that crop so the two match exactly (and the scope zooms both, 4x).
Each portal is drawn first as an invisible quad that writes 1 to the
stencil; everything out in the graveyard - sky, ground, gravestones, mist,
and each monster until it is past its portal or climbing - is drawn only
where the stencil is 1. Since every portal is on the room's edge, nothing
outside can show up in front of one. Room things (planks, health bars,
sparks, tracers, smoke, the gun) are drawn everywhere. Planks cover the
lower two thirds of a hole, with gaps, so what is coming can be seen; they
glow a little so they are not black holes against the camera picture. The
picture darkens and cools wave by wave (to 42%). The witch tears a hole in
the ceiling above the middle of the room (another stencil hole) and circles
low (5-6 m out, 6.5 m up) so she is seen through it. **Full immersion**
(lobby, or the 📷/🌙 button): no picture; a papered, boarded room the shape
of the layout's bounding box, drawn everywhere except through the holes
(stencil not-equal), friends drawn as avatars; the camera fades back in
(up to 85%) while you walk, from the accelerometer or from the position
moving.

**The rules** are `zsim.js` with a layout (`create(seed, layout)`): the
portals are the sections. Monsters spawn 20-26 m out beyond a portal and
walk to it; each wave picks the portals it comes through (1 on wave 1, 2
on waves 2-3, then 3; not the same ones twice running) and the phones say
so ("Coming through window 2 and door 3!", red dots on the minimap). Bats
come in low at the opening; climbers go over the window sill; ghosts drift
through boards or no boards, and are in once they are 30 cm past the
opening; knock-back is straight out of the portal; pumpkin bombs hit one
portal. Players are not moved or clamped (they stand where they really
are) and shoot from their real height. In `simcheck` computer defenders
who walk at 1.3 m/s from the middle last about as long as the bunker's.

**Joining, and the host leaving.** The room id is `haunt-CODE`. A phone
first tries to join it; if nobody answers (`peer-unavailable`, or a
timeout), it hosts (`createHost({mode: 'haunt', code, layout, ...})`); if
somebody else got there first (`taken` - with `?local=1` a probe on the
BroadcastChannel stands in for the broker), it joins them. The host sends
the layout to each phone as it joins, and a copy of the whole game state
(`bk`) to every phone every 2 s. A host that goes quiet for 3.5 s (or whose
connection closes) has gone: the phones line up by when they joined; the
first hosts at once with the last copy, carrying on mid-wave; the others
look for it and take over themselves if nobody turns up. The players keep
their colours and scores (same device ids).

**`hauntcheck.mjs`**: the print page reads back; first phone in hosts; the
survey finds every marker (wall/floor right), makes the four portals at the
right places (4-7 cm worst between markers), heights (0-1 cm), facing and
widths, and the focal length (1%); a phone that walked away knows where it
is (~4 cm); a second phone with its sensors turned 1.7 rad differently
finds the room's yaw (under 1°) and itself (~30 cm: its lens guess is 8%
out on purpose, the case for a phone that has not learnt its camera yet);
each print style reads back from the printed page, close and small; a game
plays (monsters come through the holes, both phones shoot them through the
pretend camera); standing at a hole offers REPAIR and it works; full
immersion draws the room; the host's tab closes and the second phone takes
over mid-wave, and a new phone joins the new host. Screenshots in `shots/`.

## Not built yet / to check

- **Never run on a real phone.** Everything is verified headless (software
  WebGL, no sensors). The first real test should check: the lock-front
  feel and how fast the gyro drifts, the screen flipping when pointing up,
  frame rate with bloom on mid-range phones, and whether 3D sound helps.
- **The relay** is built but off until the Worker has `TURN_KEY_ID` and
  `TURN_KEY_API_TOKEN` (the same TURN key the other games use will do).
  Until then a guest network, a router that keeps devices apart, or a
  phone on mobile data cannot join. Open `/relay` to see what a phone is
  given.
- **No licence gate.** Port Family Beatdown's when there is a product.
- **No haptics on iPhone** (Safari has no `navigator.vibrate`); hits flash
  red instead.
- **The bunker has never been played by people.** Check: whether the
  stick plus turning feels right, how dark it is on a real phone (the
  torch, `toneMappingExposure`), whether eight sections is the right
  number to watch, and the monster counts per wave.
- **The Haunted House has never been played on a real phone.** Check
  first: how far away the markers are found (16 cm at 640 px: about 4 m,
  fewer in dim light; the detection size could go up), whether the picture
  and the 3D line up (the focal length; the camera's real field of view;
  any delay between the sensors and the picture), whether held-still
  positions between marker sightings are good enough or need the
  accelerometer, the frame rate with detection every frame, and battery.
  iPhones: camera needs https and a tap (both there); Safari's motion
  permission is asked in the same tap.
- **Markers in Space and the Bunker have never been used on a real phone.**
  Check: whether tapping corners on the floor lands where aimed (it needs a
  recent marker sighting and the phone's height from the markers); how
  walking feels with positions held between sightings and gliding (the
  accelerometer could carry them, as dry-fly-phone's `rodsense.js` does
  hand travel); the camera restarting each break on an iPhone (does Safari
  ask again?); battery.
- Ideas not built: a "spotter" role for a phone that just points and tags
  enemies for others, a radar sphere, versus mode.
