// Снимает кадры первого экрана без ручной работы: node shoot.mjs <адрес сайта> <capture.html> <папка кадров>
import p from 'puppeteer-core';
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
const [, , url, cap, out] = process.argv, dir = path.dirname(fileURLToPath(import.meta.url));
fs.mkdirSync(out, {recursive: true});
const b = await p.launch({executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless: true, protocolTimeout: 600000, args: ['--enable-gpu', '--use-angle=metal', '--hide-scrollbars']});
const g = await b.newPage(); await g.setViewport({width: 1200, height: 1000, deviceScaleFactor: 2});
g.on('pageerror', e => console.log('ERR', e.message));
await g.evaluateOnNewDocument(() => localStorage.setItem('mood-consent', JSON.stringify({v: 3, t: Date.now(), analytics: false, ads: false})));
await g.exposeFunction('__save', (n, i, d) => fs.writeFileSync(path.join(out, n + String(i).padStart(5, '0') + '.png'), Buffer.from(d, 'base64')));
await g.setRequestInterception(true);
g.on('request', r => r.url() === url && r.isNavigationRequest() ? r.respond({contentType: 'text/html; charset=utf-8', body: fs.readFileSync(cap, 'utf8')}) : r.continue());
await g.goto(url, {waitUntil: 'load'});
await g.evaluate('(async()=>{' + fs.readFileSync(path.join(dir, 'driver.js'), 'utf8') + '\n})()');
for (let last = -1; ;) { const q = await g.evaluate(() => window.__prog); if (q.err) throw new Error(q.err); if (q.done >= 540) break; if (q.done - last > 100) console.log(last = q.done); await new Promise(r => setTimeout(r, 500)); }
await b.close(); console.log('готово');
