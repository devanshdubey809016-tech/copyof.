// Character rig + animation for 2D illustrated characters (three.js Y-up world, metres, seconds).
// Shot data is authored in Blender Z-up coordinates; this module converts: blender (x, y, z) -> three (x, z, -y).
//
//  const rig = new Rig(design, track, { fps, frames, colliders, ground });  rig.prepare();  const pose = rig.pose(frameIndex);
//
// track = { path: [{t, pos:[x,y], yaw?:deg, stop?}], actions: [...], expr: [{t, face}], talk: [[t0,t1]], blink: true }
// Locomotion: phase-driven footstep simulation (no foot sliding: stance feet are pinned in world space, swing feet travel
// between planned plants, closing steps when stopping, shuffle steps when turning on the spot). Pelvis height follows leg
// reach (natural bob), arm swing follows the opposite foot. Arms are 2-bone IK (exact bone lengths) toward blended targets.
// Contacts: hands / held props are pushed out of environment colliders with a +-6 frame envelope (validated in the benchmark).
import * as THREE from 'three';

const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
const UP = V(0, 1, 0);
const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
const smooth = x => { x = clamp(x, 0, 1); return x * x * (3 - 2 * x); };
const lerp = (a, b, t) => a + (b - a) * t;
const angDiff = (a, b) => { let d = b - a; while (d > Math.PI) d -= 2 * Math.PI; while (d < -Math.PI) d += 2 * Math.PI; return d; };
export const B2T = v => V(v[0], v[2] ?? 0, -v[1]);          // blender point -> three
const yawVec = y => V(Math.cos(y), 0, -Math.sin(y));            // yaw (blender degrees->rad, CCW from +X) -> three forward

// rest proportions for a 1.72 m character (stickman toon: big head, thin limbs)
export const REST = { height: 1.72, hip: 0.90, hipW: 0.085, thigh: 0.43, shin: 0.41, ankle: 0.06, spine: 0.42, shW: 0.17, uarm: 0.29, farm: 0.27,
  hand: 0.045, neck: 0.06, headUp: 0.20, headR: 0.17, footFwd: 0.075, footBack: 0.035 };

export function dims(design = {}) {
  const s = (design.height || REST.height) / REST.height; const D = {};
  for (const [k, v] of Object.entries(REST)) D[k] = v * s;
  const b = design.build || {}; D.shW *= b.shoulders ?? 1; D.headR *= b.head ?? 1; D.hipW *= b.hips ?? 1;
  D.s = s; D.leg = D.thigh + D.shin; D.arm = D.uarm + D.farm; return D;
}

// ------------------------------------------------------------------ geometry helpers
export function ik2(S, T, a, b, pole) {                          // 2-bone IK: returns elbow/knee + effective end
  const d = T.clone().sub(S); const L = clamp(d.length(), 1e-4, a + b - 1e-4); const dir = d.normalize();
  const x = (a * a - b * b + L * L) / (2 * L), h = Math.sqrt(Math.max(a * a - x * x, 0));
  const pn = pole.clone().sub(dir.clone().multiplyScalar(pole.dot(dir))); if (pn.lengthSq() < 1e-8) pn.copy(UP); pn.normalize();
  return { mid: S.clone().addScaledVector(dir, x).addScaledVector(pn, h), end: S.clone().addScaledVector(dir, L) };
}
const rotAround = (v, axis, ang) => v.clone().applyAxisAngle(axis, ang);
export function obbPush(p, r, c, preferUp = true) {               // smallest push of a sphere out of an oriented box
  const d = p.clone().sub(c.c); const q = c.ax.map(a => d.dot(a));
  for (let i = 0; i < 3; i++) if (Math.abs(q[i]) >= c.h[i] + r) return null;
  let best = null;
  for (let i = 0; i < 3; i++) for (const sg of [1, -1]) {
    const amt = c.h[i] + r - sg * q[i]; const dir = c.ax[i].clone().multiplyScalar(sg);
    const cost = amt * (preferUp && dir.y > 0.7 ? 0.8 : dir.y < -0.5 ? 3 : 1);
    if (!best || cost < best.cost) best = { cost, v: dir.multiplyScalar(amt + 0.004) };
  }
  return best.v;
}
export const colliderFromMeta = m => ({ name: m.name, dynamic: m.dynamic, c: V(...m.center), ax: m.axes.map(a => V(...a).normalize()), h: m.half });

