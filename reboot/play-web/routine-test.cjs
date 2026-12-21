// 실시간 일과 시험: index.html에 시험용 window.__t(dayClock 설정·인물 위치)를 넣은 사본으로 돌린다. 본 게임에는 없음.
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: { width: 320, height: 180 } });
  p.on('pageerror', e => console.log('ERR', e.message));
  await p.goto('http://localhost:8768/index.html'); await p.waitForTimeout(3000);
  // 대조까지 끝난 낮 여관 (연·단·무 모두 일과 가능)
  await p.evaluate(() => localStorage.setItem('inn042-save-v1', JSON.stringify({ level: 0, night: false, notes: [['연과 단', 'x'], ['단', 'y']], tea: 3, oil: 3, unlocked: true })));
  await p.reload(); await p.waitForTimeout(3500);
  await p.click('section button'); await p.waitForTimeout(600); await p.click('section button'); await p.waitForTimeout(1000);
  for (const [v, name] of [[0, '아침'], [210, '점심'], [410, '저녁']]) {
    await p.evaluate(v => window.__t.set(v), v); await p.waitForTimeout(70000);
    console.log(name, JSON.stringify(await p.evaluate(() => window.__t.get())), await p.evaluate(() => document.querySelector('aside').textContent));
    await p.screenshot({ path: `rt_${v}.png` });
  }
  await b.close();
})();
