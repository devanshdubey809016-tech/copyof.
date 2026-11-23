// Open water for shots: Gerstner ocean surface, storm sky dome, ship-frame motion, fog. Used by effects.js (type "ocean" / "sky").
// Wave sets come from the shot file (written by production_engine/utilities/ocean.py, the Python twin used to make ships ride the
// same waves). All authored coordinates are Blender Z-up metres; the shader evaluates waves in Blender (x, y) of the sea frame.
//
// shot effect:
// { "type": "ocean", "level": z | "level_keys": [[t, z], ...], "center": [x, y], "radius": 2500, "bounds": [x0, x1, y0, y1] (rect patch),
//   "waves": [[dir_deg, length_m, amp_m, steep, phase], ...], "time_offset": s, "detail": 0.35 (ripple normal strength),
//   "detail_scale": 1 (ripple/foam noise frequency; ~6-10 for close-ups of small floating props), "deep": [r,g,b], "scatter": [r,g,b], "foam": [r,g,b], "foam_amount": 0.5, "foam_bias": 0.0, "rough": 0.12, "env_intensity": 1,
//   "fog": { "color": [r,g,b], "density": 0.002 }, "motion": { "pivot": [x,y,z], "roll": [deg, period, phase], "pitch": [...], "heave": [m, period, phase] } }
// { "type": "sky", "zenith": [..], "horizon": [..], "cloud": [..], "cloud_dark": [..], "cover": 0.7, "wall": { "dir": deg, "width": deg, "height": 0.35 },
//   "sun": { "dir": deg, "elev": deg, "color": [..], "size": 0.02 }, "flash": [[t, decay_s, strength, dir_deg, elev_deg]], "speed": 0.01, "motion": (same as ocean) }
import * as THREE from 'three';
import { LAYERS } from './engine.js';

export const DEFAULT_WAVES = [[20, 60, 1.2, 0.5, 0.0], [45, 31, 0.6, 0.6, 1.3], [-5, 17, 0.3, 0.6, 2.1], [70, 9, 0.12, 0.7, 0.4], [10, 5, 0.05, 0.6, 3.0]];
const MAXW = 12;
const G = 9.81;

function waveUniforms(waves) {
  const W = (waves && waves.length ? waves : DEFAULT_WAVES).slice(0, MAXW);
  const A = [], B = [];
  const n = W.length;
  for (let i = 0; i < MAXW; i++) {
    if (i >= n) { A.push(new THREE.Vector4(1, 0, 0, 0)); B.push(new THREE.Vector4(0, 0, 0, 0)); continue; }
    const [dir, L, amp, steep, ph] = W[i]; const k = 2 * Math.PI / L; const w = Math.sqrt(G * k); const a = THREE.MathUtils.degToRad(dir);
    const Q = Math.min(1, (steep ?? 0.5)) / (k * Math.max(amp, 1e-4) * n);
    A.push(new THREE.Vector4(Math.cos(a), Math.sin(a), k, w)); B.push(new THREE.Vector4(amp, Q, ph ?? 0, 0));
  }
  return { uWA: { value: A }, uWB: { value: B }, uWN: { value: n } };
}

// motion of the sea/sky relative to a ship-mounted camera: the ship rolls/pitches/heaves, so the world appears to move the opposite way
export function shipMotion(m, t) {
  if (!m) return new THREE.Matrix4();
  const s = (v) => v ? v[0] * Math.sin(2 * Math.PI * t / v[1] + (v[2] ?? 0)) : 0;
  const roll = THREE.MathUtils.degToRad(s(m.roll)), pitch = THREE.MathUtils.degToRad(s(m.pitch)), heave = s(m.heave);
  const yaw = THREE.MathUtils.degToRad(m.heading ?? 0);   // ship heading in blender degrees (bow direction) for roll/pitch axes
  const p = m.pivot || [0, 0, 0]; const P = new THREE.Vector3(p[0], p[2], -p[1]);
  // ship axes (three): bow = (cos yaw, 0, -sin yaw); roll about bow axis, pitch about the beam axis
  const bow = new THREE.Vector3(Math.cos(yaw), 0, -Math.sin(yaw)), beam = new THREE.Vector3(Math.sin(yaw), 0, Math.cos(yaw));
  const q = new THREE.Quaternion().setFromAxisAngle(bow, roll).multiply(new THREE.Quaternion().setFromAxisAngle(beam, pitch));
  const M = new THREE.Matrix4().makeTranslation(P.x, P.y + heave, P.z).multiply(new THREE.Matrix4().makeRotationFromQuaternion(q)).multiply(new THREE.Matrix4().makeTranslation(-P.x, -P.y, -P.z));
  return M.invert();    // world relative to the ship
}

