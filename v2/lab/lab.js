// Сторінка «3D-сайти»: ліниве 3D, виміри швидкості, окупність, форма.
const $ = i => document.getElementById(i), root = document.documentElement;
const calm = matchMedia('(prefers-reduced-motion:reduce)').matches;
const theme = () => root.getAttribute('data-theme') === 'light' ? 'light' : 'dark';
const plural = (n, a, b, c) => { const d = n % 10, h = n % 100; return d === 1 && h !== 11 ? a : d > 1 && d < 5 && (h < 12 || h > 14) ? b : c; };
const text = (btn, s) => { btn.querySelector('span').textContent = s; };

// ---------- світло і пауза ----------
const lightLabel = () => text($('b-light'), theme() === 'dark' ? 'Увімкнути світло' : 'Вимкнути світло');
lightLabel();
$('b-light').addEventListener('click', () => { const b = document.querySelector('[data-theme-toggle]'); if (b) b.click(); });
let rings = null, phone = null, jar = null, gears = null, lock = null, tube = null;
new MutationObserver(() => { lightLabel(); [rings, phone, jar, gears, lock, tube].forEach(s => s && s.setTheme(theme())); }).observe(root, {attributes: true, attributeFilter: ['data-theme']});

// ---------- скільки що важить і коли з'явився текст ----------
const kb = b => b >= 1e6 ? (b / 1e6).toFixed(1).replace('.', ',') + ' МБ' : Math.round(b / 1000) + ' КБ';
const weigh = f => performance.getEntriesByType('resource').filter(f).reduce((a, r) => a + (r.encodedBodySize || 0), 0);
const is3d = r => /three\.module|(rings|kit|phone|jar|gears|lock|tube)\.js/.test(r.name), extra = r => /googletagmanager|google-analytics|clarity|analytics\.js/.test(r.name);
function measure() {
  const nav = performance.getEntriesByType('navigation')[0];
  const put = p => { $('m-text').textContent = (p.startTime / 1000).toFixed(1).replace('.', ',') + ' с'; };
  try { new PerformanceObserver(l => l.getEntriesByName('first-contentful-paint').forEach(put)).observe({type: 'paint', buffered: true}); } catch (e) {}
  setTimeout(() => { if ($('m-text').textContent === '…') $('m-text').textContent = 'не виміряно'; }, 4000);
  const base = weigh(r => !is3d(r) && !extra(r)) + (nav ? nav.encodedBodySize || 0 : 0);
  $('m-base').textContent = base ? kb(base) : 'не виміряно';
}

// ---------- 3D: лише після завантаження сторінки й коли браузер вільний ----------
const box = $('rings'), save = navigator.connection && navigator.connection.saveData;
const EXTRA = ['gears', 'lock', 'tube'];
const no3d = why => { EXTRA.forEach(i => $(i).classList.add('off')); $('m-3d').textContent = '0 КБ'; $('m-3dt').textContent = why; };
function weight3d() { const lib = weigh(r => /three\.module/.test(r.name)), own = weigh(r => is3d(r) && !/three\.module/.test(r.name)); $('m-3d').textContent = lib ? kb(lib + own) : '≈ ' + kb(171000 + own); }
// сцена создаётся, когда до неё остаётся меньше экрана
function near(watch, file, fn, done, box = watch, opt = () => ({})) {
  const io = new IntersectionObserver(async e => {
    if (!e.some(x => x.isIntersecting)) return; io.disconnect();
    try { const mod = await import(file); box.classList.add('live'); const s = await mod[fn](box, {theme: theme(), ...opt()}); done(s); if (theme() !== s.theme) s.setTheme(theme()); weight3d(); }
    catch (x) { console.warn('3D:', x); box.classList.remove('live'); if (EXTRA.includes(box.id)) box.classList.add('off'); box.querySelector('canvas')?.remove(); }
  }, {rootMargin: '600px 0px'}); io.observe(watch);
}
async function start() {
  measure();
  if (save) return no3d('увімкнено економію трафіку, тож показуємо знімок сцени');
  try {
    const {mountRings} = await import('./rings.js');
    rings = await mountRings(box, {theme: theme()});
    box.classList.add('live');
    // если CDN не отдаёт размер, берём известный вес сжатой three.module.min.js r170 и ставим «≈»
    weight3d(); near($('phone'), './phone.js', 'mountPhone', s => { phone = s; }); near($('jar').parentNode, './jar.js', 'mountJar', s => { jar = s; calc(); }, $('jar'), () => last);
    near($('gears'), './gears.js', 'mountGears', s => { gears = s; }); near($('lock'), './lock.js', 'mountLock', s => { lock = s; unlock(); }); near($('tube'), './tube.js', 'mountTube', s => { tube = s; fill(); });
    const b = $('b-pause'), sync = () => { text(b, rings.paused ? 'Запустити' : 'Пауза'); b.classList.toggle('off', rings.paused); };
    b.hidden = false; sync(); b.addEventListener('click', () => { rings.paused ? rings.play() : rings.pause(); sync(); });
  } catch (e) { box.querySelector('canvas')?.remove(); no3d('3D недоступне на цьому пристрої, тож показуємо знімок сцени'); }
}
const idle = () => (window.requestIdleCallback || (f => setTimeout(f, 200)))(start, {timeout: 1500});
document.readyState === 'complete' ? idle() : addEventListener('load', idle);

