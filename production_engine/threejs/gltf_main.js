// glTF hybrid renderer (engine v2, 2026-11-29).
// Blender authors the set (static env.glb with a Cycles-baked sun-visibility + AO mask for the ground) and the performance
// (actors.glb: skinned library characters with retargeted animation + animated props on ONE global timeline).
// Three.js renders every frame with real-time sun shadows for everything that moves, PBR + HDRI image-based light,
// an analytic water surface, aerial haze, DOF, bloom and a per-mood display grade. No camera shake: cameras are smooth splines.
// URL: render_gltf.html?project=projects/video_003&shot=S01   (plan: <project>/storyboard/shots.json, Blender Z-up coordinates)
// Exposes window.PROD = { ready, error, frames, fps, W, H, renderFrame(f), capture() } for production_engine/rendering/render_shot.py.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { RGBELoader } from 'three/addons/loaders/RGBELoader.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { BokehPass } from 'three/addons/postprocessing/BokehPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';

window.PROD = { ready: false };
const B2T = (v) => new THREE.Vector3(v[0], v[2], -v[1]);          // Blender Z-up -> three Y-up

// ------------------------------------------------------------------ mood looks (display-referred grade; NO shake anywhere)
export const MOODS = {
  calm:     { exposure: 1.00, contrast: 1.02, sat: 1.00, tint: [1.00, 1.00, 1.00], lift: [0, 0, 0],            vignette: 0.18, grain: 0.012, bloom: 0.22, ca: 0.0 },
  cheerful: { exposure: 1.06, contrast: 1.04, sat: 1.10, tint: [1.03, 1.01, 0.96], lift: [0.005, 0.004, 0],   vignette: 0.12, grain: 0.010, bloom: 0.28, ca: 0.0 },
  serious:  { exposure: 0.96, contrast: 1.08, sat: 0.90, tint: [1.00, 0.99, 0.98], lift: [0, 0, 0.006],       vignette: 0.26, grain: 0.016, bloom: 0.20, ca: 0.0 },
  tension:  { exposure: 0.94, contrast: 1.12, sat: 0.82, tint: [1.02, 0.98, 0.93], lift: [0.004, 0.002, 0],   vignette: 0.32, grain: 0.020, bloom: 0.24, ca: 0.0015 },
  intense:  { exposure: 1.00, contrast: 1.16, sat: 0.92, tint: [1.06, 0.97, 0.88], lift: [0.006, 0.002, 0],   vignette: 0.34, grain: 0.022, bloom: 0.34, ca: 0.0025 },
  fight:    { exposure: 1.02, contrast: 1.20, sat: 0.86, tint: [1.07, 0.96, 0.86], lift: [0.008, 0.003, 0],   vignette: 0.36, grain: 0.024, bloom: 0.40, ca: 0.0030 },
  sad:      { exposure: 0.92, contrast: 0.98, sat: 0.70, tint: [0.95, 0.98, 1.04], lift: [0, 0.003, 0.010],   vignette: 0.30, grain: 0.016, bloom: 0.20, ca: 0.0 },
  mystery:  { exposure: 0.88, contrast: 1.10, sat: 0.80, tint: [0.96, 0.99, 1.04], lift: [0, 0.004, 0.010],   vignette: 0.36, grain: 0.018, bloom: 0.26, ca: 0.0010 },
  epic:     { exposure: 1.04, contrast: 1.12, sat: 1.02, tint: [1.05, 1.00, 0.92], lift: [0.004, 0.002, 0],   vignette: 0.24, grain: 0.014, bloom: 0.36, ca: 0.0 },
  horror:   { exposure: 0.84, contrast: 1.18, sat: 0.60, tint: [0.94, 1.00, 0.96], lift: [0, 0.006, 0.004],   vignette: 0.44, grain: 0.026, bloom: 0.18, ca: 0.0020 },
  wonder:   { exposure: 1.06, contrast: 1.02, sat: 1.12, tint: [1.00, 1.01, 1.04], lift: [0.002, 0.004, 0.008], vignette: 0.14, grain: 0.010, bloom: 0.40, ca: 0.0 },
};

