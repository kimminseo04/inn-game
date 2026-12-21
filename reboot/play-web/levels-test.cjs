// 여섯 장소 화면 시험(저장 불러오기로 각 장소 진입): 이 폴더에서 python3 -m http.server 8766 실행 후 node levels-test.cjs
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: { width: 640, height: 360 } });
  const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('console', m => m.type() === 'error' && errs.push(m.text()));
  await p.goto('http://localhost:8766/index.html'); await p.waitForTimeout(3000);
  for (const [lv, n] of [[0,false],[0,true],[1,true],[2,true],[3,false],[3,true],[4,true],[5,true]]) {
    await p.evaluate(a => localStorage.setItem('inn042-save-v1', JSON.stringify({ level: a[0], night: a[1], notes: [], tea: 3, oil: 3, unlocked: true })), [lv, n]);
    await p.reload(); await p.waitForTimeout(3500);
    await p.click('section button'); await p.waitForTimeout(600); await p.click('section button'); await p.waitForTimeout(4000);
    const hud = await p.evaluate(() => document.querySelector('aside').textContent);
    await p.screenshot({ path: `lv${lv}${n ? 'n' : 'd'}.png` });
    console.log(lv, n, hud, errs.splice(0).join(' | ').slice(0, 300));
  }
  await b.close();
})();
