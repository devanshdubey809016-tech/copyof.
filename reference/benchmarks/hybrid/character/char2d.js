// 2D illustrated line character for a 3D Three.js scene.
// Rig: the ORIGINAL character's per-frame joint transforms (scene.json char_* matrices) drive a 2D drawing.
// Every body part is drawn in screen space as a signed-distance shape (capsule / polygon / ellipse / ring) with a
// constant-pixel black outline and flat two-tone cel shading, on a camera-facing quad placed at the part's true
// 3D depth (so desk/furniture occlude correctly). Parts are layered painter-style (far -> near groups) with depth
// test against the environment; a second depth-only pass lets later transparent effects (dust, beam) sort correctly.
// Cast shadows come from an invisible proxy built from the original 3D body (layer PROXY, shadow-map only).
import * as THREE from 'three';

const MAXP = 72;   // primitives
export const CHAR_STYLE = {
  outlinePx: 3.2, detailPx: 2.2,
  coat: [0.62, 0.48, 0.32], coatShade: [0.40, 0.29, 0.19], belt: [0.36, 0.25, 0.15],
  skin: [0.96, 0.95, 0.92], skinShade: [0.70, 0.70, 0.74],
  limb: [0.085, 0.085, 0.10], shoe: [0.07, 0.06, 0.06], hat: [0.22, 0.20, 0.20], hatShade: [0.13, 0.12, 0.12], band: [0.06, 0.05, 0.05],
  scarf: [0.62, 0.10, 0.10], scarfShade: [0.42, 0.06, 0.06], ink: [0.0, 0.0, 0.0], brass: [0.75, 0.52, 0.22], wood: [0.18, 0.09, 0.05],
  lens: [0.75, 0.88, 1.0],
};

