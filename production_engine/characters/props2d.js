// Small hand-held props drawn in the character's 2D style (ink outline, flat fill). Large or story-defining objects should be
// 3D DYNAMIC objects attached to a hand in the shot instead (shot.objects[].attach). Each prop: draw() + points() (collision).
// Usage in a track: props: [{type: 'magnifier', hand: 'R', t0: 2.0, t1: 6.5, color: [...]}]
import * as THREE from 'three';
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);

function frame(P, h) {                       // hand frame: d = forearm direction, u = chest up, r = side
  const J = P.J, s = h.hand; const hd = J['hand' + s]; const d = hd.clone().sub(J['wrist' + s]).normalize();
  const u = P.frames.chest.u.clone(); const r = d.clone().cross(u).normalize(); const u2 = r.clone().cross(d).normalize();
  return { o: hd, d, u: u2, r, at: (x, y, z) => hd.clone().addScaledVector(r, x).addScaledVector(u2, y).addScaledVector(d, z) };
}
const quad3 = (cv, c, a, b, fill, shade, ow, extra = {}) => {   // 3D rectangle centre c, half-axes a, b
  if (cv.behind(c)) return;
  const pts = [c.clone().sub(a).sub(b), c.clone().add(a).sub(b), c.clone().add(a).add(b), c.clone().sub(a).add(b)].map(p => cv.proj(p));
  cv.quad(pts, fill, shade, ow, 2, 0, cv.proj(c).z, extra);
};

