// Вставить в консоль браузера на странице http://localhost:8123/capture.html (окно шире 700px).
// Снимает 540 кадров (18 с, 30 к/с): начинается с пустых соцсетей и плана, выходят 4 публикации и копятся, затем цикл начинается заново.
// Кадры уходят на capserver.py и сохраняются в frames/. Прогресс: window.__prog.
await document.fonts.ready;
// ждём модели из Blender (media/devices.glb), иначе в кадр попадут запасные кодовые
for (let i = 0; i < 1000 && !window.__devicesReady; i++) await new Promise(r => requestIdleCallback(r, {timeout: 30}));
if (!window.__devicesReady) throw new Error('devices.glb не загрузился');
const W = 686, H = 920, cv = document.createElement('canvas'); cv.width = W; cv.height = H; const x = cv.getContext('2d');
// фон main на телефоне 375×812: radial-gradient(90% 55% at 50% 72%) для main 375×820.28, сцена смещена на (16, 310.28)
const MW = 375, MH = 820.28, SX = 16, SY = 310.28;
const shot = async (i, name) => {
  x.setTransform(1, 0, 0, 1, 0, 0); x.fillStyle = '#050608'; x.fillRect(0, 0, W, H);
  x.setTransform(2 * .9 * MW, 0, 0, 2 * .55 * MH, 2 * (.5 * MW - SX), 2 * (.72 * MH - SY));
  const g = x.createRadialGradient(0, 0, 0, 0, 0, 1); g.addColorStop(0, '#17191f'); g.addColorStop(.75, '#050608'); g.addColorStop(1, '#050608');
  x.fillStyle = g; x.fillRect(-3, -3, 6, 6);
  x.setTransform(1, 0, 0, 1, 0, 0); x.drawImage(window.__heroCanvas, 0, 0, W, H);
  const b = await new Promise(r => cv.toBlob(r, 'image/png'));
  if (window.__save) await __save(name, i, await new Promise(r => { const f = new FileReader(); f.onload = () => r(f.result.split(',')[1]); f.readAsDataURL(b); })); // shoot.mjs
  else await fetch('/frame?i=' + i + '&name=' + name, {method: 'POST', body: b});
};
const dt = 1000 / 60, btn = document.getElementById('send'), clicks = [4.6, 9.1, 13.6, 18.1];
const stepTo = t => { while (__now() + dt / 2 < t * 1000) { if (clicks.length && __now() >= clicks[0] * 1000) { clicks.shift(); btn.click(); } __step(dt); } };
window.__prog = {done: 0, err: null};
(async () => { try { for (let k = 0; k < 540; k++) { stepTo(4.2 + k / 30); await shot(k, 'f'); __prog.done = k + 1; } } catch (e) { __prog.err = String(e); } })();
