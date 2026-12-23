const { chromium } = require('playwright');
const must = (ok, what) => { console.log(ok ? 'PASS' : 'FAIL', what); if (!ok) process.exitCode = 1; };
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: { width: 320, height: 180 } });
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  const st = () => p.evaluate(() => window.__t.st());
  const save = () => p.evaluate(() => localStorage.getItem('inn042-save-v1'));
  await p.goto('http://localhost:8768/index.html'); await p.waitForTimeout(2000);
  await p.evaluate(() => localStorage.setItem('inn042-save-v1', JSON.stringify({ level: 2, night: true, notes: [['연과 단','x']], tea: 3, oil: 1, unlocked: true })));
  await p.reload(); await p.waitForTimeout(3500);
  await p.click('section button'); await p.waitForTimeout(800); let s = await st(); if (s.ui) { await p.click('section button'); await p.waitForTimeout(800); }
  s = await st(); console.log('restored', s.level, 'oil', s.oil);
  const t = await p.evaluate(() => window.__t.targets().find(t => t.id === '골목패'));
  // real E press beside the sign
  let ok = false;
  for (const r of [1, 1.4, 1.8]) { for (let i = 0; i < 24 && !ok; i++) { const a = i * Math.PI / 12, x = t.x + r * Math.sin(a), z = t.z + r * Math.cos(a);
    const free = await p.evaluate(([x, z]) => !window.__t.blocked(x, z), [x, z]); if (!free) continue;
    await p.evaluate(([x, z, tx, tz]) => window.__t.go(x, z, Math.atan2(x - tx, z - tz)), [x, z, t.x, t.z]); await p.waitForTimeout(350);
    ok = (await p.evaluate(() => window.__t.near())) === '골목패'; } if (ok) break; }
  console.log('near sign', ok); must(ok, 'stood where E reaches 골목패');
  await p.keyboard.press('e'); await p.waitForTimeout(500); s = await st(); console.log('quiz', s.h1, s.btn);
  await p.click('section button >> nth=1'); await p.waitForTimeout(500); s = await st();
  const sv = await save(); must(s.oil === 0 && s.over === true && sv === null, 'wrong answer at last lamp: oil 0, over, save deleted');
  console.log('wrong at last lamp: oil', s.oil, 'over', s.over, 'save after', await save(), 'panel', s.h1, s.btn);
  await p.screenshot({ path: '/home/user/test/wrong.png' });
  await p.click('section button'); await p.waitForTimeout(800); s = await st(); console.log('next panel', s.h1, s.btn); must(s.h1 === '마지막 등불' && s.btn.join() === '처음부터', 'last-lamp panel with only 처음부터');
  await p.screenshot({ path: '/home/user/test/lastlamp.png' });
  await p.click('section button'); await p.waitForTimeout(4000); s = await st();
  console.log('after 처음부터', s.h1, s.btn, 'level', s.level, 'oil', s.oil, 'night', s.night, 'notes', s.notes.length, 'save', await save());
  must(s.btn.join() === '눈을 뜬다' && s.level === 0 && s.oil === 3 && !s.night && s.notes.length === 0 && (await save()) === null, 'fresh first screen after 처음부터');
  await p.screenshot({ path: '/home/user/test/restart.png' });
  await p.reload(); await p.waitForTimeout(3500); s = await st(); console.log('reload start buttons', s.btn); must(s.btn.join() === '눈을 뜬다', 'no 이어하기 after reload');
  must(errs.length === 0, 'no page errors');
  console.log('errors', errs.length, errs.slice(0, 2).join(' | '));
  await b.close();
})();