export const PROPS2D = {
  magnifier: {
    draw(cv, P, h, D, st) { const F = frame(P, h); const s = D.s;
      const h0 = F.at(0, 0, -0.02 * s), h1 = F.at(0, 0.15 * s, 0.02 * s); const rc = F.at(0, 0.24 * s, 0.03 * s);
      cv.seg(h0, h1, 0.014 * s, h.color || [0.18, 0.09, 0.05], st.OW);
      const ru = F.r.clone().multiplyScalar(0.07 * s), rv = F.u.clone().multiplyScalar(0.07 * s);
      cv.ell3(rc, ru, rv, [0.75, 0.88, 1.0], 0, 2, 0, { alpha: 0.28 });
      cv.ell3(rc, ru.clone().multiplyScalar(0.55), rv.clone().multiplyScalar(0.55), [1, 1, 1], 0, 3, 1.1, { alpha: 0.55, sm: 0 });
      cv.ell3(rc, ru, rv, h.rim || [0.75, 0.52, 0.22], st.OW, 3, 0.009 * cv.scale(rc) + st.OW); },
    points(P, h, D) { const F = frame(P, h); const s = D.s; const pts = [];
      for (let i = 0; i < 16; i++) { const a = i / 16 * 2 * Math.PI; pts.push([F.at(0.07 * s * Math.cos(a), 0.24 * s + 0.07 * s * Math.sin(a), 0.03 * s), 0.01]); }
      for (let i = 0; i < 5; i++) pts.push([F.at(0, 0.035 * s * i, 0), 0.014]); return pts; },
  },
  rod: {   // pointer, cane, rod, staff, pipe: {length, radius, color, angle (deg from forearm toward up)}
    draw(cv, P, h, D, st) { const F = frame(P, h); const L = (h.length ?? 0.6) * D.s; const a = THREE.MathUtils.degToRad(h.angle ?? 60);
      const dir = F.d.clone().multiplyScalar(Math.cos(a)).addScaledVector(F.u, Math.sin(a)); const b = F.o.clone().addScaledVector(dir, -(h.back ?? 0.1) * L);
      cv.seg(b, F.o.clone().addScaledVector(dir, L), (h.radius ?? 0.012) * D.s, h.color || [0.3, 0.2, 0.1], st.OW); },
    points(P, h, D) { const F = frame(P, h); const L = (h.length ?? 0.6) * D.s; const a = THREE.MathUtils.degToRad(h.angle ?? 60);
      const dir = F.d.clone().multiplyScalar(Math.cos(a)).addScaledVector(F.u, Math.sin(a)); return [0.25, 0.5, 0.75, 1].map(k => [F.o.clone().addScaledVector(dir, k * L), (h.radius ?? 0.012) * D.s]); },
  },
  paper: {
    draw(cv, P, h, D, st) { const F = frame(P, h); const C = P.frames.chest; const s = D.s; const c = F.o.clone().addScaledVector(C.u, 0.1 * s).addScaledVector(C.f, 0.02 * s);
      quad3(cv, c, C.r.clone().multiplyScalar(0.1 * s), C.u.clone().multiplyScalar(0.135 * s).addScaledVector(C.f, 0.04 * s), h.color || [0.95, 0.93, 0.86], [0.8, 0.78, 0.72], st.DW);
      for (let i = 0; i < 4; i++) { const y = 0.07 - i * 0.04; cv.seg(c.clone().addScaledVector(C.r, -0.06 * s).addScaledVector(C.u, y * s), c.clone().addScaledVector(C.r, 0.06 * s).addScaledVector(C.u, y * s), 0, st.ink, 0, { r: 0.7, alpha: 0.5 }); } },
    points(P, h, D) { const F = frame(P, h); return [[F.o.clone().addScaledVector(P.frames.chest.u, 0.1 * D.s), 0.05]]; },
  },
  book: {
    draw(cv, P, h, D, st) { const F = frame(P, h); const C = P.frames.chest; const s = D.s; const c = F.o.clone().addScaledVector(C.u, 0.06 * s);
      quad3(cv, c, C.r.clone().multiplyScalar(0.085 * s), C.u.clone().multiplyScalar(0.115 * s).addScaledVector(C.f, 0.03 * s), h.color || [0.45, 0.12, 0.1], [0.3, 0.08, 0.06], st.OW, { sm: 0 }); },
    points(P, h, D) { const F = frame(P, h); return [[F.o.clone().addScaledVector(P.frames.chest.u, 0.06 * D.s), 0.06]]; },
  },
  cup: {
    draw(cv, P, h, D, st) { const F = frame(P, h); const s = D.s; const c = F.o.clone().addScaledVector(P.frames.chest.u, 0.02 * s).addScaledVector(F.d, 0.02 * s);
      const U = P.frames.chest.u; cv.band(c.clone().addScaledVector(U, -0.045 * s), c.clone().addScaledVector(U, 0.05 * s), 0.035 * s, 0.04 * s, h.color || [0.9, 0.9, 0.88], [0.7, 0.7, 0.7], st.OW, 2, 2); },
    points(P, h, D) { const F = frame(P, h); return [[F.o.clone(), 0.05]]; },
  },
  phone: {
    draw(cv, P, h, D, st) { const F = frame(P, h); const C = P.frames.chest; const s = D.s; const c = F.o.clone().addScaledVector(C.u, 0.04 * s);
      quad3(cv, c, C.r.clone().multiplyScalar(0.035 * s), C.u.clone().multiplyScalar(0.07 * s), h.color || [0.08, 0.08, 0.1], [0.05, 0.05, 0.06], st.DW); },
    points(P, h, D) { const F = frame(P, h); return [[F.o.clone(), 0.04]]; },
  },
  press_camera: {   // 1940s press camera: body, lens/bellows, flash reflector + bulb; h.flash = [t0, t1] (seconds) lights the bulb
    draw(cv, P, h, D, st) { const C = P.frames.chest; const F = frame(P, h); const s = D.s;
      const c = F.o.clone().addScaledVector(C.u, 0.03 * s).addScaledVector(C.f, 0.05 * s);
      quad3(cv, c, C.r.clone().multiplyScalar(0.075 * s), C.u.clone().multiplyScalar(0.06 * s), h.color || [0.10, 0.10, 0.11], [0.06, 0.06, 0.07], st.OW, { sm: 0 });
      const lens = c.clone().addScaledVector(C.f, 0.07 * s);
      cv.band(c.clone().addScaledVector(C.f, 0.01 * s), lens, 0.045 * s, 0.035 * s, [0.16, 0.14, 0.12], [0.1, 0.09, 0.08], st.OW, 1, 0);
      cv.circ(lens, 0.027 * s, [0.55, 0.56, 0.6], [0.35, 0.36, 0.4], st.DW, 0);
      const fl = c.clone().addScaledVector(C.r, -0.11 * s).addScaledVector(C.u, 0.05 * s);   // flash gun on the side
      cv.seg(c.clone().addScaledVector(C.r, -0.07 * s), fl, 0.012 * s, [0.6, 0.6, 0.62], st.DW);
      const on = h.flash && P.t >= h.flash[0] && P.t <= h.flash[1];
      cv.ell3(fl.clone().addScaledVector(C.f, 0.02 * s), C.r.clone().multiplyScalar(0.07 * s), C.u.clone().multiplyScalar(0.07 * s), on ? [1, 1, 0.92] : [0.78, 0.79, 0.82], st.OW, 2, 0);
      cv.circ(fl.clone().addScaledVector(C.f, 0.03 * s), 0.022 * s, on ? [1, 1, 1] : [0.92, 0.92, 0.88], on ? [1, 1, 1] : [0.7, 0.7, 0.68], st.DW, 0); },
    points(P, h, D) { const F = frame(P, h); return [[F.o.clone().addScaledVector(P.frames.chest.f, 0.06 * D.s), 0.08]]; },
  },
  pencil: {
    draw(cv, P, h, D, st) { const F = frame(P, h); const s = D.s; const a = F.at(0, 0.075 * s, -0.05 * s), b = F.at(0, -0.01 * s, 0.052 * s);   // held for writing: eraser up/back, tip just ahead of the fingers
      cv.seg(a, b, 0.006 * s, h.color || [0.85, 0.65, 0.12], st.DW); cv.seg(b, F.at(0, -0.016 * s, 0.062 * s), 0.003 * s, [0.2, 0.2, 0.2], 0); },
    points(P, h, D) { const F = frame(P, h); return [[F.at(0, -0.01 * D.s, 0.052 * D.s), 0.01]]; },
  },
  flashlight: {
    draw(cv, P, h, D, st) { const F = frame(P, h); const s = D.s; const a = F.at(0, 0, -0.06 * s), b = F.at(0, 0, 0.1 * s);
      cv.seg(a, b, 0.018 * s, h.color || [0.25, 0.27, 0.3], st.OW); cv.circ(F.at(0, 0, 0.11 * s), 0.024 * s, [1, 0.96, 0.8], [0.9, 0.85, 0.6], st.DW, 0); },
    points(P, h, D) { const F = frame(P, h); return [[F.at(0, 0, 0.05 * D.s), 0.03]]; },
  },
  tool: {   // hammer / wrench style: handle + head
    draw(cv, P, h, D, st) { const F = frame(P, h); const s = D.s; const a = F.at(0, -0.05 * s, 0), b = F.at(0, 0.22 * s, 0);
      cv.seg(a, b, 0.013 * s, h.handle || [0.35, 0.22, 0.12], st.OW); cv.seg(F.at(-0.06 * s, 0.22 * s, 0), F.at(0.06 * s, 0.22 * s, 0), 0.022 * s, h.color || [0.45, 0.47, 0.5], st.OW); },
    points(P, h, D) { const F = frame(P, h); const s = D.s; return [[F.at(0, 0.22 * s, 0), 0.06], [F.at(0, 0.1 * s, 0), 0.02]]; },
  },
  box: {   // both hands should hold it (use reach2 / hold actions); drawn at the right hand
    draw(cv, P, h, D, st) { const C = P.frames.chest; const s = D.s; const c = P.J.handL.clone().lerp(P.J.handR, 0.5).addScaledVector(C.f, 0.06 * s);
      quad3(cv, c, C.r.clone().multiplyScalar((h.w ?? 0.3) / 2 * s), C.u.clone().multiplyScalar((h.h ?? 0.22) / 2 * s), h.color || [0.62, 0.45, 0.28], [0.45, 0.32, 0.2], st.OW); },
    points(P, h, D) { const c = P.J.handL.clone().lerp(P.J.handR, 0.5); return [[c, 0.12 * D.s]]; },
  },
};
PROPS2D.crutch = {   // forearm crutch: cuff on the forearm, grip at the hand, shaft to a tip on the ground slightly ahead
  draw(cv, P, h, D, st) { const s = h.hand; const hd = P.J['hand' + s], wr = P.J['wrist' + s], el = P.J['elbow' + s]; const fw = P.frames.body.f;
    const tip = hd.clone().addScaledVector(fw, (h.tip_fwd ?? 0.14) * D.s); tip.y = 0.012;
    const top = el.clone().lerp(wr, 0.35); const c = h.color || [0.62, 0.64, 0.68];
    cv.seg(top, hd, 0.012 * D.s, c, st.OW); cv.seg(hd, tip, 0.011 * D.s, c, st.OW); cv.seg(tip, tip.clone().add(new THREE.Vector3(0, 0.05 * D.s, 0)), 0.016 * D.s, [0.12, 0.12, 0.12], st.OW);
    cv.ell3(top, P.frames.body.r.clone().multiplyScalar(0.03 * D.s), P.frames.body.u.clone().multiplyScalar(0.03 * D.s), [0.15, 0.15, 0.17], st.OW, 3, 0.01 * cv.scale(top)); },
  points() { return []; },
};
PROPS2D.key = {   // small brass key pinched in the fingers, pointing along the forearm
  draw(cv, P, h, D, st) { const F = frame(P, h); const s = D.s; const c = h.color || [0.85, 0.66, 0.3];
    cv.seg(F.at(0, 0, 0.02 * s), F.at(0, 0, 0.065 * s), 0.006 * s, c, st.DW); cv.circ(F.at(0, 0, 0.012 * s), 0.014 * s, c, c, st.DW, 0); },
  points() { return []; },
};
PROPS2D.brush = {   // paint brush: wooden handle, steel ferrule, flat bristles (paint-loaded tip). {angle (deg from forearm toward up), paint: [r,g,b] | null}
    draw(cv, P, h, D, st) { const F = frame(P, h); const s = D.s; const a = THREE.MathUtils.degToRad(h.angle ?? 10);
      const dir = F.d.clone().multiplyScalar(Math.cos(a)).addScaledVector(F.u, Math.sin(a)); const at = k => F.o.clone().addScaledVector(dir, k * s);
      cv.seg(at(-0.07), at(0.06), 0.011 * s, h.color || [0.62, 0.36, 0.16], st.OW);
      cv.seg(at(0.06), at(0.1), 0.016 * s, [0.72, 0.72, 0.74], st.OW);
      const w = F.r.clone().multiplyScalar(0.022 * s); const b0 = at(0.1), b1 = at(0.165);
      const quad = (p0, p1, ww, col) => { const pts = [p0.clone().sub(ww), p0.clone().add(ww), p1.clone().add(ww.clone().multiplyScalar(0.85)), p1.clone().sub(ww.clone().multiplyScalar(0.85))].map(q => cv.proj(q)); cv.quad(pts, col, col, st.OW, 2, 0, cv.proj(p0).z); };
      if (!cv.behind(b0) && !cv.behind(b1)) { quad(b0, b1, w, [0.18, 0.13, 0.08]); if (h.paint !== null) quad(at(0.135), b1, w, h.paint || [0.97, 0.97, 0.95]); } },
    points(P, h, D) { const F = frame(P, h); const s = D.s; const a = THREE.MathUtils.degToRad(h.angle ?? 10);
      const dir = F.d.clone().multiplyScalar(Math.cos(a)).addScaledVector(F.u, Math.sin(a)); return [0.05, 0.12, 0.16].map(k => [F.o.clone().addScaledVector(dir, k * s), 0.015 * s]); },
};
PROPS2D.rifle = {   // bolt-action rifle held in one hand by the wrist of the stock: {angle (deg from forearm toward up), flip}
    draw(cv, P, h, D, st) { const F = frame(P, h); const s = D.s; const a = THREE.MathUtils.degToRad(h.angle ?? 70);
      const dir = F.d.clone().multiplyScalar(Math.cos(a)).addScaledVector(F.u, Math.sin(a)); const at = k => F.o.clone().addScaledVector(dir, k * s);
      const wood = h.color || [0.45, 0.24, 0.10], metal = [0.16, 0.16, 0.18];
      cv.seg(at(-0.30), at(-0.05), 0.032 * s, wood, st.OW); cv.seg(at(-0.06), at(0.32), 0.022 * s, wood, st.OW);
      cv.seg(at(0.0), at(0.72), 0.011 * s, metal, st.OW); cv.seg(at(-0.02), at(0.16), 0.019 * s, metal, st.OW); },
    points(P, h, D) { const F = frame(P, h); const s = D.s; const a = THREE.MathUtils.degToRad(h.angle ?? 70);
      const dir = F.d.clone().multiplyScalar(Math.cos(a)).addScaledVector(F.u, Math.sin(a)); return [-0.25, 0.2, 0.5, 0.7].map(k => [F.o.clone().addScaledVector(dir, k * s), 0.02 * s]); },
};
export function registerProp(name, def) { PROPS2D[name] = def; }