const GradeShader = {
  uniforms: { tDiffuse: { value: null }, uContrast: { value: 1 }, uSat: { value: 1 }, uTint: { value: new THREE.Vector3(1, 1, 1) },
    uLift: { value: new THREE.Vector3() }, uVignette: { value: 0.2 }, uGrain: { value: 0.01 }, uCA: { value: 0 }, uSeed: { value: 0 },
    uAspect: { value: 9 / 16 }, uFade: { value: 1 } },
  vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
  fragmentShader: `uniform sampler2D tDiffuse; uniform float uContrast, uSat, uVignette, uGrain, uCA, uSeed, uAspect, uFade; uniform vec3 uTint, uLift; varying vec2 vUv;
    float h(vec2 p){ return fract(sin(dot(p, vec2(12.9898, 78.233)) + uSeed) * 43758.5453); }
    void main(){
      vec2 d = vUv - 0.5; vec3 c;
      if (uCA > 0.0) { vec2 o = d * uCA; c = vec3(texture2D(tDiffuse, vUv + o).r, texture2D(tDiffuse, vUv).g, texture2D(tDiffuse, vUv - o).b); }
      else c = texture2D(tDiffuse, vUv).rgb;
      c = c * uTint;
      c = (c - 0.5) * uContrast + 0.5;
      float l = dot(c, vec3(0.2126, 0.7152, 0.0722)); c = mix(vec3(l), c, uSat);
      c = c + uLift * (1.0 - c);
      vec2 dv = d * vec2(uAspect, 1.0) * 1.6; c *= 1.0 - uVignette * smoothstep(0.35, 1.05, dot(dv, dv) * 1.6);
      c += (h(vUv * 1000.0) - 0.5) * uGrain;
      gl_FragColor = vec4(clamp(c, 0.0, 1.0) * uFade, 1.0);
    }`,
};

// ------------------------------------------------------------------ helpers
function tileableWaterNormals(N = 256, seed = 3) {
  // height = sum of random waves with integer wavenumbers (tiles exactly); RGB = normal, A = foam/turbulence noise
  let s = seed; const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647;
  const waves = []; for (let i = 0; i < 48; i++) { const kx = Math.round((rnd() * 2 - 1) * (2 + i * 0.5)), ky = Math.round((rnd() * 2 - 1) * (2 + i * 0.5)); if (!kx && !ky) continue; waves.push([kx, ky, 1 / Math.pow(Math.hypot(kx, ky), 1.35), rnd() * 6.283]); }
  const H = new Float32Array(N * N);
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { let h = 0; for (const [kx, ky, a, p] of waves) h += a * Math.sin(6.2832 * (kx * x + ky * y) / N + p); H[y * N + x] = h; }
  const data = new Uint8Array(N * N * 4), sc = 2.2;
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
    const dx = (H[y * N + (x + 1) % N] - H[y * N + (x - 1 + N) % N]) * sc, dy = (H[((y + 1) % N) * N + x] - H[((y - 1 + N) % N) * N + x]) * sc;
    const l = Math.hypot(dx, dy, 1), i = (y * N + x) * 4;
    data[i] = (-dx / l * 0.5 + 0.5) * 255; data[i + 1] = (-dy / l * 0.5 + 0.5) * 255; data[i + 2] = (1 / l * 0.5 + 0.5) * 255;
    data[i + 3] = Math.max(0, Math.min(255, (H[y * N + x] * 0.35 + 0.5) * 255));
  }
  const t = new THREE.DataTexture(data, N, N, THREE.RGBAFormat); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter;
  t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.needsUpdate = true; return t;
}

function catmull(keys, t, field) {
  // time-parametrised Catmull-Rom (zero velocity at the first/last key = ease in/out); keys sorted by t
  if (t <= keys[0].t) return keys[0][field].clone(); const n = keys.length; if (t >= keys[n - 1].t) return keys[n - 1][field].clone();
  let i = 0; while (keys[i + 1].t < t) i++;
  const k0 = keys[Math.max(0, i - 1)], k1 = keys[i], k2 = keys[i + 1], k3 = keys[Math.min(n - 1, i + 2)];
  const h = k2.t - k1.t, u = (t - k1.t) / h;
  const tan = (a, b, c, first, last) => (first || last) ? new THREE.Vector3() : c[field].clone().sub(a[field]).multiplyScalar(h / (c.t - a.t));
  const m1 = tan(k0, k1, k2, i === 0, false), m2 = tan(k1, k2, k3, false, i + 1 === n - 1);
  const u2 = u * u, u3 = u2 * u;
  return k1[field].clone().multiplyScalar(2 * u3 - 3 * u2 + 1).add(m1.multiplyScalar(u3 - 2 * u2 + u)).add(k2[field].clone().multiplyScalar(-2 * u3 + 3 * u2)).add(m2.multiplyScalar(u3 - u2));
}

async function loadTex(url, srgb, repeat = true) {
  const t = await new THREE.TextureLoader().loadAsync(url); if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  if (repeat) t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 4; return t;
}

