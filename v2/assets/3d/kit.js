// Общая студия для небольших 3D-сцен страницы: рендер, свет двух тем, сон вне экрана.
// Сцена рисуется только когда что-то меняется, постоянного цикла нет.
export async function makeStage(el, {theme = 'dark', fov = 26, z = 8, capture = false, bleed = .15, fit = null, dir = [0, 0, 1], at = [0, 0, 0]} = {}) {
  const T = await import('three');
  const lite = matchMedia('(max-width:760px)').matches || matchMedia('(pointer:coarse)').matches;
  const calm = matchMedia('(prefers-reduced-motion:reduce)').matches;
  const R = new T.WebGLRenderer({antialias: true, alpha: true, preserveDrawingBuffer: capture});
  let dpr = Math.min(devicePixelRatio || 1, lite ? 1.75 : 2); R.setPixelRatio(dpr); R.toneMapping = T.ACESFilmicToneMapping;
  R.shadowMap.enabled = !lite; R.shadowMap.type = T.PCFSoftShadowMap;
  const cv = R.domElement; cv.setAttribute('aria-hidden', 'true'); el.style.touchAction = 'pan-y'; el.appendChild(cv);
  // запас вокруг блока: canvas больше блока на долю B с каждой стороны, кадр тот же, но край сцену не обрезает. По ширине запас не шире поля до края экрана, чтобы не появлялась прокрутка вбок. Клики ловит сам блок
  const B = capture ? 0 : bleed; Object.entries({position: 'absolute', inset: 'auto', top: -B * 100 + '%', height: 100 + B * 200 + '%', margin: 0, 'max-width': 'none', 'pointer-events': 'none'}).forEach(([k, v]) => cv.style.setProperty(k, v));
  const scene = new T.Scene(), cam = new T.PerspectiveCamera(fov, 1, .1, 60); cam.position.z = z;
  const C = h => new T.Color(h), PINK = ['#d388e6', '#e678b5', '#ffa683'];
  const grad = t => { t = ((t % 1) + 1) % 1; const k = t < .5 ? t * 2 : 2 - t * 2; return k < .52 ? C(PINK[0]).lerp(C(PINK[1]), k / .52) : C(PINK[1]).lerp(C(PINK[2]), (k - .52) / .48); };

  const envs = {}, tags = [], tints = [], marks = [];
  const blobT = (() => { const c = document.createElement('canvas'); c.width = c.height = 128; const x = c.getContext('2d'), g = x.createRadialGradient(64, 64, 0, 64, 64, 64); g.addColorStop(0, 'rgba(20,6,24,.75)'); g.addColorStop(.55, 'rgba(20,6,24,.28)'); g.addColorStop(1, 'rgba(20,6,24,0)'); x.fillStyle = g; x.fillRect(0, 0, 128, 128); return new T.CanvasTexture(c); })();
  function env(t) {
    if (envs[t]) return envs[t];
    const s = new T.Scene(), dark = t === 'dark'; s.background = C(dark ? '#050507' : '#cfc8d6');
    const box = (w, h, color, p, x, y, zz) => { const m = new T.Mesh(new T.PlaneGeometry(w, h), new T.MeshBasicMaterial({color: C(color).multiplyScalar(p), side: T.DoubleSide})); m.position.set(x, y, zz); m.lookAt(0, 0, 0); s.add(m); };
    if (dark) { box(7, 1.6, '#ffffff', 9, 0, 8, 3); box(1.1, 8, '#d388e6', 9, -8, 1, 2); box(1.1, 8, '#ffa683', 8, 8, 0, 1); box(9, .8, '#e678b5', 4, 0, -7, 3); box(3.4, 3.4, '#ffffff', 2.6, -3.5, 4, 8); box(10, .6, '#ffffff', 3, 0, 3, -9); }
    else { box(12, 7, '#ffffff', 2.6, 0, 9, 2); box(4, 9, '#ffffff', 2.2, -9, 1, 3); box(4, 9, '#ffe9df', 1.9, 9, 0, 2); box(8, 5, '#ffffff', 1.2, 0, 1, 10); box(22, 18, '#ffffff', 1.9, 0, 0, -9); box(.9, 9, '#2a2230', 1, -5.4, 0, 6.5); box(.9, 9, '#2a2230', 1, 5.4, 0, 6.5); box(12, 1.2, '#4a3c50', 1, 0, -7, 4); }
    const g = new T.PMREMGenerator(R); envs[t] = g.fromScene(s, .03).texture; g.dispose(); return envs[t];
  }
  const LOOK = {dark: {shell: '#07070a', metal: .15, core: '#4a4552', key: 1.5, a: 14, b: 11, exp: 1.12, env: 1.05, mark: '#b9b2c4'}, light: {shell: '#f6f1f7', metal: 0, core: '#d9a9b4', key: 2.6, a: 5, b: 5, exp: .98, env: .72, mark: '#7a6680'}};
  const shell = new T.MeshPhysicalMaterial({roughness: .2, clearcoat: 1, clearcoatRoughness: .04, iridescence: .5, iridescenceIOR: 1.6, iridescenceThicknessRange: [180, 420]});
  const core = new T.MeshPhysicalMaterial({metalness: 1, roughness: .3});
  const candy = new T.MeshPhysicalMaterial({metalness: 1, roughness: .1, clearcoat: 1, clearcoatRoughness: .05});
  // светлый металл: тонкие детали должны читаться и в тёмной теме
  const metal = core.clone(); metal.roughness = .26;
  const key = new T.DirectionalLight('#fff', 1); key.position.set(-2.5, 5, 5); scene.add(key);
  if (!lite) { key.castShadow = true; key.shadow.mapSize.set(1024, 1024); key.shadow.radius = 5; key.shadow.bias = -.0005; key.shadow.normalBias = .012; Object.assign(key.shadow.camera, {left: -2.6, right: 2.6, top: 2.6, bottom: -2.6, near: 1, far: 14}); }
  const la = new T.PointLight('#d388e6', 1, 9, 2), lb = new T.PointLight('#ffa683', 1, 9, 2); la.position.set(-3, .4, 1.6); lb.position.set(3, -.8, 1.8); scene.add(la, lb);

  const S = {T, R, scene, cam, cv, el, lite, calm, grad, C, shell, core, candy, metal, LOOK, theme, fit, dir, at, onTheme: null, onSize: null, step: null, dim: 1};
  let dimTo = 1, next = null, raf = 0, last = 0, seen = capture, slow = 0, n = 0;
  function wear(t) { S.theme = t; const L = LOOK[t]; scene.environment = env(t); shell.color.set(L.shell); shell.metalness = L.metal; core.color.set(L.core); metal.color.set(t === 'dark' ? '#b3a8c6' : '#d39fac'); tags.forEach(x => x.redraw()); marks.forEach(m => m.color.set(L.mark)); tints.forEach(([b, f]) => { const d = t === 'dark'; b.color.set(d ? '#cfc2dc' : '#efc9da'); f.color.copy(b.color); b.opacity = d ? .18 : .3; f.opacity = d ? .12 : .18; }); if (S.onTheme) S.onTheme(t, L); }
  function draw() { const L = LOOK[S.theme], k = S.dim; R.toneMappingExposure = L.exp; scene.environmentIntensity = L.env * (.04 + .96 * k); key.intensity = L.key * k; la.intensity = L.a * k; lb.intensity = L.b * k; R.render(scene, cam); }
  function frame(now) {
    raf = 0; const dt = Math.max(0, Math.min(.04, (now - last) / 1000 || .016)); last = now;
    if (next) { dimTo = 0; if (S.dim < .02 || calm) { wear(next); next = null; dimTo = 1; } }
    S.dim = calm ? dimTo : S.dim + Math.max(-dt * 4.5, Math.min(dt * 2.2, dimTo - S.dim));
    const busy = S.step ? S.step(dt) : false; draw();
    if (busy) { slow = slow * .95 + dt * .05; if (++n > 80 && slow > .024 && dpr > .9) { dpr = Math.max(.9, dpr * .8); R.setPixelRatio(dpr); size(); draw(); n = 0; slow = 0; } }
    if (seen && !document.hidden && (busy || next || Math.abs(S.dim - dimTo) > .001)) raf = requestAnimationFrame(frame);
  }
  S.wear = wear; S.draw = draw; // для общей студии карточек (services.js)
  S.wake = () => { if (!raf && seen && !document.hidden && !capture) { last = performance.now(); raf = requestAnimationFrame(frame); } };
  let far = false;
  function size() { if (far) return; const w = el.clientWidth, h = el.clientHeight, K = 1 + 2 * B; if (!w || !h) return; const r = el.getBoundingClientRect(), b = B ? Math.max(0, Math.min(B, r.left / w, (document.documentElement.clientWidth - r.right) / w)) : 0, J = 1 + 2 * b; cv.style.left = -b * 100 + '%'; cv.style.width = J * 100 + '%'; R.setSize(w * J, h * K, false); cam.aspect = w / h; cam.setViewOffset(w, h, -b * w, -B * h, w * J, h * K); if (S.fit) aim(); if (S.onSize) S.onSize(w, h); }
  // камера сама отходит так, чтобы сцена fit=[ширина, высота] помещалась в любой блок
  function aim() { const k = Math.tan(fov * Math.PI / 360), [w, h] = S.fit, d = Math.max(h / 2 / k, w / 2 / (k * cam.aspect)), v = new T.Vector3(...S.dir).normalize(); S.dist = d; cam.position.set(...S.at).addScaledVector(v, d); cam.lookAt(...S.at); }
  S.start = () => {
    wear(theme); size(); if (S.step) S.step(0); draw(); if (capture) return;
    new ResizeObserver(() => { size(); draw(); S.wake(); }).observe(el);
    new IntersectionObserver(e => { seen = e[0].isIntersecting; S.wake(); }).observe(el);
    // далеко от экрана освобождаем буферы: на странице несколько сцен, память телефона важнее
    new IntersectionObserver(e => { far = !e[0].isIntersecting; if (far) R.setSize(4, 4, false); else { size(); draw(); } }, {rootMargin: '1200px 0px'}).observe(el);
    document.addEventListener('visibilitychange', S.wake);
  };
  S.setTheme = t => { if (t === S.theme && !next) return; next = t; dimTo = 0; S.wake(); if (!seen) { wear(t); next = null; S.dim = dimTo = 1; } };
  S.still = t => { wear(t); S.dim = 1; if (S.step) S.step(0); draw(); return cv; };
  // плавный наклон за курсором: возвращает функцию шага, true — ещё движется
  S.follow = () => { const m = {x: 0, y: 0}, s = {x: 0, y: 0, step(dt) { const f = 1 - Math.exp(-dt * 6); s.x += (m.x - s.x) * f; s.y += (m.y - s.y) * f; return Math.abs(m.x - s.x) + Math.abs(m.y - s.y) > .002; }};
    if (!calm && !capture && matchMedia('(pointer:fine)').matches) addEventListener('pointermove', e => { const r = el.getBoundingClientRect(); if (r.bottom < 0 || r.top > innerHeight) return; m.x = Math.max(-1, Math.min(1, (e.clientX - r.left - r.width / 2) / innerWidth * 2)); m.y = Math.max(-1, Math.min(1, (e.clientY - r.top - r.height / 2) / innerHeight * 2)); S.wake(); }, {passive: true});
    return s; };
  S.slab = (w, h, r, d, b = .025) => { const q = Math.PI / 2, W = w - 2 * b, H = h - 2 * b, R = Math.max(.001, r - b), sh = new T.Shape(); sh.absarc(W / 2 - R, -H / 2 + R, R, -q, 0); sh.absarc(W / 2 - R, H / 2 - R, R, 0, q); sh.absarc(-W / 2 + R, H / 2 - R, R, q, 2 * q); sh.absarc(-W / 2 + R, -H / 2 + R, R, 2 * q, 3 * q); const g = new T.ExtrudeGeometry(sh, {depth: d - 2 * b, bevelEnabled: true, bevelThickness: b, bevelSize: b, bevelSegments: lite ? 3 : 5, curveSegments: 14}); g.translate(0, 0, -d / 2 + b); return g; };
  // плоская наклейка со скруглением и правильной развёрткой
  S.face = (w, h, r, tex, o = {}) => { const q = Math.PI / 2, sh = new T.Shape(); sh.absarc(w / 2 - r, -h / 2 + r, r, -q, 0); sh.absarc(w / 2 - r, h / 2 - r, r, 0, q); sh.absarc(-w / 2 + r, h / 2 - r, r, q, 2 * q); sh.absarc(-w / 2 + r, -h / 2 + r, r, 2 * q, 3 * q); const g = new T.ShapeGeometry(sh, 14), p = g.attributes.position, u = g.attributes.uv; for (let i = 0; i < p.count; i++) u.setXY(i, p.getX(i) / w + .5, p.getY(i) / h + .5); return new T.Mesh(g, new T.MeshBasicMaterial({map: tex, transparent: true, toneMapped: false, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, ...o})); };
  S.candyOf = c => { const m = candy.clone(); m.metalness = .5; m.roughness = .15; m.color.set(c); return m; };
  S.glass = () => { const b = new T.MeshPhysicalMaterial({roughness: .03, clearcoat: 1, clearcoatRoughness: .02, transparent: true, depthWrite: false, side: T.BackSide}), f = b.clone(); f.side = T.FrontSide; tints.push([b, f]); return [b, f]; };
  // подпись-плашка: всегда лицом к зрителю
  S.tag = (word, h = .27, dot = null) => { const c0 = document.createElement('canvas').getContext('2d'); c0.font = '800 50px Manrope, sans-serif'; const cw = Math.ceil(c0.measureText(word).width) + (dot ? 118 : 72), t = S.canvasTex(cw, 112, (c, W, H) => { const d = S.theme === 'dark'; c.beginPath(); c.roundRect(3, 3, W - 6, H - 6, H / 2); c.fillStyle = d ? '#211c2b' : '#ffffff'; c.fill(); c.lineWidth = 3; c.strokeStyle = d ? 'rgba(255,255,255,.34)' : 'rgba(130,90,130,.42)'; c.stroke(); if (dot) { c.beginPath(); c.arc(50, H / 2, 13, 0, 7); c.fillStyle = dot; c.fill(); } c.fillStyle = d ? '#f3f4f7' : '#16171d'; c.font = '800 50px Manrope, sans-serif'; c.textBaseline = 'middle'; c.fillText(word, dot ? 80 : 36, H / 2 + 3); });
    const m = new T.Sprite(new T.SpriteMaterial({map: t, transparent: true, toneMapped: false, depthTest: false})); m.scale.set(cw / 112 * h, h, 1); m.renderOrder = 20; m.w = cw / 112 * h; tags.push(t); return m; };
  // мягкая тень-пятно под предметом
  S.blob = (w, d, o = .5) => { const m = new T.Mesh(new T.PlaneGeometry(w, d), new T.MeshBasicMaterial({map: blobT, transparent: true, depthWrite: false, toneMapped: false, opacity: o})); m.rotation.x = -Math.PI / 2; m.renderOrder = -1; return m; };
  // подшипник-кольцо: две обоймы и шарики, как на главном 3D-элементе
  S.bearing = (n = 16) => { const Q = Math.PI / 2, P = Math.PI, br = .112, race = (e, out) => { const a = [], h = Math.sqrt(Math.max(0, br * br * 1.1 - (e - 1) ** 2)); for (let i = 0; i <= 12; i++) { const z = -h + 2 * h * i / 12; a.push([1 + out * Math.sqrt(br * br * 1.1 - z * z), z]); } return a; }, H = .17, c = .04;
    const g = new T.Group(), out = new T.Group(), inn = new T.Group(); g.add(out, inn);
    S.mesh(out, S.lathe([[1.08, -H], ...S.arc(1.25 - c, -H + c, c, -Q, 0), ...S.arc(1.25 - c, H - c, c, 0, Q), [1.08, H], ...race(1.075, 1).reverse(), [1.08, -H]]).rotateX(Q), shell); S.mesh(inn, S.lathe([[.925, -H], ...race(.925, -1), [.925, H], ...S.arc(.765 + c, H - c, c, Q, P), ...S.arc(.765 + c, -H + c, c, P, P + Q), [.925, -H]]).rotateX(Q), core);
    const m = S.candyOf('#ffffff'), b = new T.InstancedMesh(new T.SphereGeometry(br, lite ? 18 : 28, lite ? 12 : 20), m, n), o = new T.Object3D(); b.castShadow = !lite; for (let i = 0; i < n; i++) b.setColorAt(i, grad(i / n)); g.add(b);
    g.turn = a => { for (let i = 0; i < n; i++) { const t = a + i / n * 2 * P; o.position.set(Math.cos(t), Math.sin(t), 0); o.updateMatrix(); b.setMatrixAt(i, o.matrix); } b.instanceMatrix.needsUpdate = true; out.rotation.z = a * .35; inn.rotation.z = -a * .6; }; g.turn(0); return g; };
  S.pedestal = (r, h = .3) => { const Q = Math.PI / 2, g = new T.Group(); S.mesh(g, S.lathe([[0, -h], [r - .04, -h], ...S.arc(r - .05, -h + .05, .05, -Q, 0, 4), ...S.arc(r - .07, -.07, .07, 0, Q, 5), [r * .84, 0], [r * .82, -.02], [0, -.02]]), shell); S.mesh(g, new T.TorusGeometry(r * .83, .016, 8, lite ? 80 : 140).rotateX(Q), core, false);
    const t = S.canvasTex(2048, 48, (x, w, H) => { x.fillStyle = '#fff'; for (let i = 0; i < 120; i++) { const b = i % 10 === 0; x.globalAlpha = b ? 1 : .6; x.fillRect(i / 120 * w, H * (b ? .1 : .3), b ? 4 : 2.5, H * (b ? .8 : .4)); } }); t.redraw(); const m = new T.MeshBasicMaterial({map: t, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2}); marks.push(m); S.mesh(g, new T.CylinderGeometry(r + .001, r + .001, h * .4, lite ? 80 : 140, 1, true), m, false).position.y = -h * .52; return g; };
  S.lathe = (pts, seg = lite ? 80 : 160) => new T.LatheGeometry(pts.map(p => new T.Vector2(p[0], p[1])), seg);
  S.arc = (cx, cy, r, a, b, n = 7) => Array.from({length: n + 1}, (_, i) => { const t = a + (b - a) * i / n; return [cx + Math.cos(t) * r, cy + Math.sin(t) * r]; });
  S.mesh = (p, g, m, cast = true) => { const o = new T.Mesh(g, m); o.castShadow = cast && !lite; o.receiveShadow = !lite; p.add(o); return o; };
  S.fonts = () => document.fonts ? Promise.all(['800 40px Unbounded', '800 40px Manrope'].map(f => document.fonts.load(f, 'Ціна SEO Сайт'))).catch(() => {}) : null;
  S.canvasTex = (w, h, paint) => { const c = document.createElement('canvas'); c.width = w; c.height = h; const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; t.anisotropy = R.capabilities.getMaxAnisotropy(); t.redraw = () => { const x = c.getContext('2d'); x.clearRect(0, 0, w, h); paint(x, w, h); t.needsUpdate = true; }; return t; };
  return S;
}
