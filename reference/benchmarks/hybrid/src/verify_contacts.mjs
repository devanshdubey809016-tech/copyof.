// Geometric QA of the 2D character rig (runs the real char2d.js in Node): per frame, penetration of hands / magnifier into the
// desk top and the lamp shade, foot sole height, for the ORIGINAL keyframes vs the corrected rig. Output: logs/contact_verification.json
import * as THREE from 'three';
import fs from 'fs';
import { createChar2D } from '../character/char2d.js';
const SH = '/home/claude/bench/shared/';
const sd = JSON.parse(fs.readFileSync(SH + 'scene.json')); const gb = fs.readFileSync(SH + 'geom.bin'); const ab = gb.buffer.slice(gb.byteOffset, gb.byteOffset + gb.byteLength);
const geoms = sd.meshes.map(m => { const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(ab, m.pos[0], m.pos[1] / 4), 3)); g.setIndex(new THREE.BufferAttribute(new Uint32Array(ab, m.idx[0], m.idx[1] / 4), 1)); return g; });
const root = new THREE.Group(); root.rotation.x = -Math.PI / 2; root.updateMatrixWorld(true);
const CH = createChar2D(sd, root, 720, 1280, { geoms, proxyLayer: 7 });
const cam = new THREE.PerspectiveCamera(47, 720 / 1280, 0.05, 50); const zup = v => new THREE.Vector3(v[0], v[2], -v[1]);
const desk = (() => { const o = sd.objects.find(x => x.name === 'desk_top'); const g = geoms[o.mesh]; g.computeBoundingBox(); return g.boundingBox.clone().applyMatrix4(new THREE.Matrix4().fromArray(o.matrix)); })();
const shadeAx = [0.38, 0.97]; const shadeR = z => (z < 1.10 || z > 1.23) ? -1 : (z < 1.11 ? 0.135 - (z - 1.10) * 0.5 : z < 1.21 ? 0.13 - (z - 1.11) * 0.7 : 0.06 - (z - 1.21) * 1.5);
const penDesk = (p, r) => { const q = p.clone().clamp(desk.min, desk.max); const d = p.distanceTo(q);
  return d > 0 ? r - d : r + Math.min(p.x - desk.min.x, desk.max.x - p.x, p.y - desk.min.y, desk.max.y - p.y, p.z - desk.min.z, desk.max.z - p.z); };
const penShade = (p, r) => { const R = shadeR(p.z); if (R < 0) return -1; return R + r - Math.hypot(p.x - shadeAx[0], p.y - shadeAx[1]); };
function measure(Mget) {
  const out = { desk_handL: [], desk_handR: [], desk_magnifier: [], shade_any: [], sole_min_z: [] };
  for (let f = 0; f < sd.frames; f++) {
    const M = Mget(f); const P = (nm, x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z).applyMatrix4(M[nm]);
    const mag = []; for (let i = 0; i < 24; i++) { const a = i / 24 * 2 * Math.PI; mag.push([P('mg_rim', 0.07 * Math.cos(a), 0.07 * Math.sin(a), 0), 0.009]); }
    for (let i = 0; i < 9; i++) mag.push([P('mg_handle', 0, 0, -0.08 + 0.02 * i), 0.014]);
    const hL = [P('handL'), 0.046], hR = [P('handR'), 0.046];
    out.desk_handL.push(penDesk(...hL)); out.desk_handR.push(penDesk(...hR)); out.desk_magnifier.push(Math.max(...mag.map(([p, r]) => penDesk(p, r))));
    out.shade_any.push(Math.max(penShade(...hR), penShade(...hL), ...mag.map(([p, r]) => penShade(p, r))));
    out.sole_min_z.push(Math.min(P('shoeL').z, P('shoeR').z) - 0.036);
  }
  const s = {}; for (const [k, v] of Object.entries(out)) {
    if (k === 'sole_min_z') { s[k] = { min_cm: +(Math.min(...v) * 100).toFixed(2) }; continue; }
    const bad = v.map((x, f) => [f, x]).filter(([, x]) => x > 0.002); s[k] = { frames_intersecting: bad.length, max_pen_cm: +(Math.max(0, ...v) * 100).toFixed(2), frames: bad.map(b => b[0]) }; }
  return s;
}
const orig = measure(f => { const M = {}; for (const o of sd.objects) if (o.name.startsWith('char_')) M[o.name.slice(5)] = new THREE.Matrix4().fromArray(o.anim[f]); return M; });
const fixed = measure(f => { const c = sd.camera[f]; cam.position.copy(zup(c.pos)); cam.lookAt(zup(c.target)); cam.updateMatrixWorld();
  CH.update(f, cam, zup(sd.lights.find(l => l.type === 'spot').pos)); const M = CH.getM(); const o = {}; for (const k of Object.keys(M)) if (!k.startsWith('_')) o[k] = M[k].clone(); return o; });
const res = { note: 'penetration > 0.2 cm counted; sole_min_z: lowest original shoe sole (the 2D feet are drawn with the sole clamped to the floor, z >= 0)', original_keyframes: orig, corrected_rig: fixed, fix_stats: CH.fixStats };
fs.writeFileSync('/home/claude/bench/hybrid_office_benchmark/logs/contact_verification.json', JSON.stringify(res, null, 1));
console.log(JSON.stringify({ original: Object.fromEntries(Object.entries(orig).map(([k, v]) => [k, v.frames_intersecting ?? v.min_cm])), corrected: Object.fromEntries(Object.entries(fixed).map(([k, v]) => [k, v.frames_intersecting ?? v.min_cm])) }));
