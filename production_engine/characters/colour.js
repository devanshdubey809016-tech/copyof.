// Display-referred character colours: the 2D characters are designed in display sRGB. The scene is AgX tone mapped, so a flat
// fill would come out greyer / desaturated. toScene() inverts three.js r170 AgXToneMapping (exact constants) so a design colour
// displays as authored at the shot exposure; lighting tints are then applied in scene-linear space before the tone mapper.
const M = (a, b, c) => v => [a[0] * v[0] + b[0] * v[1] + c[0] * v[2], a[1] * v[0] + b[1] * v[1] + c[1] * v[2], a[2] * v[0] + b[2] * v[1] + c[2] * v[2]];   // GLSL mat3 columns
const S2R = M([0.6274, 0.0691, 0.0164], [0.3293, 0.9195, 0.0880], [0.0433, 0.0113, 0.8956]);
const R2S = M([1.6605, -0.1246, -0.0182], [-0.5876, 1.1329, -0.1006], [-0.0728, -0.0083, 1.1187]);
const INSET = M([0.856627153315983, 0.137318972929847, 0.11189821299995], [0.0951212405381588, 0.761241990602591, 0.0767994186031903], [0.0482516061458583, 0.101439036467562, 0.811302368396859]);
const OUTSET = M([1.1271005818144368, -0.1413297634984383, -0.14132976349843826], [-0.11060664309660323, 1.157823702216272, -0.11060664309660294], [-0.016493938717834573, -0.016493938717834257, 1.2519364065950405]);
const MIN = -12.47393, MAX = 4.026069;
const poly = x => { const x2 = x * x, x4 = x2 * x2; return 15.5 * x4 * x2 - 40.14 * x4 * x + 31.96 * x4 - 6.868 * x2 * x + 0.4298 * x2 + 0.1191 * x - 0.00232; };
export function agx(c, exposure = 1) {
  let v = INSET(S2R(c.map(x => x * exposure))).map(x => Math.min(1, Math.max(0, (Math.log2(Math.max(x, 1e-10)) - MIN) / (MAX - MIN))));
  v = OUTSET(v.map(poly)).map(x => Math.pow(Math.max(0, x), 2.2));
  return R2S(v).map(x => Math.min(1, Math.max(0, x)));
}
export const srgb2lin = c => c.map(x => x <= 0.04045 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4));
const cache = new Map();
export function toScene(display, exposure = 1) {
  const key = display.join(',') + '|' + exposure; if (cache.has(key)) return cache.get(key);
  if (display.every(v => v <= 0.002)) { cache.set(key, [0, 0, 0]); return [0, 0, 0]; }
  const t = srgb2lin(display).map(x => Math.min(0.985, Math.max(0.00002, x)));
  let x = t.slice();
  for (let it = 0; it < 30; it++) {
    const f = agx(x, exposure); const r = t.map((v, i) => v - f[i]); if (Math.hypot(...r) < 1e-5) break;
    const J = [0, 1, 2].map(j => { const h = Math.max(1e-5, x[j] * 1e-3); const xp = x.slice(); xp[j] += h; const fp = agx(xp, exposure); return fp.map((v, i) => (v - f[i]) / h); });   // J[j][i] = d f_i / d x_j
    const a = [[J[0][0], J[1][0], J[2][0]], [J[0][1], J[1][1], J[2][1]], [J[0][2], J[1][2], J[2][2]]];
    const det = a[0][0] * (a[1][1] * a[2][2] - a[1][2] * a[2][1]) - a[0][1] * (a[1][0] * a[2][2] - a[1][2] * a[2][0]) + a[0][2] * (a[1][0] * a[2][1] - a[1][1] * a[2][0]);
    if (Math.abs(det) < 1e-12) break;
    const inv = [[(a[1][1] * a[2][2] - a[1][2] * a[2][1]) / det, (a[0][2] * a[2][1] - a[0][1] * a[2][2]) / det, (a[0][1] * a[1][2] - a[0][2] * a[1][1]) / det],
      [(a[1][2] * a[2][0] - a[1][0] * a[2][2]) / det, (a[0][0] * a[2][2] - a[0][2] * a[2][0]) / det, (a[0][2] * a[1][0] - a[0][0] * a[1][2]) / det],
      [(a[1][0] * a[2][1] - a[1][1] * a[2][0]) / det, (a[0][1] * a[2][0] - a[0][0] * a[2][1]) / det, (a[0][0] * a[1][1] - a[0][1] * a[1][0]) / det]];
    const dx = inv.map(row => row[0] * r[0] + row[1] * r[1] + row[2] * r[2]);
    x = x.map((v, i) => Math.max(1e-7, v + 0.8 * dx[i]));
  }
  cache.set(key, x); return x;
}
