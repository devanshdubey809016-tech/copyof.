// Deterministic atmospheric / particle effects for shots. All positions in the shot file are Blender Z-up; converted here.
// types: dust | rain | snow | embers | sparks | smoke | shaft   (see documentation/architecture/SHOT_FORMAT.md)
import * as THREE from 'three';
import { LAYERS } from './engine.js';
const B2T = v => new THREE.Vector3(v[0], v[2], -v[1]);
function rng(seed) { let s = seed >>> 0 || 1; return () => { s ^= s << 13; s ^= s >>> 17; s ^= s << 5; return ((s >>> 0) % 1e6) / 1e6; }; }
const boxT = b => ({ lo: B2T([b[0], b[3], b[4]]), hi: B2T([b[1], b[2], b[5]]) });   // blender [x0,x1,y0,y1,z0,z1] -> three min/max

let smokeTex = null;
function softTex() {
  if (smokeTex) return smokeTex; const n = 128, c = document.createElement('canvas'); c.width = c.height = n; const g = c.getContext('2d'); const R = rng(7);
  const img = g.createImageData(n, n);
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { const dx = (x - n / 2) / (n / 2), dy = (y - n / 2) / (n / 2); const r = Math.sqrt(dx * dx + dy * dy);
    let v = Math.max(0, 1 - r); v = v * v * (0.75 + 0.25 * Math.sin(x * 0.21 + Math.sin(y * 0.13) * 3) * Math.sin(y * 0.17 + Math.sin(x * 0.11) * 2));
    const i = (y * n + x) * 4; img.data[i] = img.data[i + 1] = img.data[i + 2] = 255; img.data[i + 3] = Math.round(255 * Math.max(0, Math.min(1, v))); }
  g.putImageData(img, 0, 0); smokeTex = new THREE.CanvasTexture(c); smokeTex.colorSpace = THREE.SRGBColorSpace; return smokeTex;
}

