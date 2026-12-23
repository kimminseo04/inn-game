const { chromium } = require('playwright');
(async () => { const b = await chromium.launch({ args: ['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'] });
 const p = await b.newPage({ viewport: { width: 640, height: 360 } }); const errs = []; p.on('pageerror', e => errs.push(e.message));
 await p.goto('http://localhost:8768/index.html'); await p.waitForTimeout(2000);
 for (const [lv, night] of [[0,false],[0,true],[1,true],[2,true],[3,false],[4,true],[5,true]]) {
  await p.evaluate(([l,n]) => localStorage.setItem('inn042-save-v1', JSON.stringify({ level: l, night: n, notes: [['연과 단','x']], tea: 3, oil: 3, unlocked: true })), [lv, night]);
  await p.reload(); await p.waitForTimeout(4000); await p.click('section button'); await p.waitForTimeout(600); if (await p.evaluate(() => window.__t.st().ui)) await p.click('section button');
  await p.waitForTimeout(2500);
  const fps = await p.evaluate(() => new Promise(r => { let n = 0, t0 = performance.now(); const f = () => { n++; if (performance.now() - t0 < 3000) requestAnimationFrame(f); else r(n / 3); }; requestAnimationFrame(f); }));
  console.log(lv, night, JSON.stringify(await p.evaluate(() => window.__t.info())), 'swiftshader fps', fps.toFixed(1)); }
 console.log('errors', errs.length); await b.close(); })();
