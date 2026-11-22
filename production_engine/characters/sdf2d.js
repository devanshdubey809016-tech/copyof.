// SDF 2D primitive renderer (validated in the hybrid benchmark): screen-space signed-distance shapes on camera-facing quads placed
// at each primitive's true 3D depth. Constant-pixel ink outlines, flat fills, two-tone cel shading, painter-ordered groups,
// depth test against the 3D environment, and a depth-only second pass so later transparent effects sort correctly.
import * as THREE from 'three';
import { toScene } from './colour.js';

const vs = `
attribute vec3 aClip; attribute vec4 aA; attribute vec4 aB; attribute vec4 aR; attribute vec3 aFill; attribute vec3 aShade; attribute vec4 aL; attribute vec4 aLine;
varying vec4 vA; varying vec4 vB; varying vec4 vR; varying vec3 vFill; varying vec3 vShade; varying vec4 vL; varying vec4 vLine;
void main(){ vA = aA; vB = aB; vR = aR; vFill = aFill; vShade = aShade; vL = aL; vLine = aLine; gl_Position = vec4(aClip, 1.0); }`;
const fs = `
varying vec4 vA; varying vec4 vB; varying vec4 vR; varying vec3 vFill; varying vec3 vShade; varying vec4 vL; varying vec4 vLine;
uniform float uDepthOnly; uniform vec3 uTint;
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
  else if (type < 3.5) d = abs(sdEll(p, vA.xy, vA.zw, vB.xy)) - vR.x;  // ring
  else { vec2 q = (p - vA.xy) / vA.z; float z = sqrt(max(0.0, 1.0 - dot(q, q)));   // sphere cap: head-sphere region beyond a 3D plane
    float sc = dot(vec3(q, z), vB.xyz) - vB.w; d = max(length(p - vA.xy) - vA.z, -sc * vA.z * 0.7) - vR.x; }
  float alpha = (1.0 - smoothstep(-0.6, 0.6, d)) * vL.w;
  if (alpha <= 0.003) discard;
  if (uDepthOnly > 0.5) { if (alpha < 0.5 || vLine.w < 0.5) discard; gl_FragColor = vec4(0.0); return; }
  vec3 fill = vFill; float sm = vR.w;
  if (sm > 0.5 && sm < 1.5) { vec2 c = vA.xy; float r = vB.z; if (length(p - (c + vL.xy * r * 0.42)) > r * 1.02) fill = vShade; }
  else if (sm > 2.5 && type > 1.5 && type < 2.5) {   // ellipse cel shading (silhouettes of ellipsoids): light-offset ellipse in the ellipse's own frame
    mat2 Mi = inverse(mat2(vA.zw, vB.xy)); vec2 q = Mi * (p - vA.xy); vec2 lq = Mi * vL.xy; lq = lq / max(length(lq), 1e-5);
    if (length(q - lq * 0.42) > 1.02) fill = vShade; }
  else if (sm > 1.5 && sm < 2.5) { vec2 c = (vA.xy + vA.zw + vB.xy + vB.zw) * 0.25; vec2 n = normalize(vA.xy - vB.zw + 1e-5);   // cylinder band: shade the side away from the key light
    float sd = dot(vL.xy, n) >= 0.0 ? 1.0 : -1.0; if (dot(p - c, n) * sd < -vL.z) fill = vShade; }
  float ow = vR.y;
  vec3 col = ow > 0.0 ? mix(fill, vLine.rgb, smoothstep(-ow - 0.6, -ow + 0.6, d)) : fill;
  col *= uTint;
  gl_FragColor = vec4(col, alpha);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

export class SDFCanvas {
  constructor(W, H, maxPrims = 160) {
    this.W = W; this.H = H; this.MAXP = maxPrims;
    const geo = new THREE.BufferGeometry(); const n = maxPrims * 4;
    const A = (k, c) => { const a = new THREE.BufferAttribute(new Float32Array(n * c), c); a.setUsage(THREE.DynamicDrawUsage); geo.setAttribute(k, a); return a; };
    this.at = { aClip: A('aClip', 3), aA: A('aA', 4), aB: A('aB', 4), aR: A('aR', 4), aFill: A('aFill', 3), aShade: A('aShade', 3), aL: A('aL', 4), aLine: A('aLine', 4) };
    geo.setAttribute('position', new THREE.BufferAttribute(new Float32Array(n * 3), 3));
    const idx = []; for (let i = 0; i < maxPrims; i++) idx.push(4 * i, 4 * i + 1, 4 * i + 2, 4 * i, 4 * i + 2, 4 * i + 3); geo.setIndex(idx);
    geo.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e9);
    this.tint = new THREE.Vector3(1, 1, 1);
    const mk = (depthOnly) => new THREE.ShaderMaterial({ vertexShader: vs, fragmentShader: fs, uniforms: { uDepthOnly: { value: depthOnly ? 1 : 0 }, uTint: { value: this.tint } },
      transparent: true, depthTest: true, depthWrite: depthOnly, colorWrite: !depthOnly, toneMapped: true, side: THREE.DoubleSide });
    this.mesh = new THREE.Mesh(geo, mk(false)); this.mesh.frustumCulled = false; this.mesh.matrixAutoUpdate = false;
    this.depthMesh = new THREE.Mesh(geo, mk(true)); this.depthMesh.frustumCulled = false; this.depthMesh.matrixAutoUpdate = false;
    this.overflow = 0; this.exposure = 1; this.displayColours = true;
  }
  begin(camera) {
    this.cam = camera; this.pxPerM = this.H / (2 * Math.tan(THREE.MathUtils.degToRad(camera.fov) / 2));
    this.prims = []; this.groups = [];
  }
  proj(v) { const q = v.clone().project(this.cam); return { x: (q.x * 0.5 + 0.5) * this.W, y: (q.y * 0.5 + 0.5) * this.H, z: q.z }; }
  scale(v) { const vz = -v.clone().applyMatrix4(this.cam.matrixWorldInverse).z; return this.pxPerM / Math.max(vz, 0.05); }
  viewDepth(v) { return -v.clone().applyMatrix4(this.cam.matrixWorldInverse).z; }
  // primitives (world-space input; radii in metres unless noted; ow = outline px)
  behind(v) { return this.viewDepth(v) < 0.04; }   // primitives at/behind the camera plane would project flipped and huge: skip them
  seg(a, b, rM, fill, ow, extra = {}) { if (this.behind(a) || this.behind(b)) return; const pa = this.proj(a), pb = this.proj(b); const r = rM * (this.scale(a) + this.scale(b)) * 0.5;
    this.prims.push({ type: 0, A: [pa.x, pa.y, pb.x, pb.y], B: [0, 0, 0, 0], r, ow, fill, shade: fill, sm: 0, za: pa.z, zb: pb.z, alpha: 1, ...extra }); }
  circ(c, rM, fill, shade, ow, sm = 1, extra = {}) { if (this.behind(c)) return; const pc = this.proj(c); const r = rM * this.scale(c);
    this.prims.push({ type: 2, A: [pc.x, pc.y, r, 0], B: [0, r, r, 0], r: 0, ow, fill, shade, sm, za: pc.z, zb: pc.z, rad: r, alpha: 1, ...extra }); }
  ell3(c, u, v, fill, ow, type = 2, rr = 0, extra = {}) { if (this.behind(c)) return; const pc = this.proj(c), pu = this.proj(c.clone().add(u)), pv = this.proj(c.clone().add(v));
    this.prims.push({ type, A: [pc.x, pc.y, pu.x - pc.x, pu.y - pc.y], B: [pv.x - pc.x, pv.y - pc.y, 0, 0], r: rr, ow, fill, shade: fill, sm: 0, za: pc.z, zb: pc.z, alpha: 1, ...extra }); }
  quad(pts, fill, shade, ow, round, sm = 0, zc = 0.5, extra = {}) {
    this.prims.push({ type: 1, A: [pts[0].x, pts[0].y, pts[1].x, pts[1].y], B: [pts[2].x, pts[2].y, pts[3].x, pts[3].y], r: round, ow, fill, shade, sm, za: zc, zb: zc, poly: pts, alpha: 1, ...extra }); }
  // region of a sphere (centre c, radius rM) on the side of a 3D plane (normal n, offset d0 in radii): hair, beards, caps
  cap(c, rM, n, d0, fill, ow, extra = {}) { if (this.behind(c)) return; const pc = this.proj(c); const r = rM * this.scale(c);
    const cr = new THREE.Vector3().setFromMatrixColumn(this.cam.matrixWorld, 0), cu = new THREE.Vector3().setFromMatrixColumn(this.cam.matrixWorld, 1);
    const cv = new THREE.Vector3().setFromMatrixPosition(this.cam.matrixWorld).sub(c).normalize(); const cr2 = cu.clone().cross(cv).normalize(), cu2 = cv.clone().cross(cr2).normalize();
    this.prims.push({ type: 4, A: [pc.x, pc.y, r, 0], B: [n.dot(cr2), n.dot(cu2), n.dot(cv), d0], r: 0, ow, fill, shade: fill, sm: 0, za: pc.z, zb: pc.z, alpha: 1, ...extra }); }
  // cylinder-silhouette band between two axis points (view-independent width, perspective scaled)
  band(a3, b3, wa, wb, fill, shade, ow, round, sm, extra = {}) {
    if (this.behind(a3) || this.behind(b3)) return;
    const a = this.proj(a3), b = this.proj(b3); const dx = b.x - a.x, dy = b.y - a.y; const L = Math.hypot(dx, dy) || 1; const nx = -dy / L, ny = dx / L;
    const sa = wa * this.scale(a3), sb = wb * this.scale(b3);
    const pts = [{ x: a.x + nx * sa, y: a.y + ny * sa }, { x: b.x + nx * sb, y: b.y + ny * sb }, { x: b.x - nx * sb, y: b.y - ny * sb }, { x: a.x - nx * sa, y: a.y - ny * sa }];
    this.quad(pts, fill, shade, ow, round, sm, (a.z + b.z) * 0.5, extra);
  }
  group(name, key, fn) { const s = this.prims.length; fn(); this.groups.push({ name, key, items: this.prims.splice(s) }); }

  // write all groups (far -> near) into the GPU buffers
  flush(light2d, ink, depthBias = 0.00002) {
    const W = this.W, H = this.H, at = this.at;
    this.groups.sort((a, b) => b.key - a.key);
    const list = this.groups.flatMap(g => g.items);
    this.overflow = Math.max(0, list.length - this.MAXP);
    const [lx, ly] = light2d;
    for (let i = 0; i < this.MAXP; i++) {
      const q = list[i];
      for (let k = 0; k < 4; k++) {
        const vi = 4 * i + k;
        if (!q) { at.aClip.setXYZ(vi, 2, 2, 2); continue; }
        let xs, ys;
        if (q.type === 0) { xs = [q.A[0], q.A[2]]; ys = [q.A[1], q.A[3]]; }
        else if (q.type === 1) { xs = [q.A[0], q.A[2], q.B[0], q.B[2]]; ys = [q.A[1], q.A[3], q.B[1], q.B[3]]; }
        else if (q.type === 4) { xs = [q.A[0] - q.A[2], q.A[0] + q.A[2]]; ys = [q.A[1] - q.A[2], q.A[1] + q.A[2]]; }
        else { const e = Math.hypot(q.A[2], q.A[3]) + Math.hypot(q.B[0], q.B[1]); xs = [q.A[0] - e, q.A[0] + e]; ys = [q.A[1] - e, q.A[1] + e]; }
        const pad = (q.ow || 0) + 3;
        const rr = (q.r || 0) + pad + (q.type === 3 ? q.r : 0);
        const x0 = Math.min(...xs) - rr, x1 = Math.max(...xs) + rr, y0 = Math.min(...ys) - rr, y1 = Math.max(...ys) + rr;
        const cx = k === 0 || k === 3 ? x0 : x1, cy = k < 2 ? y0 : y1;
        let z = q.za;
        if (q.type === 0) { const dx = q.A[2] - q.A[0], dy = q.A[3] - q.A[1];
          const t = Math.min(1, Math.max(0, ((cx - q.A[0]) * dx + (cy - q.A[1]) * dy) / Math.max(dx * dx + dy * dy, 1e-6))); z = q.za + (q.zb - q.za) * t; }
        at.aClip.setXYZ(vi, cx / W * 2 - 1, cy / H * 2 - 1, Math.min(0.99999, z - depthBias));
        at.aA.setXYZW(vi, ...q.A); at.aB.setXYZW(vi, q.B[0], q.B[1], q.type === 2 && q.rad ? q.rad : q.B[2], q.B[3]);
        at.aR.setXYZW(vi, q.r || 0, q.ow, q.type, q.sm);
        const cc = c => this.displayColours ? toScene(c, this.exposure) : c;
        at.aFill.setXYZ(vi, ...cc(q.fill)); at.aShade.setXYZ(vi, ...cc(q.shade || q.fill));
        const bandW = q.type === 1 && q.poly ? 0.18 * Math.hypot(q.poly[0].x - q.poly[3].x, q.poly[0].y - q.poly[3].y) : 0;
        at.aL.setXYZW(vi, lx, ly, bandW, q.alpha ?? 1);
        at.aLine.setXYZW(vi, ...cc(q.line || ink), q.ow > 0 || q.type === 0 ? 1 : 0);
      }
    }
    for (const a of Object.values(at)) a.needsUpdate = true;
    return list.length;
  }
}
