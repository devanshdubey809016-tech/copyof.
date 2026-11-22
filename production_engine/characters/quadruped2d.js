// Design-driven 2D illustrated toon QUADRUPED (elephant, horse) for 3D scenes, in the same visual language as character2d.js:
// flat fills, constant ink outlines, two-tone cel shading keyed to the shot's key light, shapes placed at their true 3D depth.
// Design JSON: { "kind": "quadruped", "species": "elephant" | "horse", "height": shoulder/withers height (m), "palette": {...},
//   "caparison": {color, trim} (circus blanket), "headdress": {color, trim, plume}, "harness": {color} (horse), "shadowTint": [] }
// Track (shot character entry): path keys {t, pos:[x,y], yaw?, face?, ease?: inOut|in|out|linear}, actions, expr — see
// documentation/architecture/CHARACTER_SYSTEM.md ("Quadrupeds"). Locomotion: four-beat lateral-sequence walk planned in
// DISTANCE (stance feet pinned in world space: no sliding), swing feet lift with speed; body bob, head nod, tail/ear motion.
import * as THREE from 'three';
import { SDFCanvas } from './sdf2d.js';

const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
const B2T = v => V(v[0], v[2] ?? 0, -v[1]);
const UP = V(0, 1, 0);
const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
const sm = (x, a, b) => { const u = clamp((x - a) / (b - a), 0, 1); return u * u * (3 - 2 * u); };
const ease = (u, k) => k === 'linear' ? u : k === 'in' ? u * u : k === 'out' ? 1 - (1 - u) * (1 - u) : u * u * (3 - 2 * u);
const fwdOf = y => V(Math.cos(y), 0, -Math.sin(y));
const angDiff = (a, b) => { let d = (b - a) % (2 * Math.PI); if (d > Math.PI) d -= 2 * Math.PI; if (d < -Math.PI) d += 2 * Math.PI; return d; };
const shade = (c, k = 0.7) => c.map((v, i) => v * k * [1, 0.97, 1.08][i]);

const SPECIES = {
  elephant: { ref: 2.8, stride: 1.75, duty: 0.66, lift: 0.26, phase: { LH: 0, LF: 0.25, RH: 0.5, RF: 0.75 },
    body: { f: 0, u: 1.86, a: [1.48, 0.9, 0.84] }, legs: { F: { f: 0.92, u: 1.62, lat: 0.43, r0: 0.25, r1: 0.215 }, H: { f: -0.98, u: 1.6, lat: 0.42, r0: 0.27, r1: 0.215 } },
    head: { f: 1.72, u: 2.3, R: 0.6 }, foot: 0.24 },
  horse: { ref: 1.6, stride: 1.45, duty: 0.62, lift: 0.18, phase: { LH: 0, LF: 0.25, RH: 0.5, RF: 0.75 },
    body: { f: 0, u: 1.22, a: [0.84, 0.33, 0.29] }, legs: { F: { f: 0.58, u: 1.12, lat: 0.15, r0: 0.05, r1: 0.034 }, H: { f: -0.6, u: 1.14, lat: 0.15, r0: 0.06, r1: 0.034 } },
    head: { f: 1.12, u: 1.9, R: 0.12 }, foot: 0.05 },
};

