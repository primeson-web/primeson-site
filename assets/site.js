// MOOD: тема (тёмная по умолчанию, выбор помнится), шапка при прокрутке, меню на телефоне.
// Подключается обычным <script> в <head>, чтобы тема ставилась до первой отрисовки (без вспышки).
(function(){
  var d=document.documentElement,t=null;
  try{t=localStorage.getItem('mood-theme')}catch(e){}
  d.setAttribute('data-theme',t==='light'?'light':'dark');
  function meta(){var m=document.querySelector('meta[name="theme-color"]');if(m)m.setAttribute('content',d.getAttribute('data-theme')==='light'?'#f7f5f9':'#0a0b0f');}
  document.addEventListener('DOMContentLoaded',function(){
    meta();
    var top=document.querySelector('.top');
    if(top){
      var sz=function(){d.style.setProperty('--hdr-h',top.offsetHeight+'px')};sz();if(window.ResizeObserver)new ResizeObserver(sz).observe(top);else addEventListener('resize',sz);
      var on=function(){top.classList.toggle('scrolled',scrollY>8)};on();addEventListener('scroll',on,{passive:true});
      var b=top.querySelector('.burger');
      var close=function(){top.classList.remove('open');if(b)b.setAttribute('aria-expanded','false')};
      if(b)b.addEventListener('click',function(){var o=top.classList.toggle('open');b.setAttribute('aria-expanded',o?'true':'false')});
      top.querySelectorAll('nav a').forEach(function(a){a.addEventListener('click',close)});
      document.addEventListener('keydown',function(e){if(e.key==='Escape')close()});
      document.addEventListener('click',function(e){if(!top.contains(e.target))close()});
    }
    document.querySelectorAll('[data-theme-toggle]').forEach(function(btn){
      var sync=function(){var l=d.getAttribute('data-theme')==='light';btn.setAttribute('aria-label',l?'Увімкнути темну тему':'Увімкнути світлу тему');btn.setAttribute('aria-pressed',l?'true':'false')};
      sync();
      btn.addEventListener('click',function(){
        var n=d.getAttribute('data-theme')==='light'?'dark':'light';
        d.setAttribute('data-theme',n);try{localStorage.setItem('mood-theme',n)}catch(e){}
        meta();document.querySelectorAll('[data-theme-toggle]').forEach(function(x){x.setAttribute('aria-pressed',n==='light'?'true':'false');x.setAttribute('aria-label',n==='light'?'Увімкнути темну тему':'Увімкнути світлу тему')});
        dispatchEvent(new CustomEvent('themechange',{detail:n}));
      });
    });
  });
})();

