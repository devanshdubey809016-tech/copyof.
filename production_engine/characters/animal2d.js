// 2D illustrated toon quadrupeds (cattle, big cats) for 3D scenes — same visual language as character2d.js: flat fills, two-tone
// cel shading, constant ink outlines, true-depth primitives, invisible 3D shadow proxy, contact spheres.
// Design JSON: { "kind": "quadruped", "species": "cow" | "lion", "scale": 1, "palette": {...}, overrides of SPECIES fields }.
// Track (shot.characters[]): path (same as humans: walking/turning, heading tables from Rig), actions: look {target}, graze, crouch
// {amount}, tail {mode: swish|low|up|tuck}, ears {amount: -1 back .. 1 forward}; expr keys (ANIMAL_FACES); chew [[t0,t1]];
// paint [{t, L, R}] (painted rump eyes, 0..1 progress; design.rump_eyes.painted = true draws them finished).
// Gait: phase integrated from distance travelled (+ turning), 4-beat lateral walk; stance feet pinned in world space, swing feet
// travel between planned plants (under the hip/shoulder at mid-stance); a swing interrupted by a stop closes onto the rest point.
import * as THREE from 'three';
import { SDFCanvas } from './sdf2d.js';
import { Rig, ik2 } from '../animation/rig.js';

const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
const UP = V(0, 1, 0);
const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
const smooth = x => { x = clamp(x, 0, 1); return x * x * (3 - 2 * x); };
const lerp = (a, b, t) => a + (b - a) * t;
const angDiff = (a, b) => { let d = b - a; while (d > Math.PI) d -= 2 * Math.PI; while (d < -Math.PI) d += 2 * Math.PI; return d; };
const yawVec = y => V(Math.cos(y), 0, -Math.sin(y));
const D2R = Math.PI / 180;
const shadeC = (c, k = 0.66) => c.map((v, i) => v * k * [1, 0.97, 1.08][i]);

export const ANIMAL_FACES = {
  neutral: { eye: 1, brow: 0, browAng: 0, ears: 0, open: 0, sclera: 0, asym: 0, smile: 0 },
  focused: { eye: 0.55, brow: -0.6, browAng: 0.8, ears: 0.5, open: 0, sclera: 0, asym: 0, smile: 0 },
  surprised: { eye: 1.45, brow: 1.2, browAng: -0.4, ears: -1, open: 0.55, sclera: 1, asym: 0, smile: 0 },
  annoyed: { eye: 0.5, brow: -0.3, browAng: -0.8, ears: -0.5, open: 0, sclera: 0, asym: 0, smile: -0.6 },
  puzzled: { eye: 1.1, brow: 0.4, browAng: -0.2, ears: 0.2, open: 0, sclera: 0.6, asym: 1, smile: 0 },
  content: { eye: 0.35, brow: 0.2, browAng: 0, ears: 0, open: 0, sclera: 0, asym: 0, smile: 0.7 },
  afraid: { eye: 1.3, brow: 0.9, browAng: -1, ears: -1, open: 0.3, sclera: 1, asym: 0, smile: -0.4 },
};
// body-local frame: x forward, y up, z right (metres for scale 1). a/b/c = torso semi-axes, h = torso centre height.
const SPECIES = {
  cow: {
    body: { a: 0.72, b: 0.36, c: 0.30, h: 0.95, pitch: 0 },
    legs: { fx: 0.47, hx: -0.50, z: 0.17, ay: -0.13, upperF: 0.42, lowerF: 0.41, upperH: 0.46, lowerH: 0.43, rU: 0.082, rL: 0.056, foot: 0.06, lift: 0.10, footShape: 'hoof' },
    neck: { x: 0.56, y: 0.12, len: 0.30, r: 0.17, pitch: 12, yawMax: 115 },
    head: { len: 0.25, h: 0.165, w: 0.15, pitch: -50, fwd: 0.13, muzzle: [0.15, 0.115, 0.13, 0.20, -0.035], eyes: [0.05, 0.07, 0.125], eyeSide: true, eyeR: 0.025 },
    horns: { base: [-0.09, 0.12, 0.09], segs: [[-0.02, 0.02, 0.10], [-0.05, 0.075, 0.025]], r: 0.022 },
    ears: { at: [-0.07, 0.03, 0.135], len: 0.12, w: 0.05, droop: 0.25 },
    tail: { base: [-0.69, 0.26], pts: [[-0.08, -0.32, 0], [-0.02, -0.36, 0]], r: 0.024, tuft: [0.04, 0.09], swing: 0.12 },
    stride: 1.0, duty: 0.64, turnStep: 0.35,
  },
  lion: {
    body: { a: 0.62, b: 0.26, c: 0.21, h: 0.70, pitch: 0 },
    legs: { fx: 0.42, hx: -0.44, z: 0.13, ay: -0.07, upperF: 0.33, lowerF: 0.32, upperH: 0.38, lowerH: 0.34, rU: 0.074, rL: 0.054, foot: 0.065, lift: 0.09, footShape: 'paw' },
    neck: { x: 0.50, y: 0.10, len: 0.26, r: 0.13, pitch: 22, yawMax: 120 },
    head: { len: 0.17, h: 0.165, w: 0.165, pitch: -6, fwd: 0.07, muzzle: [0.10, 0.085, 0.11, 0.13, -0.065], eyes: [0.125, 0.05, 0.07], eyeSide: false },
    ears: { at: [-0.03, 0.14, 0.10], round: 0.05 },
    tail: { base: [-0.60, 0.12], pts: [[-0.2, -0.30, 0], [-0.22, -0.18, 0], [-0.12, 0.08, 0]], r: 0.03, tuft: [0.05, 0.075], swing: 0.07 },
    stride: 1.0, duty: 0.62, turnStep: 0.3,
  },
};
const merge = (a, b) => { const o = { ...a }; for (const [k, v] of Object.entries(b || {})) o[k] = v && typeof v === 'object' && !Array.isArray(v) && a[k] && typeof a[k] === 'object' ? merge(a[k], v) : v; return o; };

