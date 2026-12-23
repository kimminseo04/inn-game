// 실제 그래픽카드 FPS 측정 페이지 만들기: node evidence/make-fps-page.cjs → evidence/fps.html
// 같은 출처의 서버(evidence/fps-server.ps1)로 띄워 Edge/Chrome에서 열면 7개 장면과 여관 낮 재측정 2번을 차례로 재고 /fps 로 결과를 보낸다.
const fs = require('fs'), path = require('path');
const src = path.join(__dirname, '..', 'index.html');
let html = fs.readFileSync(src, 'utf8');
const head = `<base href="../"><script>
(()=>{const R=[[0,false],[0,true],[1,true],[2,true],[3,false],[4,true],[5,true],[0,false],[0,false]],q=new URLSearchParams(location.search),i=+(q.get('r')||0);
if(i<R.length)localStorage.setItem('inn042-save-v1',JSON.stringify({level:R[i][0],night:R[i][1],notes:[['연과 단','x']],tea:3,oil:3,unlocked:true}));
window.__fps={i,R}})()</script>`;
html = html.replace('<meta charset="utf-8">', '<meta charset="utf-8">' + head);
if (!html.includes('window.__fps')) throw Error('no meta');
const hook = 'window.__info=()=>({calls:r.info.render.calls,tri:r.info.render.triangles,px:r.getPixelRatio(),w:innerWidth,h:innerHeight,gpu:(()=>{const g=r.getContext(),e=g.getExtension("WEBGL_debug_renderer_info");return e?g.getParameter(e.UNMASKED_RENDERER_WEBGL):"?"})()});';
html = html.replace(/^let dayClock=0$/m, 'let dayClock=0;' + hook);
if (!html.includes('window.__info')) throw Error('no dayClock line');
html = html.replace(/<\/html>\s*$/, `<script>
(async()=>{const {i,R}=window.__fps,w=t=>new Promise(f=>setTimeout(f,t));
if(i>=R.length){document.title='FPS DONE';await fetch('fps',{method:'POST',body:JSON.stringify({done:true})});return}
for(let k=0;k<40&&!document.querySelector('section button');k++)await w(250);
await w(4000);for(let k=0;k<3;k++){const b=document.querySelector('section:not([hidden]) button');if(b)b.click();await w(800)}
await w(3000);const px0=window.__info().px,ts=[];await new Promise(f=>{let t0=performance.now(),l=t0;const s=t=>{ts.push(t-l);l=t;t-t0<8000?requestAnimationFrame(s):f()};requestAnimationFrame(s)});
ts.sort((a,b)=>a-b);const fps=ts.length/8,p95=ts[Math.floor(ts.length*.95)],slow=ts.filter(t=>t>20).length,max=ts[ts.length-1];
await fetch('fps',{method:'POST',body:JSON.stringify({scene:R[i],fps:+fps.toFixed(1),slow95ms:+p95.toFixed(1),over20ms:slow,maxms:+max.toFixed(1),px0,...window.__info()})});
location.search='?r='+(i+1)})()</script></html>`);
fs.writeFileSync(path.join(__dirname, 'fps.html'), html);
console.log('evidence/fps.html');
