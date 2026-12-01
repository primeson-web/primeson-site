"""Делает www/capture.html из index.html: виртуальное время, полное качество, без зерна и покачивания."""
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
<style>#stage{flex:none!important;width:328px!important;height:460px!important;min-height:0!important;-webkit-mask-image:none!important;mask-image:none!important}</style>
"""
rep('<title>', clock + '<title>')
# полное качество в первой сцене
rep("const lite = matchMedia('(max-width: 700px)').matches || matchMedia('(pointer: coarse)').matches;", 'const lite = false;')
# без покачивания камеры и без зерна: цикл склеивается без шва, видео легче
rep('+Math.sin(s*.23)*.035', '+0')
rep('grainK:{value:.045}', 'grainK:{value:0}')
# свечение мягче: в видео белый экран иначе засвечивает мелкий текст
rep('bloomK:{value:.75}', 'bloomK:{value:.4}')
# доступ к холсту сцены для съёмки
rep("stage.appendChild(renderer.domElement);", "stage.appendChild(renderer.domElement);window.__heroCanvas=renderer.domElement;")
open(dst, 'w', encoding='utf-8').write(s)
print('ok')
