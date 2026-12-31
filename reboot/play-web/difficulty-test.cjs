// Pure rules regression, no browser assets needed.
const assert=require('node:assert/strict'),fs=require('node:fs');
const h=fs.readFileSync(__dirname+'/index.html','utf8');
const src=h.slice(h.indexOf('const DIFFICULTY='),h.indexOf('const EFFECT_OPTIONS='));
const {DIFFICULTY,MODES,savedMode,oilOnDowngrade}=new Function(src+';return {DIFFICULTY,MODES,savedMode,oilOnDowngrade}')();
const expected={easy:[5,8,.75,2.7,1.8],normal:[3,15,1,3.4,2.6],hard:[2,20,1.2,3.75,3.3]};
for(const k of MODES){const d=DIFFICULTY[k];assert.deepEqual([d.oil,d.exposure,d.sense,d.chase,d.forget],expected[k]);assert(d.chase<4,'sprint can outrun guard');}
assert.equal(savedMode({}),'normal');assert.equal(savedMode({difficulty:'unknown'}),null);
for(const [a,b] of [['hard','normal'],['hard','easy'],['normal','easy']]){
 for(let oil=1;oil<=DIFFICULTY[a].oil;oil++){
  const next=oilOnDowngrade(a,b,oil);
  assert.equal(DIFFICULTY[a].oil-oil,DIFFICULTY[b].oil-next,'spent lamps remain spent');
 }
}
console.log('PASS difficulty profiles, guard speed bounds, save migration and downgrade lamp accounting');
