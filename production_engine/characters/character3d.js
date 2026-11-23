// Fully 3D-shaded character (real meshes, lit by the environment: visibility-volume light, dynamic lights, shadows, probe reflections).
// Same design JSON, rig, animation and track format as character2d.js (see documentation/architecture/CHARACTER_SYSTEM.md), so shots can
// switch style with plan.character_style = "3d" (default for new projects) or design.render = "3d" | "2d".
// Extra design keys (optional): palette.skin (use a natural tone), limbScale (1.35), nose (default true), eyes {iris:[r,g,b]}, roughness.
import * as THREE from 'three';
import { Rig } from '../animation/rig.js';
import { PROPS2D } from './props2d.js';

const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
const Y = V(0, 1, 0);
const GARMENTS = {   // hem: height above ground (1.72 m figure), top/bot: half widths (same table as the 2D character)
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
const PAL = { skin: [0.93, 0.76, 0.64], skinShade: [0.7, 0.5, 0.42], ink: [0.04, 0.035, 0.035], limb: [0.16, 0.16, 0.2], shoe: [0.09, 0.07, 0.06] };
const sh = (c, k = 0.66) => c.map((v, i) => v * k * [1, 0.97, 1.08][i]);
const HAIR = { topknot: [0.66, -0.75, -0.05], slick: [0.70, -0.71, -0.02], victory: [0.55, -0.84, -0.22], short: [0.62, -0.78, -0.12], long: [0.5, -0.86, -0.25], bun: [0.62, -0.78, -0.1], ponytail: [0.6, -0.8, -0.12], curly: [0.7, -0.7, -0.2], buzz: [0.75, -0.66, 0.05] };

export function createCharacter3D(design, track, ctx) {
  const t0 = performance.now();
  const P = { ...PAL, ...(design.palette || {}) };
  const GD = { ...(GARMENTS[design.garment?.type || 'jacket']), ...(design.garment || {}) }; GD.color = GD.color || [0.35, 0.40, 0.55]; GD.shade = GD.shade || sh(GD.color);
  const AMB = ctx.ambient ?? 0.22;   // fill so characters stay readable in shadow (grade.characterAmbient overrides)
  const rig = new Rig(design, track, ctx); const D = rig.D; const s = D.s; const LS = design.limbScale ?? 1.35;
  rig.held = (track.props || []).map(h => ({ ...h, hand: h.hand || 'R', t0: h.t0 ?? 0, t1: h.t1 ?? 1e9, def: PROPS2D[h.type] || (PROP3D[h.type] ? { points: () => [] } : null) })).filter(h => { if (!h.def) console.warn('unknown prop', h.type); return !!h.def; })
    .map(h => ({ ...h, points: Pz => h.def.points(Pz, h, D) }));
  rig.prepare();
  const root = new THREE.Group(); root.name = 'char3d_' + (design.id || '');
  // ---------- materials (patched with the environment lighting kit so the character is lit like every DYNAMIC object)
  const kit = ctx.kit, env = ctx.env; const mode = kit && kit.VV && kit.VV.tex.value ? 'vv' : 'none';
  const p0 = rig.pose(0).J.pelvis; let probe = env && env.probes[0];
  if (env) for (const p of env.probes) { const a = p.boxMin.value, b = p.boxMax.value; if (p0.x >= a.x && p0.x <= b.x && p0.y >= a.y && p0.y <= b.y && p0.z >= a.z && p0.z <= b.z) { probe = p; break; } }
  const mats = new Map(); const base = [];
  const mat = (c, rough = design.roughness ?? 0.62, extra = {}) => {
    const key = extra.tag ? 'tag:' + extra.tag : c.map(v => v.toFixed(3)).join(',') + rough + JSON.stringify(extra);
    if (!mats.has(key)) { const m = new THREE.MeshStandardMaterial({ color: new THREE.Color().setRGB(c[0], c[1], c[2], THREE.SRGBColorSpace), roughness: rough, metalness: extra.metal ?? 0, ...(extra.mat || {}) });
      if (probe) { m.envMap = probe.env; m.envMapIntensity = 1; } if (kit) kit.patch(m, mode, probe); if (m.map) m.emissiveMap = m.map; base.push([m, m.color.clone()]); mats.set(key, m); }
    return mats.get(key);
  };
  const mesh = (geo, c, parent, o = {}) => { const m = new THREE.Mesh(geo, o.material || mat(c, o.rough, o)); m.matrixAutoUpdate = false; m.castShadow = o.shadow ?? true; m.receiveShadow = true; (parent || root).add(m); return m; };
  const sphere = (r, c, parent, o) => mesh(new THREE.SphereGeometry(r, 20, 14), c, parent, o);
  const place = (m, x, y, z, sx = 1, sy = 1, sz = 1, q) => { m.matrix.compose(V(x, y, z), q || new THREE.Quaternion(), V(sx, sy, sz)); return m; };
  const qa = new THREE.Quaternion();
  const between = (m, A, B, k = 1) => { const d = B.clone().sub(A); const L = d.length() || 1e-6; qa.setFromUnitVectors(Y, d.divideScalar(L)); m.matrix.compose(A.clone().add(B).multiplyScalar(0.5), qa, V(1, L / m.userData.L0, 1)); return m; };
  const capsule = (r, L, c, parent, o) => { const m = mesh(new THREE.CapsuleGeometry(r, Math.max(L, 0.002), 6, 14), c, parent, o); m.userData.L0 = Math.max(L, 0.002) + 2 * r; return m; };
  const basis = (g, o, r, u, f) => { g.matrix.makeBasis(r, u, f).setPosition(o); };
  const group = (parent) => { const g = new THREE.Group(); g.matrixAutoUpdate = false; (parent || root).add(g); return g; };

  // ---------- legs / feet
  const pantsCol = design.pants || P.limb; const legs = {}; const feet = {};
  for (const sd of ['L', 'R']) {
    const lr = (design.pants ? 0.03 : 0.026) * LS * s, sr = (design.pants ? 0.028 : 0.024) * LS * s;
    legs[sd] = { th: capsule(lr, 0.4, pantsCol, null), sh: capsule(sr, 0.4, pantsCol, null), boot: design.boots ? capsule(0.036 * s * 1.1, 0.1, P.shoe, null) : null };
    feet[sd] = capsule(0.034 * s * 1.15, 0.1, P.shoe, null);
  }
  const pelvisM = sphere(1, pantsCol, null);
  // ---------- torso (garment lathe, chest-local group for details)
  const hemLen = D.hip - GD.hem * s; const prof = 0.7; const torsoLen = D.spine + hemLen + 0.04 * s;
  const prof2 = []; const nR = 10; for (let i = 0; i <= nR; i++) { const y = i / nR; prof2.push(new THREE.Vector2((GD.bot + (GD.top - GD.bot) * y) * s * (1 + 0.05 * Math.sin(Math.PI * y)), y * torsoLen)); }
  for (const [k, yy] of [[0.9, 0.012], [0.68, 0.03], [0.4, 0.045], [0.001, 0.05]]) prof2.push(new THREE.Vector2(GD.top * s * k, torsoLen + yy * s));
  const lathe = new THREE.LatheGeometry(prof2, 36); const torso = mesh(lathe, GD.color, null, { rough: design.garmentRough ?? 0.8 }); torso.receiveShadow = false;   // avoids shadow-map streaks on the long smooth garment
  const CG = group(); const CS = new THREE.Group(); CS.matrixAutoUpdate = false; CG.add(CS);   // chest-local, units of metres * s (via CS scale)
  const cl = (x, y, z) => V(x, y, z);
  const neck = capsule(0.04 * s, 0.05 * s, P.skin, null);
  if (GD.belt) { const bc = GD.beltColor || sh(GD.color, 0.55); var beltM = mesh(new THREE.CylinderGeometry(1, 1, 0.035 * s, 32, 1, false), bc, null); }
  const detail = [];   // chest-local meshes
  const dm = (m) => { detail.push(m); return m; };
  const chestMesh = (geo, c, x, y, z, sx = 1, sy = 1, sz = 1, o = {}) => { const m = mesh(geo, c, CS, { shadow: false, ...o }); place(m, x, y, z, sx, sy, sz); return m; };
  const fz = (y) => { const fr = Math.min(1, Math.max(0, (0.04 - y) / (torsoLen / s))); const hw = (GD.top + (GD.bot - GD.top) * fr) * (1 + 0.05 * Math.sin(Math.PI * (1 - fr))); return hw * prof + 0.003; };   // front surface z of the garment at chest-local height y
  const nb = GD.buttons || 0;
  if (GD.opening) chestMesh(new THREE.BoxGeometry(0.004, 0.45, 0.003), sh(GD.color, 0.45), 0, -0.22, fz(-0.22), 1, 1, 1);
  for (let i = 0; i < nb; i++) { const y = -0.12 - i * (0.36 / Math.max(nb, 1)); chestMesh(new THREE.SphereGeometry(0.013, 10, 8), P.ink, GD.opening ? 0.03 : 0, y, fz(y), 1, 1, 0.6); }
  if (GD.lapels) for (const sx of [-1, 1]) { const m = chestMesh(new THREE.BoxGeometry(0.012, 0.2, 0.01), sh(GD.color, 0.5), sx * 0.04, -0.1, 0.16, 1, 1, 1); m.matrix.compose(V(sx * 0.04, -0.1, fz(-0.1)), new THREE.Quaternion().setFromEuler(new THREE.Euler(0, 0, sx * 0.4)), V(1, 1, 1)); }
  if (GD.collar === 'shirt') for (const sx of [-1, 1]) { const m = chestMesh(new THREE.BoxGeometry(0.05, 0.03, 0.008), GD.collarColor || [0.95, 0.95, 0.93], 0, 0, 0); m.matrix.compose(V(sx * 0.03, 0.045, fz(0.045) - 0.01), new THREE.Quaternion().setFromEuler(new THREE.Euler(0.3, 0, -sx * 0.5)), V(1, 1, 1)); }
  if (GD.collar === 'high') chestMesh(new THREE.CylinderGeometry(0.06, 0.066, 0.05, 20, 1, true), GD.shade, 0, 0.06, 0, 1, 1, 0.9);
  if (GD.collar === 'round') chestMesh(new THREE.TorusGeometry(0.06, 0.012, 8, 20), GD.shade, 0, 0.045, 0.0, 1, 1, 1).matrix.compose(V(0, 0.045, 0), new THREE.Quaternion().setFromEuler(new THREE.Euler(Math.PI / 2, 0, 0)), V(1, 0.9, 1));
  if (GD.pockets) for (const sx of [-1, 1]) chestMesh(new THREE.BoxGeometry(0.07, 0.01, 0.008), sh(GD.color, 0.55), sx * 0.1, -0.42, fz(-0.42));
  if (GD.emblem) chestMesh(new THREE.CylinderGeometry(0.024, 0.024, 0.006, 16), GD.emblem, 0.08, -0.08, 0, 1, 1, 1).matrix.compose(V(0.08, -0.08, fz(-0.08)), new THREE.Quaternion().setFromEuler(new THREE.Euler(Math.PI / 2, 0, 0)), V(1, 1, 1));
  if (GD.epaulettes) for (const sx of [-1, 1]) chestMesh(new THREE.BoxGeometry(0.075, 0.012, 0.045), GD.epauletteColor || [0.75, 0.6, 0.2], sx * 0.135, 0.03, 0);
  if (GD.bib) chestMesh(new THREE.BoxGeometry(0.2, 0.26, 0.012), GD.bibColor || GD.color, 0, -0.17, fz(-0.17));
  const stripes = (GD.stripes || []).map(y => { const m = mesh(new THREE.CylinderGeometry(1, 1, 0.034 * s, 36, 1, false), GD.stripeColor || [0.85, 0.88, 0.35], null, { shadow: false }); m.userData.y = y; return m; });
  for (const a of design.accessories || []) {
    if (a.type === 'scarf') { chestMesh(new THREE.TorusGeometry(0.085, 0.034, 10, 28), a.color, 0, 0.035, 0).matrix.compose(V(0, 0.035, 0), new THREE.Quaternion().setFromEuler(new THREE.Euler(Math.PI / 2, 0, 0)), V(1, 1.15, 1));
      chestMesh(new THREE.CapsuleGeometry(0.03, 0.14, 4, 10), a.color, 0.06, -0.1, fz(-0.1) + 0.012); }
    if (a.type === 'tie') { chestMesh(new THREE.CylinderGeometry(0.018, 0.03, 0.3, 4), a.color, 0, -0.16, fz(-0.16) + 0.004, 1, 1, 0.35); chestMesh(new THREE.SphereGeometry(0.022, 10, 8), a.color, 0, 0.01, fz(0.01) + 0.004); }
    if (a.type === 'badge') chestMesh(new THREE.CylinderGeometry(0.02, 0.02, 0.006, 16), a.color, -0.08, -0.08, 0).matrix.compose(V(-0.08, -0.08, fz(-0.08)), new THREE.Quaternion().setFromEuler(new THREE.Euler(Math.PI / 2, 0, 0)), V(1, 1, 1));
    if (a.type === 'bowtie') for (const sx of [-1, 1]) chestMesh(new THREE.SphereGeometry(0.026, 10, 8), a.color, sx * 0.03, 0.0, fz(0.0) + 0.006, 1.2, 0.8, 0.7);
    if (a.type === 'suspenders') for (const sx of [-1, 1]) chestMesh(new THREE.BoxGeometry(0.018, 0.44, 0.006), a.color, sx * 0.085, -0.2, fz(-0.2) - 0.004);
    if (a.type === 'apron') chestMesh(new THREE.BoxGeometry(0.2, 0.5, 0.01), a.color, 0, -0.3, fz(-0.3) + 0.002);
    if (a.type === 'strap') { const m = chestMesh(new THREE.BoxGeometry(0.03, 0.4, 0.008), a.color, 0, -0.1, 0); m.matrix.compose(V(0, -0.1, fz(-0.1) + 0.004), new THREE.Quaternion().setFromEuler(new THREE.Euler(0, 0, 0.7)), V(1, 1, 1)); }
  }
  // ---------- armour (v2, video_008): lamellar shell over the garment, cape, pauldrons, sash
  const LAM = design.lamellar; let armour = null, lamMat = null;
  if (LAM) { lamMat = mat([1, 1, 1], LAM.rough ?? 0.45, { tag: 'lam_' + (design.id || '') + JSON.stringify(LAM), metal: LAM.metal ?? 0.15, mat: { map: lamellarTex(LAM) } });
    const lo = LAM.lo ?? 0.0, hi = LAM.hi ?? 0.93, pr = []; const nA = 12;
    for (let i = 0; i <= nA; i++) { const yf = lo + (hi - lo) * i / nA; const r = (GD.bot + (GD.top - GD.bot) * yf) * s * (1 + 0.05 * Math.sin(Math.PI * yf)) * (LAM.inflate ?? 1.045) + 0.004 * s; pr.push(new THREE.Vector2(r, yf * torsoLen)); }
    armour = mesh(new THREE.LatheGeometry(pr, 36), [1, 1, 1], null, { material: lamMat }); armour.receiveShadow = false; }
  let cape = null, capeG = null;
  if (design.cape) { capeG = group(); const cc = design.cape.color || [0.6, 0.1, 0.08]; const L = (design.cape.length ?? 1.05) * s; const w = (design.cape.width ?? 0.42) * s;
    const g = new THREE.CylinderGeometry(w * 0.5, w * 0.62, L, 16, 6, true, Math.PI * 0.5 + 0.55, Math.PI - 1.1); g.translate(0, -L / 2, 0);
    cape = mesh(g, cc, capeG, { rough: 0.85, mat: { side: THREE.DoubleSide } }); cape.userData.L = L; cape.userData.z = (GD.top * prof + 0.02) * s; }
  const pauld = design.pauldrons ? ['L', 'R'].map(() => { const m = mesh(new THREE.SphereGeometry(0.085 * s, 18, 10, 0, Math.PI * 2, 0, Math.PI * 0.5), [1, 1, 1], null, { material: lamMat || mat(design.pauldrons.color || [0.3, 0.25, 0.2], 0.5) }); return m; }) : null;
  if (design.sash) { chestMesh(new THREE.TorusGeometry(1, 0.07, 8, 32), design.sash, 0, -0.34, 0, (GD.top + (GD.bot - GD.top) * 0.35) * 1.06, (GD.top + (GD.bot - GD.top) * 0.35) * prof * 1.06, 0.5).matrix.compose(V(0, -0.34, 0), new THREE.Quaternion().setFromEuler(new THREE.Euler(Math.PI / 2, 0, 0)), V((GD.top + (GD.bot - GD.top) * 0.35) * 1.08, (GD.top + (GD.bot - GD.top) * 0.35) * prof * 1.12, 0.45));
    const k = chestMesh(new THREE.BoxGeometry(0.05, 0.2, 0.012), design.sash, 0.05, -0.45, fz(-0.45) + 0.03); }
  // ---------- arms / hands
  const sleevesT = GD.sleeveless && !design.sleeveColor ? 'none' : (design.sleeves || 'long'); const slc = design.sleeveColor || GD.color, bare = design.armColor || P.limb;
  const arms = {}; const hcol = design.gloves || P.skin;
  for (const sd of ['L', 'R']) {
    const uc = sleevesT === 'none' ? bare : slc, fc = sleevesT === 'long' ? slc : bare;
    const hg = group(); const palm = sphere(D.hand * 1.05, hcol, hg); place(palm, 0, 0, 0, 1, 0.8, 1.1);
    const thumb = capsule(0.011 * s, 0.025 * s, hcol, hg); const fingers = [-1, 0, 1].map(() => capsule(0.008 * s, 0.03 * s, hcol, hg)); const idx = capsule(0.01 * s, 0.05 * s, hcol, hg);
    arms[sd] = { up: capsule((sleevesT === 'none' ? 0.022 : 0.03) * LS * s, 0.2, uc, null), fo: capsule((sleevesT === 'long' ? 0.027 : 0.02) * LS * s, 0.2, fc, null), sh: sphere((sleevesT === 'none' ? 0.026 : 0.034) * LS * s, uc, null), hg, palm, thumb, fingers, idx };
  }
  // ---------- head (head-local group, units R/0.17)
  const R = D.headR; const HS = R / 0.17; const HG = group(); const HC = new THREE.Group(); HC.matrixAutoUpdate = false; HG.add(HC);
  const hm = (geo, c, x, y, z, sx = 1, sy = 1, sz = 1, o = {}) => place(mesh(geo, c, HC, o), x, y, z, sx, sy, sz);
  const head = hm(new THREE.SphereGeometry(0.17, 36, 28), P.skin, 0, 0, 0, 1, 1.05, 1);
  for (const sx of [-1, 1]) hm(new THREE.SphereGeometry(0.04, 12, 10), P.skin, sx * 0.168, -0.005, -0.01, 0.5, 1, 0.8);
  const surf = (x, y, off = 0.0) => V(x, y, Math.sqrt(Math.max(0.17 ** 2 - x * x - (y / 1.05) ** 2, 0)) + off);
  const eyes = [-1, 1].map(sx => { const g = new THREE.Group(); g.matrixAutoUpdate = false; HC.add(g); const c = surf(sx * 0.06, 0.012, -0.01);
    const ball = mesh(new THREE.SphereGeometry(0.028, 16, 12), [0.97, 0.97, 0.96], g, { shadow: false, rough: 0.3 }); const iris = mesh(new THREE.SphereGeometry(0.0165, 14, 10), design.eyes?.iris || P.ink, g, { shadow: false, rough: 0.25 }); iris.matrix.setPosition(0, 0, 0.0185);
    ball.matrix.identity(); g.userData = { c, sx }; return g; });
  const browM = [-1, 1].map(sx => capsule(0.0075, 0.05, design.hair?.color || P.ink, HC, { shadow: false }));
  const mouthA = capsule(0.0055, 0.04, [0.32, 0.12, 0.12], HC, { shadow: false }), mouthB = capsule(0.0055, 0.04, [0.32, 0.12, 0.12], HC, { shadow: false });
  const mouthO = mesh(new THREE.SphereGeometry(1, 14, 10), [0.28, 0.06, 0.06], HC, { shadow: false, rough: 0.4 });
  if (design.nose !== false) hm(new THREE.SphereGeometry(0.02, 12, 10), P.skin, 0, -0.025, 0.172, 1, 1.15, 1.2);
  const hair = design.hair || { style: 'short', color: [0.15, 0.1, 0.07] }; const hcolr = hair.color || [0.15, 0.1, 0.07];
  const capGeo = (r, k) => new THREE.SphereGeometry(r, 32, 20, 0, Math.PI * 2, 0, Math.acos(Math.max(-1, Math.min(1, k))));
  const capAt = (r, u, f, k, c, o = {}) => { const m = mesh(capGeo(r, k), c, HC, { shadow: true, ...o }); const q = new THREE.Quaternion().setFromUnitVectors(Y, V(0, u, f).normalize()); m.matrix.compose(V(0, 0, 0), q, V(1, 1, 1)); return m; };
  const HD = HAIR[hair.style]; if (HD) capAt(0.186, HD[0], HD[1], HD[2], hcolr, { rough: 0.75 });
  if (hair.style === 'long') hm(new THREE.SphereGeometry(0.17, 20, 16), hcolr, 0, -0.12, -0.1, 0.95, 1.25, 0.55, { rough: 0.75 });
  if (hair.style === 'topknot' && design.headwear?.type !== 'warhelm') { hm(new THREE.SphereGeometry(0.058, 16, 12), hcolr, 0, 0.205, -0.02, 1, 0.9, 1, { rough: 0.7 }); hm(new THREE.TorusGeometry(0.04, 0.012, 8, 18), hair.tie || [0.55, 0.1, 0.08], 0, 0.17, -0.015, 1, 1, 1, { rough: 0.6 }).matrix.compose(V(0, 0.172, -0.016), new THREE.Quaternion().setFromEuler(new THREE.Euler(Math.PI / 2, 0, 0)), V(1, 1, 1)); }
  if (hair.style === 'bun') hm(new THREE.SphereGeometry(0.065, 14, 12), hcolr, 0, 0.15, -0.12, 1, 1, 1, { rough: 0.75 });
  if (hair.style === 'ponytail') { const m = capsule(0.035, 0.2, hcolr, HC, { rough: 0.75 }); between(m, V(0, 0.04, -0.17), V(0, -0.2, -0.23)); }
  if (hair.style === 'curly') for (let i = 0; i < 12; i++) { const a = i / 12 * Math.PI * 2; hm(new THREE.SphereGeometry(0.05, 10, 8), hcolr, Math.cos(a) * 0.13, 0.08 + 0.03 * (i % 2), Math.sin(a) * 0.13 - 0.02, 1, 1, 1, { rough: 0.8 }); }
  if (hair.style === 'victory') for (const sx of [-1, 1]) hm(new THREE.SphereGeometry(0.046, 14, 12), hcolr, sx * 0.065, 0.152, 0.085, 1, 1, 1, { rough: 0.75 });
  if (design.facial_hair === 'beard') capAt(0.182, -0.75, 0.66, 0.42, hcolr, { rough: 0.8 });
  if (design.facial_hair === 'mustache' || design.facial_hair === 'beard') { const m = capsule(0.014, 0.06, hcolr, HC, { rough: 0.8 }); m.userData.L0 = 0.06 + 0.028; place(m, 0, -0.045, 0.165, 1, 1, 1, new THREE.Quaternion().setFromEuler(new THREE.Euler(0, 0, Math.PI / 2))); }
  if (design.accessories?.some(a => a.type === 'glasses')) { const gc = design.accessories.find(a => a.type === 'glasses').color || P.ink; for (const sx of [-1, 1]) hm(new THREE.TorusGeometry(0.036, 0.004, 8, 24), gc, sx * 0.06, 0.012, 0.162, 1, 1, 1, { rough: 0.3 }); hm(new THREE.BoxGeometry(0.03, 0.005, 0.005), gc, 0, 0.02, 0.17); }
  const hw = design.headwear; if (hw && hw.type !== 'none') {
    const c = hw.color || [0.22, 0.2, 0.2], cs = hw.shade || sh(c, 0.6), k = 1;
    const disc = (rx, rz, y, z, col, th = 0.012) => hm(new THREE.CylinderGeometry(1, 1, th, 32), col, 0, y, z, rx, 1, rz);
    if (hw.type === 'fedora') { disc(0.27, 0.27, 0.1, 0, c, 0.012); hm(new THREE.CylinderGeometry(0.125, 0.155, 0.145, 28), c, 0, 0.1825, 0); hm(new THREE.CylinderGeometry(0.1565, 0.1575, 0.034, 28), hw.band || [0.06, 0.05, 0.05], 0, 0.13, 0, 1, 1, 1); hm(new THREE.SphereGeometry(0.125, 20, 10, 0, 6.283, 0, 1.5), c, 0, 0.255, 0, 1, 0.5, 1); }
    else if (hw.type === 'hardhat') { disc(0.215, 0.235, 0.055, 0.025, cs, 0.014); capAt(0.182, 1, 0, 0.12, c, { rough: 0.35 }); }
    else if (hw.type === 'helmet') { if (hw.brim !== false) disc(0.23, 0.245, 0.04, -0.012, cs, 0.014); capAt(0.187, 0.9, -0.25, -0.1, c, { rough: 0.35 }); const m = capsule(0.016, 0.2, cs, HC, { rough: 0.35 }); between(m, V(0, 0.153, 0.129), V(0, 0.2, 0)); const m2 = capsule(0.016, 0.2, cs, HC, { rough: 0.35 }); between(m2, V(0, 0.2, 0), V(0, 0.164, -0.115));
      if (hw.badge) hm(new THREE.SphereGeometry(0.04, 14, 10), hw.badge, 0, 0.125, 0.18, 1, 1.1, 0.25); }
    else if (hw.type === 'cap') { hm(new THREE.CylinderGeometry(1, 1, 0.01, 24), cs, 0, 0.075, 0.16, 0.12, 1, 0.12 * 1.3); capAt(0.177, 0.92, -0.4, 0.3, c, { rough: 0.7 }); }
    else if (hw.type === 'beanie') { capAt(0.18, 1, 0, 0.12, cs, { rough: 0.9 }); capAt(0.18, 1, 0, 0.34, c, { rough: 0.9 }); }
    else if (hw.type === 'warhelm') {   // ancient lamellar war helmet: dome, rim, neck/cheek guards, plume (video_008)
      const ax = V(0, 0.88, -0.47).normalize(); capAt(0.193, ax.y, ax.z, 0.2, c, { rough: 0.38, metal: 0.35 }); hm(new THREE.TorusGeometry(0.189, 0.012, 8, 40), cs, 0, 0, 0, 1, 1, 1, { rough: 0.4, metal: 0.4 }).matrix.compose(ax.clone().multiplyScalar(0.2 * 0.193), new THREE.Quaternion().setFromUnitVectors(V(0, 0, 1), ax), V(1, 1, 1));
      const ng = mesh(new THREE.CylinderGeometry(0.195, 0.215, 0.13, 24, 1, true, Math.PI * 0.55, Math.PI * 0.9), c, HC, { rough: 0.45, metal: 0.3, mat: { side: THREE.DoubleSide } }); place(ng, 0, 0.0, -0.01);
      for (const sx of [-1, 1]) hm(new THREE.BoxGeometry(0.016, 0.1, 0.07), c, sx * 0.176, -0.02, -0.035, 1, 1, 1, { rough: 0.45, metal: 0.3 });
      const sp = capsule(0.009, 0.08, cs, HC, { rough: 0.35, metal: 0.5 }); between(sp, V(0, 0.17, -0.06), V(0, 0.26, -0.07));
      if (hw.plume) { const pl = capsule(0.032, 0.12, hw.plume, HC, { rough: 0.9 }); between(pl, V(0, 0.26, -0.08), V(0, 0.29, -0.21)); hm(new THREE.SphereGeometry(0.045, 12, 10), hw.plume, 0, 0.245, -0.075, 1, 0.8, 1, { rough: 0.9 }); } }
    else if (hw.type === 'headband') { hm(new THREE.TorusGeometry(0.176, 0.018, 8, 36), c, 0, 0.07, -0.005, 1, 1, 1, { rough: 0.85 }).matrix.compose(V(0, 0.075, -0.008), new THREE.Quaternion().setFromEuler(new THREE.Euler(Math.PI / 2 - 0.18, 0, 0)), V(1, 1.05, 1));
      for (const sx of [-1, 1]) { const m = capsule(0.012, 0.11, c, HC, { rough: 0.85 }); between(m, V(sx * 0.02, 0.05, -0.18), V(sx * 0.05, -0.08, -0.21)); } }
    else if (hw.type === 'guan') { hm(new THREE.BoxGeometry(0.1, 0.09, 0.13), c, 0, 0.215, -0.02, 1, 1, 1, { rough: 0.5 }); for (const sx of [-1, 1]) { const m = capsule(0.006, 0.18, cs, HC, { rough: 0.6 }); between(m, V(sx * 0.05, 0.2, -0.0), V(sx * 0.13, -0.06, 0.07)); } }
    else if (hw.type === 'turban' || hw.type === 'wrap') capAt(0.194, 0.95, -0.3, 0.05, c, { rough: 0.85 });
  }
  const upCol = sh(P.skin, 0.9);
  // ---------- held props (3D versions of the 2D hand props)
  const heldG = rig.held.map(h => { const g = group(); g.visible = false; const B = PROP3D[h.type]; const o = B ? B(g, h, D, { mesh, mat, capsule, between, V }) : null; return { h, g, o }; });
  // ---------- per-frame
  const NZ = new THREE.Vector3();
  const flat = (a, b) => b.clone().sub(a);
  function update(f, camera, keyLightPos) {
    const tU = performance.now(); const pPrev = cape ? rig.pose(Math.max(0, f - 1)).J.pelvis.clone() : null; const Pz = rig.pose(f); const J = Pz.J; const H = Pz.frames.head, C = Pz.frames.chest;
    const down = J.pelvis.clone().sub(J.chest).normalize(); const hem = J.pelvis.clone().addScaledVector(down, hemLen); const top = J.chest.clone().addScaledVector(C.u, 0.04 * s);
    for (const sd of ['L', 'R']) {
      const g = legs[sd]; between(g.th, J['hip' + sd], J['knee' + sd]); between(g.sh, J['knee' + sd], J['ankle' + sd]);
      if (g.boot) between(g.boot, J['ankle' + sd].clone().lerp(J['knee' + sd], 0.25), J['ankle' + sd]);
      between(feet[sd], J['heel' + sd], J['toe' + sd]);
      const a = arms[sd]; between(a.up, J['shoulder' + sd], J['elbow' + sd]); between(a.fo, J['elbow' + sd], J['wrist' + sd]); place(a.sh, ...J['shoulder' + sd].toArray());
      const hd = J['hand' + sd]; const dir = hd.clone().sub(J['wrist' + sd]).normalize(); const side = dir.clone().cross(C.u).normalize().multiplyScalar(sd === 'L' ? -1 : 1); const u2 = side.clone().cross(dir).normalize();
      a.hg.matrix.makeBasis(side, u2, dir).setPosition(hd); const pose = Pz.hand[sd].pose;
      const rr = pose === 'fist' ? 0.04 / D.hand * s : 1; a.palm.matrix.compose(V(0, 0, 0), new THREE.Quaternion(), V(rr, 0.8 * rr, 1.1 * rr));
      const loc = (m, p, d2, vis = true) => { m.visible = vis; if (vis) between(m, p, d2); };
      loc(a.thumb, V(0.026 * s, 0, 0.012 * s), V(0.04 * s, 0, 0.04 * s), pose !== 'fist'); a.thumb.matrix.premultiply(a.hg.matrix);
      loc(a.idx, V(0, 0, 0.03 * s), V(0, 0, 0.085 * s), pose === 'point'); a.idx.matrix.premultiply(a.hg.matrix);
      a.fingers.forEach((m, i) => { const k = i - 1; loc(m, V(k * 0.012 * s, 0, 0.03 * s), V(k * 0.022 * s, 0, 0.07 * s), pose === 'open'); m.matrix.premultiply(a.hg.matrix); });
    }
    pelvisM.matrix.compose(J.pelvis.clone().addScaledVector(down, hemLen * 0.15), new THREE.Quaternion(), V(0.115 * s * 1.1, 0.1 * s, 0.1 * s));
    // torso lathe: base at hem, y toward the chest top; width along chest right, depth along chest forward
    { const yv = top.clone().sub(hem).normalize(); const xv = C.r.clone().sub(yv.clone().multiplyScalar(C.r.dot(yv))).normalize(); const zv = xv.clone().cross(yv).multiplyScalar(-1).normalize();
      const Lh = top.distanceTo(hem); const sc = Lh / torsoLen; torso.matrix.makeBasis(xv, yv.clone().multiplyScalar(sc), zv.clone().multiplyScalar(prof)).setPosition(hem);
      if (beltM) { const bp = J.pelvis.clone().addScaledVector(C.u, 0.04 * s); const w = THREE.MathUtils.lerp(GD.top, GD.bot, Math.max(0, (D.spine - 0.0 * s) / (D.spine + hemLen))) * s * 1.02;
        beltM.matrix.makeBasis(xv.clone().multiplyScalar(w), yv, zv.clone().multiplyScalar(w * prof)).setPosition(bp); }
      if (armour) armour.matrix.copy(torso.matrix);
      for (const m of stripes) { const a = J.chest.clone().addScaledVector(C.u, m.userData.y * s); const fr = (0.04 * s - m.userData.y * s) / (D.spine + hemLen); const w = THREE.MathUtils.lerp(GD.top, GD.bot, Math.max(0, fr)) * s * 1.03;
        m.matrix.makeBasis(xv.clone().multiplyScalar(w), yv, zv.clone().multiplyScalar(w * prof)).setPosition(a); } }
    basis(CG, J.chest, C.r, C.u, C.f); CS.matrix.makeScale(s, s, s);
    if (cape) { const v = J.pelvis.distanceTo(pPrev) * (ctx.fps || 30); const ang = (design.cape.angle ?? 0.1) + Math.min(0.28, 0.06 * v) + 0.03 * Math.sin(Pz.t * 2.3);
      const o = J.chest.clone().addScaledVector(C.u, 0.03 * s).addScaledVector(C.f, 0.02 * s); const qx = new THREE.Quaternion().setFromAxisAngle(V(1, 0, 0), ang);
      capeG.matrix.makeBasis(C.r, C.u, C.f).setPosition(o); cape.matrix.compose(V(0, 0, 0), qx, V(1, 1, 1)); }
    if (pauld) ['L', 'R'].forEach((sd, i) => { const up = J['shoulder' + sd].clone().sub(J['elbow' + sd]).normalize(); const sideV = C.r.clone().multiplyScalar(sd === 'L' ? -1 : 1);
      const u = up.clone().lerp(C.u, 0.45).normalize(); const f2 = sideV.clone().cross(u).normalize(); const r2 = u.clone().cross(f2).normalize();
      pauld[i].matrix.makeBasis(r2, u, f2).scale(V(1.05, 0.75, 1.15)).setPosition(J['shoulder' + sd].clone().addScaledVector(sideV, 0.012 * s).addScaledVector(C.u, -0.01 * s)); });
    place(neck, ...J.chest.clone().lerp(J.head, 0.55).toArray()); between(neck, J.chest.clone().addScaledVector(C.u, 0.0), J.head.clone().addScaledVector(H.u, -R * 0.75));
    basis(HG, J.head, H.r, H.u, H.f); HC.matrix.makeScale(HS, HS, HS);
    // face
    const F = Pz.face; const blink = F.blink;
    for (const e of eyes) { const sx = e.userData.sx; e.matrix.compose(e.userData.c, new THREE.Quaternion(), V((F.eye > 1.1 ? 1.15 : 1) * 1.0, Math.max(0.08, F.eye * blink), 1));
      const raise = 0.012 * F.brow + (F.asym && sx > 0 ? 0.012 : 0); const ang = 0.015 * F.browAng * Math.sign(sx);
      const inner = surf(sx * 0.024, 0.078 + raise + ang * 1.5, 0.004), outer = surf(sx * 0.096, 0.078 + raise, 0.002); between(browM[sx > 0 ? 1 : 0], inner, outer); }
    const mm = surf(0, -0.072 - 0.022 * F.mouth, 0.004), m0 = surf(-0.035, -0.072, 0.004), m1 = surf(0.035, -0.072, 0.004);
    if (F.open > 0.12) { mouthA.visible = mouthB.visible = false; mouthO.visible = true; place(mouthO, 0, -0.08, surf(0, -0.08).z - 0.008, 0.022 * (1 + 0.3 * Math.max(F.mouth, 0)), 0.022 * F.open, 0.01); }
    else { mouthO.visible = false; mouthA.visible = mouthB.visible = true; between(mouthA, m0, mm); between(mouthB, mm, m1); }
    // held props
    for (const hp of heldG) { const on = Pz.t >= hp.h.t0 && Pz.t <= hp.h.t1; hp.g.visible = on && !!hp.o; if (on && hp.o) hp.o(hp.g, Pz, hp.h, D); }
    // flash tint -> emissive boost
    const tk = ctx.canvasStub.tint.r - 1; for (const [m, c0] of base) { m.emissive.copy(c0).multiplyScalar(AMB + Math.max(0, tk) * 0.6); }
    root.updateMatrixWorld(true);
    const sph = [];
    for (const sd of ['L', 'R']) { sph.push([...J['sole' + sd].toArray(), 0.07 * s]); sph.push([...J['knee' + sd].clone().lerp(J['ankle' + sd], 0.5).toArray(), 0.05 * s]); }
    sph.push([...hem.clone().lerp(J.pelvis, 0.3).toArray(), GD.bot * 0.8 * s]); sph.push([...J.chest.clone().lerp(J.pelvis, 0.5).toArray(), 0.12 * s]);
    return { spheres: sph, stats: { prims: root.children.length, overflow: 0, ms: performance.now() - tU }, pose: Pz };
  }
  const canvasStub = { exposure: 1, tint: new THREE.Color(1, 1, 1) }; ctx.canvasStub = canvasStub;
  return { is3d: true, mesh: root, depthMesh: new THREE.Object3D(), canvas: canvasStub, rig, update, initMs: performance.now() - t0, fixStats: rig.fixStats };
}

// ---------------------------------------------------------------- 3D hand props: each builder returns update(group, P, h, D)
const hf = (P, h) => { const J = P.J, sd = h.hand; const hd = J['hand' + sd]; const d = hd.clone().sub(J['wrist' + sd]).normalize(); const u = Math.abs(d.dot(P.frames.chest.u)) > 0.9 ? P.frames.chest.f.clone().multiplyScalar(-Math.sign(d.dot(P.frames.chest.u))) : P.frames.chest.u.clone();
  const r = d.clone().cross(u).normalize(); const u2 = r.clone().cross(d).normalize(); return { o: hd, d, u: u2, r }; };   // degenerate when the hand points along the chest axis (hanging arm): use chest forward
// long-pole direction: h.tilt (deg from world vertical toward the body's forward, + h.side deg to the right) -> world-referenced (spears, torches, banners); else hand-relative h.angle
const tiltAt = (h, t) => { const K = h.tilt_keys; if (!K) return h.tilt; if (t <= K[0][0]) return K[0][1]; for (let i = 1; i < K.length; i++) if (t <= K[i][0]) { const u = (t - K[i - 1][0]) / (K[i][0] - K[i - 1][0]); return K[i - 1][1] + (K[i][1] - K[i - 1][1]) * u * u * (3 - 2 * u); } return K[K.length - 1][1]; };
const poleDir = (P, h, F, defAngle) => { if (h.tilt == null && !h.tilt_keys) { const a = THREE.MathUtils.degToRad(h.angle ?? defAngle); return F.d.clone().multiplyScalar(Math.cos(a)).addScaledVector(F.u, Math.sin(a)).normalize(); }
  const fw = P.frames.body.f.clone().setY(0).normalize(), rt = P.frames.body.r.clone().setY(0).normalize(); const t = THREE.MathUtils.degToRad(tiltAt(h, P.t)), sd = THREE.MathUtils.degToRad(h.side ?? 0);
  return new THREE.Vector3(0, Math.cos(t), 0).addScaledVector(fw, Math.sin(t) * Math.cos(sd)).addScaledVector(rt, Math.sin(t) * Math.sin(sd)).normalize(); };
const toHand = (g, P, h) => { const F = hf(P, h); g.matrix.makeBasis(F.r, F.u, F.d).setPosition(F.o); };
const toChest = (g, P, h, at) => { const C = P.frames.chest; g.matrix.makeBasis(C.r, C.u, C.f).setPosition(at); };
const LAMTEX = new Map();
function lamellarTex(L) {   // plate rows with lacing (lamellar armour), tiled around the shell
  const key = JSON.stringify(L); if (LAMTEX.has(key)) return LAMTEX.get(key);
  const n = 256, c = document.createElement('canvas'); c.width = c.height = n; const g = c.getContext('2d'); const col = a => `rgb(${a.map(v => Math.round(255 * v)).join(',')})`;
  const pc = L.color || [0.22, 0.2, 0.18], lace = L.lace || [0.6, 0.12, 0.08], edge = L.edge || pc.map(v => Math.min(1, v * 1.5 + 0.06));
  g.fillStyle = col(pc.map(v => v * 0.45)); g.fillRect(0, 0, n, n); const rows = 4, cols = 4, rh = n / rows, cw = n / cols;
  for (let r = 0; r < rows; r++) for (let k = 0; k < cols; k++) { const x = k * cw + (r % 2) * cw / 2, y = r * rh;
    for (const xx of [x, x - n]) { g.fillStyle = col(pc); g.beginPath(); g.roundRect(xx + 3, y + 4, cw - 6, rh - 8, [10, 10, 3, 3]); g.fill();
      g.fillStyle = col(edge); g.fillRect(xx + 6, y + 6, cw - 12, 5); g.fillStyle = col(pc.map(v => v * 0.7)); g.fillRect(xx + 5, y + rh - 14, cw - 10, 6);
      g.fillStyle = col([0.75, 0.62, 0.35]); for (const dx of [0.3, 0.7]) { g.beginPath(); g.arc(xx + cw * dx, y + rh * 0.35, 3, 0, 6.3); g.fill(); } } }
  g.fillStyle = col(lace); for (let r = 0; r < rows; r++) { g.fillRect(0, r * rh, n, 5); g.fillRect(0, r * rh + rh - 4, n, 3); }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(L.around ?? 7, L.rows ?? 2.4); t.anisotropy = 4; LAMTEX.set(key, t); return t;
}
const PROP3D = {
  magnifier(g, h, D, K) { const s = D.s; const hd = K.capsule(0.014 * s, 0.15 * s, h.color || [0.18, 0.09, 0.05], g); K.between(hd, K.V(0, 0, -0.02 * s), K.V(0, 0.15 * s, 0.02 * s));
    const rim = K.mesh(new THREE.TorusGeometry(0.07 * s, 0.009 * s, 10, 32), h.rim || [0.75, 0.52, 0.22], g, { metal: 0.5, rough: 0.35 }); rim.matrix.setPosition(0, 0.24 * s, 0.03 * s);
    const gl = K.mesh(new THREE.CircleGeometry(0.066 * s, 28), [0.8, 0.92, 1], g, { material: new THREE.MeshBasicMaterial({ color: 0xcfe8ff, transparent: true, opacity: 0.22, side: THREE.DoubleSide, depthWrite: false }) }); gl.matrix.setPosition(0, 0.24 * s, 0.03 * s);
    return (g, P, h) => toHand(g, P, h); },
  rod(g, h, D, K) { const L = (h.length ?? 0.6) * D.s; const m = K.capsule((h.radius ?? 0.012) * D.s, L, h.color || [0.3, 0.2, 0.1], g);
    return (g, P, h) => { const F = hf(P, h); const a = THREE.MathUtils.degToRad(h.angle ?? 60); const dir = F.d.clone().multiplyScalar(Math.cos(a)).addScaledVector(F.u, Math.sin(a)); const b = F.o.clone().addScaledVector(dir, -(h.back ?? 0.1) * L);
      g.matrix.identity(); K.between(m, b, F.o.clone().addScaledVector(dir, L)); }; },
  paper(g, h, D, K) { const s = D.s; const m = K.mesh(new THREE.BoxGeometry(0.2 * s, 0.27 * s, 0.004 * s), h.color || [0.95, 0.93, 0.86], g, { rough: 0.9 }); for (let i = 0; i < 4; i++) K.mesh(new THREE.BoxGeometry(0.12 * s, 0.004 * s, 0.002 * s), [0.2, 0.2, 0.22], g, { shadow: false }).matrix.setPosition(0, (0.07 - i * 0.04) * s, 0.003 * s);
    m.matrix.identity(); return (g, P, h) => { const F = hf(P, h); toChest(g, P, h, F.o.clone().addScaledVector(P.frames.chest.u, 0.1 * s).addScaledVector(P.frames.chest.f, 0.02 * s)); }; },
  book(g, h, D, K) { const s = D.s; K.mesh(new THREE.BoxGeometry(0.17 * s, 0.23 * s, 0.035 * s), h.color || [0.45, 0.12, 0.1], g, { rough: 0.7 }); return (g, P, h) => { const F = hf(P, h); toChest(g, P, h, F.o.clone().addScaledVector(P.frames.chest.u, 0.06 * s)); }; },
  cup(g, h, D, K) { const s = D.s; K.mesh(new THREE.CylinderGeometry(0.04 * s, 0.033 * s, 0.095 * s, 24), h.color || [0.9, 0.9, 0.88], g, { rough: 0.35 }); return (g, P, h) => { const F = hf(P, h); toChest(g, P, h, F.o.clone().addScaledVector(P.frames.chest.u, 0.02 * s).addScaledVector(F.d, 0.02 * s)); }; },
  phone(g, h, D, K) { const s = D.s; K.mesh(new THREE.BoxGeometry(0.07 * s, 0.14 * s, 0.01 * s), h.color || [0.08, 0.08, 0.1], g, { rough: 0.25 }); return (g, P, h) => { const F = hf(P, h); toChest(g, P, h, F.o.clone().addScaledVector(P.frames.chest.u, 0.04 * s)); }; },
  press_camera(g, h, D, K) { const s = D.s; K.mesh(new THREE.BoxGeometry(0.15 * s, 0.12 * s, 0.1 * s), h.color || [0.1, 0.1, 0.11], g, { rough: 0.5 });
    const lens = K.mesh(new THREE.CylinderGeometry(0.035 * s, 0.045 * s, 0.07 * s, 20), [0.16, 0.14, 0.12], g, { rough: 0.4 }); lens.matrix.compose(K.V(0, 0, 0.085 * s), new THREE.Quaternion().setFromEuler(new THREE.Euler(Math.PI / 2, 0, 0)), K.V(1, 1, 1));
    const gl = K.mesh(new THREE.CircleGeometry(0.027 * s, 20), [0.55, 0.56, 0.6], g, { rough: 0.1, metal: 0.4 }); gl.matrix.setPosition(0, 0, 0.122 * s);
    const arm = K.capsule(0.006 * s, 0.07 * s, [0.6, 0.6, 0.62], g); K.between(arm, K.V(-0.07 * s, 0, 0), K.V(-0.11 * s, 0.05 * s, 0));
    const refl = K.mesh(new THREE.CylinderGeometry(0.07 * s, 0.02 * s, 0.05 * s, 22, 1, true), [0.78, 0.79, 0.82], g, { metal: 0.6, rough: 0.3 }); refl.matrix.compose(K.V(-0.11 * s, 0.05 * s, 0.03 * s), new THREE.Quaternion().setFromEuler(new THREE.Euler(Math.PI / 2, 0, 0)), K.V(1, 1, 1));
    const bulb = K.mesh(new THREE.SphereGeometry(0.022 * s, 14, 10), [0.92, 0.92, 0.88], g, { shadow: false }); bulb.matrix.setPosition(-0.11 * s, 0.05 * s, 0.035 * s);
    const lit = new THREE.MeshBasicMaterial({ color: 0xffffff });
    return (g, P, h) => { const F = hf(P, h); toChest(g, P, h, F.o.clone().addScaledVector(P.frames.chest.u, 0.03 * s).addScaledVector(P.frames.chest.f, 0.05 * s)); bulb.material = h.flash && P.t >= h.flash[0] && P.t <= h.flash[1] ? lit : bulb.userData.mat0 || (bulb.userData.mat0 = bulb.material); }; },
  pencil(g, h, D, K) { const s = D.s; const m = K.capsule(0.006 * s, 0.1 * s, h.color || [0.85, 0.65, 0.12], g, { rough: 0.5 }); return (g, P, h) => { const F = hf(P, h); const at = (x, y, z) => F.o.clone().addScaledVector(F.r, x).addScaledVector(F.u, y).addScaledVector(F.d, z);
    g.matrix.identity(); K.between(m, at(0, 0.075 * s, -0.05 * s), at(0, -0.01 * s, 0.052 * s)); }; },
  flashlight(g, h, D, K) { const s = D.s; K.mesh(new THREE.CylinderGeometry(0.018 * s, 0.02 * s, 0.16 * s, 18), h.color || [0.25, 0.27, 0.3], g, { metal: 0.5, rough: 0.4 }).matrix.compose(K.V(0, 0, 0.02 * s), new THREE.Quaternion().setFromEuler(new THREE.Euler(Math.PI / 2, 0, 0)), K.V(1, 1, 1));
    const lens = K.mesh(new THREE.CircleGeometry(0.022 * s, 18), [1, 0.96, 0.8], g, { material: new THREE.MeshBasicMaterial({ color: 0xfff4cc }) }); lens.matrix.setPosition(0, 0, 0.1 * s); return (g, P, h) => toHand(g, P, h); },
  tool(g, h, D, K) { const s = D.s; const hd = K.capsule(0.013 * s, 0.27 * s, h.handle || [0.35, 0.22, 0.12], g); K.between(hd, K.V(0, -0.05 * s, 0), K.V(0, 0.22 * s, 0));
    K.mesh(new THREE.BoxGeometry(0.12 * s, 0.045 * s, 0.045 * s), h.color || [0.45, 0.47, 0.5], g, { metal: 0.6, rough: 0.4 }).matrix.setPosition(0, 0.22 * s, 0); return (g, P, h) => toHand(g, P, h); },
  box(g, h, D, K) { const s = D.s; K.mesh(new THREE.BoxGeometry((h.w ?? 0.3) * s, (h.h ?? 0.22) * s, 0.2 * s), h.color || [0.62, 0.45, 0.28], g, { rough: 0.8 }); return (g, P, h) => toChest(g, P, h, P.J.handL.clone().lerp(P.J.handR, 0.5).addScaledVector(P.frames.chest.f, 0.06 * s)); },
  crutch(g, h, D, K) { const c = h.color || [0.62, 0.64, 0.68]; const a = K.capsule(0.012 * D.s, 0.3, c, g, { metal: 0.6, rough: 0.35 }), b = K.capsule(0.011 * D.s, 0.5, c, g, { metal: 0.6, rough: 0.35 });
    const t = K.mesh(new THREE.CylinderGeometry(0.016 * D.s, 0.02 * D.s, 0.05 * D.s, 12), [0.12, 0.12, 0.12], g), cuff = K.mesh(new THREE.TorusGeometry(0.03 * D.s, 0.008 * D.s, 8, 18), [0.15, 0.15, 0.17], g);
    return (g, P, h) => { const sd = h.hand; const hd = P.J['hand' + sd], wr = P.J['wrist' + sd], el = P.J['elbow' + sd]; const fw = P.frames.body.f; const tip = hd.clone().addScaledVector(fw, (h.tip_fwd ?? 0.14) * D.s); tip.y = 0.012;
      const top = el.clone().lerp(wr, 0.35); g.matrix.identity(); K.between(a, top, hd); K.between(b, hd, tip); t.matrix.setPosition(tip.x, tip.y + 0.025 * D.s, tip.z);
      const fd = wr.clone().sub(el).normalize(); const q = new THREE.Quaternion().setFromUnitVectors(K.V(0, 0, 1), fd); cuff.matrix.compose(top, q, K.V(1, 1, 1)); }; },
  spear(g, h, D, K) { const L = (h.length ?? 2.3) * D.s / 1.0; const sh = K.capsule(0.014 * D.s, L, h.color || [0.36, 0.24, 0.13], g, { rough: 0.7 });
    const bl = K.mesh(new THREE.ConeGeometry(0.03 * D.s, 0.26 * D.s, 4), h.blade || [0.62, 0.6, 0.55], g, { metal: 0.85, rough: 0.3 }); const ts = K.mesh(new THREE.SphereGeometry(0.035 * D.s, 10, 8), h.tassel || [0.7, 0.08, 0.06], g, { rough: 0.9 });
    const ji = h.ji ? K.mesh(new THREE.BoxGeometry(0.16 * D.s, 0.03 * D.s, 0.006 * D.s), h.blade || [0.62, 0.6, 0.55], g, { metal: 0.85, rough: 0.3 }) : null;
    return (g, P, h) => { const F = hf(P, h); const dir = poleDir(P, h, F, 75); const b = F.o.clone().addScaledVector(dir, -(h.back ?? 0.35) * L); const tip = b.clone().addScaledVector(dir, L);
      g.matrix.identity(); K.between(sh, b, tip); const q = new THREE.Quaternion().setFromUnitVectors(K.V(0, 1, 0), dir);
      bl.matrix.compose(tip.clone().addScaledVector(dir, 0.12 * D.s), q, K.V(1, 1, 1)); ts.matrix.compose(tip.clone().addScaledVector(dir, -0.04 * D.s), q, K.V(1, 1.4, 1));
      if (ji) ji.matrix.compose(tip.clone().addScaledVector(dir, -0.02 * D.s).addScaledVector(F.r, 0.07 * D.s), q, K.V(1, 1, 1)); }; },
  torch(g, h, D, K) { const L = (h.length ?? 0.65) * D.s; const sh = K.capsule(0.018 * D.s, L, h.color || [0.3, 0.2, 0.11], g, { rough: 0.8 }); const wrap = K.capsule(0.032 * D.s, 0.1 * D.s, [0.15, 0.1, 0.06], g, { rough: 0.9 });
    const fl = [[1.0, 0.55, 0.12, 0.9, 1.0], [1.0, 0.82, 0.4, 0.95, 0.62], [1.0, 0.97, 0.8, 1.0, 0.33]].map(([r, gg, b, o, k]) => { const m = new THREE.Mesh(new THREE.ConeGeometry(0.06 * D.s * k, 0.3 * D.s * k, 12, 1, true), new THREE.MeshBasicMaterial({ color: new THREE.Color(r, gg, b).multiplyScalar(2.2 * (h.glow ?? 1)), transparent: true, opacity: o, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide }));
      m.matrixAutoUpdate = false; m.castShadow = false; m.userData.k = k; g.add(m); return m; });
    return (g, P, h) => { const F = hf(P, h); const dir = poleDir(P, h, F, 70);
      const b = F.o.clone().addScaledVector(dir, -0.15 * L); const tip = b.clone().addScaledVector(dir, L); g.matrix.identity(); K.between(sh, b, tip); K.between(wrap, tip.clone().addScaledVector(dir, -0.06 * D.s), tip.clone().addScaledVector(dir, 0.03 * D.s));
      const t = P.t; fl.forEach((m, i) => { const fk = 1 + 0.18 * Math.sin(t * 23 + i * 2) + 0.1 * Math.sin(t * 37 + i); const hgt = 0.3 * D.s * m.userData.k * fk;
        m.matrix.compose(tip.clone().add(K.V(0.012 * Math.sin(t * 17 + i), hgt * 0.5 + 0.02 * D.s, 0.012 * Math.cos(t * 13 + i))), new THREE.Quaternion(), K.V(1, fk, 1)); }); }; },
  sword(g, h, D, K) { const s = D.s; const bl = K.mesh(new THREE.BoxGeometry(0.045 * s, 0.82 * s, 0.008 * s), h.blade || [0.72, 0.7, 0.66], g, { metal: 0.9, rough: 0.22 }); bl.matrix.setPosition(0, 0, 0.52 * s);
    bl.matrix.compose(K.V(0, 0, 0.5 * s), new THREE.Quaternion().setFromEuler(new THREE.Euler(Math.PI / 2, 0, 0)), K.V(1, 1, 1));
    const gd = K.mesh(new THREE.BoxGeometry(0.13 * s, 0.025 * s, 0.035 * s), h.guard || [0.62, 0.45, 0.16], g, { metal: 0.8, rough: 0.35 }); gd.matrix.setPosition(0, 0, 0.08 * s);
    const hl = K.capsule(0.017 * s, 0.13 * s, [0.2, 0.08, 0.05], g, { rough: 0.7 }); K.between(hl, K.V(0, 0, -0.07 * s), K.V(0, 0, 0.07 * s));
    return (g, P, h) => { const F = hf(P, h); const a = THREE.MathUtils.degToRad(h.angle ?? 0); const dir = F.d.clone().multiplyScalar(Math.cos(a)).addScaledVector(F.u, Math.sin(a)).normalize(); const up2 = dir.clone().cross(F.r).normalize().negate();
      g.matrix.makeBasis(dir.clone().cross(up2).normalize(), up2, dir).setPosition(F.o); }; },
  banner(g, h, D, K) { const L = (h.length ?? 3.2) * D.s; const pole = K.capsule(0.02 * D.s, L, [0.3, 0.2, 0.1], g, { rough: 0.7 }); const fw = (h.w ?? 0.7) * D.s, fh = (h.h ?? 1.0) * D.s;
    const geo = new THREE.PlaneGeometry(fw, fh, 10, 6); const base = geo.attributes.position.array.slice(); const flag = K.mesh(geo, h.flag || [0.65, 0.08, 0.06], g, { rough: 0.9, mat: { side: THREE.DoubleSide } });
    return (g, P, h) => { const F = hf(P, h); const dir = (h.tilt != null || h.tilt_keys) ? poleDir(P, h, F, 0) : K.V(0, 1, 0); const b = F.o.clone().addScaledVector(dir, -0.35 * L); const tip = b.clone().addScaledVector(dir, L); g.matrix.identity(); K.between(pole, b, tip);
      const pa = geo.attributes.position.array; const t = P.t; for (let i = 0; i < pa.length; i += 3) { const u = (base[i] + fw / 2) / fw; pa[i + 2] = Math.sin(u * 5 - t * 6) * 0.06 * D.s * u; } geo.attributes.position.needsUpdate = true; geo.computeVertexNormals();
      const side = P.frames.body.r.clone().multiplyScalar(h.side ?? -1); const q = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(side, dir, side.clone().cross(dir).normalize()));
      flag.matrix.compose(tip.clone().addScaledVector(dir, -fh / 2 - 0.05 * D.s).addScaledVector(side, fw / 2 + 0.02 * D.s), q, K.V(1, 1, 1)); }; },
  sack(g, h, D, K) { const s = D.s; const m = K.mesh(new THREE.SphereGeometry(0.17 * s, 16, 12), h.color || [0.72, 0.62, 0.44], g, { rough: 0.95 }); m.matrix.makeScale(1.15, 0.85, 0.8); const tie = K.mesh(new THREE.CylinderGeometry(0.03 * s, 0.05 * s, 0.07 * s, 10), h.color || [0.72, 0.62, 0.44], g, { rough: 0.95 }); tie.matrix.setPosition(0, 0.16 * s, 0);
    return (g, P, h) => toChest(g, P, h, P.J.handL.clone().lerp(P.J.handR, 0.5).addScaledVector(P.frames.chest.f, 0.1 * s).addScaledVector(P.frames.chest.u, (h.lift ?? 0.08) * s)); },
  bowl(g, h, D, K) { const s = D.s; const m = K.mesh(new THREE.SphereGeometry(0.07 * s, 18, 8, 0, Math.PI * 2, Math.PI / 2, Math.PI / 2), h.color || [0.35, 0.25, 0.17], g, { rough: 0.6, mat: { side: THREE.DoubleSide } }); m.matrix.setPosition(0, 0.05 * s, 0);
    return (g, P, h) => { const F = hf(P, h); g.matrix.identity().setPosition(F.o.clone().add(K.V(0, 0.02 * s, 0))); }; },
  mallet(g, h, D, K) { const s = D.s; const hd = K.capsule(0.017 * s, 0.6 * s, h.handle || [0.36, 0.24, 0.13], g); K.between(hd, K.V(0, 0, -0.12 * s), K.V(0, 0, 0.55 * s));
    const head = K.mesh(new THREE.CylinderGeometry(0.06 * s, 0.06 * s, 0.22 * s, 14), h.color || [0.25, 0.24, 0.23], g, { metal: 0.7, rough: 0.45 }); head.matrix.compose(K.V(0, 0, 0.58 * s), new THREE.Quaternion().setFromEuler(new THREE.Euler(0, 0, Math.PI / 2)), K.V(1, 1, 1));
    return (g, P, h) => toHand(g, P, h); },
  key(g, h, D, K) { const s = D.s; const c = h.color || [0.85, 0.66, 0.3]; const sh = K.capsule(0.006 * s, 0.045 * s, c, g, { metal: 0.7, rough: 0.35 }); K.between(sh, K.V(0, 0, 0.02 * s), K.V(0, 0, 0.065 * s));
    const bow = K.mesh(new THREE.TorusGeometry(0.012 * s, 0.004 * s, 8, 14), c, g, { metal: 0.7, rough: 0.35 }); bow.matrix.setPosition(0, 0, 0.012 * s); return (g, P, h) => toHand(g, P, h); },
};