// ---------- редуктор: рядок послуги підсвічує свою шестерню ----------
document.querySelectorAll('#links a').forEach(a => { const on = v => { if (gears) gears.pick(v ? a.dataset.k : null); };
  a.addEventListener('pointerenter', () => on(true)); a.addEventListener('pointerleave', () => on(false)); a.addEventListener('focus', () => on(true)); a.addEventListener('blur', () => on(false)); });
// ---------- замок: барабани стають на місце один за одним, коли блок видно ----------
function unlock() { new IntersectionObserver((e, io) => { if (!e[0].isIntersecting) return; io.disconnect(); [1, 2, 3, 4].forEach(n => setTimeout(() => lock.set(n), 250 + n * 450)); }, {threshold: .6}).observe($('lock')); }

// ---------- окупність ----------
const num = i => { const v = parseFloat($(i).value.replace(/\s/g, '').replace(',', '.')); return isFinite(v) ? v : NaN; };
let calcText = '', attach = false, last = {leads: 40, clients: 10}, wait = 0;
function calc() {
  const cost = num('c-cost'), gain = num('c-gain'), rate = num('c-rate');
  const bad = {'c-cost': !(cost > 0), 'c-gain': !(gain > 0), 'c-rate': !(rate > 0 && rate <= 100)};
  for (const k in bad) $(k).setAttribute('aria-invalid', bad[k]);
  if (bad['c-cost'] || bad['c-gain'] || bad['c-rate']) { $('c-err').textContent = bad['c-rate'] && !bad['c-cost'] && !bad['c-gain'] ? 'Вкажіть число від 1 до 100.' : 'Вкажіть числа, більші за нуль.'; $('c-go').hidden = true; calcText = ''; return; }
  $('c-err').textContent = ''; $('c-go').hidden = false;
  const clients = Math.ceil(cost / gain - 1e-9), leads = Math.ceil(clients * 100 / rate - 1e-9), f = n => n.toLocaleString('uk-UA');
  $('r-big').textContent = f(leads) + ' ' + plural(leads, 'звернення', 'звернення', 'звернень');
  $('r-sub').textContent = f(clients) + ' ' + plural(clients, 'клієнт поверне', 'клієнти повернуть', 'клієнтів повернуть') + ' вартість сайту.';
  last = {leads, clients};
  if (jar) { // шарики досыпаем, когда человек закончил вводить
    clearTimeout(wait); const go = () => { const per = jar.set(leads, clients); $('r-leg').textContent = 'Рожеві кульки: звернення, що стали клієнтами.' + (per > 1 ? ` Одна кулька: ${per} ${plural(per, 'звернення', 'звернення', 'звернень')}.` : ''); $('r-leg').hidden = false; };
    wait = setTimeout(go, 350);
  }
  const show = leads <= 80; $('r-dots').hidden = !show; if (!jar) $('r-leg').hidden = !show;
  $('r-dots').innerHTML = show ? Array.from({length: leads}, (_, i) => `<i${i < clients ? ' class="on"' : ''}></i>`).join('') : '';
  calcText = `Розрахунок: сайт $${f(cost)}, прибуток з клієнта $${f(gain)}, ${f(rate)} зі 100 звернень стають клієнтами. Окупність: ${f(leads)} ${plural(leads, 'звернення', 'звернення', 'звернень')}.`;
}
['c-cost', 'c-gain', 'c-rate'].forEach(i => $(i).addEventListener('input', () => { calc(); compose(); }));
$('c-go').addEventListener('click', () => { attach = true; compose(); $('sent').textContent = 'Розрахунок додано до заявки.'; });

