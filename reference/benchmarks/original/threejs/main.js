// Pipeline B: Three.js build of the shared scene (same buffers, textures, animation, camera, particles).
import * as THREE from './node_modules/three/build/three.module.js';

const SH = '../shared/';
const W = 720, H = 1280;
window.BENCH = { ready: false };

async function init() {
  const t0 = performance.now();
  const sd = await (await fetch(SH + 'scene.json')).json();
  const gb = await (await fetch(SH + 'geom.bin')).arrayBuffer();
  const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(1); renderer.setSize(W, H);
  renderer.toneMapping = THREE.AgXToneMapping; renderer.toneMappingExposure = 1.0;
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  document.body.appendChild(renderer.domElement);
  const gl = renderer.getContext();

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(...sd.world.color);
  const root = new THREE.Group(); root.rotation.x = -Math.PI / 2; scene.add(root);   // Z-up data -> Y-up world

  const geoms = sd.meshes.map(m => {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(gb, m.pos[0], m.pos[1] / 4), 3));
    g.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(gb, m.nrm[0], m.nrm[1] / 4), 3));
    g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(gb, m.uv[0], m.uv[1] / 4), 2));
    g.setIndex(new THREE.BufferAttribute(new Uint32Array(gb, m.idx[0], m.idx[1] / 4), 1));
    return g;
  });

  const loader = new THREE.TextureLoader();
  const texCache = {};
  const tex = (name, rep) => {
    const t = loader.load(SH + 'textures/' + name);
    t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(rep, rep);
    t.anisotropy = renderer.capabilities.getMaxAnisotropy();
    return t;
  };
  const KEY = new THREE.Vector3(...sd.key_dir).normalize();
  const mats = {};
  for (const [n, d] of Object.entries(sd.materials)) {
    const col = new THREE.Color(...d.color);
    const map = d.tex ? tex(d.tex, d.uvscale || 1) : null;
    let m;
    if (d.kind === 'pbr') m = new THREE.MeshStandardMaterial({ color: col, map, roughness: d.rough ?? 0.5, metalness: d.metal ?? 0 });
    else if (d.kind === 'glass') m = new THREE.MeshPhysicalMaterial({ color: col, roughness: d.rough, metalness: 0, transmission: 1, ior: d.ior, thickness: 0.01, transparent: false });
    else if (d.kind === 'emit') { m = new THREE.MeshBasicMaterial({ color: col.clone().multiplyScalar(d.strength), map }); }
    else if (d.kind === 'emit_alpha') {
      // Three.js transmission only refracts opaque objects, so rain/dust behind glass must be opaque to be visible at all;
      // pre-multiplying by alpha keeps the same emitted energy as Blender's transparent/emission mix.
      m = n === 'beam' ? new THREE.MeshBasicMaterial({ color: col.clone().multiplyScalar(d.strength), transparent: true, opacity: d.alpha, depthWrite: false })
                       : new THREE.MeshBasicMaterial({ color: col.clone().multiplyScalar(d.strength * d.alpha) });
    }
    else if (d.kind === 'toon') {
      // band(dot(N_world_zup, key)) -> 3 flat tones; identical algorithm to the Blender node setup
      m = new THREE.ShaderMaterial({
        uniforms: { uCol: { value: col }, uKey: { value: KEY }, uB: { value: new THREE.Vector3(...d.bands) }, uS: { value: new THREE.Vector2(...d.steps) } },
        vertexShader: `varying vec3 vN; uniform mat4 uRootInv;
          void main(){ vN = normalize(mat3(modelMatrix) * normal); gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }`,
        fragmentShader: `varying vec3 vN; uniform vec3 uCol; uniform vec3 uKey; uniform vec3 uB; uniform vec2 uS;
          void main(){ vec3 nz = vec3(vN.x, -vN.z, vN.y);  // world Y-up -> data Z-up
            float d = dot(normalize(nz), uKey); float b = d < uS.x ? uB.x : (d < uS.y ? uB.y : uB.z);
            gl_FragColor = vec4(uCol * b, 1.0);
            #include <tonemapping_fragment>
            #include <colorspace_fragment>
          }`,
      });
      m.toneMapped = true;
    } else if (d.kind === 'outline') m = new THREE.MeshBasicMaterial({ color: col, side: THREE.BackSide });
    mats[n] = m;
  }

  const mat4 = l => new THREE.Matrix4().fromArray(l);
  const animated = [];
  for (const o of sd.objects) {
    for (const [key, mn] of [['mesh', o.mat], ['outline_mesh', 'outline']]) {
      if (o[key] === undefined) continue;
      const mesh = new THREE.Mesh(geoms[o[key]], mats[mn]);
      mesh.matrixAutoUpdate = false; mesh.matrix.copy(mat4(o.matrix));
      const noShadow = !o.cast_shadow || key === 'outline_mesh' || ['rain', 'dust', 'beam'].includes(mn);
      mesh.castShadow = !noShadow;
      mesh.receiveShadow = !['outline', 'rain', 'dust', 'beam', 'night', 'bulb'].includes(mn) && sd.materials[mn].kind !== 'toon';
      root.add(mesh);
      if (o.anim) animated.push([mesh, o.anim]);
    }
  }

  // lights: Blender watts -> candela with one shared conversion (W / 4pi * K); K fixed before the run
  const K = window.LIGHT_K || 1.0;
  for (const l of sd.lights) {
    const c = new THREE.Color(...l.color); const I = l.power / (4 * Math.PI) * K;
    let L;
    if (l.type === 'point') { L = new THREE.PointLight(c, I, 0, 2); }
    else { L = new THREE.SpotLight(c, I, 0, THREE.MathUtils.degToRad(l.angle) / 2, l.blend, 2);
           const tg = new THREE.Object3D(); tg.position.set(...l.target); root.add(tg); L.target = tg; }
    L.position.set(...l.pos); L.castShadow = l.shadow;
    if (l.shadow) { L.shadow.mapSize.set(l.type === 'point' ? 1024 : 2048, l.type === 'point' ? 1024 : 2048); L.shadow.bias = -0.0005; L.shadow.normalBias = 0.02; L.shadow.radius = 4; L.shadow.camera.near = 0.05; }
    root.add(L);
  }
  scene.add(new THREE.AmbientLight(new THREE.Color(...sd.world.color), Math.PI * sd.world.strength));

  // particles (instanced; same formulas as Blender)
  const sys = [];
  for (const [kind, mn] of [['rain', 'rain'], ['dust', 'dust']]) {
    const d = sd[kind]; const im = new THREE.InstancedMesh(geoms[d.mesh], mats[mn], d.count);
    im.frustumCulled = false; root.add(im); sys.push({ kind, d, im });
  }
  const dummy = new THREE.Matrix4();
  function updateParticles(f) {
    for (const { kind, d, im } of sys) {
      const b = d.box, lo = [b[0], b[2], b[4]], hi = [b[1], b[3], b[5]];
      for (let i = 0; i < d.count; i++) {
        const p = d.p[i]; let x, y, z;
        if (kind === 'rain') {
          const h = hi[2] - lo[2]; let zz = (p[2] * h - d.speed * d.v[i] * f) % h; if (zz < 0) zz += h;
          z = lo[2] + zz; x = lo[0] + p[0] * (hi[0] - lo[0]) - 0.25 * (z - lo[2]) * 0.05; y = lo[1] + p[1] * (hi[1] - lo[1]);
        } else {
          const ph = d.ph[i]; const bx = lo[0] + p[0] * (hi[0] - lo[0]), by = lo[1] + p[1] * (hi[1] - lo[1]), bz = lo[2] + p[2] * (hi[2] - lo[2]);
          const h = hi[2] - lo[2]; let zz = (bz - lo[2] + d.speed * f) % h; if (zz < 0) zz += h;
          x = bx + 0.06 * Math.sin(0.05 * f + ph[0]); y = by + 0.06 * Math.sin(0.05 * f + ph[1]); z = lo[2] + zz + 0.06 * Math.sin(0.05 * f + ph[2]);
        }
        dummy.makeTranslation(x, y, z); im.setMatrixAt(i, dummy);
      }
      im.instanceMatrix.needsUpdate = true;
    }
  }

  const camera = new THREE.PerspectiveCamera(sd.camera[0].vfov, W / H, 0.05, 50);
  const zup = v => new THREE.Vector3(v[0], v[2], -v[1]);
  function setFrame(f) {
    for (const [mesh, seq] of animated) mesh.matrix.fromArray(seq[f]);
    updateParticles(f);
    const c = sd.camera[f]; camera.fov = c.vfov; camera.updateProjectionMatrix();
    camera.position.copy(zup(c.pos)); camera.up.set(0, 1, 0); camera.lookAt(zup(c.target));
    scene.updateMatrixWorld(true);
  }

  // environment for metal/glass reflections: one cube capture of the room at init (static), like a baked probe
  await new Promise(r => { THREE.DefaultLoadingManager.onLoad = r; setTimeout(r, 15000); });
  setFrame(0);
  const crt = new THREE.WebGLCubeRenderTarget(256, { type: THREE.HalfFloatType });
  const cc = new THREE.CubeCamera(0.05, 50, crt); cc.position.copy(zup([0.0, 0.9, 1.3])); scene.add(cc);
  cc.update(renderer, scene);
  const pm = new THREE.PMREMGenerator(renderer); scene.environment = pm.fromCubemap(crt.texture).texture; scene.environmentIntensity = 1.0;
  renderer.compile(scene, camera);
  renderer.render(scene, camera);            // warm-up (shader compilation) counted as initialization
  const px = new Uint8Array(4); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px);

  window.BENCH = {
    ready: true, frames: sd.frames, initMs: performance.now() - t0,
    gl: { renderer: gl.getParameter(gl.RENDERER), version: gl.getParameter(gl.VERSION) },
    renderFrame(f) {
      const a = performance.now(); setFrame(f); const b = performance.now();
      renderer.render(scene, camera); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px);   // sync: GPU work finished
      const c = performance.now();
      return { update: b - a, render: c - b };
    },
    capture() { const a = performance.now(); const u = renderer.domElement.toDataURL('image/png'); return { ms: performance.now() - a, data: u }; },
    info() { return renderer.info.render; },
  };
}
init().catch(e => { window.BENCH = { ready: false, error: String(e && e.stack || e) }; });
