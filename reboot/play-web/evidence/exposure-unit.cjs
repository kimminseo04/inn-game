// Unit regression for the daytime exposure state. No browser or model assets needed.
// Run: node reboot/play-web/evidence/exposure-unit.cjs
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const html = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
const start = html.indexOf('function syncExpose()');   // syncExpose·endExpose(07007e6)도 함께 가져온다
const end = html.indexOf('const slot=', start);
assert(start >= 0 && end > start, 'exposure function must exist');
const exposure = html.slice(start, end);
const run = new Function('hidden', 'exposed', 'night', 'level', 'guard', 'oil', 'seenOil', 'duration', `
 let P={x:1,z:2},alarm=1,chase=1,over=false,overShown=false;const save=()=>{};const rules=()=>({exposure:duration});
 ${exposure}
 exposure(.05);
 return {exposed,alarm,chase,guard,seenOil};
`);
const guard = () => ({last:{x:1,z:2},next:{x:1,z:2},cool:.2,walk:true});
const state = (hidden, exposed, night=false, level=0, g=guard(), oil=2, seenOil=2) => run(hidden,exposed,night,level,g,oil,seenOil,15);
for (const [name, s] of [['day timeout',state(false,.01)],['day hiding',state(true,10)]]) {
 assert.equal(s.exposed,0,name);
 assert.equal(s.alarm,0,name);
 assert.equal(s.chase,0,name);
 assert.equal(s.guard.last,null,name);
 assert.equal(s.guard.next,null,name);
 assert.equal(s.guard.cool,0,name);
 assert.equal(s.guard.walk,false,name);
 console.log('PASS',name);
}
let s=state(false,10);
assert(s.exposed>0 && s.alarm===1 && s.chase>=.5);
console.log('PASS daytime pursuit continues before expiry');
s=state(false,0,false,0,guard(),1,2);
assert(s.exposed>14.9 && s.seenOil===1);
console.log('PASS wrong answer starts pursuit');
for(const [name,s] of [['night timeout',state(false,.01,true)],['night hiding',state(true,10,true)]]) {
 assert.equal(s.exposed,0,name);
 // Night patrol still owns its ordinary chase/visibility state.
 assert.equal(s.alarm,1,name);
 assert.equal(s.chase,1,name);
 console.log('PASS',name);
}

for (const duration of [8,15,20]) { const s=run(false,0,false,0,guard(),1,2,duration); assert(Math.abs(s.exposed-(duration-.05))<1e-6); console.log('PASS exposure',duration); }
