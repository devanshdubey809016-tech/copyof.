// Deterministic atmospheric / particle effects for shots. All positions in the shot file are Blender Z-up; converted here.
// types: dust | rain | snow | embers | sparks | smoke | shaft | splash | ocean | sky | fire   (see documentation/architecture/SHOT_FORMAT.md, ocean.js)
import * as THREE from 'three';
import { LAYERS } from './engine.js';
import { createOcean, createSky, shipMotion } from './ocean.js';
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
          if (cp) { const dc = cp.distanceTo(new THREE.Vector3(x, y, z)); b *= d.type === 'rain' ? THREE.MathUtils.smoothstep(dc, 1.2, 3.0) : THREE.MathUtils.smoothstep(dc, 0.35, 1.1); }   // no blobs / giant streaks in front of the lens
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
      systems.push({ d, update(t) { for (const s of S) { const a = ((t / life + s.ph) % 1); const p = at.clone().add(new THREE.Vector3(s.dx * a * 2 + (d.wind ?? 0) * a, a * (d.rise ?? 1.2), s.dz * a * 2));
        s.sp.position.copy(p); const sz = (d.size ?? 0.25) * (0.4 + 1.6 * a); s.sp.scale.set(sz, sz, 1); s.sp.material.rotation = s.rot + a; s.sp.material.opacity = (d.opacity ?? 0.35) * Math.sin(Math.PI * a); } } });
    } else if (d.type === 'ocean') { systems.push(createOcean(d, ctx));
    } else if (d.type === 'sky') { systems.push(createSky(d, ctx));
    } else if (d.type === 'splash') {
      // water spray / foam bursts: soft points launched from a point or along a line, gravity, growing, fading. Continuous jets: spread = shot length.
      // { at:[x,y,z] | line:[[x,y,z],[x,y,z]], t0, spread (s of emission), dir (deg, blender), elev (deg), cone (deg), speed, life, size, count, opacity, gravity, drag, color, strength, motion }
      const n = d.count ?? 200; const pos = new Float32Array(n * 3), siz = new Float32Array(n), alp = new Float32Array(n);
      const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.BufferAttribute(pos, 3)); geo.setAttribute('aSize', new THREE.BufferAttribute(siz, 1)); geo.setAttribute('aA', new THREE.BufferAttribute(alp, 1));
      const mat = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, fog: false, uniforms: { uTex: { value: softTex() }, uCol: { value: col.clone().multiplyScalar(d.strength ?? 1) }, uH: { value: 1280 } },
        vertexShader: 'attribute float aSize; attribute float aA; varying float vA; varying float vR; uniform float uH; void main(){ vec4 mv = modelViewMatrix * vec4(position,1.0); gl_Position = projectionMatrix * mv; gl_PointSize = aSize * projectionMatrix[1][1] * uH * 0.5 / max(-mv.z, 0.05); vA = aA; vR = fract(sin(dot(position.xy, vec2(12.9,78.2)))*437.5); }',
        fragmentShader: 'uniform sampler2D uTex; uniform vec3 uCol; varying float vA; varying float vR; void main(){ vec2 c = gl_PointCoord - 0.5; float a = cos(vR*6.28), b = sin(vR*6.28); vec2 r = vec2(a*c.x - b*c.y, b*c.x + a*c.y) + 0.5; float m = texture2D(uTex, r).a; if (vA * m < 0.004) discard; gl_FragColor = vec4(uCol, vA * m); }' });
      const pts = new THREE.Points(geo, mat); pts.frustumCulled = false; pts.layers.set(LAYERS.AIR); pts.renderOrder = 26; ctx.scene.add(pts);
      const A = d.line ? [B2T(d.line[0]), B2T(d.line[1])] : [B2T(d.at || [0, 0, 0]), B2T(d.at || [0, 0, 0])];
      const P = Array.from({ length: n }, () => { const az = THREE.MathUtils.degToRad((d.dir ?? 0) + (R() - 0.5) * (d.cone ?? 40)), el = THREE.MathUtils.degToRad((d.elev ?? 45) + (R() - 0.5) * (d.cone ?? 40));
        const sp = (d.speed ?? 6) * (0.5 + R() * 0.8);
        return { o: A[0].clone().lerp(A[1], R()), v: new THREE.Vector3(Math.cos(az) * Math.cos(el), Math.sin(el), -Math.sin(az) * Math.cos(el)).multiplyScalar(sp), t0: (d.t0 ?? 0) + R() * (d.spread ?? 0.3), life: (d.life ?? 1.6) * (0.6 + 0.8 * R()), s: (d.size ?? 0.6) * (0.5 + R()) }; });
      const g = d.gravity ?? 9.8, drag = d.drag ?? 0.6, rep = d.repeat ?? 0;
      systems.push({ d, update(t) { for (let i = 0; i < n; i++) { const p = P[i]; let tt = t - p.t0; if (rep > 0 && tt > 0) tt = tt % rep;
          if (tt < 0 || tt > p.life) { alp[i] = 0; pos[i * 3 + 1] = -1e4; continue; }
          const k = (1 - Math.exp(-drag * tt)) / drag;                 // drag-damped flight
          const q = p.o.clone().addScaledVector(p.v, k); q.y -= 0.5 * g * tt * tt * 0.85;
          pos[i * 3] = q.x; pos[i * 3 + 1] = q.y; pos[i * 3 + 2] = q.z; const u = tt / p.life;
          siz[i] = p.s * (0.45 + 1.4 * u); alp[i] = (d.opacity ?? 0.7) * Math.min(1, tt / 0.08) * (1 - u) * (1 - u); }
        geo.attributes.position.needsUpdate = true; geo.attributes.aSize.needsUpdate = true; geo.attributes.aA.needsUpdate = true;
        if (d.motion) { pts.matrixAutoUpdate = false; pts.matrix.copy(shipMotion(d.motion, t)); pts.matrixWorldNeedsUpdate = true; } } });
    } else if (d.type === 'fire') {
      // flames (video_008): additive soft points rising from a point / line / box, hot->cool colour over life, ignition ramp, flicker.
      // { at:[x,y,z] | line:[[..],[..]] | box:[x0,x1,y0,y1,z0,z1], radius, count, height, size, life, t0, grow, t1 (die out), fade, strength, hot, mid, cool, wind:[x,y] }
      const n = d.count ?? 300; const pos = new Float32Array(n * 3), siz = new Float32Array(n), alp = new Float32Array(n), cl = new Float32Array(n * 3);
      const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.BufferAttribute(pos, 3)); geo.setAttribute('aSize', new THREE.BufferAttribute(siz, 1)); geo.setAttribute('aA', new THREE.BufferAttribute(alp, 1)); geo.setAttribute('aC', new THREE.BufferAttribute(cl, 3));
      const mat = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false, uniforms: { uTex: { value: softTex() }, uH: { value: 1280 } },
        vertexShader: 'attribute float aSize; attribute float aA; attribute vec3 aC; varying float vA; varying vec3 vC; varying float vR; uniform float uH; void main(){ vec4 mv = modelViewMatrix * vec4(position,1.0); gl_Position = projectionMatrix * mv; gl_PointSize = aSize * projectionMatrix[1][1] * uH * 0.5 / max(-mv.z, 0.05); vA = aA; vC = aC; vR = fract(sin(dot(position.xz, vec2(12.9,78.2)))*437.5); }',
        fragmentShader: 'uniform sampler2D uTex; varying float vA; varying vec3 vC; varying float vR; void main(){ vec2 u = gl_PointCoord; float y = u.y; float w = mix(0.06, 0.42, smoothstep(0.0, 0.85, y)); float dx = abs(u.x - 0.5 + 0.06 * sin(y * 7.0 + vR * 40.0));\n          float tongue = (1.0 - smoothstep(w * 0.35, w, dx)) * smoothstep(0.0, 0.3, y) * (1.0 - smoothstep(0.78, 1.0, y)); float n = texture2D(uTex, vec2(u.x * 0.7 + vR, y * 0.7 + vR * 0.3)).a; float m = tongue * (0.55 + 0.6 * n);\n          if (vA * m < 0.003) discard; vec3 col = mix(vC, vC * vec3(1.0, 0.75, 0.5), smoothstep(0.0, w, dx)); gl_FragColor = vec4(col * vA * m, 1.0); }' });
      const pts = new THREE.Points(geo, mat); pts.frustumCulled = false; pts.layers.set(LAYERS.AIR); pts.renderOrder = 27; ctx.scene.add(pts);
      const hot = new THREE.Color(...(d.hot || [1.0, 0.62, 0.22])), mid = new THREE.Color(...(d.mid || [0.95, 0.26, 0.04])), cool = new THREE.Color(...(d.cool || [0.30, 0.04, 0.01])); const k0 = d.strength ?? 0.7;
      const src = () => { if (d.line) { const A = d.line[0], B = d.line[1], u = R(); return [A[0] + (B[0] - A[0]) * u, A[1] + (B[1] - A[1]) * u, A[2] + (B[2] - A[2]) * u]; }
        if (d.box) { const b = d.box; return [b[0] + (b[1] - b[0]) * R(), b[2] + (b[3] - b[2]) * R(), b[4] + (b[5] - b[4]) * R()]; }
        const a = d.at || [0, 0, 0], rr = (d.radius ?? 0.3) * Math.sqrt(R()), th = R() * 6.283; return [a[0] + rr * Math.cos(th), a[1] + rr * Math.sin(th), a[2]]; };
      const H = d.height ?? 1.5, L0 = d.life ?? (0.35 + 0.18 * H), S0 = d.size ?? (0.18 + 0.08 * H); const wind = d.wind || [0, 0];
      const P = Array.from({ length: n }, () => ({ o: src(), ph: R(), L: L0 * (0.6 + 0.8 * R()), h: H * (0.55 + 0.7 * R()), s: S0 * (0.5 + R()), w: R() * 6.28, sw: 0.5 + R() }));
      const ss = (a, b, x) => { const u = Math.min(1, Math.max(0, (x - a) / Math.max(1e-4, b - a))); return u * u * (3 - 2 * u); };
      const tc = new THREE.Color();
      systems.push({ d, update(t) { const e = ss(d.t0 ?? -10, (d.t0 ?? -10) + (d.grow ?? 0.8), t) * (d.t1 != null ? 1 - ss(d.t1, d.t1 + (d.fade ?? 1.5), t) : 1); const fl = 1 + 0.12 * Math.sin(t * 13.1) + 0.08 * Math.sin(t * 29.7 + 1.3);
        for (let i = 0; i < n; i++) { const p = P[i]; const a = ((t / p.L + p.ph) % 1 + 1) % 1; const hh = p.h * (0.35 + 0.65 * e);
          const wx = Math.sin(t * 3.1 * p.sw + p.w) * 0.12 * a * hh + wind[0] * a * a * hh, wy = Math.cos(t * 2.7 * p.sw + p.w) * 0.12 * a * hh + wind[1] * a * a * hh;
          const q = B2T([p.o[0] + wx, p.o[1] + wy, p.o[2] + a * hh]); pos[i * 3] = q.x; pos[i * 3 + 1] = q.y; pos[i * 3 + 2] = q.z;
          siz[i] = p.s * (1.0 - 0.75 * a) * (0.4 + 0.6 * e); alp[i] = k0 * e * fl * Math.min(1, a / 0.08) * Math.pow(1 - a, 1.4);
          if (a < 0.35) tc.copy(hot).lerp(mid, a / 0.35); else tc.copy(mid).lerp(cool, (a - 0.35) / 0.65); cl[i * 3] = tc.r; cl[i * 3 + 1] = tc.g; cl[i * 3 + 2] = tc.b; }
        geo.attributes.position.needsUpdate = true; geo.attributes.aSize.needsUpdate = true; geo.attributes.aA.needsUpdate = true; geo.attributes.aC.needsUpdate = true; } });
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
