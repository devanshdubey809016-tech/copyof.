// Shot player: camera, DYNAMIC object animation + hand attachments, 2D characters, effects. Shot file format:
// documentation/architecture/SHOT_FORMAT.md. All authored coordinates are Blender Z-up; times are seconds from shot start.
import * as THREE from 'three';
import { LAYERS } from './engine.js';
import { createCharacter } from '../characters/character2d.js';
import { createCreature } from '../characters/creature2d.js';
import { toScene } from '../characters/colour.js';
import { createEffects } from './effects.js';

const B2T = v => new THREE.Vector3(v[0], v[2], -v[1]);
const C = new THREE.Matrix4().set(1, 0, 0, 0, 0, 0, 1, 0, 0, -1, 0, 0, 0, 0, 0, 1), Ci = C.clone().invert();    // blender -> three axes
const ease = (u, k) => { u = Math.min(1, Math.max(0, u)); if (k === 'linear') return u; if (k === 'in') return u * u; if (k === 'out') return 1 - (1 - u) * (1 - u); return u * u * (3 - 2 * u); };
const smooth = u => ease(u, 'inOut');

function keyTrack(keys, t, kEase) {   // returns {i, u} segment + eased local param
  if (keys.length === 1 || t <= keys[0].t) return { i: 0, u: 0 }; const n = keys.length; if (t >= keys[n - 1].t) return { i: n - 2, u: 1 };
  let i = 0; while (i < n - 2 && t > keys[i + 1].t) i++; const u = (t - keys[i].t) / Math.max(keys[i + 1].t - keys[i].t, 1e-6);
  return { i, u: keys[i].ease || kEase ? ease(u, keys[i].ease || kEase) : u };
}