// ------------------------------------------------------------------ expressions
export const FACES = {
  neutral: { brow: 0, browAng: 0, eye: 1, mouth: 0, open: 0 }, smile: { brow: 0.2, browAng: 0, eye: 0.9, mouth: 0.7, open: 0 },
  happy: { brow: 0.4, browAng: 0.1, eye: 0.75, mouth: 1, open: 0.35 }, surprised: { brow: 1, browAng: 0, eye: 1.3, mouth: 0, open: 0.8 },
  worried: { brow: 0.5, browAng: 0.6, eye: 1, mouth: -0.4, open: 0 }, sad: { brow: 0.2, browAng: 0.7, eye: 0.8, mouth: -0.7, open: 0 },
  angry: { brow: -0.3, browAng: -0.8, eye: 0.85, mouth: -0.5, open: 0.1 }, focused: { brow: -0.2, browAng: -0.3, eye: 0.8, mouth: -0.1, open: 0 },
  thinking: { brow: 0.3, browAng: -0.2, eye: 0.85, mouth: -0.15, open: 0, asym: 1 }, determined: { brow: -0.1, browAng: -0.5, eye: 0.95, mouth: 0.2, open: 0 },
  relieved: { brow: 0.35, browAng: 0.25, eye: 0.15, mouth: 0.8, open: 0 }, awkward: { brow: 0.45, browAng: 0.55, eye: 1.0, mouth: 0.45, open: 0 },
  impatient: { brow: -0.25, browAng: -0.6, eye: 0.9, mouth: -0.45, open: 0 },
  afraid: { brow: 0.9, browAng: 0.8, eye: 1.25, mouth: -0.5, open: 0.5 }, laugh: { brow: 0.5, browAng: 0.2, eye: 0.35, mouth: 1, open: 0.9 },
};

// gestures: hand targets in chest-local coords (x right, y up, z forward), metres for a 1.72 m character; t = seconds into gesture
const G = {
  explain: (t) => ({ L: [-0.22, -0.30 + 0.04 * Math.sin(t * 5.2), 0.30 + 0.03 * Math.sin(t * 2.6)], R: [0.24, -0.26 + 0.05 * Math.sin(t * 5.2 + 1.3), 0.32], pose: 'open' }),
  present: (t) => ({ R: [0.45, -0.15, 0.30], pose: 'open' }),
  shrug: (t) => ({ L: [-0.38, -0.30, 0.18], R: [0.38, -0.30, 0.18], pose: 'open', chestUp: 0.03, headRoll: 0.12 }),
  wave: (t) => ({ R: [0.30 + 0.07 * Math.sin(t * 11), 0.22, 0.12], pose: 'open' }),
  think: (t) => ({ R: [0.0, 0.03, 0.21], L: [0.04, -0.33, 0.16], pose: 'fist', headPitch: -0.12 }),
  hips: (t) => ({ L: [-0.25, -0.45, 0.02], R: [0.25, -0.45, 0.02], pose: 'fist' }),
  cross: (t) => ({ L: [0.10, -0.18, 0.17], R: [-0.10, -0.20, 0.19], pose: 'fist' }),
  clap: (t) => { const o = 0.06 + 0.06 * Math.abs(Math.sin(t * 7)); return { L: [-o, -0.15, 0.32], R: [o, -0.15, 0.32], pose: 'open' }; },
  fist_pump: (t) => ({ R: [0.22, 0.25 + 0.06 * Math.sin(t * 9), 0.15], pose: 'fist' }),
  hand_up: (t) => ({ R: [0.18, 0.38, 0.08], pose: 'open' }),
  chin: (t) => ({ R: [0.02, 0.06, 0.18], pose: 'fist', headPitch: -0.08 }),
  shush: (t) => ({ R: [0.03, 0.10, 0.19], pose: 'point', headPitch: 0.05 }),
  wave_big: (t) => ({ R: [0.32 + 0.12 * Math.sin(t * 9), 0.32, 0.10], pose: 'open' }),
  write: (t) => ({ L: [-0.06, -0.20, 0.27], R: [0.02 + 0.015 * Math.sin(t * 7), -0.15 + 0.008 * Math.sin(t * 13), 0.29], pose: 'fist' }),
  arms_out: (t) => ({ L: [-0.55, 0.0, 0.12], R: [0.55, 0.0, 0.12], pose: 'open' }),
  sword_up: (t) => ({ R: [0.16, 0.52, 0.10], pose: 'fist', chestUp: 0.03, headPitch: 0.12 }),   // weapon raised overhead (video_008)
  cheer: (t) => ({ L: [-0.22, 0.46 + 0.04 * Math.sin(t * 8), 0.08], R: [0.22, 0.48 + 0.04 * Math.sin(t * 8 + 1.5), 0.08], pose: 'fist', chestUp: 0.03, headPitch: 0.15 }),
  whisper: (t) => ({ R: [0.10, 0.10, 0.17], pose: 'open', headRoll: 0.10 }),
  two_fingers: (t) => ({ R: [0.30, 0.04, 0.44], pose: 'point', chestUp: 0.02 }),
  spear_ready: (t) => ({ R: [0.16, -0.18, 0.34], L: [-0.02, -0.12, 0.40], pose: 'fist' }),
  carry_high: (t) => ({ L: [-0.14, 0.30, 0.12], R: [0.14, 0.30, 0.12], pose: 'grip', chestUp: 0.02 }),
};
export const GESTURES = Object.keys(G);

// ------------------------------------------------------------------ rig
export class Rig {
  constructor(design, track, opts) {
    this.design = design; this.track = track || {}; this.D = dims(design);
    this.fps = opts.fps || 30; this.frames = opts.frames; this.T = this.frames / this.fps;
    this.colliders = (opts.colliders || []).map(c => c.ax ? c : colliderFromMeta(c));
    this.ground = opts.ground || (() => 0); this.seed = design.seed ?? (design.id || 'x').split('').reduce((a, c) => a * 31 + c.charCodeAt(0) | 0, 7);
    this.resolveTarget = opts.resolveTarget || (v => Array.isArray(v) ? B2T(v) : null);
    this.attachDynamic = opts.attachDynamic || (() => []);   // world points of 3D objects currently held (contact solving)
  }

