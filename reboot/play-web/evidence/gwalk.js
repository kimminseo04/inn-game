const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: { width: 640, height: 360 } });
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.goto('http://localhost:8768/index.html'); await p.waitForTimeout(2000);
  await p.evaluate(() => localStorage.setItem('inn042-save-v1', JSON.stringify({ level: 0, night: false, notes: [['연과 단','x']], tea: 3, oil: 3, unlocked: true })));
  await p.reload(); await p.waitForTimeout(3500); await p.click('section button'); await p.waitForTimeout(500); await p.click('section button'); await p.waitForTimeout(2000);
  await p.evaluate(() => window.__t.setDay(210));  // 점심: 무→주방 물길, 단→다탁, 윤→(0,0)
  let k = 0;
  for (let i = 0; i < 40 && k < 6; i++) {
    for (const key of ['Mu', 'Dan', 'Yeon']) {
      const q = await p.evaluate(key => window.__t.pos(key), key);
      if (!q || !q.walk) continue;
      await p.evaluate(q => { const x = q.x + 2.9, z = q.z + 1.0; window.__t.go(x, z, Math.atan2(-(q.x - x), -(q.z - z))); }, q);
      await p.waitForTimeout(150); await p.screenshot({ path: `/home/user/test/walk_${key}_${k}.png` }); k++;
    }
    await p.waitForTimeout(1500);
  }
  console.log('shots', k, 'errors', errs.length);
  await b.close();
})();