export function createShot(shot, ctx) {   // ctx: { scene, env, kit, stage, designs, fps, frames, W, H }
  const T = {}; const fps = ctx.fps, N = ctx.frames;
  // ---------------- camera
  const camDef = shot.camera; const ck = camDef.keys;
  const camera = new THREE.PerspectiveCamera(ck[0].fov ?? 40, ctx.W / ctx.H, camDef.near ?? 0.03, camDef.far ?? 200); camera.layers.enableAll();
  const curve = k => ck.length > 2 ? new THREE.CatmullRomCurve3(ck.map(x => B2T(x[k])), false, 'centripetal') : null;
  const posC = curve('pos'), tgtC = curve('target');
  function camAt(t) {
    const t0 = ck[0].t, t1 = ck[ck.length - 1].t; const te = ck.length > 1 ? t0 + ease((t - t0) / Math.max(t1 - t0, 1e-6), camDef.ease || 'inOut') * (t1 - t0) : t0;
    let pos, tgt, fov, roll;
    if (ck.length === 1) { pos = B2T(ck[0].pos); tgt = B2T(ck[0].target); fov = ck[0].fov ?? 40; roll = ck[0].roll ?? 0; }
    else { let i = 0; while (i < ck.length - 2 && te > ck[i + 1].t) i++; const u = Math.min(1, Math.max(0, (te - ck[i].t) / Math.max(ck[i + 1].t - ck[i].t, 1e-6)));
      const p = (i + u) / (ck.length - 1);
      pos = posC ? posC.getPoint(p) : B2T(ck[0].pos).lerp(B2T(ck[1].pos), u); tgt = tgtC ? tgtC.getPoint(p) : B2T(ck[0].target).lerp(B2T(ck[1].target), u);
      fov = THREE.MathUtils.lerp(ck[i].fov ?? 40, ck[i + 1].fov ?? 40, u); roll = THREE.MathUtils.lerp(ck[i].roll ?? 0, ck[i + 1].roll ?? 0, u); }
    return { pos, tgt, fov, roll };
  }
  function setCamera(t) {
    const c = camAt(t); camera.fov = c.fov; camera.updateProjectionMatrix(); camera.position.copy(c.pos); camera.up.set(0, 1, 0); camera.lookAt(c.tgt);
    const sh = camDef.shake || 0; if (sh) { const a = THREE.MathUtils.degToRad(sh); camera.rotateX(a * (Math.sin(t * 1.7) * 0.6 + Math.sin(t * 4.3 + 1) * 0.4)); camera.rotateY(a * (Math.sin(t * 1.3 + 2) * 0.6 + Math.sin(t * 3.7) * 0.4)); }
    for (const im of camDef.impulses || []) { const dt = t - im.t; if (dt < 0) continue; const a = THREE.MathUtils.degToRad(im.amp ?? 1.5) * Math.exp(-dt / (im.decay ?? 0.25));
      camera.rotateX(a * Math.sin(dt * (im.freq ?? 31))); camera.rotateY(a * 0.6 * Math.sin(dt * (im.freq ?? 31) * 1.3 + 1)); }
    if (c.roll) camera.rotateZ(THREE.MathUtils.degToRad(c.roll));
    camera.updateMatrixWorld(); return c;
  }
  // ---------------- objects (rest matrices from the environment)
  const objs = {};
  for (const od of shot.objects || []) { const o = ctx.env.dynamic[od.name] || ctx.scene.getObjectByName(od.name); if (!o) { console.warn('shot object not found', od.name); continue; }
    o.updateMatrixWorld(true); objs[od.name] = { o, def: od, rest: o.matrixWorld.clone(), mats: [] }; }
  const keyMat = (k) => { const q = new THREE.Quaternion().setFromEuler(new THREE.Euler(...(k.rot || [0, 0, 0]).map(THREE.MathUtils.degToRad), 'ZYX'));
    const Mb = new THREE.Matrix4().compose(new THREE.Vector3(...k.pos), q, new THREE.Vector3().setScalar(k.scale ?? 1)); return C.clone().multiply(Mb).multiply(Ci); };
  function objKeyed(od, rest, t) {   // keyframed world matrix (null if no keys)
    const K = od.keys; if (!K || !K.length) return null; const { i, u } = keyTrack(K, t, 'inOut'); if (K.length === 1) return keyMat(K[0]);
    const a = keyMat(K[i]), b = keyMat(K[i + 1]); const pa = new THREE.Vector3(), qa = new THREE.Quaternion(), sa = new THREE.Vector3(), pb = new THREE.Vector3(), qb = new THREE.Quaternion(), sb = new THREE.Vector3();
    a.decompose(pa, qa, sa); b.decompose(pb, qb, sb); return new THREE.Matrix4().compose(pa.lerp(pb, u), qa.slerp(qb, u), sa.lerp(sb, u));
  }
  const objBox = (name, t) => { const r = objs[name]; const o = r ? r.o : ctx.scene.getObjectByName(name); if (!o) return null; const M = r ? (objKeyed(r.def, r.rest, t) || r.rest) : (o.updateMatrixWorld(true), o.matrixWorld);
    const inv = o.matrixWorld.clone().invert(); const bb = new THREE.Box3(); o.traverse(m => { if (m.isMesh) { m.geometry.computeBoundingBox(); bb.union(m.geometry.boundingBox.clone().applyMatrix4(m.matrixWorld.clone().premultiply(inv).premultiply(M))); } }); return bb; };
  const objPos = (name, t, top) => { const r = objs[name]; let M; if (r) M = objKeyed(r.def, r.rest, t) || r.rest; else { const o = ctx.scene.getObjectByName(name); if (!o) return null; o.updateMatrixWorld(true); M = o.matrixWorld; }
    const o = r ? r.o : ctx.scene.getObjectByName(name); const bb = new THREE.Box3(); o.traverse(m => { if (m.isMesh) { m.geometry.computeBoundingBox(); bb.union(m.geometry.boundingBox.clone().applyMatrix4(m.matrixWorld.clone().premultiply(o.matrixWorld.clone().invert()).premultiply(M))); } });
    const c = bb.getCenter(new THREE.Vector3()); if (top) c.y = bb.max.y; return c; };
  // ---------------- characters
  const chars = {}; const tC = performance.now();
  const resolveTarget = (v, t) => {
    if (Array.isArray(v)) return B2T(v);
    if (v === 'camera') return camAt(t).pos;
    if (typeof v === 'string' && v.startsWith('obj:') && v.includes('@')) {      // obj:NAME@x,y,z  point in the object's (Blender) local frame, follows its animation
      const [n, l] = v.slice(4).split('@'); const r = objs[n]; const o = r ? r.o : ctx.scene.getObjectByName(n); if (!o) return null;
      const M = r ? (objKeyed(r.def, r.rest, t) || r.rest) : (o.updateMatrixWorld(true), o.matrixWorld); return B2T(l.split(',').map(Number)).applyMatrix4(M); }
    if (typeof v === 'string' && v.startsWith('obj:')) { const [, n, w, who] = v.split(':');
      if (w === 'grip') { const b = objBox(n, t); if (!b) return null; const c = b.getCenter(new THREE.Vector3()); const cd = (shot.characters || []).find(x => x.id === who) || (shot.characters || [])[0];
        const from = chars[cd.id] ? chars[cd.id].rig._at(t).p : B2T([...cd.path[0].pos, 0]); const d = from.clone().sub(c); d.y = 0; d.normalize();
        const half = Math.abs(d.x) * (b.max.x - b.min.x) / 2 + Math.abs(d.z) * (b.max.z - b.min.z) / 2; return c.addScaledVector(d, half + 0.025).setY(b.min.y + (b.max.y - b.min.y) * 0.6); }
      return objPos(n, t, w === 'top'); }
    if (typeof v === 'string' && v.startsWith('char:')) { const [, id, part] = v.split(':'); const c = chars[id]; if (c) { const P = c.rig.pose(Math.round(t * fps)); return (P.J[part || 'head'] || P.J.head).clone(); }
      const cd = (shot.characters || []).find(x => x.id === id); return cd ? B2T([...cd.path[0].pos, 1.5]) : null; }
    return null; };
  const keyCh = ctx.env.key ? ctx.env.key.userData.maskChannel : -1;
  const ground = shot.ground_height !== undefined ? () => shot.ground_height : () => 0;
  for (const cd of shot.characters || []) {
    const design = ctx.designs[cd.design || cd.id]; if (!design) throw new Error('missing character design ' + (cd.design || cd.id));
    const shTint = design.shadowTint || [0.8, 0.82, 0.9]; const ex = (shot.grade && shot.grade.characterExposure) ?? 1;
    // shTint: out-of-key-light tint (keeps skin readable)
    const sampleLight = (p) => { const vis = ctx.env.sampleVis(p); const v = keyCh >= 0 ? vis[keyCh] : 1; const amb = (shot.grade && shot.grade.characterAmbient) ?? 0.0;
      return shTint.map(s => (s + (1 - s) * Math.min(1, v + amb)) * ex); };
    const ch = createCharacter(design, cd, { W: ctx.W, H: ctx.H, fps, frames: N, root: ctx.scene, proxyLayer: LAYERS.PROXY, colliders: ctx.env.meta.colliders, ground, resolveTarget, sampleLight });
    ch.mesh.layers.set(LAYERS.CHAR); ch.depthMesh.layers.set(LAYERS.CHAR); ch.mesh.renderOrder = 10; ch.depthMesh.renderOrder = 11; ctx.scene.add(ch.mesh); ctx.scene.add(ch.depthMesh);
    ch.canvas.exposure = (shot.grade && shot.grade.exposure) ?? 1; chars[cd.id] = ch;
  }
  // ---------------- creatures (2D quadrupeds: dogs), same light integration as characters
  const creatures = {};
  for (const cd of shot.creatures || []) {
    const ex = (shot.grade && shot.grade.characterExposure) ?? 1; const shT = cd.shadowTint || [0.8, 0.82, 0.9];
    const sampleLight = (p) => { const vis = ctx.env.sampleVis(p); const v = keyCh >= 0 ? vis[keyCh] : 1; const amb = (shot.grade && shot.grade.characterAmbient) ?? 0.0; return shT.map(s => (s + (1 - s) * Math.min(1, v + amb)) * ex); };
    const cr = createCreature(cd, { W: ctx.W, H: ctx.H, fps, frames: N, root: ctx.scene, proxyLayer: LAYERS.PROXY, ground, sampleLight });
    cr.mesh.layers.set(LAYERS.CHAR); cr.depthMesh.layers.set(LAYERS.CHAR); cr.mesh.renderOrder = 10; cr.depthMesh.renderOrder = 11; ctx.scene.add(cr.mesh); ctx.scene.add(cr.depthMesh);
    cr.canvas.exposure = (shot.grade && shot.grade.exposure) ?? 1; creatures[cd.id] = cr;
  }
  T.characters = performance.now() - tC;
  // ---------------- object matrices per frame (keys + hand attachments, no pops at grab/release)
  const handMat = (P, s) => { const J = P.J; const d = J['hand' + s].clone().sub(J['wrist' + s]).normalize(); const u0 = P.frames.chest.u; const r = d.clone().cross(u0).normalize(); const u = r.clone().cross(d).normalize();
    return new THREE.Matrix4().makeBasis(r, u, d).setPosition(J['hand' + s]); };
  for (const r of Object.values(objs)) { let last = r.rest.clone(); let rel = null, att = null;
    for (let f = 0; f < N; f++) { const t = f / fps; const a = (r.def.attach || []).find(x => t >= x.t0 && t <= x.t1); let M;
      if (a) { const P = chars[a.char].rig.pose(f); const H = handMat(P, a.hand || 'R');
        const hp = P.J[(a.hand === 'L') ? 'handL' : 'handR'];
        if (att !== a) { rel = H.clone().invert().multiply(last); att = a; r.q0 = new THREE.Quaternion().setFromRotationMatrix(last); r.yaw0 = P.yaw;
          r.off0 = new THREE.Vector3().setFromMatrixPosition(last).sub(hp); }
        if (a.snap) {   // opt-in: object origin snapped to the hand, orientation in the hand frame (x right, y up, z along the forearm)
          const q = new THREE.Quaternion().setFromEuler(new THREE.Euler(...(a.rot || [0, 0, 0]).map(THREE.MathUtils.degToRad), 'ZYX'));
          M = H.clone().multiply(new THREE.Matrix4().compose(new THREE.Vector3(...(a.offset || [0, 0, 0])), q, new THREE.Vector3().setFromMatrixScale(r.rest))); }
        else if ((a.orient || 'upright') === 'upright') {   // keeps its world tilt and grip offset; turns with the character's heading only
          const qy = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), P.yaw - r.yaw0);
          M = new THREE.Matrix4().compose(hp.clone().add(r.off0.clone().applyQuaternion(qy)), qy.clone().multiply(r.q0), new THREE.Vector3().setFromMatrixScale(last)); }
        else M = H.clone().multiply(rel); }
      else { att = null; const rels = (r.def.attach || []).filter(x => x.t1 < t).map(x => x.t1); const lastRel = rels.length ? Math.max(...rels) : -Infinity;
        const K = objKeyed(r.def, r.rest, t); const keysAfter = (r.def.keys || []).some(k => k.t >= lastRel);
        M = lastRel === -Infinity ? (K || r.rest) : (keysAfter && K ? K : last); }   // after a release: hold, unless keys place it later
      r.mats.push(M); last = M; }
    r.o.matrixAutoUpdate = false; r.o.traverse(m => { if (m.isMesh) { m.castShadow = true; } }); }
  // ---------------- wild walls: hide set geometry for camera positions "inside" a wall (names, or prefixes ending in *)
  for (const pat of shot.hide || []) { const pre = pat.endsWith('*') ? pat.slice(0, -1) : null;
    ctx.scene.traverse(o => { if (o.isMesh && (pre ? (o.name.startsWith(pre) || (o.parent && o.parent.name.startsWith(pre))) : (o.name === pat || (o.parent && o.parent.name === pat)))) o.visible = false; }); }
  // ---------------- lights not needed by this shot (performance: fewer light loops per pixel); keeps baked light
  if ((shot.lights_off || []).length) { for (const L of ctx.env.lights) if (shot.lights_off.includes(L.userData.name)) L.visible = false; ctx.env.updateSelectors(); }
  // ---------------- sky (outdoor shots): camera-centred gradient dome with sun glow and soft clouds; colours are display sRGB
  let sky = null;
  if (shot.sky) { const sk = shot.sky; const ex = (shot.grade && shot.grade.exposure) ?? 1; const col = c => new THREE.Vector3(...toScene(c, ex));
    const sd = B2T(sk.sun_dir || [0.3, -0.6, 0.7]).normalize();
    const mat = new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, depthTest: false, toneMapped: true,
      uniforms: { uZen: { value: col(sk.zenith || [0.36, 0.55, 0.82]) }, uHor: { value: col(sk.horizon || [0.86, 0.84, 0.74]) }, uGnd: { value: col(sk.ground || [0.55, 0.48, 0.38]) },
        uSun: { value: sd }, uSunC: { value: col(sk.sun_color || [1, 0.95, 0.8]) }, uGlow: { value: sk.glow ?? 0.6 }, uCloud: { value: sk.clouds ?? 0.35 }, uCloudC: { value: col(sk.cloud_color || [0.97, 0.95, 0.9]) }, uHaze: { value: sk.haze ?? 1.0 } },
      vertexShader: 'varying vec3 vD; void main(){ vD = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: `varying vec3 vD; uniform vec3 uZen, uHor, uGnd, uSun, uSunC, uCloudC; uniform float uGlow, uCloud, uHaze;
        float h(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
        float n(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(h(i), h(i + vec2(1, 0)), f.x), mix(h(i + vec2(0, 1)), h(i + vec2(1, 1)), f.x), f.y); }
        float fbm(vec2 p){ float a = 0.5, s = 0.0; for (int i = 0; i < 5; i++){ s += a * n(p); p *= 2.03; a *= 0.5; } return s; }
        void main(){ vec3 d = normalize(vD); float y = d.y;
          vec3 c = y > 0.0 ? mix(uHor, uZen, pow(clamp(y, 0.0, 1.0), 0.55 / max(uHaze, 0.05))) : mix(uHor, uGnd, clamp(-y * 6.0, 0.0, 1.0));
          float sdot = max(dot(d, uSun), 0.0); c += uSunC * uGlow * (0.25 * pow(sdot, 8.0) + 1.2 * pow(sdot, 200.0));
          if (y > 0.0 && uCloud > 0.0) { vec2 q = d.xz / (y + 0.12) * 1.3; float cl = smoothstep(0.55 - 0.25 * uCloud, 0.85, fbm(q + vec2(3.1, 7.7)));
            c = mix(c, uCloudC * (0.92 + 0.12 * fbm(q * 2.0)), cl * smoothstep(0.0, 0.18, y) * 0.85); }
          gl_FragColor = vec4(c, 1.0); }` });
    const far = (camDef.far ?? 200) * 0.85; sky = new THREE.Mesh(new THREE.SphereGeometry(far, 48, 24), mat); sky.renderOrder = -1000; sky.frustumCulled = false; ctx.scene.add(sky); }
  // ---------------- sun shadow window (outdoor sets): tight directional shadow frustum around the action instead of the whole set
  if (shot.sun_shadow) for (const L of ctx.env.lights) if (L.isDirectionalLight) { const c = B2T(shot.sun_shadow.center), R = shot.sun_shadow.radius ?? 8;
    const dir = L.target.position.clone().sub(L.position).normalize(); L.target.position.copy(c); L.position.copy(c).addScaledVector(dir, -R * 3);
    const sc = L.shadow.camera; sc.left = -R; sc.right = R; sc.top = R; sc.bottom = -R; sc.near = 0.1; sc.far = R * 6; sc.updateProjectionMatrix(); L.target.updateMatrixWorld(); L.updateMatrixWorld(); }
  // ---------------- effects
  const fx = createEffects(shot.effects, { scene: ctx.scene, env: ctx.env, fps });
  const grade = shot.grade || {}; ctx.stage.renderer.toneMappingExposure = grade.exposure ?? 1; ctx.stage.outMat.uniforms.uVig.value = grade.vignette ?? 0.25;
  const keyPos = ctx.env.key ? ctx.env.key.position.clone() : null;
  const stats = {};
  // grade.flash: [[t, duration, strength]] - photographic flash: exposure + character tint pulse (fast attack, exponential decay)
  const flashAt = t => (grade.flash || []).reduce((m, [t0, d, k]) => t < t0 ? m : Math.max(m, (k ?? 2.5) * Math.min(1, (t - t0) / 0.02) * Math.exp(-(t - t0) / Math.max(d, 1e-3))), 0);
  function setFrame(f) {
    const t = f / fps; setCamera(t);
    { const k = flashAt(t); ctx.stage.renderer.toneMappingExposure = (grade.exposure ?? 1) * (1 + k); for (const ch of Object.values(chars)) ch.canvas.tint.set(1 + 0.6 * k, 1 + 0.6 * k, 1 + 0.6 * k); }
    for (const r of Object.values(objs)) { r.o.matrix.copy(r.mats[Math.min(f, N - 1)]); r.o.updateMatrixWorld(true); }
    fx.update(t, camera);
    ctx.scene.updateMatrixWorld(true);
    // characters are separate transparent layers: draw far -> near so nearer characters overlap farther ones
    if (sky) { sky.position.copy(camera.position); sky.updateMatrixWorld(); }
    const camP = camera.position; const order = Object.values(chars).map(ch => [ch, ch.rig.pose(f).J.chest.distanceTo(camP)]).concat(Object.values(creatures).map(cr => [cr, cr.pose(f).ctr.distanceTo(camP)])).sort((a, b) => b[1] - a[1]);
    order.forEach(([ch], i) => { ch.mesh.renderOrder = 10 + i * 0.01; ch.depthMesh.renderOrder = 12; });
    let si = 0; for (const c of ctx.kit.CS.value) c.set(0, -100, 0, 0);
    for (const [id, ch] of Object.entries(chars)) { const r = ch.update(f, camera, keyPos); stats[id] = r.stats;
      for (const sp of r.spheres) if (si < ctx.kit.CS.value.length) ctx.kit.CS.value[si++].set(...sp); }
    for (const [id, cr] of Object.entries(creatures)) { const r = cr.update(f, camera); stats[id] = r.stats; }
  }
  return { camera, setFrame, chars, creatures, objs, stats, T, fx, camAt };
}
