// Shot renderer entry. URL: render.html?project=projects/video_001&shot=s03[&tail=8]
// Exposes window.PROD = { ready, error, frames, fps, initStages, renderFrame(f), capture(), stats() } for render_shot.py.
import * as THREE from 'three';
import { createStage, createMaterialKit, loadEnvironment } from './engine.js';
import { createShot } from './shot.js';
window.PROD = { ready: false };
async function init() {
  const t0 = performance.now(); const T = {};
  const Q = new URLSearchParams(location.search); const proj = '/' + Q.get('project').replace(/^\/+|\/+$/g, '') + '/';
  const plan = await (await fetch(proj + 'storyboard/shots.json')).json();
  const shot = plan.shots.find(s => s.id === Q.get('shot')); if (!shot) throw new Error('shot not found ' + Q.get('shot'));
  const fps = plan.fps || 30, W = plan.width || 720, H = plan.height || 1280;
  const frames = Math.round((shot.end - shot.start) * fps) + (+Q.get('tail') || 0);
  const stage = createStage(W, H); const kit = createMaterialKit(stage);
  const scene = new THREE.Scene(); scene.background = new THREE.Color(...(shot.background || [0, 0, 0]));
  const t1 = performance.now();
  const env = await loadEnvironment(stage, kit, proj + `environments/${shot.env}/bake/`, shot.state || 'default'); scene.add(env.root);
  scene.environment = env.mainEnv; T.env = performance.now() - t1; T.envDetail = env.T;
  const designs = {}; for (const c of shot.characters || []) { const id = c.design || c.id; designs[id] = await (await fetch(proj + `characters/${id}.json`)).json(); }
  const t2 = performance.now();
  const S = createShot(shot, { scene, env, kit, stage, designs, fps, frames, W, H, charStyle: plan.character_style }); T.shotSetup = performance.now() - t2; T.shotDetail = S.T;
  const glass = env.glassObjs;
  const t3 = performance.now(); S.setFrame(0); stage.renderer.compile(scene, S.camera); stage.render(scene, S.camera, glass); T.compile = performance.now() - t3;
  const charFix = Object.fromEntries(Object.entries(S.chars).map(([k, c]) => [k, c.fixStats]));
  const audit = Object.fromEntries(Object.entries(S.chars).map(([k, c]) => [k, c.rig.audit()]));
  window.PROD = { ready: true, frames, fps, W, H, shot: shot.id, initMs: performance.now() - t0, initStages: T, envStats: env.stats, gl: stage.info(), charFix, audit,
    renderFrame(f) { const a = performance.now(); S.setFrame(f); const b = performance.now(); const st = stage.render(scene, S.camera, glass); return { update: b - a, render: performance.now() - b, stages: { ...st }, chars: S.stats }; },
    capture() { const a = performance.now(); const d = stage.capture(); return { ms: performance.now() - a, data: d }; },
    pose(id, f) { const P = S.chars[id].rig.pose(f); return Object.fromEntries(Object.entries(P.J).filter(([, v]) => v && v.toArray).map(([k, v]) => [k, v.toArray()])); },   // debugging / QA
    camera(f) { const c = S.camAt(f / fps); return { pos: c.pos.toArray(), target: c.tgt.toArray(), fov: c.fov }; } };
}
init().catch(e => { window.PROD = { ready: false, error: String(e && e.stack || e) }; });