  // ---------------- path & heading tables
  _pathTables() {
    const P = (this.track.path && this.track.path.length) ? this.track.path : [{ t: 0, pos: [0, 0], yaw: 0 }];
    const keys = P.map(k => ({ t: k.t, p: B2T([k.pos[0], k.pos[1], 0]), yaw: k.yaw !== undefined ? THREE.MathUtils.degToRad(k.yaw) : null, stop: !!k.stop, face: k.face !== undefined ? THREE.MathUtils.degToRad(k.face) : null, turnIn: k.turn_in || 0 }));
    const n = keys.length; const isStop = i => i === 0 || i === n - 1 || keys[i].stop || keys[i].p.distanceTo(keys[i - 1].p) < 1e-4 || keys[i].p.distanceTo(keys[i + 1].p) < 1e-4;
    const pos = t => {
      if (t <= keys[0].t) return keys[0].p.clone(); if (t >= keys[n - 1].t) return keys[n - 1].p.clone();
      let i = 0; while (i < n - 2 && t > keys[i + 1].t) i++;
      const a = keys[i], b = keys[i + 1]; const u = (t - a.t) / Math.max(b.t - a.t, 1e-6);
      const m0 = isStop(i) ? 0 : 1, m1 = isStop(i + 1) ? 0 : 1;
      const h = (u ** 3 - 2 * u * u + u) * m0 + (-2 * u ** 3 + 3 * u * u) + (u ** 3 - u * u) * m1;
      return a.p.clone().lerp(b.p, h);
    };
    // pre-roll: a first key before t=0 starts the simulation there (the character is already in stride when the shot starts)
    const t0 = this.track.preroll ? Math.min(0, keys[0].t) : 0; this.tStart = t0;   // opt-in (track.preroll): older shots evaluate from t=0
    const dt = 1 / 240, N = Math.ceil((this.T - t0) / dt) + 2; const tab = [];
    for (let i = 0; i < N; i++) { const t = t0 + i * dt; tab.push({ t, p: pos(t) }); }
    for (let i = 0; i < N; i++) { const a = tab[Math.max(0, i - 1)].p, b = tab[Math.min(N - 1, i + 1)].p; tab[i].v = b.clone().sub(a).divideScalar(2 * dt); tab[i].speed = tab[i].v.length(); }
    // heading: moving -> direction of travel; stationary -> authored yaw keys (turn completes at the key time)
    const anchors = keys.filter(k => k.yaw !== null);
    // initial heading: the first key's yaw; else, if the character sets off within 0.4 s, its travel direction (not a later key's
    // yaw — that made a walker spin ~120 degrees in its first frames, video_001 s11); else the first authored yaw
    const firstMove = tab.find(x => x.speed > 0.05);
    let last = keys[0].yaw !== null ? keys[0].yaw : (firstMove && firstMove.t < 0.4) ? Math.atan2(-firstMove.v.z, firstMove.v.x)
      : anchors.length ? anchors[0].yaw : firstMove ? Math.atan2(-firstMove.v.z, firstMove.v.x) : 0;
    let stillFrom = t0, stillYaw = last;
    for (let i = 0; i < N; i++) {
      const r = tab[i]; let target;
      const seg = keys.filter(k => k.t <= r.t).pop();                       // 'face' on a key: keep that heading while moving (backing up, side-stepping)
      if (r.speed > 0.05) { target = seg && seg.face !== null ? seg.face : Math.atan2(-r.v.z, r.v.x);
        // opt-in (key.turn_in = seconds): blend the heading toward an arrival key's yaw while still moving, so the character turns
        // into position as it decelerates instead of snapping round after stopping (video_001 s11)
        const ak = anchors.find(k => k.t >= r.t && k.turnIn > 0);
        if (ak) { const w = smooth((r.t - (ak.t - ak.turnIn)) / ak.turnIn); target = target + angDiff(target, ak.yaw) * w; }
        stillFrom = r.t; stillYaw = target; }
      else {
        const prev = anchors.filter(k => k.t <= r.t && k.t >= stillFrom).pop(); const next = anchors.find(k => k.t > r.t);
        const base = prev ? prev.yaw : stillYaw; const t0 = prev ? prev.t : stillFrom;
        if (next && !tab.some(x => x.t > r.t && x.t < next.t && x.speed > 0.05)) {   // turn toward the next key within this still period
          const span = Math.min(next.t - t0, Math.max(0.6, Math.abs(angDiff(base, next.yaw)) * 0.55));
          const w = smooth((r.t - (next.t - span)) / span); target = base + angDiff(base, next.yaw) * w;
        } else target = base;
      }
      // critically damped smoothing of the heading (no snapping at path corners)
      last = i === 0 ? target : last + angDiff(last, target) * (1 - Math.exp(-dt / 0.07));
      r.yaw = last;
    }
    for (let i = 0; i < N; i++) { const a = tab[Math.max(0, i - 1)].yaw, b = tab[Math.min(N - 1, i + 1)].yaw; tab[i].yawRate = angDiff(a, b) / (2 * dt); }
    this.tab = tab; this.tabDt = dt;
  }
  _at(t) { const i = clamp((t - this.tStart) / this.tabDt, 0, this.tab.length - 1); const i0 = Math.floor(i), i1 = Math.min(this.tab.length - 1, i0 + 1), f = i - i0;
    const a = this.tab[i0], b = this.tab[i1];
    return { p: a.p.clone().lerp(b.p, f), speed: lerp(a.speed, b.speed, f), yaw: a.yaw + angDiff(a.yaw, b.yaw) * f, yawRate: lerp(a.yawRate, b.yawRate, f) }; }

