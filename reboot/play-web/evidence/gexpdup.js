// 07007e6 확인: 오답 뒤 새로고침해도 추격이 이어지는지, 모델 로딩 중 이어하기를 해도 인물 모델이 하나만 붙는지
const { chromium } = require('playwright');
const must = (ok, what) => { console.log(ok ? 'PASS' : 'FAIL', what); if (!ok) process.exitCode = 1; };
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: { width: 320, height: 180 } });
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  const st = () => p.evaluate(() => window.__t.st()), g = () => p.evaluate(() => window.__t.g());
  const pick = async i => { const bs = await p.$$('section button'); await bs[i].click(); await p.waitForTimeout(400); };
  await p.goto('http://localhost:8768/index.html'); await p.waitForTimeout(2000);
  await p.evaluate(() => localStorage.setItem('inn042-save-v1', JSON.stringify({ level: 0, night: false, notes: [['연','a'],['무','b'],['단','c']], tea: 3, oil: 3, unlocked: true })));
  await p.reload(); await p.waitForTimeout(3000); await pick(0); await p.waitForTimeout(500); if ((await st()).ui) await pick(0); await p.waitForTimeout(1500);
  await p.evaluate(() => { for (const k of ['봉인지','두 찻잔','봉인병']) { window.__t.act(k); document.querySelector('section button').click(); } window.__t.act('칠 호실'); });
  await p.waitForTimeout(300); await pick(0);   // 틀린 답, '…' 창이 열린 채
  const sv = JSON.parse(await p.evaluate(() => localStorage.getItem('inn042-save-v1')));
  console.log('saved', JSON.stringify({ oil: sv.oil, exp: sv.exp }));
  must(sv.oil === 2 && sv.exp > 14, 'wrong answer saves oil 2 and exposure ~15s before any frame runs');
  await p.reload(); await p.waitForTimeout(3000); await pick(0); await p.waitForTimeout(800); if ((await st()).ui) await pick(0); await p.waitForTimeout(800);
  let s = await st(), q = await g(); console.log('after reload', s.exposed, JSON.stringify(q));
  must(s.exposed > 10 && q.alarm === 1, 'reload does not escape the chase');
  // 모델 로딩을 늦추고 바로 이어하기 → 다시 짓기를 여러 번 겪어도 모델은 하나
  await p.route('**/cast/**', async r => { await new Promise(f => setTimeout(f, 6000)); await r.continue(); });
  await p.evaluate(() => localStorage.setItem('inn042-save-v1', JSON.stringify({ level: 0, night: false, notes: [['연과 단','x']], tea: 3, oil: 3, unlocked: true })));
  await p.reload(); await p.waitForTimeout(300); await pick(0); await p.waitForTimeout(300); if ((await st()).ui) await pick(0);
  await p.waitForTimeout(12000);
  const cnt = await p.evaluate(() => Object.fromEntries(['Yeon','Dan','Mu','Yun'].map(k => { const gr = window.__t.obj(k); let n = 0; gr.children.forEach(c => { let sk = false; c.traverse(o => { if (o.isSkinnedMesh) sk = true; }); if (sk) n++; }); return [k, n]; })));
  console.log('actors per NPC', JSON.stringify(cnt));
  must(Object.values(cnt).every(n => n === 1), 'each NPC has exactly one model after slow load + quick continue');
  must(errs.length === 0, 'no page errors');
  await b.close();
})();
