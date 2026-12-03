// Вставить в консоль браузера на странице http://localhost:8123/capture.html (окно шире 700px).
// Снимает 540 кадров (18 с, 30 к/с) с 4 заявками подряд: полный круг демо-заявок, поэтому цикл без шва.
// Кадры уходят на capserver.py и сохраняются в frames/. Прогресс: window.__prog.
await document.fonts.ready;
// ждём модели из Blender (media/devices.glb), иначе в кадр попадут запасные кодовые
for (let i = 0; i < 1000 && !window.__devicesReady; i++) await new Promise(r => requestIdleCallback(r, {timeout: 30}));
if (!window.__devicesReady) throw new Error('devices.glb не загрузился');
const W = 656, H = 920, cv = document.createElement('canvas'); cv.width = W; cv.height = H; const x = cv.getContext('2d');
// фон main на телефоне 375×812: radial-gradient(90% 55% at 50% 72%) для main 359×924.875, сцена смещена на (16, 366.875)
const MW = 359, MH = 924.875, SX = 16, SY = 366.875;
const shot = async (i, name) => {
  x.setTransform(1, 0, 0, 1, 0, 0); x.fillStyle = '#050608'; x.fillRect(0, 0, W, H);
  x.setTransform(2 * .9 * MW, 0, 0, 2 * .55 * MH, 2 * (.5 * MW - SX), 2 * (.72 * MH - SY));
  const g = x.createRadialGradient(0, 0, 0, 0, 0, 1); g.addColorStop(0, '#17191f'); g.addColorStop(.75, '#050608'); g.addColorStop(1, '#050608');
  x.fillStyle = g; x.fillRect(-3, -3, 6, 6);
  x.setTransform(1, 0, 0, 1, 0, 0); x.drawImage(window.__heroCanvas, 0, 0, W, H);
  const b = await new Promise(r => cv.toBlob(r, 'image/png'));
  await fetch('/frame?i=' + i + '&name=' + name, {method: 'POST', body: b});
};
const dt = 1000 / 60, btn = document.getElementById('send'), clicks = [4.0, 8.5, 13.0, 17.5, 22.0];
const stepTo = t => { while (__now() + dt / 2 < t * 1000) { if (clicks.length && __now() >= clicks[0] * 1000) { clicks.shift(); btn.click(); } __step(dt); } };
window.__prog = {done: 0, err: null};
(async () => { try { for (let k = 0; k < 540; k++) { stepTo(8.4 + k / 30); await shot(k, 'f'); __prog.done = k + 1; } } catch (e) { __prog.err = String(e); } })();
