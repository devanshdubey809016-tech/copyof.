// Design-driven 2D illustrated toon/stickman character for 3D scenes.
// A design JSON (projects/<video>/characters/<id>.json, schema in documentation/architecture/CHARACTER_SYSTEM.md) sets proportions,
// palette, hair, headwear, garment, sleeves, accessories. The Rig supplies joints per frame; this module draws flat cel-shaded
// shapes with constant ink outlines (SDFCanvas), builds an invisible 3D shadow proxy, and contact spheres for ground occlusion.
import * as THREE from 'three';
import { SDFCanvas } from './sdf2d.js';
import { Rig } from '../animation/rig.js';
import { PROPS2D } from './props2d.js';

const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
const sm = (x, a, b) => THREE.MathUtils.smoothstep(x, a, b);
const GARMENTS = {   // hem: height above ground at rest (1.72 m character), top/bot: half widths
  coat: { hem: 0.50, top: 0.155, bot: 0.27, opening: true, lapels: true, buttons: 3, belt: true },
  jacket: { hem: 0.80, top: 0.16, bot: 0.19, opening: true, lapels: true, buttons: 2 },
  shirt: { hem: 0.86, top: 0.15, bot: 0.15, opening: true, buttons: 4, collar: 'shirt', tucked: true },
  sweater: { hem: 0.84, top: 0.16, bot: 0.16, collar: 'round' },
  tunic: { hem: 0.62, top: 0.155, bot: 0.22, belt: true, collar: 'round' },
  robe: { hem: 0.10, top: 0.16, bot: 0.30, belt: true, collar: 'round' },
  dress: { hem: 0.40, top: 0.14, bot: 0.30, collar: 'round' },
  uniform: { hem: 0.80, top: 0.17, bot: 0.18, buttons: 5, belt: true, collar: 'high', epaulettes: true },
  overalls: { hem: 0.84, top: 0.15, bot: 0.16, bib: true, collar: 'shirt' },
  labcoat: { hem: 0.48, top: 0.16, bot: 0.25, opening: true, lapels: true, buttons: 3, pockets: true },
  vest: { hem: 0.84, top: 0.15, bot: 0.16, opening: true, buttons: 4, sleeveless: true },
};
export const DEFAULT_PALETTE = { skin: [0.96, 0.95, 0.92], skinShade: [0.70, 0.70, 0.74], ink: [0, 0, 0], limb: [0.085, 0.085, 0.10], shoe: [0.07, 0.06, 0.06] };

export function shade(c, k = 0.66) { return c.map((v, i) => v * k * [1, 0.97, 1.08][i]); }