// ------------------------------------------------------------------ main
async function init() {
  const T0 = performance.now(); const T = {};
  const Q = new URLSearchParams(location.search); const proj = '/' + Q.get('project').replace(/^\/+|\/+$/g, '') + '/';
  const plan = await (await fetch(proj + 'storyboard/shots.json', { cache: 'no-store' })).json();
  const shot = plan.shots.find(s => s.id === Q.get('shot')); if (!shot) throw new Error('shot not found ' + Q.get('shot'));
  const fps = plan.fps || 30, W = plan.width || 720, H = plan.height || 1280;
  const frames = Math.round((shot.end - shot.start) * fps) + (+Q.get('tail') || 0);
  const R = (p) => proj + p;
  const meta = await (await fetch(R(plan.set_meta))).json();

  const canvas = document.createElement('canvas'); canvas.width = W; canvas.height = H; document.body.appendChild(canvas);
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(1); renderer.setSize(W, H, false);
  renderer.toneMapping = THREE.AgXToneMapping; renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  const scene = new THREE.Scene();

  // ---- sky: HDRI background (with the sun disk) + sun-clamped copy for image-based light; sun = directional light
  let t1 = performance.now();
  const hdr = await new RGBELoader().setDataType(THREE.FloatType).loadAsync(R(plan.sky));
  hdr.mapping = THREE.EquirectangularReflectionMapping;
  const { width: hw, height: hh, data: hd } = hdr.image;
  let best = 0, bi = 0; for (let i = 0; i < hw * hh; i++) { const l = hd[i * 4] + hd[i * 4 + 1] + hd[i * 4 + 2]; if (l > best) { best = l; bi = i; } }
  const sx = bi % hw, sy = Math.floor(bi / hw); const su = (sx + 0.5) / hw, sv = 1 - (sy + 0.5) / hh;
  const phi = (su - 0.5) * 2 * Math.PI, el = (sv - 0.5) * Math.PI;
  const sunH = new THREE.Vector3(Math.cos(phi) * Math.cos(el), Math.sin(el), Math.sin(phi) * Math.cos(el));
  const want = B2T(meta.sun_dir_blender).normalize();
  const rotY = Math.atan2(want.x, want.z) - Math.atan2(sunH.x, sunH.z);
  const sunDir = sunH.clone().applyAxisAngle(new THREE.Vector3(0, 1, 0), rotY).normalize();
  // irradiance of the sun disk + clamp it out of the IBL copy
  const clampL = plan.sky_clamp || 40; let Esun = new THREE.Vector3();
  const envData = new Float32Array(hd.length);
  for (let i = 0; i < hw * hh; i++) {
    const r = hd[i * 4], g = hd[i * 4 + 1], b = hd[i * 4 + 2], m = Math.max(r, g, b);
    if (m > clampL) {
      const y = Math.floor(i / hw), v = 1 - (y + 0.5) / hh, dOm = (2 * Math.PI / hw) * (Math.PI / hh) * Math.cos((v - 0.5) * Math.PI);
      Esun.x += (r - r * clampL / m) * dOm; Esun.y += (g - g * clampL / m) * dOm; Esun.z += (b - b * clampL / m) * dOm;
      envData[i * 4] = r * clampL / m; envData[i * 4 + 1] = g * clampL / m; envData[i * 4 + 2] = b * clampL / m;
    } else { envData[i * 4] = r; envData[i * 4 + 1] = g; envData[i * 4 + 2] = b; }
    envData[i * 4 + 3] = 1;
  }
  const envTex = new THREE.DataTexture(envData, hw, hh, THREE.RGBAFormat, THREE.FloatType); envTex.mapping = THREE.EquirectangularReflectionMapping;
  envTex.flipY = hdr.flipY; envTex.magFilter = envTex.minFilter = THREE.LinearFilter; envTex.needsUpdate = true;
  const pmrem = new THREE.PMREMGenerator(renderer);
  const envRT = pmrem.fromEquirectangular(envTex); envTex.dispose();
  scene.background = hdr; scene.environment = envRT.texture;
  scene.backgroundRotation.set(0, rotY, 0); scene.environmentRotation.set(0, rotY, 0);
  scene.backgroundIntensity = plan.sky_intensity ?? 1.0; scene.environmentIntensity = plan.env_intensity ?? 1.0;
  const sunE = Math.max(Esun.x, Esun.y, Esun.z);
  const sun = new THREE.DirectionalLight(new THREE.Color(Esun.x / sunE, Esun.y / sunE, Esun.z / sunE), sunE * (plan.sun_scale ?? 1.0));
  scene.add(sun, sun.target);
  sun.castShadow = true; const smap = shot.shadow_map || plan.shadow_map || 2048; sun.shadow.mapSize.set(smap, smap);
  sun.shadow.bias = -0.0003; sun.shadow.normalBias = 0.025; sun.shadow.radius = 3;
  T.sky = performance.now() - t1;
  const haze = new THREE.Color(...(plan.haze_color || [0.62, 0.66, 0.72]));
  scene.fog = new THREE.FogExp2(haze, plan.haze_density ?? 0.0011);

  // ---- static set
  t1 = performance.now();
  const loader = new GLTFLoader();
  const env = await loader.loadAsync(R(plan.env)); scene.add(env.scene);
  const ext = meta.terrain_extent, hr = meta.heightmap_range;
  const heightTex = await loadTex(R(plan.heightmap), false, false); heightTex.minFilter = heightTex.magFilter = THREE.LinearFilter;
  const maskTex = await loadTex(R(plan.terrain_mask), false, false); maskTex.minFilter = THREE.LinearMipmapLinearFilter;
  const sandDry = { d: await loadTex(R(plan.sand.dry + '_diff_2k.jpg'), true), n: await loadTex(R(plan.sand.dry + '_nor_gl_2k.jpg')), a: await loadTex(R(plan.sand.dry + '_arm_2k.jpg')) };
  const sandWet = { d: await loadTex(R(plan.sand.wet + '_diff_2k.jpg'), true), n: await loadTex(R(plan.sand.wet + '_nor_gl_2k.jpg')), a: await loadTex(R(plan.sand.wet + '_arm_2k.jpg')) };
  const SET_U = { uExt: { value: new THREE.Vector4(...ext) }, uHeight: { value: heightTex }, uHR: { value: new THREE.Vector2(...hr) }, uTime: { value: 0 } };
  let stats = { meshes: 0, tris: 0, instanced: 0 };
  env.scene.traverse(o => {
    if (!o.isMesh) return; stats.meshes++;
    const tri = (o.geometry.index ? o.geometry.index.count : o.geometry.attributes.position.count) / 3; stats.tris += tri * (o.isInstancedMesh ? o.count : 1); if (o.isInstancedMesh) stats.instanced++;
    const nm = (o.name + ' ' + (o.parent ? o.parent.name : '')).toUpperCase();
    o.receiveShadow = true; o.castShadow = !nm.includes('FAR_') && !nm.includes('TERRAIN');
    if (nm.includes('FAR_')) { o.material.envMapIntensity = 0.6; }
    if (o.material && o.material.alphaTest > 0) { o.material.side = THREE.DoubleSide; o.material.alphaToCoverage = true; }
    if (o.material && o.material.isMeshPhysicalMaterial) {          // library foliage uses transmission: plain PBR is enough here and cheaper
      const m = o.material, s = new THREE.MeshStandardMaterial();
      for (const k of ['name', 'map', 'normalMap', 'normalScale', 'roughnessMap', 'metalnessMap', 'aoMap', 'alphaMap', 'emissiveMap', 'color', 'roughness', 'metalness', 'emissive', 'alphaTest', 'transparent', 'side', 'opacity', 'vertexColors']) if (m[k] !== undefined) s[k] = (m[k] && m[k].clone && !m[k].isTexture) ? m[k].clone() : m[k];
      o.material = s;
    }
    if (nm.includes('TERRAIN')) o.material = terrainMaterial(SET_U, maskTex, sandDry, sandWet, plan.sand.dry_tint);
    else antiTwinkle(o.material, o.material.alphaTest > 0 ? 0.6 : 0.45, 0.5);
  });
  T.env = performance.now() - t1;

  // ---- water (analytic surface; depth from the island heightmap)
  const waterN = tileableWaterNormals();
  const water = new THREE.Mesh(new THREE.PlaneGeometry(6000, 6000, 1, 1).rotateX(-Math.PI / 2), waterMaterial(SET_U, waterN));
  water.receiveShadow = true; water.renderOrder = 2; scene.add(water);

  // ---- actors (skinned characters + animated props, one global timeline)
  t1 = performance.now();
  let mixer = null, actors = null;
  if (plan.actors) {
    actors = await loader.loadAsync(R(plan.actors)); scene.add(actors.scene);
    actors.scene.traverse(o => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; o.frustumCulled = false; if (o.material.alphaTest > 0) o.material.side = THREE.DoubleSide;
      if (o.material.isMeshPhysicalMaterial && o.material.transmission > 0) o.material.transmission = 0;
      antiTwinkle(o.material, 0.38, 0.6);
      if (/hair/i.test(o.material.name) && o.material.map) { o.material.transparent = false; o.material.alphaTest = 0.35; o.material.alphaToCoverage = true; o.material.depthWrite = true; o.material.side = THREE.DoubleSide; } } });
    mixer = new THREE.AnimationMixer(actors.scene);
    for (const clip of actors.animations) mixer.clipAction(clip).play();
  }
  T.actors = performance.now() - t1;
  for (const n of shot.hide || []) { const o = scene.getObjectByName(n); if (o) o.visible = false; }

  // ---- camera
  const cam = new THREE.PerspectiveCamera(40, W / H, 0.05, 8000);
  const ck = shot.cam.keys.map(k => ({ t: k.t, pos: B2T(k.pos), tgt: B2T(k.tgt), fov: new THREE.Vector3(k.fov || shot.cam.fov || 40, 0, 0), roll: new THREE.Vector3(k.roll || 0, 0, 0) }));
  const lockCam = Q.get('lockcam') === '1';                       // QA: freeze the camera to isolate true flicker from motion
  const camAt = (t) => { if (lockCam) t = 0; return { pos: catmull(ck, t, 'pos'), tgt: catmull(ck, t, 'tgt'), fov: catmull(ck, t, 'fov').x, roll: catmull(ck, t, 'roll').x }; };

  // ---- post
  const rt = new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType, samples: plan.msaa ?? 4 });
  const composer = new EffectComposer(renderer, rt); composer.setPixelRatio(1); composer.setSize(W, H);
  composer.addPass(new RenderPass(scene, cam));
  const dofCfg = shot.dof === false ? null : Object.assign({ fstop: 2.8 }, plan.dof || {}, shot.dof || {});
  let bokeh = null;
  if (dofCfg) { bokeh = new BokehPass(scene, cam, { focus: 10, aperture: 0.0002, maxblur: 0.008 }); composer.addPass(bokeh); }
  const mood = Object.assign({}, MOODS[shot.mood || 'calm'] || MOODS.calm, shot.look || {});
  const gl0 = plan.global_look || {}; mood.sat *= gl0.sat ?? 1; mood.contrast *= gl0.contrast ?? 1; mood.vignette *= gl0.vignette ?? 1;
  const bloom = new UnrealBloomPass(new THREE.Vector2(W / 2, H / 2), mood.bloom, 0.55, plan.bloom_threshold ?? 2.6); composer.addPass(bloom);
  composer.addPass(new OutputPass());
  const grade = new ShaderPass(GradeShader); composer.addPass(grade);
  const G = grade.uniforms; G.uContrast.value = mood.contrast; G.uSat.value = mood.sat; G.uTint.value.set(...mood.tint); G.uLift.value.set(...mood.lift);
  G.uVignette.value = mood.vignette; G.uGrain.value = plan.grain ?? 0.0; G.uCA.value = mood.ca; G.uAspect.value = W / H;
  const expBase = (plan.exposure ?? 1.0) * (mood.exposure ?? 1);

  // shadow frustum: ONE fixed centre per shot, snapped to the shadow-map texel grid (no per-frame movement -> no shadow crawl/flicker)
  const shadowCenter = (() => {
    const c0 = shot.shadow ? B2T(shot.shadow.c) : camAt((shot.end - shot.start) / 2).tgt.clone();
    const r = shot.shadow ? shot.shadow.r : 14, texel = 2 * r / smap;
    const z = sunDir.clone(), x = new THREE.Vector3(0, 1, 0).cross(z).normalize(), y = z.clone().cross(x);
    const px = Math.round(c0.dot(x) / texel) * texel, py = Math.round(c0.dot(y) / texel) * texel, pz = c0.dot(z);
    return x.multiplyScalar(px).add(y.multiplyScalar(py)).add(z.multiplyScalar(pz));
  })();
  function setFrame(f) {
    const t = f / fps, tg = shot.start + t;
    if (mixer) mixer.setTime(tg);
    SET_U.uTime.value = tg;
    const c = camAt(t); cam.position.copy(c.pos); cam.up.set(0, 1, 0); cam.lookAt(c.tgt); if (c.roll) cam.rotateZ(c.roll * Math.PI / 180);
    cam.fov = c.fov; cam.updateProjectionMatrix(); cam.updateMatrixWorld();
    // shadow frustum follows the action (static ground shadows are baked, so it only needs to cover what moves)
    const r = shot.shadow ? shot.shadow.r : 14;
    sun.target.position.copy(shadowCenter); sun.position.copy(shadowCenter).addScaledVector(sunDir, 120); sun.target.updateMatrixWorld(); sun.updateMatrixWorld();
    const sc = sun.shadow.camera; sc.left = -r; sc.right = r; sc.top = r; sc.bottom = -r; sc.near = 60; sc.far = 190; sc.updateProjectionMatrix();
    if (bokeh) {
      const fd = dofCfg.focus_dist ?? (dofCfg.focus ? cam.position.distanceTo(B2T(dofCfg.focus)) : cam.position.distanceTo(c.tgt));
      const fl = 0.5 * 24 / Math.tan(cam.fov * Math.PI / 360);   // mm, vertical sensor 24 mm
      bokeh.uniforms.focus.value = fd;
      bokeh.uniforms.aperture.value = (fl / 1000) / dofCfg.fstop * (dofCfg.strength ?? 1) * 0.35;
      bokeh.uniforms.maxblur.value = dofCfg.maxblur ?? 0.012;
    }
    renderer.toneMappingExposure = expBase * (shot.exposure ?? 1);
    G.uSeed.value = 0.0;
    const fadeIn = shot.fade_in ? Math.min(1, t / shot.fade_in) : 1, fadeOut = shot.fade_out ? Math.min(1, (shot.end - shot.start - t) / shot.fade_out) : 1;
    G.uFade.value = Math.min(fadeIn, fadeOut);
  }
  const MB = Math.max(1, +(Q.get('mb') ?? shot.motion_blur ?? plan.motion_blur ?? 1)), SHUTTER = plan.shutter ?? 0.5;   // per-shot override: slow shots render 1 sub-frame
  composer.renderToScreen = MB === 1;
  const accRT = new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType });
  const quad = (mat) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), mat); const sc = new THREE.Scene(); sc.add(m); return sc; };
  const addMat = new THREE.ShaderMaterial({ uniforms: { t: { value: null }, w: { value: 1 } }, transparent: true, blending: THREE.AdditiveBlending, depthTest: false, depthWrite: false,
    vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }',
    fragmentShader: 'uniform sampler2D t; uniform float w; varying vec2 vUv; void main(){ gl_FragColor = vec4(texture2D(t, vUv).rgb * w, 1.0); }' });
  const outMat = new THREE.ShaderMaterial({ uniforms: { t: { value: accRT.texture } }, depthTest: false, depthWrite: false,
    vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }',
    fragmentShader: 'uniform sampler2D t; varying vec2 vUv; void main(){ gl_FragColor = vec4(texture2D(t, vUv).rgb, 1.0); }' });
  const addScene = quad(addMat), outScene = quad(outMat), qcam = new THREE.Camera();
  function renderFrameMB(f) {
    if (MB === 1) { setFrame(f); composer.render(); return; }
    renderer.setRenderTarget(accRT); renderer.setClearColor(0x000000, 1); renderer.clear(); renderer.setRenderTarget(null);
    for (let k = 0; k < MB; k++) {
      // clamp sub-frames to the shot: shot boundaries are cuts where positions jump (teleports), a sub-frame before the cut
      // would ghost the previous position into the first frame
      setFrame(Math.min(Math.max(f + ((k + 0.5) / MB - 0.5) * SHUTTER, 0), frames - 1));
      composer.render();
      addMat.uniforms.t.value = composer.readBuffer.texture; addMat.uniforms.w.value = 1 / MB;
      const tm = renderer.toneMapping; renderer.toneMapping = THREE.NoToneMapping;
      renderer.setRenderTarget(accRT); renderer.autoClear = false; renderer.render(addScene, qcam); renderer.autoClear = true;
      renderer.toneMapping = tm;
    }
    const tm = renderer.toneMapping; renderer.toneMapping = THREE.NoToneMapping; const cs = renderer.outputColorSpace;
    renderer.outputColorSpace = THREE.LinearSRGBColorSpace;           // the composer output is already display-referred
    renderer.setRenderTarget(null); renderer.render(outScene, qcam); renderer.toneMapping = tm; renderer.outputColorSpace = cs;
  }
  t1 = performance.now(); setFrame(0); renderer.compile(scene, cam); renderFrameMB(0); T.compile = performance.now() - t1;
  const gl = renderer.getContext(); const dbg = gl.getExtension('WEBGL_debug_renderer_info');
  window.PROD = { ready: true, frames, fps, W, H, shot: shot.id, initMs: performance.now() - T0, initStages: T, envStats: stats,
    gl: { renderer: dbg ? gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : 'n/a' }, charFix: {}, audit: {}, sun: { dir: sunDir.toArray(), E: Esun.toArray(), rotY },
    renderFrame(f) { const a = performance.now(); const b = performance.now(); renderFrameMB(f); gl.finish(); return { update: b - a, render: performance.now() - b, stages: {}, chars: {} }; },
    capture() { const a = performance.now(); const d = canvas.toDataURL('image/png'); return { ms: performance.now() - a, data: d }; },
    camera(f) { const c = camAt(f / fps); return { pos: c.pos.toArray(), target: c.tgt.toArray(), fov: c.fov }; } };
}

