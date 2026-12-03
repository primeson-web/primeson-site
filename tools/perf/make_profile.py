"""Делает www/profile.html из index.html: виртуальное время и замер стоимости кадра в каждом блоке.

Каждый кадр рисуется синхронно (__step), затем readPixels ждёт, пока видеокарта закончит: получаем полную
стоимость кадра (процессор + видеокарта) в мс, даже если окно браузера в фоне.
Запуск: python3 make_profile.py index.html www/profile.html, страницу открыть через capserver.py из tools/hero-video,
в консоли: await __profile() — вернёт среднее и 95-й перцентиль по блокам.
"""
import sys

src, dst = sys.argv[1], sys.argv[2]
s = open(src, encoding='utf-8').read()
clock = """<script>
(()=>{let T=0,q=[],timers=[];
performance.now=()=>T;
window.requestAnimationFrame=f=>{q.push(f);return q.length};window.cancelAnimationFrame=()=>{};
window.setTimeout=(f,ms=0)=>{timers.push({t:T+ms,f});return timers.length};
window.__step=dt=>{T+=dt;const due=timers.filter(x=>x.t<=T);timers=timers.filter(x=>x.t>T);due.forEach(x=>x.f());const c=q;q=[];c.forEach(f=>f(T));};
window.__now=()=>T;
const idle=()=>new Promise(r=>requestIdleCallback(r,{timeout:30})); // в фоновой вкладке «простой» почти не наступает
const sync=()=>{for(const c of document.querySelectorAll('canvas')){if(!c.width||c.width<4)continue;const g=c.getContext('webgl2');if(g)g.readPixels(0,0,1,1,g.RGBA,g.UNSIGNED_BYTE,new Uint8Array(4));}};
const BLOCKS=[['hero','stage',null],['build30','build',.3],['build95','build',.95],['niches','nview',null],['maker','mstage',null],['orb','orb',null]];
window.__profile=async(only)=>{const out={};
  for(const [name,id,f] of BLOCKS){if(only&&!only.includes(name))continue;const el=document.getElementById(id);
    if(f!==null){const top=el.getBoundingClientRect().top+scrollY;scrollTo(0,top+(el.offsetHeight-innerHeight)*f);}else el.scrollIntoView({block:'center'});
    for(let i=0;i<40;i++){__step(16.7);await idle();}            // запуск сцены, загрузка моделей, компиляция шейдеров
    for(let i=0;i<300&&id==='nview'&&!window.__nichesReady;i++){__step(16.7);await idle();}
    for(let i=0;i<20;i++){__step(16.7);sync();}                     // прогрев
    const t=[];for(let i=0;i<90;i++){const t0=self.__rt();__step(16.7);sync();t.push(self.__rt()-t0);}
    t.sort((a,b)=>a-b);(window.__partial=window.__partial||{})[name]=out[name]={avg:+(t.reduce((a,b)=>a+b,0)/t.length).toFixed(1),p95:+t[Math.floor(t.length*.95)].toFixed(1)};}
  return out;};
})();
</script>
"""
# настоящее время для замера сохраняем до подмены performance.now
real = "<script>self.__rt=performance.now.bind(performance);</script>\n"
assert s.count('<title>') == 1
s = s.replace('<title>', real + clock + '<title>', 1)
open(dst, 'w', encoding='utf-8').write(s)
print('ok')
