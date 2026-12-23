// «Кодовий замок»: чотири барабани — ціна, строк, оплата, доступи. Коли всі стали на місце, замок відкривається.
import {makeStage} from './kit.js';
export async function mountLock(el, opt = {}) {
  const S = await makeStage(el, {...opt, fov: 26, z: 7.3}), {T, scene, lite, calm} = S, Q = Math.PI / 2, P2 = Math.PI * 2;
  const rig = new T.Group(); scene.add(rig); const SEG = lite ? 80 : 160, R0 = .66, W = .7, X = i => (i - 1.5) * (W + .035);
  const alongX = g => g.rotateZ(-Q), words = ['ЦІНА', 'СТРОК', 'ОПЛАТА', 'ДОСТУПИ'], N = 6;
  // барабан: лакированное тело и накатка по краям
  const body = alongX(S.lathe([[.4, -W / 2], [R0 - .03, -W / 2], ...S.arc(R0 - .025, -W / 2 + .025, .025, -Q, 0, 4), ...S.arc(R0 - .025, W / 2 - .025, .025, 0, Q, 4), [.4, W / 2]], SEG));
  const teethN = lite ? 48 : 72, knG = new T.BoxGeometry(.05, .03, .022), drums = [], texs = [], up = new T.Object3D();
  words.forEach((word, i) => {
    const g = new T.Group(); g.position.x = X(i); rig.add(g); S.mesh(g, body, S.shell);
    const kn = new T.InstancedMesh(knG, S.core, teethN * 2); let n = 0; for (const s of [-1, 1]) for (let j = 0; j < teethN; j++) { const a = j / teethN * P2; up.position.set(s * (W / 2 - .045), Math.cos(a) * R0, Math.sin(a) * R0); up.rotation.set(a, 0, 0); up.updateMatrix(); kn.setMatrixAt(n++, up.matrix); } g.add(kn);
    // развёртка: слово и пять пустых позиций
    const tw = 512, th_ = Math.round(tw * P2 * R0 / (W - .13)), t = S.canvasTex(tw, th_, (c, w, h) => { const L = S.LOOK[S.theme], cell = h / N; c.save(); c.translate(0, h); c.scale(1, -1); // на барабане развёртка идёт снизу вверх
      for (let k = 0; k < N; k++) { const y = (k + .5) * cell; c.textAlign = 'center'; c.textBaseline = 'middle'; if (!k) { const gr = c.createLinearGradient(0, 0, w, 0); const a = S.grad(i / 8), b = S.grad((i + 1) / 8), m = S.theme === 'dark' ? 1 : .5; gr.addColorStop(0, '#' + a.multiplyScalar(m).getHexString()); gr.addColorStop(1, '#' + b.multiplyScalar(m).getHexString()); c.fillStyle = gr; let s = 190; c.font = `800 ${s}px Unbounded, sans-serif`; s = Math.min(190, s * (w * .97) / c.measureText(word).width); c.font = `800 ${s}px Unbounded, sans-serif`; c.fillText(word, w / 2, y); } else { c.fillStyle = L.mark; c.globalAlpha = .7; for (let d = 0; d < 5; d++) { const on = (d * 7 + k * 5 + i * 3) % 3; c.beginPath(); c.roundRect(w * (.16 + d * .15), y - 9, on ? 46 : 18, 18, 9); c.fill(); } c.globalAlpha = 1; }
        c.fillStyle = L.mark; c.globalAlpha = .35; c.fillRect(w * .03, k * cell - 1, w * .94, 2.5); c.globalAlpha = 1; } c.restore(); }); texs.push(t);
    const cg = new T.CylinderGeometry(R0 + .0015, R0 + .0015, W - .13, SEG, 1, true); { const u = cg.attributes.uv, p = cg.attributes.position; for (let v = 0; v < u.count; v++) { const uu = u.getX(v), yy = p.getY(v); u.setXY(v, yy / (W - .13) + .5, uu); } } alongX(cg);
    const m = new T.Mesh(cg, new T.MeshBasicMaterial({map: t, transparent: true, toneMapped: false, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2})); g.add(m);
    const off = [2.2, -3.1, 3.7, -2.6][i] * P2 / N * (1 + i * .2); drums.push({g, a: off, from: off, to: off, ok: false});
  });
  // торцевые крышки с кольцами-шкалами; розовый сердечник виден, когда замок раскрыт
  const cap = S.lathe([[0, 0], [.5, 0], ...S.arc(.72, .05, .05, -Q, 0, 4), [.77, .16], ...S.arc(.69, .3, .08, 0, Q, 6), [.5, .4], ...S.arc(.42, .44, .04, -Q, 0, 3).reverse(), [.4, .5], ...S.arc(.36, .52, .04, 0, Q, 4), [0, .56]], SEG);
  const ends = [-1, 1].map(s => { const g = new T.Group(); rig.add(g); const c = S.mesh(g, cap, S.shell); c.rotation.z = -s * Q; c.scale.y = .8; const r = S.mesh(g, new T.TorusGeometry(.772, .02, 10, SEG), S.core); r.rotation.y = Q; r.position.x = s * .12; const r2 = S.mesh(g, new T.TorusGeometry(.42, .02, 10, SEG), S.core); r2.rotation.y = Q; r2.position.x = s * .37; return {g, s}; });
  const pink = S.candy.clone(); pink.metalness = .5; pink.roughness = .14; pink.color.set('#ec82b6'); const rod = S.mesh(rig, alongX(new T.CylinderGeometry(.38, .38, 3.5, SEG)), pink);
  for (const s of [-1, 1]) for (let k = 0; k < 2; k++) { const r = S.mesh(rig, new T.TorusGeometry(.385, .014, 8, SEG), S.core, false); r.rotation.y = Q; r.position.x = s * (1.55 + k * .1); }
  // планка-указатель: слово под ней и есть код
  const rail = [-1, 1].map(s => { const b = S.mesh(rig, new T.CapsuleGeometry(.022, 2.98, 6, 14).rotateZ(Q), S.core); b.position.set(0, s * .215, R0 + .035); return b; });
  const SHIFT = -Math.PI / N; // середина первой ячейки — точно под указателем
  let open = 0, openTo = 0, started = false; const f = S.follow();
  S.onTheme = () => texs.forEach(t => t.redraw());
  const solved = () => drums.every(d => d.ok);
  S.set = n => { drums.forEach((d, i) => { if (i < n && !d.ok) { d.ok = true; d.to = 0; } }); S.wake(); };
  S.scramble = () => { if (calm) return; openTo = 0; drums.forEach((d, i) => { d.ok = false; d.to = (2 + i % 3) * P2 / N * (i % 2 ? -1 : 1) + (i % 2 ? -P2 : P2); }); S.wake(); setTimeout(() => S.set(1), 900); [1, 2, 3].forEach(i => setTimeout(() => S.set(i + 1), 900 + i * 450)); };
  S.step = dt => {
    const mv = f.step(dt); let m = 0; drums.forEach(d => { const e = d.to - d.a; d.v = ((d.v || 0) + e * 60 * dt) * Math.exp(-dt * 11); d.a = dt ? d.a + d.v * dt : d.to; m = Math.max(m, Math.abs(d.to - d.a), Math.abs(d.v)); d.g.rotation.x = d.a + SHIFT; });
    if (solved() && m < .12) openTo = 1; else if (!solved()) openTo = 0; if (!dt && solved()) open = openTo = 1; open += (openTo - open) * (1 - Math.exp(-dt * 5));
    ends.forEach(e => { e.g.position.x = e.s * (1.475 + open * .3); e.g.rotation.x = open * e.s * 1.1; }); rod.rotation.x = open;
    rig.rotation.set(.13 + f.y * .2, -.36 + f.x * .3, .1); return mv || m > .003 || Math.abs(openTo - open) > .002;
  };
  S.cv.style.cursor = 'pointer'; S.cv.addEventListener('click', S.scramble);
  if (calm || opt.capture) S.set(4); await S.fonts(); S.start(); return S;
}
