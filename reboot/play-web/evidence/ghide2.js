const { chromium } = require('playwright');
const must = (ok, what) => { console.log(ok ? 'PASS' : 'FAIL', what); if (!ok) process.exitCode = 1; };
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: { width: 320, height: 180 } });
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  const st = () => p.evaluate(() => window.__t.st());
  await p.goto('http://localhost:8768/index.html'); await p.waitForTimeout(2000);
  await p.evaluate(() => localStorage.setItem('inn042-save-v1', JSON.stringify({ level: 0, night: true, notes: [['연과 단','x']], tea: 3, oil: 2, unlocked: true })));
  await p.reload(); await p.waitForTimeout(3500);
  let s = await st(); console.log('start', s.h1, s.btn);
  await p.click('section button'); await p.waitForTimeout(800);
  s = await st(); console.log('after 1', s.h1, s.ui, s.btn);
  if (s.ui) { await p.click('section button'); await p.waitForTimeout(800); }
  const info = await p.evaluate(() => { const t = window.__t.targets().find(t => t.id === '병풍'); const out=[]; for (const r of [0.9,1.2,1.6,2]) for (let i = 0; i < 24; i++) { const a = i * Math.PI / 12, x = t.x + r * Math.sin(a), z = t.z + r * Math.cos(a); if (window.__t.blocked(x, z)) continue; out.push([x,z,window.__t.vis(t.x,t.z,false)]); } return {t,out}; });
  console.log('screen', info.t, 'free spots', info.out.length, 'visible', info.out.filter(o=>o[2]).length);
  let ok = null;
  for (const [x, z, v] of info.out) { if (!v) continue;
    await p.evaluate(([x, z, tx, tz]) => window.__t.go(x, z, Math.atan2(x - tx, z - tz)), [x, z, info.t.x, info.t.z]);
    await p.waitForTimeout(400);
    const n = await p.evaluate(() => window.__t.near()); if (n === '병풍') { ok = [x, z]; break; } }
  must(!!ok, 'stood where E reaches 병풍');
  console.log('stand', ok, 'yun', await p.evaluate(() => window.__t.pos('Yun')));
  await p.keyboard.press('e'); await p.waitForTimeout(500);
  s = await st(); console.log('after E hidden', s.hidden, 'ui', s.ui, s.h1); must(s.hidden === '병풍', 'E hides behind 병풍');
  if (s.ui) { await p.click('section button'); await p.waitForTimeout(300); }
  let caught = false;
  for (let i = 0; i < 20; i++) { await p.waitForTimeout(1000); s = await st(); if (s.ui && s.h1 === '현관') { caught = true; break; } }
  const y = await p.evaluate(() => window.__t.pos('Yun'));
  console.log('20s hidden: caught', caught, 'oil', s.oil, 'hidden', s.hidden, 'yun', y);
  must(!caught && s.oil === 2 && s.hidden === '병풍', 'not caught and oil kept while hidden 20s');
  await p.screenshot({ path: '/home/user/test/hide.png' });
  // come out and stand in front of Yun -> should be caught
  await p.keyboard.press('e'); await p.waitForTimeout(500); s = await st(); if (s.ui) { await p.click('section button'); await p.waitForTimeout(300); }
  s = await st(); console.log('came out hidden', s.hidden); must(s.hidden === false, 'E again leaves hiding');
  const yy = await p.evaluate(() => window.__t.pos('Yun'));
  await p.evaluate(([x, z]) => window.__t.go(x + 1.5, z, Math.atan2(1.5, 0)), [yy.x, yy.z]);
  caught = false;
  for (let i = 0; i < 15; i++) { await p.keyboard.down('w'); await p.waitForTimeout(700); await p.keyboard.up('w'); await p.keyboard.down('s'); await p.waitForTimeout(700); await p.keyboard.up('s'); s = await st(); if (s.ui && s.h1 === '현관') { caught = true; break; } }
  console.log('moving near Yun: caught', caught, 'oil', s.oil, 'h1', s.h1, 'saved oil', await p.evaluate(() => JSON.parse(localStorage.getItem('inn042-save-v1')||'null')?.oil));
  must(caught && s.oil === 1, 'caught after leaving, oil 2->1');
  await p.screenshot({ path: '/home/user/test/caught.png' });
  must(errs.length === 0, 'no page errors');
  console.log('errors', errs.length, errs.slice(0, 2).join(' | '));
  await b.close();
})();