const GERSTNER = `
uniform vec4 uWA[${MAXW}]; uniform vec4 uWB[${MAXW}]; uniform int uWN; uniform float uT;
// p: blender xy (undisplaced). returns displacement (blender xyz)
vec3 gerstner( vec2 p ) { vec3 d = vec3( 0.0 );
  for ( int i = 0; i < ${MAXW}; i ++ ) { if ( i >= uWN ) break; vec4 a = uWA[ i ]; vec4 b = uWB[ i ];
    float ph = a.z * dot( a.xy, p ) - a.w * uT + b.z; float c = cos( ph ), s = sin( ph );
    d.xy += b.y * b.x * a.xy * c; d.z += b.x * s; }
  return d; }
// normal (blender) + jacobian (foam) at undisplaced p
vec4 gerstnerN( vec2 p ) { vec3 n = vec3( 0.0, 0.0, 1.0 ); float jxx = 1.0, jyy = 1.0, jxy = 0.0;
  for ( int i = 0; i < ${MAXW}; i ++ ) { if ( i >= uWN ) break; vec4 a = uWA[ i ]; vec4 b = uWB[ i ];
    float ph = a.z * dot( a.xy, p ) - a.w * uT + b.z; float c = cos( ph ), s = sin( ph ); float ka = a.z * b.x;
    n.x -= a.x * ka * c; n.y -= a.y * ka * c; n.z -= b.y * ka * s;
    jxx -= b.y * ka * a.x * a.x * s; jyy -= b.y * ka * a.y * a.y * s; jxy -= b.y * ka * a.x * a.y * s; }
  return vec4( normalize( n ), jxx * jyy - jxy * jxy ); }
float hsh( vec2 p ) { return fract( sin( dot( p, vec2( 127.1, 311.7 ) ) ) * 43758.5453 ); }
float vnoise( vec2 p ) { vec2 i = floor( p ), f = fract( p ); f = f * f * ( 3.0 - 2.0 * f );
  return mix( mix( hsh( i ), hsh( i + vec2( 1, 0 ) ), f.x ), mix( hsh( i + vec2( 0, 1 ) ), hsh( i + vec2( 1, 1 ) ), f.x ), f.y ); }
float fbm( vec2 p ) { float v = 0.0, a = 0.5; for ( int i = 0; i < 5; i ++ ) { v += a * vnoise( p ); p = p * 2.03 + vec2( 17.1, 9.2 ); a *= 0.5; } return v; }
`;

function polarGrid(radius, rings, segs, r0) {
  const pos = [], idx = [];
  const rr = [0]; for (let i = 1; i <= rings; i++) rr.push(r0 * Math.pow(radius / r0, (i - 1) / (rings - 1)));
  pos.push(0, 0, 0);
  for (let i = 1; i <= rings; i++) for (let j = 0; j < segs; j++) { const a = 2 * Math.PI * j / segs; pos.push(rr[i] * Math.cos(a), 0, -rr[i] * Math.sin(a)); }
  for (let j = 0; j < segs; j++) idx.push(0, 1 + j, 1 + (j + 1) % segs);
  for (let i = 1; i < rings; i++) for (let j = 0; j < segs; j++) { const a = 1 + (i - 1) * segs + j, b = 1 + (i - 1) * segs + (j + 1) % segs, c = a + segs, d = b + segs; idx.push(a, c, b, b, c, d); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx);
  g.setAttribute('normal', new THREE.Float32BufferAttribute(new Float32Array(pos.length).map((_, i) => i % 3 === 1 ? 1 : 0), 3)); return g;
}
function rectGrid(w, d, nx, ny) { const g = new THREE.PlaneGeometry(w, d, nx, ny); g.rotateX(-Math.PI / 2); return g; }

