// 쓰는 법: 테스트 사본의 route/update를 시간 재는 감싸개로 바꾼 뒤 8768에서 띄운다 (evidence/RESULTS.md 참고)
// 여관 낮: route() 호출 횟수와 걸린 시간 (8초)
const { chromium } = require('playwright');
const PORT=process.env.PORT||8768;
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: { width: 320, height: 180 } });
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.goto(`http://localhost:${PORT}/index.html`); await p.waitForTimeout(1500);
  await p.evaluate(() => localStorage.setItem('inn042-save-v1', JSON.stringify({ level: 0, night: false, notes: [['연과 단','x']], tea: 3, oil: 3, unlocked: true })));
  await p.reload(); await p.waitForTimeout(3500);
  for (let k=0;k<3;k++){const bt=await p.$('section:not([hidden]) button'); if(bt) await bt.click(); await p.waitForTimeout(600);}
  await p.waitForTimeout(3000);
  await p.evaluate(()=>{window.__rt=[];window.__ut=[];window.__rd=[]});
  const t0=Date.now(); await p.waitForTimeout(8000);
  const r=await p.evaluate(()=>{const st=q=>{const a=q.slice().sort((x,y)=>x-y),s=a.reduce((x,y)=>x+y,0);return {n:a.length,mean:+(s/a.length).toFixed(2),p95:+(a[Math.floor(a.length*.95)]||0).toFixed(2),max:+(a[a.length-1]||0).toFixed(2)}};return {route:st(window.__rt),update:st(window.__ut),render:st(window.__rd)};const a=window.__rt.slice().sort((x,y)=>x-y),s=a.reduce((x,y)=>x+y,0);return {n:a.length,sum:+s.toFixed(1),mean:+(s/a.length).toFixed(2),p95:+(a[Math.floor(a.length*.95)]||0).toFixed(2),max:+(a[a.length-1]||0).toFixed(2)}});
  console.log(JSON.stringify(r),'errors',errs.length, errs.slice(0,2));
  await b.close();
})();
