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
