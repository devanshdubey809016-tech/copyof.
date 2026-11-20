// Refined Pipeline B: same shared buffers/textures/animation/camera/particles as the original benchmark.
// Every refinement is behind a CFG flag; ?cfg=orig reproduces the original renderer for A/B tests.
import * as THREE from 'three';
import { LightProbeGenerator } from './node_modules/three/examples/jsm/lights/LightProbeGenerator.js';
import { createChar2D } from '../character/char2d.js';
const AS = '../assets/';

const SH = '../../shared/';
const W = 720, H = 1280;
const Q = new URLSearchParams(location.search);
const BENCH_LM = {};
const ORIG = { linearOut: 0, shadeFix: 0, glass: 'transmission', rainAlpha: 0, shadowType: 'pcfsoft', shadowRadius: 4, bias: -0.0005, normalBias: 0.02,
  spotMap: 2048, pointMap: 1024, shadowFar: 0, probe: 0, ao: 0, glassCast: 1, stageSync: 0, ambient: 1, lampNear: 0.05, spotBlendMatch: 0 };
const REFINED = { linearOut: 1, shadeFix: 1, glass: 'layered', rainAlpha: 1, shadowType: 'pcf', shadowRadius: 2.5, bias: -0.0002, normalBias: 0.004,
  spotMap: 2048, pointMap: 1024, shadowFar: 9, probe: 0, ao: 1, aoRadius: 0.22, aoPower: 1.6, glassCast: 0, stageSync: 1, ambient: 0, lampNear: 0.005, spotBlendMatch: 1, lampEps: [0.0005, 0.0004, 0.0003], probeVol: 1, beamDouble: 1,
  sigmaWhisky: [0.5, 1.0, 2.0], whiskyTint: [0.7225, 0.2025, 0.0144], whiskyScatter: [0.05, 0.022, 0.004], liqRefr: 0.18, liqTrans: 0.12, glassRefr: 0.012, solidRefr: 0.05, lensRefr: 0.09 };
// HYBRID: Blender-baked GI lightmap + soft shadow masks, Blender GI reflection panorama (box-projected), 2D character.
const HYBRID = { ...REFINED, ao: 0, probeVol: 0, bake: 1, char2d: 1, pano: 1, boxEnv: 1, shadeOpen: 1, matMaps: 1, lmI: Math.PI, contactAO: 1 };
const qc = Q.get('cfg') || '{}';
const CFG = qc === 'orig' ? { ...ORIG } : qc.startsWith('refined+') ? { ...REFINED, ...JSON.parse(qc.slice(8)) } : { ...HYBRID, ...JSON.parse(qc) };
window.BENCH = { ready: false, cfg: CFG };

// layers: 0 scene+rain+thin panes | 1 refractive glass fronts | 2 dust+beam | 3 whiskey | 4 glass back walls (grab only)
const L_SCENE = 0, L_GLASS = 1, L_AIR = 2, L_LIQ = 3, L_BACK = 4, L_CHAR = 5, L_PROXY = 7;

