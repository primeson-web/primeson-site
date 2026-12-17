// Вставить в консоль браузера на странице http://localhost:8123/capture.html (окно шире 700px).
// Для каждой ниши: переключает вкладку, ждёт 2,5 с появления модели и снимает 15 с (450 кадров, 30 к/с)
// в frames/n<номер>_NNNNN.png. Фон за сценой рисуется как фон страницы на телефоне 375 px. Прогресс: window.__prog.
await document.fonts.ready;
document.getElementById('nview').scrollIntoView({block: 'center'});
for (let i = 0; i < 600 && !window.__nichesReady; i++) { __step(16); await new Promise(r => requestIdleCallback(r, {timeout: 30})); }
if (!window.__nichesReady) throw new Error('модели ниш не загрузились');
const W = 750, H = 880, cv = document.createElement('canvas'); cv.width = W; cv.height = H; const x = cv.getContext('2d');
// фон body на телефоне 375×8453: radial-gradient(120% 80% at 50% 70%, #1b1d24, #0a0b0f 70%), блок ниш на всю ширину в (0, 5679.5)
const BW = 375, BH = 8453, SX = 0, SY = 5679.5;
const shot = async (i, name) => {
  x.setTransform(1, 0, 0, 1, 0, 0); x.fillStyle = '#0a0b0f'; x.fillRect(0, 0, W, H);
  x.setTransform(2 * 1.2 * BW, 0, 0, 2 * .8 * BH, 2 * (.5 * BW - SX), 2 * (.7 * BH - SY));
  const g = x.createRadialGradient(0, 0, 0, 0, 0, 1); g.addColorStop(0, '#1b1d24'); g.addColorStop(.7, '#0a0b0f'); g.addColorStop(1, '#0a0b0f');
  x.fillStyle = g; x.fillRect(-3, -3, 6, 6);
  // свечение фона цвета ниши, как CSS у #nview::before: слой на 160 px выше и ниже блока, radial-gradient(closest-side, цвет 15 %, прозрачный)
  x.setTransform(.5 * W, 0, 0, H / 2 + 2 * 160, .5 * W, .5 * H);
  const c = getComputedStyle(document.getElementById('nview')).getPropertyValue('--nc').trim() || '#cdf24a';
  const n = parseInt(c.slice(1), 16), rgb = [n >> 16, n >> 8 & 255, n & 255].join(',');
  const gl = x.createRadialGradient(0, 0, 0, 0, 0, 1); gl.addColorStop(0, `rgba(${rgb},.15)`); gl.addColorStop(1, `rgba(${rgb},0)`);
  x.fillStyle = gl; x.fillRect(-1, -1, 2, 2);
  x.setTransform(1, 0, 0, 1, 0, 0); x.drawImage(window.__mini.nview, 0, 0, W, H);
  const b = await new Promise(r => cv.toBlob(r, 'image/png'));
  await fetch('/frame?i=' + i + '&name=' + name, {method: 'POST', body: b});
};
const dt = 1000 / 60, tabs = [...document.getElementById('ntabs').children];
const stepFor = ms => { const end = __now() + ms; while (__now() + dt / 2 < end) __step(dt); };
window.__prog = {niche: 0, done: 0, err: null};
(async () => { try {
  for (let k = 0; k < 1; k++) { // видео нужно только спорту: остальные ниши — пререндер 360°
    tabs[k].click(); stepFor(2500); __prog.niche = k;
    for (let f = 0; f < 450; f++) { stepFor(1000 / 30); await shot(f, 'n' + k + (LANG === 'ru' ? '' : '-' + LANG) + '_'); __prog.done = f + 1; }
  }
  __prog.finished = true;
} catch (e) { __prog.err = String(e); } })();
