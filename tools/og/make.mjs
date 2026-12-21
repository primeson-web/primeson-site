// Снимает media/og.jpg с живой 3D-сцены главной (заявка уже дошла). Нужен puppeteer-core и сервер на :8767 из корня сайта.
// После: ffmpeg -i og2.png -vf "crop=2368:1243:16:16,scale=1200:630:flags=lanczos" -q:v 3 media/og.jpg; поднять ?v= у og.jpg в index.html, странице «Сайты» и build.py (OG).
import p from 'puppeteer-core';
const b=await p.launch({executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless:true,args:['--enable-gpu','--use-angle=metal','--hide-scrollbars']});
const g=await b.newPage();await g.setViewport({width:1200,height:630,deviceScaleFactor:2});
await g.evaluateOnNewDocument(()=>{localStorage.setItem('mood-consent',JSON.stringify({v:3,t:Date.now(),analytics:false,ads:false}));
 document.addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');s.textContent='.top>*:not(.logo),#main header p,#main .actions,#main footer{display:none!important}.top{position:absolute!important;inset:0 0 auto;background:none!important;backdrop-filter:none!important;border:0!important;justify-content:center;min-height:0!important;padding:30px 0 0!important}.top .logo{margin:0!important;font-size:34px!important}#main{height:630px!important;min-height:630px!important;padding-top:84px!important;box-sizing:border-box}#main h1{font-size:57px!important;line-height:1.08!important;max-width:1130px!important}';document.head.append(s)})});
await g.goto('http://localhost:8767/',{waitUntil:'load'});await new Promise(r=>setTimeout(r,3500));
await g.evaluate(()=>document.querySelector('#send').click());await new Promise(r=>setTimeout(r,4200));
await g.screenshot({path:'og2.png'});await b.close();