// ------------------------------------------------------------------ terrain: dry/wet sand blend, anti-tiling, baked sun visibility + AO
// specular anti-aliasing: tiny lacquer/metal highlights and fine normal detail twinkle frame to frame on a 720p raster.
// Floor the roughness and soften normal maps on small-scale surfaces (characters, props, foliage).
function antiTwinkle(m, rmin = 0.38, nscale = 0.6) {
  if (!m || m.userData.at) return; m.userData.at = true;
  if (m.normalScale) m.normalScale.multiplyScalar(nscale);
  const prev = m.onBeforeCompile;
  m.onBeforeCompile = (s, r) => { if (prev) prev(s, r);
    s.fragmentShader = s.fragmentShader.replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
      roughnessFactor = max(roughnessFactor, ${rmin.toFixed(3)});`); };
  m.customProgramCacheKey = () => 'at' + rmin + nscale; m.needsUpdate = true;
}
export { antiTwinkle };

function terrainMaterial(U, mask, dry, wet, dryTint) {
  const m = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 1, metalness: 0 });
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, U, { uDryTint: { value: new THREE.Vector3(...(dryTint || [1, 1, 1])) }, tMask: { value: mask }, tDD: { value: dry.d }, tDN: { value: dry.n }, tDA: { value: dry.a }, tWD: { value: wet.d }, tWN: { value: wet.n }, tWA: { value: wet.a } });
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWP; varying vec3 vNW;')
      .replace('#include <worldpos_vertex>', '#include <worldpos_vertex>\nvWP = (modelMatrix * vec4(transformed, 1.0)).xyz; vNW = normalize(mat3(modelMatrix) * objectNormal);');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
      varying vec3 vWP; varying vec3 vNW; uniform sampler2D tMask, tDD, tDN, tDA, tWD, tWN, tWA; uniform vec4 uExt; uniform float uTime; uniform vec3 uDryTint;
      float vn(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.0-2.0*f);
        float a = fract(sin(dot(i, vec2(127.1,311.7)))*43758.5), b = fract(sin(dot(i+vec2(1,0), vec2(127.1,311.7)))*43758.5),
              c = fract(sin(dot(i+vec2(0,1), vec2(127.1,311.7)))*43758.5), d = fract(sin(dot(i+vec2(1,1), vec2(127.1,311.7)))*43758.5);
        return mix(mix(a,b,f.x), mix(c,d,f.x), f.y); }
      vec4 tri2(sampler2D t, vec2 p, float k){ vec2 q = mat2(0.8,-0.6,0.6,0.8) * p * 0.61 + 0.37; return mix(texture2D(t, p), texture2D(t, q), k); }
      float bakedVis = 1.0; float bakedAO = 1.0;`)
      .replace('#include <map_fragment>', `
      vec2 bxy = vec2(vWP.x, -vWP.z); float hgt = vWP.y;
      vec2 muv = (bxy - uExt.xz) / (uExt.yw - uExt.xz); vec4 mk = texture2D(tMask, muv); bakedVis = mk.r; bakedAO = mix(1.0, mk.g, 0.85);
      float k = smoothstep(0.3, 0.7, vn(bxy * 0.09));
      vec2 tuv = bxy / 2.4;
      float wet = 1.0 - smoothstep(0.02, 0.42 + 0.08 * vn(bxy * 0.5), hgt);
      vec3 cd = tri2(tDD, tuv, k).rgb, cw = tri2(tWD, tuv * 1.15, k).rgb;
      vec3 col = mix(cd * uDryTint, cw * 0.78, wet);
      float macro = vn(bxy * 0.035) * 0.5 + vn(bxy * 0.21) * 0.5; col *= 0.86 + 0.24 * macro;
      float dune = smoothstep(1.3, 2.8, hgt) * smoothstep(0.35, 0.75, vn(bxy * 0.17));
      col = mix(col, col * vec3(0.62, 0.66, 0.42), dune * 0.55);
      float under = smoothstep(0.0, 1.8, -hgt); col *= mix(vec3(1.0), vec3(0.42, 0.62, 0.66), under);
      diffuseColor.rgb *= col;`)
      .replace('#include <roughnessmap_fragment>', `vec4 ad = tri2(tDA, tuv, k), aw = tri2(tWA, tuv * 1.15, k);
      float roughnessFactor = mix(ad.g, 0.28, wet); bakedAO *= mix(ad.r, aw.r, wet);`)
      .replace('#include <normal_fragment_maps>', `{
        vec3 nd = tri2(tDN, tuv, k).xyz * 2.0 - 1.0, nw = tri2(tWN, tuv * 1.15, k).xyz * 2.0 - 1.0; vec3 tn = normalize(mix(nd, nw, wet) * vec3(1.0, 1.0, 1.4));
        vec3 N = normalize(vNW), Tg = normalize(vec3(1.0, 0.0, 0.0) - N * N.x), Bg = cross(N, Tg);
        vec3 nW = normalize(Tg * tn.x + Bg * tn.y + N * tn.z); normal = normalize((viewMatrix * vec4(nW, 0.0)).xyz); }`)
      .replace('#include <lights_fragment_begin>', THREE.ShaderChunk.lights_fragment_begin.replace('getDirectionalLightInfo( directionalLight, directLight );', 'getDirectionalLightInfo( directionalLight, directLight ); directLight.color *= bakedVis;'))
      .replace('#include <aomap_fragment>', '#include <aomap_fragment>\nreflectedLight.indirectDiffuse *= bakedAO; reflectedLight.indirectSpecular *= bakedAO;');
  };
  return m;
}

