// 해상도 자동 낮추기 단위 시험 (Codex 검토 5026830908): node reboot/play-web/evidence/adapt-unit.cjs
const assert = require('node:assert/strict'), fs = require('node:fs'), path = require('node:path');
const html = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
const a = html.indexOf('let pxT=0'), b = html.indexOf('\n', html.indexOf('function adapt(', a));
assert(a >= 0 && b > a, 'adapt() must exist');
const run = (pattern, seconds, px = 1.25) => new Function('pattern', 'seconds', 'px0', `
 let px=px0;const r={getPixelRatio:()=>px,setPixelRatio:v=>{px=v}};
 ${html.slice(a, b)}
 let t=0,i=0;while(t<seconds){const d=pattern[i++%pattern.length]/1000;adapt(d);t+=d}
 return px;`)(pattern, seconds, px);
const cases = [
 ['60Hz 사이사이 33ms가 끼는 54.5fps', [16.7,16.7,16.7,16.7,16.7,16.7,16.7,16.7,16.7,33.3], 10, 1],
 ['계속 느린 40fps', [25], 10, 1],
 ['부드러운 60fps는 그대로', [16.7], 120, 1.25],
 ['120Hz 화면도 그대로', [8.3], 120, 1.25],
 ['한 번 크게 멈춘 뒤 60fps는 그대로', [16.7, ...Array(600).fill(16.7), 900], 30, 1.25],
 ['이미 1이면 그대로', [25], 10, 1, 1]];
for (const [name, pat, sec, want, px] of cases) { assert.equal(run(pat, sec, px ?? 1.25), want, name); console.log('PASS', name); }
