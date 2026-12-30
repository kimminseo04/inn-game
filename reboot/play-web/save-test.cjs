// 저장·이어하기 브라우저 시험: 이 폴더에서 python3 -m http.server 8766 실행 후 node save-test.cjs
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: { width: 960, height: 540 } });
  p.on('pageerror', e => console.log('ERR', e.message));
  const U = process.argv[2] || 'http://localhost:8766/index.html';
  await p.goto(U); await p.waitForTimeout(5000);
  console.log('fresh buttons', await p.$$eval('section button', b => b.map(x => x.textContent)));
  await p.click('section button'); await p.getByRole('button',{name:'보통',exact:true}).click(); await p.waitForTimeout(500);
  console.log('after start save', await p.evaluate(() => localStorage.getItem('inn042-save-v1')));
  await p.evaluate(() => localStorage.setItem('inn042-save-v1', JSON.stringify({ level: 2, night: true, notes: [['연', '메모']], tea: 3, oil: 2, unlocked: true })));
  await p.reload(); await p.waitForTimeout(5000);
  console.log('saved panel', await p.evaluate(() => document.querySelector('section p').textContent.split('\n').pop()), await p.$$eval('section button', b => b.map(x => x.textContent)));
  await p.click('section button'); await p.waitForTimeout(1500);
  console.log('panel', await p.evaluate(() => document.querySelector('h1').textContent)); await p.click('section button'); await p.waitForTimeout(3000);
  console.log('hud', await p.evaluate(() => document.querySelector('aside').textContent), '| save', await p.evaluate(() => localStorage.getItem('inn042-save-v1')));
  await p.screenshot({ path: 'save-test.png' });
  await p.keyboard.press('Escape'); await p.waitForTimeout(300);
  const bs = await p.$$('section button'); await bs[1].click(); await p.getByRole('button',{name:'새로 시작',exact:true}).click(); await p.waitForTimeout(5000);
  console.log('after 처음부터 buttons', await p.$$eval('section button', b => b.map(x => x.textContent)));
  await b.close();
})();
