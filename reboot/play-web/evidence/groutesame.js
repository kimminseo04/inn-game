// 쓰는 법: 테스트 사본에 HEAD 이전 route를 routeOld로 넣고 window.__cmp를 단다 (evidence/RESULTS.md 참고)
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: { width: 320, height: 180 } });
  const errs=[];p.on('pageerror',e=>errs.push(e.message));
  for (const lv of [0,1,2,3,4,5]) {
    await p.goto('http://localhost:8768/index.html'); await p.waitForTimeout(800);
    await p.evaluate(l => localStorage.setItem('inn042-save-v1', JSON.stringify({ level: l, night: l>0, notes: [['연과 단','x']], tea: 3, oil: 3, unlocked: true })), lv);
    await p.reload(); await p.waitForTimeout(3000);
    console.log('level',lv,JSON.stringify(await p.evaluate(()=>window.__cmp(150))));
  }
  console.log('errors',errs.length,errs.slice(0,2)); await b.close();
})();
