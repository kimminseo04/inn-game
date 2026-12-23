// 들켰을 때 추격 시험(실제 오답 경로: 낮 칠 호실 퀴즈): index.html에 시험용 window.__t(act, st)를 넣은 사본으로 돌린다. 본 게임에는 없음.
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: { width: 320, height: 180 } });
  p.on('pageerror', e => console.log('ERR', e.message));
  const st = () => p.evaluate(() => window.__t.st());
  const pick = async i => { const bs = await p.$$('section button'); await bs[i].click(); await p.waitForTimeout(400); };
  await p.goto('http://localhost:8768/index.html'); await p.waitForTimeout(2000);
  // 낮 여관, 칠 호실 단서를 다 모은 상태, 등불 2
  await p.evaluate(() => localStorage.setItem('inn042-save-v1', JSON.stringify({ level: 0, night: false, notes: [['연','a'],['무','b'],['단','c']], tea: 3, oil: 2, unlocked: true })));
  await p.reload(); await p.waitForTimeout(3000); await pick(0); await pick(0); await p.waitForTimeout(2000);
  await p.evaluate(() => { for (const k of ['봉인지','두 찻잔','봉인병']) { window.__t.act(k); document.querySelector('section button').click(); } window.__t.act('칠 호실'); });
  await p.waitForTimeout(300); await pick(0);   // 틀린 답
  console.log('after wrong (panel open)', JSON.stringify(await st()));
  await pick(0); await p.waitForTimeout(300);   // '…' 창 닫기
  for (let i = 0; i < 6; i++) { await p.waitForTimeout(4000); const s = await st(); console.log('t+' + (i + 1) * 4, JSON.stringify({ ...s, save: s.save && JSON.parse(s.save).oil })); if (s.ui) break; }
  await pick(0); await p.waitForTimeout(1500);
  console.log('after closing capture', JSON.stringify(await st()));
  await b.close();
})();
