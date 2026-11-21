// 2D illustrated quadrupeds (dogs) in the same toon style as the characters: flat fills, constant ink outline, two-tone cel
// shading, true-depth primitives (SDFCanvas), invisible 3D shadow proxies. Procedural gait from a path (stand / trot / gallop),
// tail wag, barking. Shot format: shot.creatures[] (documentation/architecture/CHARACTER_SYSTEM.md, "Creatures").
//   { id, type: 'dog', height: 0.55 (shoulder, m), coat: [r,g,b], shade?, belly?, ears: 'up'|'flop', muzzle?: [r,g,b],
//     path: [{t, pos:[x,y], yaw?}],  bark: [t...], phase: 0..1 (gait offset), bob: 1 }
import * as THREE from 'three';
import { SDFCanvas } from './sdf2d.js';

const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
const B2T = v => new THREE.Vector3(v[0], v[2], -v[1]);
const shade = (c, k = 0.66) => c.map((v, i) => v * k * [1, 0.97, 1.08][i]);
const fract = x => x - Math.floor(x);

export function createCreature(def, ctx) {
  // ctx: { W, H, fps, frames, root, proxyLayer, ground, sampleLight }
  const fps = ctx.fps, N = ctx.frames; const H = def.height ?? 0.55; const OW = def.outlinePx ?? 3.0;
  const coat = def.coat || [0.45, 0.33, 0.22], csh = def.shade || shade(coat), belly = def.belly || null, muz = def.muzzle || null;
  const ink = [0, 0, 0];
  const cv = new SDFCanvas(ctx.W, ctx.H, def.maxPrims || 90);
  // ---------------- motion: per-frame position (smoothed piecewise-linear path), heading, speed, gait phase
  const K = def.path; const PRE = Math.round(1.0 * fps);
  const rawAt = t => { if (t <= K[0].t) return K[0].pos; const n = K.length; if (t >= K[n - 1].t) return K[n - 1].pos;
    let i = 0; while (i < n - 2 && t > K[i + 1].t) i++; const u = (t - K[i].t) / Math.max(K[i + 1].t - K[i].t, 1e-6);
    return [K[i].pos[0] + (K[i + 1].pos[0] - K[i].pos[0]) * u, K[i].pos[1] + (K[i + 1].pos[1] - K[i].pos[1]) * u]; };
  const W = Math.round(0.12 * fps); const tot = N + PRE + W + 2; const pos = [], hd = [], spd = [], ph = [];
  for (let k = 0; k < tot; k++) { const t = (k - PRE) / fps; let x = 0, y = 0, c = 0;
    for (let j = -W; j <= W; j++) { const p = rawAt(t + j / fps); const w = 1 - Math.abs(j) / (W + 1); x += p[0] * w; y += p[1] * w; c += w; } pos.push([x / c, y / c]); }
  let h0 = THREE.MathUtils.degToRad(K[0].yaw ?? 0), phase = def.phase ?? 0;
  for (let k = 0; k < tot; k++) { const a = pos[Math.max(0, k - 1)], b = pos[Math.min(tot - 1, k + 1)]; const vx = (b[0] - a[0]) * fps / 2, vy = (b[1] - a[1]) * fps / 2;
    const v = Math.hypot(vx, vy); spd.push(v);
    const t = (k - PRE) / fps; const ky = K.filter(q => q.yaw !== undefined && q.t <= t + 1e-6).pop();
    if (v > 0.25) { let tgt = Math.atan2(vy, vx); let d = tgt - h0; d = Math.atan2(Math.sin(d), Math.cos(d)); h0 += d * Math.min(1, 0.35 + v * 0.05); }
    else if (ky) { let d = THREE.MathUtils.degToRad(ky.yaw) - h0; d = Math.atan2(Math.sin(d), Math.cos(d)); h0 += d * 0.18; }
    hd.push(h0); const stride = Math.max(0.55, Math.min(2.3, 0.4 + 0.27 * v)) * (H / 0.55); phase += v / fps / stride; ph.push(phase); }
  const at = f => Math.min(tot - 1, Math.max(0, f + PRE));
  // ---------------- skeleton for frame f (three.js space)
  const LEGS = [['FL', true, -1, 0.0], ['FR', true, 1, 0.5], ['HL', false, -1, 0.5], ['HR', false, 1, 0.0]];
  const GALLOP = { FL: 0.0, FR: 0.12, HL: 0.55, HR: 0.67 };
  function pose(f) {
    const k = at(f), t = f / fps; const v = spd[k], yaw = hd[k], p = ph[k]; const g = ctx.ground ? ctx.ground() : 0;
    const run = THREE.MathUtils.smoothstep(v, 0.15, 0.9), gal = THREE.MathUtils.smoothstep(v, 2.0, 3.2);
    const fwd = V(Math.cos(yaw), 0, -Math.sin(yaw)), up = V(0, 1, 0), rt = fwd.clone().cross(up).normalize();
    const pitch = gal * 0.13 * Math.sin(2 * Math.PI * p) * (def.bob ?? 1);
    const bob = (run * (1 - gal) * 0.025 * Math.cos(4 * Math.PI * p) + gal * 0.05 * Math.cos(2 * Math.PI * p + 0.6)) * H * (def.bob ?? 1);
    const f2 = fwd.clone().multiplyScalar(Math.cos(pitch)).addScaledVector(up, Math.sin(pitch)); const u2 = rt.clone().cross(f2).normalize();
    const base = B2T([...pos[k], g]); const hj = 0.8 * H - 0.06 * H * gal; const Lb = 0.55 * H;
    const ctr = base.clone().addScaledVector(up, hj + bob);
    const J = { ctr, f: f2, u: u2, r: rt, yaw, v };
    J.shoulder = ctr.clone().addScaledVector(f2, Lb); J.hip = ctr.clone().addScaledVector(f2, -Lb);
    const stride = Math.max(0.55, Math.min(2.3, 0.4 + 0.27 * v)) * (H / 0.55); const A = stride * 0.24 * run; const lift = 0.2 * H * run;
    const a1 = 0.47 * H, a2 = 0.47 * H;
    for (const [nm, front, side, off] of LEGS) {
      const o = THREE.MathUtils.lerp(off, GALLOP[nm], gal); const q = fract(p + o);
      const top = (front ? J.shoulder : J.hip).clone().addScaledVector(rt, side * 0.085 * H);
      let df, dl;   // foot offset along heading, lift
      if (q < 0.5) { df = A * (1 - 4 * q); dl = 0; } else { const s = (q - 0.5) / 0.5; df = A * (-1 + 2 * (s * s * (3 - 2 * s))); dl = lift * Math.sin(Math.PI * s); }
      const foot = base.clone().addScaledVector(fwd, (front ? Lb + 0.04 * H : -Lb - 0.02 * H) + df).addScaledVector(rt, side * 0.085 * H).addScaledVector(up, 0.03 * H + dl);
      let d = foot.clone().sub(top); let L = d.length(); const dir = d.clone().normalize(); if (L > a1 + a2 - 1e-3) { L = a1 + a2 - 1e-3; }
      const ca = Math.min(1, Math.max(-1, (a1 * a1 + L * L - a2 * a2) / (2 * a1 * L))); const sa = Math.sqrt(1 - ca * ca);
      const bendTo = fwd.clone().multiplyScalar(front ? -1 : 1); const n = bendTo.sub(dir.clone().multiplyScalar(bendTo.dot(dir))).normalize();
      const knee = top.clone().addScaledVector(dir, a1 * ca).addScaledVector(n, a1 * sa); const ft = top.clone().addScaledVector(dir, L);
      J[nm] = { top, knee, foot: ft, toe: ft.clone().addScaledVector(fwd, 0.08 * H).addScaledVector(up, -0.01 * H), front, side };
    }
    // neck / head: carried forward and lower when galloping; barking opens the jaw
    const bk = (def.bark || []).reduce((m, b) => { const dt = t - b; return dt < 0 || dt > 0.32 ? m : Math.max(m, Math.sin(Math.PI * dt / 0.32)); }, 0);
    const pant = run * 0.45 + gal * 0.25; J.jaw = Math.max(bk, pant * (0.6 + 0.4 * Math.sin(t * 14)));
    const headLow = gal * 0.12 * H; const look = def.look ? B2T(def.look) : null;
    J.neck = J.shoulder.clone().addScaledVector(f2, 0.06 * H).addScaledVector(u2, 0.18 * H);
    J.head = J.shoulder.clone().addScaledVector(fwd, 0.36 * H).addScaledVector(up, 0.42 * H - headLow + bk * 0.04 * H);
    let hf = fwd.clone(); if (look) { const d2 = look.clone().sub(J.head); d2.y = 0; if (d2.lengthSq() > 1e-4) hf = hf.lerp(d2.normalize(), 0.6 * (1 - run)).normalize(); }
    J.hf = hf; J.hr = hf.clone().cross(up).normalize();
    const wag = Math.sin(t * (run > 0.5 ? 9 : 13)) * (0.35 + 0.25 * (1 - run));
    J.tail = [J.hip.clone().addScaledVector(u2, 0.12 * H).addScaledVector(f2, -0.08 * H)];
    for (let i = 1; i <= 3; i++) { const prev = J.tail[i - 1]; const ang = 0.55 + 0.25 * gal - i * 0.05; J.tail.push(prev.clone().addScaledVector(fwd, -0.12 * H * Math.cos(ang)).addScaledVector(up, 0.12 * H * Math.sin(ang)).addScaledVector(rt, 0.06 * H * wag * i)); }
    return J;
  }
  // ---------------- shadow proxies
  const proxyMat = new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false });
  const mkCap = (r, len) => { const m = new THREE.Mesh(new THREE.CapsuleGeometry(r, Math.max(len, 0.001), 4, 8), proxyMat); m.matrixAutoUpdate = false; m.castShadow = true; m.layers.set(ctx.proxyLayer); ctx.root.add(m); return m; };
  const segMat = (A, B, m) => { const d = B.clone().sub(A); const q = new THREE.Quaternion().setFromUnitVectors(V(0, 1, 0), d.clone().normalize()); m.matrix.compose(A.clone().add(B).multiplyScalar(0.5), q, V(1, 1, 1)); };
  const P0 = pose(0); const pBody = mkCap(0.24 * H, P0.shoulder.distanceTo(P0.hip)), pHead = mkCap(0.15 * H, 0.2 * H);
  const pLegs = LEGS.map(([nm]) => [mkCap(0.05 * H, P0[nm].top.distanceTo(P0[nm].knee)), mkCap(0.04 * H, P0[nm].knee.distanceTo(P0[nm].foot))]);
  // ---------------- drawing
  function update(f, camera) {
    const J = pose(f); const t0 = performance.now();
    segMat(J.hip, J.shoulder, pBody); segMat(J.neck, J.head, pHead);
    LEGS.forEach(([nm], i) => { segMat(J[nm].top, J[nm].knee, pLegs[i][0]); segMat(J[nm].knee, J[nm].foot, pLegs[i][1]); });
    const Lt = ctx.sampleLight ? ctx.sampleLight(J.ctr) : null; if (Lt) cv.tint.set(...Lt); else cv.tint.set(1, 1, 1);
    cv.begin(camera);
    const camPos = new THREE.Vector3().setFromMatrixPosition(camera.matrixWorld);
    const toCam = camPos.clone().sub(J.ctr).normalize(); const near = J.r.dot(toCam) > 0 ? 1 : -1;   // side facing the camera
    const inner = (pt, rM) => Math.max(0.001, rM - (OW + 0.4) / cv.scale(pt));
    for (const [nm] of LEGS) { const L = J[nm]; const farSide = L.side !== near;
      cv.group('leg' + nm, cv.viewDepth(L.knee) + (farSide ? 0.02 : -0.02), () => {
        const c = farSide ? csh : coat;
        cv.seg(L.top, L.knee, 0.085 * H, c, OW); cv.seg(L.knee, L.foot, 0.058 * H, c, OW); cv.seg(L.foot, L.toe, 0.062 * H, c, OW);
        cv.seg(L.top, L.knee, inner(L.top, 0.085 * H), c, 0); });
    }
    cv.group('tail', cv.viewDepth(J.tail[0]) + 0.01, () => { for (let i = 0; i < 3; i++) cv.seg(J.tail[i], J.tail[i + 1], (0.065 - i * 0.015) * H, coat, OW); });
    const sh = J.shoulder.clone().addScaledVector(J.u, 0.05 * H), hp = J.hip.clone().addScaledVector(J.u, 0.06 * H).addScaledVector(J.f, -0.04 * H);
    const R = 0.25 * H; const hc = J.head, hr = 0.2 * H;
    const snoutTip = hc.clone().addScaledVector(J.hf, 0.31 * H).addScaledVector(V(0, 1, 0), -0.05 * H);
    const sideV = J.hr.clone().multiplyScalar(near);
    cv.group('body', cv.viewDepth(J.ctr), () => {
      cv.seg(hp, sh, R, csh, OW); cv.seg(sh, J.neck, 0.15 * H, csh, OW);
      cv.seg(hp, sh, inner(J.ctr, R), csh, 0); cv.seg(sh, J.neck, inner(sh, 0.15 * H), csh, 0);
      const ib = inner(J.ctr, R), inn = inner(sh, 0.15 * H);   // lit top / shaded belly (two-tone): lit capsule touches the top edge
      cv.seg(hp.clone().addScaledVector(J.u, ib * 0.24), sh.clone().addScaledVector(J.u, ib * 0.24), ib * 0.76, coat, 0); cv.seg(sh.clone().addScaledVector(J.u, inn * 0.2), J.neck.clone().addScaledVector(J.u, inn * 0.2), inn * 0.8, coat, 0);
      if (belly) cv.seg(hp.clone().addScaledVector(V(0, 1, 0), -0.1 * H).addScaledVector(J.f, 0.15 * H), sh.clone().addScaledVector(V(0, 1, 0), -0.1 * H), 0.07 * H, belly, 0, { alpha: 0.9 });
    });
    cv.group('head', cv.viewDepth(hc) - 0.04, () => {
      // ears (behind the skull outline when up)
      for (const sx of [-1, 1]) { const eb = hc.clone().addScaledVector(J.hr, sx * 0.09 * H).addScaledVector(V(0, 1, 0), 0.1 * H);
        const et = def.ears === 'flop' ? eb.clone().addScaledVector(V(0, 1, 0), -0.17 * H).addScaledVector(J.hr, sx * 0.05 * H).addScaledVector(J.hf, -0.03 * H)
                                       : eb.clone().addScaledVector(V(0, 1, 0), 0.15 * H).addScaledVector(J.hf, -0.06 * H).addScaledVector(J.hr, sx * 0.03 * H);
        cv.band(eb, et, 0.07 * H, 0.015 * H, sx === near ? coat : csh, csh, OW, 1, 0); }
      cv.circ(hc, hr, coat, csh, OW, 1);
      // snout + jaw
      const jawA = J.jaw * 0.45; const jaw = snoutTip.clone().addScaledVector(V(0, 1, 0), -0.04 * H - jawA * 0.12 * H).addScaledVector(J.hf, -0.04 * H * jawA);
      const jb = hc.clone().addScaledVector(J.hf, 0.05 * H).addScaledVector(V(0, 1, 0), -0.08 * H);
      if (J.jaw > 0.08) { cv.seg(jb.clone().addScaledVector(V(0, 1, 0), 0.02 * H), jaw.clone().addScaledVector(V(0, 1, 0), 0.03 * H), 0.035 * H, [0.55, 0.08, 0.1], 0);
        cv.seg(jb, jaw, 0.03 * H, muz || coat, OW); }
      cv.band(hc.clone().addScaledVector(J.hf, 0.04 * H), snoutTip, 0.11 * H, 0.075 * H, muz || coat, csh, OW, 2, 0);
      cv.circ(hc, inner(hc, hr), coat, csh, 0, 1);
      cv.circ(snoutTip.clone().addScaledVector(J.hf, 0.01 * H).addScaledVector(V(0, 1, 0), 0.02 * H), 0.045 * H, ink, ink, 0, 0);
      // eye on the camera side (+ brow when barking / chasing: angry)
      const eye = hc.clone().addScaledVector(J.hf, 0.09 * H).addScaledVector(V(0, 1, 0), 0.05 * H).addScaledVector(sideV, 0.14 * H);
      if (!cv.behind(eye)) { cv.circ(eye, 0.034 * H, [1, 1, 1], [1, 1, 1], 1.6, 0); cv.circ(eye.clone().addScaledVector(J.hf, 0.01 * H), 0.018 * H, ink, ink, 0, 0);
        if (def.angry !== false) cv.seg(eye.clone().addScaledVector(V(0, 1, 0), 0.04 * H).addScaledVector(J.hf, -0.03 * H), eye.clone().addScaledVector(V(0, 1, 0), 0.02 * H).addScaledVector(J.hf, 0.035 * H), 0, ink, 0, { r: 1.6 }); }
    });
    const n = cv.flush([0, 1], ink);
    return { stats: { prims: n, overflow: cv.overflow, ms: performance.now() - t0 }, pose: J };
  }
  return { mesh: cv.mesh, depthMesh: cv.depthMesh, canvas: cv, update, pose, kind: 'creature' };
}
