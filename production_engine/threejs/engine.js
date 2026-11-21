// Hybrid production renderer (Three.js r170): stage (HDR pipeline + layered glass), Blender-baked environment loader, materials.
// Origin: hybrid office benchmark (reference/benchmarks/hybrid/src/main.js), generalised from one fixed scene to any envkit package.
import * as THREE from 'three';
import { GLTFLoader } from './node_modules/three/examples/jsm/loaders/GLTFLoader.js';

export const LAYERS = { SCENE: 0, GLASS: 1, AIR: 2, LIQ: 3, BACK: 4, CHAR: 5, PROXY: 7 };
export const RCFG = { shadowRadius: 2.5, bias: -0.0002, normalBias: 0.004, spotMap: 2048, pointMap: 1024, dirMap: 2048, lmI: Math.PI, specOccPow: 2,
  glassRefr: 0.012, solidRefr: 0.05, liqRefr: 0.18, liqTrans: 0.12, maxLights: 8, maxCS: 18 };
const B2T = v => new THREE.Vector3(v[0], v[2], -v[1]);
const lum = c => 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];

// ============================================================ stage
export function createStage(W, H) {
  const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(1); renderer.setSize(W, H);
  renderer.toneMapping = THREE.AgXToneMapping; renderer.toneMappingExposure = 1.0; renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap; renderer.shadowMap.autoUpdate = false;
  document.body.appendChild(renderer.domElement);
  const gl = renderer.getContext(); const px = new Uint8Array(4); const sync = () => gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px);
  const halfOK = renderer.extensions.has('EXT_color_buffer_float') || renderer.extensions.has('EXT_color_buffer_half_float');
  const HDR = halfOK ? THREE.HalfFloatType : THREE.UnsignedByteType;
  const grabA = new THREE.WebGLRenderTarget(W, H, { type: HDR, depthBuffer: true });
  const grabB = new THREE.WebGLRenderTarget(W, H, { type: HDR, depthBuffer: false });
  const hdrRT = new THREE.WebGLRenderTarget(W, H, { type: HDR, samples: 4, depthBuffer: true });
  const quadCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)); const quadScene = new THREE.Scene(); quadScene.add(quad);
  const vsq = 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }';
  const copyMat = new THREE.ShaderMaterial({ vertexShader: vsq, fragmentShader: 'uniform sampler2D tSrc; varying vec2 vUv; void main(){ gl_FragColor = texture2D(tSrc, vUv); }', uniforms: { tSrc: { value: null } }, depthTest: false, depthWrite: false });
  const outMat = new THREE.ShaderMaterial({ vertexShader: vsq, uniforms: { tSrc: { value: hdrRT.texture }, uVig: { value: 0.0 } }, depthTest: false, depthWrite: false, toneMapped: true,
    fragmentShader: `uniform sampler2D tSrc; uniform float uVig; varying vec2 vUv; void main(){ vec3 c = texture2D(tSrc, vUv).rgb;
      vec2 q = vUv - 0.5; c *= 1.0 - uVig * dot(q, q) * 2.2; gl_FragColor = vec4(c, 1.0);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
    }` });
  const GRAB_U = { uRes: { value: new THREE.Vector2(W, H) }, uRect: { value: new THREE.Vector4(0, 0, 1, 1) } };
  const ST = {};
  const bb = new THREE.Box3(), v3 = new THREE.Vector3();
  function glassRect(camera, objs) {
    let x0 = W, y0 = H, x1 = -1, y1 = -1;
    for (const m of objs) { if (!m.visible) continue; if (!m.geometry.boundingBox) m.geometry.computeBoundingBox(); bb.copy(m.geometry.boundingBox).applyMatrix4(m.matrixWorld);
      for (let i = 0; i < 8; i++) { v3.set(i & 1 ? bb.max.x : bb.min.x, i & 2 ? bb.max.y : bb.min.y, i & 4 ? bb.max.z : bb.min.z).project(camera); if (v3.z > 1) continue;
        const sx = (v3.x * 0.5 + 0.5) * W, sy = (v3.y * 0.5 + 0.5) * H; x0 = Math.min(x0, sx); x1 = Math.max(x1, sx); y0 = Math.min(y0, sy); y1 = Math.max(y1, sy); } }
    const M = 72; x0 = Math.max(0, Math.floor(x0 - M)); y0 = Math.max(0, Math.floor(y0 - M)); x1 = Math.min(W, Math.ceil(x1 + M)); y1 = Math.min(H, Math.ceil(y1 + M));
    return x1 > x0 && y1 > y0 ? [x0, y0, x1 - x0, y1 - y0] : null;
  }
  function render(scene, camera, glassObjs) {
    const tA = performance.now();
    renderer.shadowMap.needsUpdate = true;                                   // shadow maps exactly once per frame
    const r = glassObjs.length ? glassRect(camera, glassObjs) : null;
    if (r) {
      for (const rt of [grabA, grabB]) { rt.scissor.set(...r); rt.scissorTest = true; rt.viewport.set(0, 0, W, H); }
      GRAB_U.uRect.value.set((r[0] + 1) / W, (r[1] + 1) / H, (r[0] + r[2] - 1) / W, (r[1] + r[3] - 1) / H);
      camera.layers.set(LAYERS.SCENE); camera.layers.enable(LAYERS.CHAR); camera.layers.enable(LAYERS.PROXY);
      renderer.setRenderTarget(grabA); renderer.render(scene, camera);
      quad.material = copyMat; copyMat.uniforms.tSrc.value = grabA.texture; renderer.setRenderTarget(grabB); renderer.render(quadScene, quadCam);
      camera.layers.set(LAYERS.LIQ); camera.layers.enable(LAYERS.BACK);
      const ac = renderer.autoClear, bgc = scene.background; renderer.autoClear = false; scene.background = null;
      renderer.setRenderTarget(grabA); renderer.render(scene, camera); renderer.autoClear = ac; scene.background = bgc;
    }
    const tB = performance.now();
    camera.layers.enableAll(); camera.layers.disable(LAYERS.BACK);          // proxies stay enabled: r170 selects shadow casters by the MAIN camera's layers
    renderer.setRenderTarget(hdrRT); renderer.render(scene, camera);
    quad.material = outMat; renderer.setRenderTarget(null); renderer.render(quadScene, quadCam);
    sync();
    ST.grab = tB - tA; ST.main = performance.now() - tB; ST.grabPx = r ? r[2] * r[3] : 0;
    return ST;
  }
  return { renderer, gl, W, H, grabA, grabB, GRAB_U, render, sync, outMat, halfOK,
    capture: () => renderer.domElement.toDataURL('image/png'), info: () => { const x = gl.getExtension('WEBGL_debug_renderer_info'); return { renderer: x ? gl.getParameter(x.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER), vendor: x ? gl.getParameter(x.UNMASKED_VENDOR_WEBGL) : '', version: gl.getParameter(gl.VERSION), halfFloatRT: halfOK }; } };
}