export function createEffects(defs, ctx) {   // ctx: { scene, env, fps }
  const systems = [];
  for (const [k, d] of (defs || []).entries()) {
    const R = rng((d.seed ?? 11) + 977 * k); const col = new THREE.Color(...(d.color || [1, 1, 1]));
    if (['dust', 'snow', 'embers', 'rain'].includes(d.type)) {
      const n = d.count ?? 200; const { lo, hi } = boxT(d.box || [-1, 1, -1, 1, 0, 2]);
      const geo = d.type === 'rain' ? new THREE.BoxGeometry(0.0018, d.length ?? 0.22, 0.0018) : new THREE.IcosahedronGeometry(1, 0);
      const mat = new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: d.opacity ?? (d.type === 'rain' ? 0.35 : 0.8), depthWrite: false,
        blending: d.type === 'snow' ? THREE.NormalBlending : THREE.AdditiveBlending });
      const im = new THREE.InstancedMesh(geo, mat, n); im.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(n * 3), 3);
      im.frustumCulled = false; im.layers.set(LAYERS.AIR); im.renderOrder = d.type === 'rain' ? 1 : 30; ctx.scene.add(im);
      const P = Array.from({ length: n }, () => ({ p: [R(), R(), R()], v: 0.6 + 0.8 * R(), ph: [R() * 6.28, R() * 6.28, R() * 6.28], sz: 0.6 + 0.8 * R() }));
      systems.push({ d, update(t, cam) {
        const cp = cam ? cam.position : null; const M = new THREE.Matrix4(), size = d.size ?? { dust: 0.0035, snow: 0.012, embers: 0.006, rain: 1 }[d.type]; const h = hi.y - lo.y;
        for (let i = 0; i < n; i++) { const q = P[i]; let x = lo.x + q.p[0] * (hi.x - lo.x), z = lo.z + q.p[2] * (hi.z - lo.z), y;
          if (d.type === 'rain') { let yy = (q.p[1] * h - (d.speed ?? 6) * q.v * t) % h; if (yy < 0) yy += h; y = lo.y + yy; x += (d.wind ?? 0) * (y - lo.y) * 0.05; }
          else if (d.type === 'snow') { let yy = (q.p[1] * h - (d.speed ?? 0.5) * q.v * t) % h; if (yy < 0) yy += h; y = lo.y + yy; x += 0.15 * Math.sin(0.9 * t + q.ph[0]); z += 0.15 * Math.sin(0.7 * t + q.ph[1]); }
          else if (d.type === 'embers') { let yy = (q.p[1] * h + (d.speed ?? 0.4) * q.v * t) % h; y = lo.y + yy; x += 0.08 * Math.sin(1.7 * t + q.ph[0]); z += 0.08 * Math.sin(1.3 * t + q.ph[1]); }
          else { let yy = (q.p[1] * h + (d.speed ?? 0.01) * t) % h; y = lo.y + yy; x += 0.06 * Math.sin(0.05 * 30 * t + q.ph[0]); y += 0.06 * Math.sin(1.5 * t + q.ph[1]) * 0; z += 0.06 * Math.sin(1.5 * t + q.ph[2]); }
          const s = d.type === 'rain' ? 1 : size * q.sz; M.makeScale(s, s, s).setPosition(x, y, z); im.setMatrixAt(i, M);
          let b = d.strength ?? 1;
          if (d.type === 'dust' && d.lit !== false && ctx.env) { const vis = ctx.env.sampleVis(new THREE.Vector3(x, y, z)); const ch = ctx.env.key ? ctx.env.key.userData.maskChannel : -1;
            b *= (d.ambient ?? 0.08) + (ch >= 0 ? vis[ch] : 1); }
          if (d.type === 'embers') b *= 0.6 + 0.4 * Math.sin(t * 9 + q.ph[2]);
          if (cp && d.type !== 'rain') { const dc = cp.distanceTo(new THREE.Vector3(x, y, z)); b *= THREE.MathUtils.smoothstep(dc, 0.35, 1.1); }   // no blobs in front of the lens
          im.setColorAt(i, col.clone().multiplyScalar(b)); }
        im.instanceMatrix.needsUpdate = true; im.instanceColor.needsUpdate = true; } });
    } else if (d.type === 'sparks') {
      const n = d.count ?? 60; const at = B2T(d.at); const geo = new THREE.CylinderGeometry(0.0015, 0.0015, 1, 4); geo.translate(0, 0.5, 0);
      const im = new THREE.InstancedMesh(geo, new THREE.MeshBasicMaterial({ color: col.clone().multiplyScalar(d.strength ?? 6), transparent: true, blending: THREE.AdditiveBlending, depthWrite: false }), n);
      im.frustumCulled = false; im.layers.set(LAYERS.AIR); im.renderOrder = 31; ctx.scene.add(im);
      const P = Array.from({ length: n }, () => { const a = R() * 6.28, e = 0.2 + R() * 1.2; const sp = (d.speed ?? 3) * (0.4 + R()); return { v: new THREE.Vector3(Math.cos(a) * Math.cos(e), Math.sin(e), Math.sin(a) * Math.cos(e)).multiplyScalar(sp), life: (d.life ?? 0.8) * (0.5 + R()), t0: (d.t0 ?? 0) + R() * (d.spread ?? 0.1) }; });
      systems.push({ d, update(t) { const M = new THREE.Matrix4(), q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0);
        for (let i = 0; i < n; i++) { const p = P[i]; const tt = t - p.t0; if (tt < 0 || tt > p.life) { M.makeScale(0, 0, 0); im.setMatrixAt(i, M); continue; }
          const vel = p.v.clone().add(new THREE.Vector3(0, -9.8 * tt, 0)); const pos = at.clone().addScaledVector(p.v, tt).add(new THREE.Vector3(0, -4.9 * tt * tt, 0));
          q.setFromUnitVectors(up, vel.clone().normalize()); M.compose(pos, q, new THREE.Vector3(1, vel.length() * 0.012 * (1 - tt / p.life), 1)); im.setMatrixAt(i, M); }
        im.instanceMatrix.needsUpdate = true; } });
    } else if (d.type === 'smoke') {
      const n = d.count ?? 30; const at = B2T(d.at || [0, 0, 0]); const grp = new THREE.Group(); ctx.scene.add(grp); const S = [];
      for (let i = 0; i < n; i++) { const m = new THREE.SpriteMaterial({ map: softTex(), color: col, transparent: true, depthWrite: false, opacity: 0 }); const sp = new THREE.Sprite(m); sp.layers.set(LAYERS.AIR); sp.renderOrder = 25; grp.add(sp);
        S.push({ sp, ph: R(), dx: (R() - 0.5) * 0.3, dz: (R() - 0.5) * 0.3, rot: R() * 6.28 }); }
      const life = d.life ?? 4;
      // optional timing: t0/t1 = emission window (seconds), burst = one puff (births spread over d.spread s from t0),
      // path = [{t, pos}] moving emitter (Blender coords): each particle starts where the emitter was at its birth (dust behind a car)
      const P = (d.path || []).map(k => ({ t: k.t, p: B2T(k.pos) }));
      const emitAt = tb => { if (!P.length) return at; if (tb <= P[0].t) return P[0].p; for (let i = 0; i < P.length - 1; i++) if (tb <= P[i + 1].t) return P[i].p.clone().lerp(P[i + 1].p, (tb - P[i].t) / Math.max(P[i + 1].t - P[i].t, 1e-6)); return P[P.length - 1].p; };
      const t0 = d.t0 ?? -1e9, t1 = d.t1 ?? 1e9;
      systems.push({ d, update(t) { for (const s of S) {
          let a, tb;
          if (d.burst) { tb = t0 + s.ph * (d.spread ?? 0.25); a = (t - tb) / (life * (0.7 + 0.6 * s.dx * s.dx * 11)); }
          else { a = ((t / life + s.ph) % 1 + 1) % 1; tb = t - a * life; }
          if (a < 0 || a > 1 || tb < t0 || tb > t1) { s.sp.material.opacity = 0; continue; }
          const p = emitAt(tb).clone().add(new THREE.Vector3(s.dx * a * 2 * (d.spreadXY ?? 1) + (d.wind ?? 0) * a, a * (d.rise ?? 1.2), s.dz * a * 2 * (d.spreadXY ?? 1)));
        s.sp.position.copy(p); const sz = (d.size ?? 0.25) * (0.4 + 1.6 * a); s.sp.scale.set(sz, sz, 1); s.sp.material.rotation = s.rot + a; s.sp.material.opacity = (d.opacity ?? 0.35) * Math.sin(Math.PI * Math.pow(a, d.fadeIn ?? 1)); } } });
    } else if (d.type === 'shaft') {
      const a = B2T(d.from), b = B2T(d.to); const L = a.distanceTo(b); const geo = new THREE.CylinderGeometry(d.r0 ?? 0.05, d.r1 ?? 0.6, L, 32, 1, true); geo.translate(0, -L / 2, 0);
      const mat = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, toneMapped: true,
        uniforms: { uCol: { value: col.clone().multiplyScalar(d.strength ?? 0.15) }, uL: { value: L } },
        vertexShader: 'varying vec3 vN; varying vec3 vV; varying float vY; void main(){ vec4 w = modelViewMatrix * vec4(position,1.0); vN = normalize(normalMatrix * normal); vV = normalize(-w.xyz); vY = -position.y; gl_Position = projectionMatrix * w; }',
        fragmentShader: 'uniform vec3 uCol; uniform float uL; varying vec3 vN; varying vec3 vV; varying float vY; void main(){ float e = pow(abs(dot(normalize(vN), normalize(vV))), 1.5); float f = smoothstep(0.0, 0.15, vY / uL) * (1.0 - smoothstep(0.55, 1.0, vY / uL)); gl_FragColor = vec4(uCol * e * f, 1.0);\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}' });
      const m = new THREE.Mesh(geo, mat); m.position.copy(a); m.quaternion.setFromUnitVectors(new THREE.Vector3(0, -1, 0), b.clone().sub(a).normalize()); m.layers.set(LAYERS.AIR); m.renderOrder = 20; ctx.scene.add(m);
      systems.push({ d, update() {} });
    }
  }
  return { update(t, cam) { for (const s of systems) s.update(t, cam); }, count: systems.length };
}