const levelAt = (d, t) => { const K = d.level_keys; if (!K || !K.length) return d.level ?? 0; if (t <= K[0][0]) return K[0][1]; if (t >= K[K.length - 1][0]) return K[K.length - 1][1];
  let i = 0; while (t > K[i + 1][0]) i++; const u = (t - K[i][0]) / (K[i + 1][0] - K[i][0]); const e = u * u * (3 - 2 * u); return K[i][1] + (K[i + 1][1] - K[i][1]) * e; };

export function createOcean(d, ctx) {
  const c = d.center || [0, 0];
  const geo = d.bounds ? rectGrid(d.bounds[1] - d.bounds[0], d.bounds[3] - d.bounds[2], d.res ? d.res[0] : Math.ceil((d.bounds[1] - d.bounds[0]) / 0.12), d.res ? d.res[1] : Math.ceil((d.bounds[3] - d.bounds[2]) / 0.12))
    : polarGrid(d.radius ?? 2500, d.rings ?? 200, d.segs ?? 256, d.r0 ?? 0.25);
  const cx = d.bounds ? (d.bounds[0] + d.bounds[1]) / 2 : c[0], cy = d.bounds ? (d.bounds[2] + d.bounds[3]) / 2 : c[1];
  const U = { ...waveUniforms(d.waves), uT: { value: 0 }, uC: { value: new THREE.Vector2(cx, cy) }, uLevel: { value: d.level ?? 0 },
    uDeep: { value: new THREE.Color(...(d.deep || [0.006, 0.014, 0.017])) }, uScat: { value: new THREE.Color(...(d.scatter || [0.012, 0.035, 0.032])) },
    uFoam: { value: new THREE.Color(...(d.foam || [0.75, 0.78, 0.78])) }, uFoamAmt: { value: d.foam_amount ?? 0.5 }, uFoamBias: { value: d.foam_bias ?? 0 },
    uDetail: { value: d.detail ?? 0.35 }, uDS: { value: d.detail_scale ?? 1 }, uRot: { value: new THREE.Matrix3() }, uEdge: { value: d.bounds ? 1 : 0 },
    uHalf: { value: new THREE.Vector2(d.bounds ? (d.bounds[1] - d.bounds[0]) / 2 : 1e6, d.bounds ? (d.bounds[3] - d.bounds[2]) / 2 : 1e6) } };
  const mat = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: d.rough ?? 0.12, metalness: 0, envMapIntensity: d.env_intensity ?? 1 });
  if (d.env !== false && ctx.env) {   // reflection probe nearest to the patch centre (a harbour probe would tint open water)
    const cT = new THREE.Vector3(cx, d.level ?? 0, -cy); let best = ctx.env.probes[0], bd = Infinity;
    for (const p of ctx.env.probes) { const dd = p.pos.value.distanceTo(cT); if (dd < bd) { bd = dd; best = p; } }
    mat.envMap = best.env; }
  mat.onBeforeCompile = s => {
    Object.assign(s.uniforms, U);
    s.vertexShader = GERSTNER + 'uniform vec2 uC; uniform float uLevel; varying vec2 vSea; varying float vH;\n' + s.vertexShader
      .replace('#include <beginnormal_vertex>', 'vec3 objectNormal = vec3( 0.0, 1.0, 0.0 );')
      .replace('#include <begin_vertex>', `vec2 pb = vec2( position.x, - position.z ) + uC; vSea = pb; vec3 dd = gerstner( pb ); vH = dd.z;
        vec3 transformed = vec3( pb.x + dd.x, uLevel + dd.z, - ( pb.y + dd.y ) );`);
    s.fragmentShader = GERSTNER + 'uniform vec3 uDeep; uniform vec3 uScat; uniform vec3 uFoam; uniform float uFoamAmt; uniform float uFoamBias; uniform float uDetail; uniform float uDS; uniform mat3 uRot; uniform float uEdge; uniform vec2 uHalf; uniform vec2 uC; varying vec2 vSea; varying float vH;\n'
      + s.fragmentShader
      .replace('#include <normal_fragment_begin>', `
        vec3 nb = gn.xyz;
        vec2 rp = vSea * 0.9 * uDS + vec2( uT * 0.6, uT * 0.25 ); float e = 0.08;
        float r0 = fbm( rp ), rx = fbm( rp + vec2( e, 0.0 ) ), ry = fbm( rp + vec2( 0.0, e ) );
        nb = normalize( nb + uDetail * vec3( -( rx - r0 ) / e, -( ry - r0 ) / e, 0.0 ) * 0.35 );
        vec3 nw = uRot * vec3( nb.x, nb.z, - nb.y );
        vec3 normal = normalize( ( viewMatrix * vec4( nw, 0.0 ) ).xyz ); vec3 nonPerturbedNormal = normal;
        float faceDirection = gl_FrontFacing ? 1.0 : - 1.0;`)
      .replace('#include <color_fragment>', `#include <color_fragment>
        vec4 gn = gerstnerN( vSea );
        float jac = gn.w; vec2 wd = uWA[ 0 ].xy; vec2 vS = vSea * uDS; vec2 sp = vec2( dot( vS, wd ), dot( vS, vec2( - wd.y, wd.x ) ) );
        float lace = fbm( vS * 1.9 + vec2( uT * 0.15, - uT * 0.1 ) ); float lace2 = vnoise( vS * 7.0 - uT * 0.3 );
        float crest = smoothstep( 0.82 + uFoamBias, 0.36 + uFoamBias, jac );
        float streak = smoothstep( 0.58, 0.78, fbm( sp * vec2( 0.045, 0.55 ) + vec2( - uT * 0.02, 0.0 ) ) ) * smoothstep( 0.35, 0.75, fbm( sp * vec2( 0.012, 0.09 ) + 3.1 ) );
        float foam = uFoamAmt * ( crest * smoothstep( 0.25, 0.65, lace + 0.25 * crest ) + 0.75 * streak * smoothstep( 0.4, 0.62, lace * 0.7 + lace2 * 0.3 ) );
        foam = clamp( foam, 0.0, 1.0 );
        if ( uEdge > 0.5 ) { vec2 q = abs( vSea - uC ) / uHalf; foam = max( foam, uFoamAmt * smoothstep( 0.86, 1.0, max( q.x, q.y ) ) ); }
        diffuseColor.rgb = mix( uDeep, uFoam, foam );`)
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\n roughnessFactor = mix( roughnessFactor, 0.85, foam );')
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
        { float crest = clamp( vH * 0.25 + 0.15, 0.0, 1.0 ); totalEmissiveRadiance += uScat * crest * ( 1.0 - foam ); }`);
  };
  mat.customProgramCacheKey = () => 'ocean' + (d.bounds ? 'R' : 'P');
  const mesh = new THREE.Mesh(geo, mat); mesh.frustumCulled = false; mesh.matrixAutoUpdate = false; mesh.receiveShadow = !!d.shadows; mesh.renderOrder = -1;
  ctx.scene.add(mesh);
  if (d.fog && ctx.scene) ctx.scene.fog = new THREE.FogExp2(new THREE.Color(...d.fog.color), d.fog.density);
  return { d, mesh, update(t) {
    U.uT.value = t + (d.time_offset ?? 0); U.uLevel.value = levelAt(d, t);
    const M = shipMotion(d.motion, t); mesh.matrix.copy(M); mesh.matrixWorldNeedsUpdate = true; U.uRot.value.setFromMatrix4(M);
  } };
}

export function createSky(d, ctx) {
  const geo = new THREE.SphereGeometry(1, 64, 32);
  const sunDir = new THREE.Vector3(0, -1, 0);   // blender dir deg (from +X CCW) -> three: x = cos, z = -sin
  if (d.sun) { const a = THREE.MathUtils.degToRad(d.sun.dir ?? 0), e = THREE.MathUtils.degToRad(d.sun.elev ?? 10); sunDir.set(Math.cos(a) * Math.cos(e), Math.sin(e), -Math.sin(a) * Math.cos(e)); }
  const FL = Array.from({ length: 4 }, () => new THREE.Vector4(0, 1, 0, 0));
  const U = { uZen: { value: new THREE.Color(...(d.zenith || [0.03, 0.035, 0.045])) }, uHor: { value: new THREE.Color(...(d.horizon || [0.16, 0.17, 0.18])) },
    uCl: { value: new THREE.Color(...(d.cloud || [0.2, 0.21, 0.22])) }, uClD: { value: new THREE.Color(...(d.cloud_dark || [0.03, 0.035, 0.04])) },
    uCover: { value: d.cover ?? 0.7 }, uT: { value: 0 }, uSpeed: { value: d.speed ?? 0.01 }, uRot: { value: new THREE.Matrix3() },
    uWall: { value: new THREE.Vector4(...(d.wall ? (() => { const a = THREE.MathUtils.degToRad(d.wall.dir ?? 0); return [Math.cos(a), Math.sin(a), THREE.MathUtils.degToRad(d.wall.width ?? 60), d.wall.height ?? 0.3]; })() : [1, 0, 0, 0])) },
    uSun: { value: sunDir }, uSunC: { value: new THREE.Color(...(d.sun ? d.sun.color || [3, 2.4, 1.6] : [0, 0, 0])) }, uSunS: { value: d.sun ? d.sun.size ?? 0.02 : 0 },
    uFl: { value: FL }, uBelow: { value: new THREE.Color(...(d.below || d.horizon || [0.1, 0.1, 0.1])) } };
  const mat = new THREE.ShaderMaterial({ uniforms: U, depthWrite: false, depthTest: true, side: THREE.BackSide, fog: false,
    vertexShader: 'varying vec3 vD; void main(){ vD = position; vec4 p = projectionMatrix * modelViewMatrix * vec4( position, 1.0 ); gl_Position = p.xyww; }',
    fragmentShader: `uniform vec3 uZen, uHor, uCl, uClD, uSunC, uBelow; uniform float uCover, uT, uSpeed, uSunS; uniform mat3 uRot; uniform vec4 uWall; uniform vec3 uSun; uniform vec4 uFl[4]; varying vec3 vD;
      float hsh( vec2 p ) { return fract( sin( dot( p, vec2( 127.1, 311.7 ) ) ) * 43758.5453 ); }
      float vn( vec2 p ) { vec2 i = floor( p ), f = fract( p ); f = f * f * ( 3.0 - 2.0 * f ); return mix( mix( hsh( i ), hsh( i + vec2( 1, 0 ) ), f.x ), mix( hsh( i + vec2( 0, 1 ) ), hsh( i + vec2( 1, 1 ) ), f.x ), f.y ); }
      float fbm( vec2 p ) { float v = 0.0, a = 0.5; for ( int i = 0; i < 6; i ++ ) { v += a * vn( p ); p = p * 2.07 + vec2( 3.1, 7.7 ); a *= 0.5; } return v; }
      void main() { vec3 D = normalize( uRot * normalize( vD ) ); float el = D.y;
        vec3 col = mix( uHor, uZen, pow( clamp( el, 0.0, 1.0 ), 0.55 ) );
        if ( el < 0.0 ) col = mix( uHor, uBelow, clamp( - el * 8.0, 0.0, 1.0 ) );
        vec2 cp = D.xz / max( el + 0.12, 0.06 );                       // cloud layer projection
        float t = uT * uSpeed; float n = fbm( cp * 0.9 + vec2( t, t * 0.4 ) ); float n2 = fbm( cp * 2.3 - vec2( t * 1.7, 0.0 ) + n );
        float cov = smoothstep( 1.0 - uCover, 1.0 - uCover + 0.35, n * 0.7 + n2 * 0.45 );
        float shade = clamp( 0.35 + 0.9 * ( n2 - 0.4 ), 0.0, 1.0 );
        vec3 cc = mix( uClD, uCl, shade );
        // hurricane wall: a dark towering bank in one direction
        vec2 hd = normalize( vec2( D.x, - D.z ) + 1e-5 ); float ang = acos( clamp( dot( hd, uWall.xy ), -1.0, 1.0 ) );
        float wall = uWall.w > 0.0 ? ( 1.0 - smoothstep( uWall.z * 0.6, uWall.z, ang ) ) * ( 1.0 - smoothstep( uWall.w * ( 0.75 + 0.5 * fbm( vec2( ang * 6.0, t ) ) ), uWall.w * 1.25, el ) ) : 0.0;
        cov = max( cov, wall ); cc = mix( cc, uClD * ( 0.6 + 0.8 * n2 ), wall * 0.85 );
        float fade = smoothstep( -0.02, 0.08, el );
        col = mix( col, cc, cov * fade );
        // sun disc + glow (through thin cloud)
        float sd = max( dot( D, normalize( uSun ) ), 0.0 ); col += uSunC * ( smoothstep( 1.0 - uSunS * 0.02, 1.0 - uSunS * 0.012, sd ) * ( 1.0 - cov * 0.85 ) + 0.18 * pow( sd, 14.0 ) + 0.05 * pow( sd, 3.0 ) );
        // lightning: lights the clouds around a direction
        for ( int i = 0; i < 4; i ++ ) { if ( uFl[ i ].w <= 0.0 ) continue; float a = max( dot( D, normalize( uFl[ i ].xyz ) ), 0.0 );
          col += vec3( 0.75, 0.8, 1.0 ) * uFl[ i ].w * ( pow( a, 6.0 ) * ( 0.4 + 1.2 * cov * n2 ) + 0.08 ); }
        gl_FragColor = vec4( col, 1.0 ); }` });
  const mesh = new THREE.Mesh(geo, mat); mesh.frustumCulled = false; mesh.renderOrder = -10; mesh.layers.set(LAYERS.SCENE); ctx.scene.add(mesh);
  const flashes = (d.flash || []).map(f => { const a = THREE.MathUtils.degToRad(f[3] ?? 0), e = THREE.MathUtils.degToRad(f[4] ?? 15); return { t0: f[0], dec: f[1], k: f[2] ?? 2, dir: new THREE.Vector3(Math.cos(a) * Math.cos(e), Math.sin(e), -Math.sin(a) * Math.cos(e)) }; });
  return { d, mesh, update(t, cam) {
    U.uT.value = t + (d.time_offset ?? 0); if (cam) mesh.position.copy(cam.position);
    const M = shipMotion(d.motion, t); U.uRot.value.setFromMatrix4(M.clone().invert());
    const act = flashes.map(f => { const dt = t - f.t0; const k = dt < 0 ? 0 : f.k * Math.min(1, dt / 0.03) * Math.exp(-dt / f.dec) * (0.75 + 0.25 * Math.sin(dt * 47)); return [f, k]; }).sort((a, b) => b[1] - a[1]).slice(0, 4);
    for (let i = 0; i < 4; i++) { const a = act[i]; if (a && a[1] > 0.001) FL[i].set(a[0].dir.x, a[0].dir.y, a[0].dir.z, a[1]); else FL[i].set(0, 1, 0, 0); }
  } };
}
