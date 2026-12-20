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

// Согласие на cookie. Сейчас сайт хранит только необходимое (тема, звук, переход между страницами, сам выбор).
// Аналитику и рекламные пиксели подключать ТОЛЬКО через moodConsent.on('analytics'|'ads', fn): fn вызовется после согласия.
(function(){
  var KEY='mood-consent',VER=1,YEAR=365*864e5,up=(document.currentScript&&document.currentScript.src||'').replace(/assets\/site\.js.*$/,'');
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
        row('ck-a','Аналітика','Статистика відвідувань, щоб розуміти, які сторінки корисні. Зараз не підключена.',0,0)+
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

// Карточки услуг вылетают при прокрутке: левая колонка слева, правая справа, средние снизу;
// в одну колонку (телефон) по очереди слева и справа. При «уменьшить движение» ничего не делаем.
(function(){
  if(!window.IntersectionObserver||matchMedia('(prefers-reduced-motion: reduce)').matches)return;
  document.addEventListener('DOMContentLoaded',function(){
    document.querySelectorAll('.svc-g').forEach(function(g){
      var items=[].slice.call(g.children);if(!items.length)return;
      // уже на экране при загрузке (обновили страницу посреди блока) — показываем сразу, без вылета
      var r=g.getBoundingClientRect();if(r.top<innerHeight&&r.bottom>0)return;
      var sec=g.closest('section')||g.parentNode;sec.style.overflowX='clip';
      var xs=[];items.forEach(function(li){var x=li.offsetLeft;if(xs.indexOf(x)<0)xs.push(x)});xs.sort(function(a,b){return a-b});
      var n=xs.length;
      items.forEach(function(li,k){
        var col=xs.indexOf(li.offsetLeft);
        li.dataset.from=n===1?(k%2?'r':'l'):col===0?'l':col===n-1?'r':'b';
        li.style.setProperty('--d',(n===1?0:col*70)+'ms');
        li.classList.add('fly');
      });
      var io=new IntersectionObserver(function(es){es.forEach(function(e){
        if(!e.isIntersecting)return;var li=e.target;io.unobserve(li);li.classList.add('on');
        setTimeout(function(){li.classList.remove('fly','on');li.style.removeProperty('--d')},1100);
      })},{rootMargin:'0px 0px -12% 0px'});
      items.forEach(function(li){io.observe(li)});
    });
  });
})();
