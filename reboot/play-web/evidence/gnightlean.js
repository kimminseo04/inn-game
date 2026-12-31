// 어려움·보통 밤: 몸 기울기(GPT #42 poseHorror) 때문에 인물 옷 정점이 가구 상자 안으로 들어가는지 잰다
const { chromium } = require('playwright');
const must = (ok, what) => { console.log(ok ? 'PASS' : 'FAIL', what); if (!ok) process.exitCode = 1; };
const MODE = process.env.MODE || 'hard';
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: { width: 320, height: 180 } });
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.goto('http://localhost:8768/index.html'); await p.waitForTimeout(1500);
  await p.evaluate(m => localStorage.setItem('inn042-save-v1', JSON.stringify({ level: 0, night: true, notes: ['연','무','단','봉인지','두 찻잔','봉인병','연과 단','칠 호실'].map(k => [k, k]), tea: 3, oil: 2, unlocked: true, difficulty: m })), MODE);
  await p.reload(); await p.waitForTimeout(4000); await p.click('section button'); await p.waitForTimeout(600);
  if (await p.evaluate(() => window.__t.st().ui)) await p.click('section button');
  await p.evaluate(() => { window.__t.calm && window.__t.calm(); window.__t.go(6.5, 7.5, 0); });
  const keys = ['Yeon', 'Dan', 'Mu', 'Yun'], worst = {};
  for (let i = 0; i < 40; i++) {
    await p.waitForTimeout(300);
    const r = await p.evaluate(keys => keys.map(key => { const g = window.__t.obj(key); if (!g) return { key, depth: -1 };
      const S = window.__t.solid(); g.updateMatrixWorld(true); const v = new g.position.constructor(); let best = { key, depth: 0 };
      g.traverse(o => { if (!o.isSkinnedMesh) return; const pos = o.geometry.attributes.position;
        for (let i = 0; i < pos.count; i += 3) { o.getVertexPosition(i, v); v.applyMatrix4(o.matrixWorld);
          for (const [a, b, w, d, h = 4] of S) { if (v.y > h) continue; const dx = w - Math.abs(v.x - a), dz = d - Math.abs(v.z - b);
            if (dx > 0 && dz > 0) { const dep = Math.min(dx, dz, h - v.y); if (dep > best.depth) best = { key, depth: dep, mesh: o.name, y: +v.y.toFixed(2) }; } } } });
      return best; }), keys);
    for (const q of r) if (!worst[q.key] || q.depth > worst[q.key].depth) worst[q.key] = q;
  }
  console.log(MODE, JSON.stringify(worst));
  for (const k of keys) must(worst[k] && worst[k].depth >= 0 && worst[k].depth <= 0.02, `${MODE} night ${k} clothes stay out of furniture (max ${worst[k] && (worst[k].depth * 100).toFixed(1)}cm)`);
  must(errs.length === 0, 'no page errors');
  await b.close();
})();
