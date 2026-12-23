// Общая студия для небольших 3D-сцен страницы: рендер, свет двух тем, сон вне экрана.
// Сцена рисуется только когда что-то меняется, постоянного цикла нет.
export async function makeStage(el, {theme = 'dark', fov = 26, z = 8, capture = false, bleed = .15} = {}) {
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

  const envs = {};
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
  const key = new T.DirectionalLight('#fff', 1); key.position.set(-2.5, 5, 5); scene.add(key);
  if (!lite) { key.castShadow = true; key.shadow.mapSize.set(1024, 1024); key.shadow.radius = 5; key.shadow.bias = -.0005; key.shadow.normalBias = .012; Object.assign(key.shadow.camera, {left: -2.6, right: 2.6, top: 2.6, bottom: -2.6, near: 1, far: 14}); }
  const la = new T.PointLight('#d388e6', 1, 9, 2), lb = new T.PointLight('#ffa683', 1, 9, 2); la.position.set(-3, .4, 1.6); lb.position.set(3, -.8, 1.8); scene.add(la, lb);

  const S = {T, R, scene, cam, cv, el, lite, calm, grad, C, shell, core, candy, LOOK, theme, onTheme: null, step: null, dim: 1};
  let dimTo = 1, next = null, raf = 0, last = 0, seen = capture, slow = 0, n = 0;
  function wear(t) { S.theme = t; const L = LOOK[t]; scene.environment = env(t); shell.color.set(L.shell); shell.metalness = L.metal; core.color.set(L.core); if (S.onTheme) S.onTheme(t, L); }
  function draw() { const L = LOOK[S.theme], k = S.dim; R.toneMappingExposure = L.exp; scene.environmentIntensity = L.env * (.04 + .96 * k); key.intensity = L.key * k; la.intensity = L.a * k; lb.intensity = L.b * k; R.render(scene, cam); }
  function frame(now) {
    raf = 0; const dt = Math.max(0, Math.min(.04, (now - last) / 1000 || .016)); last = now;
    if (next) { dimTo = 0; if (S.dim < .02 || calm) { wear(next); next = null; dimTo = 1; } }
    S.dim = calm ? dimTo : S.dim + Math.max(-dt * 4.5, Math.min(dt * 2.2, dimTo - S.dim));
    const busy = S.step ? S.step(dt) : false; draw();
    if (busy) { slow = slow * .95 + dt * .05; if (++n > 80 && slow > .024 && dpr > .9) { dpr = Math.max(.9, dpr * .8); R.setPixelRatio(dpr); size(); draw(); n = 0; slow = 0; } }
    if (seen && !document.hidden && (busy || next || Math.abs(S.dim - dimTo) > .001)) raf = requestAnimationFrame(frame);
  }
  S.wake = () => { if (!raf && seen && !document.hidden && !capture) { last = performance.now(); raf = requestAnimationFrame(frame); } };
  let far = false;
  function size() { if (far) return; const w = el.clientWidth, h = el.clientHeight, K = 1 + 2 * B; if (!w || !h) return; const r = el.getBoundingClientRect(), b = B ? Math.max(0, Math.min(B, r.left / w, (document.documentElement.clientWidth - r.right) / w)) : 0, J = 1 + 2 * b; cv.style.left = -b * 100 + '%'; cv.style.width = J * 100 + '%'; R.setSize(w * J, h * K, false); cam.aspect = w / h; cam.setViewOffset(w, h, -b * w, -B * h, w * J, h * K); }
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
  S.lathe = (pts, seg = lite ? 80 : 160) => new T.LatheGeometry(pts.map(p => new T.Vector2(p[0], p[1])), seg);
  S.arc = (cx, cy, r, a, b, n = 7) => Array.from({length: n + 1}, (_, i) => { const t = a + (b - a) * i / n; return [cx + Math.cos(t) * r, cy + Math.sin(t) * r]; });
  S.mesh = (p, g, m, cast = true) => { const o = new T.Mesh(g, m); o.castShadow = cast && !lite; o.receiveShadow = !lite; p.add(o); return o; };
  S.fonts = () => document.fonts ? Promise.all(['800 40px Unbounded', '800 40px Manrope'].map(f => document.fonts.load(f, 'Ціна SEO'))).catch(() => {}) : null;
  S.canvasTex = (w, h, paint) => { const c = document.createElement('canvas'); c.width = w; c.height = h; const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; t.anisotropy = R.capabilities.getMaxAnisotropy(); t.redraw = () => { const x = c.getContext('2d'); x.clearRect(0, 0, w, h); paint(x, w, h); t.needsUpdate = true; }; return t; };
  return S;
}