export function createCharacter(design, track, ctx) {
  // ctx: { W, H, fps, frames, root (THREE.Object3D for proxies), proxyLayer, colliders, ground, resolveTarget, sampleLight }
  const t0 = performance.now();
  const P = { ...DEFAULT_PALETTE, ...(design.palette || {}) };
  const GD = { ...(GARMENTS[design.garment?.type || 'jacket']), ...(design.garment || {}) };
  GD.color = GD.color || [0.35, 0.40, 0.55]; GD.shade = GD.shade || shade(GD.color);
  const OW = design.outlinePx ?? 3.2, DW = design.detailPx ?? 2.2;
  const cv = new SDFCanvas(ctx.W, ctx.H, design.maxPrims || 180);
  const rig = new Rig(design, track, ctx);
  const D = rig.D; const s = D.s;
  // held 2D props (attached to a hand for a time window)
  rig.held = (track.props || []).map(h => ({ ...h, hand: h.hand || 'R', t0: h.t0 ?? 0, t1: h.t1 ?? 1e9, def: PROPS2D[h.type] }))
    .filter(h => { if (!h.def) console.warn('unknown 2D prop', h.type); return !!h.def; })
    .map(h => ({ ...h, points: Pz => h.def.points(Pz, h, D) }));
  rig.prepare();

  // ---------------- shadow proxy (invisible, shadow-map only)
  const proxyMat = new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false });
  const proxies = [];
  const mkCap = (r, len) => { const m = new THREE.Mesh(new THREE.CapsuleGeometry(r, Math.max(len, 0.001), 4, 8), proxyMat); m.matrixAutoUpdate = false; m.castShadow = true; m.layers.set(ctx.proxyLayer); ctx.root.add(m); return m; };
  const bones = [['hipL', 'kneeL', 0.03], ['kneeL', 'ankleL', 0.028], ['hipR', 'kneeR', 0.03], ['kneeR', 'ankleR', 0.028], ['shoulderL', 'elbowL', 0.028], ['elbowL', 'wristL', 0.025],
    ['shoulderR', 'elbowR', 0.028], ['elbowR', 'wristR', 0.025], ['heelL', 'toeL', 0.032], ['heelR', 'toeR', 0.032]];
  const P0 = rig.pose(0).J;
  for (const [a, b, r] of bones) proxies.push({ m: mkCap(r * s, P0[a].distanceTo(P0[b])), a, b });
  const hemLen = D.hip - GD.hem * s; const torsoH = D.spine + hemLen;
  const torso = new THREE.Mesh(new THREE.CylinderGeometry(GD.top * s * 0.9, GD.bot * s * 0.85, torsoH, 12), proxyMat); torso.matrixAutoUpdate = false; torso.castShadow = true; torso.layers.set(ctx.proxyLayer); ctx.root.add(torso);
  const headM = new THREE.Mesh(new THREE.SphereGeometry(D.headR, 14, 10), proxyMat); headM.matrixAutoUpdate = false; headM.castShadow = true; headM.layers.set(ctx.proxyLayer); ctx.root.add(headM);
  const hands = ['L', 'R'].map(sd => { const m = new THREE.Mesh(new THREE.SphereGeometry(D.hand, 8, 6), proxyMat); m.matrixAutoUpdate = false; m.castShadow = true; m.layers.set(ctx.proxyLayer); ctx.root.add(m); return m; });
  let hatM = null; if (design.headwear && design.headwear.type !== 'none') { hatM = new THREE.Mesh(new THREE.CylinderGeometry(D.headR * 1.05, D.headR * 1.3, D.headR * 0.8, 12), proxyMat); hatM.matrixAutoUpdate = false; hatM.castShadow = true; hatM.layers.set(ctx.proxyLayer); ctx.root.add(hatM); }
  const segMat = (A, B, m) => { const d = B.clone().sub(A); const q = new THREE.Quaternion().setFromUnitVectors(V(0, 1, 0), d.clone().normalize());
    m.matrix.compose(A.clone().add(B).multiplyScalar(0.5), q, V(1, 1, 1)); };

  let lastStats = {};
  function update(f, camera, keyLightPos) {
    const tU = performance.now();
    const Pz = rig.pose(f); const J = Pz.J; const H = Pz.frames.head, C = Pz.frames.chest;
    // proxies
    for (const p of proxies) segMat(J[p.a], J[p.b], p.m);
    const down = J.pelvis.clone().sub(J.chest).normalize(); const hem = J.pelvis.clone().addScaledVector(down, hemLen);
    segMat(hem, J.chest.clone().addScaledVector(C.u, 0.02 * s), torso); headM.matrix.makeTranslation(J.head.x, J.head.y, J.head.z);
    hands.forEach((m, i) => { const h = J[i ? 'handR' : 'handL']; m.matrix.makeTranslation(h.x, h.y, h.z); });
    if (hatM) segMat(J.head.clone().addScaledVector(H.u, D.headR * 0.55), J.head.clone().addScaledVector(H.u, D.headR * 1.25), hatM);
    // lighting integration: tint toward the design's shadow colour when the character stands out of the key light
    const L = ctx.sampleLight ? ctx.sampleLight(J.chest, Pz) : null;
    if (L) cv.tint.set(...L); else cv.tint.set(1, 1, 1);

    cv.begin(camera);
    const camPos = new THREE.Vector3().setFromMatrixPosition(camera.matrixWorld); const toCam = p => camPos.clone().sub(p).normalize();
    const pc = cv.proj(J.chest); const lp = keyLightPos ? cv.proj(J.chest.clone().add(keyLightPos.clone().sub(J.chest).normalize().multiplyScalar(0.3))) : { x: pc.x + 1, y: pc.y + 1 };
    let lx = lp.x - pc.x, ly = lp.y - pc.y; const ll = Math.hypot(lx, ly) || 1; lx /= ll; ly /= ll;
    const facing = C.f; const fdot = facing.dot(toCam(J.chest)); const fa = sm(fdot, 0.05, 0.35), ba = sm(-fdot, 0.05, 0.35);
    const CL = (u, x, y, z) => J.chest.clone().addScaledVector(C.r, x * s).addScaledVector(C.u, y * s).addScaledVector(C.f, z * s);
    const pantsCol = design.pants || P.limb;
    // --- legs
    for (const sd of ['L', 'R']) {
      cv.group('leg' + sd, cv.viewDepth(J['knee' + sd]) + 0.12, () => {
        const lr = design.pants ? 0.03 : 0.026, sr = design.pants ? 0.028 : 0.024;
        cv.seg(J['hip' + sd], J['knee' + sd], lr * s, pantsCol, OW); cv.seg(J['knee' + sd], J['ankle' + sd], sr * s, pantsCol, OW);
        const boot = design.boots; if (boot) cv.seg(J['ankle' + sd].clone().lerp(J['knee' + sd], 0.25), J['ankle' + sd], 0.034 * s, P.shoe, OW);
        cv.seg(J['heel' + sd], J['toe' + sd], 0.034 * s, P.shoe, OW);
      });
    }
    // --- body garment
    cv.group('body', cv.viewDepth(J.chest), () => {
      const top = J.chest.clone().addScaledVector(C.u, 0.04 * s); const prof = 0.64 + 0.36 * Math.abs(fdot);   // torso depth < width
      cv.band(top, hem, GD.top * s * prof, GD.bot * s * prof, GD.color, GD.shade, OW, 5, 2, {});
      if (GD.bib) cv.band(CL(0, 0, -0.05, 0.02), J.pelvis, 0.1 * s * prof, 0.12 * s * prof, GD.bibColor || GD.color, GD.shade, DW, 2, 0);
      if (GD.belt) { const b0 = J.pelvis.clone().addScaledVector(C.u, 0.08 * s), b1 = J.pelvis.clone().addScaledVector(C.u, 0.0);
        const wb = THREE.MathUtils.lerp(GD.top, GD.bot, (D.spine - 0.04 * s) / (D.spine + hemLen)) * s * 1.02 * prof; cv.band(b0, b1, wb, wb * 1.01, GD.beltColor || shade(GD.color, 0.55), GD.beltColor || shade(GD.color, 0.55), DW, 1, 0); }
      if (fa > 0) {
        if (GD.opening) cv.seg(CL(0, 0, 0.0, 0.16), J.pelvis.clone().addScaledVector(down, hemLen * 0.98).addScaledVector(C.f, 0.2 * s * GD.bot / 0.27), 0, P.ink, 0, { r: DW * 0.5, alpha: fa });
        if (GD.lapels) for (const sx of [-1, 1]) cv.seg(CL(0, sx * 0.075, -0.01, 0.13), CL(0, sx * 0.005, -0.2, 0.19), 0, P.ink, 0, { r: DW * 0.5, alpha: fa });
        const nb = GD.buttons || 0; for (let i = 0; i < nb; i++) { const y = -0.12 - i * (0.36 / Math.max(nb, 1)); cv.circ(CL(0, GD.opening ? 0.03 : 0, y, 0.165 + 0.02 * i / nb), 0.012, P.ink, P.ink, 0, 0, { alpha: fa }); }
        if (GD.collar === 'shirt') for (const sx of [-1, 1]) cv.seg(CL(0, sx * 0.05, 0.04, 0.10), CL(0, sx * 0.012, -0.04, 0.15), 0.014, GD.collarColor || [0.95, 0.95, 0.93], DW, { alpha: fa });
        if (GD.pockets) for (const sx of [-1, 1]) cv.seg(CL(0, sx * 0.1, -0.45, 0.2), CL(0, sx * 0.16, -0.45, 0.2), 0, P.ink, 0, { r: DW * 0.5, alpha: fa });
        if (GD.emblem) cv.circ(CL(0, 0.08, -0.08, 0.16), 0.022, GD.emblem, GD.emblem, DW, 0, { alpha: fa });
      }
      for (const y of GD.stripes || []) {   // reflective / decorative bands across the torso (chest-local height, metres)
        const a = J.chest.clone().addScaledVector(C.u, y * s), b = a.clone().addScaledVector(C.u, -0.035 * s); const fr = (0.04 * s - y * s) / (D.spine + hemLen);
        const w = THREE.MathUtils.lerp(GD.top, GD.bot, Math.max(0, fr)) * s * prof * 1.01; cv.band(a, b, w, w, GD.stripeColor || [0.85, 0.88, 0.35], GD.stripeColor || [0.85, 0.88, 0.35], DW, 1, 0); }
      if (GD.collar === 'high') cv.band(top, top.clone().addScaledVector(C.u, 0.05 * s), 0.065 * s, 0.06 * s, GD.shade, GD.shade, DW, 1, 0);
      if (GD.epaulettes) for (const sx of [-1, 1]) cv.seg(CL(0, sx * 0.1, 0.03, 0), CL(0, sx * 0.17, 0.0, 0), 0.02, GD.epauletteColor || [0.75, 0.6, 0.2], DW);
      if (ba > 0 && GD.opening) cv.seg(J.pelvis.clone().addScaledVector(down, hemLen * 0.98).addScaledVector(C.f, -0.2 * s * GD.bot / 0.27), J.pelvis.clone().addScaledVector(C.f, -0.2 * s * GD.bot / 0.27), 0, P.ink, 0, { r: DW * 0.5, alpha: ba * (GD.hem < 0.6 ? 1 : 0) });
      for (const a of design.accessories || []) {
        if (a.type === 'scarf') { cv.seg(CL(0, -0.1, 0.02, -0.02), CL(0, 0.1, 0.02, -0.02), 0.042, a.color, OW, { shade: shade(a.color) }); if (fa > 0) cv.seg(CL(0, 0.06, -0.01, 0.12), CL(0, 0.075, -0.18, 0.17), 0.03, a.color, OW, { alpha: fa }); }
        if (a.type === 'tie' && fa > 0) cv.band(CL(0, 0, 0.0, 0.15), CL(0, 0, -0.32, 0.19), 0.018 * s, 0.03 * s, a.color, shade(a.color), DW, 1, 0, { alpha: fa });
        if (a.type === 'badge' && fa > 0) cv.circ(CL(0, -0.08, -0.08, 0.165), 0.02, a.color, shade(a.color), DW, 0, { alpha: fa });
        if (a.type === 'bowtie' && fa > 0) { const k = CL(0, 0, 0.0, 0.16); for (const sx of [-1, 1]) cv.ell3(CL(0, sx * 0.03, 0.0, 0.158), C.r.clone().multiplyScalar(0.028 * s), C.u.clone().multiplyScalar(0.018 * s), a.color, DW, 2, 0, { alpha: fa }); cv.circ(k, 0.011, a.color, shade(a.color), DW, 0, { alpha: fa }); }
        if (a.type === 'suspenders') for (const sx of [-1, 1]) { cv.seg(CL(0, sx * 0.09, 0.02, 0.15), CL(0, sx * 0.075, -0.42, 0.19), 0.011, a.color, DW, { alpha: fa }); if (ba > 0) cv.seg(CL(0, sx * 0.09, 0.02, -0.15), CL(0, sx * 0.03, -0.42, -0.19), 0.011, a.color, DW, { alpha: ba }); }
        if (a.type === 'strap') cv.seg(CL(0, -0.13, 0.0, 0.0), J.pelvis.clone().addScaledVector(C.r, 0.15 * s), 0.016, a.color, DW);
        if (a.type === 'apron' && fa > 0) cv.band(CL(0, 0, -0.12, 0.17), J.pelvis.clone().addScaledVector(down, hemLen * 0.6).addScaledVector(C.f, 0.2 * s), 0.11 * s, 0.15 * s, a.color, shade(a.color), DW, 2, 0, { alpha: fa });
      }
    });
    // --- arms, hands, held props
    const sleeves = GD.sleeveless && !design.sleeveColor ? 'none' : (design.sleeves || 'long');
    for (const sd of ['L', 'R']) {
      const key = cv.viewDepth(J['elbow' + sd].clone().lerp(J['shoulder' + sd], 0.5)) - 0.03;   // true depth: arms in front of the body from the character's view are hidden from behind
      cv.group('arm' + sd, key, () => {
        const slc = design.sleeveColor || GD.color, bare = design.armColor || P.limb;   // sleeveColor: shirt under a vest; armColor: rolled-up / bare arms
        const uc = sleeves === 'none' ? bare : slc, fc = sleeves === 'long' ? slc : bare;
        cv.seg(J['shoulder' + sd], J['elbow' + sd], (sleeves === 'none' ? 0.022 : 0.03) * s, uc, OW, { shade: GD.shade });
        cv.seg(J['elbow' + sd], J['wrist' + sd], (sleeves === 'long' ? 0.027 : 0.02) * s, fc, OW);
      });
      const hd = J['hand' + sd]; const handKey = cv.viewDepth(hd) < cv.viewDepth(J.head) - 0.08 ? cv.viewDepth(hd) - 0.32 * s : Math.min(key, cv.viewDepth(hd) - 0.03) - 0.002;   // hands in front of the face draw over the head
      cv.group('hand' + sd, handKey, () => {
        for (const h of rig.held) if (h.hand === sd && Pz.t >= h.t0 && Pz.t <= h.t1) h.def.draw(cv, Pz, h, D, { ink: P.ink, OW, DW });
        const hc = design.gloves || P.skin, hs = design.gloves ? shade(design.gloves) : P.skinShade;
        const dir = hd.clone().sub(J['wrist' + sd]).normalize(); const side = dir.clone().cross(C.u).normalize().multiplyScalar(sd === 'L' ? -1 : 1);
        const pose = Pz.hand[sd].pose;
        const r = (pose === 'fist' ? 0.04 : D.hand / s);
        cv.circ(hd, r * s, hc, hs, OW, 1, {});
        if (pose === 'point') cv.seg(hd.clone().addScaledVector(dir, 0.03 * s), hd.clone().addScaledVector(dir, 0.085 * s), 0.011 * s, hc, OW);
        else if (pose === 'open') for (const k of [-1, 0, 1]) cv.seg(hd.clone().addScaledVector(dir, 0.03 * s), hd.clone().addScaledVector(dir, 0.07 * s).addScaledVector(side, k * 0.022 * s), 0.009 * s, hc, DW);
        if (pose !== 'fist') cv.circ(hd.clone().addScaledVector(side, 0.026 * s).addScaledVector(dir, 0.012 * s), 0.016 * s, hc, hs, OW, 0);
      });
    }
    // --- head
    const hc = J.head; const hdot = H.f.dot(toCam(hc)); const R = D.headR;
    const HL = (x, y, z) => hc.clone().addScaledVector(H.r, x * R / 0.17).addScaledVector(H.u, y * R / 0.17).addScaledVector(H.f, z * R / 0.17);
    { const hair0 = design.hair || {}; if (hair0.style === 'long') { const hcol0 = hair0.color || [0.15, 0.1, 0.07]; const back = HL(0, -0.16, -0.13); const hw0 = 0.3 + 0.7 * Math.abs(H.f.dot(toCam(hc)));   // thin in profile
      cv.group('hairBack', cv.viewDepth(back) + (cv.viewDepth(back) > cv.viewDepth(hc) ? 0.05 : -0.2), () =>      // behind the body when facing the camera
        cv.band(HL(0, 0.02, -0.08), HL(0, -0.33, -0.11), 0.15 * R / 0.17 * hw0, 0.12 * R / 0.17 * hw0, hcol0, shade(hcol0), OW, 6, 0)); } }
    cv.group('head', cv.viewDepth(hc) - 0.25 * s, () => {
      const hair = design.hair || { style: 'short', color: [0.15, 0.1, 0.07] }; const hcol = hair.color || [0.15, 0.1, 0.07];
      const capN = (u, f) => H.u.clone().multiplyScalar(u).addScaledVector(H.f, f).normalize();
      const HAIR = { slick: [0.70, -0.71, -0.02], victory: [0.55, -0.84, -0.22], short: [0.62, -0.78, -0.12], long: [0.5, -0.86, -0.25], bun: [0.62, -0.78, -0.1], ponytail: [0.6, -0.8, -0.12], curly: [0.7, -0.7, -0.2], buzz: [0.75, -0.66, 0.05] };
      // back-of-head pieces (ponytail, bun, rolled nape): behind the head when it faces the camera, over it when seen from behind
      const backPieces = () => {
        if (hair.style === 'ponytail') cv.seg(HL(0, 0.04, -0.17), HL(0, -0.2, -0.23), 0.035 * R / 0.17, hcol, OW);
        if (hair.style === 'bun') cv.circ(HL(0, 0.15, -0.12), 0.065 * R / 0.17, hcol, shade(hcol), OW, 0);
      };
      const backFront = H.f.dot(toCam(hc)) < -0.15;     // seen from behind
      if (!backFront) backPieces();
      cv.circ(hc, R, P.skin, P.skinShade, OW, 1, { alpha: 1 });
      const hd = HAIR[hair.style]; if (hd) cv.cap(hc, R * 1.015, capN(hd[0], hd[1]), hd[2], hcol, OW);
      if (backFront) backPieces();
      if (hair.style === 'victory') for (const sx of [-1, 1]) {   // 1940s victory rolls on top
        const rp = HL(sx * 0.065, 0.152, 0.085); cv.circ(rp, 0.046 * R / 0.17, hcol, shade(hcol), OW, 1); }
      if (hair.style === 'slick') { const vis = sm(Math.abs(H.r.dot(toCam(HL(0, 0.17, 0)))), 0.15, 0.5) * 0 + 1;   // side parting line
        cv.seg(HL(-0.06, 0.16, 0.09), HL(-0.075, 0.13, -0.08), 0, P.ink, 0, { r: DW * 0.5, alpha: 0.6 * vis }); }
      if (design.facial_hair === 'beard') cv.cap(hc, R * 1.01, capN(-0.75, 0.66), 0.42, hcol, OW);
      // face from projected anchors (natural turn into profile / back view)
      const F = rig.pose(f).face; const blink = F.blink;
      for (const sx of [-0.06, 0.06]) {
        const e = HL(sx, -0.0, 0.155); const vis = sm(e.clone().sub(hc).normalize().dot(toCam(e)), 0.05, 0.3);
        if (vis > 0) {
          const up = H.u.clone(), rt = H.r.clone();
          cv.ell3(e, rt.multiplyScalar(0.02 * R / 0.17 * (F.eye > 1.1 ? 1.15 : 1)), up.multiplyScalar(0.03 * R / 0.17 * Math.max(0.08, F.eye * blink)), P.ink, 0, 2, 0, { alpha: vis });
          const raise = 0.012 * F.brow + (F.asym && sx > 0 ? 0.012 : 0); const ang = 0.015 * F.browAng * Math.sign(sx);   // inner end up when worried
          const b0 = HL(sx - 0.035 * Math.sign(sx) * -1 * -1, 0.075 + raise + (sx > 0 ? -ang : ang), 0.15), b1 = HL(sx + 0.035 * Math.sign(sx), 0.075 + raise - (sx > 0 ? -ang : ang) * 0, 0.15);
          const inner = HL(sx * 0.4, 0.075 + raise + ang * Math.sign(sx) * 1.5, 0.158), outer = HL(sx * 1.6, 0.075 + raise, 0.148);
          cv.seg(inner, outer, 0, P.ink, 0, { r: DW * 0.7, alpha: vis });
          if (design.accessories?.some(a => a.type === 'glasses')) cv.ell3(e, H.r.clone().multiplyScalar(0.038 * R / 0.17), H.u.clone().multiplyScalar(0.032 * R / 0.17), P.ink, 0, 3, DW * 0.45, { alpha: vis, sm: 0 });
        }
      }
      const mv = sm(hdot, 0.1, 0.35);
      if (mv > 0) {
        const m0 = HL(-0.035, -0.072, 0.158), m1 = HL(0.035, -0.072, 0.158), mm = HL(0, -0.072 - 0.022 * F.mouth, 0.162);
        if (F.open > 0.12) cv.ell3(HL(0, -0.08, 0.16), H.r.clone().multiplyScalar(0.022 * R / 0.17 * (1 + 0.3 * Math.max(F.mouth, 0))), H.u.clone().multiplyScalar(0.022 * R / 0.17 * F.open), [0.25, 0.05, 0.05], DW * 0.8, 2, 0, { alpha: mv, line: P.ink });
        else { cv.seg(m0, mm, 0, P.ink, 0, { r: DW * 0.75, alpha: mv }); cv.seg(mm, m1, 0, P.ink, 0, { r: DW * 0.75, alpha: mv }); }
        if (design.facial_hair === 'mustache' || design.facial_hair === 'beard') cv.seg(HL(-0.04, -0.045, 0.165), HL(0.04, -0.045, 0.165), 0.014, hcol, DW, { alpha: mv });
      }
      const side = Math.abs(H.f.dot(camera.getWorldDirection(V()).cross(V(0, 1, 0)).normalize()));
      if (design.nose === true && Math.abs(hdot) < 0.35) cv.seg(HL(0, -0.01, 0.165), HL(0, -0.035, 0.19), 0.012 * R / 0.17, P.skin, DW, { shade: P.skinShade, alpha: sm(0.75 - Math.abs(hdot), 0, 0.2) * sm(hdot, -0.2, 0.1) });
      // headwear
      const hw = design.headwear; if (hw && hw.type !== 'none') {
        const c = hw.color || [0.22, 0.2, 0.2], cs = hw.shade || shade(c, 0.6);
        const top = (y) => HL(0, y, 0);
        const k = R / 0.17;
        if (hw.type === 'fedora') {
          const hb = HL(0, 0.10, 0); cv.ell3(hb, H.r.clone().multiplyScalar(0.27 * k), H.f.clone().multiplyScalar(0.27 * k), c, OW, 2, 0, { shade: cs });
          cv.band(HL(0, 0.11, 0), HL(0, 0.255, 0), 0.155 * k, 0.125 * k, c, cs, OW, 4, 2); cv.band(HL(0, 0.112, 0), HL(0, 0.145, 0), 0.153 * k, 0.148 * k, hw.band || [0.06, 0.05, 0.05], hw.band || [0.06, 0.05, 0.05], DW, 1, 0);
          cv.ell3(HL(0, 0.255, 0), H.r.clone().multiplyScalar(0.125 * k), H.f.clone().multiplyScalar(0.125 * k), c, OW, 2, 0);
        } else if (hw.type === 'hardhat') {          // brim (peak forward) + dome + ridge
          cv.ell3(HL(0, 0.055, 0.025), H.r.clone().multiplyScalar(0.205 * k), H.f.clone().multiplyScalar(0.225 * k), cs, OW, 2, 0);
          cv.cap(HL(0, 0.02, 0), R * 1.07, H.u.clone(), 0.12, c, OW);
        } else if (hw.type === 'helmet') {
          // brim all round, slightly longer at the back; one dome; ridge comb front-to-back. No second (shaded) cap: two overlapping
          // caps showed a moving seam and a horn-like brim tip in back / 3-4 back views (video_001 s11).
          if (hw.brim !== false) cv.ell3(HL(0, 0.04, -0.012), H.r.clone().multiplyScalar(0.222 * k), H.f.clone().multiplyScalar(0.238 * k), cs, OW, 2, 0);
          cv.cap(hc, R * 1.1, H.u.clone().multiplyScalar(0.9).addScaledVector(H.f, -0.25).normalize(), -0.1, c, OW);
          { const up = HL(0, 0.205, 0); const vr = sm(Math.abs(H.r.dot(toCam(up))), 0.25, 0.6);   // comb: visible when the head is seen side-on
            if (vr > 0) { const A = HL(0, 0.153, 0.129), Bp = HL(0, 0.2, 0), Cp = HL(0, 0.164, -0.115); cv.seg(A, Bp, 0.016 * k, cs, DW, { alpha: vr }); cv.seg(Bp, Cp, 0.016 * k, cs, DW, { alpha: vr }); } }
          if (hw.badge) { const b = HL(0, 0.12, 0.165); const vis = sm(b.clone().sub(hc).normalize().dot(toCam(b)), 0.1, 0.35); if (vis > 0) cv.ell3(b, H.r.clone().multiplyScalar(0.045 * k), H.u.clone().multiplyScalar(0.055 * k), hw.badge, DW, 2, 0, { alpha: vis }); }
        } else if (hw.type === 'cap') {
          cv.ell3(HL(0, 0.075, 0.16), H.r.clone().multiplyScalar(0.12 * k), H.f.clone().multiplyScalar(0.12 * k), cs, OW, 2, 0);
          cv.cap(HL(0, 0.0, -0.005), R * 1.04, H.u.clone().multiplyScalar(0.92).addScaledVector(H.f, -0.4).normalize(), 0.3, c, OW);
        } else if (hw.type === 'officer') {         // peaked officer's cap: black band, white flat crown, black visor, gold badge (video_006)
          const bc = hw.band || [0.05, 0.05, 0.06];
          { const vp = HL(0, 0.085, 0.15); const vv = sm(vp.clone().sub(hc).normalize().dot(toCam(vp)), -0.25, 0.1);   // visor hidden when seen from behind
            if (vv > 0) cv.ell3(vp, H.r.clone().multiplyScalar(0.125 * k), H.f.clone().multiplyScalar(0.085 * k), [0.03, 0.03, 0.035], OW, 2, 0, { alpha: vv }); }
          cv.band(HL(0, 0.07, 0), HL(0, 0.15, 0), 0.158 * k, 0.162 * k, bc, bc, OW, 2, 1);
          cv.band(HL(0, 0.145, -0.005), HL(0, 0.205, -0.015), 0.165 * k, 0.205 * k, c, cs, OW, 3, 1);
          cv.ell3(HL(0, 0.205, -0.015), H.r.clone().multiplyScalar(0.205 * k), H.f.clone().multiplyScalar(0.2 * k), c, OW, 2, 0, { shade: cs });
          if (hw.badge) { const b = HL(0, 0.115, 0.162); const vis = sm(b.clone().sub(hc).normalize().dot(toCam(b)), 0.1, 0.35); if (vis > 0) cv.ell3(b, H.r.clone().multiplyScalar(0.028 * k), H.u.clone().multiplyScalar(0.022 * k), hw.badge, DW, 2, 0, { alpha: vis }); }
        } else if (hw.type === 'souwester') {       // oilskin rain hat: low dome, brim all round, long at the back (video_006)
          cv.ell3(HL(0, 0.045, -0.05), H.r.clone().multiplyScalar(0.235 * k), H.f.clone().multiplyScalar(0.27 * k), cs, OW, 2, 0);
          cv.cap(hc, R * 1.08, H.u.clone().multiplyScalar(0.95).addScaledVector(H.f, -0.2).normalize(), 0.18, c, OW);
        } else if (hw.type === 'beanie') {
          cv.cap(hc, R * 1.06, H.u.clone(), 0.12, cs, OW); cv.cap(hc, R * 1.055, H.u.clone(), 0.34, c, OW);
        } else if (hw.type === 'turban' || hw.type === 'wrap') {
          cv.cap(HL(0, 0.03, -0.01), R * 1.14, H.u.clone().multiplyScalar(0.95).addScaledVector(H.f, -0.3).normalize(), 0.05, c, OW);
          cv.seg(HL(-0.15, 0.12, 0.1), HL(0.15, 0.21, 0.08), 0, P.ink, 0, { r: DW * 0.5, alpha: 0.7 * sm(hdot, 0, 0.3) });
        }
      }
    });
    const n = cv.flush([lx, ly], P.ink);
    // contact-occlusion spheres (world): soles, shins, hem, torso
    const sph = [];
    for (const sd of ['L', 'R']) { sph.push([...J['sole' + sd].toArray(), 0.07 * s]); sph.push([...J['knee' + sd].clone().lerp(J['ankle' + sd], 0.5).toArray(), 0.05 * s]); }
    sph.push([...hem.clone().lerp(J.pelvis, 0.3).toArray(), GD.bot * 0.8 * s]); sph.push([...J.chest.clone().lerp(J.pelvis, 0.5).toArray(), 0.12 * s]);   // small: held props must not be darkened by the torso
    lastStats = { prims: n, overflow: cv.overflow, ms: performance.now() - tU };
    return { spheres: sph, stats: lastStats, pose: Pz };
  }
  return { mesh: cv.mesh, depthMesh: cv.depthMesh, canvas: cv, rig, update, initMs: performance.now() - t0, fixStats: rig.fixStats };
}
