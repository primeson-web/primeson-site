// Головна v2: машина звернень на першому екрані, звук, плавний скрол.
import {near, calm} from './common.js';
const $ = i => document.getElementById(i), send = $('send');
$('down').addEventListener('click', e => { e.preventDefault(); document.querySelector($('down').getAttribute('href')).scrollIntoView({behavior: calm ? 'auto' : 'smooth'}); });
let m = null; if (calm) send.hidden = true;
near($('stage'), () => import('./marble.js').then(x => x.mountMarble), s => { m = s; let n = 0; s.onSend = () => { if (n++ % 4 === 0) window.__sfx('send'); }; s.onLand = k => { if (k % 4 === 1) window.__sfx('land'); $('status').textContent = 'Демо: люди із соцмереж, реклами й пошуку проходять через сайт і залишають звернення'; }; setTimeout(() => { if (!s.used) s.run(12); }, 500); });
send.addEventListener('click', () => { if (!m) return; m.used = true; m.run(12); send.textContent = 'Запустити ще раз'; });
near(document.querySelector('.svc-g'), () => import('./services.js').then(x => x.mountServices));
// В.7: звук отправки заявки, по умолчанию выключен. Синтез в браузере (без файлов): «вжух» при отправке, двойной звон при прилёте.
// Выбор запоминается в браузере посетителя. Сцена зовёт window.__sfx('send' | 'land').
{
  const btn = document.getElementById('sound'); let ctx = null, on = false;
  try { on = localStorage.getItem('sound') === '1'; } catch (e) {}
  const show = () => { btn.setAttribute('aria-pressed', on); btn.title = on ? 'Звук увімкнено' : 'Звук вимкнено'; };
  show();
  btn.addEventListener('click', () => { on = !on; show(); try { localStorage.setItem('sound', on ? '1' : '0'); } catch (e) {}
    if (on) { ctx = ctx || new (window.AudioContext || window.webkitAudioContext)(); ctx.resume(); window.__sfx('land'); } });
  window.__sfx = kind => {
    if (!on || (navigator.userActivation && !navigator.userActivation.hasBeenActive)) return; try { ctx = ctx || new (window.AudioContext || window.webkitAudioContext)(); if (ctx.state === 'suspended') ctx.resume(); } catch (e) { return; }
    const t = ctx.currentTime, out = ctx.createGain(); out.gain.value = .5; out.connect(ctx.destination);
    if (kind === 'send') {
      const len = .55, buf = ctx.createBuffer(1, ctx.sampleRate * len, ctx.sampleRate), d = buf.getChannelData(0);
      for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
      const src = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain(); src.buffer = buf; f.type = 'bandpass'; f.Q.value = 1.4;
      f.frequency.setValueAtTime(380, t); f.frequency.exponentialRampToValueAtTime(2600, t + len);
      g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(.22, t + .12); g.gain.exponentialRampToValueAtTime(.001, t + len);
      src.connect(f).connect(g).connect(out); src.start(t); src.stop(t + len);
    } else {
      [[880, 0], [1320, .11]].forEach(([hz, dt]) => { const o = ctx.createOscillator(), g = ctx.createGain(); o.type = 'sine'; o.frequency.value = hz;
        g.gain.setValueAtTime(0, t + dt); g.gain.linearRampToValueAtTime(.18, t + dt + .01); g.gain.exponentialRampToValueAtTime(.001, t + dt + .7);
        o.connect(g).connect(out); o.start(t + dt); o.stop(t + dt + .75); });
    }
  };
}