// Согласие на cookie. Необходимое (тема, звук, переход между страницами, сам выбор) хранится всегда, Google Analytics — только с согласия.
// Аналитику и рекламные пиксели подключать ТОЛЬКО через moodConsent.on('analytics'|'ads', fn): fn вызовется после согласия.
(function(){
  var KEY='mood-consent',VER=2,YEAR=365*864e5,up=(document.currentScript&&document.currentScript.src||'').replace(/assets\/site\.js.*$/,'');
  var subs={analytics:[],ads:[]},st=null;
  try{st=JSON.parse(localStorage.getItem(KEY)||'null')}catch(e){}
  if(!st||st.v!==VER||Date.now()-st.t>YEAR)st=null;
  function fire(){['analytics','ads'].forEach(function(c){if(st&&st[c]){subs[c].forEach(function(f){try{f()}catch(e){}});subs[c]=[];}});}
  function save(a,b){st={v:VER,t:Date.now(),analytics:!!a,ads:!!b};try{localStorage.setItem(KEY,JSON.stringify(st))}catch(e){}
    hideBar();fire();dispatchEvent(new CustomEvent('consentchange',{detail:st}));}
  var bar=null,dlg=null;
  function hideBar(){if(bar){bar.classList.remove('in');var b=bar;setTimeout(function(){b.remove()},300);bar=null;}}
  function h(html){var t=document.createElement('template');t.innerHTML=html.trim();return t.content.firstChild;}
  function showBar(){
    if(bar)return;
    bar=h('<section class="ck" role="region" aria-label="Згода на cookie"><p class="ck-t">Cookie та сховище браузера</p>'+
      '<p>Необхідні дані лише запам’ятовують тему й налаштування сайту. Аналітику й рекламні пікселі вмикаємо тільки з вашої згоди. <a href="'+up+'cookies/">Детальніше</a></p>'+
      '<div class="ck-b"><button type="button" class="ck-yes">Прийняти всі</button><button type="button" class="ck-no">Лише необхідні</button><button type="button" class="ck-set">Налаштувати</button></div></section>');
    bar.querySelector('.ck-yes').onclick=function(){save(1,1)};
    bar.querySelector('.ck-no').onclick=function(){save(0,0)};
    bar.querySelector('.ck-set').onclick=openDlg;
    document.body.appendChild(bar);window.moodRoll&&moodRoll(bar);requestAnimationFrame(function(){requestAnimationFrame(function(){bar&&bar.classList.add('in')})});
  }
  function row(id,name,desc,on,lock){return '<label class="ck-r"><span><b>'+name+'</b><small>'+desc+'</small></span><input type="checkbox" id="'+id+'"'+(on?' checked':'')+(lock?' disabled':'')+'><i aria-hidden="true"></i></label>';}
  function openDlg(){
    if(!dlg){
      dlg=h('<dialog class="ck-d" aria-labelledby="ckh"><h2 id="ckh">Налаштування cookie</h2>'+
        row('ck-n','Необхідні','Тема, звук, плавний перехід між сторінками і ваш вибір щодо cookie. Без них сайт не запам’ятає налаштувань.',1,1)+
        row('ck-a','Аналітика',GA_ID?'Google Analytics: які сторінки й блоки переглядають і що натискають, щоб робити сайт зручнішим. Без імен і введеного тексту.':'Статистика відвідувань, щоб розуміти, які сторінки корисні. Зараз не підключена.',0,0)+
        row('ck-m','Реклама','Пікселі Meta й Google Ads для вимірювання реклами. Зараз не підключені.',0,0)+
        '<p class="ck-note">Змінити вибір можна будь-коли в підвалі сайту. <a href="'+up+'cookies/">Політика cookie</a></p>'+
        '<div class="ck-b"><button type="button" class="ck-save">Зберегти вибір</button><button type="button" class="ck-yes">Прийняти всі</button></div></dialog>');
      dlg.querySelector('.ck-save').onclick=function(){save(dlg.querySelector('#ck-a').checked,dlg.querySelector('#ck-m').checked);dlg.close()};
      dlg.querySelector('.ck-yes').onclick=function(){save(1,1);dlg.close()};
      dlg.addEventListener('click',function(e){if(e.target===dlg)dlg.close()});
      document.body.appendChild(dlg);window.moodRoll&&moodRoll(dlg);
    }
    dlg.querySelector('#ck-a').checked=!!(st&&st.analytics);dlg.querySelector('#ck-m').checked=!!(st&&st.ads);
    if(dlg.showModal)dlg.showModal();else dlg.setAttribute('open','');
  }
  window.moodConsent={get:function(){return st},open:openDlg,on:function(c,f){if(st&&st[c])f();else subs[c].push(f);}};
  // Google Analytics 4: грузится только после согласия на «Аналітика». Пустой GA_ID — аналитика выключена.
  // Тот же ID читает tools/pages/build.py, чтобы политика cookie описывала то, что реально подключено.
  var GA_ID='G-XSPCC964KM';
  if(GA_ID){
    window.dataLayer=window.dataLayer||[];window.gtag=function(){dataLayer.push(arguments)};
    // localhost: в Google ничего не шлём, события видно в dataLayer. Свои визиты: открыть сайт с ?internal=1 —
    // устройство запомнится, и GA пометит его трафик как внутренний (traffic_type=internal), ?internal=0 — снять.
    var d0=document.documentElement,LOCAL=/^(localhost|127\.|\[::1\])/.test(location.hostname),mine=null;
    try{var iq=/[?&]internal=([01])/.exec(location.search);if(iq)iq[1]==='1'?localStorage.setItem('mood-internal','1'):localStorage.removeItem('mood-internal');mine=localStorage.getItem('mood-internal')}catch(e){}
    var add=function(src){var sc=document.createElement('script');sc.async=true;sc.src=src;document.head.appendChild(sc);};
    window.moodConsent.on('analytics',function(){
      gtag('js',new Date());
      var p=location.pathname,cfg={page_type:d0.getAttribute('data-page')||(/\/blog\/[^/]+\//.test(p)?'article':/\/blog\//.test(p)?'blog':/\/poslugy\/[^/]+\//.test(p)?'service':/\/poslugy\//.test(p)?'services':/\/kontakty\//.test(p)?'contacts':/\/(cookies|litsenzii)\//.test(p)?'legal':'home'),
        user_properties:{site_theme:d0.getAttribute('data-theme')}};
      if(mine)cfg.traffic_type='internal';
      gtag('config',GA_ID,cfg);
      if(!LOCAL)add('https://www.googletagmanager.com/gtag/js?id='+GA_ID);
      // события поведения; ждём разметку, если согласие уже было и скрипт идёт из <head>
      var go=function(){add(up+'assets/analytics.js')};document.readyState==='loading'?document.addEventListener('DOMContentLoaded',go):go();
    });
    // метки рекламы (utm_*, gclid…): пока человек не ответил про cookie, переносим их в адрес следующей страницы,
    // чтобы источник не потерялся, если он согласится не на первой. В браузере ничего не храним; после ответа не переносим.
    document.addEventListener('click',function(e){
      if(st||!/[?&](utm_|gclid|fbclid|ttclid)/.test(location.search))return;
      var a=e.target.closest&&e.target.closest('a[href]');if(!a||a.origin!==location.origin||a.pathname===location.pathname||/\.\w+$/.test(a.pathname))return;
      var u=new URL(a.href);new URLSearchParams(location.search).forEach(function(v,k){if(/^(utm_\w+|gclid|fbclid|ttclid)$/.test(k)&&!u.searchParams.has(k))u.searchParams.set(k,v)});
      a.href=u.href;
    },true);
    // согласие отозвали: выключаем отправку и стираем cookie _ga*
    addEventListener('consentchange',function(e){window['ga-disable-'+GA_ID]=!e.detail.analytics;if(e.detail.analytics)return;
      document.cookie.split(';').forEach(function(c){var n=c.split('=')[0].trim();if(/^_ga/.test(n)){var h=location.hostname;
        ['',h,'.'+h].forEach(function(d){document.cookie=n+'=;expires=Thu, 01 Jan 1970 00:00:00 GMT;path=/'+(d?';domain='+d:'')})}});});
  }
  // Microsoft Clarity (записи визитов и карты кликов): тоже только после согласия на «Аналітика». Пусто — выключено.
  // Включая его впервые, поднять VER выше: запись визита — новое, согласие нужно спросить заново.
  var CLARITY_ID='';
  if(CLARITY_ID){
    window.moodConsent.on('analytics',function(){
      window.clarity=window.clarity||function(){(clarity.q=clarity.q||[]).push(arguments)};
      clarity('consentv2',{ad_Storage:'denied',analytics_Storage:'granted'});
      try{if(localStorage.getItem('mood-internal'))clarity('set','traffic','internal')}catch(e){}
      if(/^(localhost|127\.|\[::1\])/.test(location.hostname))return;
      var sc=document.createElement('script');sc.async=true;sc.src='https://www.clarity.ms/tag/'+CLARITY_ID;document.head.appendChild(sc);
    });
    // согласие отозвали: стираем cookie Clarity и останавливаем запись
    addEventListener('consentchange',function(e){if(e.detail.analytics||!window.clarity)return;
      clarity('consentv2',{ad_Storage:'denied',analytics_Storage:'denied'});clarity('stop');
      ['_clck','_clsk'].forEach(function(n){['',location.hostname,'.'+location.hostname].forEach(function(d){document.cookie=n+'=;expires=Thu, 01 Jan 1970 00:00:00 GMT;path=/'+(d?';domain='+d:'')})});});
  }
  document.addEventListener('DOMContentLoaded',function(){
    document.querySelectorAll('[data-consent-open]').forEach(function(b){b.addEventListener('click',function(e){e.preventDefault();openDlg()})});
    if(!st)setTimeout(showBar,600);
  });
})();

// Кнопки с текстом: при наведении буквы по очереди уезжают вниз, сверху приезжают такие же.
// Текст режется на буквы один раз; читалкам экрана отдаём цельный текст через aria-label.
(function(){
  var SEL='a.cta,a.btn,button.btn,.f-soc a,.top .tg,.top #menu a,.ck-b button';
  function wrap(el){
    if(el.dataset.roll)return;
    var nodes=[].filter.call(el.childNodes,function(n){return n.nodeType===3&&n.nodeValue.trim()});
    if(!nodes.length)return;
    el.dataset.roll='1';
    if(!el.hasAttribute('aria-label'))el.setAttribute('aria-label',el.textContent.replace(/\s+/g,' ').trim());
    var k=0;
    nodes.forEach(function(n){
      var out=document.createElement('span');out.className='rl';out.setAttribute('aria-hidden','true');
      n.nodeValue.split(/(\s+)/).forEach(function(w){
        if(!w)return;
        if(/^\s+$/.test(w)){out.appendChild(document.createTextNode(' '));return;}
        var ws=document.createElement('span');ws.className='rl-w';
        Array.from(w).forEach(function(ch){
          var c=document.createElement('span');c.className='rl-c';c.style.setProperty('--i',k++);
          var i=document.createElement('span');i.className='rl-i';
          var a=document.createElement('span'),b=document.createElement('span');a.textContent=b.textContent=ch;
          i.appendChild(a);i.appendChild(b);c.appendChild(i);ws.appendChild(c);
        });
        out.appendChild(ws);
      });
      n.parentNode.replaceChild(out,n);
    });
  }
  window.moodRoll=function(root){(root||document).querySelectorAll(SEL).forEach(wrap)};
  document.addEventListener('DOMContentLoaded',function(){moodRoll()});
})();

// Карточки услуг влетают из-за краёв экрана в такт прокрутке (не по таймеру): левая колонка слева,
// правая справа, средние снизу из глубины; в одну колонку (телефон) по очереди слева и справа.
// Прокрутили назад — разлетаются обратно. Стартует только когда шрифты загружены, до этого карточки скрыты.
// При «уменьшить движение» карточки просто стоят.
(function(){
  if(matchMedia('(prefers-reduced-motion: reduce)').matches)return;
  var grids=[],ticking=false,ready=false;
  var ease=function(t){return 1-Math.pow(1-t,3)};
  function setup(g){
    var items=[].slice.call(g.children);if(!items.length)return;
    var xs=[];items.forEach(function(li){var x=li.offsetLeft;if(xs.indexOf(x)<0)xs.push(x)});xs.sort(function(a,b){return a-b});
    var n=xs.length;
    items.forEach(function(li,k){var col=xs.indexOf(li.offsetLeft);
      li._from=n===1?(k%2?'r':'l'):col===0?'l':col===n-1?'r':'b';li._lag=n===1?0:col*.06;});
    // карточки летят из-за краёв окна: обрезаем по ближайшему блоку во всю ширину (не body — его overflow уходит на окно)
    var w=g.parentNode,cw=document.documentElement.clientWidth;while(w&&w!==document.body&&w.offsetWidth<cw-2)w=w.parentNode;
    if(w&&w!==document.body)w.style.overflowX='clip';else g.parentNode.style.overflowX='clip';
    grids.push({g:g,items:items,one:n===1});
  }
  function pose(li,p,one){
    if(p>=1){li.style.transform='';li.style.opacity='';li.style.willChange='';return;}
    var q=1-ease(Math.max(0,p)),f=li._from,t;
    if(f==='b')t='translate3d(0,'+(q*55)+'vh,'+(-q*600)+'px) rotateX('+(-q*40)+'deg) scale('+(1-q*.35)+')';
    else{var sg=f==='l'?-1:1;t='translate3d('+(sg*q*(one?110:75))+'vw,'+(q*18)+'vh,'+(-q*300)+'px) rotateY('+(-sg*q*50)+'deg) rotateZ('+(sg*q*14)+'deg) scale('+(1-q*.25)+')';}
    li.style.willChange='transform,opacity';li.style.transform=t;li.style.opacity=Math.min(1,p*1.6).toFixed(3);
  }
  function update(){ticking=false;if(!ready)return;var vh=innerHeight;
    grids.forEach(function(o){o.items.forEach(function(li){
      var g=li.parentNode,top=g.getBoundingClientRect().top+li.offsetTop-(li.offsetParent===g?0:g.offsetTop); // место карточки без учёта её сдвига
      // 0 — верх карточки у нижнего края экрана, 1 — поднялся до 45% высоты экрана
      var p=(vh*(1-li._lag)-top)/(vh*.55);pose(li,Math.min(1,p),o.one);});});}
  function onScroll(){if(!ticking){ticking=true;requestAnimationFrame(update);}}
  document.addEventListener('DOMContentLoaded',function(){
    var gs=document.querySelectorAll('.svc-g');if(!gs.length)return;
    document.documentElement.classList.add('svc-wait');
    gs.forEach(setup);
    var go=function(){if(ready)return;ready=true;update();document.documentElement.classList.remove('svc-wait');};
    // ждём шрифты (не дольше 2,5 с), чтобы карточки не прилетали с системным шрифтом
    if(document.fonts&&document.fonts.ready)Promise.race([document.fonts.ready,new Promise(function(r){setTimeout(r,2500)})]).then(go);else go();
    addEventListener('scroll',onScroll,{passive:true});addEventListener('resize',function(){grids=[];gs.forEach(setup);onScroll();});
  });
})();