// ------------------------------------------------------------------------------------------------ motion (path, gait, actions)
class QuadRig {
  constructor(design, track, ctx) {
    this.design = design; this.track = track; this.ctx = ctx; this.fps = ctx.fps; this.N = ctx.frames;
    const SP = SPECIES[design.species] || SPECIES.elephant; this.SP = SP; this.s = (design.height || SP.ref) / SP.ref;
    this.colliders = ctx.colliders || []; this.fixStats = { handFramesPushed: 0, maxPush: 0, prepMs: 0 };
  }
  prepare() {
    const t0 = performance.now(), s = this.s, SP = this.SP, fps = this.fps;
    const gnd = (x, z) => (this.ctx.ground ? this.ctx.ground(x, z) : 0);   // shot ground_height (e.g. a bridge deck above the environment origin)
    const keys = (this.track.path || [{ t: 0, pos: [0, 0], yaw: 0 }]).map(k => { const p = B2T([k.pos[0], k.pos[1], 0]); p.y = gnd(p.x, p.z); return { ...k, p }; });
    this.tStart = Math.min(0, keys[0].t); const tEnd = (this.N - 1) / fps; const dt = 1 / fps;
    const posAt = t => { if (t <= keys[0].t) return keys[0].p.clone(); for (let i = 0; i < keys.length - 1; i++) { const a = keys[i], b = keys[i + 1];
      if (t <= b.t) { const u = ease((t - a.t) / Math.max(b.t - a.t, 1e-6), a.ease || 'linear'); return a.p.clone().lerp(b.p, u); } } return keys[keys.length - 1].p.clone(); };
    const yawKeyAt = t => { let y = null; for (const k of keys) if (k.t <= t + 1e-6 && k.yaw !== undefined) y = THREE.MathUtils.degToRad(k.yaw); return y; };
    const faceAt = t => { for (let i = 0; i < keys.length - 1; i++) if (t >= keys[i].t && t <= keys[i + 1].t && keys[i].face !== undefined) return THREE.MathUtils.degToRad(keys[i].face); return null; };
    const tab = []; let arc = 0, prev = posAt(this.tStart);
    let yaw = yawKeyAt(this.tStart); if (yaw === null) { const d = (keys[1] ? keys[1].p : keys[0].p).clone().sub(keys[0].p); yaw = d.length() > 1e-4 ? Math.atan2(-d.z, d.x) : 0; }
    for (let t = this.tStart; t <= tEnd + 1e-6; t += dt) {
      const p = posAt(t); const d = p.clone().sub(prev); const L = d.length(); arc += L; const speed = L / dt;
      let want = yaw; const fc = faceAt(t);
      if (fc !== null) want = fc; else if (speed > 0.05) want = Math.atan2(-d.z, d.x); else { const yk = yawKeyAt(t); if (yk !== null) want = yk; }
      yaw += angDiff(yaw, want) * Math.min(1, dt * 5.0);
      tab.push({ t, p, arc, speed, yaw }); prev = p;
    }
    for (let i = 0; i < tab.length; i++) { let a = 0, n = 0; for (let j = Math.max(0, i - 4); j <= Math.min(tab.length - 1, i + 4); j++) { a += tab[j].speed; n++; } tab[i].vs = a / n; }
    this.tab = tab;
    // arc -> ground point & heading (for footstep planning in distance)
    const arcPt = (sA) => { if (sA <= 0) { const r = tab[0]; return { p: r.p.clone().addScaledVector(fwdOf(r.yaw), sA), yaw: r.yaw }; }
      let lo = 0, hi = tab.length - 1; if (sA >= tab[hi].arc) { const r = tab[hi]; return { p: r.p.clone().addScaledVector(fwdOf(r.yaw), sA - r.arc), yaw: r.yaw }; }
      while (hi - lo > 1) { const m = (lo + hi) >> 1; if (tab[m].arc < sA) lo = m; else hi = m; }
      const a = tab[lo], b = tab[hi]; const f = (sA - a.arc) / Math.max(b.arc - a.arc, 1e-6); return { p: a.p.clone().lerp(b.p, f), yaw: a.yaw + angDiff(a.yaw, b.yaw) * f }; };
    const S = SP.stride * s, duty = SP.duty;
    const footAt = (leg, sd, arcNow) => {
      const L = SP.legs[leg]; const ph = SP.phase[sd + leg]; const c = arcNow / S + ph; const n = Math.floor(c); const u = c - n;
      const land = k => { const sl = (k - ph) * S + duty * S / 2; const r = arcPt(sl); const fb = fwdOf(r.yaw); const rt = fb.clone().cross(UP);   // body point at mid-stance + leg offset in the BODY frame (works when backing up)
        return r.p.clone().addScaledVector(fb, L.f * s).addScaledVector(rt, (sd === 'R' ? 1 : -1) * L.lat * s); };
      if (u < duty) return { pos: land(n), stance: true, w: 0 };
      const w = (u - duty) / (1 - duty); const e = w * w * w * (w * (w * 6 - 15) + 10); return { pos: land(n).lerp(land(n + 1), e), stance: false, w };
    };
    // actions
    const A = this.track.actions || []; const wgt = (a, t) => { const ei = a.ease_in ?? a.ease ?? 0.3, eo = a.ease_out ?? a.ease ?? 0.3;
      return sm(t, a.t0, a.t0 + Math.max(ei, 1e-3)) * (1 - sm(t, (a.t1 ?? 99) - Math.max(eo, 1e-3), a.t1 ?? 99)); };
    const resolve = (v, t) => this.ctx.resolveTarget ? this.ctx.resolveTarget(v, t) : (Array.isArray(v) ? B2T(v) : null);
    const exprAt = t => { let f = 'neutral'; for (const e of this.track.expr || []) if (e.t <= t) f = e.face; return f; };
    this.cache = []; let headYaw = 0, headPitch = 0;
    for (let f = 0; f < this.N; f++) {
      const t = f / fps; const i = clamp(Math.round((t - this.tStart) * fps), 0, tab.length - 1); const r = tab[i];
      const k = sm(r.vs, 0.05, 0.45 * s);   // gait intensity
      const fw = fwdOf(r.yaw), rt = fw.clone().cross(UP);
      const feet = {}; for (const leg of ['F', 'H']) for (const sd of ['L', 'R']) { const q = footAt(leg, sd, r.arc); q.lift = SP.lift * s * Math.sin(Math.PI * q.w) * k; feet[sd + leg] = q; }
      const cyc = r.arc / S * Math.PI * 2;
      const bob = (-0.035 * Math.cos(2 * cyc) * k + 0.012 * Math.sin(t * 1.3)) * s;   // two dips per stride + breathing
      const roll = 0.025 * Math.sin(cyc) * k;
      // head aim (look action) and nod / shake
      let wantY = 0, wantP = 0, nod = 0;
      for (const a of A) { const w = wgt(a, t); if (w <= 0) continue;
        if (a.type === 'look') { const tg = resolve(a.target, t); if (tg) { const hp = r.p.clone().addScaledVector(fw, SP.head.f * s).addScaledVector(UP, SP.head.u * s); const d = tg.clone().sub(hp);
          const yl = clamp(angDiff(r.yaw, Math.atan2(-d.z, d.x)), -0.6, 0.6); const pl = clamp(Math.atan2(d.y, Math.hypot(d.x, d.z)), -0.45, 0.5); wantY += yl * w; wantP += pl * w; } }
        if (a.type === 'nod') nod += 0.18 * Math.sin((t - a.t0) * 9) * w;
        if (a.type === 'shake') wantY += 0.3 * Math.sin((t - a.t0) * 10) * w;
        if (a.type === 'raise_head') wantP += (a.angle ?? 0.35) * w;
        if (a.type === 'lower_head') wantP -= (a.angle ?? 0.3) * w; }
      headYaw += (wantY - headYaw) * (f ? 0.25 : 1); headPitch += (wantP + nod - headPitch) * (f ? 0.25 : 1);
      // trunk / ears / tail (elephant), tail / ears (horse)
      let trunk = { up: 0, reach: null, reachW: 0, curl: 0 }, earFlap = 0.25 + 0.15 * Math.sin(t * 1.7);
      for (const a of A) { const w = wgt(a, t); if (w <= 0) continue;
        if (a.type === 'trunk') { if (a.pose === 'up') trunk.up = Math.max(trunk.up, w); else if (a.pose === 'curl') trunk.curl = Math.max(trunk.curl, w);
          else if (a.pose === 'reach' && a.target) { trunk.reach = resolve(a.target, t); trunk.reachW = Math.max(trunk.reachW, w); } }
        if (a.type === 'ears') earFlap += w * (0.5 + 0.5 * Math.sin((t - a.t0) * (a.speed ?? 7))); }
      const base = r.p.clone(); const body = base.clone().addScaledVector(UP, SP.body.u * s + bob).addScaledVector(fw, SP.body.f * s);
      const Hc = base.clone().addScaledVector(fw, SP.head.f * s).addScaledVector(UP, SP.head.u * s + bob * 1.4 + 0.03 * s * Math.cos(2 * cyc + 0.6) * k);
      const hf = fw.clone().applyAxisAngle(UP, headYaw); const hr = hf.clone().cross(UP); const hfP = hf.clone().applyAxisAngle(hr, headPitch).normalize(); const hu = hr.clone().cross(hfP).normalize();
      this.cache.push({ t, f, yaw: r.yaw, speed: r.speed, k, base, body, fw, rt, roll, feet, Hc, hf: hfP, hr, hu, headPitch, trunk, earFlap, cyc, face: exprAt(t),
        stance: { L: feet.LF.stance, R: feet.RF.stance } });
    }
    for (const P of this.cache) {   // engine-facing joints (targets, ordering, attachments)
      const tip = this.trunkPts(P).slice(-1)[0];
      P.J = { chest: P.body.clone(), pelvis: P.body.clone(), head: P.Hc.clone(), handL: tip.clone(), handR: tip.clone(), wristL: P.Hc.clone(), wristR: P.Hc.clone(),
        soleL: P.feet.LF.pos.clone(), soleR: P.feet.RF.pos.clone(), trunk: tip.clone() };
      P.frames = { chest: { u: UP.clone(), f: P.fw.clone(), r: P.rt.clone() }, head: { u: P.hu.clone(), f: P.hf.clone(), r: P.hr.clone() } };
      P.hand = { L: { pose: 'relaxed' }, R: { pose: 'relaxed' } };
    }
    this.fixStats.prepMs = performance.now() - t0; return this;
  }
  // trunk centre line (elephant): from the base under the face, rest = hanging with a slight forward curve
  trunkPts(P) {
    const s = this.s, R = this.SP.head.R * s; const L = 1.85 * s; const n = 10;
    const b0 = P.Hc.clone().addScaledVector(P.hf, R * 0.78).addScaledVector(P.hu, -R * 0.22);
    const sway = 0.12 * Math.sin(P.t * 1.1) + 0.08 * Math.sin(P.cyc) * P.k;
    let tip = b0.clone().addScaledVector(P.fw, 0.18 * s).addScaledVector(UP, -L * 0.93).addScaledVector(P.rt, sway * s);
    tip.y = Math.max(tip.y, P.base.y + 0.12 * s);
    let c1 = b0.clone().addScaledVector(P.hf, 0.35 * s).addScaledVector(UP, -0.3 * s);
    const tr = P.trunk;
    if (tr.up > 0) { const up = b0.clone().addScaledVector(P.hf, 0.55 * s).addScaledVector(UP, L * 0.78); tip.lerp(up, tr.up);
      c1.lerp(b0.clone().addScaledVector(P.hf, 0.75 * s).addScaledVector(UP, 0.15 * s), tr.up); }
    if (tr.reach && tr.reachW > 0) { const d = tr.reach.clone().sub(b0); const l = d.length(); const tg = b0.clone().addScaledVector(d.normalize(), Math.min(l, L * 0.97));
      tip.lerp(tg, tr.reachW); c1.lerp(b0.clone().lerp(tg, 0.45).addScaledVector(UP, 0.15 * s), tr.reachW); }
    if (tr.curl > 0) tip.lerp(b0.clone().addScaledVector(P.hf, 0.45 * s).addScaledVector(UP, -0.35 * s), tr.curl);
    const pts = []; for (let i = 0; i <= n; i++) { const u = i / n; pts.push(b0.clone().multiplyScalar((1 - u) * (1 - u)).addScaledVector(c1, 2 * u * (1 - u)).addScaledVector(tip, u * u)); }
    if (tr.up > 0) { const a = pts[n - 1], b = pts[n]; const d = b.clone().sub(a); pts[n] = b.clone().addScaledVector(P.hf, -0.12 * s * tr.up).addScaledVector(UP, -0.04 * s * tr.up); pts[n - 1] = a.clone().addScaledVector(d, 0.3); }
    return pts;
  }
  _at(t) { const i = clamp(Math.round((t - this.tStart) * this.fps), 0, this.tab.length - 1); const r = this.tab[i]; return { p: r.p.clone(), yaw: r.yaw, speed: r.speed }; }
  pose(f) { return this.cache[clamp(f, 0, this.cache.length - 1)]; }
  audit() {   // stance feet are pinned by construction; report the measured stance motion anyway (QA)
    let slide = 0; for (let f = 1; f < this.cache.length; f++) for (const k of ['LF', 'RF', 'LH', 'RH']) { const a = this.cache[f - 1].feet[k], b = this.cache[f].feet[k];
      if (a.stance && b.stance) slide = Math.max(slide, a.pos.distanceTo(b.pos)); }
    return { penetrations: [], footSlide: slide };
  }
}