  // ---------------- footstep simulation
  _feet() {
    const D = this.D, dt = this.tabDt, tab = this.tab;
    const stepAt = v => (v <= 1.6 ? clamp(0.24 + 0.30 * v, 0.3, 0.74) : Math.min(1.05, 0.72 + 0.2 * (v - 1.6))) * D.s;   // walk 0.6 m @1.2 m/s, run up to 1.2 m
    const runW = v => smooth((v - 1.7) / 0.8);                         // 0 walk .. 1 run (flight phase, higher knees)
    const step = stepAt(1.2);
    const side = { L: -1, R: 1 }, off = { L: 0, R: 0.5 };
    const rest = (f, t) => { const r = this._at(t); const fw = yawVec(r.yaw); const right = fw.clone().cross(UP);
      const g = r.p.clone().addScaledVector(right, side[f] * D.hipW * 0.95); g.y = this.ground(g.x, g.z); return { g, yaw: r.yaw }; };
    const feet = {}; for (const f of ['L', 'R']) { const r = rest(f, tab[0].t); feet[f] = { pos: r.g, yaw: r.yaw, stance: true, from: null, to: null }; }
    // arc length along the path: footstep targets are planned in DISTANCE (phase advances with distance), so acceleration and
    // deceleration never desynchronise plants from the body (bug found on the first style board: legs split during a fast start)
    const S = [0]; for (let i = 1; i < tab.length; i++) S.push(S[i - 1] + tab[i].p.distanceTo(tab[i - 1].p));
    const tAtS = s => { let lo = 0, hi = S.length - 1; if (s >= S[hi]) return tab[hi].t; while (hi - lo > 1) { const m = (lo + hi) >> 1; if (S[m] < s) lo = m; else hi = m; } return tab[hi].t; };
    let phi = 0.55; const out = []; let SW = 0.6;
    for (let i = 0; i < tab.length; i++) {
      const t = tab[i].t; const r = tab[i];
      const stp = stepAt(r.speed); SW = 0.6 - 0.26 * runW(r.speed); let rate = r.speed / (2 * stp) + Math.abs(r.yawRate) * 0.22 * D.s / (2 * step);
      const u = f => ((phi + off[f]) % 1 + 1) % 1;
      const anySwing = ['L', 'R'].some(f => u(f) >= SW);
      const offRest = ['L', 'R'].some(f => { const rr = rest(f, t); return feet[f].pos.distanceTo(rr.g) > 0.035 * D.s || Math.abs(angDiff(feet[f].yaw, rr.yaw)) > 0.25; });
      if (anySwing || (offRest && r.speed < 0.25)) rate = Math.max(rate, 1.0);
      phi += rate * dt;
      const moveW = clamp(r.speed / 0.25, 0, 1);
      for (const f of ['L', 'R']) {
        const ft = feet[f]; const uf = u(f);
        const target = () => { const ds = ((1 - uf) + SW / 2) * 2 * stp * moveW; return rest(f, ds > 1e-4 ? tAtS(S[i] + ds) : t); };
        if (uf >= SW && ft.stance) { ft.stance = false; ft.from = ft.pos.clone(); ft.fromYaw = ft.yaw; }
        if (!ft.stance) {
          if (uf < SW) { ft.stance = true; ft.lift = 0; }           // touchdown: keep the last swing position (already on target)
          else { const v = clamp((uf - SW) / (1 - SW), 0, 1); const w = smooth(v); const tg = target();
            ft.pos = ft.from.clone().lerp(tg.g, w); ft.yaw = ft.fromYaw + angDiff(ft.fromYaw, tg.yaw) * w;
            ft.lift = Math.sin(Math.PI * v) * (0.075 + 0.11 * runW(r.speed)) * D.s * clamp(ft.from.distanceTo(tg.g) / (0.4 * D.s), 0.35, 1); ft.v = v; }
        } else ft.lift = 0;
      }
      out.push({ L: { pos: feet.L.pos.clone(), yaw: feet.L.yaw, lift: feet.L.lift, stance: feet.L.stance, v: feet.L.v || 0 },
                 R: { pos: feet.R.pos.clone(), yaw: feet.R.yaw, lift: feet.R.lift, stance: feet.R.stance, v: feet.R.v || 0 }, phi });
    }
    this.feetTab = out; this.step = step;
  }

