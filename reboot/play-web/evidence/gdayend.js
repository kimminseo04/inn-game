// 낮 추격이 끝날 때(15초 만료, 은신) 경고·추격 경로가 남지 않는지 브라우저로 확인 (GPT PR #38)
const { chromium } = require('playwright');
const must = (ok, what) => { console.log(ok ? 'PASS' : 'FAIL', what); if (!ok) process.exitCode = 1; };
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: { width: 320, height: 180 } });
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  const st = () => p.evaluate(() => window.__t.st()), g = () => p.evaluate(() => window.__t.g());
  const pick = async i => { const bs = await p.$$('section button'); await bs[i].click(); await p.waitForTimeout(400); };
  const wrong = async () => {
    await p.evaluate(() => localStorage.setItem('inn042-save-v1', JSON.stringify({ level: 0, night: false, notes: [['연','a'],['무','b'],['단','c']], tea: 3, oil: 3, unlocked: true })));
    await p.reload(); await p.waitForTimeout(3000); await pick(0); await p.waitForTimeout(500); if ((await st()).ui) await pick(0); await p.waitForTimeout(1500);
    await p.evaluate(() => { for (const k of ['봉인지','두 찻잔','봉인병']) { window.__t.act(k); document.querySelector('section button').click(); } window.__t.act('칠 호실'); });
    await p.waitForTimeout(300); await pick(0); await pick(0); await p.waitForTimeout(500);
  };
  await p.goto('http://localhost:8768/index.html'); await p.waitForTimeout(2000);
  // A. 노출 15초(게임 시간)가 끝날 때까지 윤에게서 멀리 피한다 (2초마다 윤 반대편으로 옮김)
  await wrong();
  let s = await st(), q = await g(); console.log('A start', s.exposed, JSON.stringify(q));
  must(s.exposed > 10 && q.alarm === 1, 'A: wrong answer starts daytime chase');
  let caught = false;
  for (let i = 0; i < 40; i++) { if ((await st()).exposed === 0) break; q = await g(); await p.evaluate(([x, z]) => { const fx = x > 0 ? -6.5 : 6.5, fz = z > 0 ? -7.5 : 7.5; for (const [a, b] of [[fx, fz], [fx, 0], [0, fz], [fx, -fz]]) if (!window.__t.blocked(a, b)) { window.__t.go(a, b, 0); return; } }, [q.x, q.z]);
    await p.waitForTimeout(2000); s = await st(); if (s.ui && s.h1 === '현관') { caught = true; break; } }
  s = await st(); q = await g(); console.log('A after expiry', s.exposed, JSON.stringify(q));
  must(!caught, 'A: escaped for the whole 15s');
  must(s.exposed === 0 && q.alarm === 0 && q.chase === 0 && !q.last, 'A: alarm, chase and last-seen cleared after expiry');
  const x0 = q.x, z0 = q.z; await p.waitForTimeout(12000); q = await g();
  console.log('A 12s later', JSON.stringify(q));
  must(!q.last && q.alarm === 0, 'A: Yun stays calm afterwards');
  must(Math.hypot(q.x - x0, q.z - z0) > .3 || !q.walk, 'A: Yun is not stuck walking in place');
  // B. 오답 직후 병풍에 숨는다
  await wrong();
  q = await g(); must(q.alarm === 1, 'B: chase started');
  const t = await p.evaluate(() => window.__t.targets().find(t => t.id === '병풍'));
  let ok = false;
  for (const r of [1.1, 1.5]) { for (let i = 0; i < 24 && !ok; i++) { const a = i * Math.PI / 12, x = t.x + r * Math.sin(a), z = t.z + r * Math.cos(a);
    if (await p.evaluate(([x, z]) => window.__t.blocked(x, z), [x, z])) continue;
    await p.evaluate(([x, z]) => window.__t.go(x, z, Math.atan2(x - (-3), z - (-2))), [x, z]); await p.waitForTimeout(350);
    ok = (await p.evaluate(() => window.__t.near())) === '병풍'; } if (ok) break; }
  await p.keyboard.press('e'); await p.waitForTimeout(500); if ((await st()).ui) await pick(0);
  await p.waitForTimeout(1500); s = await st(); q = await g(); console.log('B hidden', s.hidden, s.exposed, JSON.stringify(q));
  must(s.hidden === '병풍' && s.exposed === 0 && q.alarm === 0 && q.chase === 0 && !q.last, 'B: hiding ends the chase and clears its state');
  await p.waitForTimeout(8000); s = await st(); must(!(s.ui && s.h1 === '현관') && s.oil === 2, 'B: not caught while hidden');
  must(errs.length === 0, 'no page errors');
  await b.close();
})();
