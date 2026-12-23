// «Пневмопошта»: капсула наповнюється, поки людина заповнює форму, і летить трубою після надсилання.
import {makeStage} from './kit.js';
export async function mountTube(el, opt = {}) {
  const S = await makeStage(el, {...opt, fov: 26, z: 8.8}), {T, scene, lite, calm} = S, Q = Math.PI / 2;
  const rig = new T.Group(); scene.add(rig); const SEG = lite ? 60 : 120, V = a => new T.Vector3(...a), RT = .215;
  const path = new T.CatmullRomCurve3([[-1.12, -1.2, 0], [-1.12, -.72, 0], [-1.12, -.1, 0], [-.98, .72, .14], [-.2, 1.2, .36], [.52, .78, .42], [.44, .02, .2], [-.1, -.22, -.12], [-.52, .2, -.4], [-.2, .92, -.52], [.56, 1.16, -.4], [1.1, .6, -.14], [1.12, -.1, 0], [1.12, -.72, 0], [1.12, -1.2, 0]].map(V), false, 'centripetal'); path.arcLengthDivisions = 400;
  // стеклянная труба: задняя и передняя стенки, металлические муфты по длине
  const g = new T.TubeGeometry(path, lite ? 180 : 340, RT, lite ? 20 : 32, false), glass = new T.MeshPhysicalMaterial({color: '#ffffff', roughness: .03, clearcoat: 1, clearcoatRoughness: .02, transparent: true, opacity: .12, depthWrite: false, side: T.BackSide}), front = glass.clone(); front.side = T.FrontSide;
  S.mesh(rig, g, glass, false).renderOrder = 1; S.mesh(rig, g, front, false).renderOrder = 5;
  const z = new T.Vector3(0, 0, 1), at = (o, u) => { path.getPointAt(u, o.position); o.quaternion.setFromUnitVectors(z, path.getTangentAt(u)); };
  const collar = S.lathe([[RT - .004, -.05], [RT + .03, -.05], ...S.arc(RT + .03, -.03, .02, -Q, 0, 3), ...S.arc(RT + .03, .03, .02, 0, Q, 3), [RT - .004, .05]], lite ? 40 : 64).rotateX(Q);
  [.135, .25, .365, .48, .595, .71, .865].forEach(u => { const c = S.mesh(rig, collar, S.core); at(c, u); });
  // две станции на общем основании
  const stand = S.lathe([[0, -.17], [.5, -.17], ...S.arc(.52, -.12, .05, -Q, 0, 4), ...S.arc(.5, .03, .07, 0, Q, 5), [.34, .1], ...S.arc(.33, .2, .04, 0, Q, 4), [RT, .24], [RT, .1], [0, .1]], SEG), ticks = S.canvasTex(1024, 48, (x, w, h) => { x.fillStyle = '#fff'; for (let i = 0; i < 72; i++) { const b = i % 6 === 0; x.globalAlpha = b ? 1 : .6; x.fillRect(i / 72 * w, h * (b ? .1 : .3), b ? 4 : 2.5, h * (b ? .8 : .4)); } }); ticks.redraw();
  const markM = new T.MeshBasicMaterial({map: ticks, transparent: true, depthWrite: false}), rings = [];
  [-1, 1].forEach(s => { const b = new T.Group(); b.position.set(s * 1.12, -1.3, 0); rig.add(b); S.mesh(b, stand, S.shell); S.mesh(b, new T.CylinderGeometry(.5715, .5715, .1, SEG, 1, true), markM, false).position.y = -.045; const m = new T.MeshBasicMaterial({color: '#ffb08f', toneMapped: false}); const r = S.mesh(b, new T.TorusGeometry(.375, .018, 10, SEG).rotateX(Q), m, false); r.position.y = .105; rings.push({m, v: s < 0 ? 1 : 0}); });
  // капсула: металлические наконечники, стекло, внутри до трёх шариков
  const cap = new T.Group(); rig.add(cap); const end = S.lathe([[0, .08], ...S.arc(.155, .1, .02, -Q, 0, 3), [.165, .12], ...S.arc(.09, .23, .07, 0, Q, 5), [0, .3]], lite ? 32 : 56), pink = S.candy.clone(); pink.metalness = .5; pink.roughness = .14; pink.color.set('#ec82b6');
  [1, -1].forEach(s => { const e = S.mesh(cap, end, S.core); e.rotation.x = s * Q; e.position.z = s * .12; const r = S.mesh(cap, new T.TorusGeometry(.163, .016, 8, 40), pink, false); r.position.z = s * .2; });
  const cg = front.clone(); cg.opacity = .2; S.mesh(cap, new T.CylinderGeometry(.15, .15, .42, 40, 1, true).rotateX(Q), cg, false).renderOrder = 3;
  const beads = [0, 1, 2].map(i => { const b = S.mesh(cap, new T.SphereGeometry(.072, 24, 18), pink); b.position.z = (i - 1) * .13; b.material = pink.clone(); b.material.color.copy(S.grad(i / 4)); return {b, k: 0, to: 0}; });
  // искры прилёта
  const NP = lite ? 14 : 26, sp = new T.InstancedMesh(new T.SphereGeometry(.035, 10, 8), pink, NP), parts = Array.from({length: NP}, () => ({p: new T.Vector3(), v: new T.Vector3(), l: 0})), o = new T.Object3D(); sp.frustumCulled = false; rig.add(sp);
  const tags = [['Ви', -1.12], ['MOOD', 1.12]].map(([w, x]) => { const cw = w.length > 2 ? 300 : 190, t = S.canvasTex(cw, 110, (c, W, H) => { const d = S.theme === 'dark'; c.beginPath(); c.roundRect(3, 3, W - 6, H - 6, H / 2); c.fillStyle = d ? '#211c2b' : '#ffffff'; c.fill(); c.lineWidth = 3; c.strokeStyle = d ? 'rgba(255,255,255,.34)' : 'rgba(130,90,130,.42)'; c.stroke(); c.fillStyle = d ? '#f3f4f7' : '#16171d'; c.font = '800 48px Unbounded, sans-serif'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText(w, W / 2, H / 2 + 3); }), s = new T.Sprite(new T.SpriteMaterial({map: t, transparent: true, toneMapped: false, depthTest: false})); s.scale.set(cw / 110 * .23, .23, 1); s.position.set(x, -1.32, .75); s.renderOrder = 9; rig.add(s); return t; });

  const U0 = .075, U1 = .925, f = S.follow(); let u = U0, fly = -1, hold = 0, full = 0, pop = 0;
  const wait = new T.Color(), lit = new T.Color('#ffb08f'), q = new T.Quaternion();
  S.onTheme = (t, L) => { markM.color.set(L.mark); glass.color.set(t === 'dark' ? '#cfc2dc' : '#efc9da'); front.color.copy(glass.color); glass.opacity = t === 'dark' ? .2 : .34; front.opacity = t === 'dark' ? .14 : .2; tags.forEach(x => x.redraw()); wait.set(t === 'dark' ? '#4a4552' : '#cdbfd0'); };
  S.fill = a => { a.forEach((v, i) => { if (beads[i].to !== +v) { beads[i].to = +v; if (v) pop = 1; } }); full = a.filter(Boolean).length; S.wake(); };
  S.send = () => { if (calm || fly >= 0) return; fly = 0; hold = 0; S.wake(); };
  S.step = dt => {
    const mv = f.step(dt); let busy = mv; pop *= Math.exp(-dt * 6);
    if (fly >= 0) { busy = true;
      if (fly < 1) { fly = Math.min(1, fly + dt / 2.3); const e = fly < .5 ? 4 * fly ** 3 : 1 - (-2 * fly + 2) ** 3 / 2; u = U0 + (U1 - U0) * e; if (fly === 1) { path.getPointAt(U1, o.position); parts.forEach((p, i) => { const a = i / NP * 6.283; p.p.set(1.12, -1.02, 0); p.v.set(Math.cos(a) * (.7 + i % 3 * .25), 1.5 + i % 4 * .3, Math.sin(a) * (.7 + i % 3 * .25)); p.l = 1; }); } }
      else { hold += dt; if (hold > 2.2) { fly = -1; u = U0; pop = 1; } } }
    beads.forEach(b => { b.k += (b.to - b.k) * (dt ? 1 - Math.exp(-dt * 9) : 1); b.b.scale.setScalar(Math.max(.001, b.k)); if (Math.abs(b.to - b.k) > .005) busy = true; });
    at(cap, u); cap.scale.setScalar(1 + pop * .08); const v = fly >= 0 && fly < 1 ? Math.sin(fly * Math.PI) : 0; cap.scale.z *= 1 + v * .22; cap.rotateZ(fly >= 0 ? fly * 9 : 0);
    if (fly < 0 && !calm && !opt.capture && pop > .01) busy = true;
    rings[0].m.color.copy(wait).lerp(lit, fly < 0 ? .25 + full * .25 : 0); rings[1].m.color.copy(wait).lerp(lit, fly === 1 ? 1 : 0);
    parts.forEach((p, i) => { if (p.l > 0) { p.l -= dt * 1.1; p.v.y -= dt * 4.2; p.p.addScaledVector(p.v, dt); busy = true; } o.position.copy(p.p); o.rotation.set(0, 0, 0); o.scale.setScalar(Math.max(.0001, p.l)); o.updateMatrix(); sp.setMatrixAt(i, o.matrix); }); sp.instanceMatrix.needsUpdate = true;
    rig.rotation.set(.12 + f.y * .14, .16 + f.x * .3, 0); rig.position.y = .12; return busy;
  };
  S.cv.style.cursor = 'pointer'; S.cv.addEventListener('click', S.send);
  S.pose = (k, b) => { fly = -1; u = U0 + (U1 - U0) * k; S.fill(b); };
  await S.fonts(); S.start(); return S;
}
