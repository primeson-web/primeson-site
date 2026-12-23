// «Посудина заявок»: каждый шарик — обращение, розовые стали клиентами. Числа берутся из калькулятора.
import {makeStage} from './kit.js';
export async function mountJar(el, opt = {}) {
  const S = await makeStage(el, {...opt, fov: 26, z: 9}), {T, scene, lite, calm, cam} = S;
  const RV = 1.12, HV = 2.05, Y0 = -1.02, MAX = 80, rig = new T.Group(); scene.add(rig); cam.position.set(0, 2.5, 8.7); cam.lookAt(0, .02, 0);
  const SEG = lite ? 72 : 140, add = (g, m, y, cast = true) => { const o = new T.Mesh(g, m); o.position.y = y; o.castShadow = cast && !lite; o.receiveShadow = !lite; rig.add(o); return o; };
  const lathe = a => new T.LatheGeometry(a.map(p => new T.Vector2(p[0], p[1])), SEG), arc = (cx, cy, r, a, b, n = 7) => Array.from({length: n + 1}, (_, i) => { const t = a + (b - a) * i / n; return [cx + Math.cos(t) * r, cy + Math.sin(t) * r]; }), Q = Math.PI / 2;
  // основание с делениями, как на кольцах
  add(lathe([[0, -.3], [1.33, -.3], ...arc(1.36, -.24, .06, -Q, 0), ...arc(1.34, -.06, .08, 0, Q), [1.17, .02], [1.14, 0], [0, 0]]), S.shell, Y0);
  add(new T.TorusGeometry(1.16, .022, 10, SEG).rotateX(Q), S.core, Y0 + .02);
  const ticks = S.canvasTex(2048, 64, (x, w, h) => { x.fillStyle = '#fff'; for (let i = 0; i < 120; i++) { const b = i % 10 === 0; x.globalAlpha = b ? 1 : .6; x.fillRect(i / 120 * w, h * (b ? .1 : .3), b ? 4 : 2.5, h * (b ? .8 : .4)); } }); ticks.redraw();
  const markM = new T.MeshBasicMaterial({map: ticks, transparent: true, depthWrite: false}); add(new T.CylinderGeometry(1.4215, 1.4215, .12, SEG, 1, true), markM, Y0 - .15, false);
  // стекло: две стенки и металлический обод
  const glass = new T.MeshPhysicalMaterial({color: '#ffffff', roughness: .04, clearcoat: 1, clearcoatRoughness: .02, transparent: true, opacity: .1, depthWrite: false, side: T.BackSide}), front = glass.clone(); front.side = T.FrontSide;
  const gg = new T.CylinderGeometry(RV + .05, RV + .05, HV, SEG, 1, true); add(gg, glass, Y0 + HV / 2, false).renderOrder = 1; add(gg, front, Y0 + HV / 2, false).renderOrder = 5;
  add(new T.TorusGeometry(RV + .05, .035, 14, SEG).rotateX(Q), S.core, Y0 + HV);

  const skin = S.candy.clone(); skin.metalness = .55; skin.roughness = .16; // часть цвета рассеянная, чтобы розовые не темнели в ночной теме
  const balls = new T.InstancedMesh(new T.SphereGeometry(1, lite ? 22 : 32, lite ? 16 : 22), skin, MAX); balls.frustumCulled = false; balls.castShadow = balls.receiveShadow = !lite; rig.add(balls);
  const B = Array.from({length: MAX}, () => ({x: 0, y: 9, z: 0, px: 0, py: 9, pz: 0, s: 0, c: new T.Color(), to: new T.Color(), wait: 0, on: false}));
  B.forEach((b, i) => balls.setColorAt(i, b.c)); let N = 0, r = .2, rTo = .2, still = 0, awake = true, order = [], pink = 0;
  const plain = () => S.theme === 'dark' ? '#3d3848' : '#e9e3ee';
  function tint(now) { if (!now && B.some(b => b.on && b.wait > 0)) { B.forEach(b => b.to.set(plain())); return; } const live = B.filter(b => b.on).sort((a, b) => b.y - a.y); live.forEach((b, i) => { b.to.copy(i < pink ? S.grad(i / Math.max(1, pink)) : S.C(plain())); if (now) b.c.copy(b.to); }); }
  let seed = 7; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647;
  function phys(h) {
    const live = B.filter(b => b.on && b.wait <= 0), damp = .985; let mv = 0;
    for (const b of live) { b.hit = false; const vx = (b.x - b.px) * damp, vy = (b.y - b.py) * damp, vz = (b.z - b.pz) * damp; b.px = b.x; b.py = b.y; b.pz = b.z; b.x += vx; b.y += Math.max(-.12, vy - 9 * h * h); b.z += vz; }
    for (let it = 0; it < 6; it++) {
      for (let i = 0; i < live.length; i++) for (let j = i + 1; j < live.length; j++) { const a = live[i], b = live[j], dx = b.x - a.x, dy = b.y - a.y, dz = b.z - a.z, d2 = dx * dx + dy * dy + dz * dz, D = (a.s + b.s); if (d2 < D * D && d2 > 1e-9) { const d = Math.sqrt(d2), k = (D - d) / d * .5; a.x -= dx * k; a.y -= dy * k; a.z -= dz * k; b.x += dx * k; b.y += dy * k; b.z += dz * k; a.hit = b.hit = true; } }
      for (const b of live) { if (b.y < b.s) { b.y = b.s; b.hit = true; } const q = Math.hypot(b.x, b.z), lim = RV - b.s; if (q > lim) { b.x *= lim / q; b.z *= lim / q; } }
    }
    for (const b of live) { const d = Math.abs(b.x - b.px) + Math.abs(b.y - b.py) + Math.abs(b.z - b.pz); if (d < .0003 && b.hit) { // успокаиваем только лежащие: в верхней точке полёта скорость тоже мала
        b.px = b.x; b.py = b.y; b.pz = b.z; } if (b.y <= b.s + .002) { b.px += (b.x - b.px) * .2; b.pz += (b.z - b.pz) * .2; } mv = Math.max(mv, d); }
    return mv;
  }
  const o = new T.Object3D();
  function put() { B.forEach((b, i) => { o.position.set(b.x, Y0 + .01 + b.y, b.z); o.scale.setScalar(b.on && b.wait <= 0 ? Math.max(.0001, b.s) : .0001); o.updateMatrix(); balls.setMatrixAt(i, o.matrix); balls.setColorAt(i, b.c); }); balls.instanceMatrix.needsUpdate = true; balls.instanceColor.needsUpdate = true; }
  let spin = 0, vel = 0, acc = 0;
  S.onTheme = (t, L) => { markM.color.set(L.mark); glass.opacity = t === 'dark' ? .1 : .16; front.opacity = t === 'dark' ? .07 : .1; tint(calm || opt.capture); };
  S.step = dt => {
    acc += dt; let mv = 0, waiting = false;
    while (acc >= 1 / 120) { acc -= 1 / 120; B.forEach(b => { if (b.on) { if (b.wait > 0) { b.wait -= 1 / 120; waiting = true; if (b.wait <= 0) tintSoon = .5; } b.s += (r - b.s) * .06; } }); r += (rTo - r) * .05; if (awake) mv = Math.max(mv, phys(1 / 120)); }
    if (dt) { if (mv < .0026 && !waiting && Math.abs(rTo - r) < .001) still += dt; else still = 0; if (still > .5) { if (awake) tint(); awake = false; } }
    if (tintSoon > 0) { tintSoon -= dt; if (tintSoon <= 0) tint(); }
    let col = 0; B.forEach(b => { if (!b.on) return; b.c.lerp(b.to, Math.min(1, dt * 6)); col = Math.max(col, Math.abs(b.c.r - b.to.r) + Math.abs(b.c.g - b.to.g)); });
    if (!drag) { spin += vel; vel *= .93; } rig.rotation.y = spin; put(); return awake || waiting || tintSoon > 0 || col > .01 || Math.abs(vel) > .0003;
  };
  let tintSoon = 0;
  // drag крутит сосуд, нажатие встряхивает
  let drag = null; S.cv.style.cursor = 'grab';
  S.cv.addEventListener('pointerdown', e => { drag = {x: e.clientX, m: 0}; S.cv.setPointerCapture(e.pointerId); });
  S.cv.addEventListener('pointermove', e => { if (!drag) return; const d = e.clientX - drag.x; drag.x = e.clientX; drag.m += Math.abs(d); vel = d * .007; spin += vel; S.wake(); });
  S.cv.addEventListener('pointerup', () => { if (drag && drag.m < 6) shake(); drag = null; S.wake(); }); S.cv.addEventListener('pointercancel', () => { drag = null; });
  function shake() { if (calm) return; B.forEach(b => { if (b.on && b.wait <= 0) { b.py = b.y - .025 - rnd() * .03; b.px = b.x - (rnd() - .5) * .03; b.pz = b.z - (rnd() - .5) * .03; } }); awake = true; still = 0; tintSoon = 1.6; S.wake(); }
  // всего обращений и сколько из них клиенты; больше 80 — один шарик за несколько обращений
  S.set = (leads, clients) => {
    const per = Math.max(1, Math.ceil(leads / MAX)), n = Math.max(1, Math.round(leads / per)); pink = Math.min(n, Math.max(1, Math.round(clients / per)));
    rTo = Math.max(.165, Math.min(.36, Math.cbrt(3 * .47 * Math.PI * RV * RV * 1.42 / (4 * Math.PI * n)))); if (!N) r = rTo;
    B.forEach((b, i) => { if (i < n && !b.on) { const a = rnd() * 6.28, q = rnd() * .45; b.on = true; b.wait = (i - N) * .035 + .02; b.s = r; b.x = b.px = Math.cos(a) * q; b.z = b.pz = Math.sin(a) * q; b.y = HV + .5; b.py = b.y + .03; b.c.set(plain()); b.to.copy(b.c); } else if (i >= n) b.on = false; });
    N = n; awake = true; still = 0; tintSoon = .3;
    if (calm || opt.capture) { r = rTo; B.forEach(b => { b.s = r; }); for (let i = 0; i < 1500; i++) { B.forEach(b => { if (b.on && b.wait > 0) b.wait -= 1 / 120; }); phys(1 / 120); } tint(true); awake = false; tintSoon = 0; }
    S.wake(); return per;
  };
  S.info = () => ({n: N, r: +r.toFixed(3), awake, pink: B.filter(b => b.on && b.to.r - b.to.b > .1).length, top: +Math.max(...B.filter(b => b.on).map(b => b.y + b.s)).toFixed(2), out: B.filter(b => b.on && Math.hypot(b.x, b.z) + b.s > RV + .03).length});
  S.shake = shake; S.set(opt.leads || 40, opt.clients || 10); S.start(); return S;
}