// eased action weight (t0..t1 with blend in/out)
const wAct = (a, t) => { if (t < a.t0 || t > (a.t1 ?? 1e9)) return 0; const ei = a.ease_in ?? a.ease ?? 0.35, eo = a.ease_out ?? a.ease ?? 0.35;
  return Math.min(ei > 0 ? smooth((t - a.t0) / ei) : 1, eo > 0 ? smooth(((a.t1 ?? 1e9) - t) / eo) : 1) * (a.w ?? 1); };

export function createAnimal(design, track, ctx) {
  const t00 = performance.now();
  const S = merge(SPECIES[design.species] || SPECIES.cow, design); const k = design.scale ?? 1;
  const B = S.body, L = S.legs, NK = S.neck, HD = S.head, TL = S.tail;
  const PAL = { body: [0.35, 0.22, 0.14], ink: [0, 0, 0], muzzle: [0.80, 0.66, 0.62], hoof: [0.12, 0.10, 0.09], horn: [0.93, 0.88, 0.74], hornTip: [0.30, 0.26, 0.22],
    mane: [0.45, 0.25, 0.10], tuft: [0.15, 0.10, 0.07], eyeWhite: [1, 1, 1], nose: [0.20, 0.12, 0.12], ...(design.palette || {}) };
  PAL.shade = PAL.shade || shadeC(PAL.body); PAL.muzzleShade = PAL.muzzleShade || shadeC(PAL.muzzle, 0.8);
  const OW = design.outlinePx ?? 3.2, DW = design.detailPx ?? 2.2;
  const fps = ctx.fps, N = ctx.frames, T = N / fps;
  const cv = new SDFCanvas(ctx.W, ctx.H, design.maxPrims || 200);
  const ground = ctx.ground || (() => 0);
  const seed = (design.id || 'a').split('').reduce((a, c) => a * 31 + c.charCodeAt(0) | 0, 7); const ph0 = (Math.abs(seed) % 1000) / 1000 * 6.28;
  // ---------------- path & heading (shared with the human rig)
  const pr = Object.create(Rig.prototype); pr.track = track; pr.T = T; pr._pathTables();
  const tab = pr.tab, dt = pr.tabDt;
  const acts = (track.actions || []).map(a => ({ ...a, t0: a.t0 ?? 0, t1: a.t1 ?? 1e9 }));
  const actW = (type, t) => acts.filter(a => a.type === type).map(a => [a, wAct(a, t)]).filter(x => x[1] > 0);
  const crouchAt = t => actW('crouch', t).reduce((m, [a, w]) => Math.max(m, (a.amount ?? 1) * w), 0);
  // ---------------- gait phase (distance + turning) and footfalls
  let Phi = 0; for (let i = 0; i < tab.length; i++) { const r = tab[i];
    if (i) { const ds = r.p.distanceTo(tab[i - 1].p) + Math.abs(angDiff(tab[i - 1].yaw, r.yaw)) * S.turnStep * k; const sp = r.speed;
      const Ls = S.stride * k * (0.55 + 0.45 * clamp(sp / 1.1, 0.3, 2.6)) * (1 - 0.35 * crouchAt(r.t)); Phi += ds / Ls; }
    r.phi = Phi; }
  const tAtPhi = (phi) => { let lo = 0, hi = tab.length - 1; if (tab[hi].phi < phi) return null; while (hi - lo > 1) { const m = (lo + hi) >> 1; if (tab[m].phi < phi) lo = m; else hi = m; } return tab[hi].t; };
  const LEGS = [ { id: 'LH', x: L.hx, z: -L.z, off: 0.0, hind: true }, { id: 'LF', x: L.fx, z: -L.z, off: 0.25 }, { id: 'RH', x: L.hx, z: L.z, off: 0.5, hind: true }, { id: 'RF', x: L.fx, z: L.z, off: 0.75 } ];
  const anchorG = (t, lg) => { const r = pr._at(t); const f = yawVec(r.yaw), rt = f.clone().cross(UP); const g = r.p.clone().addScaledVector(f, lg.x * k).addScaledVector(rt, lg.z * k); g.y = ground(g.x, g.z); return g; };
  const tEnd = tab[tab.length - 1].t;
  for (const lg of LEGS) {
    const duty = S.duty; lg.swings = []; let plant = anchorG(tab[0].t, lg); lg.rest0 = plant.clone(); let inSwing = null;
    let prevU = (tab[0].phi + lg.off) % 1;
    for (let i = 1; i < tab.length; i++) { const r = tab[i]; const ph = r.phi + lg.off; const u = ph - Math.floor(ph);
      const crossedDuty = r.phi > tab[i - 1].phi && ((prevU < duty && u >= duty) || (Math.floor(ph) > Math.floor(tab[i - 1].phi + lg.off) && u >= duty));
      if (!inSwing && crossedDuty) {   // lift-off: plan the next plant
        const phPlant = Math.floor(ph) + 1 - lg.off; let tp = tAtPhi(phPlant); const tMid = tAtPhi(phPlant + duty / 2);
        let closing = false; if (tp === null) { tp = Math.min(r.t + 0.32, tEnd + 1); closing = true; }
        const to = anchorG(tMid !== null ? tMid : (closing ? tp : tEnd), lg);
        inSwing = { t0: r.t, t1: Math.max(tp, r.t + 0.12), from: plant.clone(), to };
        lg.swings.push(inSwing); }
      if (inSwing && r.t >= inSwing.t1) { plant = inSwing.to.clone(); inSwing = null; }
      prevU = u; }
  }
  const footAt = (lg, t) => { let last = lg.rest0, sw = null; for (const s of lg.swings) { if (t >= s.t1) last = s.to; else if (t >= s.t0) { sw = s; break; } else break; }
    if (!sw) return { p: last.clone(), lift: 0, stance: true };
    const u = (t - sw.t0) / (sw.t1 - sw.t0); const w = smooth(u); const p = sw.from.clone().lerp(sw.to, w); const lift = Math.sin(Math.PI * clamp(u, 0, 1)) * L.lift * k * (sw.from.distanceTo(sw.to) > 0.04 ? 1 : 0.3);
    p.y += lift; return { p, lift, stance: false, u }; };

  // ---------------- expressions
  const face = t => { const E = (track.expr || []).slice().sort((a, b) => a.t - b.t); const pick = n => ({ ...ANIMAL_FACES.neutral, ...(ANIMAL_FACES[n] || {}) });
    let cur = pick('neutral'); let prev = null; for (const e of E) if (e.t <= t) prev = e;
    if (prev) { const i = E.indexOf(prev); const a = i > 0 ? pick(E[i - 1].face) : pick('neutral'), b = pick(prev.face); const w = smooth((t - prev.t) / 0.22); cur = {}; for (const q of Object.keys(b)) cur[q] = lerp(a[q] ?? 0, b[q] ?? 0, w); }
    let blink = 1; if (track.blink !== false) { let bt = 0.9 + (Math.abs(seed) % 100) / 80; let n = 1; while (bt < T + 1) { const d = t - bt; if (d > 0 && d < 0.14) blink = Math.min(blink, 0.1 + 0.9 * Math.abs(d / 0.07 - 1)); bt += 3.1 + ((Math.abs(seed * (n + 3)) % 997) / 997) * 2.2; n++; } }
    for (const b of track.blinks || []) { const d = t - b; if (d > 0 && d < 0.14) blink = 0.1; }
    let chew = 0; for (const [a, b] of track.chew || []) if (t >= a && t <= b) chew = Math.max(chew, 0.5 + 0.5 * Math.sin(t * 9.0));
    return { ...cur, blink, chew }; };
  const paintAt = t => { const re = design.rump_eyes; if (!re) return null; const K = track.paint;
    if (!K || !K.length) return re.painted ? { L: 1, R: 1 } : null;
    const s = K.slice().sort((a, b) => a.t - b.t); if (t <= s[0].t) return { L: s[0].L ?? 0, R: s[0].R ?? 0 }; if (t >= s[s.length - 1].t) return { L: s[s.length - 1].L ?? 0, R: s[s.length - 1].R ?? 0 };
    let i = 0; while (t > s[i + 1].t) i++; const u = (t - s[i].t) / Math.max(1e-6, s[i + 1].t - s[i].t); return { L: lerp(s[i].L ?? 0, s[i + 1].L ?? 0, u), R: lerp(s[i].R ?? 0, s[i + 1].R ?? 0, u) }; };

  // ---------------- pose solve (world joints, three.js Y-up)
  function solve(f) {
    const t = f / fps; const r = pr._at(t); const fw = yawVec(r.yaw), rt = fw.clone().cross(UP);
    const moving = clamp(r.speed / 0.25, 0, 1); const ph = tab[clamp(Math.round((t - pr.tStart) / dt), 0, tab.length - 1)].phi;
    const cr = crouchAt(t);
    const bob = -0.014 * k * moving * (0.5 - 0.5 * Math.cos(4 * Math.PI * ph)) + 0.004 * k * Math.sin(t * 2.1 + ph0) * (1 - moving);   // breathing at rest
    const legH = (L.upperF + L.lowerF) * k;
    const ctr = r.p.clone().setY(ground(r.p.x, r.p.z) + B.h * k + bob - cr * 0.36 * legH);
    const pitch = (B.pitch || 0) * D2R + cr * 0.05;   // nose-down when crouching (shoulders level, rump a touch higher)
    const bf = fw.clone().applyAxisAngle(rt, -pitch).normalize(), bu = bf.clone().cross(rt).multiplyScalar(-1).normalize();
    const BL = (x, y, z) => ctr.clone().addScaledVector(bf, x * k).addScaledVector(bu, y * k).addScaledVector(rt, z * k);
    const J = { chest: ctr.clone(), root: r.p.clone() };
    if (design.rump_eyes) { const re = design.rump_eyes; for (const [sd, sx] of [['L', -1], ['R', 1]]) { const yl = re.y ?? 0.30, zl = sx * (re.z ?? 0.42);
      const xl = -Math.sqrt(Math.max(0.02, 1 - yl * yl - zl * zl)); J['eye' + sd] = BL(xl * B.a, yl * B.b, zl * B.c); } }   // painting targets
    // legs
    const legs = {};
    for (const lg of LEGS) { const ft = footAt(lg, t); const sh = BL(lg.x, L.ay, lg.z); const a = (lg.hind ? L.upperH : L.upperF) * k, b = (lg.hind ? L.lowerH : L.lowerF) * k;
      const tgt = ft.p.clone().setY(ft.p.y + L.foot * k * 0.6); const pole = fw.clone().multiplyScalar(-1).addScaledVector(UP, -0.25);
      const s2 = ik2(sh, tgt, a, b, pole); legs[lg.id] = { sh, knee: s2.mid, foot: s2.end, stance: ft.stance, far: false };
      J['sh' + lg.id] = sh; J['knee' + lg.id] = s2.mid; J['foot' + lg.id] = s2.end; }
    // neck + head
    let nYaw = 0, nPitch = NK.pitch * D2R, hPitch = HD.pitch * D2R;
    const nb = BL(NK.x, NK.y, 0);
    for (const [a, w] of actW('look', t)) { const tg = ctx.resolveTarget ? ctx.resolveTarget(a.target, t) : null; if (!tg) continue;
      const d = tg.clone().sub(nb); const lx = d.dot(fw), lz = d.dot(rt); let y = Math.atan2(-lz, lx); const ym = (NK.yawMax ?? 110) * D2R; y = clamp(y, -ym, ym);
      const el = clamp(Math.atan2(d.y - 0.0, Math.hypot(lx, lz)), -50 * D2R, 35 * D2R);
      nYaw = lerp(nYaw, y, w); nPitch = lerp(nPitch, el * 0.6 + 8 * D2R, w); hPitch = lerp(hPitch, el * 0.7 - 10 * D2R, w); }
    for (const [a, w] of actW('graze', t)) { const sway = 0.15 * Math.sin(t * 1.3 + ph0); nYaw = lerp(nYaw, sway, w); nPitch = lerp(nPitch, -58 * D2R, w); hPitch = lerp(hPitch, -80 * D2R, w); }
    nPitch -= cr * 22 * D2R; hPitch += cr * 12 * D2R;   // stalking: head low and level
    const hf0 = fw.clone().applyAxisAngle(UP, nYaw); const hr = hf0.clone().cross(UP).normalize();
    const nd = hf0.clone().multiplyScalar(Math.cos(nPitch)).addScaledVector(UP, Math.sin(nPitch));
    const ne = nb.clone().addScaledVector(nd, NK.len * k);
    const hf = hf0.clone().multiplyScalar(Math.cos(hPitch)).addScaledVector(UP, Math.sin(hPitch)).normalize(); const hu = hr.clone().cross(hf).normalize();
    const hc = ne.clone().addScaledVector(hf, HD.fwd * k);
    J.neckBase = nb; J.neckEnd = ne; J.head = hc;
    // tail
    const tm = (actW('tail', t)[0] || [{ mode: 'swish' }, 1])[0].mode || 'swish';
    const sw = Math.sin(t * (tm === 'tuck' ? 0 : 1.7) + ph0) * TL.swing + Math.sin(t * 4.3 + ph0 * 2) * TL.swing * 0.35 + (moving ? Math.sin(2 * Math.PI * ph) * 0.06 : 0);
    const tb = BL(TL.base[0], TL.base[1], 0); const tpts = [tb]; let cur = tb.clone(); const lift = tm === 'up' ? 1 : tm === 'low' ? -0.4 : tm === 'tuck' ? -0.8 : 0;
    TL.pts.forEach((q, i) => { const fr = (i + 1) / TL.pts.length; const v = bf.clone().multiplyScalar(q[0] * k).addScaledVector(UP, (q[1] + lift * 0.18 * fr) * k).addScaledVector(rt, (q[2] + sw * fr) * k);
      if (tm === 'up') v.addScaledVector(UP, 0.25 * k * fr).addScaledVector(bf, -0.05 * k); cur = cur.clone().add(v); tpts.push(cur); });
    J.tail = cur;
    return { t, J, legs, ctr, bf, bu, rt, fw, hf, hu, hr, hc, nb, ne, tpts, face: face(t), paint: paintAt(t), yaw: r.yaw, speed: r.speed, crouch: cr,
      frames: { chest: { f: fw, r: rt, u: UP }, head: { f: hf, r: hr, u: hu } } };
  }
  const cache = []; for (let f = 0; f < N; f++) cache.push(solve(f));
  const rig = { pose: f => cache[clamp(f, 0, N - 1)], _at: t => pr._at(t), tab, D: { s: k },
    audit() { let slide = 0; for (let f = 1; f < N; f++) for (const lg of LEGS) { const a = cache[f].legs[lg.id], b = cache[f - 1].legs[lg.id]; if (a.stance && b.stance) slide = Math.max(slide, a.foot.distanceTo(b.foot)); }
      return { penetrations: [], footSlide: +slide.toFixed(4) }; } };

  // ---------------- shadow proxy
  const proxyMat = new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false });
  const mk = g => { const m = new THREE.Mesh(g, proxyMat); m.matrixAutoUpdate = false; m.castShadow = true; m.layers.set(ctx.proxyLayer); ctx.root.add(m); return m; };
  const torsoM = mk(new THREE.SphereGeometry(1, 16, 12)), headM = mk(new THREE.SphereGeometry(1, 12, 8)), neckM = mk(new THREE.CapsuleGeometry(NK.r * k * 0.85, NK.len * k, 4, 8));
  const legM = LEGS.map(() => [mk(new THREE.CapsuleGeometry(L.rU * k, 0.3 * k, 3, 6)), mk(new THREE.CapsuleGeometry(L.rL * k, 0.3 * k, 3, 6))]);
  const tailM = mk(new THREE.CapsuleGeometry(TL.r * k, 0.3 * k, 3, 6));
  const maneM = S.mane ? mk(new THREE.SphereGeometry(1, 12, 8)) : null;
  const segM = (A, Bp, m, r) => { const d = Bp.clone().sub(A); const q = new THREE.Quaternion().setFromUnitVectors(UP, d.clone().normalize()); const len = d.length();
    m.matrix.compose(A.clone().add(Bp).multiplyScalar(0.5), q, V(1, Math.max(0.05, len / (0.3 * k + 2 * r)), 1)); };
  const ellM = (m, c, ax, ay, az, sx, sy, sz) => { const M = new THREE.Matrix4().makeBasis(ax, ay, az); const q = new THREE.Quaternion().setFromRotationMatrix(M); m.matrix.compose(c, q, V(sx, sy, sz)); };

  // ---------------- drawing helpers
  // silhouette of an ellipsoid (centre c, orthonormal axes e0..e2, semi-axes s0..s2) as an affine screen ellipse
  function ellipsoid(c, E, Sx, fill, shade, ow, extra = {}) {
    if (cv.behind(c)) return null;
    const camPos = V().setFromMatrixPosition(cv.cam.matrixWorld); const w = camPos.clone().sub(c).normalize();
    const cu0 = V().setFromMatrixColumn(cv.cam.matrixWorld, 1); const cr2 = cu0.clone().cross(w).normalize(), cu2 = w.clone().cross(cr2).normalize();
    // M = P^T A P with A = sum s_i^2 e_i e_i^T
    let m00 = 0, m01 = 0, m11 = 0; for (let i = 0; i < 3; i++) { const a = E[i].dot(cr2), b = E[i].dot(cu2), s2 = Sx[i] * Sx[i]; m00 += a * a * s2; m01 += a * b * s2; m11 += b * b * s2; }
    const tr = (m00 + m11) / 2, dd = Math.sqrt(Math.max(0, ((m00 - m11) / 2) ** 2 + m01 * m01)); const l1 = tr + dd, l2 = Math.max(1e-8, tr - dd);
    let ex = m01, ey = l1 - m00; if (Math.hypot(ex, ey) < 1e-9) { ex = 1; ey = 0; } const el = Math.hypot(ex, ey); ex /= el; ey /= el;
    const u = cr2.clone().multiplyScalar(ex).addScaledVector(cu2, ey).multiplyScalar(Math.sqrt(l1)), v = cr2.clone().multiplyScalar(-ey).addScaledVector(cu2, ex).multiplyScalar(Math.sqrt(l2));
    cv.ell3(c, u, v, fill, ow, 2, 0, { shade, sm: shade ? 3 : 0, ...extra }); return { u, v };
  }
  const chain = (pts, rM, fill, extra = {}) => {   // seamless outlined tube: ink pass then fill pass
    const rs = pts.map(p => (Array.isArray(rM) ? null : rM));
    for (let i = 0; i + 1 < pts.length; i++) { const r = (Array.isArray(rM) ? rM[i] : rM); const px = r * (cv.scale(pts[i]) + cv.scale(pts[i + 1])) * 0.5; cv.seg(pts[i], pts[i + 1], 0, PAL.ink, 0, { r: px + OW, ...extra }); }
    for (let i = 0; i + 1 < pts.length; i++) { const r = (Array.isArray(rM) ? rM[i] : rM); const px = r * (cv.scale(pts[i]) + cv.scale(pts[i + 1])) * 0.5; cv.seg(pts[i], pts[i + 1], 0, fill, 0, { r: px, ...extra }); }
    return rs; };
  const surfPt = (P, lx, ly, lz) => { const a = B.a * k, b = B.b * k, c = B.c * k; return P.ctr.clone().addScaledVector(P.bf, lx * a).addScaledVector(P.bu, ly * b).addScaledVector(P.rt, lz * c); };

  function update(f, camera, keyLightPos) {
    const tU = performance.now(); const P = rig.pose(f); const J = P.J;
    const Lt = ctx.sampleLight ? ctx.sampleLight(J.chest, P) : null; if (Lt) cv.tint.set(...Lt); else cv.tint.set(1, 1, 1);
    // proxies
    ellM(torsoM, P.ctr, P.bf, P.bu, P.rt, B.a * k * 0.95, B.b * k * 0.95, B.c * k * 0.95);
    ellM(headM, P.hc, P.hf, P.hu, P.hr, HD.len * k, HD.h * k, HD.w * k); segM(P.nb, P.ne, neckM, NK.r * k);
    LEGS.forEach((lg, i) => { const g = P.legs[lg.id]; segM(g.sh, g.knee, legM[i][0], L.rU * k); segM(g.knee, g.foot, legM[i][1], L.rL * k); });
    segM(P.tpts[0], P.tpts[P.tpts.length - 1], tailM, TL.r * k);
    if (maneM) ellM(maneM, P.hc.clone().addScaledVector(P.hf, (S.mane.off ?? -0.06) * k), P.hf, P.hu, P.hr, S.mane.d * k, S.mane.h * k, S.mane.w * k);

    cv.begin(camera);
    const camPos = V().setFromMatrixPosition(camera.matrixWorld); const toCam = p => camPos.clone().sub(p).normalize();
    const pc = cv.proj(J.chest); const lp = keyLightPos ? cv.proj(J.chest.clone().add(keyLightPos.clone().sub(J.chest).normalize().multiplyScalar(0.3))) : { x: pc.x + 1, y: pc.y + 1 };
    let lx = lp.x - pc.x, ly = lp.y - pc.y; const ll = Math.hypot(lx, ly) || 1; lx /= ll; ly /= ll;
    const F = P.face; const torsoD = cv.viewDepth(P.ctr);
    const sideFar = (z) => { const sp = P.ctr.clone().addScaledVector(P.rt, z); return cv.viewDepth(sp) > torsoD; };
    // legs (all behind the torso: they emerge cleanly from under the body); far side darker
    for (const lg of LEGS) { const g = P.legs[lg.id]; const far = sideFar(lg.z * k); const col = far ? PAL.shade : (PAL.legs || PAL.body);
      cv.group('leg' + lg.id, torsoD + (far ? 0.6 : 0.3) + (cv.viewDepth(g.knee) - torsoD) * 0.01, () => {
        const ankle = g.foot.clone(); chain([g.sh, g.knee, ankle], [L.rU * k, L.rL * k], col);
        const fp = ankle.clone().addScaledVector(UP, -L.foot * k * 0.5);
        if (L.footShape === 'hoof') { chain([ankle.clone().addScaledVector(UP, L.foot * k * 0.2), fp], L.rL * k * 1.05, PAL.hoof); }
        else { const pw = fp.clone().addScaledVector(P.fw, 0.02 * k); cv.circ(pw, L.foot * k, far ? PAL.shade : (PAL.paw || PAL.body), PAL.shade, OW, 0); }
      }); }
    // neck (behind the torso outline unless clearly in front of it), torso, painted rump eyes
    const neckD = cv.viewDepth(P.nb.clone().lerp(P.ne, 0.5));
    cv.group('neck', neckD < torsoD - 0.35 * k ? neckD : torsoD + 0.05, () => chain([P.nb, P.ne], NK.r * k, PAL.body));
    cv.group('torso', torsoD, () => {
      ellipsoid(P.ctr, [P.bf, P.bu, P.rt], [B.a * k, B.b * k, B.c * k], PAL.body, PAL.shade, OW);
      const pe = P.paint; const re = design.rump_eyes;
      if (pe && re) for (const [sd, sx] of [['L', -1], ['R', 1]]) { const pr0 = pe[sd]; if (pr0 <= 0.001) continue;
        const yl = re.y ?? 0.30, zl = sx * (re.z ?? 0.42); const xl = -Math.sqrt(Math.max(0.02, 1 - yl * yl - zl * zl));
        const p = surfPt(P, xl, yl, zl); const n = P.bf.clone().multiplyScalar(xl / B.a).addScaledVector(P.bu, yl / B.b).addScaledVector(P.rt, zl / B.c).normalize();
        const vis = smooth((n.dot(toCam(p)) - 0.02) / 0.22); if (vis <= 0) continue;
        const t1 = UP.clone().cross(n).normalize(); const t2 = n.clone().cross(t1).normalize(); const R = (re.r ?? 0.11) * k;
        const g = smooth(pr0 / 0.55), o = smooth((pr0 - 0.5) / 0.2), pu = smooth((pr0 - 0.72) / 0.22);
        const q = p.clone().addScaledVector(n, 0.004 * k);
        cv.ell3(q, t1.clone().multiplyScalar(R * (0.35 + 0.65 * g)), t2.clone().multiplyScalar(R * 1.18 * (0.35 + 0.65 * g)), re.color || [0.98, 0.98, 0.96], OW * 1.25 * o, 2, 0, { alpha: vis });
        if (pu > 0) { const pp = q.clone().addScaledVector(t1, -sx * R * 0.12).addScaledVector(t2, -R * 0.08).addScaledVector(n, 0.002);
          cv.ell3(pp, t1.clone().multiplyScalar(R * 0.5 * pu), t2.clone().multiplyScalar(R * 0.58 * pu), PAL.ink, 0, 2, 0, { alpha: vis });
          cv.circ(pp.clone().addScaledVector(t1, R * 0.17).addScaledVector(t2, R * 0.2).addScaledVector(n, 0.002), R * 0.13 * pu, [1, 1, 1], [1, 1, 1], 0, 0, { alpha: vis }); } }
    });
    // tail
    const tailD = cv.viewDepth(P.tpts[1] || P.tpts[0]);
    cv.group('tail', tailD < torsoD ? tailD - 0.05 : torsoD + 0.1, () => { chain(P.tpts, TL.r * k, PAL.body);
      const e = P.tpts[P.tpts.length - 1], e0 = P.tpts[P.tpts.length - 2]; const d = e.clone().sub(e0).normalize(); const side = d.clone().cross(toCam(e)).normalize();
      cv.ell3(e.clone().addScaledVector(d, TL.tuft[1] * k * 0.5), side.multiplyScalar(TL.tuft[0] * k), d.clone().multiplyScalar(TL.tuft[1] * k), PAL.tuft, OW, 2, 0); });
    // head parts (depth-sorted sub-groups)
    const HL = (x, y, z) => P.hc.clone().addScaledVector(P.hf, x * k).addScaledVector(P.hu, y * k).addScaledVector(P.hr, z * k);
    const headD = cv.viewDepth(P.hc);
    if (S.mane) { const mc = HL(S.mane.off ?? -0.06, S.mane.dy ?? -0.02, 0); const mD = cv.viewDepth(mc);
      cv.group('mane', P.hf.dot(toCam(P.hc)) > -0.3 ? headD + 0.02 : headD - 0.02, () => { const sil = ellipsoid(mc, [P.hf, P.hu, P.hr], [S.mane.d * k, S.mane.h * k, S.mane.w * k], PAL.mane, PAL.maneShade || shadeC(PAL.mane), OW);
        if (sil) { const n = 14; for (let i = 0; i < n; i++) { const a = (i + 0.5) / n * 2 * Math.PI; const pnt = mc.clone().addScaledVector(sil.u, Math.cos(a) * 0.93).addScaledVector(sil.v, Math.sin(a) * 0.93);
          cv.circ(pnt, (S.mane.scallop ?? 0.07) * k, PAL.mane, PAL.maneShade || shadeC(PAL.mane), OW, 0); }
          ellipsoid(mc, [P.hf, P.hu, P.hr], [S.mane.d * k * 0.97, S.mane.h * k * 0.97, S.mane.w * k * 0.97], PAL.mane, PAL.maneShade || shadeC(PAL.mane), 0); } }); }
    // ears
    const earVis = []; const E = S.ears || {};
    for (const sx of [-1, 1]) { const base = HL(E.at[0], E.at[1], sx * E.at[2]); const eD = cv.viewDepth(base);
      cv.group('ear' + sx, eD > headD ? eD + 0.01 : headD + 0.005, () => {
        if (E.round) { const back = F.ears < 0 ? -F.ears : 0; const c = base.clone().addScaledVector(P.hu, E.round * k * (0.6 - 0.4 * back)).addScaledVector(P.hf, -back * E.round * k * 0.8).addScaledVector(P.hr, sx * E.round * k * (0.15 + 0.5 * back));
          cv.circ(c, E.round * k, PAL.body, PAL.shade, OW, 0); cv.circ(c.clone().addScaledVector(toCam(c), 0.01), E.round * k * 0.5, PAL.earIn || PAL.muzzleShade, PAL.earIn || PAL.muzzleShade, 0, 0); }
        else { const dir = P.hr.clone().multiplyScalar(sx).addScaledVector(P.hu, -(E.droop ?? 0.2) + 0.5 * F.ears).addScaledVector(P.hf, -0.35 * Math.max(0, -F.ears)).normalize();
          const c = base.clone().addScaledVector(dir, E.len * k); const w = dir.clone().cross(toCam(c)).normalize();
          cv.ell3(c, dir.clone().multiplyScalar(E.len * k), w.multiplyScalar(E.w * k), PAL.body, OW, 2, 0); cv.ell3(c.clone().addScaledVector(toCam(c), 0.006), dir.clone().multiplyScalar(E.len * k * 0.6), dir.clone().cross(toCam(c)).normalize().multiplyScalar(E.w * k * 0.5), PAL.earIn || PAL.muzzle, 0, 2, 0); }
      }); }
    // horns
    if (S.horns) for (const sx of [-1, 1]) { const H = S.horns; const b0 = HL(H.base[0], H.base[1], sx * H.base[2]); const pts = [b0]; let c = b0.clone();
      for (const s of H.segs) { c = c.clone().addScaledVector(P.hf, s[0] * k).addScaledVector(P.hu, s[1] * k).addScaledVector(P.hr, sx * s[2] * k); pts.push(c); }
      const hD = cv.viewDepth(pts[1]); cv.group('horn' + sx, hD > headD ? hD + 0.01 : headD + 0.004, () => { chain(pts, H.r * k, PAL.horn); chain([pts[pts.length - 2].clone().lerp(pts[pts.length - 1], 0.75), pts[pts.length - 1]], H.r * k * 0.75, PAL.hornTip); }); }
    // skull
    cv.group('skull', headD, () => ellipsoid(P.hc, [P.hf, P.hu, P.hr], [HD.len * k, HD.h * k, HD.w * k], PAL.head || PAL.body, PAL.headShade || PAL.shade, OW));
    // muzzle + nose + mouth
    const Mz = HD.muzzle; const mc = HL(Mz[3], Mz[4], 0); const mD = cv.viewDepth(mc);
    cv.group('muzzle', mD < headD ? mD - 0.03 : headD + 0.03, () => {
      if (design.species === 'lion') {   // two whisker pads + chin, dark nose on top
        for (const sx of [-1, 1]) ellipsoid(HL(Mz[3], Mz[4], sx * 0.05), [P.hf, P.hu, P.hr], [Mz[0] * 0.8 * k, Mz[1] * k, Mz[2] * 0.62 * k], PAL.muzzle, PAL.muzzleShade, OW);
        const fv = smooth((P.hf.dot(toCam(mc)) + 0.1) / 0.3);
        const nz = HL(Mz[3] + Mz[0] * 0.75, Mz[4] + Mz[1] * 0.75, 0); cv.ell3(nz, P.hr.clone().multiplyScalar(0.035 * k), P.hu.clone().multiplyScalar(0.024 * k).addScaledVector(P.hf, 0.01 * k), PAL.nose, OW * 0.8, 2, 0);
        if (fv > 0) { const m0 = HL(Mz[3] + Mz[0] * 0.8, Mz[4] - Mz[1] * 0.75, 0);
          if (F.open > 0.1) cv.ell3(m0, P.hr.clone().multiplyScalar(0.035 * k), P.hu.clone().multiplyScalar(0.045 * k * F.open), [0.35, 0.06, 0.08], DW, 2, 0, { alpha: fv, line: PAL.ink });
          for (const sx of [-1, 1]) for (const dy of [0.0, 0.025]) cv.seg(HL(Mz[3] + Mz[0] * 0.7, Mz[4] + dy, sx * 0.1), HL(Mz[3] + Mz[0] * 0.4, Mz[4] + dy - 0.01, sx * 0.19), 0, PAL.ink, 0, { r: DW * 0.35, alpha: 0.5 * fv }); }
      } else {
        ellipsoid(mc, [P.hf, P.hu, P.hr], [Mz[0] * k, Mz[1] * k, Mz[2] * k], PAL.muzzle, PAL.muzzleShade, OW);
        const front = mc.clone().addScaledVector(P.hf, Mz[0] * k * 0.92); const fv = smooth((P.hf.dot(toCam(front)) + 0.15) / 0.35);
        for (const sx of [-1, 1]) cv.ell3(HL(Mz[3] + Mz[0] * 0.88, Mz[4] + 0.01, sx * 0.045), P.hr.clone().multiplyScalar(0.018 * k), P.hu.clone().multiplyScalar(0.012 * k), PAL.nose, 0, 2, 0, { alpha: fv });
        const sv = smooth((Math.abs(P.hr.dot(toCam(mc))) - 0.2) / 0.3); const jaw = 0.012 * F.chew + 0.02 * F.open;
        cv.seg(HL(Mz[3] + Mz[0] * 0.7, Mz[4] - Mz[1] * 0.55 - jaw, 0), HL(Mz[3] + Mz[0] * 0.1, Mz[4] - Mz[1] * 0.75 - jaw + 0.01 * F.smile, 0), 0, PAL.ink, 0, { r: DW * 0.4, alpha: Math.max(sv, fv) * 0.8 });
      } });
    // eyes + brows
    const Ey = HD.eyes;
    for (const sx of [-1, 1]) { const e = HL(Ey[0], Ey[1], sx * Ey[2]); const nrm = HD.eyeSide ? P.hr.clone().multiplyScalar(sx).addScaledVector(P.hf, 0.45).normalize() : P.hf.clone().addScaledVector(P.hr, sx * 0.35).normalize();
      const vis = smooth((nrm.dot(toCam(e)) - 0.0) / 0.3); if (vis <= 0) continue;
      cv.group('eye' + sx, Math.min(headD, mD) - 0.06, () => {
        const ax = nrm.clone().cross(P.hu).normalize(), ay = ax.clone().cross(nrm).normalize().multiplyScalar(-1); const sz = (HD.eyeR ?? 0.02) * k * (F.eye > 1.1 ? 1.12 : 1) * (sx > 0 && F.asym ? 1.15 : 1);
        const open = Math.max(0.1, Math.min(1.6, F.eye) * F.blink);
        if (F.sclera > 0.05) cv.ell3(e, ax.clone().multiplyScalar(sz * 1.9 * F.sclera), ay.clone().multiplyScalar(sz * 2.1 * F.sclera * Math.min(1.2, open)), PAL.eyeWhite, DW, 2, 0, { alpha: vis });
        cv.ell3(e.clone().addScaledVector(nrm, 0.003), ax.clone().multiplyScalar(sz), ay.clone().multiplyScalar(sz * 1.4 * open), PAL.ink, 0, 2, 0, { alpha: vis });
        const raise = 0.018 * F.brow + (F.asym && sx > 0 ? 0.02 : 0); const ang = 0.02 * F.browAng;
        const b0 = e.clone().addScaledVector(P.hu, (0.038 + raise + ang) * k).addScaledVector(ax, -sx * 0.0 * k), b1 = e.clone().addScaledVector(P.hu, (0.04 + raise - ang) * k).addScaledVector(ax, 0.04 * k * (HD.eyeSide ? 1 : 1));
        const inner = HD.eyeSide ? e.clone().addScaledVector(P.hu, (0.04 + raise + ang) * k).addScaledVector(P.hf, 0.03 * k) : e.clone().addScaledVector(P.hu, (0.04 + raise + ang) * k).addScaledVector(P.hr, -sx * 0.03 * k);
        const outer = HD.eyeSide ? e.clone().addScaledVector(P.hu, (0.045 + raise - ang * 0.3) * k).addScaledVector(P.hf, -0.03 * k) : e.clone().addScaledVector(P.hu, (0.04 + raise - ang * 0.3) * k).addScaledVector(P.hr, sx * 0.035 * k);
        void b0; void b1; cv.seg(inner, outer, 0, PAL.ink, 0, { r: DW * 0.7, alpha: vis });
      }); }
    const n = cv.flush([lx, ly], PAL.ink);
    const sph = []; for (const lg of LEGS) sph.push([...P.legs[lg.id].foot.toArray(), 0.08 * k]);
    sph.push([...P.ctr.toArray(), Math.min(B.b, B.c) * k * 0.9]);
    return { spheres: sph, stats: { prims: n, overflow: cv.overflow, ms: performance.now() - tU }, pose: P };
  }
  return { mesh: cv.mesh, depthMesh: cv.depthMesh, canvas: cv, rig, update, initMs: performance.now() - t00, fixStats: {} };
}
