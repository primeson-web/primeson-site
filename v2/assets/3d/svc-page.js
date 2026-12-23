// Сторінки послуг v2: велика сцена біля заголовка або сцени в картках списку послуг.
import {near, calm} from './common.js';
near(document.querySelector('.s3.big') || document.querySelector('.grid.svc'), () => import('./services.js').then(x => x.mountServices));
// Блоки «Що входить» і «Як працюємо»: з'являються по черзі, коли доїхали до екрана
if (!calm) { const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { e.target.classList.add('on'); io.unobserve(e.target); } }), {rootMargin: '0px 0px -18% 0px'});
  document.querySelectorAll('.sv>section').forEach(s => { const li = s.querySelectorAll('.inc>li,.how>li'); if (!li.length || s.getBoundingClientRect().top < innerHeight * .82) return; li.forEach((l, i) => l.style.setProperty('--i', i)); s.classList.add('fx'); io.observe(s); }); }
