// 3D-елемент «Два кільця»: два «O» з логотипа MOOD, зчеплені як підшипники.
// Своё освещение и материалы для тёмной и светлой темы; при смене темы свет в студии гаснет и загорается заново.
// Без файлов моделей: вся геометрия строится кодом. Подключение на другой странице:
//   import {mountRings} from './rings.js';  const r = await mountRings(element, {theme:'dark'});
//   r.setTheme('light'); r.pause(); r.play(); r.kick();
export async function mountRings(el, opt = {}) {
  const T = await import('three');
  const lite = matchMedia('(max-width:760px)').matches || matchMedia('(pointer:coarse)').matches;
  const calm = matchMedia('(prefers-reduced-motion:reduce)').matches;
  const R = new T.WebGLRenderer({antialias: true, alpha: true, powerPreference: 'high-performance', preserveDrawingBuffer: !!opt.capture});
  const maxDpr = lite ? 1.75 : 2; let dpr = Math.min(devicePixelRatio || 1, maxDpr);
  R.setPixelRatio(dpr); R.toneMapping = T.ACESFilmicToneMapping;
  R.shadowMap.enabled = !lite; R.shadowMap.type = T.PCFSoftShadowMap;
  const cv = R.domElement; cv.setAttribute('aria-hidden', 'true'); el.style.touchAction = 'pan-y'; el.appendChild(cv);

  const capture = !!opt.capture, bleed = opt.bleed ?? .15;
  // запас вокруг блока: canvas больше блока на долю BLD с каждой стороны, кадр тот же, но край сцену не обрезает. По ширине запас не шире поля до края экрана, чтобы не появлялась прокрутка вбок. Клики ловит сам блок
  const BLD = capture ? 0 : bleed; Object.entries({position: 'absolute', inset: 'auto', top: -BLD * 100 + '%', height: 100 + BLD * 200 + '%', margin: 0, 'max-width': 'none', 'pointer-events': 'none'}).forEach(([k, v]) => cv.style.setProperty(k, v));
  const scene = new T.Scene(), cam = new T.PerspectiveCamera(26, 1, .1, 50); cam.position.set(.1, 0, 7.95);
  const C = h => new T.Color(h), PINK = ['#d388e6', '#e678b5', '#ffa683'];
  const grad = t => { t = ((t % 1) + 1) % 1; const k = t < .5 ? t * 2 : 2 - t * 2; return k < .52 ? C(PINK[0]).lerp(C(PINK[1]), k / .52) : C(PINK[1]).lerp(C(PINK[2]), (k - .52) / .48); };

  // ---------- студия: софтбоксы, из которых получаются отражения ----------
  function studio(theme) {
    const s = new T.Scene(), dark = theme === 'dark'; s.background = C(dark ? '#050507' : '#cfc8d6');
    const box = (w, h, color, p, x, y, z) => { const m = new T.Mesh(new T.PlaneGeometry(w, h), new T.MeshBasicMaterial({color: C(color).multiplyScalar(p), side: T.DoubleSide})); m.position.set(x, y, z); m.lookAt(0, 0, 0); s.add(m); };
    if (dark) {
      box(7, 1.6, '#ffffff', 9, 0, 8, 3); box(1.1, 8, '#d388e6', 9, -8, 1, 2); box(1.1, 8, '#ffa683', 8, 8, 0, 1);
      box(9, .8, '#e678b5', 4, 0, -7, 3); box(3.4, 3.4, '#ffffff', 2.6, -3.5, 4, 8); box(.7, 7, '#e9d8ff', 5, -7, -1, -4); box(10, .6, '#ffffff', 3, 0, 3, -9);
    } else {
      box(12, 7, '#ffffff', 2.6, 0, 9, 2); box(4, 9, '#ffffff', 2.2, -9, 1, 3); box(4, 9, '#ffe9df', 1.9, 9, 0, 2); box(8, 5, '#ffffff', 1.2, 0, 1, 10);
      box(22, 18, '#ffffff', 1.9, 0, 0, -9); // светлый задник: край объекта растворяется в свете, а не темнеет
      // чёрные флаги: без них белое на светлом фоне теряет край
      box(.9, 9, '#2a2230', 1, -5.4, 0, 6.5); box(.9, 9, '#2a2230', 1, 5.4, 0, 6.5); box(12, 1.2, '#4a3c50', 1, 0, -7, 4); box(9, 1.5, '#e678b5', 1.2, 0, -8, 0);
    }
    const g = new T.PMREMGenerator(R), t = g.fromScene(s, dark ? .025 : .035).texture; g.dispose(); return t;
  }
  const envs = {}, env = t => envs[t] || (envs[t] = studio(t));

  // ---------- материалы ----------
  const phys = o => new T.MeshPhysicalMaterial(o);
  const shell = phys({roughness: .2, clearcoat: 1, clearcoatRoughness: .04, iridescenceIOR: 1.6, iridescenceThicknessRange: [180, 420]});
  const core = phys({metalness: 1, roughness: .3, anisotropy: lite ? 0 : .7});
  const candy = phys({color: '#ffffff', metalness: 1, roughness: .1, clearcoat: 1, clearcoatRoughness: .05});
  const thread = new T.MeshBasicMaterial({vertexColors: true, toneMapped: false, transparent: true});
  const markM = phys({transparent: true, roughness: .35, metalness: .2, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2});
  const textM = new T.MeshBasicMaterial({transparent: true, toneMapped: false, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2});
  const LOOK = {
    dark: {shell: '#07070a', shellMetal: .15, irid: .55, core: '#4a4552', mark: '#b9b2c4', markO: .75, glow: 1, key: 1.5, keyC: '#ffffff', a: 14, b: 11, text: '#ffffff', exp: 1.12, env: 1.05, shadow: .8},
    light: {shell: '#f6f1f7', shellMetal: 0, irid: .5, core: '#d9a9b4', mark: '#7a6680', markO: .8, glow: .95, text: '#c487a6', key: 2.6, keyC: '#fff6ee', a: 5, b: 5, exp: .98, env: .72, shadow: .8}
  };

  // ---------- геометрия одного кольца: внешняя обойма, внутренняя обойма, шарики в дорожке ----------
  const SEG = lite ? 120 : 220, H = .17, BR = .118;
  // дуга дорожки: ложе шарика, выточенное в торце обоймы
  const race = (edge, out) => { const a = [], n = 14, half = Math.sqrt(Math.max(0, BR * 1.05 * BR * 1.05 - (edge - 1) ** 2)); for (let i = 0; i <= n; i++) { const z = -half + 2 * half * i / n; a.push([1 + out * Math.sqrt(BR * 1.05 * BR * 1.05 - z * z), z]); } return a; };
  const round = (cx, cy, r, a0, a1, n = 7) => Array.from({length: n + 1}, (_, i) => { const a = a0 + (a1 - a0) * i / n; return [cx + Math.cos(a) * r, cy + Math.sin(a) * r]; });
  function lathe(pts) { const g = new T.LatheGeometry(pts.slice().reverse().map(p => new T.Vector2(p[0], p[1])), SEG); g.rotateX(Math.PI / 2); return g; }
  const P = Math.PI, r1 = 1.075, r2 = 1.25, c1 = .045, c0 = .02;
  const outerG = lathe([...race(r1, 1), ...round(r1 + c0, H - c0, c0, P, P / 2, 4), ...round(r2 - c1, H - c1, c1, P / 2, 0), ...round(r2 - c1, -H + c1, c1, 0, -P / 2), ...round(r1 + c0, -H + c0, c0, -P / 2, -P, 4), race(r1, 1)[0]]);
  const q1 = .925, q2 = .765;
  const innerG = lathe([...race(q1, -1).reverse(), ...round(q1 - c0, -H + c0, c0, 0, -P / 2, 4), ...round(q2 + c1, -H + c1, c1, -P / 2, -P), ...round(q2 + c1, H - c1, c1, P, P / 2), ...round(q1 - c0, H - c0, c0, P / 2, 0, 4), race(q1, -1).at(-1)]);
  const ballG = new T.SphereGeometry(BR, lite ? 24 : 36, lite ? 16 : 24);
  const threadG = new T.TorusGeometry(1, .02, 8, SEG); { const n = threadG.attributes.position.count, a = new Float32Array(n * 3), p = threadG.attributes.position; for (let i = 0; i < n; i++) { const c = grad(Math.atan2(p.getY(i), p.getX(i)) / (2 * P)); a.set([c.r, c.g, c.b], i * 3); } threadG.setAttribute('color', new T.BufferAttribute(a, 3)); }

  const tex = (w, h, draw) => { const c = document.createElement('canvas'); c.width = w; c.height = h; const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; t.anisotropy = R.capabilities.getMaxAnisotropy(); t.redraw = () => { const x = c.getContext('2d'); x.clearRect(0, 0, w, h); draw(x, w, h); t.needsUpdate = true; }; t.redraw(); return t; };
  // лазерная разметка на торце: 120 рисок, каждая десятая длиннее
  const S = lite ? 1024 : 2048, faceT = tex(S, S, x => { x.translate(S / 2, S / 2); x.strokeStyle = '#fff'; const k = S / 2 / r2; for (let i = 0; i < 120; i++) { const a = i / 120 * 2 * P, big = i % 10 === 0; x.lineWidth = (big ? .011 : .006) * k; x.globalAlpha = big ? 1 : .6; x.beginPath(); x.moveTo(Math.cos(a) * 1.125 * k, Math.sin(a) * 1.125 * k); x.lineTo(Math.cos(a) * (big ? 1.185 : 1.158) * k, Math.sin(a) * (big ? 1.185 : 1.158) * k); x.stroke(); } x.setTransform(1, 0, 0, 1, 0, 0); });
  const faceG = new T.RingGeometry(1.105, 1.2, SEG, 1); { const p = faceG.attributes.position, u = faceG.attributes.uv; for (let i = 0; i < p.count; i++) u.setXY(i, p.getX(i) / r2 / 2 + .5, p.getY(i) / r2 / 2 + .5); }
  // надпись по ободу
  const words = opt.words || 'МАРКЕТИНГ  •  САЙТИ  •  БРЕНДИНГ  •  ';
  const TW = lite ? 2048 : 4096, TH = TW / 32, textT = tex(TW, TH, (x, w, h) => { const g = x.createLinearGradient(0, 0, w, 0); for (let i = 0; i <= 8; i++) g.addColorStop(i / 8, '#' + grad(i / 4).getHexString()); x.fillStyle = g; x.font = `800 ${h * .62}px Unbounded, sans-serif`; x.textBaseline = 'middle'; const all = words + words, m = x.measureText(all).width; x.save(); x.scale(w / m, 1); x.fillText(all, 0, h * .54); x.restore(); });
  const bandG = new T.CylinderGeometry(r2 + .001, r2 + .001, .2, SEG, 1, true); bandG.rotateX(-P / 2);

  const NB = 18, dummy = new T.Object3D();
  function ring() {
    const g = new T.Group(), out = new T.Group(), inn = new T.Group(); g.add(out, inn);
    const add = (p, geo, m, cast = true) => { const o = new T.Mesh(geo, m); o.castShadow = cast && !lite; o.receiveShadow = !lite; p.add(o); return o; };
    add(out, outerG, shell); add(inn, innerG, core); add(g, threadG, thread, false);
    [1, -1].forEach(s => { const f = add(out, faceG, markM, false); f.position.z = s * (H + .0006); if (s < 0) f.rotation.y = P; });
    add(out, bandG, textM, false);
    const balls = new T.InstancedMesh(ballG, candy, NB); balls.castShadow = balls.receiveShadow = !lite; balls.frustumCulled = false;
    for (let i = 0; i < NB; i++) balls.setColorAt(i, grad(i / NB)); g.add(balls);
    return {g, out, inn, balls, a: 0, place(a) { for (let i = 0; i < NB; i++) { const t = a + i / NB * 2 * P; dummy.position.set(Math.cos(t), Math.sin(t), 0); dummy.updateMatrix(); balls.setMatrixAt(i, dummy.matrix); } balls.instanceMatrix.needsUpdate = true; }};
  }
  const rig = new T.Group(), A = ring(), B = ring(); scene.add(rig); rig.add(A.g, B.g);
  A.g.position.x = -.5; B.g.position.x = .5; B.g.rotation.x = P / 2;

  const key = new T.DirectionalLight('#fff', 1); key.position.set(-2.5, 5, 5); scene.add(key);
  if (!lite) { key.castShadow = true; key.shadow.mapSize.set(2048, 2048); key.shadow.radius = 5; key.shadow.bias = -.0005; key.shadow.normalBias = .012; Object.assign(key.shadow.camera, {left: -2.4, right: 2.4, top: 2.4, bottom: -2.4, near: 2, far: 13}); }
  const la = new T.PointLight('#d388e6', 1, 9, 2), lb = new T.PointLight('#ffa683', 1, 9, 2); la.position.set(-3, .4, 1.6); lb.position.set(3, -.8, 1.8); scene.add(la, lb);

  let theme = opt.theme === 'light' ? 'light' : 'dark', dim = 0, dimTo = 1, next = null;
  function wear(t) {
    theme = t; const L = LOOK[t]; scene.environment = env(t);
    shell.color.set(L.shell); shell.metalness = L.shellMetal; shell.iridescence = L.irid; core.color.set(L.core);
    markM.color.set(L.mark); markM.map = faceT; markM.opacity = L.markO; textM.map = textT; textM.color.set(L.text);
    key.color.set(L.keyC); key.shadow.intensity = L.shadow;
  }
  function light() { const L = LOOK[theme], k = dim; R.toneMappingExposure = L.exp; scene.environmentIntensity = L.env * (.04 + .96 * k); key.intensity = L.key * k; la.intensity = L.a * k; lb.intensity = L.b * k; const g = L.glow * (theme === 'dark' ? .45 + .55 * k : k * .9 + .1); thread.opacity = g; textM.opacity = g; }
  wear(theme); dim = 1;

  // ---------- управление ----------
  const mx = {x: 0, y: 0}, sm = {x: 0, y: 0}; let drag = null, spin = 0, vel = 0, boost = 0, t = 0;
  const fine = matchMedia('(pointer:fine)').matches;
  if (fine && !calm) addEventListener('pointermove', e => { const r = el.getBoundingClientRect(); mx.x = Math.max(-1, Math.min(1, (e.clientX - r.left - r.width / 2) / innerWidth * 2)); mx.y = Math.max(-1, Math.min(1, (e.clientY - r.top - r.height / 2) / innerHeight * 2)); }, {passive: true});
  el.style.cursor = 'grab';
  el.addEventListener('pointerdown', e => { drag = {x: e.clientX, m: 0}; el.setPointerCapture(e.pointerId); el.style.cursor = 'grabbing'; });
  el.addEventListener('pointermove', e => { if (!drag) return; const d = e.clientX - drag.x; drag.x = e.clientX; drag.m += Math.abs(d); vel = d * .006; spin += vel; wake(); });
  const end = () => { if (drag && drag.m < 6) kick(); drag = null; el.style.cursor = 'grab'; };
  el.addEventListener('pointerup', end); el.addEventListener('pointercancel', () => { drag = null; });
  function kick() { boost = 1; if (paused) { A.a += .35; B.a -= .35; } wake(); }

  function pose() {
    sm.x += (mx.x - sm.x) * .06; sm.y += (mx.y - sm.y) * .06;
    rig.rotation.set(.5 + Math.sin(t * .31) * .1 + sm.y * .22, -.62 + spin + Math.sin(t * .23) * .28 + sm.x * .35, .42 + Math.sin(t * .19) * .06);
    rig.position.y = Math.sin(t * .6) * .035;
    A.place(A.a); B.place(B.a); A.out.rotation.z = A.a * .35; B.out.rotation.z = B.a * .35 + .5; A.inn.rotation.z = -A.a * .6; B.inn.rotation.z = -B.a * .6;
  }
  let paused = calm, seen = true, raf = 0, last = 0, slow = 0, n = 0;
  function frame(now) {
    raf = 0; const dt = Math.max(0, Math.min(.05, (now - last) / 1000 || .016)); last = now;
    if (!paused) { t += dt; const v = dt * (.28 + boost * 5); A.a += v; B.a -= v; }
    boost *= Math.exp(-dt * 1.7); if (boost < .002) boost = 0; if (!drag) { spin += vel; vel *= .94; if (Math.abs(vel) < .0002) vel = 0; }
    if (next) { dimTo = 0; if (dim < .02) { wear(next); next = null; dimTo = 1; } }
    if (calm) dim = dimTo; else dim += Math.max(-dt * 4.5, Math.min(dt * 2.2, dimTo - dim));
    light(); pose(); R.render(scene, cam);
    // автокачество: если кадры стабильно дольше 24 мс, снижаем разрешение
    if (!paused && n++ > 20) { slow = slow * .95 + dt * .05; if (n > 80 && slow > .024 && dpr > .9) { dpr = Math.max(.9, dpr * .8); R.setPixelRatio(dpr); size(); R.render(scene, cam); n = 0; slow = 0; } }
    if (seen && !document.hidden && (!paused || boost || vel || drag || next || Math.abs(dim - dimTo) > .001)) raf = requestAnimationFrame(frame);
  }
  function wake() { if (!raf && seen && !document.hidden) { last = performance.now(); raf = requestAnimationFrame(frame); } }
  function size() { const w = el.clientWidth, h = el.clientHeight, K = 1 + 2 * BLD; if (!w || !h) return; const r = el.getBoundingClientRect(), b = BLD ? Math.max(0, Math.min(BLD, r.left / w, (document.documentElement.clientWidth - r.right) / w)) : 0, J = 1 + 2 * b; cv.style.left = -b * 100 + '%'; cv.style.width = J * 100 + '%'; R.setSize(w * J, h * K, false); cam.aspect = w / h; cam.setViewOffset(w, h, -b * w, -BLD * h, w * J, h * K); }
  size(); new ResizeObserver(() => { size(); if (!raf) { light(); pose(); R.render(scene, cam); } }).observe(el);
  new IntersectionObserver(e => { seen = e[0].isIntersecting; wake(); }).observe(el);
  document.addEventListener('visibilitychange', wake);
  if (document.fonts) document.fonts.load('800 40px Unbounded', 'МАРКЕТИНГ').then(() => { textT.redraw(); wake(); }, () => {});

  const api = {
    setTheme(v) { if (v === theme && !next) return; next = v; dimTo = 0; wake(); },
    pause() { paused = true; }, play() { paused = false; n = 0; slow = 0; wake(); }, kick, get paused() { return paused; },
    still(v) { wear(v); next = null; dim = dimTo = 1; t = 0; A.a = B.a = 0; spin = vel = boost = 0; textT.redraw(); light(); pose(); R.render(scene, cam); return cv; }
  };
  if (!opt.capture) { light(); pose(); R.render(scene, cam); wake(); }
  return api;
}
