// «Редуктор»: планетарная передача. Солнце — сайт, сателлиты — SMM, реклама, SEO, корона — бренд.
// Зацепление настоящее: 18, 12 и 42 зуба, углы считаются из передаточных чисел.
import {makeStage} from './kit.js';
export async function mountGears(el, opt = {}) {
  const S = await makeStage(el, {...opt, fov: 26, z: 8.6}), {T, scene, lite, calm} = S, P2 = Math.PI * 2, Q = Math.PI / 2;
  const ZS = 18, ZP = 12, ZR = ZS + 2 * ZP, M = 2.6 / ZR, rs = M * ZS / 2, rp = M * ZP / 2, rr = M * ZR / 2, orbit = rs + rp, D = .3;
  const rig = new T.Group(); scene.add(rig);
  // профиль зуба: ножка, эвольвентный бок, скруглённая вершина
  function teeth(path, z, r, inner) {
    const root = inner ? r + 1.12 * M : r - 1.12 * M, tip = inner ? r - .92 * M : r + .92 * M, w = Math.PI / z, k = [[.70, 0], [.62, .16], [.55, .36], [.455, .56], [.34, .78], [.25, .95], [.19, 1]];
    let first = true; const pt = (a, rad) => { const x = Math.cos(a) * rad, y = Math.sin(a) * rad; first ? path.moveTo(x, y) : path.lineTo(x, y); first = false; };
    for (let i = 0; i < z; i++) { const a = i / z * P2; k.forEach(([h, t]) => pt(a - h * w, root + (tip - root) * t)); [...k].reverse().forEach(([h, t]) => pt(a + h * w, root + (tip - root) * t)); }
    path.closePath();
  }
  const ext = (sh, d, b = .02) => { const g = new T.ExtrudeGeometry(sh, {depth: d - 2 * b, bevelEnabled: true, bevelThickness: b, bevelSize: b * .7, bevelOffset: -b * .7, bevelSegments: lite ? 2 : 3, curveSegments: lite ? 40 : 80}); g.translate(0, 0, -d / 2 + b); return g; };
  const gear = (z, r, bore) => { const s = new T.Shape(); teeth(s, z, r, false); const h = new T.Path(); h.absarc(0, 0, bore, 0, P2, true); s.holes.push(h); return ext(s, D); };
  const ringS = new T.Shape(); ringS.absarc(0, 0, rr + .43, 0, P2, false); { const h = new T.Path(); teeth(h, ZR, rr, true); ringS.holes.push(h); }
  const ring = new T.Group(), sun = new T.Group(); rig.add(ring, sun);
  S.mesh(ring, ext(ringS, D + .06, .035), S.shell);
  const band = S.mesh(ring, new T.TorusGeometry(rr + .425, .022, 10, lite ? 100 : 200), S.core, false);
  const wall = S.core.clone(); wall.roughness = .42; wall.metalness = .35;
  // задняя крышка и водило: видно, на чём всё держится
  const back = S.mesh(rig, S.lathe([[0, 0], [rr + .2, 0], ...S.arc(rr + .2, .04, .04, -Q, Q, 5), [0, .08]]).rotateX(Q), wall); back.position.z = -D / 2 - .2;
  const arm = new T.Shape(); { const n = 90; for (let i = 0; i <= n; i++) { const a = i / n * P2, r = .5 + .62 * Math.pow(.5 + .5 * Math.cos(3 * (a - Q)), 2.2); i ? arm.lineTo(Math.cos(a) * r, Math.sin(a) * r) : arm.moveTo(Math.cos(a) * r, Math.sin(a) * r); } }
  const carrier = S.mesh(rig, ext(arm, .09, .02), S.core); carrier.position.z = -D / 2 - .07;

  const pink = S.candy.clone(); pink.metalness = .5; pink.roughness = .16; pink.color.set('#ea7fb6');
  const idle = S.core.clone(), glow = {smm: 0, ads: 0, seo: 0, brand: 0}; let pick = null;
  S.mesh(sun, gear(ZS, rs, .1), pink);
  const plate = r => S.lathe([[0, -.05], [r, -.05], ...S.arc(r - .03, .04, .03, 0, Q, 5), [0, .07]]).rotateX(Q);
  // шильдики не вращаются: их всегда можно прочитать
  const signs = []; const sign = (x, y, r, word, size) => { const g = new T.Group(); g.position.set(x, y, D / 2 + .05); rig.add(g); S.mesh(g, plate(r), S.shell); S.mesh(g, new T.TorusGeometry(r - .004, .013, 8, 60), S.core, false).position.z = .035;
    const t = S.canvasTex(512, 512, (c, w, h) => { c.fillStyle = S.theme === 'dark' ? '#f3f4f7' : '#221a28'; c.font = `800 ${size}px Unbounded, sans-serif`; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText(word, w / 2, h / 2 + size * .05); });
    const m = new T.Mesh(new T.CircleGeometry(r * .97, 40), new T.MeshBasicMaterial({map: t, transparent: true, toneMapped: false, depthWrite: false})); m.position.z = .074; g.add(m); signs.push(t); return g; };
  sign(0, 0, .4, 'САЙТ', 112);
  // шариковый подшипник между солнцем и шильдиком
  const nb = 16, bl = new T.InstancedMesh(new T.SphereGeometry(.036, 16, 12), S.core, nb), o = new T.Object3D(); for (let i = 0; i < nb; i++) { const a = i / nb * P2; o.position.set(Math.cos(a) * .445, Math.sin(a) * .445, D / 2 + .012); o.updateMatrix(); bl.setMatrixAt(i, o.matrix); } sun.add(bl);
  const names = [['smm', 'SMM', 120], ['ads', 'РЕКЛАМА', 68], ['seo', 'SEO', 128]], planets = names.map(([id, word, size], i) => { const phi = Q + i * P2 / 3, x = Math.cos(phi) * orbit, y = Math.sin(phi) * orbit, g = new T.Group(); g.position.set(x, y, 0); rig.add(g); const mat = idle.clone(); S.mesh(g, gear(ZP, rp, .08), mat); sign(x, y, .285, word, size); return {id, g, phi, mat}; });
  // надпись на короне
  const RT = lite ? 1024 : 2048, face = S.canvasTex(RT, RT, (c, w) => { const k = w / 2 / (rr + .43), R = (rr + .275) * k, word = 'БРЕНД', n = 4; c.translate(w / 2, w / 2); c.fillStyle = S.theme === 'dark' ? '#e9a6cc' : '#a3286f'; c.font = `800 ${.15 * k}px Unbounded, sans-serif`; c.textAlign = 'center'; c.textBaseline = 'middle';
    for (let j = 0; j < n; j++) for (let i = 0; i < word.length; i++) { c.save(); c.rotate(j / n * P2 + (i - 2) * .125); c.fillText(word[i], 0, -R); c.restore(); }
    c.fillStyle = S.LOOK[S.theme].mark; for (let i = 0; i < 160; i++) { const a = i / 160 * P2, u = ((a / P2 * n) % 1 + 1) % 1; if (u < .24 || u > .76) continue; c.save(); c.rotate(a); c.globalAlpha = .8; c.fillRect(-.004 * k, -R - .035 * k, .008 * k, (i % 10 ? .05 : .085) * k); c.restore(); } c.setTransform(1, 0, 0, 1, 0, 0); });
  const fg = new T.RingGeometry(rr + .16, rr + .4, lite ? 100 : 200, 1); { const p = fg.attributes.position, u = fg.attributes.uv; for (let i = 0; i < p.count; i++) u.setXY(i, p.getX(i) / (rr + .43) / 2 + .5, p.getY(i) / (rr + .43) / 2 + .5); }
  const fm = new T.Mesh(fg, new T.MeshBasicMaterial({map: face, transparent: true, toneMapped: false, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2})); fm.position.z = D / 2 + .031; ring.add(fm);

  let th = 0, vel = 0; const f = S.follow(), base = new T.Color(), hot = new T.Color('#f08abf');
  // фазы из условия «зуб против впадины»
  function mesh_() { sun.rotation.z = th; let r = 0; planets.forEach((p, i) => { const us = (p.phi - th) * ZS / P2, tp = p.phi + Math.PI - (.5 - us) * P2 / ZP; p.g.rotation.z = tp; if (!i) r = p.phi - ((p.phi - tp) * ZP / P2 + .5) * P2 / ZR; }); ring.rotation.z = r; }
  S.onTheme = (t, L) => { signs.forEach(x => x.redraw()); face.redraw(); base.set(t === 'dark' ? '#8f86a0' : L.core); wall.color.set(t === 'dark' ? '#3a3048' : '#e6c3cb'); };
  S.step = dt => {
    const mv = f.step(dt); th += vel * dt; vel *= Math.exp(-dt * 1.5); if (Math.abs(vel) < .004) vel = 0; mesh_();
    let g = 0; for (const k in glow) { const to = pick === k ? 1 : 0; glow[k] += (to - glow[k]) * (dt ? 1 - Math.exp(-dt * 8) : 1); g = Math.max(g, Math.abs(to - glow[k])); }
    planets.forEach(p => { p.mat.color.copy(base).lerp(hot, glow[p.id]); p.mat.emissive.set('#e678b5').multiplyScalar(glow[p.id] * .22); p.g.position.z = glow[p.id] * .02; }); band.material.color.copy(base).lerp(hot, glow.brand);
    rig.rotation.set(-.24 + f.y * .16, .36 + f.x * .28, 0); return mv || vel !== 0 || g > .005;
  };
  band.material = S.core.clone();
  let y0 = scrollY; if (!calm && !opt.capture) addEventListener('scroll', () => { const d = scrollY - y0; y0 = scrollY; vel = Math.max(-3, Math.min(3, vel + d * .006)); S.wake(); }, {passive: true});
  S.pick = k => { pick = k; if (k && !calm) vel = Math.min(3, Math.abs(vel) + 1.6); S.wake(); };
  S.el.style.cursor = 'pointer'; S.el.addEventListener('click', () => { if (!calm) { vel = 3; S.wake(); } });
  // самопроверка: корона должна совпасть по фазе со всеми тремя сателлитами
  S.check = () => planets.map(p => { const us = (p.phi - th) * ZS / P2, tp = p.phi + Math.PI - (.5 - us) * P2 / ZP, ur = (p.phi - ring.rotation.z) * ZR / P2, up = (p.phi - tp) * ZP / P2 + .5, d = ur - up; return Math.abs(d - Math.round(d)); });
  await S.fonts(); S.start(); return S;
}
