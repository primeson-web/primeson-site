// События поведения для Google Analytics 4. Файл грузит assets/site.js и только после согласия на «Аналітику».
// Личного не собираем: ни введённого, ни скопированного текста, только что нажали, где и как долго смотрели.
// Общие параметры: place — блок страницы, item — на что нажали, choice — выбранное значение, percent, seconds.
// На localhost ничего не уходит: события только складываются в window.dataLayer (так их и проверяем).
(function(){
  var d=document,on=function(t,f,o){(o&&o.el||d).addEventListener(t,f,o||{})};
  function send(n,p){var c=window.moodConsent&&moodConsent.get();if(!c||!c.analytics)return;gtag('event',n,p||{});
    if(window.clarity&&/^(generate_lead|maker_start|maker_copy|page_not_found)$/.test(n))clarity('event',n);}
  function cut(s){return (s||'').replace(/\s+/g,' ').trim().slice(0,100);}
  // у кнопок с анимацией букв текст в разметке удвоен, настоящий лежит в aria-label
  function label(el){return cut(el.getAttribute('aria-label')||el.textContent);}
  function place(el){
    if(el.closest('.crumbs'))return 'crumbs';if(el.closest('.top'))return 'header';if(el.closest('.foot'))return 'footer';
    if(el.closest('.ck,.ck-d'))return 'cookie';
    var s=el.closest('section');if(s)return s.id||s.getAttribute('aria-labelledby')||'section';
    if(el.closest('header'))return 'hero';return el.closest('.prose')?'article':'content';
  }

  // ---- клики ----
  var LEAD=/^https:\/\/t\.me\//;
  function maker(){ // что собрано в конструкторе: уходит вместе с заявкой из него
    var q=function(n){return [].map.call(d.querySelectorAll('#mform [name='+n+']:checked'),function(i){return cut(i.parentNode.textContent)}).join(', ').slice(0,100)};
    var pr=d.getElementById('price'); // data-v — итоговая цена, текст в этот момент ещё докручивается
    return {niche:q('niche'),color:q('color'),features:q('feat'),promo:q('extra'),price_usd:pr?+pr.dataset.v||0:0};
  }
  function onLink(a){
    var u=a.href,p=place(a),t=label(a),path=a.pathname||'';
    if(LEAD.test(u)){var o={method:'telegram',place:p,item:t};if(a.closest('#maker')){var m=maker();for(var k in m)o[k]=m[k];}return send('generate_lead',o);}
    if(/instagram\.com/.test(u))return send('click_instagram',{place:p});
    if(a.closest('#build')&&a.classList.contains('skip'))return send('build_skip',{place:p});
    var h=a.querySelector('h3'),o2={place:p,item:h?cut(h.textContent):t,link_to:a.host===location.host?path+a.hash:a.host};
    if(p==='header'||p==='footer'||p==='crumbs')return send('nav_click',o2);
    if(h&&/\/poslugy\//.test(path))return send('service_open',o2);
    if(h&&/\/blog\//.test(path))return send('article_open',o2);
    send(a.matches('.cta,.btn')?'cta_click':'link_click',o2);
  }
  function onButton(b){
    if(b.hasAttribute('data-theme-toggle'))return setTimeout(function(){send('theme_change',{choice:d.documentElement.getAttribute('data-theme')})},50);
    if(b.classList.contains('burger')){if(b.getAttribute('aria-expanded')!=='true')send('menu_open',{place:'header'});return;}
    if(b.hasAttribute('data-consent-open'))return send('cookie_settings_open',{place:place(b)});
    if(b.id==='send')return send('demo_send',{place:'hero'});
    if(b.id==='sound')return send('sound_toggle',{choice:b.getAttribute('aria-pressed')==='true'?'off':'on'});
    if(b.id==='copy'){var m=maker();m.place='maker';return send('maker_copy',m);}
    if(b.closest('#ntabs'))return send('niche_tab',{choice:label(b)});
    if(b.id==='ngo')return send('cta_click',{place:'niches',item:label(b),link_to:'#maker'});
  }
  var taps=[];
  on('click',function(e){
    var el=e.target;if(!el.closest)return;
    var x=el.closest('a[href],button,summary');
    if(x){
      if(x.tagName==='A')onLink(x);
      else if(x.tagName==='BUTTON')onButton(x);
      else if(!x.parentNode.open)send('faq_open',{place:place(x),item:cut(x.textContent)});
    }
    // главная: кнопка заявки на экране 3D-ноутбука. Сработала, если от клика по сцене заблокировалась обычная кнопка
    var sb=d.getElementById('send');
    if(sb&&el.tagName==='CANVAS'&&!sb.disabled)setTimeout(function(){if(sb.disabled)send('demo_send',{place:'hero',item:'3D'})},0);
    // злые клики: 4 и больше в одну точку за 1,2 с — там что-то не работает или не похоже на то, чем кажется
    if(!e.isTrusted||el.closest('input,label'))return;
    var n=Date.now();taps=taps.filter(function(t){return n-t[0]<1200&&Math.abs(t[1]-e.clientX)<30&&Math.abs(t[2]-e.clientY)<30});
    taps.push([n,e.clientX,e.clientY]);
    if(taps.length===4)send('rage_click',{place:place(el),item:x?label(x):el.tagName.toLowerCase()});
  },{capture:true});

  // ---- конструктор и сравнение ----
  var form=d.getElementById('mform'),started=false;
  if(form)form.addEventListener('change',function(e){
    var i=e.target;if(!i.name)return;
    if(!started){started=true;send('maker_start',{place:'maker'});}
    // цена пересчитывается в этом же событии, поэтому читаем её чуть позже
    setTimeout(function(){send('maker_change',{field:i.name,choice:cut(i.parentNode.textContent),checked:i.checked?'on':'off',price_usd:maker().price_usd})},0);
  });
  var cr=d.getElementById('crange');
  if(cr)cr.addEventListener('change',function(){send('compare_use',{percent:+cr.value})});

  // ---- сборка сайта: до какого этапа досмотрели ----
  var steps=d.getElementById('steps');
  if(steps){var seen={},mark=function(){var li=steps.querySelector('li.on'),k=li&&cut(li.textContent);if(k&&!seen[k]&&spot==='build'){seen[k]=1;send('build_step',{choice:k,step:[].indexOf.call(steps.children,li)+1});}};
    new MutationObserver(mark).observe(steps,{subtree:true,attributes:true,attributeFilter:['class']});}

  // ---- блоки: какой пересёк середину экрана, сколько на него смотрели ----
  var spot='',since=0,spent={},viewed={},active=0,tick=0,maxP=0,left=false,vis=function(){return d.visibilityState==='visible'};
  function name(s){return s.classList.contains('foot')?'footer':s.tagName==='HEADER'?'hero':s.id||s.getAttribute('aria-labelledby')||'section';}
  function bank(){if(spot&&since)spent[spot]=(spent[spot]||0)+(performance.now()-since)/1000;since=vis()?performance.now():0;}
  var line=new IntersectionObserver(function(es){es.forEach(function(e){var n=name(e.target);
    if(e.isIntersecting){bank();spot=n;if(n==='build'&&steps)mark();
      setTimeout(function(){if(spot===n&&!viewed[n]&&vis()){viewed[n]=1;send('section_view',{place:n});}},1000);}
    else if(spot===n){bank();spot='';}});},{rootMargin:'-50% 0px -50% 0px'});
  d.querySelectorAll('header:not(.top),section:not(.ck),.foot').forEach(function(s){line.observe(s)});

  // ---- глубина прокрутки, активное время, дочитывание статьи ----
  var prose=d.querySelector('.post .prose'),end=false,read=false;
  function depth(){var h=d.documentElement.scrollHeight-innerHeight,p=h>50?Math.min(100,Math.round(scrollY/h*100)):100;
    [25,50,75,100].forEach(function(m){if(p>=m-(m===100?1:0)&&maxP<m)send('scroll_depth',{percent:m});});
    maxP=Math.max(maxP,p>=99?100:p);
    if(prose&&!end&&prose.getBoundingClientRect().bottom<innerHeight)end=true;finish();}
  function finish(){if(end&&!read&&active>=30){read=true;send('article_read',{item:cut(d.querySelector('h1').textContent),seconds:active});}}
  on('scroll',function(){if(!tick){tick=1;setTimeout(function(){tick=0;depth()},250);}},{passive:true});
  // активное время: вкладка видна и за последние 30 с было движение, прокрутка или касание
  var last=Date.now();['pointermove','pointerdown','keydown','scroll','touchmove'].forEach(function(t){on(t,function(){last=Date.now()},{passive:true})});
  setInterval(function(){if(!vis()||Date.now()-last>30000)return;active++;if([10,30,60,120,300].indexOf(active)>=0)send('active_time',{seconds:active});if(end)finish();},1000);

  // ---- скорость (LCP, сдвиги вёрстки) ----
  var lcp=0,cls=0;
  function watch(type,f){try{new PerformanceObserver(function(l){l.getEntries().forEach(f)}).observe({type:type,buffered:true})}catch(e){}}
  watch('largest-contentful-paint',function(e){lcp=e.startTime});watch('layout-shift',function(e){if(!e.hadRecentInput)cls+=e.value});

  // ---- уход: на чём остановились; время по блокам досылаем каждый раз, когда вкладку прячут ----
  function hide(){
    var at=spot;bank();since=0;
    Object.keys(spent).forEach(function(k){var s=Math.round(spent[k]);if(s>=2){send('section_time',{place:k,seconds:s});delete spent[k];}});
    if(left)return;left=true;
    send('page_exit',{place:at||'between',percent:maxP,seconds:active});
    if(lcp)send('web_vitals',{lcp_ms:Math.round(lcp),cls_x1000:Math.round(cls*1000)});
  }
  on('visibilitychange',function(){if(vis())since=performance.now();else hide();});
  // capture: gtag на pagehide отправляет очередь, наши события должны попасть в неё раньше
  addEventListener('pagehide',hide,true);

  // ---- копирование контакта и ошибки скриптов ----
  on('copy',function(){var s=String(getSelection());if(/@yaroslav_primeson|@moood/.test(s))send('contact_copy',{place:spot});else if(s.length>20)send('text_copy',{place:spot});});
  var errs=0;function oops(m,src){if(errs++<3)send('js_error',{item:cut(m),link_to:cut((src||'').split('/').pop())});}
  addEventListener('error',function(e){if(e.message&&(e.filename||'').indexOf(location.origin)===0)oops(e.message,e.filename+':'+e.lineno)});
  addEventListener('unhandledrejection',function(e){oops(e.reason&&e.reason.message||'promise','')});

  if(d.documentElement.getAttribute('data-page')==='404')send('page_not_found',{link_to:cut(location.pathname)});
  depth();
})();
