"""Делает www/capture.html из index.html для съёмки ниш: виртуальное время, полное качество, блок ниш размером телефона."""
import sys

src, dst = sys.argv[1], sys.argv[2]
s = open(src, encoding='utf-8').read()


def rep(old, new, count=1):
    global s
    n = s.count(old)
    assert n >= count, f'не найдено ({n}): {old[:60]}'
    s = s.replace(old, new, count)


clock = """<script>
(()=>{let T=0,q=[],timers=[];
performance.now=()=>T;
window.requestAnimationFrame=f=>{q.push(f);return q.length};window.cancelAnimationFrame=()=>{};
window.setTimeout=(f,ms=0)=>{timers.push({t:T+ms,f});return timers.length};
Object.defineProperty(window,'devicePixelRatio',{get:()=>2});
window.__step=dt=>{T+=dt;const due=timers.filter(x=>x.t<=T);timers=timers.filter(x=>x.t>T);due.forEach(x=>x.f());const c=q;q=[];c.forEach(f=>f(T));};
window.__now=()=>T;})();
</script>
<style>#nview{width:327px!important;height:390px!important;margin-inline:auto}</style>
"""
rep('<title>', clock + '<title>')
# первый экран не нужен: он только тратит время съёмки
rep('hero(false);', '')
# полное качество ниш и сразу живая 3D вместо видео
rep("const nlite=matchMedia('(max-width: 700px)').matches||matchMedia('(pointer: coarse)').matches;", 'const nlite=false;')
rep("if(matchMedia('(max-width: 700px)').matches||matchMedia('(pointer: coarse)').matches){\n  const v=document.createElement('video')",
    "if(false){\n  const v=document.createElement('video')")
# съёмка не зависит от IntersectionObserver: в скрытом окне браузера он не срабатывает
rep('}else window.near3D(nview,startNiches);', '}else startNiches();')
rep("new IntersectionObserver(e=>{vis=e[0].isIntersecting;if(vis&&!raf){quality.pause();raf=requestAnimationFrame(loop);}}).observe(el);",
    "vis=true;raf=requestAnimationFrame(loop);")
rep("const io=new IntersectionObserver(e=>{if(e[0].isIntersecting){io.disconnect();start();}},{rootMargin:'800px 0px'});io.observe(ns.el);", 'start();')
# доступ к холсту ниш для съёмки
rep("r.setPixelRatio(Math.min(devicePixelRatio||1,2));el.appendChild(r.domElement);",
    "r.setPixelRatio(Math.min(devicePixelRatio||1,2));el.appendChild(r.domElement);(window.__mini=window.__mini||{})[id]=r.domElement;")
open(dst, 'w', encoding='utf-8').write(s)
print('ok')
