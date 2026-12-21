// 무가 걸을 때 옷(소매 포함) 정점이 가구 상자 안으로 들어가는지 숫자로 잰다
const { chromium } = require('playwright');
const must = (ok, what) => { console.log(ok ? 'PASS' : 'FAIL', what); if (!ok) process.exitCode = 1; };
const KEY = process.argv[2] || 'Mu';
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: { width: 320, height: 180 } });
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.goto('http://localhost:8768/index.html'); await p.waitForTimeout(2000); if (process.env.SLOW) await p.route('**/cast/**', async r => { await new Promise(f => setTimeout(f, 8000)); await r.continue(); });
  await p.evaluate(() => localStorage.setItem('inn042-save-v1', JSON.stringify({ level: 0, night: false, notes: [['연과 단','x']], tea: 3, oil: 3, unlocked: true })));
  await p.reload(); await p.waitForTimeout(process.env.SLOW ? 300 : 3500); await p.click('section button'); await p.waitForTimeout(600); if (process.env.SLOW) await p.evaluate(() => window.__t.setDay(205));
  if (await p.evaluate(() => window.__t.st().ui)) await p.click('section button');
  await p.evaluate(() => window.__t.go(6, 6, 0));
  let worst = { depth: 0 }, samples = 0, hitFrames = 0;
  for (const t0 of [5, 205, 405, 5]) {
    await p.evaluate(v => window.__t.setDay(v), t0);
    for (let i = 0; i < 70; i++) {
      await p.waitForTimeout(250);
      const r = await p.evaluate(key => {
        const g = window.__t.obj(key), S = window.__t.solid(); g.updateMatrixWorld(true);
        const v = new g.position.constructor(); let best = { depth: 0 }, n = 0;
        g.traverse(o => { if (!o.isSkinnedMesh) return; const pos = o.geometry.attributes.position;
          for (let i = 0; i < pos.count; i += 3) { o.getVertexPosition(i, v); v.applyMatrix4(o.matrixWorld); n++;
            for (const [a, b, w, d, h = 4] of S) { if (v.y > h) continue; const dx = w - Math.abs(v.x - a), dz = d - Math.abs(v.z - b);
              if (dx > 0 && dz > 0) { const dep = Math.min(dx, dz, h - v.y); if (dep > best.depth) best = { depth: dep, mesh: o.name, box: [a, b, w, d, h], y: +v.y.toFixed(2) }; } } } });
        const q = window.__t.pos(key); return { best, n, walk: q.walk, x: q.x, z: q.z };
      }, KEY);
      samples++; if (r.best.depth > 0.005) hitFrames++;
      if (r.best.depth > worst.depth) worst = { ...r.best, at: [+r.x.toFixed(2), +r.z.toFixed(2)], walk: r.walk, t0 };
    }
  }
  console.log(KEY, 'frames', samples, 'frames with >5mm inside a box', hitFrames, 'worst', JSON.stringify(worst));
  must(worst.depth <= 0.02, KEY + ' clothes stay out of furniture (max depth <= 2cm)');
  must(errs.length === 0, 'no page errors');
  await b.close();
})();
