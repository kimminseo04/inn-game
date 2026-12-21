const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: { width: 320, height: 180 } });
  await p.goto('http://localhost:8768/index.html'); await p.waitForTimeout(2000);
  await p.evaluate(() => localStorage.setItem('inn042-save-v1', JSON.stringify({ level: 0, night: false, notes: [['연과 단','x']], tea: 3, oil: 3, unlocked: true })));
  await p.reload(); await p.waitForTimeout(3500); await p.click('section button'); await p.waitForTimeout(600); if ((await p.evaluate(()=>window.__t.st().ui))) await p.click('section button');
  await p.evaluate(() => window.__t.go(6, 6, 0));
  const res = {};
  for (const [slot, t0] of [['점심', 205], ['저녁', 405], ['아침', 5]]) {
    await p.evaluate(v => window.__t.setDay(v), t0);
    for (let i = 0; i < 60; i++) { await p.waitForTimeout(250);
      const r = await p.evaluate(() => { const o = {}; for (const k of ['Mu','Dan','Yeon','Yun']) { const q = window.__t.pos(k); let hit = 0; for (let a = 0; a < 8; a++) if (window.__t.blocked(q.x, q.z)) hit++; o[k] = [hit, +q.x.toFixed(2), +q.z.toFixed(2), q.walk]; } return o; });
      for (const k in r) { if (r[k][0] && r[k][3]) (res[k] ||= []).push(slot + ' ' + r[k].join(',')); } }
  }
  for (const k in res) console.log(k, res[k].length, res[k].slice(0, 6).join(' | '));
  console.log('done');
  await b.close();
})();