  // ---------------- actions
  _w(a, t) { const ein = a.ease_in ?? a.ease ?? 0.3, eout = a.ease_out ?? a.ease ?? 0.3;
    if (t < a.t0 || t > a.t1) return 0; return Math.min(smooth((t - a.t0) / Math.max(ein, 1e-3)), smooth((a.t1 - t) / Math.max(eout, 1e-3))); }
  _face(t) {
    const E = (this.track.expr || []).slice().sort((a, b) => a.t - b.t); const pick = n => ({ ...FACES.neutral, ...(FACES[n] || {}) });
    let cur = pick('neutral'); let prev = null;
    for (const e of E) { if (e.t <= t) prev = e; }
    if (prev) { const i = E.indexOf(prev); const before = i > 0 ? pick(E[i - 1].face) : pick('neutral'); const w = smooth((t - prev.t) / 0.25); const a = before, b = pick(prev.face);
      cur = {}; for (const k of Object.keys(b)) cur[k] = lerp(a[k] ?? 0, b[k] ?? 0, w); }
    // blinks: deterministic every 2.6-4.6 s (+ authored), 0.13 s
    let blink = 1; if (this.track.blink !== false) { let bt = 0.7 + (Math.abs(this.seed) % 100) / 100; let k = 1;
      while (bt < this.T + 1) { const d = t - bt; if (d > 0 && d < 0.13) blink = Math.min(blink, 0.12 + 0.88 * Math.abs(d / 0.065 - 1)); bt += 2.6 + ((Math.abs(this.seed * (k + 3)) % 997) / 997) * 2; k++; } }
    for (const b of this.track.blinks || []) { const d = t - b; if (d > 0 && d < 0.13) blink = 0.12; }
    let talk = 0; for (const [a, b] of this.track.talk || []) if (t >= a && t <= b) talk = Math.max(talk, Math.min(smooth((t - a) / 0.08), smooth((b - t) / 0.08)));
    const open = talk * (0.35 + 0.35 * Math.abs(Math.sin(t * 17.3 + Math.sin(t * 5.1) * 2)));
    return { ...cur, blink, open: Math.max(cur.open, open) };
  }

