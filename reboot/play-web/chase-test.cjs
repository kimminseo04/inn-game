// 들켰을 때 추격·등불 0 끝 시험: index.html에 시험용 window.__t(dec, st)를 넣은 사본으로 돌린다. 본 게임에는 없음.
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: { width: 320, height: 180 } });
  p.on('pageerror', e => console.log('ERR', e.message));
  await p.goto('http://localhost:8768/index.html'); await p.waitForTimeout(2000);
  await p.evaluate(() => localStorage.setItem('inn042-save-v1', JSON.stringify({ level: 0, night: true, notes: [['연과 단', 'x']], tea: 3, oil: 2, unlocked: true })));
  await p.reload(); await p.waitForTimeout(3000);
  await p.click('section button'); await p.waitForTimeout(600); await p.click('section button'); await p.waitForTimeout(6000);
  const st = () => p.evaluate(() => window.__t.st());
  console.log('restored (no false exposure)', JSON.stringify(await st()));
  await p.evaluate(() => window.__t.dec()); await p.waitForTimeout(300);
  console.log('after wrong answer', JSON.stringify(await st()));
  for (let i = 0; i < 6; i++) { await p.waitForTimeout(5000); const s = await st(); console.log('t+' + (i + 1) * 5, JSON.stringify(s)); if (s.ui) break; }
  await p.click('section button'); await p.waitForTimeout(2000);
  console.log('after closing', JSON.stringify(await st()), 'save:', await p.evaluate(() => localStorage.getItem('inn042-save-v1')));
  await b.close();
})();