const vs = `
attribute vec3 aClip; attribute vec4 aA; attribute vec4 aB; attribute vec4 aR; attribute vec3 aFill; attribute vec3 aShade; attribute vec4 aL; attribute vec4 aLine;
varying vec4 vA; varying vec4 vB; varying vec4 vR; varying vec3 vFill; varying vec3 vShade; varying vec4 vL; varying vec4 vLine;
void main(){ vA = aA; vB = aB; vR = aR; vFill = aFill; vShade = aShade; vL = aL; vLine = aLine; gl_Position = vec4(aClip, 1.0); }`;
const fs = `
varying vec4 vA; varying vec4 vB; varying vec4 vR; varying vec3 vFill; varying vec3 vShade; varying vec4 vL; varying vec4 vLine;
uniform float uDepthOnly;
float sdSeg(vec2 p, vec2 a, vec2 b){ vec2 pa = p - a, ba = b - a; float h = clamp(dot(pa, ba) / max(dot(ba, ba), 1e-6), 0.0, 1.0); return length(pa - ba * h); }
float sdQuad(vec2 p, vec2 v0, vec2 v1, vec2 v2, vec2 v3){
  vec2 v[4]; v[0] = v0; v[1] = v1; v[2] = v2; v[3] = v3;
  float d = dot(p - v[0], p - v[0]); float s = 1.0;
  for (int i = 0; i < 4; i++) { int j = (i + 3) - 4 * ((i + 3) / 4); vec2 e = v[j] - v[i]; vec2 w = p - v[i];
    vec2 b = w - e * clamp(dot(w, e) / dot(e, e), 0.0, 1.0); d = min(d, dot(b, b));
    bvec3 c = bvec3(p.y >= v[i].y, p.y < v[j].y, e.x * w.y > e.y * w.x);
    if (all(c) || all(not(c))) s *= -1.0; }
  return s * sqrt(d); }
float sdEll(vec2 p, vec2 c, vec2 u, vec2 v){   // affine ellipse: c + u cos t + v sin t
  mat2 M = mat2(u, v); mat2 Mi = inverse(M); vec2 q = Mi * (p - c); float k = length(q);
  vec2 g = transpose(Mi) * (q / max(k, 1e-5)); return (k - 1.0) / max(length(g), 1e-5); }
void main(){
  vec2 p = gl_FragCoord.xy; float type = vR.z; float d;
  if (type < 0.5) d = sdSeg(p, vA.xy, vA.zw) - vR.x;
  else if (type < 1.5) d = sdQuad(p, vA.xy, vA.zw, vB.xy, vB.zw) - vR.x;
  else if (type < 2.5) d = sdEll(p, vA.xy, vA.zw, vB.xy) - vR.x;
  else d = abs(sdEll(p, vA.xy, vA.zw, vB.xy)) - vR.x;                 // ring
  float alpha = (1.0 - smoothstep(-0.6, 0.6, d)) * vL.w;
  if (alpha <= 0.003) discard;
  if (uDepthOnly > 0.5) { if (alpha < 0.5 || vLine.w < 0.5) discard; gl_FragColor = vec4(0.0); return; }
  // two-tone cel shading: 1 = crescent (circle offset toward the key light), 2 = side band away from the light
  vec3 fill = vFill; float sm = vR.w;
  if (sm > 0.5 && sm < 1.5) { vec2 c = vA.xy; float r = vB.z; if (length(p - (c + vL.xy * r * 0.42)) > r * 1.02) fill = vShade; }
  else if (sm > 1.5) { vec2 c = vB.xy * 0.5 + vA.xy * 0.5; if (dot(p - (vA.xy + vA.zw + vB.xy + vB.zw) * 0.25, vL.xy) < -vL.z) fill = vShade; }
  float ow = vR.y;
  vec3 col = ow > 0.0 ? mix(fill, vLine.rgb, smoothstep(-ow - 0.6, -ow + 0.6, d)) : fill;
  gl_FragColor = vec4(col, alpha);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

export function createChar2D(sd, root, W, H, opts = {}) {
  const t0 = performance.now(); const S = { ...CHAR_STYLE, ...(opts.style || {}) };
  const parts = {}; for (const o of sd.objects) if (o.name.startsWith('char_')) parts[o.name.slice(5)] = o;
  const geo = new THREE.BufferGeometry(); const n = MAXP * 4;
  const A = (k, c) => { const a = new THREE.BufferAttribute(new Float32Array(n * c), c); a.setUsage(THREE.DynamicDrawUsage); geo.setAttribute(k, a); return a; };
  const at = { aClip: A('aClip', 3), aA: A('aA', 4), aB: A('aB', 4), aR: A('aR', 4), aFill: A('aFill', 3), aShade: A('aShade', 3), aL: A('aL', 4), aLine: A('aLine', 4) };
  geo.setAttribute('position', new THREE.BufferAttribute(new Float32Array(n * 3), 3));
  const idx = []; for (let i = 0; i < MAXP; i++) idx.push(4 * i, 4 * i + 1, 4 * i + 2, 4 * i, 4 * i + 2, 4 * i + 3); geo.setIndex(idx);
  geo.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e9);
  const mk = (depthOnly) => new THREE.ShaderMaterial({ vertexShader: vs, fragmentShader: fs, uniforms: { uDepthOnly: { value: depthOnly ? 1 : 0 } },
    transparent: true, depthTest: true, depthWrite: depthOnly, colorWrite: !depthOnly, toneMapped: true, side: THREE.DoubleSide });
  const mesh = new THREE.Mesh(geo, mk(false)); mesh.frustumCulled = false; mesh.matrixAutoUpdate = false;
  const depthMesh = new THREE.Mesh(geo, mk(true)); depthMesh.frustumCulled = false; depthMesh.matrixAutoUpdate = false;

  // invisible shadow proxy = the original 3D body (shadows that match the scene lights and the pose exactly)
  const proxyMat = new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false });
  const proxies = [];
  for (const [nm, o] of Object.entries(parts)) {
    if (['eyeL', 'eyeR', 'brow', 'mouth', 'mg_lens'].includes(nm)) continue;
    const m = new THREE.Mesh(opts.geoms[o.mesh], proxyMat); m.matrixAutoUpdate = false; m.castShadow = true; m.receiveShadow = false;
    m.layers.set(opts.proxyLayer); root.add(m); proxies.push([m, o]);
  }

  const M = {}; const tmp = new THREE.Vector3(), Mw = new THREE.Matrix4();
  const toW = v => v.applyMatrix4(root.matrixWorld);
  const P3 = (nm, x = 0, y = 0, z = 0) => toW(new THREE.Vector3(x, y, z).applyMatrix4(M[nm]));
  const D3 = (nm, x, y, z) => toW(new THREE.Vector3(x, y, z).applyMatrix4(M[nm])).sub(toW(new THREE.Vector3().applyMatrix4(M[nm]))).normalize();
  let cam, pxPerM; const camPos = new THREE.Vector3();
  const proj = v => { const q = v.clone().project(cam); return { x: (q.x * 0.5 + 0.5) * W, y: (q.y * 0.5 + 0.5) * H, z: q.z, w: v }; };
  const scale = v => { const vz = -v.clone().applyMatrix4(cam.matrixWorldInverse).z; return pxPerM / Math.max(vz, 0.05); };
  const viewDepth = v => -v.clone().applyMatrix4(cam.matrixWorldInverse).z;

  // primitive list for the current frame
  let prims = [];
  const prim = (o) => prims.push(o);
  const seg = (a, b, rM, fill, ow, extra = {}) => { const pa = proj(a), pb = proj(b); const r = rM * (scale(a) + scale(b)) * 0.5;
    prim({ type: 0, A: [pa.x, pa.y, pb.x, pb.y], B: [0, 0, 0, 0], r, ow, fill, shade: fill, sm: 0, za: pa.z, zb: pb.z, pa, pb, alpha: 1, line: S.ink, ...extra }); };
  const circ = (c, rM, fill, shade, ow, sm = 1, extra = {}) => { const pc = proj(c); const r = rM * scale(c);
    prim({ type: 2, A: [pc.x, pc.y, r, 0], B: [0, r, r, 0], r: 0, ow, fill, shade, sm, za: pc.z, zb: pc.z, pa: pc, pb: pc, rad: r, alpha: 1, line: S.ink, ...extra }); };
  const ell3 = (c, u, v, fill, ow, type = 2, rr = 0, extra = {}) => { const pc = proj(c), pu = proj(c.clone().add(u)), pv = proj(c.clone().add(v));
    prim({ type, A: [pc.x, pc.y, pu.x - pc.x, pu.y - pc.y], B: [pv.x - pc.x, pv.y - pc.y, 0, 0], r: rr, ow, fill, shade: fill, sm: 0, za: pc.z, zb: pc.z, pa: pc, pb: pc, alpha: 1, line: S.ink, ...extra }); };
  const quad = (pts, fill, shade, ow, round, sm = 0, zc, extra = {}) => {   // pts: 4 screen points (ccw)
    prim({ type: 1, A: [pts[0].x, pts[0].y, pts[1].x, pts[1].y], B: [pts[2].x, pts[2].y, pts[3].x, pts[3].y], r: round, ow, fill, shade, sm, za: zc, zb: zc, poly: pts, alpha: 1, line: S.ink, ...extra }); };
  // cylinder-silhouette band between two axis points (view-independent width like a real cylinder, perspective scaled)
  const band = (a3, b3, wa, wb, fill, shade, ow, round, sm, extra = {}) => {
    const a = proj(a3), b = proj(b3); let dx = b.x - a.x, dy = b.y - a.y; const L = Math.hypot(dx, dy) || 1; const nx = -dy / L, ny = dx / L;
    const sa = wa * scale(a3), sb = wb * scale(b3);
    const pts = [{ x: a.x + nx * sa, y: a.y + ny * sa }, { x: b.x + nx * sb, y: b.y + ny * sb }, { x: b.x - nx * sb, y: b.y - ny * sb }, { x: a.x - nx * sa, y: a.y - ny * sa }];
    // ccw orientation for the SDF sign test is not required (even-odd), but keep consistent
    quad(pts, fill, shade, ow, round, sm, (a.z + b.z) * 0.5, extra);
  };

  // Animation fix: the ORIGINAL keyframes lift the magnifier straight up through the lamp shade (frames 73-76, hand 3 cm from
  // the bulb). A smooth sideways detour (data -x, sin^2 window over frames 62-90, start/end poses and timing unchanged) moves the
  // hand + magnifier clear of the shade; the arm is re-solved with 2-bone IK so bone lengths stay exact.
  const DET = opts.armDetour ?? 0.30, DW0 = 62, DW1 = 90;
  const segMat = (A, B) => { const z = B.clone().sub(A).normalize(); const t = Math.abs(z.z) < 0.9 ? new THREE.Vector3(0, 0, 1) : new THREE.Vector3(1, 0, 0);
    const x = new THREE.Vector3().crossVectors(t, z).normalize(), y = new THREE.Vector3().crossVectors(z, x);
    return new THREE.Matrix4().makeBasis(x, y, z).setPosition(A); };
  const detourVec = f => (f > DW0 && f < DW1 && DET) ? new THREE.Vector3(-DET * Math.sin(Math.PI * (f - DW0) / (DW1 - DW0)) ** 2, 0, 0) : new THREE.Vector3();
  // move a hand (+ held props) by d and re-solve shoulder-elbow-wrist with exact bone lengths (2-bone IK, pole = shifted elbow)
  function moveArm(sfx, props, d) {
    if (d.lengthSq() < 1e-10) return;
    const Tm = new THREE.Matrix4().makeTranslation(d.x, d.y, d.z);
    for (const nm of ['hand' + sfx, ...props]) M[nm].premultiply(Tm);
    const S = new THREE.Vector3().setFromMatrixPosition(M['uarm' + sfx]), E0 = new THREE.Vector3().setFromMatrixPosition(M['farm' + sfx]);
    const W = new THREE.Vector3(0, 0, 0.28).applyMatrix4(M['farm' + sfx]).add(d);
    const a = 0.3, b = 0.28, SW = W.clone().sub(S); const L = Math.min(SW.length(), a + b - 1e-4); const dir = SW.normalize();
    const x = (a * a - b * b + L * L) / (2 * L), h = Math.sqrt(Math.max(a * a - x * x, 0));
    const pole = E0.clone().add(d.clone().multiplyScalar(0.5)).sub(S); const pn = pole.sub(dir.clone().multiplyScalar(pole.dot(dir))).normalize();
    const E = S.clone().addScaledVector(dir, x).addScaledVector(pn, h);
    M['uarm' + sfx] = segMat(S, E); M['farm' + sfx] = segMat(E, S.clone().addScaledVector(dir, L));
  }
  // Contact constraints vs the desk top (the original keyframes push the resting left hand up to 2.4 cm into the desk and drag the
  // hanging magnifier through the desk's back edge): required push per frame, then a max-envelope over +-6 frames (smooth ramp,
  // never less than required). Left hand: pushed up to rest on the surface; magnifier: cheaper of up / back (+y).
  const desk = (() => { const o = sd.objects.find(x => x.name === 'desk_top'); const g = opts.geoms[o.mesh]; g.computeBoundingBox();
    return g.boundingBox.clone().applyMatrix4(new THREE.Matrix4().fromArray(o.matrix)); })();
  const inSlab = (p, r) => p.x > desk.min.x - r && p.x < desk.max.x + r && p.y > desk.min.y - r && p.y < desk.max.y + r && p.z > desk.min.z - r && p.z < desk.max.z + r;
  const inFoot = (p, r) => p.x > desk.min.x - r && p.x < desk.max.x + r && p.y > desk.min.y - r && p.y < desk.max.y + r;
  // smallest single-axis push (up, or back +y) that clears EVERY point of the prop; iterated so a push never creates a new contact
  const need = (pts0, axes) => { const tot = new THREE.Vector3();
    for (let it = 0; it < 4; it++) {
      const pts = pts0.map(([p, r]) => [p.clone().add(tot), r]); if (!pts.some(([p, r]) => inSlab(p, r))) break;
      let best = null;
      for (const ax of axes) { let m = 0;
        for (const [p, r] of pts) {
          if (ax === 'z' && inFoot(p, r) && p.z < desk.max.z + r) m = Math.max(m, desk.max.z + r + 0.004 - p.z);
          if (ax === 'y' && p.x > desk.min.x - r && p.x < desk.max.x + r && p.z > desk.min.z - r && p.z < desk.max.z + r && p.y < desk.max.y + r) m = Math.max(m, desk.max.y + r + 0.004 - p.y); }
        if (m > 0 && (!best || m < best[1])) best = [ax, m]; }
      if (!best) break; tot[best[0]] += best[1];
    }
    return tot; };
  const NF = Object.values(parts)[0].anim.length; const rawMag = [], rawL = [];
  for (let f = 0; f < NF; f++) {
    for (const [nm, o] of Object.entries(parts)) M[nm] = (M[nm] || new THREE.Matrix4()).fromArray(o.anim[f]);
    const d = detourVec(f); const pt = (nm, x, y, z) => new THREE.Vector3(x, y, z).applyMatrix4(M[nm]).add(d);
    const mp = []; for (let i = 0; i < 24; i++) { const a = i / 24 * 2 * Math.PI; mp.push([pt('mg_rim', 0.07 * Math.cos(a), 0.07 * Math.sin(a), 0), 0.009]); }
    for (let i = 0; i < 9; i++) mp.push([pt('mg_handle', 0, 0, -0.08 + 0.02 * i), 0.014]);
    mp.push([pt('handR', 0, 0, 0), 0.046]);
    rawMag.push(need(mp, ['z', 'y'])); rawL.push(need([[new THREE.Vector3().setFromMatrixPosition(M.handL), 0.046]], ['z']));
  }
  const envl = raw => raw.map((_, f) => { const v = new THREE.Vector3();
    for (let g = Math.max(0, f - 6); g <= Math.min(NF - 1, f + 6); g++) { const k = Math.cos(Math.PI * (f - g) / 14) ** 2; v.max(raw[g].clone().multiplyScalar(k)); } return v; });
  const pushMag = envl(rawMag), pushL = envl(rawL);
  const fixStats = { magFrames: rawMag.filter(v => v.lengthSq() > 0).length, handLFrames: rawL.filter(v => v.lengthSq() > 0).length,
    maxMag: Math.max(...pushMag.map(v => v.length())), maxL: Math.max(...pushL.map(v => v.length())) };
  function armDetour(f) {
    moveArm('R', ['mg_handle', 'mg_rim', 'mg_lens'], detourVec(f).add(pushMag[f]));
    moveArm('L', [], pushL[f]);
  }

  function update(f, camera, lightW) {
    const tU = performance.now();
    cam = camera; pxPerM = H / (2 * Math.tan(THREE.MathUtils.degToRad(camera.fov) / 2)); camPos.setFromMatrixPosition(camera.matrixWorld);
    for (const [nm, o] of Object.entries(parts)) { M[nm] = (M[nm] || new THREE.Matrix4()).fromArray(o.anim[f]); }
    armDetour(f);
    for (const [m, o] of proxies) m.matrix.copy(M[o.name.slice(5)]);        // shadow proxy follows the (corrected) 2D pose
    prims = [];
    // key-light direction in screen space (for cel shading): project character -> moon
    const chest = P3('coat', 0, 0, 0.3); const pc = proj(chest), pl = proj(chest.clone().add(lightW.clone().sub(chest).normalize().multiplyScalar(0.3)));
    let lx = pl.x - pc.x, ly = pl.y - pc.y; const ll = Math.hypot(lx, ly) || 1; lx /= ll; ly /= ll;
    const OW = S.outlinePx, DW = S.detailPx;
    const groups = [];
    const group = (name, key, fn) => { const s = prims.length; fn(); groups.push({ name, key, items: prims.splice(s) }); };
    const toCam = p => camPos.clone().sub(p).normalize();

    // --- legs (thigh, shin, shoe); feet planted: sole height from the original shoe, clamped to the floor
    for (const s of ['L', 'R']) {
      const hip = P3('thigh' + s), knee = P3('shin' + s), ankle = P3('shin' + s, 0, 0, 0.38);
      const shoeC = P3('shoe' + s); const fwd = D3('shoe' + s, 0, -1, 0); fwd.y = 0; fwd.normalize();
      const lift = Math.max(0, shoeC.y - 0.036); const sole = new THREE.Vector3(shoeC.x, lift + 0.034, shoeC.z);
      const heel = sole.clone().addScaledVector(fwd, -0.035), toe = sole.clone().addScaledVector(fwd, 0.075);
      group('leg' + s, viewDepth(knee) + 0.12, () => {
        seg(hip, knee, 0.026, S.limb, OW); seg(knee, ankle.clone().setY(Math.max(ankle.y, sole.y + 0.01)), 0.024, S.limb, OW);
        seg(heel, toe, 0.034, S.shoe, OW);
      });
      M['_sole' + s] = sole; M['_toe' + s] = toe;
    }
    // --- body: trench coat (cylinder silhouette, flared), belt, front opening + buttons / back vent, scarf
    const facing = D3('coat', 0, -1, 0); const coatTop = P3('coat', 0, 0, 0.58), hem = P3('coat', 0, 0, -0.32);
    const fdot = facing.dot(toCam(chest));
    group('body', viewDepth(chest), () => {
      band(coatTop, hem, 0.155, 0.27, S.coat, S.coatShade, OW, 5, 2, { lw: 0.3 });
      band(P3('coat', 0, 0, 0.08), P3('coat', 0, 0, 0.0), 0.205, 0.215, S.belt, S.belt, DW, 1, 0);
      const fa = THREE.MathUtils.smoothstep(fdot, 0.05, 0.35), ba = THREE.MathUtils.smoothstep(-fdot, 0.05, 0.35);
      if (fa > 0) {
        seg(P3('coat', 0, -0.16, 0.5), P3('coat', 0, -0.25, -0.3), 0.0, S.ink, 0, { r: DW * 0.5, alpha: fa, line: S.ink });
        for (const sx of [-1, 1]) seg(P3('coat', sx * 0.075, -0.13, 0.57), P3('coat', sx * 0.005, -0.19, 0.36), 0.0, S.ink, 0, { r: DW * 0.5, alpha: fa });   // lapels
        for (const z of [0.38, 0.22, -0.12]) circ(P3('coat', 0.035, -0.19 - z * -0.05, z), 0.013, S.band, S.band, 0, 0, { alpha: fa });
      }
      if (ba > 0) seg(P3('coat', 0, 0.25, -0.31), P3('coat', 0, 0.23, -0.08), 0.0, S.ink, 0, { r: DW * 0.5, alpha: ba });
      seg(P3('coat', -0.1, -0.02, 0.6), P3('coat', 0.1, -0.02, 0.6), 0.042, S.scarf, OW, { shade: S.scarfShade });
      if (fa > 0) seg(P3('coat', 0.06, -0.12, 0.57), P3('coat', 0.075, -0.17, 0.4), 0.03, S.scarf, OW, { alpha: fa });
    });
    // --- arms; the right hand grips the magnifying glass (handle under the fist, lens ring with glass and glint)
    for (const s of ['L', 'R']) {
      const sh = P3('uarm' + s), el = P3('farm' + s), wr = P3('farm' + s, 0, 0, 0.28), hd = P3('hand' + s);
      const key = viewDepth(sh) - 0.06;
      group('arm' + s, key, () => { seg(sh, el, 0.022, S.limb, OW); seg(el, wr, 0.02, S.limb, OW); });
      group('hand' + s, key - 0.002 - (s === 'R' ? Math.max(0, viewDepth(sh) - viewDepth(hd)) : 0), () => {
        if (s === 'R') {
          const h0 = P3('mg_handle', 0, 0, -0.08), h1 = P3('mg_handle', 0, 0, 0.08);
          const rc = P3('mg_rim'), ru = P3('mg_rim', 0.07, 0, 0).sub(rc), rv = P3('mg_rim', 0, 0.07, 0).sub(rc);
          seg(h0, h1, 0.014, S.wood, OW);
          ell3(rc, ru, rv, S.lens, 0, 2, 0, { alpha: 0.28 });                          // glass (translucent)
          ell3(rc, ru.clone().multiplyScalar(0.55), rv.clone().multiplyScalar(0.55), [1, 1, 1], 0, 3, 1.1, { alpha: 0.55, sm: 0 });   // glint arc
          ell3(rc, ru, rv, S.brass, OW, 3, 0.009 * scale(rc) + OW);                     // brass ring with outline
        }
        const thumbDir = D3('hand' + s, s === 'L' ? 1 : -1, -0.6, 0.3);
        circ(hd, 0.046, S.skin, S.skinShade, OW, 1, { lx, ly });
        circ(hd.clone().addScaledVector(thumbDir, 0.032), 0.017, S.skin, S.skinShade, OW, 0);
      });
    }
    // --- head: face features from projected facial anchor points (natural 2D turn), blink, hat (brim ellipse + crown)
    const hc = P3('head'); const faceDir = D3('head', 0, -1, 0); const hdot = faceDir.dot(toCam(hc));
    group('head', viewDepth(hc) - 0.25, () => {
      circ(hc, 0.17, S.skin, S.skinShade, OW, 1);
      const blink = [[64, 67], [101, 104]].some(([a, b]) => f >= a && f <= b) ? 0.15 : 1.0;
      for (const sx of [-0.06, 0.06]) {
        const e = P3('head', sx, -0.155, 0.03); const en = e.clone().sub(hc).normalize(); const vis = THREE.MathUtils.smoothstep(en.dot(toCam(e)), 0.05, 0.3);
        if (vis > 0) { const up = D3('head', 0, 0, 1), rt = D3('head', 1, 0, 0);
          ell3(e, rt.multiplyScalar(0.02), up.multiplyScalar(0.03 * blink), S.ink, 0, 2, 0, { alpha: vis });
          const raised = sx > 0 ? 0.012 + (f > 82 ? 0.012 : 0) : 0; const b0 = P3('head', sx - 0.035, -0.15, 0.085 + (sx > 0 ? 0 : 0.005)), b1 = P3('head', sx + 0.035, -0.15, 0.085 + raised);
          seg(b0, b1, 0.0, S.ink, 0, { r: DW * 0.7, alpha: vis }); }
      }
      const mv = THREE.MathUtils.smoothstep(hdot, 0.1, 0.35);
      if (mv > 0) seg(P3('head', -0.025, -0.163, -0.075), P3('head', 0.04, -0.162, -0.068), 0.0, S.ink, 0, { r: DW * 0.75, alpha: mv });
      const hb = P3('hat'), hu = P3('hat', 0.27, 0, 0).sub(hb), hv = P3('hat', 0, 0.27, 0).sub(hb);
      ell3(hb.clone().add(D3('hat', 0, 0, 1).multiplyScalar(0.008)), hu, hv, S.hat, OW, 2, 0, { shade: S.hatShade });
      band(P3('hat', 0, 0, 0.02), P3('hat', 0, 0, 0.165), 0.155, 0.125, S.hat, S.hatShade, OW, 4, 2);
      band(P3('hat', 0, 0, 0.022), P3('hat', 0, 0, 0.055), 0.153, 0.148, S.band, S.band, DW, 1, 0);
      { const ct = P3('hat', 0, 0, 0.165); const cu = P3('hat', 0.125, 0, 0.165).sub(ct), cv = P3('hat', 0, 0.125, 0.165).sub(ct);
        ell3(ct, cu, cv, S.hat, OW, 2, 0); }                                                                   // crown top cap (reads as a cylinder from any angle)
      seg(P3('hat', -0.06, 0, 0.168), P3('hat', 0.06, 0, 0.168), 0.0, S.ink, 0, { r: DW * 0.5, alpha: 0.8 });   // crown dent
    });

    groups.sort((a, b) => b.key - a.key);            // far -> near (painter)
    const list = groups.flatMap(g => g.items);
    // write attributes
    const pad = OW + 3;
    for (let i = 0; i < MAXP; i++) {
      const q = list[i];
      for (let k = 0; k < 4; k++) {
        const vi = 4 * i + k;
        if (!q) { at.aClip.setXYZ(vi, 2, 2, 2); continue; }
        // screen-space bounds of the primitive
        let xs = [], ys = [];
        if (q.type === 0) { xs = [q.A[0], q.A[2]]; ys = [q.A[1], q.A[3]]; }
        else if (q.type === 1) { xs = [q.A[0], q.A[2], q.B[0], q.B[2]]; ys = [q.A[1], q.A[3], q.B[1], q.B[3]]; }
        else { const e = Math.hypot(q.A[2], q.A[3]) + Math.hypot(q.B[0], q.B[1]); xs = [q.A[0] - e, q.A[0] + e]; ys = [q.A[1] - e, q.A[1] + e]; }
        const rr = (q.r || 0) + pad + (q.type === 3 ? q.r : 0);
        const x0 = Math.min(...xs) - rr, x1 = Math.max(...xs) + rr, y0 = Math.min(...ys) - rr, y1 = Math.max(...ys) + rr;
        const cx = k === 0 || k === 3 ? x0 : x1, cy = k < 2 ? y0 : y1;
        let z = q.za;
        if (q.type === 0) {   // depth varies along a segment: project the corner onto the segment axis
          const dx = q.A[2] - q.A[0], dy = q.A[3] - q.A[1]; const t = Math.min(1, Math.max(0, ((cx - q.A[0]) * dx + (cy - q.A[1]) * dy) / Math.max(dx * dx + dy * dy, 1e-6)));
          z = q.za + (q.zb - q.za) * t;
        }
        at.aClip.setXYZ(vi, cx / W * 2 - 1, cy / H * 2 - 1, Math.min(0.99999, z - (opts.depthBias ?? 0.00002)));
        at.aA.setXYZW(vi, ...q.A); at.aB.setXYZW(vi, q.B[0], q.B[1], q.type === 2 && q.rad ? q.rad : q.B[2], q.B[3]);
        at.aR.setXYZW(vi, q.r || 0, q.ow, q.type, q.sm);
        at.aFill.setXYZ(vi, ...q.fill); at.aShade.setXYZ(vi, ...(q.shade || q.fill));
        const bandW = q.type === 1 && q.poly ? 0.18 * Math.hypot(q.poly[0].x - q.poly[3].x, q.poly[0].y - q.poly[3].y) : 0;
        at.aL.setXYZW(vi, lx, ly, bandW, q.alpha ?? 1);
        at.aLine.setXYZW(vi, ...(q.line || S.ink), q.ow > 0 || q.type === 0 ? 1 : 0);
      }
    }
    for (const a of Object.values(at)) a.needsUpdate = true;
    // contact-occlusion spheres (world): soles, shins, coat hem, torso
    const sph = [];
    for (const s of ['L', 'R']) { sph.push([...M['_sole' + s].toArray(), 0.07]); sph.push([...P3('shin' + s, 0, 0, 0.19).toArray(), 0.05]); }
    sph.push([...P3('coat', 0, 0, -0.2).toArray(), 0.22]); sph.push([...P3('coat', 0, 0, 0.25).toArray(), 0.2]);
    return { prims: list.length, ms: performance.now() - tU, spheres: sph,
             debug: { soleL: M._soleL.toArray(), soleR: M._soleR.toArray(), hand: P3('handR').toArray(), rim: P3('mg_rim').toArray() } };
  }
  return { mesh, depthMesh, proxies, update, fixStats, getM: () => M, initMs: performance.now() - t0 };
}
