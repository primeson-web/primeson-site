// Общее для страниц v2: ленивый запуск сцен, тема, появление заголовков, пятно света за курсором.
export const calm = matchMedia('(prefers-reduced-motion:reduce)').matches;
export const theme = () => document.documentElement.getAttribute('data-theme') === 'light' ? 'light' : 'dark';
const live = [];
new MutationObserver(() => live.forEach(s => !s.fixed && s.setTheme(theme()))).observe(document.documentElement, {attributes: true, attributeFilter: ['data-theme']});
const idle = new Promise(r => { const go = () => (window.requestIdleCallback || (f => setTimeout(f, 200)))(r, {timeout: 1500}); document.readyState === 'complete' ? go() : addEventListener('load', go, {once: true}); });
// сцена создаётся, когда браузер свободен и до блока меньше экрана; без WebGL или при экономии трафика остаётся запасной вид
export function near(el, load, done, opt = () => ({})) {
  if (!el || navigator.connection?.saveData) return; const io = new IntersectionObserver(async e => { if (!e.some(x => x.isIntersecting)) return; io.disconnect(); await idle;
    try { const s = await (await load())(el, {theme: theme(), ...opt()}); s.fixed = !!opt().theme; el.classList.add('live'); live.push(s); if (!s.fixed && s.theme !== theme()) s.setTheme(theme()); done && done(s); } catch (x) { console.warn('3D:', x); el.querySelector('canvas')?.remove(); el.classList.add('no3d'); } }, {rootMargin: '700px 0px'}); io.observe(el);
}
if (!calm) { const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } }), {rootMargin: '0px 0px -12% 0px'}); document.querySelectorAll('.mhead>h2,.mhead>p,#end>h2,#end>h2+p').forEach(el => { el.classList.add('rv'); if (el.tagName === 'P') el.style.transitionDelay = '.12s'; io.observe(el); }); }
if (!calm && matchMedia('(hover:hover) and (pointer:fine)').matches) { const l = document.createElement('div'); l.className = 'lamp'; l.setAttribute('aria-hidden', 'true'); document.body.appendChild(l); let tx = innerWidth / 2, ty = innerHeight / 2, x = tx, y = ty, raf = 0; const step = () => { x += (tx - x) * .12; y += (ty - y) * .12; l.style.transform = `translate(${x}px,${y}px)`; raf = Math.abs(tx - x) + Math.abs(ty - y) > .5 ? requestAnimationFrame(step) : 0; }; addEventListener('pointermove', e => { if (e.pointerType !== 'mouse') return; tx = e.clientX; ty = e.clientY; l.style.opacity = 1; if (!raf) raf = requestAnimationFrame(step); }, {passive: true}); document.documentElement.addEventListener('pointerleave', () => l.style.opacity = 0); }