// ------------------------------------------------------------------ water: depth-tinted, foam at the shoreline wash, wave normals, sun glints
function waterMaterial(U, nTex) {
  const m = new THREE.MeshPhysicalMaterial({ color: 0xffffff, roughness: 0.04, metalness: 0, transparent: true, ior: 1.333, specularIntensity: 1, envMapIntensity: 1.0 });
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, U, { tWN: { value: nTex } });
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWP;')
      .replace('#include <worldpos_vertex>', '#include <worldpos_vertex>\nvWP = (modelMatrix * vec4(transformed, 1.0)).xyz;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
      varying vec3 vWP; uniform sampler2D uHeight, tWN; uniform vec4 uExt; uniform vec2 uHR; uniform float uTime;
      float wDepth; float wFoam;`)
      .replace('#include <color_fragment>', `#include <color_fragment>
      vec2 bxy = vec2(vWP.x, -vWP.z);
      vec2 huv = (bxy - uExt.xz) / (uExt.yw - uExt.xz);
      float th = (huv.x < 0.0 || huv.y < 0.0 || huv.x > 1.0 || huv.y > 1.0) ? uHR.x : mix(uHR.x, uHR.y, texture2D(uHeight, huv).r);
      float wash = 0.045 * sin(uTime * 0.9 + bxy.x * 0.07) + 0.025 * sin(uTime * 1.7 + bxy.x * 0.19 + 1.3);
      wDepth = max(0.0, -th + wash);
      float fn = texture2D(tWN, bxy / 3.1 + vec2(uTime * 0.013, -uTime * 0.02)).a;
      wFoam = smoothstep(0.07, 0.0, wDepth) * smoothstep(0.45, 0.7, fn + 0.2 * smoothstep(0.03, 0.0, wDepth)) * 0.75;
      wFoam += 0.22 * smoothstep(0.35, 0.0, wDepth) * smoothstep(0.66, 0.78, fn);
      vec3 shallow = vec3(0.10, 0.42, 0.40), deep = vec3(0.010, 0.060, 0.085);
      diffuseColor.rgb = mix(shallow, deep, smoothstep(0.0, 4.0, wDepth));
      diffuseColor.a = mix(0.10, 0.94, smoothstep(0.0, 2.6, wDepth));
      diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.86, 0.88, 0.86), clamp(wFoam, 0.0, 1.0) * 0.85);
      diffuseColor.a = max(diffuseColor.a, clamp(wFoam, 0.0, 1.0) * 0.92);`)
      .replace('#include <roughnessmap_fragment>', `float roughnessFactor = mix(mix(0.09, 0.28, smoothstep(10.0, 250.0, length(vWP - cameraPosition))), 0.55, clamp(wFoam, 0.0, 1.0));`)
      .replace('#include <normal_fragment_maps>', `{
        float dist = length(vWP - cameraPosition);
        vec3 n1 = texture2D(tWN, bxy / 6.5 + vec2(uTime * 0.021, uTime * 0.011)).xyz * 2.0 - 1.0;
        vec3 n2 = texture2D(tWN, bxy / 2.1 + vec2(-uTime * 0.017, uTime * 0.034)).xyz * 2.0 - 1.0;
        vec3 n3 = texture2D(tWN, bxy / 29.0 + vec2(uTime * 0.006, -uTime * 0.004)).xyz * 2.0 - 1.0;
        vec3 tn = normalize(vec3(n1.xy + n2.xy * 0.6 + n3.xy * 1.2, n1.z * n2.z * n3.z));
        float st = mix(0.55, 0.12, smoothstep(20.0, 600.0, dist)) * mix(0.35, 1.0, smoothstep(0.0, 1.2, wDepth));
        tn.xy *= st; tn = normalize(tn);
        vec3 nW = normalize(vec3(tn.x, tn.z, -tn.y)); normal = normalize((viewMatrix * vec4(nW, 0.0)).xyz); }`)
      .replace('#include <opaque_fragment>', `
        float fres = pow(1.0 - clamp(dot(normalize(cameraPosition - vWP), vec3(0.0, 1.0, 0.0)), 0.0, 1.0), 5.0);
        diffuseColor.a = clamp(diffuseColor.a + fres * 0.8, 0.0, 1.0);
        #include <opaque_fragment>`);
  };
  return m;
}

init().catch(e => { window.PROD = { ready: false, error: String(e && e.stack || e) }; });
