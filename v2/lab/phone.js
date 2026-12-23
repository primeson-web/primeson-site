// «Телефон зі шарів»: спершу текст і кнопка, потім знімок, потім 3D. Собирается по прокрутке.
import {makeStage} from './kit.js';
export async function mountPhone(el, opt = {}) {
  const S = await makeStage(el, {...opt, fov: 24, z: 9.9}), {T, scene, lite, calm} = S;
  const W = 1.62, H = 3.3, rig = new T.Group(); scene.add(rig);
  const shape = (w, h, r) => { const s = new T.Shape(), x = -w / 2, y = -h / 2, q = Math.PI / 2; s.absarc(x + w - r, y + r, r, -q, 0); s.absarc(x + w - r, y + h - r, r, 0, q); s.absarc(x + r, y + h - r, r, q, 2 * q); s.absarc(x + r, y + r, r, 2 * q, 3 * q); return s; };
  const flatUV = (g, w, h) => { const p = g.attributes.position, u = g.attributes.uv; for (let i = 0; i < p.count; i++) u.setXY(i, p.getX(i) / w + .5, p.getY(i) / h + .5); return g; };
  const mesh = (g, m, z = 0, cast = true) => { const o = new T.Mesh(g, m); o.position.z = z; o.castShadow = cast && !lite; o.receiveShadow = !lite; return o; };
  // корпус: металлическая рамка, лак, стекло
  const slab = (w, h, r, d, b) => { const g = new T.ExtrudeGeometry(shape(w - 2 * b, h - 2 * b, r), {depth: d, bevelEnabled: true, bevelThickness: b, bevelSize: b, bevelSegments: 5, curveSegments: 20}); g.translate(0, 0, -d / 2); return g; };
  rig.add(mesh(slab(W + .16, H + .16, .27, .12, .035), S.core)); rig.add(mesh(slab(W + .1, H + .1, .25, .18, .02), S.shell));
  [[.93, .55, .42], [-.93, .8, .26], [-.93, .42, .26]].forEach(([x, y, h]) => { const b = mesh(new T.BoxGeometry(.05, h, .07), S.core); b.position.set(Math.sign(x) * (W / 2 + .085), y, 0); rig.add(b); });

  const K = lite ? 256 : 384, scr = () => S.theme === 'dark' ? {bg: '#14121b', ink: '#f3f4f7', mute: '#8d8798', sheet: 'rgba(38,33,48,.62)', edge: 'rgba(255,255,255,.34)'} : {bg: '#f1eaf4', ink: '#16171d', mute: '#8b8496', sheet: 'rgba(255,255,255,.66)', edge: 'rgba(130,90,130,.42)'};
  const g3 = (x, a, b) => { const g = x.createLinearGradient(a, 0, b, 0); g.addColorStop(0, '#d388e6'); g.addColorStop(.52, '#e678b5'); g.addColorStop(1, '#ffa683'); return g; };
  const rr = (x, a, b, w, h, r, f) => { x.beginPath(); x.roundRect(a, b, w, h, r); if (f) { x.fillStyle = f; x.fill(); } };
  const pics = {dark: new Image(), light: new Image()}; pics.dark.src = new URL('rings-dark.webp', import.meta.url).href; pics.light.src = new URL('rings-light.webp', import.meta.url).href;
  const glass = (x, w, h) => { const c = scr(); rr(x, 3, 3, w - 6, h - 6, w * .13, c.sheet); x.lineWidth = 4; x.strokeStyle = c.edge; x.stroke(); };
  const tw = Math.round(W * K), th = Math.round(H * K);
  const base = S.canvasTex(tw, th, (x, w, h) => { x.fillStyle = scr().bg; x.fillRect(0, 0, w, h); rr(x, w * .36, h * .022, w * .28, h * .03, h, '#000'); });
  // слой 1: настоящий текст и кнопка
  const t1 = S.canvasTex(tw, th, (x, w, h) => { const c = scr(), u = w / 100; glass(x, w, h); x.fillStyle = c.ink; x.font = `800 ${11 * u}px Unbounded, sans-serif`; x.fillText('Ваш', 10 * u, 124 * u); x.fillText('бізнес', 10 * u, 137 * u); x.fillStyle = c.mute; x.font = `600 ${6 * u}px Manrope, sans-serif`; x.fillText('Що пропонуєте і кому', 10 * u, 149 * u); rr(x, 10 * u, 160 * u, 80 * u, 21 * u, 6 * u, g3(x, 10 * u, 90 * u)); x.fillStyle = '#1d0f1a'; x.font = `800 ${7.4 * u}px Manrope, sans-serif`; x.textAlign = 'center'; x.fillText('Залишити заявку', 50 * u, 173 * u); x.textAlign = 'left'; });
  // слой 2: снимок сцены
  const iw = W * .86, ih = W * .86, t2 = S.canvasTex(Math.round(iw * K), Math.round(ih * K), (x, w, h) => { glass(x, w, h); const im = pics[S.theme]; x.save(); rr(x, 6, 6, w - 12, h - 12, w * .12); x.clip(); const g = x.createLinearGradient(0, 0, w, h); if (S.theme === 'dark') { g.addColorStop(0, '#3a1f45'); g.addColorStop(1, '#4b2623'); } else { g.addColorStop(0, '#fbe6f5'); g.addColorStop(1, '#ffe4d8'); } x.fillStyle = g; x.fillRect(0, 0, w, h); if (im.complete && im.naturalWidth) { x.globalAlpha = .55; x.drawImage(im, 0, 0, w, h); } x.restore(); });
  const lay = (t, w, h, r) => { const m = new T.MeshBasicMaterial({map: t, transparent: true, toneMapped: false, depthWrite: false, side: T.DoubleSide}); const o = new T.Mesh(flatUV(new T.ShapeGeometry(shape(w, h, r), 20), w, h), m); return o; };
  const L0 = lay(base, W, H, .23); L0.position.z = .125; L0.material.depthWrite = true; const L1 = lay(t1, W, H, .23), L2 = lay(t2, iw, ih, .2); L1.renderOrder = 1; L2.renderOrder = 2; rig.add(L0, L1, L2);
  // слой 3: живые кольца
  const L3 = new T.Group(), torus = new T.TorusGeometry(.3, .075, lite ? 16 : 24, lite ? 60 : 90), pink = S.candy.clone(); pink.color.set('#ee86b4');
  const r1 = mesh(torus, S.shell), r2 = mesh(torus, pink); r1.position.x = -.15; r2.position.x = .15; r2.rotation.x = Math.PI / 2; L3.add(r1, r2); L3.scale.setScalar(1.12); rig.add(L3);
  // подписи слоёв
  const tags = ['Текст і кнопка', 'Знімок', 'Живе 3D'].map((s, i) => { const cw = [500, 310, 355][i], t = S.canvasTex(cw, 120, (x, w, h) => { const c = scr(); rr(x, 3, 3, w - 6, h - 6, h / 2, S.theme === 'dark' ? '#211c2b' : '#ffffff'); x.lineWidth = 3; x.strokeStyle = c.edge; x.stroke(); x.beginPath(); x.arc(54, h / 2, 13, 0, 7); x.fillStyle = ['#d388e6', '#e678b5', '#ffa683'][i]; x.fill(); x.fillStyle = c.ink; x.font = '700 52px Manrope, sans-serif'; x.textBaseline = 'middle'; x.fillText(s, 88, h / 2 + 3); });
    const m = new T.Sprite(new T.SpriteMaterial({map: t, transparent: true, toneMapped: false, depthTest: false})); const q = el.clientWidth < 420 ? 1.18 : 1; m.scale.set(1.26 * q * cw / 560, .27 * q, 1); m.renderOrder = 9; scene.add(m); m.tex = t; return m; });

  const paint = () => { [base, t1, t2, ...tags.map(t => t.tex)].forEach(t => t.redraw()); };
  S.onTheme = paint; Object.values(pics).forEach(i => i.onload = () => { t2.redraw(); S.wake(); });
  let p = opt.capture || calm ? 1 : 0, to = p, spin = 0; const m = {x: 0, y: 0}, s = {x: 0, y: 0};
  const goal = () => { if (calm || opt.capture) return; const r = el.getBoundingClientRect(); to = Math.max(0, Math.min(1, (innerHeight * .98 - r.top) / (innerHeight * .34 + r.height * .5))); S.wake(); };
  if (!opt.capture) { addEventListener('scroll', goal, {passive: true}); addEventListener('resize', goal); goal(); }
  if (matchMedia('(pointer:fine)').matches && !calm) addEventListener('pointermove', e => { const r = el.getBoundingClientRect(); if (r.bottom < 0 || r.top > innerHeight) return; m.x = Math.max(-1, Math.min(1, (e.clientX - r.left - r.width / 2) / innerWidth * 2)); m.y = Math.max(-1, Math.min(1, (e.clientY - r.top - r.height / 2) / innerHeight * 2)); S.wake(); }, {passive: true});
  const cut = (a, b) => { const k = Math.max(0, Math.min(1, (p - a) / (b - a))); return 1 - (1 - k) ** 3; }, v = new T.Vector3();
  S.step = dt => {
    const f = 1 - Math.exp(-dt * 7); p += (to - p) * f; s.x += (m.x - s.x) * f; s.y += (m.y - s.y) * f; if (!dt) p = to;
    rig.rotation.set(.16 + s.y * .1, -.62 + (1 - p) * .5 + s.x * .22, .05); rig.position.set(.92, 0, -.3);
    const a = cut(.05, .45), b = cut(.35, .72), c = cut(.6, 1);
    const pose = (o, k, z) => { o.position.z = z + (1 - k) * 1.6; o.visible = k > .01; };
    pose(L1, a, .5); L1.material.opacity = a; pose(L2, b, 1.05); L2.position.y = H / 2 - ih / 2 - .24; L2.material.opacity = b;
    pose(L3, c, 1.75); L3.position.y = L2.position.y; L3.scale.setScalar(Math.max(.001, 1.12 * c)); L3.rotation.set(.5, -.4 + c * 1.6 + s.x, .3);
    rig.updateMatrixWorld(true);
    [[L1, a, -.72, 0], [L2, b, -.52, 0], [L3, c, .5, 1]].forEach(([o, k, dy, up], i) => { v.set(up ? 0 : (i ? -iw / 2 : -W / 2), up ? 0 : dy, 0); o.localToWorld(v); const t = tags[i]; t.position.set(v.x - (up ? .72 : i ? .56 : .5), v.y + (up ? .66 : 0), v.z + .2); t.material.opacity = Math.max(0, k * 2 - 1); });
    return Math.abs(to - p) > .001 || Math.abs(m.x - s.x) + Math.abs(m.y - s.y) > .002;
  };
  if (document.fonts) await Promise.all(['800 40px Unbounded', '800 40px Manrope', '600 40px Manrope'].map(f => document.fonts.load(f, 'Ваш бізнес'))).catch(() => {});
  if (opt.capture) await Promise.all(Object.values(pics).map(i => i.decode())); S.start(); return S;
}