// ============================================================ materials
export function createMaterialKit(stage) {
  const SC = THREE.ShaderChunk;
  const CS = { value: Array.from({ length: RCFG.maxCS }, () => new THREE.Vector4(0, -100, 0, 0)) };       // character contact spheres (shared)
  const SEL = { pt: { value: Array.from({ length: RCFG.maxLights }, () => new THREE.Vector4()) }, sp: { value: Array.from({ length: RCFG.maxLights }, () => new THREE.Vector4()) },
    dir: { value: Array.from({ length: RCFG.maxLights }, () => new THREE.Vector4()) } };
  const VV = { tex: { value: null }, min: { value: new THREE.Vector3() }, cell: { value: 1 }, dims: { value: new THREE.Vector3(1, 1, 1) } };
  const SM = { value: null };
  const HEAD = `varying vec3 vPVW; uniform sampler2D uSM; uniform vec4 uCS[${RCFG.maxCS}]; uniform vec3 uBoxMin; uniform vec3 uBoxMax; uniform vec3 uProbe;
    uniform vec4 uPtSel[${RCFG.maxLights}]; uniform vec4 uSpSel[${RCFG.maxLights}]; uniform vec4 uDirSel[${RCFG.maxLights}];
    uniform highp sampler3D uVV; uniform vec3 uVVmin; uniform float uVVcell; uniform vec3 uVVdims;
    vec4 hySM = vec4(1.0);
    float hyMask( vec4 s ) { return s.w > 0.5 ? dot( hySM.rgb, s.xyz ) : 1.0; }
    vec3 boxProj( vec3 wp, vec3 R ) { vec3 a = ( uBoxMax - wp ) / R, b = ( uBoxMin - wp ) / R; vec3 m = max( a, b ); float t = min( min( m.x, m.y ), m.z );
      return normalize( wp + R * t - uProbe ); }\n`;
  // hybridShader: box-projected env reflections, per-light baked shadow masks (lightmap UV or 3D visibility volume), lightmap-normalised
  // reflection occlusion, Blender AO specular occlusion, character contact occlusion.
  function hybridShader(s, mode, probe) {     // mode: 'lm' | 'vv' | 'none'
    s.defines = { ...(s.defines || {}), SPEC_OCC_POW: RCFG.specOccPow.toFixed(2) };
    Object.assign(s.uniforms, { uSM: SM, uCS: CS, uPtSel: SEL.pt, uSpSel: SEL.sp, uDirSel: SEL.dir, uVV: VV.tex, uVVmin: VV.min, uVVcell: VV.cell, uVVdims: VV.dims,
      uBoxMin: probe.boxMin, uBoxMax: probe.boxMax, uProbe: probe.pos });
    s.vertexShader = 'varying vec3 vPVW;\n' + s.vertexShader.replace('#include <project_vertex>', '#include <project_vertex>\n vPVW = ( modelMatrix * vec4( transformed, 1.0 ) ).xyz;');
    let f = s.fragmentShader;
    f = f.replace('#include <envmap_physical_pars_fragment>', SC.envmap_physical_pars_fragment.replace(
      'reflectVec = inverseTransformDirection( reflectVec, viewMatrix );', 'reflectVec = inverseTransformDirection( reflectVec, viewMatrix ); reflectVec = boxProj( vPVW, reflectVec );'));
    if (mode !== 'none') {
      const lb = SC.lights_fragment_begin; const iP = lb.indexOf('#if ( NUM_POINT_LIGHTS > 0 )'), iS = lb.indexOf('#if ( NUM_SPOT_LIGHTS > 0 )'), iD = lb.indexOf('#if ( NUM_DIR_LIGHTS > 0 )'), iR = lb.indexOf('#if ( NUM_RECT_AREA_LIGHTS > 0 )');
      const ins = (blk, arr) => blk.replace('RE_Direct( directLight', `directLight.color *= hyMask( ${arr}[ UNROLLED_LOOP_INDEX ] );\n\t\tRE_Direct( directLight`);
      const fetch = mode === 'lm' ? 'hySM = texture2D( uSM, vLightMapUv );\n'
        : '{ vec3 b = vec3( vPVW.x, -vPVW.z, vPVW.y ); hySM = vec4( texture( uVV, ( ( b - uVVmin ) / uVVcell + 0.5 ) / uVVdims ).rgb, 1.0 ); }\n';
      f = f.replace('#include <lights_fragment_begin>', fetch + lb.slice(0, iP) + ins(lb.slice(iP, iS), 'uPtSel') + ins(lb.slice(iS, iD), 'uSpSel') + ins(lb.slice(iD, iR), 'uDirSel') + lb.slice(iR));
    }
    if (mode === 'lm') f = f.replace('#include <lights_fragment_maps>', SC.lights_fragment_maps
      .replace('iblIrradiance += getIBLIrradiance( geometryNormal );', 'float lmOcc = mix( clamp( dot( lightMapIrradiance, vec3( 0.2126, 0.7152, 0.0722 ) ) / max( dot( getIBLIrradiance( geometryNormal ), vec3( 0.2126, 0.7152, 0.0722 ) ), 1e-4 ), 0.0, 1.0 ), 1.0, metalnessFactor );')
      .replace('radiance += getIBLRadiance( geometryViewDir, geometryNormal, material.roughness );', 'radiance += getIBLRadiance( geometryViewDir, geometryNormal, material.roughness ) * pow( lmOcc, SPEC_OCC_POW );'));
    f = f.replace('#include <aomap_fragment>', `{ vec3 wn = inverseTransformDirection( geometryNormal, viewMatrix ); float cao = 1.0;
        for ( int i = 0; i < ${RCFG.maxCS}; i ++ ) { vec3 dv = uCS[ i ].xyz - vPVW; float l = max( length( dv ), 1e-3 ); float r = uCS[ i ].w;
          cao *= 1.0 - clamp( r * r / ( l * l ) * max( dot( wn, dv / l ), 0.0 ), 0.0, 1.0 ); }
        reflectedLight.indirectDiffuse *= cao;
        #ifdef USE_LIGHTMAP
          { float dNV = saturate( dot( geometryNormal, geometryViewDir ) ); reflectedLight.indirectSpecular *= computeSpecularOcclusion( dNV, hySM.a, material.roughness ) * hySM.a; }
        #endif
        #if defined( USE_ENVMAP ) && defined( STANDARD )
          reflectedLight.indirectSpecular *= mix( 1.0, cao, 0.7 );
        #endif
      }
      #include <aomap_fragment>`);
    s.fragmentShader = HEAD + f;
  }
  const patch = (m, mode, probe) => { const prev = m.onBeforeCompile; m.onBeforeCompile = (s, r) => { if (prev && prev !== THREE.Material.prototype.onBeforeCompile) prev.call(m, s, r); hybridShader(s, mode, probe); };
    const pk = m.customProgramCacheKey.bind(m); m.customProgramCacheKey = () => pk() + 'hy' + mode; return m; };

  const { grabA, grabB, GRAB_U } = stage;
  function glassFront(rough, ior, refr, wall, sigma) {
    const m = new THREE.MeshPhysicalMaterial({ color: 0x000000, roughness: Math.max(rough, 0.03), metalness: 0, ior, specularIntensity: 1, envMapIntensity: 1 });
    m.onBeforeCompile = s => {
      Object.assign(s.uniforms, GRAB_U, { uGrab: { value: grabA.texture }, uRefr: { value: refr }, uWall: { value: wall }, uSig: { value: new THREE.Vector3(...sigma) } });
      s.fragmentShader = 'uniform sampler2D uGrab; uniform vec2 uRes; uniform vec4 uRect; uniform float uRefr; uniform float uWall; uniform vec3 uSig;\n' +
        s.fragmentShader.replace('#include <opaque_fragment>', `
        { float nv = saturate( dot( normal, geometryViewDir ) ); float fr = 0.04 + 0.96 * pow( 1.0 - nv, 5.0 );
          vec2 off = normal.xy * uRefr * ( 1.0 - nv * nv );
          vec3 bg = texture2D( uGrab, clamp( gl_FragCoord.xy / uRes - off, uRect.xy, uRect.zw ) ).rgb;
          vec3 Tw = exp( - uSig * uWall / max( nv, 0.06 ) );
          outgoingLight = bg * Tw * ( 1.0 - fr ) + outgoingLight; }
        #include <opaque_fragment>`);
    };
    m.customProgramCacheKey = () => 'glassFront'; return m;
  }
  function glassThin(rough, ior, side, base, tint) {
    const m = new THREE.MeshPhysicalMaterial({ color: 0x000000, roughness: Math.max(rough, 0.03), metalness: 0, ior, transparent: true, depthWrite: false, side, envMapIntensity: 1 });
    m.blending = THREE.CustomBlending; m.blendSrc = THREE.OneFactor; m.blendDst = THREE.OneMinusSrcAlphaFactor; m.blendSrcAlpha = THREE.OneFactor; m.blendDstAlpha = THREE.OneMinusSrcAlphaFactor;
    m.onBeforeCompile = s => { s.uniforms.uBase = { value: base }; s.uniforms.uTint = { value: new THREE.Color(...tint) };
      s.fragmentShader = 'uniform float uBase; uniform vec3 uTint;\n' + s.fragmentShader.replace('#include <opaque_fragment>', `
        { float nv = saturate( dot( normal, geometryViewDir ) ); float fr = 0.04 + 0.96 * pow( 1.0 - nv, 5.0 );
          float a = clamp( uBase + fr + 0.35 * pow( 1.0 - nv, 3.0 ), 0.0, 0.92 ); gl_FragColor = vec4( outgoingLight + a * uTint, a ); }`); };
    m.customProgramCacheKey = () => 'glassThin'; return m;
  }
  const TL = { uTLdir: { value: new THREE.Vector3(0, 1, 0) }, uTLrad: { value: new THREE.Vector3() } };
  function liquid(chord, depth, sigma, tint, scatter) {
    const m = new THREE.MeshPhysicalMaterial({ color: new THREE.Color(...scatter), roughness: 0.04, metalness: 0, ior: 1.33, envMapIntensity: 1 });
    m.onBeforeCompile = s => {
      Object.assign(s.uniforms, GRAB_U, TL, { uGrab: { value: grabB.texture }, uSig: { value: new THREE.Vector3(...sigma) }, uChord: { value: chord }, uDepth: { value: depth },
        uRS: { value: RCFG.liqRefr }, uTK: { value: RCFG.liqTrans }, uTint: { value: new THREE.Vector3(...tint) } });
      s.fragmentShader = 'uniform sampler2D uGrab; uniform vec2 uRes; uniform vec4 uRect; uniform vec3 uSig; uniform float uChord; uniform float uDepth; uniform float uRS; uniform float uTK; uniform vec3 uTLdir; uniform vec3 uTLrad; uniform vec3 uTint;\n' +
        s.fragmentShader.replace('#include <opaque_fragment>', `
        { float nv = saturate( dot( normal, geometryViewDir ) ); vec3 nW = ( vec4( normal, 0.0 ) * viewMatrix ).xyz; bool top = nW.y > 0.7;
          float path = top ? uDepth / max( nv, 0.25 ) : uChord * max( nv, 0.15 ); float fr = top ? 0.02 + 0.98 * pow( 1.0 - nv, 5.0 ) : 0.0;
          vec3 rd = refract( - geometryViewDir, normal, 1.0 / 1.33 ); vec2 off = ( rd.xy + geometryViewDir.xy ) * uRS;
          vec3 bg = texture2D( uGrab, clamp( gl_FragCoord.xy / uRes + off, uRect.xy, uRect.zw ) ).rgb;
          vec3 Tr = uTint * exp( - uSig * path ); vec3 Ld = normalize( ( viewMatrix * vec4( uTLdir, 0.0 ) ).xyz );
          float behind = pow( saturate( dot( Ld, - geometryViewDir ) * 0.5 + 0.5 ), 4.0 );
          outgoingLight = ( bg + uTK * uTLrad * behind ) * Tr * ( 1.0 - fr ) + outgoingLight; }
        #include <opaque_fragment>`);
    };
    m.customProgramCacheKey = () => 'liquid'; return m;
  }
  return { hybridShader, patch, glassFront, glassThin, liquid, CS, SEL, VV, SM, TL };
}