// ------------------------------------------------------------------------------------------------ drawing
export function createQuadruped(design, track, ctx) {
  const t0 = performance.now();
  const rig = new QuadRig(design, track, ctx).prepare(); const SP = rig.SP, s = rig.s;
  const cv = new SDFCanvas(ctx.W, ctx.H, design.maxPrims || 200);
  const P0 = { skin: [0.6, 0.6, 0.64], ink: [0, 0, 0], ...(design.palette || {}) };
  P0.skinShade = P0.skinShade || shade(P0.skin, 0.72);
  const OW = design.outlinePx ?? 3.2, DW = design.detailPx ?? 2.2; const ink = P0.ink;
  const sp = design.species || 'elephant';

  // shadow proxy (invisible; shadow maps only)
  const proxyMat = new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false });
  const mk = g => { const m = new THREE.Mesh(g, proxyMat); m.matrixAutoUpdate = false; m.castShadow = true; m.layers.set(ctx.proxyLayer); ctx.root.add(m); return m; };
  const bodyM = mk(new THREE.SphereGeometry(1, 18, 12)); const headM = mk(new THREE.SphereGeometry(1, 14, 10));
  const legM = ['LF', 'RF', 'LH', 'RH'].map(() => mk(new THREE.CylinderGeometry(1, 1, 1, 10)));
  const trM = [0, 1, 2].map(() => mk(new THREE.CylinderGeometry(1, 1, 1, 8)));
  const segM = (A, B, r, m) => { const d = B.clone().sub(A); const q = new THREE.Quaternion().setFromUnitVectors(UP, d.clone().normalize()); m.matrix.compose(A.clone().add(B).multiplyScalar(0.5), q, V(r, Math.max(d.length(), 1e-3), r)); };

  // screen-space ellipse of an ellipsoid (centre c, three semi-axis vectors): image of the unit sphere under the local Jacobian
  function ellipsoid(c, ax, fill, ow, extra = {}) {
    if (cv.behind(c)) return null; const pc = cv.proj(c); const M = ax.map(a => { const q = cv.proj(c.clone().add(a)); return [q.x - pc.x, q.y - pc.y]; });
    let a = 0, b = 0, d = 0; for (const [x, y] of M) { a += x * x; b += x * y; d += y * y; }
    const tr = (a + d) / 2, df = Math.sqrt(Math.max(0, ((a - d) / 2) ** 2 + b * b)); const l1 = tr + df, l2 = Math.max(tr - df, 1e-4);
    let e1 = Math.abs(b) > 1e-6 ? [b, l1 - a] : (a >= d ? [1, 0] : [0, 1]); const n1 = Math.hypot(...e1); e1 = [e1[0] / n1, e1[1] / n1]; const e2 = [-e1[1], e1[0]];
    const U = [e1[0] * Math.sqrt(l1), e1[1] * Math.sqrt(l1)], W = [e2[0] * Math.sqrt(l2), e2[1] * Math.sqrt(l2)];
    cv.prims.push({ type: 2, A: [pc.x, pc.y, U[0], U[1]], B: [W[0], W[1], 0, 0], r: 0, ow, fill, shade: fill, sm: 0, za: pc.z, zb: pc.z, alpha: 1, ...extra });
    return { pc, U, W, r1: Math.sqrt(l1), r2: Math.sqrt(l2) };
  }
  // two-tone cel-shaded ellipsoid: shade colour + lit part shifted toward the key light (outline on the base only)
  function celEllipsoid(c, ax, fill, shd, ow, L2, extra = {}) {
    const e = ellipsoid(c, ax, shd, ow, extra); if (!e) return; const k = 0.9, off = 0.13 * e.r2;
    cv.prims.push({ type: 2, A: [e.pc.x + L2[0] * off, e.pc.y + L2[1] * off, e.U[0] * k, e.U[1] * k], B: [e.W[0] * k, e.W[1] * k, 0, 0], r: 0, ow: 0, fill, shade: fill, sm: 0, za: e.pc.z, zb: e.pc.z, alpha: extra.alpha ?? 1 });
  }
  // a tube along a polyline with one continuous outline (ink pass, then fill pass)
  function tube(pts, radii, fill, ow) {
    for (let i = 0; i < pts.length - 1; i++) { if (cv.behind(pts[i]) || cv.behind(pts[i + 1])) continue; const a = cv.proj(pts[i]), b = cv.proj(pts[i + 1]);
      const r = (radii[i] * cv.scale(pts[i]) + radii[i + 1] * cv.scale(pts[i + 1])) / 2; cv.prims.push({ type: 0, A: [a.x, a.y, b.x, b.y], B: [0, 0, 0, 0], r: r + ow, ow: 0, fill: ink, shade: ink, sm: 0, za: a.z, zb: b.z, alpha: 1, line: ink }); }
    for (let i = 0; i < pts.length - 1; i++) { if (cv.behind(pts[i]) || cv.behind(pts[i + 1])) continue; const a = cv.proj(pts[i]), b = cv.proj(pts[i + 1]);
      const r = (radii[i] * cv.scale(pts[i]) + radii[i + 1] * cv.scale(pts[i + 1])) / 2; cv.prims.push({ type: 0, A: [a.x, a.y, b.x, b.y], B: [0, 0, 0, 0], r, ow: 0, fill, shade: fill, sm: 0, za: a.z, zb: b.z, alpha: 1, line: fill }); }
  }
  const legPts = (P, key) => {   // root (inside the body), knee, ankle, foot centre
    const L = SP.legs[key[1]]; const sd = key[0] === 'R' ? 1 : -1; const ft = P.feet[key];
    const root = P.base.clone().addScaledVector(P.fw, L.f * s).addScaledVector(P.rt, sd * L.lat * s).addScaledVector(UP, L.u * s + (P.body.y - P.base.y - SP.body.u * s)).addScaledVector(P.rt, sd * P.roll * s);
    const foot = ft.pos.clone().addScaledVector(UP, SP.foot * s * 0.55 + ft.lift); const len = L.u * s - SP.foot * s * 0.55;
    const d = root.distanceTo(foot); const half = len / 2; const bend = Math.sqrt(Math.max(0, half * half - (d / 2) ** 2)) + 0.04 * s * Math.sin(Math.PI * ft.w);
    const dirB = sp === 'horse' && key[1] === 'H' ? -1 : 1;   // horse hock bends back; elephant knees / horse carpus forward
    const knee = root.clone().lerp(foot, 0.5).addScaledVector(P.fw, dirB * bend);
    return { root, knee, foot, ground: ft.pos, ft };
  };

  let lastStats = {};
  function update(f, camera, keyLightPos) {
    const tU = performance.now(); const P = rig.pose(f);
    const camPos = V().setFromMatrixPosition(camera.matrixWorld); const toCam = p => camPos.clone().sub(p).normalize();
    const L = ctx.sampleLight ? ctx.sampleLight(P.body, P) : null; if (L) cv.tint.set(...L); else cv.tint.set(1, 1, 1);
    cv.begin(camera);
    const pc = cv.proj(P.body); const lp = keyLightPos ? cv.proj(P.body.clone().add(keyLightPos.clone().sub(P.body).normalize().multiplyScalar(0.5))) : { x: pc.x + 1, y: pc.y + 1 };
    let lx = lp.x - pc.x, ly = lp.y - pc.y; const ll = Math.hypot(lx, ly) || 1; lx /= ll; ly /= ll; const L2 = [lx, ly];
    const side = Math.sign(P.rt.dot(toCam(P.body))) || 1;            // +1: right side faces the camera
    const front = P.fw.dot(toCam(P.body)); const kBody = cv.viewDepth(P.body);
    const skin = P0.skin, skinS = P0.skinShade;
    const BA = SP.body.a; const bodyAx = [P.fw.clone().multiplyScalar(BA[0] * s), UP.clone().multiplyScalar(BA[1] * s).addScaledVector(P.rt, P.roll * BA[1] * s), P.rt.clone().multiplyScalar(BA[2] * s)];
    const legs = ['LF', 'RF', 'LH', 'RH'].map(k => ({ k, ...legPts(P, k) }));
    // ---- legs (each its own depth key: far legs behind the body, near legs over it)
    for (const lg of legs) {
      const Ld = SP.legs[lg.k[1]]; const near = (lg.k[0] === 'R' ? 1 : -1) === side;
      cv.group('leg' + lg.k, cv.viewDepth(lg.knee) + (near ? -0.02 : 0.02), () => {
        const col = near ? skin : shade(skin, 0.86);
        if (sp === 'elephant') {
          tube([lg.root, lg.knee, lg.foot], [Ld.r0 * s, Ld.r0 * s * 0.92, Ld.r1 * s], col, OW);
          ellipsoid(lg.foot.clone().addScaledVector(UP, -SP.foot * s * 0.25), [P.fw.clone().multiplyScalar(SP.foot * s * 1.12), UP.clone().multiplyScalar(SP.foot * s * 0.42), P.rt.clone().multiplyScalar(SP.foot * s * 1.05)], col, OW);
          const nf = P.fw.dot(toCam(lg.foot)) > -0.2;   // toenails toward the camera
          if (nf) for (const k of [-1, 0, 1]) cv.circ(lg.foot.clone().addScaledVector(P.fw, SP.foot * s * 0.95).addScaledVector(P.rt, k * 0.09 * s).addScaledVector(UP, -SP.foot * s * 0.2), 0.042 * s, P0.nail || [0.93, 0.9, 0.82], P0.nail || [0.93, 0.9, 0.82], DW * 0.8, 0);
          for (const u of [0.35, 0.55]) { const c = lg.knee.clone().lerp(lg.foot, u); const rr = THREE.MathUtils.lerp(Ld.r0, Ld.r1, u) * s * 0.7;   // skin creases
            cv.seg(c.clone().addScaledVector(P.fw, -rr).addScaledVector(UP, 0.02 * s), c.clone().addScaledVector(P.fw, rr * 0.4), 0, ink, 0, { r: DW * 0.45, alpha: 0.55 }); }
        } else {
          cv.seg(lg.root, lg.knee, Ld.r0 * s, col, OW); cv.seg(lg.knee, lg.foot, Ld.r1 * s, col, OW);
          cv.seg(lg.foot, lg.foot.clone().addScaledVector(UP, -SP.foot * s * 0.8).addScaledVector(P.fw, 0.02 * s), 0.045 * s, P0.hoof || [0.1, 0.08, 0.07], OW);
        }
      });
    }
    // ---- tail
    cv.group('tail', kBody + (front > 0.3 ? 0.03 : -0.03), () => {
      const r0 = P.body.clone().addScaledVector(P.fw, -BA[0] * s * 0.96).addScaledVector(UP, BA[1] * s * 0.25);
      const sw = 0.25 * Math.sin(P.t * 2.1) + 0.15 * Math.sin(P.cyc) * P.k;
      if (sp === 'elephant') { const e = r0.clone().addScaledVector(UP, -0.85 * s).addScaledVector(P.fw, -0.12 * s).addScaledVector(P.rt, sw * 0.25 * s);
        tube([r0, r0.clone().lerp(e, 0.5).addScaledVector(P.fw, -0.06 * s), e], [0.045 * s, 0.03 * s, 0.022 * s], skin, OW);
        ellipsoid(e.clone().addScaledVector(UP, -0.07 * s), [UP.clone().multiplyScalar(0.1 * s), P.fw.clone().multiplyScalar(0.045 * s), P.rt.clone().multiplyScalar(0.045 * s)], P0.tuft || [0.12, 0.11, 0.12], DW);
      } else { const tc = P0.mane || [0.12, 0.07, 0.04]; const e = r0.clone().addScaledVector(UP, -0.7 * s).addScaledVector(P.fw, -0.18 * s).addScaledVector(P.rt, sw * 0.3 * s);
        cv.band(r0, e, 0.05 * s, 0.085 * s, tc, shade(tc), OW, 8, 0); }
    });
    // ---- body (+ circus blanket on the visible flank)
    cv.group('body', kBody, () => {
      celEllipsoid(P.body, bodyAx, skin, skinS, OW, L2);
      if (sp === 'elephant') {   // spine ridge line + belly crease give the mass a readable top/bottom
        const vis = sm(Math.abs(P.rt.dot(toCam(P.body))), 0.2, 0.5);
        if (vis > 0) cv.seg(P.body.clone().addScaledVector(P.fw, -BA[0] * s * 0.6).addScaledVector(UP, -BA[1] * s * 0.82).addScaledVector(P.rt, side * BA[2] * s * 0.4),
          P.body.clone().addScaledVector(P.fw, BA[0] * s * 0.3).addScaledVector(UP, -BA[1] * s * 0.9).addScaledVector(P.rt, side * BA[2] * s * 0.4), 0, ink, 0, { r: DW * 0.45, alpha: 0.45 * vis });
      }
      const cp = design.caparison; if (cp) {
        const vis = sm(Math.abs(P.rt.dot(toCam(P.body))), 0.12, 0.4);
        if (vis > 0) {
          const S = (fx, uy) => { const lat = Math.sqrt(Math.max(0, 1 - fx * fx - uy * uy)) * 1.03; return P.body.clone().addScaledVector(P.fw, fx * BA[0] * s).addScaledVector(UP, uy * BA[1] * s).addScaledVector(P.rt, side * lat * BA[2] * s); };
          const top0 = S(-0.5, 0.86), top1 = S(0.42, 0.86), bot1 = S(0.4, -0.34), bot0 = S(-0.5, -0.34);
          const q = [top0, top1, bot1, bot0].map(p => cv.proj(p)); if (![top0, top1, bot1, bot0].some(p => cv.behind(p))) {
            const zc = (q[0].z + q[2].z) / 2; cv.quad([q[0], q[1], q[2], q[3]], cp.color || [0.75, 0.1, 0.12], cp.color || [0.75, 0.1, 0.12], DW, 6, 0, zc, { alpha: vis });
            const tr = cp.trim || [0.95, 0.75, 0.2]; const tb = [S(-0.53, -0.27), S(0.43, -0.27), S(0.42, -0.39), S(-0.53, -0.39)].map(p => cv.proj(p));
            cv.quad(tb, tr, tr, DW, 3, 0, zc, { alpha: vis });
            for (let i = 0; i <= 9; i++) { const fx = -0.5 + i * 0.1; const a = S(fx, -0.39), b = a.clone().addScaledVector(UP, -0.09 * s); cv.seg(a, b, 0.018 * s, tr, DW * 0.8, { alpha: vis }); }
            const star = S(-0.04, 0.3); cv.circ(star, 0.13 * s, tr, tr, DW, 0, { alpha: vis }); cv.circ(star, 0.065 * s, cp.color || [0.75, 0.1, 0.12], cp.color || [0.75, 0.1, 0.12], DW * 0.7, 0, { alpha: vis });
          }
        }
      }
      const hn = design.harness; if (hn && sp === 'horse') { const vis = sm(Math.abs(P.rt.dot(toCam(P.body))), 0.1, 0.4);   // girth strap + back pad
        const S = (fx, uy) => { const lat = Math.sqrt(Math.max(0, 1 - fx * fx - uy * uy)) * 1.04; return P.body.clone().addScaledVector(P.fw, fx * BA[0] * s).addScaledVector(UP, uy * BA[1] * s).addScaledVector(P.rt, side * lat * BA[2] * s); };
        cv.seg(S(0.35, 0.95), S(0.38, -0.92), 0.035 * s, hn.color || [0.1, 0.07, 0.05], DW, { alpha: vis }); cv.seg(S(0.2, 0.97), S(0.5, 0.9), 0.05 * s, hn.color || [0.1, 0.07, 0.05], DW, { alpha: vis });
        cv.seg(S(0.75, 0.2), S(-0.85, 0.15), 0.022 * s, hn.color || [0.1, 0.07, 0.05], DW * 0.8, { alpha: vis }); }
    });
    // ---- head, ears, trunk / neck
    const headFront = front > -0.35; const kHead = headFront ? Math.min(cv.viewDepth(P.Hc), kBody - 0.02) : Math.max(cv.viewDepth(P.Hc), kBody + 0.02);
    const R = SP.head.R * s; const HL = (x, y, z) => P.Hc.clone().addScaledVector(P.hr, x * R).addScaledVector(P.hu, y * R).addScaledVector(P.hf, z * R);
    const face = P.face;
    const drawEye = (sx) => {
      const e = sp === 'elephant' ? HL(sx * 0.6, 0.1, 0.56) : HL(sx * 0.75, 0.6, 0.75);
      const n = e.clone().sub(P.Hc).normalize(); const vis = sm(n.dot(toCam(e)), 0.0, 0.3); if (vis <= 0) return;
      const er = (sp === 'elephant' ? 0.095 : 0.22) * R; const open = { surprised: 1.15, afraid: 1.15, worried: 1.0, happy: 0.35, determined: 0.6, focused: 0.65, calm: 0.7 }[face] ?? 0.85;
      if (face === 'happy') { cv.seg(e.clone().addScaledVector(P.hf, -er).addScaledVector(P.hu, -er * 0.2), e.clone().addScaledVector(P.hu, er * 0.5), 0, ink, 0, { r: DW * 0.7, alpha: vis });
        cv.seg(e.clone().addScaledVector(P.hu, er * 0.5), e.clone().addScaledVector(P.hf, er).addScaledVector(P.hu, -er * 0.2), 0, ink, 0, { r: DW * 0.7, alpha: vis }); }
      else { cv.ell3(e, P.hf.clone().multiplyScalar(er * 0.85), P.hu.clone().multiplyScalar(er * open), ink, 0, 2, 0, { alpha: vis });
        cv.circ(e.clone().addScaledVector(P.hu, er * 0.35 * open).addScaledVector(P.hf, er * 0.25), er * 0.28, [1, 1, 1], [1, 1, 1], 0, 0, { alpha: vis }); }
      const browY = { worried: 0.32, surprised: 0.42, afraid: 0.4, determined: 0.12, focused: 0.15, angry: 0.08 }[face] ?? 0.24; const tilt = { worried: 0.12, afraid: 0.12, determined: -0.1, angry: -0.14 }[face] ?? 0;
      const b0 = e.clone().addScaledVector(P.hu, er * (1.3 + browY * 3)).addScaledVector(P.hf, er * 1.2).addScaledVector(P.hu, tilt * er * 3);
      const b1 = e.clone().addScaledVector(P.hu, er * (1.2 + browY * 3)).addScaledVector(P.hf, -er * 1.1);
      cv.seg(b0, b1, 0, ink, 0, { r: DW * 0.8, alpha: vis });
    };
    if (sp === 'elephant') {
      const ear = sd => {   // flat disc behind the head, spread sideways; flaps with earFlap
        const fl = P.earFlap; const out = P.hr.clone().multiplyScalar(sd * (0.55 + 0.35 * fl)).addScaledVector(P.hf, -(0.83 - 0.3 * fl)).normalize();
        const c = HL(sd * 0.72, 0.08, -0.2).addScaledVector(out, R * 0.5);
        return { c, ax: [P.hu.clone().multiplyScalar(R * 0.88), out.clone().multiplyScalar(R * 0.62), out.clone().cross(P.hu).normalize().multiplyScalar(R * 0.06)] };
      };
      for (const sd of [-1, 1]) { const near = sd === side; const e = ear(sd);
        const k = near ? (headFront ? kHead - 0.006 : kHead - 0.006) : (headFront ? kBody + 0.01 : kHead + 0.01);
        cv.group('ear' + sd, k, () => { celEllipsoid(e.c, e.ax, skin, skinS, OW, L2); const inner = e.c.clone().addScaledVector(toCam(e.c), 0.02 * s);
          if (near) ellipsoid(inner.addScaledVector(e.ax[1].clone().normalize(), -R * 0.1), [e.ax[0].clone().multiplyScalar(0.68), e.ax[1].clone().multiplyScalar(0.55), e.ax[2]], P0.earInner || [0.78, 0.62, 0.64], 0, { alpha: 0.9 }); });
      }
      cv.group('head', kHead, () => {
        cv.circ(P.Hc, R, skin, skinS, OW, 1);
        cv.circ(HL(0, 0.55, 0.42), R * 0.42, skin, skin, 0, 0);   // forehead dome
        const hd = design.headdress; if (hd) {   // circus head cap + plume
          cv.cap(P.Hc, R * 1.02, P.hu.clone().multiplyScalar(0.8).addScaledVector(P.hf, 0.45).normalize(), 0.7, hd.color || [0.75, 0.1, 0.12], DW);
          const t0p = HL(0, 0.92, 0.35), t1p = HL(0, 1.45, 0.2).addScaledVector(P.hf, -0.08 * s * Math.sin(P.t * 2.3));
          cv.seg(t0p, t1p, 0.025 * s, hd.trim || [0.95, 0.75, 0.2], DW); ellipsoid(t1p.clone().addScaledVector(P.hu, 0.12 * s), [P.hu.clone().multiplyScalar(0.2 * s), P.hf.clone().multiplyScalar(0.07 * s), P.hr.clone().multiplyScalar(0.07 * s)], hd.plume || [0.98, 0.95, 0.9], DW);
          cv.circ(HL(0, 0.8, 0.62), 0.07 * s, hd.trim || [0.95, 0.75, 0.2], hd.trim || [0.95, 0.75, 0.2], DW, 0);
        }
        for (const sx of [-1, 1]) drawEye(sx);
        if (design.tusks !== false) for (const sx of [-1, 1]) { const a = HL(sx * 0.32, -0.4, 0.62), b = a.clone().addScaledVector(P.hf, 0.22 * s).addScaledVector(UP, -0.06 * s);
          const vis = sm(HL(sx * 0.32, -0.4, 0.62).sub(P.Hc).normalize().dot(toCam(a)), -0.3, 0.2); if (vis > 0) cv.seg(a, b, 0.032 * s, [0.96, 0.93, 0.84], DW, { alpha: vis }); }
        // mouth (side view): under the trunk base
        for (const sx of [-1, 1]) { const m = HL(sx * 0.42, -0.52, 0.45); const vis = sm(m.clone().sub(P.Hc).normalize().dot(toCam(m)), 0.1, 0.4); if (vis <= 0) continue;
          const curve = face === 'happy' || face === 'smile' ? 0.06 : face === 'worried' || face === 'afraid' ? -0.03 : 0.025;
          cv.seg(m.clone().addScaledVector(P.hf, -0.1 * s), m.clone().addScaledVector(P.hu, -curve * s), 0, ink, 0, { r: DW * 0.6, alpha: vis }); cv.seg(m.clone().addScaledVector(P.hu, -curve * s), m.clone().addScaledVector(P.hf, 0.06 * s).addScaledVector(P.hu, 0.02 * s), 0, ink, 0, { r: DW * 0.6, alpha: vis }); }
      });
      cv.group('trunk', headFront ? kHead - 0.004 : kHead + 0.004, () => {
        const pts = rig.trunkPts(P); const rad = pts.map((p, i) => (0.2 - 0.13 * i / (pts.length - 1)) * s);
        tube(pts, rad, skin, OW);
        for (let i = 2; i < pts.length - 1; i++) { const d = pts[i + 1].clone().sub(pts[i - 1]).normalize(); const n = d.clone().cross(toCam(pts[i])).normalize();   // trunk rings
          cv.seg(pts[i].clone().addScaledVector(n, rad[i] * 0.75), pts[i].clone().addScaledVector(n, -rad[i] * 0.75), 0, ink, 0, { r: DW * 0.4, alpha: 0.5 }); }
        const tip = pts[pts.length - 1]; cv.circ(tip, rad[rad.length - 1] * 0.55, skinS, skinS, DW * 0.6, 0);
      });
    } else {   // horse: neck, head, ears, mane
      const withers = P.body.clone().addScaledVector(P.fw, BA[0] * s * 0.62).addScaledVector(UP, BA[1] * s * 0.35);
      const poll = P.Hc.clone(); const muzzle = poll.clone().addScaledVector(P.hf, 0.36 * s).addScaledVector(P.hu, -0.42 * s);
      cv.group('neck', headFront ? kBody - 0.01 : kBody + 0.01, () => {
        const n0 = withers.clone().addScaledVector(UP, -0.1 * s), n1 = poll.clone().addScaledVector(P.hu, -0.08 * s).addScaledVector(P.hf, -0.04 * s);
        const ax = n1.clone().sub(n0); const half = ax.length() / 2; const c = n0.clone().add(n1).multiplyScalar(0.5); const d = ax.normalize(); const side3 = d.clone().cross(P.hr).normalize();
        celEllipsoid(c, [d.clone().multiplyScalar(half * 1.12), side3.clone().multiplyScalar(0.15 * s), P.hr.clone().multiplyScalar(0.1 * s)], skin, skinS, OW, L2);
        const mc = P0.mane || [0.12, 0.07, 0.04]; const m0 = n0.clone().addScaledVector(side3, 0.12 * s).addScaledVector(d, -0.05 * s), m1 = n1.clone().addScaledVector(side3, 0.07 * s).addScaledVector(d, 0.06 * s);
        tube([m0, m0.clone().lerp(m1, 0.5).addScaledVector(side3, 0.035 * s), m1], [0.04 * s, 0.045 * s, 0.03 * s], mc, OW);
      });
      cv.group('head', headFront ? kHead - 0.012 : kHead + 0.012, () => {
        const d = muzzle.clone().sub(poll); const L = d.length(); d.normalize(); const up3 = P.hr.clone().cross(d).normalize();
        for (const sx of [-1, 1]) cv.seg(poll.clone().addScaledVector(P.hr, sx * 0.04 * s).addScaledVector(up3, 0.05 * s), poll.clone().addScaledVector(P.hr, sx * 0.05 * s).addScaledVector(up3, 0.06 * s).addScaledVector(d, -0.1 * s).addScaledVector(P.hu, 0.1 * s), 0.024 * s, skin, OW);
        celEllipsoid(poll.clone().addScaledVector(d, L * 0.42), [d.clone().multiplyScalar(L * 0.6), up3.clone().multiplyScalar(0.105 * s), P.hr.clone().multiplyScalar(0.085 * s)], skin, skinS, OW, L2);
        ellipsoid(muzzle.clone().addScaledVector(d, -0.03 * s), [d.clone().multiplyScalar(0.085 * s), up3.clone().multiplyScalar(0.075 * s), P.hr.clone().multiplyScalar(0.072 * s)], P0.muzzle || shade(skin, 0.6), DW);
        for (const sx of [-1, 1]) { const nn = muzzle.clone().addScaledVector(P.hr, sx * 0.045 * s).addScaledVector(up3, 0.015 * s); if (sm(P.hr.clone().multiplyScalar(sx).addScaledVector(d, 0.6).normalize().dot(toCam(nn)), 0, 0.3) > 0) cv.circ(nn, 0.012 * s, ink, ink, 0, 0); }
        if (P0.blaze) { const v = sm(d.clone().addScaledVector(up3, 1).normalize().dot(toCam(poll)), 0.1, 0.5); if (v > 0) ellipsoid(poll.clone().addScaledVector(d, L * 0.3).addScaledVector(up3, 0.1 * s), [d.clone().multiplyScalar(0.035 * s), P.hr.clone().multiplyScalar(0.02 * s), up3.clone().multiplyScalar(0.005 * s)], P0.blaze, 0, { alpha: v }); }
        for (const sx of [-1, 1]) { const e = poll.clone().addScaledVector(d, L * 0.2).addScaledVector(P.hr, sx * 0.08 * s).addScaledVector(up3, 0.035 * s); const nrm = P.hr.clone().multiplyScalar(sx).addScaledVector(up3, 0.3).normalize(); const vis = sm(nrm.dot(toCam(e)), 0, 0.3);
          if (vis > 0) { cv.ell3(e, d.clone().multiplyScalar(0.022 * s), up3.clone().multiplyScalar(0.024 * s * (face === 'surprised' ? 1.3 : 1)), ink, 0, 2, 0, { alpha: vis }); cv.circ(e.clone().addScaledVector(up3, 0.01 * s).addScaledVector(d, -0.006 * s), 0.006 * s, [1, 1, 1], [1, 1, 1], 0, 0, { alpha: vis }); } }
        const hn = design.harness; if (hn) { const hc = hn.color || [0.1, 0.07, 0.05]; const vis = sm(Math.abs(P.hr.dot(toCam(poll))), 0.15, 0.4);
          const band = (u, w) => cv.seg(poll.clone().addScaledVector(d, L * u).addScaledVector(up3, 0.1 * s).addScaledVector(P.hr, side * 0.07 * s), poll.clone().addScaledVector(d, L * u).addScaledVector(up3, -0.09 * s).addScaledVector(P.hr, side * 0.07 * s), w * s, hc, DW * 0.7, { alpha: vis });
          band(0.75, 0.016); band(0.08, 0.014); cv.seg(poll.clone().addScaledVector(d, L * 0.08).addScaledVector(P.hr, side * 0.075 * s).addScaledVector(up3, 0.02 * s), poll.clone().addScaledVector(d, L * 0.75).addScaledVector(P.hr, side * 0.075 * s).addScaledVector(up3, 0.03 * s), 0.012 * s, hc, DW * 0.7, { alpha: vis });
          const bl = poll.clone().addScaledVector(d, L * 0.36).addScaledVector(P.hr, side * 0.1 * s).addScaledVector(up3, 0.04 * s); ellipsoid(bl, [d.clone().multiplyScalar(0.06 * s), up3.clone().multiplyScalar(0.05 * s), P.hr.clone().multiplyScalar(0.006 * s)], hn.blinker || hc, DW * 0.7, { alpha: vis }); }
      });
    }
    const n = cv.flush(L2, ink);
    // shadow proxy
    bodyM.matrix.compose(P.body, new THREE.Quaternion().setFromAxisAngle(UP, P.yaw), V(BA[0] * s * 0.95, BA[1] * s * 0.95, BA[2] * s * 0.95));
    headM.matrix.compose(P.Hc, new THREE.Quaternion(), V(R * 0.9, R * 0.9, R * 0.9));
    legs.forEach((lg, i) => segM(lg.root, lg.foot, SP.legs[lg.k[1]].r0 * s * 0.85, legM[i]));
    if (sp === 'elephant') { const tp = rig.trunkPts(P); segM(tp[0], tp[3], 0.16 * s, trM[0]); segM(tp[3], tp[6], 0.12 * s, trM[1]); segM(tp[6], tp[10], 0.08 * s, trM[2]); }
    else { const withers = P.body.clone().addScaledVector(P.fw, BA[0] * s * 0.62).addScaledVector(UP, BA[1] * s * 0.35); segM(withers, P.Hc, 0.12 * s, trM[0]);
      segM(P.Hc, P.Hc.clone().addScaledVector(P.hf, 0.36 * s).addScaledVector(P.hu, -0.42 * s), 0.07 * s, trM[1]); trM[2].matrix.makeScale(0, 0, 0); }
    // contact occlusion spheres: four feet + belly
    const sph = legs.map(lg => [...lg.ground.toArray(), (sp === 'elephant' ? 0.4 : 0.12) * s]); sph.push([...P.body.clone().setY(P.base.y + 0.3 * s).toArray(), BA[0] * 0.55 * s]);
    lastStats = { prims: n, overflow: cv.overflow, ms: performance.now() - tU };
    return { spheres: sph, stats: lastStats, pose: P };
  }
  return { mesh: cv.mesh, depthMesh: cv.depthMesh, canvas: cv, rig, update, initMs: performance.now() - t0, fixStats: rig.fixStats };
}