async function init() {
  const t0 = performance.now(); const T = {};
  const sd = await (await fetch(SH + 'scene.json')).json();
  const tA0 = performance.now(); const bin = async (u, T) => new T(await (await fetch(AS + u)).arrayBuffer());
  const BK = {};
  if (CFG.bake) {
    BK.uvIndex = await (await fetch(AS + 'lm_uv_index.json')).json(); BK.uv = await bin('lm_uv.bin', Float32Array);
    BK.meta = await (await fetch(AS + 'bake_meta.json')).json();
    BK.lm = await bin(CFG.lmFile || 'lightmap_rgba.f16.bin', Uint16Array); BK.sm = await bin('shadowmask_rgba.u8.bin', Uint8Array);
    BK.outer = await bin('shade_outer_geom.bin', Float32Array);
  }
  if (CFG.pano) { BK.pano = await bin('pano_rgba.f16.bin', Uint16Array); BK.panoMeta = await (await fetch(AS + 'pano_meta.json')).json(); }
  T.assetFetch = performance.now() - tA0;
  const gb = await (await fetch(SH + 'geom.bin')).arrayBuffer();
  const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(1); renderer.setSize(W, H);
  renderer.toneMapping = THREE.AgXToneMapping; renderer.toneMappingExposure = 1.0;
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = CFG.shadowType === 'pcf' ? THREE.PCFShadowMap : THREE.PCFSoftShadowMap;
  document.body.appendChild(renderer.domElement);
  const gl = renderer.getContext();
  const px = new Uint8Array(4); const sync = () => gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px);

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(...sd.world.color);
  const root = new THREE.Group(); root.rotation.x = -Math.PI / 2; scene.add(root);   // Z-up data -> Y-up world

  const geoms = sd.meshes.map(m => {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(gb, m.pos[0], m.pos[1] / 4), 3));
    g.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(gb, m.nrm[0], m.nrm[1] / 4), 3));
    g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(gb, m.uv[0], m.uv[1] / 4), 2));
    g.setIndex(new THREE.BufferAttribute(new Uint32Array(gb, m.idx[0], m.idx[1] / 4), 1));
    g.computeBoundingBox(); g.computeBoundingSphere();
    return g;
  });

  const loader = new THREE.TextureLoader();
  const tex = (name, rep) => {
    const t = loader.load(SH + 'textures/' + name);
    t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(rep, rep);
    t.anisotropy = renderer.capabilities.getMaxAnisotropy();
    return t;
  };

  // ---------------------------------------------------------------- render targets for the refined passes
  const halfFloatOK = renderer.extensions.has('EXT_color_buffer_float') || renderer.extensions.has('EXT_color_buffer_half_float');
  const HDR = halfFloatOK ? THREE.HalfFloatType : THREE.UnsignedByteType;
  const layered = CFG.glass === 'layered';
  const grabA = layered ? new THREE.WebGLRenderTarget(W, H, { type: HDR, depthBuffer: true }) : null;   // background (+whiskey, back walls)
  const grabB = layered ? new THREE.WebGLRenderTarget(W, H, { type: HDR, depthBuffer: false }) : null;  // background only (for whiskey)
  const AW = W / 2, AH = H / 2;
  const depthRT = CFG.ao ? new THREE.WebGLRenderTarget(AW, AH, { depthTexture: new THREE.DepthTexture(AW, AH), type: THREE.UnsignedByteType }) : null;
  const aoRT = CFG.ao ? new THREE.WebGLRenderTarget(AW, AH, { type: THREE.UnsignedByteType }) : null;
  const aoRT2 = CFG.ao ? new THREE.WebGLRenderTarget(AW, AH, { type: THREE.UnsignedByteType }) : null;
  // linear HDR scene buffer (4x MSAA) + single AgX/sRGB output pass: all blending happens in linear light, like Cycles
  const hdrRT = CFG.linearOut ? new THREE.WebGLRenderTarget(W, H, { type: HDR, samples: 4, depthBuffer: true }) : null;
  const SSAO = { uSSAO: { value: CFG.ao ? aoRT2.texture : null }, uResFull: { value: new THREE.Vector2(W, H) } };

  // screen-space AO applied to indirect light only (ambient + probe + env specular), never to direct light
  const PVT = [0, 1, 2].map(() => { const t = new THREE.Data3DTexture(new Float32Array(3 * 2 * 2 * 4), 3, 2, 2); t.type = THREE.FloatType; t.format = THREE.RGBAFormat;
    t.minFilter = t.magFilter = THREE.LinearFilter; t.wrapS = t.wrapT = t.wrapR = THREE.ClampToEdgeWrapping; t.unpackAlignment = 1; t.needsUpdate = true; return t; });
  const PV = { uPVT0: { value: PVT[0] }, uPVT1: { value: PVT[1] }, uPVT2: { value: PVT[2] }, uPVmin: { value: new THREE.Vector3() }, uPVmax: { value: new THREE.Vector3() }, uPVI: { value: 1.0 } };
  const PVN = [3, 2, 2];   // probe grid (world X, Y-up, Z)
  const patchAO = m => {
    if (!CFG.ao && !CFG.probeVol) return;
    m.onBeforeCompile = s => {
      Object.assign(s.uniforms, SSAO, PV);
      if (CFG.probeVol) {
        s.vertexShader = 'varying vec3 vPVW;\n' + s.vertexShader.replace('#include <project_vertex>', '#include <project_vertex>\n vPVW = ( modelMatrix * vec4( transformed, 1.0 ) ).xyz;');
        s.fragmentShader = `varying vec3 vPVW; uniform highp sampler3D uPVT0, uPVT1, uPVT2; uniform vec3 uPVmin; uniform vec3 uPVmax; uniform float uPVI;\n` +
          s.fragmentShader
          .replace('#include <lights_fragment_maps>', THREE.ShaderChunk.lights_fragment_maps
            .replace('iblIrradiance += getIBLIrradiance( geometryNormal );', ''))   // diffuse indirect comes from the probe volume, env map is specular only
          .replace('#include <lights_fragment_begin>', THREE.ShaderChunk.lights_fragment_begin.replace('vec3 irradiance = getAmbientLightIrradiance( ambientLightColor );', `vec3 irradiance = getAmbientLightIrradiance( ambientLightColor );
            { vec3 N3 = vec3( ${PVN[0]}.0, ${PVN[1]}.0, ${PVN[2]}.0 );
              vec3 uvw = ( clamp( ( vPVW - uPVmin ) / ( uPVmax - uPVmin ), 0.0, 1.0 ) * ( N3 - 1.0 ) + 0.5 ) / N3;   // hardware trilinear
              vec4 a = texture( uPVT0, uvw ), b = texture( uPVT1, uvw ), d = texture( uPVT2, uvw );
              vec3 c0 = a.rgb, c1 = vec3( a.a, b.rg ), c2 = vec3( b.ba, d.r ), c3 = d.gba;
              vec3 n = inverseTransformDirection( geometryNormal, viewMatrix );
              // L1 SH irradiance (three.js basis order: y, z, x)
              vec3 E = c0 * 0.886227 + ( c1 * n.y + c2 * n.z + c3 * n.x ) * 1.023328;
              irradiance += uPVI * max( E, vec3( 0.0 ) ); }`));
      }
      if (!CFG.ao) { m.customProgramCacheKey = () => 'pv'; return; }
      s.fragmentShader = 'uniform sampler2D uSSAO; uniform vec2 uResFull;\n' + s.fragmentShader.replace('#include <aomap_fragment>', `
        float ambientOcclusion = texture2D( uSSAO, gl_FragCoord.xy / uResFull ).r;
        reflectedLight.indirectDiffuse *= ambientOcclusion;
        #if defined( USE_ENVMAP ) && defined( STANDARD )
          float dotNVao = saturate( dot( geometryNormal, geometryViewDir ) );
          reflectedLight.indirectSpecular *= computeSpecularOcclusion( dotNVao, ambientOcclusion, material.roughness );
        #endif`);
    };
    m.customProgramCacheKey = () => 'ssao' + (CFG.probeVol ? 'pv' : '');
  };

  const GRAB_U = { uRes: { value: new THREE.Vector2(W, H) }, uRect: { value: new THREE.Vector4(0, 0, 1, 1) } };   // uRect: valid grab region (uv min, max)
  // thin-walled refractive glass front surface: composites the grabbed background in LINEAR light before tone mapping
  function glassFront(d, refr, wall, sigma, extra = '') {
    const m = new THREE.MeshPhysicalMaterial({ color: 0x000000, roughness: Math.max(d.rough, 0.03), metalness: 0, ior: d.ior, specularIntensity: 1, envMapIntensity: 1 });
    m.onBeforeCompile = s => {
      Object.assign(s.uniforms, GRAB_U, { uGrab: { value: grabA.texture }, uRefr: { value: refr }, uWall: { value: wall }, uSig: { value: new THREE.Vector3(...sigma) } });
      s.fragmentShader = 'uniform sampler2D uGrab; uniform vec2 uRes; uniform vec4 uRect; uniform float uRefr; uniform float uWall; uniform vec3 uSig;\n' +
        s.fragmentShader.replace('#include <opaque_fragment>', `
        { float nv = saturate( dot( normal, geometryViewDir ) );
          float fr = 0.04 + 0.96 * pow( 1.0 - nv, 5.0 );
          vec2 off = normal.xy * uRefr * ( 1.0 - nv * nv ) ${extra};
          vec3 bg = texture2D( uGrab, clamp( gl_FragCoord.xy / uRes - off, uRect.xy, uRect.zw ) ).rgb;
          vec3 Tw = exp( - uSig * uWall / max( nv, 0.06 ) );   // longer path through the wall at grazing angles = visible rim
          outgoingLight = bg * Tw * ( 1.0 - fr ) + outgoingLight; }
        #include <opaque_fragment>`);
    };
    m.customProgramCacheKey = () => 'glassFront' + extra;
    return m;
  }
  // far/back walls: thin alpha layer (reflection + Fresnel-weighted occlusion), premultiplied blending, drawn only in the grab
  function glassThin(d, side, base, tint) {
    const m = new THREE.MeshPhysicalMaterial({ color: 0x000000, roughness: Math.max(d.rough, 0.03), metalness: 0, ior: d.ior, transparent: true, depthWrite: false, side, envMapIntensity: 1 });
    m.blending = THREE.CustomBlending; m.blendSrc = THREE.OneFactor; m.blendDst = THREE.OneMinusSrcAlphaFactor;
    m.blendSrcAlpha = THREE.OneFactor; m.blendDstAlpha = THREE.OneMinusSrcAlphaFactor;
    m.onBeforeCompile = s => {
      s.uniforms.uBase = { value: base }; s.uniforms.uTint = { value: new THREE.Color(...tint) };
      s.fragmentShader = 'uniform float uBase; uniform vec3 uTint;\n' + s.fragmentShader.replace('#include <opaque_fragment>', `
        { float nv = saturate( dot( normal, geometryViewDir ) );
          float fr = 0.04 + 0.96 * pow( 1.0 - nv, 5.0 );
          float a = clamp( uBase + fr + 0.35 * pow( 1.0 - nv, 3.0 ), 0.0, 0.92 );
          gl_FragColor = vec4( outgoingLight + a * uTint, a ); }`);
    };
    m.customProgramCacheKey = () => 'glassThin';
    return m;
  }
  // whiskey: refracted background attenuated by Beer-Lambert absorption along an estimated path length, plus lit scattering + specular
  const TL = { uTLdir: { value: new THREE.Vector3() }, uTLrad: { value: new THREE.Vector3() } };   // backlight (moon) for liquid transmission
  function whiskyMat(chord, depth) {
    const m = new THREE.MeshPhysicalMaterial({ color: new THREE.Color(...CFG.whiskyScatter), roughness: 0.04, metalness: 0, ior: 1.33, envMapIntensity: 1 });
    m.onBeforeCompile = s => {
      Object.assign(s.uniforms, GRAB_U, TL, { uGrab: { value: grabB.texture }, uSig: { value: new THREE.Vector3(...CFG.sigmaWhisky) }, uChord: { value: chord }, uDepth: { value: depth },
        uRS: { value: CFG.liqRefr }, uTK: { value: CFG.liqTrans }, uTint: { value: new THREE.Vector3(...(CFG.whiskyTint || [1, 1, 1])) } });
      s.fragmentShader = 'uniform sampler2D uGrab; uniform vec2 uRes; uniform vec4 uRect; uniform vec3 uSig; uniform float uChord; uniform float uDepth; uniform float uRS; uniform float uTK; uniform vec3 uTLdir; uniform vec3 uTLrad; uniform vec3 uTint;\n' +
        s.fragmentShader.replace('#include <opaque_fragment>', `
        { float nv = saturate( dot( normal, geometryViewDir ) );
          vec3 nW = ( vec4( normal, 0.0 ) * viewMatrix ).xyz;            // world-space normal (Y up)
          bool top = nW.y > 0.7;
          float path = top ? uDepth / max( nv, 0.25 ) : uChord * max( nv, 0.15 );
          float fr = top ? 0.02 + 0.98 * pow( 1.0 - nv, 5.0 ) : 0.0;   // side walls touch the glass: no air interface
          vec3 rd = refract( - geometryViewDir, normal, 1.0 / 1.33 );    // view-space refracted ray through the liquid
          vec2 off = ( rd.xy + geometryViewDir.xy ) * uRS;
          vec3 bg = texture2D( uGrab, clamp( gl_FragCoord.xy / uRes + off, uRect.xy, uRect.zw ) ).rgb;
          vec3 Tr = uTint * exp( - uSig * path );   // Cycles-style tint per interface pair + Beer-Lambert along the path
          // forward-scattered backlight: light entering the far side and leaving toward the eye (strongest when the light is behind)
          vec3 Ld = normalize( ( viewMatrix * vec4( uTLdir, 0.0 ) ).xyz );
          float behind = pow( saturate( dot( Ld, - geometryViewDir ) * 0.5 + 0.5 ), 4.0 );
          outgoingLight = ( bg + uTK * uTLrad * behind ) * Tr * ( 1.0 - fr ) + outgoingLight; }
        #include <opaque_fragment>`);
    };
    m.customProgramCacheKey = () => 'whisky';
    return m;
  }
  // ---------------------------------------------------------------- hybrid: Blender-baked lightmap / shadow mask / reflections
  const HY = { uSM: { value: null }, uCS: { value: Array.from({ length: 6 }, () => new THREE.Vector4(0, -100, 0, 0)) },
    uBoxMin: { value: new THREE.Vector3(-3, 0, -2.5) }, uBoxMax: { value: new THREE.Vector3(3, 3.2, 2.5) }, uProbe: { value: new THREE.Vector3(0, 1.3, -0.9) } };
  let lmTex = null;
  if (CFG.bake) {
    const LS = BK.meta.lm_size, SS = BK.meta.sm_size;
    lmTex = new THREE.DataTexture(BK.lm, LS, LS, THREE.RGBAFormat, THREE.HalfFloatType);
    const smTex = new THREE.DataTexture(BK.sm, SS, SS, THREE.RGBAFormat, THREE.UnsignedByteType);
    for (const t of [lmTex, smTex]) { t.channel = 1; t.minFilter = t.magFilter = THREE.LinearFilter; t.generateMipmaps = false; t.flipY = false; t.colorSpace = THREE.NoColorSpace; t.needsUpdate = true; }
    HY.uSM.value = smTex;
  }
  const HEAD = `varying vec3 vPVW; uniform sampler2D uSM; uniform vec4 uCS[6]; uniform vec3 uBoxMin; uniform vec3 uBoxMax; uniform vec3 uProbe;
    vec3 boxProj( vec3 wp, vec3 R ) { vec3 a = ( uBoxMax - wp ) / R, b = ( uBoxMin - wp ) / R; vec3 m = max( a, b ); float t = min( min( m.x, m.y ), m.z );
      return normalize( wp + R * t - uProbe ); }\n`;
  const SC = THREE.ShaderChunk;
  function hybridShader(s, lm) {
    s.defines = { ...(s.defines || {}), SPEC_OCC_POW: (CFG.specOccPow ?? 2).toFixed(2) };
    Object.assign(s.uniforms, HY);
    s.vertexShader = 'varying vec3 vPVW;\n' + s.vertexShader.replace('#include <project_vertex>', '#include <project_vertex>\n vPVW = ( modelMatrix * vec4( transformed, 1.0 ) ).xyz;');
    let f = s.fragmentShader;
    if (CFG.boxEnv) f = f.replace('#include <envmap_physical_pars_fragment>', SC.envmap_physical_pars_fragment.replace(
      'reflectVec = inverseTransformDirection( reflectVec, viewMatrix );', 'reflectVec = inverseTransformDirection( reflectVec, viewMatrix ); reflectVec = boxProj( vPVW, reflectVec );'));
    if (lm) {   // baked soft shadows: realtime direct light x Blender shadow mask (moon R, lamp G) x realtime character shadow
      const lb = SC.lights_fragment_begin; const iS = lb.indexOf('#if ( NUM_SPOT_LIGHTS > 0 )'), iD = lb.indexOf('#if ( NUM_DIR_LIGHTS > 0 )');
      const pt = lb.slice(0, iS).replace('RE_Direct( directLight', 'directLight.color *= ( UNROLLED_LOOP_INDEX == 0 ) ? smv.g : 1.0;\n\t\tRE_Direct( directLight');
      const sp = lb.slice(iS, iD).replace('RE_Direct( directLight', 'directLight.color *= smv.r;\n\t\tRE_Direct( directLight');
      f = f.replace('#include <lights_fragment_begin>', (CFG.noMask ? 'vec3 smv = vec3( 1.0 );\n' : 'vec3 smv = texture2D( uSM, vLightMapUv ).rgb;\n') + pt + sp + lb.slice(iD))
           .replace('#include <lights_fragment_maps>', SC.lights_fragment_maps
             // lightmap-normalised reflection occlusion: baked indirect irradiance vs. what the open-room probe would deliver
             .replace('iblIrradiance += getIBLIrradiance( geometryNormal );', 'float lmOcc = mix( clamp( dot( lightMapIrradiance, vec3( 0.2126, 0.7152, 0.0722 ) ) / max( dot( getIBLIrradiance( geometryNormal ), vec3( 0.2126, 0.7152, 0.0722 ) ), 1e-4 ), 0.0, 1.0 ), 1.0, metalnessFactor );')
             .replace('radiance += getIBLRadiance( geometryViewDir, geometryNormal, material.roughness );', 'radiance += getIBLRadiance( geometryViewDir, geometryNormal, material.roughness ) * pow( lmOcc, SPEC_OCC_POW );'));
    }
    if (CFG.contactAO) f = f.replace('#include <aomap_fragment>', `{ vec3 wn = inverseTransformDirection( geometryNormal, viewMatrix ); float cao = 1.0;
        for ( int i = 0; i < 6; i ++ ) { vec3 dv = uCS[ i ].xyz - vPVW; float l = max( length( dv ), 1e-3 ); float r = uCS[ i ].w;
          cao *= 1.0 - clamp( r * r / ( l * l ) * max( dot( wn, dv / l ), 0.0 ), 0.0, 1.0 ); }
        reflectedLight.indirectDiffuse *= cao;
        #ifdef USE_LIGHTMAP
          { float dNV = saturate( dot( geometryNormal, geometryViewDir ) );   // Blender-baked AO -> reflection (specular) occlusion
            reflectedLight.indirectSpecular *= computeSpecularOcclusion( dNV, smv.b, material.roughness ) * smv.b; }
        #endif
        #if defined( USE_ENVMAP ) && defined( STANDARD )
          reflectedLight.indirectSpecular *= mix( 1.0, cao, 0.7 );
        #endif
      }
      #include <aomap_fragment>`);
    if (CFG.noSpec) f = f.replace('#include <lights_fragment_end>', 'reflectedLight.directSpecular = vec3( 0.0 );\n#include <lights_fragment_end>');   // validation only
    s.fragmentShader = HEAD + f;
  }
  const withBox = m => { if (!CFG.boxEnv || m.__box) return m; m.__box = true; const prev = m.onBeforeCompile; const key = m.customProgramCacheKey;
    m.onBeforeCompile = s => { prev.call(m, s); const lmFlag = false; hybridShader(s, lmFlag); }; m.customProgramCacheKey = () => key.call(m) + 'box'; return m; };
  const MATMAP = { 'wallpaper.png': 'wallpaper', 'floor.png': 'floor', 'wood_dark.png': 'wood_dark', 'rug.png': 'rug', 'leather.png': 'leather' };
  const KEY = new THREE.Vector3(...sd.key_dir).normalize();
  const mats = {};
  for (const [n, d] of Object.entries(sd.materials)) {
    const col = new THREE.Color(...d.color);
    const map = d.tex ? tex(d.tex, d.uvscale || 1) : null;
    let m;
    if (d.kind === 'pbr') { m = new THREE.MeshStandardMaterial({ color: col, map, roughness: d.rough ?? 0.5, metalness: d.metal ?? 0 });
      if (CFG.bake || CFG.boxEnv) { m.onBeforeCompile = s => hybridShader(s, false); m.customProgramCacheKey = () => 'hy0'; } else patchAO(m);
      if (CFG.matMaps && MATMAP[d.tex]) {   // Blender-baked tangent-space normal + roughness maps derived from the original texture
        const nm = loader.load(AS + `mat_${MATMAP[d.tex]}_n.png`), rm = loader.load(AS + `mat_${MATMAP[d.tex]}_r.png`);
        for (const t of [nm, rm]) { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(d.uvscale || 1, d.uvscale || 1); t.anisotropy = renderer.capabilities.getMaxAnisotropy(); t.colorSpace = THREE.NoColorSpace; }
        m.normalMap = nm; m.normalScale.set(1, 1); m.roughnessMap = rm; m.roughness = 1.0;
      } }
    else if (d.kind === 'glass') m = new THREE.MeshPhysicalMaterial({ color: col, roughness: d.rough, metalness: 0, transmission: 1, ior: d.ior, thickness: 0.01, transparent: false });
    else if (d.kind === 'emit') { m = new THREE.MeshBasicMaterial({ color: col.clone().multiplyScalar(d.strength), map }); }
    else if (d.kind === 'emit_alpha') {
      if (n === 'beam' || CFG.rainAlpha)   // refined: rain/dust blend like Blender's transparent+emission mix (no transmission pass needs them opaque)
        m = new THREE.MeshBasicMaterial({ color: col.clone().multiplyScalar(d.strength), transparent: true, opacity: d.alpha, depthWrite: false });
      else m = new THREE.MeshBasicMaterial({ color: col.clone().multiplyScalar(d.strength * d.alpha) });
    }
    else if (d.kind === 'toon') {
      m = new THREE.ShaderMaterial({
        uniforms: { uCol: { value: col }, uKey: { value: KEY }, uB: { value: new THREE.Vector3(...d.bands) }, uS: { value: new THREE.Vector2(...d.steps) } },
        vertexShader: `varying vec3 vN;
          void main(){ vN = normalize(mat3(modelMatrix) * normal); gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }`,
        fragmentShader: `varying vec3 vN; uniform vec3 uCol; uniform vec3 uKey; uniform vec3 uB; uniform vec2 uS;
          void main(){ vec3 nz = vec3(vN.x, -vN.z, vN.y);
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
  // root cause fix: the lathe shade's normals face inward, so FrontSide culled its outside and the shadow pass culled its
  // light-facing inside (no occlusion -> light leak + white shade). Blender shades both sides; do the same.
  if (CFG.beamDouble) mats.beam.side = THREE.DoubleSide;   // open cone: Cycles shades both faces
  if (CFG.shadeFix) { mats.shade.side = THREE.DoubleSide; mats.shade.shadowSide = CFG.shadeShadowSide === 'front' ? THREE.FrontSide : CFG.shadeShadowSide === 'back' ? THREE.BackSide : THREE.DoubleSide; }

  // refined glass materials
  const G = sd.materials;
  const GL = layered ? {
    front: glassFront(G.glass, CFG.glassRefr, 0.003, [0.35, 0.12, 0.3]),
    solid: glassFront(G.glass, CFG.solidRefr, 0.02, [0.35, 0.12, 0.3]),
    lens: glassFront(G.glass, CFG.lensRefr, 0.006, [0.35, 0.12, 0.3]),
    back: glassThin(G.glass, THREE.BackSide, 0.02, [0.004, 0.006, 0.005]),
    pane: glassThin(G.window_glass, THREE.FrontSide, 0.03, [0.002, 0.003, 0.004]),
    dome: glassThin(G.glass, THREE.FrontSide, 0.0, [0.0, 0.0, 0.0]),
  } : null;
  const LIQ = { dec_liquid: [0.155, 0.104], tumbler_liq: [0.066, 0.026] };

  const lmMats = {}; BENCH_LM.errors = [];
  const lmMat = mn => { if (lmMats[mn]) return lmMats[mn]; const b = mats[mn]; const m = b.clone(); m.side = THREE.FrontSide;
    m.lightMap = lmTex; m.lightMapIntensity = CFG.lmI; m.onBeforeCompile = s => hybridShader(s, true); m.customProgramCacheKey = () => 'hy1'; return (lmMats[mn] = m); };
  const removeCap = g => {   // drop the shade's bottom cap disk (same rule as the Blender bake scene)
    const P = g.attributes.position.array, I = g.index.array; let zmin = Infinity; for (let i = 2; i < P.length; i += 3) zmin = Math.min(zmin, P[i]);
    const keep = []; for (let t = 0; t < I.length; t += 3) { if (![0, 1, 2].every(k => Math.abs(P[I[t + k] * 3 + 2] - zmin) < 1e-5)) keep.push(I[t], I[t + 1], I[t + 2]); }
    const h = g.clone(); h.setIndex(keep); return h; };
  const lmGeom = (o, g) => { if (o.name === 'lamp_shade' && CFG.shadeOpen) g = removeCap(g); g = g.toNonIndexed();
    const ix = BK.uvIndex[o.name]; const n = g.attributes.position.count; const P = g.attributes.position.array;
    const d0 = Math.hypot(P[0] - ix.first_corner_pos[0], P[1] - ix.first_corner_pos[1], P[2] - ix.first_corner_pos[2]);
    const dl = Math.hypot(P[3 * n - 3] - ix.last_corner_pos[0], P[3 * n - 2] - ix.last_corner_pos[1], P[3 * n - 1] - ix.last_corner_pos[2]);
    if (ix.corners !== n || d0 > 1e-4 || dl > 1e-4) BENCH_LM.errors.push([o.name, ix.corners, n, d0, dl]);
    g.setAttribute('uv1', new THREE.BufferAttribute(BK.uv.subarray(ix.offset, ix.offset + n * 2), 2)); g.computeBoundingSphere(); return g; };
  const mat4 = l => new THREE.Matrix4().fromArray(l);
  const animated = []; const glassObjs = [];
  let bulb = null;
  for (const o of sd.objects) {
    if (CFG.char2d && o.name.startsWith('char_')) continue;      // replaced by the 2D character (+ shadow proxy)
    for (const [key, mn] of [['mesh', o.mat], ['outline_mesh', 'outline']]) {
      if (o[key] === undefined) continue;
      let material = mats[mn]; let layer = L_SCENE; let extra = null; let geom = geoms[o[key]];
      const isLM = CFG.bake && key === 'mesh' && BK.uvIndex[o.name];
      if (isLM) { geom = lmGeom(o, geom); material = lmMat(mn); }
      else if (o.name === 'lamp_shade' && CFG.shadeOpen) geom = removeCap(geom);
      if (layered && key === 'mesh' && (mn === 'glass' || mn === 'whiskey' || mn === 'window_glass')) {
        if (mn === 'window_glass') material = GL.pane;
        else if (o.name === 'clock_glass') material = GL.dome;
        else if (mn === 'whiskey') { material = whiskyMat(...LIQ[o.name]); layer = L_LIQ; }
        else {
          material = o.name === 'stopper' ? GL.solid : o.name.includes('mg_lens') ? GL.lens : GL.front; layer = L_GLASS;
          extra = new THREE.Mesh(geoms[o[key]], GL.back);   // back walls into the grab
        }
      }
      if (layered && !isLM && material !== mats[mn]) withBox(material);
      const mesh = new THREE.Mesh(geom, material);
      mesh.matrixAutoUpdate = false; mesh.matrix.copy(mat4(o.matrix));
      const isGlass = mn === 'glass' || mn === 'whiskey' || mn === 'window_glass';
      const noShadow = !o.cast_shadow || key === 'outline_mesh' || ['rain', 'dust', 'beam'].includes(mn) || (isGlass && !CFG.glassCast);
      mesh.castShadow = !noShadow && !(CFG.noCast && CFG.noCast.some(px => o.name.startsWith(px))) && !CFG.bake;   // baked: static shadows live in the mask
      mesh.receiveShadow = !['outline', 'rain', 'dust', 'beam', 'night', 'bulb'].includes(mn) && sd.materials[mn].kind !== 'toon';
      mesh.layers.set(mn === 'beam' && layered ? L_AIR : layer);
      if (mn === 'beam') mesh.renderOrder = CFG.char2d ? 20 : 4;
      if (material === GL?.pane) mesh.renderOrder = 2;
      if (mn === 'bulb') bulb = mesh;
      if (CFG.hide && CFG.hide.some(px => o.name.startsWith(px))) mesh.visible = false;
      if (isLM && o.name === 'lamp_shade' && CFG.shadeOpen) {   // baked outer surface of the shade (Blender export: pos, normal, uv, lm-uv)
        const ix = BK.uvIndex.lamp_shade_outer, n = ix.corners, A = BK.outer; const g2 = new THREE.BufferGeometry();
        g2.setAttribute('position', new THREE.BufferAttribute(A.subarray(0, 3 * n), 3)); g2.setAttribute('normal', new THREE.BufferAttribute(A.subarray(3 * n, 6 * n), 3));
        g2.setAttribute('uv', new THREE.BufferAttribute(A.subarray(6 * n, 8 * n), 2)); g2.setAttribute('uv1', new THREE.BufferAttribute(BK.uv.subarray(ix.offset, ix.offset + 2 * n), 2));
        g2.computeBoundingSphere(); const outer = new THREE.Mesh(g2, material); outer.matrixAutoUpdate = false; outer.matrix.copy(mesh.matrix); outer.receiveShadow = true; root.add(outer);
      }
      if (mn === 'shade' && CFG.shadeNoCull) mesh.frustumCulled = false;
      root.add(mesh);
      const rec = [mesh];
      if (extra) { extra.matrixAutoUpdate = false; extra.matrix.copy(mesh.matrix); extra.layers.set(L_BACK); extra.renderOrder = 3; root.add(extra); rec.push(extra); }
      if (layer === L_GLASS || layer === L_LIQ) glassObjs.push(mesh);
      if (o.anim) animated.push([rec, o.anim]);
    }
  }

  // lights: Blender watts -> candela with one shared conversion (W / 4pi * K); unchanged from the original
  const K = window.LIGHT_K || 1.0;
  const lights = [];
  for (const l of sd.lights) {
    const c = new THREE.Color(...l.color); const I = l.power / (4 * Math.PI) * K;
    let L;
    if (l.type === 'point') { L = new THREE.PointLight(c, I, 0, 2); }
    else {
      const half = THREE.MathUtils.degToRad(l.angle) / 2;
      // Cycles: smoothstep from cos(half) over (1 - cos(half)) * blend; three: smoothstep from cos(half) to cos(half * (1 - penumbra))
      const pen = CFG.spotBlendMatch ? 1 - Math.acos(Math.cos(half) + (1 - Math.cos(half)) * l.blend) / half : l.blend;
      L = new THREE.SpotLight(c, I, 0, half, pen, 2);
           const tg = new THREE.Object3D(); tg.position.set(...l.target); root.add(tg); L.target = tg; }
    L.position.set(...l.pos); L.castShadow = l.shadow;
    // SwiftShader drops triangles with a vertex exactly on a cube-shadow face's camera plane (w = 0); the shade cap's fan centre lies
    // exactly below the light, so the cap vanished from the 4 side faces. A 0.7 mm offset avoids the degenerate configuration.
    if (CFG.lampEps && l.type === 'point' && l.shadow) L.position.add(new THREE.Vector3(...CFG.lampEps));
    if (l.shadow) {
      const ms = l.type === 'point' ? CFG.pointMap : CFG.spotMap; L.shadow.mapSize.set(ms, ms);
      L.shadow.bias = CFG.bias; L.shadow.normalBias = CFG.normalBias; L.shadow.radius = CFG.shadowRadius;
      L.shadow.camera.near = l.type === 'point' ? CFG.lampNear : 0.05;   // shade cap is 2 cm from the lamp: a 5 cm near plane clipped it out of the shadow map
      if (CFG.shadowFar) L.shadow.camera.far = CFG.shadowFar;   // depth range fitted to the 6x5x3.2 m room instead of 500 m
    }
    L.layers.enableAll(); if (L.shadow) L.shadow.camera.layers.enable(L_PROXY); root.add(L); lights.push(L);
    if (CFG.onlyLight !== undefined && CFG.onlyLight !== lights.length - 1) L.visible = false;
  }
  { const moon = sd.lights.find(l => l.type === 'spot'); const dec = sd.objects.find(o => o.name === 'dec_liquid');
    const lp = new THREE.Vector3(...moon.pos), dp = new THREE.Vector3(dec.matrix[12], dec.matrix[13], dec.matrix[14]);
    const dW = lp.clone().sub(dp); const dist2 = dW.lengthSq(); dW.normalize();
    TL.uTLdir.value.set(dW.x, dW.z, -dW.y);   // data Z-up -> world Y-up
    const E = moon.power / (4 * Math.PI) / dist2;   // irradiance at the decanter (same W->cd conversion as the lights)
    TL.uTLrad.value.set(...moon.color).multiplyScalar(E / Math.PI); }
  const amb = new THREE.AmbientLight(new THREE.Color(...sd.world.color), Math.PI * sd.world.strength); amb.layers.enableAll(); if (CFG.ambient) scene.add(amb);   // refined: the closed room occludes the world (Blender world-only pass ~0 inside)
  if (CFG.onlyLight !== undefined) amb.visible = false;

  // particles (instanced; same formulas as Blender)
  const sys = [];
  for (const [kind, mn] of [['rain', 'rain'], ['dust', 'dust']]) {
    const d = sd[kind]; const im = new THREE.InstancedMesh(geoms[d.mesh], mats[mn], d.count);
    im.frustumCulled = false; root.add(im); sys.push({ kind, d, im });
    if (CFG.rainAlpha) im.renderOrder = kind === 'rain' ? 1 : (CFG.char2d ? 30 : 6);      // rain behind the pane, pane, in-room dust last
    if (layered && kind === 'dust') im.layers.set(L_AIR);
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
  let CH = null; const moonW = (() => { const l = sd.lights.find(x => x.type === 'spot'); return new THREE.Vector3(l.pos[0], l.pos[2], -l.pos[1]); })();
  if (CFG.char2d) { const tC = performance.now(); scene.updateMatrixWorld(true);
    CH = createChar2D(sd, root, W, H, { geoms, proxyLayer: L_PROXY });
    CH.mesh.layers.set(L_CHAR); CH.depthMesh.layers.set(L_CHAR); CH.mesh.renderOrder = 10; CH.depthMesh.renderOrder = 11; scene.add(CH.mesh); scene.add(CH.depthMesh);
    T.charRigInit = performance.now() - tC; window.CHARFIX = CH.fixStats; }
  const CHS = {};
  camera.layers.enableAll();
  const zup = v => new THREE.Vector3(v[0], v[2], -v[1]);
  function setFrame(f) {
    for (const [rec, seq] of animated) for (const mesh of rec) mesh.matrix.fromArray(seq[f]);
    updateParticles(f);
    const c = sd.camera[f]; camera.fov = c.vfov; camera.updateProjectionMatrix();
    camera.position.copy(zup(c.pos)); camera.up.set(0, 1, 0); camera.lookAt(zup(c.target));
    scene.updateMatrixWorld(true);
    if (CH) { camera.updateMatrixWorld(); const r = CH.update(f, camera, moonW); CHS.ms = r.ms; CHS.prims = r.prims; CHS.debug = r.debug;
      r.spheres.forEach((v, i) => HY.uCS.value[i].set(v[0], v[1], v[2], CFG.contactAO ? v[3] : 0)); }
  }

  // ---------------------------------------------------------------- environment + indirect light
  await new Promise(r => { THREE.DefaultLoadingManager.onLoad = r; setTimeout(r, 15000); });
  setFrame(0);
  const tEnv = performance.now();
  if (CFG.pano) {   // Blender (Cycles, full GI) equirect reflection capture, box-projected onto the room for parallax
    const pm0 = new THREE.PMREMGenerator(renderer); const M = BK.panoMeta;
    const pt = new THREE.DataTexture(BK.pano, M.w, M.h, THREE.RGBAFormat, THREE.HalfFloatType); pt.mapping = THREE.EquirectangularReflectionMapping;
    pt.minFilter = pt.magFilter = THREE.LinearFilter; pt.generateMipmaps = false; pt.flipY = false; pt.colorSpace = THREE.NoColorSpace; pt.needsUpdate = true;
    scene.environment = pm0.fromEquirectangular(pt).texture; scene.environmentIntensity = CFG.envI ?? 1.0; HY.uProbe.value.set(...M.probe_world);
  }
  const crt = new THREE.WebGLCubeRenderTarget(256, { type: THREE.HalfFloatType });
  const cc = new THREE.CubeCamera(0.05, 50, crt); cc.position.copy(zup([0.0, 0.9, 1.3])); scene.add(cc);
  if (CFG.probe && bulb) bulb.visible = false;           // bulb light is already the point light: avoid double counting in the probe
  renderer.shadowMap.autoUpdate = false; renderer.shadowMap.needsUpdate = true;
  if (!CFG.pano) cc.update(renderer, scene);                              // CubeCamera renders layer 0 only: no glass, no in-room particles
  if (bulb) bulb.visible = true;
  const pm = new THREE.PMREMGenerator(renderer); if (!CFG.pano) { scene.environment = pm.fromCubemap(crt.texture).texture; scene.environmentIntensity = CFG.envI ?? 1.0; }
  if (CFG.probe) {   // one-bounce indirect: SH irradiance of the directly lit room, physically scaled (intensity 1 = consistent)
    const lp = await LightProbeGenerator.fromCubeRenderTarget(renderer, crt);
    lp.intensity = CFG.probe; lp.layers.enableAll(); scene.add(lp); window.BENCH_SH = lp.sh.coefficients.map(v => v.toArray());
  }
  if (CFG.probeVol) {   // irradiance volume: 3x2x2 SH probes of the lit room, trilinear in the shader; iterated for 2 diffuse bounces
    const pvMin = new THREE.Vector3(-2.2, 0.45, -1.8), pvMax = new THREE.Vector3(2.2, 2.4, 1.6); PV.uPVmin.value.copy(pvMin); PV.uPVmax.value.copy(pvMax);
    const prt = new THREE.WebGLCubeRenderTarget(64, { type: THREE.HalfFloatType }); const pcc = new THREE.CubeCamera(0.02, 50, prt); scene.add(pcc);
    const boxes = []; root.traverse(o => { if (o.isMesh && !o.isInstancedMesh && o.layers.isEnabled(L_SCENE) && o.geometry.boundingBox) {
      const b = o.geometry.boundingBox.clone().applyMatrix4(o.matrixWorld); const sz = b.getSize(new THREE.Vector3()); if (Math.max(sz.x, sz.y, sz.z) < 2.5) boxes.push(b); } });
    const pos = [];
    for (let z = 0; z < PVN[2]; z++) for (let y = 0; y < PVN[1]; y++) for (let x = 0; x < PVN[0]; x++) {
      const p = new THREE.Vector3(THREE.MathUtils.lerp(pvMin.x, pvMax.x, x / (PVN[0] - 1)), THREE.MathUtils.lerp(pvMin.y, pvMax.y, y / (PVN[1] - 1)), THREE.MathUtils.lerp(pvMin.z, pvMax.z, z / (PVN[2] - 1)));
      for (let t = 0; t < 8 && boxes.some(b => b.containsPoint(p)); t++) p.y += 0.15;   // never capture from inside furniture
      pos.push(p);
    }
    if (bulb) bulb.visible = false;
    renderer.shadowMap.autoUpdate = false; renderer.shadowMap.needsUpdate = true;      // static shadows once for all captures
    PV.uPVI.value = CFG.probeVolI ?? 1.0;
    for (let bounce = 0; bounce < (CFG.pvBounces ?? 2); bounce++) {
      const coeffs = [];
      for (const p of pos) { pcc.position.copy(p); pcc.update(renderer, scene);
        const lp = await LightProbeGenerator.fromCubeRenderTarget(renderer, prt); for (const c of lp.sh.coefficients) coeffs.push(c.clone()); }
      coeffs.forEach((c, i) => { const pr = Math.floor(i / 9), k = i % 9; if (k > 3) return;   // pack L1 (4 coeffs x RGB) into 3 RGBA texels
        const flat = [k * 3, k * 3 + 1, k * 3 + 2]; const v = [c.x, c.y, c.z];
        flat.forEach((fi, j) => { PVT[Math.floor(fi / 4)].image.data[pr * 4 + (fi % 4)] = v[j]; }); });
      PVT.forEach(t => { t.needsUpdate = true; });   // next bounce sees this bounce's indirect light
    }
    if (bulb) bulb.visible = true; window.BENCH_PV = pos.map(p => p.toArray());
    renderer.shadowMap.needsUpdate = true; cc.update(renderer, scene);                  // reflections re-captured with indirect light included
    scene.environment = pm.fromCubemap(crt.texture).texture;
  }
  sync(); T.env = performance.now() - tEnv;

  // ---------------------------------------------------------------- SSAO passes (half resolution, depth prepass)
  const quadCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)); const quadScene = new THREE.Scene(); quadScene.add(quad);
  let aoMat, blurMat, depthOnly;
  if (CFG.ao) {
    const kern = []; for (let i = 0; i < 12; i++) {   // deterministic cosine-weighted hemisphere kernel
      const u = (i + 0.5) / 12, phi = i * 2.399963; const r = Math.sqrt(u); const v = new THREE.Vector3(r * Math.cos(phi), r * Math.sin(phi), Math.sqrt(1 - u));
      v.multiplyScalar(THREE.MathUtils.lerp(0.15, 1.0, ((i + 1) / 12) ** 2)); kern.push(v); }
    const common = `uniform sampler2D tDepth; uniform mat4 uInvProj; varying vec2 vUv;
      vec3 vpos(vec2 uv){ float d = texture2D(tDepth, uv).x; vec4 c = uInvProj * vec4(uv*2.0-1.0, d*2.0-1.0, 1.0); return c.xyz / c.w; }`;
    const vs = 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }';
    aoMat = new THREE.ShaderMaterial({ vertexShader: vs, depthTest: false, depthWrite: false,
      uniforms: { tDepth: { value: depthRT.depthTexture }, uInvProj: { value: new THREE.Matrix4() }, uProj: { value: new THREE.Matrix4() }, uRes: { value: new THREE.Vector2(AW, AH) },
                  uRadius: { value: CFG.aoRadius }, uPower: { value: CFG.aoPower }, uK: { value: kern } },
      fragmentShader: common + `uniform mat4 uProj; uniform vec2 uRes; uniform float uRadius; uniform float uPower; uniform vec3 uK[12];
        void main(){
          float d0 = texture2D(tDepth, vUv).x; if (d0 >= 0.9999) { gl_FragColor = vec4(1.0); return; }
          vec3 P = vpos(vUv); vec2 p = 1.0 / uRes;
          vec3 r = vpos(vUv + vec2(p.x, 0.0)), l = vpos(vUv - vec2(p.x, 0.0)), u = vpos(vUv + vec2(0.0, p.y)), dn = vpos(vUv - vec2(0.0, p.y));
          vec3 dx = abs(r.z - P.z) < abs(P.z - l.z) ? r - P : P - l; vec3 dy = abs(u.z - P.z) < abs(P.z - dn.z) ? u - P : P - dn;
          vec3 N = normalize(cross(dx, dy));
          ivec2 ip = ivec2(mod(gl_FragCoord.xy, 4.0));
          float bayer[16] = float[](0.,8.,2.,10.,12.,4.,14.,6.,3.,11.,1.,9.,15.,7.,13.,5.);
          float ang = bayer[ip.x + ip.y * 4] / 16.0 * 6.2831853;
          vec3 rv = vec3(cos(ang), sin(ang), 0.37); vec3 Tn = normalize(rv - N * dot(rv, N)); vec3 Bn = cross(N, Tn); mat3 TBN = mat3(Tn, Bn, N);
          float occ = 0.0;
          for (int i = 0; i < 12; i++) {
            vec3 s = P + TBN * uK[i] * uRadius; vec4 o = uProj * vec4(s, 1.0); vec2 suv = o.xy / o.w * 0.5 + 0.5;
            float sz = vpos(suv).z; float rc = smoothstep(0.0, 1.0, uRadius / max(abs(P.z - sz), 1e-4));
            occ += (sz >= s.z + 0.012 ? 1.0 : 0.0) * rc;
          }
          gl_FragColor = vec4(vec3(pow(clamp(1.0 - occ / 12.0, 0.0, 1.0), uPower)), 1.0);
        }` });
    blurMat = new THREE.ShaderMaterial({ vertexShader: vs, depthTest: false, depthWrite: false,
      uniforms: { tDepth: { value: depthRT.depthTexture }, tAO: { value: aoRT.texture }, uInvProj: { value: new THREE.Matrix4() }, uRes: { value: new THREE.Vector2(AW, AH) } },
      fragmentShader: common + `uniform sampler2D tAO; uniform vec2 uRes;
        void main(){ float z0 = vpos(vUv).z; float s = 0.0, w = 0.0; vec2 p = 1.0 / uRes;
          for (int j = -2; j < 2; j++) for (int i = -2; i < 2; i++) { vec2 o = (vec2(float(i), float(j)) + 0.5) * p;
            float z = vpos(vUv + o).z; float k = exp(-abs(z - z0) * 25.0); s += texture2D(tAO, vUv + o).r * k; w += k; }
          gl_FragColor = vec4(vec3(s / max(w, 1e-4)), 1.0); }` });
    depthOnly = new THREE.MeshBasicMaterial({ colorWrite: false });
  }
  const copyMat = new THREE.ShaderMaterial({ vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }',
    fragmentShader: 'uniform sampler2D tSrc; varying vec2 vUv; void main(){ gl_FragColor = texture2D(tSrc, vUv); }', uniforms: { tSrc: { value: null } }, depthTest: false, depthWrite: false });

  const outMat = new THREE.ShaderMaterial({ vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }',
    fragmentShader: `uniform sampler2D tSrc; varying vec2 vUv; void main(){ gl_FragColor = vec4(texture2D(tSrc, vUv).rgb, 1.0);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
    }`, uniforms: { tSrc: { value: hdrRT ? hdrRT.texture : null } }, depthTest: false, depthWrite: false, toneMapped: true });
  // screen-space bounding box of the refractive objects (+ margin) -> scissor for the grab passes
  const bb = new THREE.Box3(), v3 = new THREE.Vector3();
  function glassRect() {
    let x0 = W, y0 = H, x1 = -1, y1 = -1;
    for (const m of glassObjs) {
      bb.copy(m.geometry.boundingBox).applyMatrix4(m.matrixWorld);
      for (let i = 0; i < 8; i++) {
        v3.set(i & 1 ? bb.max.x : bb.min.x, i & 2 ? bb.max.y : bb.min.y, i & 4 ? bb.max.z : bb.min.z).project(camera);
        if (v3.z > 1) continue;
        const sx = (v3.x * 0.5 + 0.5) * W, sy = (v3.y * 0.5 + 0.5) * H;
        x0 = Math.min(x0, sx); x1 = Math.max(x1, sx); y0 = Math.min(y0, sy); y1 = Math.max(y1, sy);
      }
    }
    const M = 72; x0 = Math.max(0, Math.floor(x0 - M)); y0 = Math.max(0, Math.floor(y0 - M)); x1 = Math.min(W, Math.ceil(x1 + M)); y1 = Math.min(H, Math.ceil(y1 + M));
    return x1 > x0 && y1 > y0 ? [x0, y0, x1 - x0, y1 - y0] : null;
  }

  const ST = {}; let lastRect = null;
  function renderAll() {
    const tA = performance.now(); let tB = tA, tC = tA;
    renderer.shadowMap.autoUpdate = false; renderer.shadowMap.needsUpdate = true;   // shadow maps exactly once per frame
    if (CFG.ao) {
      camera.layers.set(L_SCENE); renderer.shadowMap.needsUpdate = false;           // depth-only prepass needs no shadow maps
      scene.overrideMaterial = depthOnly; renderer.setRenderTarget(depthRT); renderer.render(scene, camera); scene.overrideMaterial = null;
      renderer.shadowMap.needsUpdate = true;
      aoMat.uniforms.uProj.value.copy(camera.projectionMatrix); aoMat.uniforms.uInvProj.value.copy(camera.projectionMatrixInverse);
      blurMat.uniforms.uInvProj.value.copy(camera.projectionMatrixInverse);
      quad.material = aoMat; renderer.setRenderTarget(aoRT); renderer.render(quadScene, quadCam);
      quad.material = blurMat; renderer.setRenderTarget(aoRT2); renderer.render(quadScene, quadCam);
      if (CFG.stageSync) sync(); tB = performance.now();
    }
    if (layered) {
      const r = glassRect(); lastRect = r;
      if (r) {
        for (const rt of [grabA, grabB]) { rt.scissor.set(...r); rt.scissorTest = true; rt.viewport.set(0, 0, W, H); }
        GRAB_U.uRect.value.set((r[0] + 1) / W, (r[1] + 1) / H, (r[0] + r[2] - 1) / W, (r[1] + r[3] - 1) / H);
        camera.layers.set(L_SCENE); camera.layers.enable(L_CHAR); camera.layers.enable(L_PROXY); renderer.setRenderTarget(grabA); renderer.render(scene, camera);           // background (+ shadow maps)
        quad.material = copyMat; copyMat.uniforms.tSrc.value = grabA.texture; renderer.setRenderTarget(grabB); renderer.render(quadScene, quadCam);
        camera.layers.set(L_LIQ); camera.layers.enable(L_BACK);
        const ac = renderer.autoClear, bgc = scene.background; renderer.autoClear = false; scene.background = null;   // Color backgrounds force a clear
        renderer.setRenderTarget(grabA); renderer.render(scene, camera); renderer.autoClear = ac; scene.background = bgc;
      }
      if (CFG.stageSync) { renderer.setRenderTarget(null); sync(); } tC = performance.now();
    } else tC = tB;
    camera.layers.enableAll(); camera.layers.disable(L_BACK);   // proxies stay enabled: r170 selects shadow casters by the MAIN camera's layers; they write no colour/depth
    if (hdrRT) {
      renderer.setRenderTarget(hdrRT); renderer.render(scene, camera);
      quad.material = outMat; renderer.setRenderTarget(null); renderer.render(quadScene, quadCam);
    } else { renderer.setRenderTarget(null); renderer.render(scene, camera); }
    sync();
    const tD = performance.now();
    ST.ao = tB - tA; ST.grab = tC - tB; ST.main = tD - tC; ST.char = CHS.ms || 0; ST.grabPx = lastRect ? lastRect[2] * lastRect[3] : 0;
  }

  T.compile0 = performance.now();
  renderer.compile(scene, camera);
  renderAll();            // warm-up (shader compilation) counted as initialization
  T.compile = performance.now() - T.compile0; delete T.compile0;

  window.BENCH = {
    ready: true, frames: sd.frames, initMs: performance.now() - t0, cfg: CFG, initStages: T, lmErrors: BENCH_LM.errors, charDebug: () => CHS, charFix: window.CHARFIX,
    gl: { renderer: gl.getParameter(gl.RENDERER), version: gl.getParameter(gl.VERSION), halfFloatRT: halfFloatOK },
    renderFrame(f) {
      const a = performance.now(); setFrame(f); const b = performance.now();
      renderAll();
      const c = performance.now();
      return { update: b - a, render: c - b, stages: { ...ST } };
    },
    capture() { const a = performance.now(); const u = renderer.domElement.toDataURL('image/png'); return { ms: performance.now() - a, data: u }; },
    info() { return renderer.info.render; },
    dumpShadow(i) {   // debug: per-face stats of a point light's packed-distance shadow atlas
      const L = lights[i], m = L.shadow.map, w = m.width, h = m.height, buf = new Uint8Array(w * h * 4);
      renderer.readRenderTargetPixels(m, 0, 0, w, h, buf); const fs = L.shadow.mapSize.x, out = [];
      const vps = L.shadow._viewports;
      for (const vp of vps) { let n = 0, near = 0, mn = 1;
        for (let y = vp.y * fs; y < (vp.y + 1) * fs; y += 4) for (let x = vp.x * fs; x < (vp.x + 1) * fs; x += 4) {
          const k = (y * w + x) * 4; const d = buf[k] / 255 / (256*256*256) * 0 + (buf[k]/255)*(1/(256*256*256))*0 + 0; // placeholder
          const v = buf[k] / 256 + buf[k+1] / 65536 + buf[k+2] / 16777216;
          n++; if (v < 0.03) near++; mn = Math.min(mn, v); }
        out.push({ vp: [vp.x, vp.y], minDepth: +mn.toFixed(5), fracNear: +(near / n).toFixed(3) }); }
      const mw = 512, mh = 256, mask = new Uint8Array(mw * mh);
      for (let y = 0; y < mh; y++) for (let x = 0; x < mw; x++) { const k = ((y * 8) * w + x * 8) * 4; mask[y * mw + x] = Math.min(255, Math.round((buf[k] / 256 + buf[k+1] / 65536) * 9 / 0.3 * 255)); }
      return { w, h, near: L.shadow.camera.near, far: L.shadow.camera.far, faces: out, mask: Array.from(mask) };
    },
  };
}
init().catch(e => { window.BENCH = { ready: false, error: String(e && e.stack || e) }; });