// ============================================================ environment package loader
export async function loadEnvironment(stage, kit, base, state = 'default') {
  const T = {}; const t0 = performance.now();
  const J = async u => (await fetch(base + u)).json();
  const B = async (u, Ty) => { const r = await fetch(base + u); if (!r.ok) throw new Error('missing ' + base + u); return new Ty(await r.arrayBuffer()); };
  const meta = await J('scene_meta.json'); const SB = `${state}/`;
  const bm = await J(SB + 'bake_meta.json');
  const lmData = await B(SB + 'lightmap.f16.bin', Uint16Array), smData = await B(SB + 'mask.u8.bin', Uint8Array);
  let vv = null; try { vv = { meta: await J(SB + 'visvol_meta.json'), data: await B(SB + 'visvol.u8.bin', Uint8Array) }; } catch (e) { vv = null; }
  const panos = {}; for (const p of meta.probes) panos[p.name] = await B(SB + `pano_${p.name}.f16.bin`, Uint16Array);
  T.fetch = performance.now() - t0;
  const t1 = performance.now();
  const gltf = await new GLTFLoader().loadAsync(base + 'env.glb'); T.gltf = performance.now() - t1;
  const root = gltf.scene;
  // ---- textures
  const tex = (data, w, h, type) => { const t = new THREE.DataTexture(data, w, h, THREE.RGBAFormat, type); t.channel = 1; t.minFilter = t.magFilter = THREE.LinearFilter;
    t.generateMipmaps = false; t.flipY = false; t.colorSpace = THREE.NoColorSpace; t.needsUpdate = true; return t; };
  const lmTex = tex(lmData, bm.lm_size, bm.lm_size, THREE.HalfFloatType); kit.SM.value = tex(smData, bm.mask_size, bm.mask_size, THREE.UnsignedByteType);
  if (vv) { const [nx, ny, nz] = vv.meta.dims_xyz_blender; const t = new THREE.Data3DTexture(vv.data, nx, ny, nz); t.format = THREE.RGBAFormat; t.type = THREE.UnsignedByteType;
    t.minFilter = t.magFilter = THREE.LinearFilter; t.wrapS = t.wrapT = t.wrapR = THREE.ClampToEdgeWrapping; t.unpackAlignment = 1; t.needsUpdate = true;
    kit.VV.tex.value = t; kit.VV.min.value.set(...vv.meta.min_blender); kit.VV.cell.value = vv.meta.cell; kit.VV.dims.value.set(nx, ny, nz); }
  // ---- reflection probes (Blender GI panoramas -> PMREM), box projection volumes
  const pm = new THREE.PMREMGenerator(stage.renderer); const probes = [];
  for (const p of meta.probes) {
    const n = panos[p.name].length / 4; const w = Math.round(Math.sqrt(n * 2)), h = w / 2;
    const pt = new THREE.DataTexture(panos[p.name], w, h, THREE.RGBAFormat, THREE.HalfFloatType); pt.mapping = THREE.EquirectangularReflectionMapping;
    pt.minFilter = pt.magFilter = THREE.LinearFilter; pt.generateMipmaps = false; pt.flipY = false; pt.colorSpace = THREE.NoColorSpace; pt.needsUpdate = true;
    probes.push({ name: p.name, env: pm.fromEquirectangular(pt).texture, pos: { value: new THREE.Vector3(...p.pos) }, boxMin: { value: new THREE.Vector3(...p.box_min) }, boxMax: { value: new THREE.Vector3(...p.box_max) } });
  }
  const probeFor = (box) => { const c = box.getCenter(new THREE.Vector3()); let best = probes[0], bd = Infinity;
    for (const p of probes) { const inside = c.x >= p.boxMin.value.x && c.x <= p.boxMax.value.x && c.y >= p.boxMin.value.y && c.y <= p.boxMax.value.y && c.z >= p.boxMin.value.z && c.z <= p.boxMax.value.z;
      const d = inside ? -1 : c.distanceTo(p.pos.value); if (d < bd) { bd = d; best = p; } } return best; };
  // ---- materials per mesh
  root.updateMatrixWorld(true);
  const cache = new Map(); const glassObjs = []; const dynamic = {}; const meshes = []; const stats = { lm: 0, vv: 0, glass: 0, liquid: 0, emit: 0 };
  const L = LAYERS;
  root.traverse(o => { if (o.userData && o.userData.hy_coll === 'DYNAMIC' && !(o.parent && o.parent.userData && o.parent.userData.hy_coll === 'DYNAMIC')) dynamic[o.name] = o; });
  const isDyn = o => { for (let p = o; p; p = p.parent) if (p.userData && p.userData.hy_coll === 'DYNAMIC') return true; return false; };
  const list = []; root.traverse(o => { if (o.isMesh) list.push(o); });
  for (const o of list) {
    const ud = { ...(o.parent && o.parent.userData || {}), ...o.userData }; const md = o.material.userData || {};
    const kind = md.hy_kind || 'pbr'; const dyn = isDyn(o); o.geometry.computeBoundingBox();
    const box = o.geometry.boundingBox.clone().applyMatrix4(o.matrixWorld); const probe = probeFor(box);
    const lm = kind === 'pbr' && !!o.geometry.attributes.uv1 && !dyn;
    if (kind === 'pbr') {
      const mode = lm ? 'lm' : (vv ? 'vv' : 'none'); const key = o.material.uuid + mode + probe.name;
      if (!cache.has(key)) { const m = o.material.clone(); m.envMap = probe.env; m.envMapIntensity = 1;
        if (md.hy_alpha === 'mask') { m.transparent = false; m.alphaTest = 0.5; m.depthWrite = true; }          // cut-out decals
        else if (md.hy_alpha === 'blend') { m.transparent = true; m.depthWrite = false; }  // translucent film/tape
        if (lm) { m.lightMap = lmTex; m.lightMapIntensity = RCFG.lmI; }
        cache.set(key, kit.patch(m, mode, probe)); }
      o.material = cache.get(key); o.castShadow = dyn; o.receiveShadow = true; stats[lm ? 'lm' : 'vv']++; if (md.hy_alpha === 'blend') o.renderOrder = 1;
    } else if (kind === 'glass') {
      const style = md.hy_glass || 'front'; const rough = o.material.roughness ?? 0.02, ior = o.material.ior ?? 1.5;
      if (style === 'thin') { o.material = glassThinFor(kit, rough, ior, probe); o.renderOrder = 2; }
      else { o.material = withEnv(kit.glassFront(rough, ior, style === 'solid' ? RCFG.solidRefr : RCFG.glassRefr, style === 'solid' ? 0.02 : 0.003, [0.35, 0.12, 0.3]), kit, probe);
        o.layers.set(L.GLASS); glassObjs.push(o);
        const back = new THREE.Mesh(o.geometry, withEnv(kit.glassThin(rough, ior, THREE.BackSide, 0.02, [0.004, 0.006, 0.005]), kit, probe)); back.layers.set(L.BACK); back.renderOrder = 3; o.add(back); }
      o.castShadow = false; o.receiveShadow = true; stats.glass++;
    } else if (kind === 'liquid') {
      const sz = o.geometry.boundingBox.getSize(new THREE.Vector3()).multiply(o.getWorldScale(new THREE.Vector3()));
      o.material = withEnv(kit.liquid(Math.min(sz.x, sz.z), sz.y, md.hy_sigma || [0.5, 1, 2], md.hy_tint || [1, 1, 1], md.hy_scatter || [0.03, 0.03, 0.03]), kit, probe);
      o.layers.set(L.LIQ); glassObjs.push(o); o.castShadow = false; stats.liquid++;
    } else if (kind === 'emit') {
      const on = !md.states || md.states.includes(state); const c = md.hy_color || [1, 1, 1];
      const em = o.material.emissiveMap || null; if (em) em.colorSpace = THREE.SRGBColorSpace;
      o.material = new THREE.MeshBasicMaterial({ map: em, color: new THREE.Color(...c).multiplyScalar(on ? md.hy_strength : 0.02), transparent: !!md.hy_alpha, depthWrite: !md.hy_alpha }); o.castShadow = false; o.receiveShadow = false; stats.emit++;
    }
    meshes.push(o);
  }
  // ---- lights (Blender W -> cd = W / 4pi, validated; sun W/m^2 -> directional irradiance)
  const lights = []; const maskLights = [];
  for (const l of bm.lights) {
    if (l.mode === 'baked') continue;
    const c = new THREE.Color(...l.color); let Lt;
    if (l.type === 'POINT') Lt = new THREE.PointLight(c, l.energy / (4 * Math.PI), 0, 2);
    else if (l.type === 'SPOT') { const half = l.spot_angle / 2; const pen = 1 - Math.acos(Math.cos(half) + (1 - Math.cos(half)) * l.spot_blend) / half;
      Lt = new THREE.SpotLight(c, l.energy / (4 * Math.PI), 0, half, pen, 2); }
    else if (l.type === 'SUN') Lt = new THREE.DirectionalLight(c, l.energy);
    else continue;
    const pos = new THREE.Vector3(...l.pos), dir = new THREE.Vector3(...l.dir).normalize();
    if (l.type === 'SUN') { const b0 = new THREE.Vector3(...meta.bounds_yup.min), b1 = new THREE.Vector3(...meta.bounds_yup.max); const ctr = b0.clone().add(b1).multiplyScalar(0.5); const R = b0.distanceTo(b1) / 2 + 1;
      Lt.position.copy(ctr).addScaledVector(dir, -R * 2); Lt.target.position.copy(ctr); const sc = Lt.shadow.camera; sc.left = -R; sc.right = R; sc.top = R; sc.bottom = -R; sc.near = 0.1; sc.far = R * 4; }
    else { Lt.position.copy(pos); if (Lt.target) Lt.target.position.copy(pos.clone().add(dir)); }
    if (Lt.target) root.add(Lt.target);
    Lt.castShadow = !!l.shadow;
    if (Lt.castShadow) { const ms = l.type === 'POINT' ? RCFG.pointMap : l.type === 'SUN' ? RCFG.dirMap : RCFG.spotMap; Lt.shadow.mapSize.set(ms, ms);
      Lt.shadow.bias = RCFG.bias; Lt.shadow.normalBias = RCFG.normalBias; Lt.shadow.radius = RCFG.shadowRadius;
      if (l.type !== 'SUN') { Lt.shadow.camera.near = 0.02; Lt.shadow.camera.far = 30; }
      Lt.shadow.camera.layers.enable(LAYERS.PROXY); }
    Lt.layers.enableAll(); Lt.userData = { ...l }; root.add(Lt); lights.push(Lt);
    if (l.mode === 'mask') maskLights.push(Lt);
  }
  // selectors in three's light order (visible lights only; shadow casters first, stable within type). Call again after hiding lights.
  const chOf = l => { const e = Object.entries(bm.mask_channels).find(([k, v]) => v === l.userData.name); return e ? +e[0] : -1; };
  function updateSelectors() {
    for (const a of [kit.SEL.pt, kit.SEL.sp, kit.SEL.dir]) for (const v of a.value) v.set(0, 0, 0, 0);
    const ordered = lights.filter(l => l.visible).sort((a, b) => (b.castShadow ? 1 : 0) - (a.castShadow ? 1 : 0));
    const idx = { POINT: 0, SPOT: 0, SUN: 0 };
    for (const Lt of ordered) { const tp = Lt.userData.type; const arr = tp === 'POINT' ? kit.SEL.pt : tp === 'SPOT' ? kit.SEL.sp : kit.SEL.dir; const i = idx[tp]++; const ch = chOf(Lt);
      arr.value[i].set(ch === 0 ? 1 : 0, ch === 1 ? 1 : 0, ch === 2 ? 1 : 0, ch >= 0 ? 1 : 0); Lt.userData.maskChannel = ch; }
  }
  updateSelectors();
  // key light (strongest mask light) for cel shading / liquid backlight
  const key = maskLights.slice().sort((a, b) => b.intensity * lum(b.color.toArray()) - a.intensity * lum(a.color.toArray()))[0] || lights[0];
  // CPU sampling of the visibility volume (character light level, dust in light)
  function sampleVis(p) {
    if (!vv) return [1, 1, 1]; const [nx, ny, nz] = vv.meta.dims_xyz_blender; const m = vv.meta.min_blender, c = vv.meta.cell;
    const fx = THREE.MathUtils.clamp((p.x - m[0]) / c, 0, nx - 1.001), fy = THREE.MathUtils.clamp((-p.z - m[1]) / c, 0, ny - 1.001), fz = THREE.MathUtils.clamp((p.y - m[2]) / c, 0, nz - 1.001);
    const x0 = Math.floor(fx), y0 = Math.floor(fy), z0 = Math.floor(fz), ax = fx - x0, ay = fy - y0, az = fz - z0; const out = [0, 0, 0];
    for (let k = 0; k < 8; k++) { const dx = k & 1, dy = (k >> 1) & 1, dz = (k >> 2) & 1; const w = (dx ? ax : 1 - ax) * (dy ? ay : 1 - ay) * (dz ? az : 1 - az);
      const i = (((z0 + dz) * ny + (y0 + dy)) * nx + (x0 + dx)) * 4; for (let ch = 0; ch < 3; ch++) out[ch] += w * vv.data[i + ch] / 255; }
    return out;
  }
  if (key) { kit.TL.uTLdir.value.copy(key.position).normalize(); kit.TL.uTLrad.value.set(...key.color.toArray()).multiplyScalar(key.intensity / 10); }
  T.total = performance.now() - t0;
  return { root, meta, bakeMeta: bm, probes, lights, maskLights, key, updateSelectors, glassObjs, dynamic, meshes, sampleVis, stats, T, mainEnv: probes[0].env };
}
function withEnv(m, kit, probe) { m.envMap = probe.env; const prev = m.onBeforeCompile; m.onBeforeCompile = (s, r) => { prev.call(m, s, r); kit.hybridShader(s, 'none', probe); };
  const pk = m.customProgramCacheKey.bind(m); m.customProgramCacheKey = () => pk() + 'box'; return m; }
function glassThinFor(kit, rough, ior, probe) { return withEnv(kit.glassThin(rough, ior, THREE.FrontSide, 0.03, [0.002, 0.003, 0.004]), kit, probe); }