  // ---------------- one frame (corrections: {L, R} world push vectors for the hands)
  _solve(fi, corr = {}) {
    const D = this.D, t = fi / this.fps; const r = this._at(t); const ft = this.feetTab[Math.min(this.feetTab.length - 1, Math.round((t - this.tStart) / this.tabDt))];
    const acts = this.track.actions || [];
    const fw = yawVec(r.yaw), right = fw.clone().cross(UP);
    const seatedNow = acts.some(a => a.type === 'sit' && this._w(a, t) > 0.5);
    const moving = smooth(r.speed / 0.35) * (seatedNow ? 0 : 1); const run = seatedNow ? 0 : smooth((r.speed - 1.7) / 0.8);
    // --- action weights & parameters
    let bend = 0.03 + 0.07 * Math.min(r.speed, 2) * (seatedNow ? 0 : 1) + 0.12 * (seatedNow ? 0 : smooth((r.speed - 1.7) / 0.8)), lean = 0, twist = 0, crouch = 0, chestUp = 0, headYaw = 0, headPitch = 0, headRoll = 0;
    const hand = { L: { tgt: null, w: 0, pose: 'relaxed' }, R: { tgt: null, w: 0, pose: 'relaxed' } };
    const props = [];
    let seat = null, seatW = 0; let lookTgt = null, lookW = 0;
    const chestLocal = (c, v) => c.pos.clone().addScaledVector(c.r, v[0] * D.s).addScaledVector(c.u, v[1] * D.s).addScaledVector(c.f, v[2] * D.s);
    const pre = [];   // actions that need the chest frame are applied after it is known
    for (const a of acts) {
      const w = this._w(a, t); if (w <= 0) continue;
      if (a.type === 'look') { lookTgt = a.target; lookW = Math.max(lookW, w); }
      else if (a.type === 'bend') bend += THREE.MathUtils.degToRad(a.angle || 20) * w;
      else if (a.type === 'lean') lean += THREE.MathUtils.degToRad(a.angle || 10) * w;
      else if (a.type === 'crouch') crouch += (a.amount ?? 0.25) * D.s * w;
      else if (a.type === 'nod') headPitch += 0.18 * Math.sin((t - a.t0) * 9) * w;
      else if (a.type === 'shake') headYaw += 0.30 * Math.sin((t - a.t0) * 10) * w;
      else if (a.type === 'tilt') headRoll += THREE.MathUtils.degToRad(a.angle || 12) * w;
      else if (a.type === 'sit') { seat = a; seatW = w; }
      else pre.push([a, w]);
      if ((a.type === 'point' || a.type === 'reach' || a.type === 'present' || a.type === 'press') && a.look !== false) { lookTgt = a.target; lookW = Math.max(lookW, w * 0.9); }
    }
    for (const [a, w] of pre) if (a.type === 'gesture') { const g = (G[a.kind] || G.explain)(t - a.t0); chestUp += (g.chestUp || 0) * w; headRoll += (g.headRoll || 0) * w; headPitch += (g.headPitch || 0) * w; }
    // auto bend/crouch so low reach targets are reachable (pick up from the floor / low table)
    for (const [a, w] of pre) if (a.type === 'reach') { const T = this.resolveTarget(a.target, t); if (!T) continue;
      const low = clamp((D.hip + D.spine * 0.6 - (T.y - this.ground(T.x, T.z))) / (D.hip), 0, 1);
      bend += 0.9 * low * w; crouch += 0.28 * D.s * low * w; }
    // --- pelvis from leg reach (natural bob) + sway toward the stance foot + idle weight shift
    const sw = (ft.L.stance ? 0 : 1) - (ft.R.stance ? 0 : 1);
    const idle = (1 - moving) * Math.sin(t * 1.9 + this.seed) * 0.006 * D.s;
    let pel = r.p.clone().addScaledVector(right, 0.012 * D.s * sw * moving + idle);
    pel.y = this.ground(pel.x, pel.z) + D.hip - crouch + Math.sin(t * 1.6) * 0.003 * D.s * (1 - moving);
    const ank = f => ft[f].pos.clone().add(V(0, D.ankle + ft[f].lift, 0));
    for (const f of ['L', 'R']) { if (run > 0.5 && !ft[f].stance) continue; const hp = pel.clone().addScaledVector(right, (f === 'L' ? -1 : 1) * D.hipW); const a = ank(f);
      const hz = Math.hypot(hp.x - a.x, hp.z - a.z); const maxY = a.y + Math.sqrt(Math.max((D.leg * 0.992) ** 2 - hz * hz, 0.01)); pel.y = Math.min(pel.y, maxY); }
    if (seat) { const sp = this.resolveTarget(seat.seat, t); const sy = sp.y + 0.02 * D.s; pel = pel.clone().lerp(V(sp.x, sy, sp.z), seatW); bend -= 0.05 * seatW; }
    // --- chest frame: walking counter-twist + bend + lean
    const fo = f => ft[f].pos.clone().sub(r.p).dot(fw) / Math.max(this.step, 1e-3);
    twist += -0.18 * (fo('L') - fo('R')) * moving;
    let cf = fw.clone(), cr = right.clone(), cu = UP.clone();
    const rot = (ax, ang) => { cf.applyAxisAngle(ax, ang); cr.applyAxisAngle(ax, ang); cu.applyAxisAngle(ax, ang); };
    rot(UP, twist); { const ax = cr.clone(); rot(ax, -bend); } { const ax = cf.clone(); rot(ax, lean); }
    const chest = pel.clone().addScaledVector(cu, D.spine + chestUp * D.s + Math.sin(t * 1.4) * 0.004 * D.s);
    const C = { pos: chest, f: cf, r: cr, u: cu };
    // --- head: look-at with chest assist + idle drift
    let hf = cf.clone(), hr = cr.clone(), hu = cu.clone();
    const neck = chest.clone().addScaledVector(cu, D.neck);
    if (lookTgt && lookW > 0) { const T = this.resolveTarget(lookTgt, t); if (T) {
      const d = T.clone().sub(neck); const yawT = Math.atan2(d.dot(cr), d.dot(cf)); const pitT = Math.atan2(d.dot(cu), Math.hypot(d.dot(cr), d.dot(cf)));
      headYaw += clamp(yawT, -1.3, 1.3) * lookW; headPitch += clamp(pitT, -0.7, 0.6) * lookW; } }
    headYaw += (1 - lookW) * 0.05 * Math.sin(t * 0.7 + this.seed); headPitch += 0.02 * Math.sin(t * 0.9 + 1);
    const hrot = (ax, ang) => { hf.applyAxisAngle(ax, ang); hr.applyAxisAngle(ax, ang); hu.applyAxisAngle(ax, ang); };
    hrot(cu.clone(), -headYaw); hrot(hr.clone(), headPitch); hrot(hf.clone(), headRoll);
    const head = neck.clone().addScaledVector(hu, D.headUp - D.neck);
    // --- arms: FK base (hang + walk swing from the opposite foot) blended toward action targets, then IK
    const J = { pelvis: pel, chest, neck, head, hipL: pel.clone().addScaledVector(right, -D.hipW), hipR: pel.clone().addScaledVector(right, D.hipW) };
    for (const s of ['L', 'R']) {
      const sg = s === 'L' ? -1 : 1; const sh = chest.clone().addScaledVector(cr, sg * D.shW).addScaledVector(cu, -0.02 * D.s); J['shoulder' + s] = sh;
      const opp = s === 'L' ? 'R' : 'L'; const swing = clamp((0.55 + 0.35 * run) * fo(opp), -0.5 - 0.4 * run, 0.5 + 0.4 * run) * moving + 0.03 * Math.sin(t * 1.3 + sg);
      let ud = rotAround(cu.clone().negate(), cr, swing); ud = rotAround(ud, cf, -sg * 0.16);   // swing, then abduct outward (clear of the garment)
      const el = sh.clone().addScaledVector(ud, D.uarm); const fd = rotAround(ud, cr, 0.18 + 0.25 * moving + 1.1 * run);
      let tgt = el.clone().addScaledVector(fd, D.farm); let pose = 'relaxed', wmax = 0, tipW = 0;   // tipW: fingertip (not hand) is the end effector
      for (const [a, w] of pre) {
        let T = null, p = null;
        if (a.type === 'gesture') { const g = (G[a.kind] || G.explain)(t - a.t0); if (g[s] && (!a.hand || a.hand === s || a.hand === 'both')) { T = chestLocal(C, g[s]); p = g.pose; } }
        else if ((a.type === 'point' || a.type === 'present') && (a.hand || 'R') === s) { const P = this.resolveTarget(a.target, t);
          if (P) { const d = P.clone().sub(sh).normalize(); if (a.type === 'present') d.add(cu.clone().multiplyScalar(-0.35)).normalize(); T = sh.clone().addScaledVector(d, D.arm * (a.type === 'point' ? 0.97 : 0.85)); p = a.type === 'point' ? 'point' : 'open'; } }
        else if (a.type === 'reach' && (a.hand || 'R') === s) { T = this.resolveTarget(a.target, t); p = a.pose || 'grip'; }
        else if (a.type === 'reach2') { const tt = a[s]; if (tt) { T = this.resolveTarget(tt, t); p = a.pose || 'grip'; } }
        else if (a.type === 'press' && (a.hand || 'R') === s) {   // fingertip touches the target at each press time, retracts between
          const P = this.resolveTarget(a.target, t); if (P) { const n = sh.clone().sub(P).normalize(); const times = a.times || [];
            let d = 0; for (const tp of times) d = Math.max(d, Math.exp(-(((t - tp) / (a.width ?? 0.07)) ** 2)));
            T = P.clone().addScaledVector(n, (a.retract ?? 0.07) * (1 - d) * D.s); p = a.pose || 'point'; tipW = Math.max(tipW, w); } }
        else if (a.type === 'hold' && (a.hand || 'R') === s) { T = chestLocal(C, a.at || [sg * 0.08, -0.25, 0.30]); p = 'grip'; }
        else if (a.type === 'hand' && (a.hand || 'R') === s) { p = a.pose; }
        if (T) { tgt.lerp(T, w); if (w >= wmax) { wmax = w; pose = p || pose; } }
        else if (p && w > 0.5) pose = p;
      }
      if (seat) { const sd = this.resolveTarget(seat.seat, t); const rest = pel.clone().addScaledVector(fw, 0.18 * D.s).addScaledVector(cr, sg * 0.16 * D.s); rest.y = pel.y + 0.05 * D.s; tgt.lerp(rest, seatW * (1 - wmax)); }
      if (corr[s]) tgt.add(corr[s]);
      const pole = cf.clone().multiplyScalar(-0.6).addScaledVector(cr, sg * 0.5).addScaledVector(cu, -0.3);
      const ext = tipW * (D.hand * 0.9 + 0.085 * D.s);   // pressing: solve for the fingertip so it lands exactly on the button
      const k = ik2(sh, tgt, D.uarm, D.farm + ext, pole); const fdir = k.end.clone().sub(k.mid).normalize();
      J['elbow' + s] = k.mid; J['wrist' + s] = k.mid.clone().addScaledVector(fdir, D.farm);
      J['hand' + s] = J['wrist' + s].clone().addScaledVector(fdir, D.hand * 0.9);
      hand[s].pose = pose; hand[s].tgtErr = k.end.distanceTo(tgt);
    }
    // --- legs: IK to planted / swinging feet (sitting: feet forward of the seat)
    for (const s of ['L', 'R']) {
      let a = ank(s); let fy = ft[s].yaw;
      if (seat) { const sp = this.resolveTarget(seat.seat, t); const fr = seat.feet ? this.resolveTarget(seat.feet, t) : null;
        const fp = fr ? fr.clone().add(V(0, D.ankle, 0)).addScaledVector(right, (s === 'L' ? -1 : 1) * D.hipW * 1.1) : V(sp.x, this.ground(sp.x, sp.z) + D.ankle, sp.z).addScaledVector(fw, 0.42 * D.s).addScaledVector(right, (s === 'L' ? -1 : 1) * D.hipW * 1.2);
        a = a.clone().lerp(fp, seatW); }
      const hp = J['hip' + s]; const pole = yawVec(fy).add(right.clone().multiplyScalar((s === 'L' ? -1 : 1) * 0.15));
      const k = ik2(hp, a, D.thigh, D.shin, pole.normalize().multiplyScalar(1).add(UP.clone().multiplyScalar(0.05)));
      J['knee' + s] = k.mid; J['ankle' + s] = k.end;
      const ffw = yawVec(fy); const sole = V(k.end.x, Math.max(this.ground(k.end.x, k.end.z), k.end.y - D.ankle), k.end.z);
      const toePitch = ft[s].stance ? 0 : -0.35 * Math.sin(Math.PI * ft[s].v);
      const fdir = ffw.clone().applyAxisAngle(ffw.clone().cross(UP), toePitch);
      J['heel' + s] = sole.clone().addScaledVector(fdir, -D.footBack); J['toe' + s] = sole.clone().addScaledVector(fdir, D.footFwd);
      J['sole' + s] = sole; J['footDir' + s] = fdir;
    }
    return { t, J, frames: { body: { f: fw, r: right, u: UP }, chest: C, head: { f: hf, r: hr, u: hu } }, hand, face: this._face(t), props,
             root: r.p, yaw: r.yaw, speed: r.speed, stance: { L: ft.L.stance, R: ft.R.stance } };
  }