// ---------- форма ----------
// Коли з'явиться сервер (етап 2 плану), вписати адресу: заявка піде напряму, без переходу в Telegram.
const ENDPOINT = '';
const WAY = {
  Telegram: ['Ваш Telegram', '@nickname', 'text', v => /^@?[a-z0-9_]{4,32}$/i.test(v) || /^\+?[\d\s()-]{9,}$/.test(v), 'Вкажіть нікнейм або номер телефону.'],
  WhatsApp: ['Номер WhatsApp', '+380…', 'tel', v => /^\+?[\d\s()-]{9,}$/.test(v), 'Вкажіть номер із кодом країни.'],
  'Телефон': ['Номер телефону', '+380…', 'tel', v => /^\+?[\d\s()-]{9,}$/.test(v), 'Вкажіть номер із кодом країни.'],
  'E-mail': ['Ваш e-mail', 'name@company.com', 'email', v => /^\S+@\S+\.\S{2,}$/.test(v), 'Перевірте адресу: має бути @ і домен.']
};
const way = () => document.querySelector('[name=way]:checked').value, val = i => $(i).value.trim();
function body() { return ['Вітаю! Хочу обговорити проєкт.', `Ім’я: ${val('f-name')}`, `Відповісти: ${way()}, ${val('f-to')}`, `Потрібно: ${val('f-need')}`, val('f-msg') && `Про бізнес: ${val('f-msg')}`, attach && calcText].filter(Boolean).join('\n'); }
function fill() { if (tube) tube.fill([!!val('f-name'), WAY[way()][3](val('f-to')), !!val('f-msg')]); }
function compose() { fill(); $('f-go').href = 'https://t.me/yaroslav_primeson?text=' + encodeURIComponent(body()); }
function setErr(i, e, msg) { $(e).textContent = msg; $(i).setAttribute('aria-invalid', !!msg); return !msg; }
function valid() {
  const a = setErr('f-name', 'e-name', val('f-name') ? '' : 'Напишіть, як до вас звертатися.'), w = WAY[way()], b = setErr('f-to', 'e-to', w[3](val('f-to')) ? '' : w[4]);
  if (!a) $('f-name').focus(); else if (!b) $('f-to').focus(); return a && b;
}
document.querySelectorAll('[name=way]').forEach(r => r.addEventListener('change', () => { const w = WAY[way()]; $('f-tol').textContent = w[0]; const i = $('f-to'); i.placeholder = w[1]; i.type = w[2]; i.autocomplete = w[2] === 'text' ? 'off' : w[2]; setErr('f-to', 'e-to', ''); compose(); }));
$('f').addEventListener('input', e => { if (e.target.id === 'f-name') setErr('f-name', 'e-name', ''); if (e.target.id === 'f-to') setErr('f-to', 'e-to', ''); $('sent').textContent = ''; compose(); });
$('f').addEventListener('submit', e => { e.preventDefault(); $('f-go').click(); });
$('f-go').addEventListener('click', async e => {
  if (!valid()) { e.preventDefault(); e.stopPropagation(); return; }
  compose(); if (tube) tube.send();
  if (!ENDPOINT) { $('sent').textContent = 'Відкрили Telegram. Натисніть там «Надіслати», щоб ми отримали повідомлення.'; return; }
  e.preventDefault(); $('sent').textContent = 'Надсилаємо…';
  try { const r = await fetch(ENDPOINT, {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({text: body()})}); if (!r.ok) throw 0; $('sent').textContent = 'Заявку отримано.'; }
  catch (x) { $('sent').textContent = 'Не вдалося надіслати. Скопіюйте текст і напишіть нам у Telegram або Instagram.'; }
});
$('f-copy').addEventListener('click', () => { if (!valid()) return; const ok = () => { $('sent').textContent = 'Текст скопійовано.'; }, no = () => { $('sent').textContent = body(); }; navigator.clipboard ? navigator.clipboard.writeText(body()).then(ok, no) : no(); });
calc(); compose();

// ---------- закріплена кнопка: є, поки не видно ні першого екрана, ні форми ----------
const vis = new Map(), io = new IntersectionObserver(es => { es.forEach(e => vis.set(e.target, e.isIntersecting)); $('stick').classList.toggle('on', ![...vis.values()].some(Boolean)); });
io.observe(document.querySelector('.h3d .acts')); io.observe($('ask')); io.observe(document.querySelector('.foot'));
