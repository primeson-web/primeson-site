// Первый экран v2: «Машина звернень». Шарики-люди из SMM, рекламы и SEO катятся по трубам через сайт в заявки.
import {makeStage} from './kit.js';
export async function mountMarble(el, opt = {}) {
  const narrow = opt.narrow ?? el.clientWidth / Math.max(1, el.clientHeight) < 1.25;
  const S = await makeStage(el, {...opt, fov: 24, fit: narrow ? [4.5, 6.75] : [10.1, 5.15], dir: narrow ? [0, .2, 1] : [.1, .24, 1], at: narrow ? [0, -.02, 0] : [.2, -.02, 0]}), {T, scene, lite, calm} = S, Q = Math.PI / 2;
  await S.fonts(); const rig = new T.Group(); scene.add(rig); const V = a => new T.Vector3(...a), BR = .118, RT = .172;
  const L = narrow ? {src: [[-1.42, 2.25, .1], [0, 2.62, -.55], [1.42, 2.25, .1]], gate: [0, .72, 0], gs: .74, gd: [0, -1, .75], hel: [0, 0], y0: .02, y1: -1.05, ves: [0, -2.62, 0], floor: -2.9, foot: false}
    : {src: [[-4.15, .95, .45], [-3.15, 1.75, -.55], [-2.25, 1.0, .9]], gate: [0, .42, 0], gs: .98, gd: [1, -.05, .5], hel: [2.2, 0], y0: .3, y1: -1.05, ves: [4.15, -1.62, .1], floor: -1.95, foot: true};
  // общая часть пути: ворота → спираль → посудина
  const HR = .74, TURNS = 2, hp = []; for (let i = 0; i <= 40; i++) { const a = Q - i / 40 * TURNS * 2 * Math.PI; hp.push([L.hel[0] + Math.cos(a) * HR, L.y0 + (L.y1 - L.y0) * i / 40, L.hel[1] + Math.sin(a) * HR]); }
  const shared = narrow ? [L.gate, [-.32, .3, .5], ...hp, [.42, -1.16, .52], [.1, -1.42, .05]] : [L.gate, [.85, .4, .18], [1.5, .35, .62], ...hp, [3.0, -1.02, .7], [3.75, -.72, .35], [4.12, -.78, .12]];
  const pre = narrow ? [[[-1.42, 1.75, .1], [-1.2, 1.2, .1], [-.55, 1.08, -.18]], [[0, 2.1, -.5], [0, 1.6, -.42]], [[1.42, 1.75, .1], [1.2, 1.2, .1], [.55, 1.08, -.18]]]
    : [[[-4.15, .45, .45], [-3.85, -.1, .5], [-2.9, -.3, .45], [-1.8, .1, .25]], [[-3.15, 1.25, -.55], [-2.7, .78, -.55], [-1.75, .62, -.3]], [[-2.25, .55, .9], [-2.0, .2, .8], [-1.4, .22, .4]]];
  const cols = ['#d388e6', '#e678b5', '#ffa683'], glass = S.glass();
  const sub = (p, a, b) => { const c = new T.Curve(); c.getPoint = (u, t = new T.Vector3()) => p.getPointAt(a + (b - a) * u, t); return c; };
  const zAxis = new T.Vector3(0, 0, 1), up = new T.Vector3(0, 1, 0), collar = S.lathe([[RT - .003, -.045], [RT + .025, -.045], ...S.arc(RT + .025, -.027, .018, -Q, 0, 3), ...S.arc(RT + .025, .027, .018, 0, Q, 3), [RT - .003, .045]], 48).rotateX(Q);
  const near = (p, q) => { let b = 0, m = 9e9; const v = V(q), t = new T.Vector3(); for (let i = 0; i <= 600; i++) { p.getPointAt(i / 600, t); const d = t.distanceToSquared(v); if (d < m) { m = d; b = i / 600; } } return b; };
  const paths = L.src.map((s, i) => { const p = new T.CatmullRomCurve3([[s[0], s[1] + .1, s[2]], ...pre[i], ...shared].map(V), false, 'centripetal'); p.arcLengthDivisions = 700; const ug = near(p, L.gate), len = p.getLength(), ue = ug - .62 * L.gs / len, us = .33 / len;
    const g = new T.TubeGeometry(sub(p, us, ue), lite ? 46 : 80, RT, lite ? 18 : 28, false); S.mesh(rig, g, glass[0], false).renderOrder = 1; S.mesh(rig, g, glass[1], false).renderOrder = 6;
    [0, .33, .66, 1].forEach(k => { const c = S.mesh(rig, collar, S.core), u = us + (ue - us) * k; p.getPointAt(u, c.position); c.quaternion.setFromUnitVectors(zAxis, p.getTangentAt(u)); }); return {p, len, ug}; });
  // источники: чаши-воронки на стойках
  const cup = S.lathe([[RT + .01, -.3], [RT + .05, -.3], [RT + .06, -.2], ...S.arc(.4, .06, .1, -Q * .7, 0, 5), [.52, .16], ...S.arc(.505, .17, .015, 0, Math.PI, 5), [.47, .13], [.4, .02], [.24, -.12], [RT, -.18]], lite ? 60 : 110);
  const queue = []; L.src.forEach((s, i) => { const g = new T.Group(); g.position.set(...s); rig.add(g); S.mesh(g, cup, S.shell); const r = S.mesh(g, new T.TorusGeometry(.5, .024, 10, 80).rotateX(Q), S.candyOf(cols[i])); r.position.y = .17; S.mesh(g, new T.TorusGeometry(.235, .02, 8, 60).rotateX(Q), S.core).position.y = -.2;
    [[.13, .1], [-.15, .06], [.02, -.17]].forEach(([x, z], k) => { const b = S.mesh(g, new T.SphereGeometry(BR, 24, 18), S.candyOf(cols[i])); b.position.set(x, .06 + k * .02, z); queue.push(b); });
    if (L.foot) { const h = s[1] - L.floor - .1, x = -.36, post = S.mesh(g, new T.CylinderGeometry(.042, .042, h, 18), S.metal); post.position.set(x, -h / 2 + .02, -.2); const f = S.mesh(g, S.lathe([[0, 0], [.27, 0], ...S.arc(.27, .03, .03, -Q, Q, 5), [0, .06]], 60), S.shell); f.position.set(x, -h, -.2); const sh = S.blob(1.1, .8, .55); sh.position.set(x, -h - .005, -.2); g.add(sh); }
    const t = S.tag(['SMM', 'Реклама', 'SEO'][i], narrow ? .27 : .29); t.position.set(narrow ? 0 : 0, narrow ? .47 : .5, .1); g.add(t); });
  // ворота «OO»: гироскоп из двух колец логотипа
  const gate = new T.Group(); gate.position.set(...L.gate); gate.scale.setScalar(L.gs); gate.quaternion.setFromUnitVectors(zAxis, V(L.gd).normalize()); rig.add(gate); const RA = S.bearing(18), hold = new T.Group(), RB = S.bearing(14); RB.scale.setScalar(.58); hold.add(RB); gate.add(RA, hold);
  if (L.foot) { const y = L.gate[1] - 1.24 * L.gs, h = y - L.floor; const p = S.mesh(rig, S.lathe([[0, 0], [.52, 0], ...S.arc(.52, .05, .05, -Q, Q, 5), [.2, .13], [.1, .3], [.085, h - .12], ...S.arc(.16, h - .04, .06, -Q, Q, 5), [0, h + .02]], 70), S.shell); p.position.set(L.gate[0], L.floor, L.gate[2]); const sh = S.blob(2, 1.3, .6); sh.position.set(L.gate[0], L.floor - .005, 0); rig.add(sh); }
  const tg = S.tag('Сайт', narrow ? .32 : .36); tg.position.set(L.gate[0] + (narrow ? 1.28 : 0), L.gate[1] + (narrow ? 0 : 1.52 * L.gs), .5); rig.add(tg);
  // рельс спирали: две проволоки и шпалы
  { const P = paths[0], u0 = P.ug + .55 * L.gs / P.len, u1 = narrow ? .965 : .95, N = lite ? 150 : 260, a = [], b = [], side = new T.Vector3(), n = new T.Vector3(), tan = new T.Vector3(), rungs = []; for (let i = 0; i <= N; i++) { const u = u0 + (u1 - u0) * i / N, c = P.p.getPointAt(u); P.p.getTangentAt(u, tan); side.crossVectors(tan, up).normalize(); n.crossVectors(side, tan).normalize(); a.push(c.clone().addScaledVector(side, .088).addScaledVector(n, -.1)); b.push(c.clone().addScaledVector(side, -.088).addScaledVector(n, -.1)); if (i % (lite ? 5 : 6) === 0) rungs.push([c.clone().addScaledVector(n, -.118), side.clone()]); }
    [a, b].forEach(k => S.mesh(rig, new T.TubeGeometry(new T.CatmullRomCurve3(k), N, .019, 7, false), S.metal)); const rg = new T.InstancedMesh(new T.CylinderGeometry(.012, .012, .2, 6), S.metal, rungs.length), o = new T.Object3D(); rungs.forEach(([p, s], i) => { o.position.copy(p); o.quaternion.setFromUnitVectors(up, s); o.updateMatrix(); rg.setMatrixAt(i, o.matrix); }); rig.add(rg); }
  // колонна внутри спирали
  { const bot = narrow ? L.y1 - .12 : L.floor, top = L.y0 + .32, h = top - bot, k = S.mesh(rig, S.lathe([[0, 0], ...(narrow ? [[.12, 0]] : [[.42, 0], ...S.arc(.42, .05, .05, -Q, Q, 5), [.17, .14]]), [.115, .34], [.115, h - .2], ...S.arc(.15, h - .1, .05, -Q, Q, 5), [.08, h], [0, h + .02]], 70), S.shell); k.position.set(L.hel[0], bot, L.hel[1]);
    for (let i = 1; i < 5; i++) { const r = S.mesh(rig, new T.TorusGeometry(.12, .014, 8, 50).rotateX(Q), S.core, false); r.position.set(L.hel[0], bot + h * (.2 + i * .14), L.hel[1]); } const ball = S.mesh(rig, new T.SphereGeometry(.13, 32, 24), S.candyOf('#ec82b6')); ball.position.set(L.hel[0], top + .12, L.hel[1]); if (L.foot) { const sh = S.blob(1.8, 1.2, .55); sh.position.set(L.hel[0], L.floor - .005, 0); rig.add(sh); } }
  // посудина с заявками
  const VR = .66, VH = .92, ves = new T.Group(); ves.position.set(...L.ves); rig.add(ves); const ped = S.pedestal(VR + .2, .26); ves.add(ped); { const c = new T.CylinderGeometry(VR, VR, VH, lite ? 60 : 110, 1, true); [0, 1].forEach(k => { const m = S.mesh(ves, c, glass[k], false); m.position.y = VH / 2; m.renderOrder = k ? 7 : 1; }); S.mesh(ves, new T.TorusGeometry(VR, .03, 12, lite ? 80 : 130).rotateX(Q), S.metal).position.y = VH; const sh = S.blob(2.5, 1.7, .6); sh.position.y = -.265; ves.add(sh); }
  const tv = S.tag('Звернення', narrow ? .29 : .33); tv.position.set(0, -.15, VR + .35); ves.add(tv);
  const slots = []; for (let l = 0; l < 4; l++) { for (let i = 0; i < 12; i++) { const a = i / 12 * 6.283 + l * .26; slots.push([Math.cos(a) * .5, BR + l * .2, Math.sin(a) * .5]); } for (let i = 0; i < 5; i++) { const a = i / 5 * 6.283 + l * .5; slots.push([Math.cos(a) * .24, BR + .02 + l * .2, Math.sin(a) * .24]); } } slots.sort((a, b) => a[1] - b[1] || Math.sin(a[0] * 91 + a[2] * 37) - Math.sin(b[0] * 91 + b[2] * 37));
  const MAX = slots.length, balls = new T.InstancedMesh(new T.SphereGeometry(BR, lite ? 20 : 32, lite ? 14 : 22), S.candyOf('#ffffff'), MAX), o = new T.Object3D(); balls.castShadow = !lite; balls.frustumCulled = false; rig.add(balls);
  const B = Array.from({length: MAX}, () => ({st: 0, k: 0})); B.forEach((_, i) => balls.setColorAt(i, S.C(cols[i % 3])));
  let count = 0, wait = 0, emit = 0, turn = 0, spin = 0, ga = 0, drain = 0, src = 0, landed = 0, gT = 0; const f = S.follow(), p0 = new T.Vector3();
  const launch = () => { const i = B.findIndex(b => b.st === 0); if (i < 0) return; const b = B[i]; b.st = 1; b.src = src++ % 3; b.d = 0; b.k = 1; b.hit = false; b.slot = count++; balls.setColorAt(i, S.C(cols[b.src])); balls.instanceColor.needsUpdate = true; spin = Math.min(3, spin + .25); };
  S.run = (n = 12) => { if (calm) return; if (count + wait + n > MAX) { drain = 1; } wait += n; S.wake(); };
  // стартовый вид: немного заявок уже собрано
  const fill = n => { for (let i = 0; i < n; i++) { const b = B[i]; b.st = 3; b.k = 1; b.slot = count++; b.src = src++ % 3; b.x = slots[b.slot]; balls.setColorAt(i, S.C(cols[b.src])); } };
  fill(opt.capture || calm ? 27 : 9);
  S.step = dt => {
    let busy = f.step(dt); emit -= dt; if (drain > 0) { busy = true; if (!B.some(b => b.st === 1 || b.st === 2)) { drain = Math.max(0, drain - dt * 1.6); B.forEach(b => { if (b.st === 3) { b.k = drain; if (!drain) { b.st = 0; b.k = 0; } } }); if (!drain) count = 0; } }
    else if (wait > 0) { busy = true; if (emit <= 0) { launch(); wait--; emit = .38; if (S.onSend) S.onSend(); } }
    spin *= Math.exp(-dt * .9); if (spin < .01) spin = 0; else busy = true; turn += spin * dt; RA.turn(turn); RB.turn(-turn * 1.3); ga += spin * dt * .7; hold.rotation.set(Math.sin(ga) * .5 + .25, Math.sin(ga * .8 + 1) * .5 + .2, 0);
    B.forEach((b, i) => { if (b.st === 1) { busy = true; const P = paths[b.src], u = b.d / P.len, sp = u < P.ug ? 2.1 : 3.1; b.d += dt * Math.min(sp, 1 + b.d * 1.6); if (!b.hit && u > P.ug) { b.hit = true; spin = Math.min(4, spin + 1.1); } if (b.d >= P.len) { b.st = 2; b.t = 0; b.from = P.p.getPointAt(1); b.x = slots[b.slot % MAX]; } else P.p.getPointAt(b.d / P.len, p0); }
      if (b.st === 2) { busy = true; b.t = Math.min(1, b.t + dt * 2.6); const [x, y, z] = b.x, e = b.t; p0.set(b.from.x + (L.ves[0] + x - b.from.x) * e, b.from.y + (L.ves[1] + y - b.from.y) * e * e, b.from.z + (L.ves[2] + z - b.from.z) * e); if (e === 1) { b.st = 3; landed++; if (S.onLand) S.onLand(landed); } }
      if (b.st === 3) p0.set(L.ves[0] + b.x[0], L.ves[1] + b.x[1], L.ves[2] + b.x[2]); if (!b.st) p0.set(0, -99, 0);
      o.position.copy(p0); o.scale.setScalar(b.st ? Math.max(.001, b.k) : .001); o.updateMatrix(); balls.setMatrixAt(i, o.matrix); }); balls.instanceMatrix.needsUpdate = true;
    rig.rotation.set(f.y * .06, (narrow ? 0 : -.03) + f.x * (narrow ? .2 : .13), 0); return busy;
  };
  S.el.style.cursor = 'pointer'; S.el.addEventListener('click', () => S.run(6)); S.start(); return S;
}