  // ---------------- precompute all frames with contact corrections
  prepare() {
    const t0 = performance.now();
    this._pathTables(); this._feet();
    const N = this.frames; const raw = { L: new Array(N), R: new Array(N) }; const D = this.D;
    const stat = this.colliders.filter(c => !c.dynamic);
    const need = (pts) => { const tot = V(); for (let it = 0; it < 4; it++) { let best = null;
      for (const [p, r] of pts) for (const c of stat) { const v = obbPush(p.clone().add(tot), r, c); if (v && (!best || v.length() > best.length())) best = v; }
      if (!best) break; tot.add(best); } return tot; };
    const env = arr => arr.map((_, f) => { const v = V(); for (let g = Math.max(0, f - 6); g <= Math.min(N - 1, f + 6); g++) { const k = Math.cos(Math.PI * (f - g) / 14) ** 2;
      const c = arr[g].clone().multiplyScalar(k); if (c.length() > v.length()) v.copy(c); } return v; });
    this.corr = { L: Array.from({ length: N }, () => V()), R: Array.from({ length: N }, () => V()) }; let firstRaw = null;
    for (let it = 0; it < 3; it++) {           // iterate: IK may not reach a pushed target exactly; push the residual again
      for (let f = 0; f < N; f++) { const P = this._solve(f, { L: this.corr.L[f], R: this.corr.R[f] });
        for (const s of ['L', 'R']) { const pts = [[P.J['hand' + s], D.hand * 1.02]]; for (const q of this.heldPoints(P, s)) pts.push(q); raw[s][f] = need(pts); } }
      if (!firstRaw) firstRaw = { L: raw.L.map(v => v.clone()), R: raw.R.map(v => v.clone()) };
      if (!raw.L.some(v => v.lengthSq() > 1e-8) && !raw.R.some(v => v.lengthSq() > 1e-8)) break;
      for (const s of ['L', 'R']) { const e = env(raw[s]); this.corr[s] = this.corr[s].map((v, f) => v.clone().add(e[f])); }
    }
    this.cache = []; for (let f = 0; f < N; f++) this.cache.push(this._solve(f, { L: this.corr.L[f], R: this.corr.R[f] }));
    raw.L = firstRaw.L; raw.R = firstRaw.R;
    this.fixStats = { handFramesPushed: raw.L.filter(v => v.lengthSq() > 0).length + raw.R.filter(v => v.lengthSq() > 0).length,
      maxPush: Math.max(0, ...this.corr.L.map(v => v.length()), ...this.corr.R.map(v => v.length())), prepMs: performance.now() - t0 };
    return this;
  }
  heldPoints(P, s) { return (this.held || []).filter(h => h.hand === s && P.t >= h.t0 && P.t <= h.t1).flatMap(h => h.points ? h.points(P) : []); }
  pose(f) { return this.cache[Math.max(0, Math.min(this.cache.length - 1, f))]; }

