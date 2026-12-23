// Страница «Розробка сайтів» v2: сборка, конструктор, сравнение, финал.
import {near, calm} from './common.js'; import {NICHE} from './mock.js';
const $ = i => document.getElementById(i), sec = $('build'), items = [...document.querySelectorAll('#steps li')];
const info = [['Дизайн', 'Розставляємо блоки по місцях. Ви бачите структуру сторінки до початку розробки.'], ['Розробка', 'Каркас отримує кольори, тексти й кнопки та перетворюється на робочий сайт.'], ['Автоматизація', 'Підключаємо форми, онлайн-запис і сповіщення, щоб жодна заявка не загубилася.'], ['Запуск', 'Сайт у мережі, перевірений на телефоні й комп’ютері та готовий приймати клієнтів.']];
const SEC = 13; let asm = null, t0 = null, out = true, raf = 0, step = -1;
const prog = () => calm ? 1 : t0 === null ? 0 : Math.min(1, (performance.now() - t0) / SEC / 1000);
function ui(p) { const n = Math.min(3, Math.floor(p * 4)); items.forEach((li, i) => li.firstChild.style.transform = `scaleX(${Math.min(1, Math.max(0, p * 4 - i))})`); if (n === step) return; step = n; $('bt').textContent = info[n][0]; $('bd').textContent = info[n][1]; items.forEach((li, i) => li.classList.toggle('on', i === n)); }
function run() { const p = prog(); ui(p); if (asm) asm.set(p); raf = p < 1 && !out ? requestAnimationFrame(run) : 0; }
const go = () => { cancelAnimationFrame(raf); t0 = performance.now(); run(); };
new IntersectionObserver(e => { const r = e[e.length - 1]; if (r.intersectionRatio >= .5) { if (out && asm) { out = false; go(); } } else if (!r.isIntersecting) { out = true; } }, {threshold: [0, .5]}).observe(sec);
near($('bstage'), () => import('./assembly.js').then(m => m.mountAssembly), s => { asm = s; const r = sec.getBoundingClientRect(); if (r.top < innerHeight * .5 && r.bottom > innerHeight * .5) { out = false; go(); } });
// этапы можно нажимать: сборка перематывается к нужному
items.forEach((li, i) => { li.style.cursor = 'pointer'; li.addEventListener('click', () => { if (calm) return; t0 = performance.now() - (i + .02) * SEC * 250; out = false; cancelAnimationFrame(raf); run(); }); });
near($('mstage'), () => import('./mock.js').then(m => m.mountMock), s => addEventListener('maker', () => s.sync(window.__maker)));
const orb = document.querySelector('.cg-orb'), pick = () => { const m = window.__maker; return m ? {k: NICHE[m.N.k] ?? 0, c: [m.C[1], m.C[2]]} : {}; };
near(orb, () => import('./emblem.js').then(m => m.mountEmblem), s => { orb.classList.add('is3d'); addEventListener('maker', () => { const p = pick(); s.set(p.k, ...p.c); }); }, () => ({theme: 'dark', ...pick()}));
near($('orb'), () => import('./plane.js').then(m => m.mountPlane));
