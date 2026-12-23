// Переход между страницами по мотивам launch.joinautopilot.com (у них Taxi.js + GSAP, здесь без библиотек).
// Уход: страница чуть уменьшается и темнеет, по краям появляется рамка со скруглёнными углами,
// снизу выезжает шторка с точечным растром и знаком MOOD; затем обычный переход по ссылке.
// Новая страница открывается под той же шторкой, шторка уезжает вверх, страница возвращается к масштабу 1.
// Подключается обычным (не defer) скриптом в <head>: так шторка есть уже на первом кадре новой страницы.
// При «уменьшить движение» переход выключен.
(() => {
  if (matchMedia('(prefers-reduced-motion: reduce)').matches || !Element.prototype.animate) return;
  const KEY = 'pt-cover', root = document.documentElement;
  if ('onpagereveal' in window && 'onpageswap' in window && CSS.supports('view-transition-name', 'none')) return morph();
  const OUT = 'cubic-bezier(.16,1,.3,1)', IN = 'cubic-bezier(.7,0,.84,0)', SOFT = 'cubic-bezier(.65,0,.35,1)';
  const m = () => (innerWidth >= 768 ? 32 : 16), r = () => (innerWidth >= 768 ? 47 : 24);

  try { CSS.registerProperty({name: '--dot', syntax: '<length>', inherits: true, initialValue: '0px'}); } catch (e) {} // плавный сдвиг растра
  const st = document.createElement('style');
  st.textContent = `
.pt{position:fixed;inset:0;z-index:2147483000;pointer-events:none;contain:strict}
.pt-win{position:absolute;inset:0;border-radius:0;box-shadow:0 0 0 200vmax #050608}
.pt-cover{position:absolute;inset:0;clip-path:inset(100% 0 0 0);display:grid;place-items:center;
  background:radial-gradient(60% 50% at 50% 50%,rgba(230,120,181,.14),transparent 70%),
    radial-gradient(circle,rgba(255,255,255,.075) 1.1px,transparent 1.7px) 0 var(--dot,0px)/14px 14px,#0c0d12}
.pt-mark{width:72px;height:72px;border-radius:22px;background:#0a0b0f;border:1px solid #2a2d36;display:grid;place-items:center;
  box-shadow:0 20px 60px rgba(0,0,0,.6);transform:translateY(var(--dot,0px))}
.pt-mark i{width:30px;height:30px;border-radius:50%;background:linear-gradient(90deg,#d388e6,#e678b5 52%,#ffa683);
  box-shadow:0 0 28px rgba(230,120,181,.55);animation:pt-pulse 1.4s ease-in-out infinite alternate}
@keyframes pt-pulse{to{transform:scale(.82);box-shadow:0 0 14px rgba(230,120,181,.35)}}
html.pt-on{background:#050608}
html.pt-on body{transform-origin:50% var(--pt-y,50vh);will-change:transform,filter}
html.pt-on .lamp,html.pt-on .spark{opacity:0!important}
html.pt-in body{transform:scale(.96);filter:brightness(.55)}`;
  root.firstElementChild ? root.firstElementChild.appendChild(st) : root.appendChild(st);

  // шторка вешается на <html>, а не в <body>: body во время перехода уменьшается трансформацией,
  // и fixed внутри него считался бы от всей страницы, а не от экрана
  const ui = document.createElement('div');
  ui.className = 'pt'; ui.setAttribute('aria-hidden', 'true');
  ui.innerHTML = '<div class="pt-win"></div><div class="pt-cover"><div class="pt-mark"><i></i></div></div>';
  const win = ui.firstChild, cover = ui.lastChild;
  const ins = (t, b) => `inset(${t} ${m()}px ${b} ${m()}px round ${r()}px)`;
  const frame = on => [{inset: '0px', borderRadius: '0px'}, {inset: m() + 'px', borderRadius: r() + 'px'}][on ? 1 : 0];
  const shift = (a, b, dur, ease) => cover.animate([{'--dot': a + 'px'}, {'--dot': b + 'px'}], {duration: dur, easing: ease, fill: 'forwards'});
  const done = a => a.finished.catch(() => {});

  // приход: шторка закрывает экран с первого кадра, потом уезжает вверх
  let fromLink = null;
  try { fromLink = JSON.parse(sessionStorage.getItem(KEY) || 'null'); sessionStorage.removeItem(KEY); } catch (e) {}
  if (fromLink && Date.now() - fromLink.t < 8000) {
    root.classList.add('pt-on', 'pt-in');
    Object.assign(win.style, frame(true)); cover.style.clipPath = ins(m() + 'px', m() + 'px');
    root.appendChild(ui);
    const reveal = async () => {
      await new Promise(ok => setTimeout(ok, 60));
      const h = innerHeight;
      shift(0, -h * .1, 460, IN);
      await done(cover.animate([{clipPath: ins(m() + 'px', m() + 'px')}, {clipPath: ins(m() + 'px', (h - m()) + 'px')}], {duration: 460, easing: IN, fill: 'forwards'}));
      const b = document.body;
      b.animate([{transform: 'scale(.96)', filter: 'brightness(.55)'}, {transform: 'scale(1)', filter: 'brightness(1)'}], {duration: 360, easing: SOFT});
      root.classList.remove('pt-in');
      await done(win.animate([frame(true), frame(false)], {duration: 360, easing: SOFT, fill: 'forwards'}));
      ui.remove(); root.classList.remove('pt-on');
    };
    document.readyState === 'loading' ? addEventListener('DOMContentLoaded', reveal, {once: true}) : reveal();
  }

  // уход по внутренней ссылке
  const skip = /\.(md|txt|xml|json|glb|mp4|webp|png|jpg|pdf)$/i;
  let busy = false;
  const ok = (a, e) => {
    if (!a || e.defaultPrevented || e.button || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return false;
    if (a.target && a.target !== '_self' || a.hasAttribute('download') || a.dataset.ptIgnore !== undefined) return false;
    const u = new URL(a.href, location.href);
    if (u.origin !== location.origin || skip.test(u.pathname)) return false;
    if (u.pathname === location.pathname && u.search === location.search) return false; // якорь на этой же странице
    return u;
  };
  addEventListener('click', async e => {
    const a = e.target.closest && e.target.closest('a[href]'), u = ok(a, e);
    if (!u || busy) return;
    e.preventDefault(); busy = true;
    const b = document.body, h = innerHeight;
    root.style.setProperty('--pt-y', scrollY + h / 2 + 'px');
    root.classList.add('pt-on'); root.appendChild(ui);
    Object.assign(win.style, frame(false)); cover.style.clipPath = ins(h + 'px', m() + 'px');
    b.animate([{transform: 'scale(1)', filter: 'brightness(1)'}, {transform: 'scale(.96)', filter: 'brightness(.55)'}], {duration: 260, easing: OUT, fill: 'forwards'});
    await done(win.animate([frame(false), frame(true)], {duration: 260, easing: SOFT, fill: 'forwards'}));
    shift(h * .1, 0, 480, OUT);
    await done(cover.animate([{clipPath: ins((h - m()) + 'px', m() + 'px')}, {clipPath: ins(m() + 'px', m() + 'px')}], {duration: 400, easing: OUT, fill: 'forwards'}));
    try { sessionStorage.setItem(KEY, JSON.stringify({t: Date.now()})); } catch (err) {}
    location.href = u.href;
  });
  // возврат кнопкой «Назад» из кэша браузера: страница была заморожена под шторкой, снимаем её
  addEventListener('pageshow', e => {
    if (!e.persisted) return;
    busy = false; ui.remove(); root.classList.remove('pt-on', 'pt-in');
    document.body && document.body.getAnimations().forEach(a => a.cancel());
  });
  // заранее подгружаем страницу, на которую навели
  const pre = new Set();
  addEventListener('pointerover', e => {
    const a = e.target.closest && e.target.closest('a[href]');
    if (!a) return; const u = ok(a, {button: 0}); if (!u || pre.has(u.href)) return;
    pre.add(u.href); const l = document.createElement('link'); l.rel = 'prefetch'; l.href = u.href; document.head.appendChild(l);
  }, {passive: true});

  // v2: переход средствами браузера (Chrome 126+, Safari 18.2+). Новая страница раскрывается кольцом «O» из точки нажатия,
  // а 3D-сцена услуги перелетает из карточки к заголовку страницы и обратно. Шторка выше остаётся для остальных браузеров.
  function morph() {
    const st = document.createElement('style'), K2 = 'vt'; st.textContent = `
@view-transition{navigation:auto}
::view-transition{background:#0a0b0f}html[data-theme=light]::view-transition{background:#f6f4f9}
.top{view-transition-name:vt-top}
::view-transition-group(*){animation-duration:.7s;animation-timing-function:cubic-bezier(.3,.8,.2,1)}
::view-transition-group(vt-scene){z-index:2}::view-transition-group(vt-top){z-index:3}
::view-transition-image-pair(root){isolation:auto}
::view-transition-old(root){animation:vt-old .7s cubic-bezier(.3,.7,.2,1) both;mix-blend-mode:normal}
::view-transition-new(root){animation:vt-new .85s cubic-bezier(.5,.1,.2,1) both;mix-blend-mode:normal}
::view-transition-old(vt-scene),::view-transition-new(vt-scene){height:100%;width:100%;object-fit:contain}
@keyframes vt-old{to{transform:scale(.97);opacity:.35}}
@keyframes vt-new{from{clip-path:circle(0 at var(--vx,50%) var(--vy,50%))}to{clip-path:circle(150vmax at var(--vx,50%) var(--vy,50%))}}
.vt-o{position:fixed;z-index:2147483000;left:var(--vx,50%);top:var(--vy,50%);width:300vmax;height:300vmax;margin:-150vmax 0 0 -150vmax;border-radius:50%;pointer-events:none;
  background:conic-gradient(#d388e6,#e678b5,#ffa683,#d388e6);-webkit-mask:radial-gradient(closest-side,transparent calc(100% - 14px),#000 calc(100% - 13px));mask:radial-gradient(closest-side,transparent calc(100% - 14px),#000 calc(100% - 13px));animation:vt-ring .85s cubic-bezier(.5,.1,.2,1) both}
@keyframes vt-ring{from{width:0;height:0;margin:0}}`;
    (document.head || root).appendChild(st);
    let hit = null; addEventListener('click', e => { const a = e.target.closest && e.target.closest('a[href]'); hit = a ? {x: e.clientX || a.getBoundingClientRect().left + a.offsetWidth / 2, y: e.clientY || a.getBoundingClientRect().top + a.offsetHeight / 2, el: a.querySelector('[data-s3]')} : null; }, true);
    const seen = e => { if (!e) return false; const r = e.getBoundingClientRect(); return r.width > 0 && r.bottom > 60 && r.top < innerHeight - 20 && +getComputedStyle(e.closest('li') || e).opacity > .5; };
    const name = (e, on) => { if (e) e.style.viewTransitionName = on ? 'vt-scene' : ''; };
    const place = d => { root.style.setProperty('--vx', d.x + 'px'); root.style.setProperty('--vy', d.y + 'px'); };
    addEventListener('pageswap', e => { if (!e.viewTransition) return; const el = hit && hit.el || document.querySelector('.s3.big'), ok = seen(el); if (ok) name(el, true); const r = ok && el.getBoundingClientRect();
      const d = {t: Date.now(), x: hit ? hit.x : innerWidth / 2, y: hit ? hit.y : innerHeight / 2, k: ok ? el.dataset.s3 : ''}; try { sessionStorage.setItem(K2, JSON.stringify(d)); } catch (x) {} e.viewTransition.finished.then(() => name(el, false), () => name(el, false)); hit = null; });
    addEventListener('pagereveal', e => { const v = e.viewTransition; if (!v) return; let d = null; try { d = JSON.parse(sessionStorage.getItem(K2)); sessionStorage.removeItem(K2); } catch (x) {} if (!d || Date.now() - d.t > 9000) return; place(d);
      const el = d.k ? document.querySelector('.s3.big') || document.querySelector(`[data-s3="${d.k}"]`) : null, ok = seen(el); if (ok) name(el, true);
      const o = document.createElement('div'); o.className = 'vt-o'; o.setAttribute('aria-hidden', 'true'); root.appendChild(o); const end = () => { name(el, false); o.remove(); }; v.finished.then(end, end); });
    const pre = new Set(); addEventListener('pointerover', e => { const a = e.target.closest && e.target.closest('a[href]'); if (!a || a.target === '_blank') return; const u = new URL(a.href, location.href); if (u.origin !== location.origin || u.pathname === location.pathname || pre.has(u.pathname)) return; pre.add(u.pathname); const l = document.createElement('link'); l.rel = 'prefetch'; l.href = u.href; document.head.appendChild(l); }, {passive: true});
  }
})();