  // QA: penetration of body capsules / hands into static colliders, foot sliding during stance
  audit() {
    const D = this.D; const stat = this.colliders.filter(c => !c.dynamic); const rep = { penetrations: [], footSlide: 0 };
    const caps = J => [['shinL', J.kneeL, J.ankleL, 0.024 * D.s], ['shinR', J.kneeR, J.ankleR, 0.024 * D.s], ['thighL', J.hipL, J.kneeL, 0.026 * D.s], ['thighR', J.hipR, J.kneeR, 0.026 * D.s],
      ['handL', J.handL, J.handL, D.hand], ['handR', J.handR, J.handR, D.hand], ['torso', J.pelvis, J.chest, 0.14 * D.s], ['head', J.head, J.head, D.headR * 0.9]];
    let prev = null;
    this.cache.forEach((P, f) => {
      for (const [nm, a, b, r] of caps(P.J)) for (let k = 0; k <= 4; k++) { const p = a.clone().lerp(b, k / 4);
        for (const c of stat) { const v = obbPush(p, r * 0.8, c, false); if (v && v.length() > 0.012) rep.penetrations.push({ frame: f, part: nm, collider: c.name, depth: +v.length().toFixed(3) }); } }
      if (prev) for (const s of ['L', 'R']) if (P.stance[s] && prev.stance[s]) rep.footSlide = Math.max(rep.footSlide, P.J['sole' + s].distanceTo(prev.J['sole' + s]));
      if (P.speed > 4.2 * D.s) rep.overspeed = (rep.overspeed || 0) + 1;   // beyond the run gait's range
      prev = P; });
    const seen = new Set(); rep.penetrations = rep.penetrations.filter(p => { const k = p.frame + p.part; if (seen.has(k)) return false; seen.add(k); return true; });
    return rep;
  }
}
