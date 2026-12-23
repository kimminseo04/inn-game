// 고친 뒤에도 연·단·무·윤이 아침/점심/저녁 자리에 도착해 멈추는지 확인
const { chromium } = require('playwright');
const must = (ok, what) => { console.log(ok ? 'PASS' : 'FAIL', what); if (!ok) process.exitCode = 1; };
const plan = { Yeon: [[-2,3],[-2,3],[-3,-2]], Dan: [[-4.38,-2.87],[5,4],[5,4]], Mu: [[-6,-5],[-3.8,-8],[-6,-5]], Yun: [[0,-4],[0,0],[0,3.5]] };
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: { width: 320, height: 180 } });
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.goto('http://localhost:8768/index.html'); await p.waitForTimeout(2000);
  await p.evaluate(() => localStorage.setItem('inn042-save-v1', JSON.stringify({ level: 0, night: false, notes: [['연과 단','x']], tea: 3, oil: 3, unlocked: true })));
  await p.reload(); await p.waitForTimeout(3500); await p.click('section button'); await p.waitForTimeout(600);
  if (await p.evaluate(() => window.__t.st().ui)) await p.click('section button');
  await p.evaluate(() => window.__t.go(6.5, 7.5, 0));
  for (const [t0, si, name] of [[5, 0, '아침'], [205, 1, '점심'], [405, 2, '저녁']]) {
    await p.evaluate(v => window.__t.setDay(v), t0);
    let r;
    for (let i = 0; i < 60; i++) { await p.waitForTimeout(1000); r = await p.evaluate(() => Object.fromEntries(['Yeon','Dan','Mu','Yun'].map(k => [k, window.__t.pos(k)]))); if (Object.values(r).every(q => !q.walk) && i > 3) break; }
    for (const k in plan) { const [x, z] = plan[k][si], q = r[k], d = Math.hypot(q.x - x, q.z - z);
      must(d < 1.7 && !q.walk, `${name} ${k} stands ${d.toFixed(2)}m from planned spot`); }
  }
  must(errs.length === 0, 'no page errors');
  await b.close();
})();
