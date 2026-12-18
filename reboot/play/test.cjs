const fs=require('node:fs'),assert=require('node:assert/strict')
const source=fs.readFileSync('index.html','utf8').split('<script type=module>')[1].split('</script>')[0]
new Function(source.replace(/^import .*$/gm,''))
const story=fs.readFileSync('story.js','utf8').trim()
assert(source.includes(story))
let options,level=0,night=false,hidden=false,grace=0
function panel(t,m,o){options=o}
function pick(i){options[i][1]()}
function build(){}
function close(){}
function sound(){}
eval(story+`
act('주방 물길');assert.equal(level,0)
act('단');assert(!notes.has('단'))
act('찻상');assert.equal(tea,0)
act('연');act('무');act('단');assert(!notes.has('단'))
act('찻상');assert.equal(tea,2);act('찻상');assert.equal(tea,1)
act('찻상');act('단');assert.equal(tea,3);act('단');act('무');act('찻상');assert.equal(tea,3)
act('연')
assert(unlocked)
act('칠 호실');assert(!night)
for(const k of ['봉인지','두 찻잔','봉인병','칠 호실'])act(k)
pick(0);assert(!night&&oil===2)
act('연');assert(notes.has('연과 단'));act('단');assert(notes.has('봉인지'));act('칠 호실');pick(1);pick(1);assert(night)
act('병풍');assert.equal(hidden,'병풍');act('병풍');assert(!hidden)
act('물독');act('주방 물길');assert.equal(level,1)
act('수레길');assert.equal(level,1)
act('깨진 병');act('매표소');act('수레길');assert.equal(level,2)
act('거래 장부');act('골목패');pick(0);assert.equal(level,3)
act('기둥의 흠집');act('종루');assert.equal(level,3)
act('조수종');act('종루');assert.equal(level,4)
act('소리');pick(1);pick(0);pick(0);assert(!notes.has('손장단'))
act('소리');pick(0);pick(0);pick(1);act('수문');assert.equal(level,5)
act('서쪽 손잡이');assert(!notes.has('서쪽 손잡이'))
act('소리');act('서쪽 손잡이');act('귀환선');pick(0);assert(ending)
console.log('PASS: six locations, rejection paths, retry, reunion and ending')
`)
// Traverse actual collision rectangles on a 25 cm grid with rendering stubbed out.
const P={set(x,y,z){Object.assign(this,{x,y,z})}},dist=(x,z)=>Math.hypot(P.x-x,P.z-z)
class Dummy{constructor(){this.position={set(){}};this.rotation={}} add(){}}
const T=new Proxy({},{get:()=>Dummy}),scene=new Dummy()
let world,targets,solid,guard,gate,water,moon,alarm,chase,dir,near,yaw,pitch,sky,amb,unlocked
function mesh(){return new Dummy()}
function finishRoom(){} function light(){} function sign(){} function lamp(){}
function npc(id,key,x,z){targets.push({id,x,z,group:true})}
function code(a,b){return source.slice(source.indexOf('function '+a+'('),source.indexOf(b,source.indexOf('function '+a+'(')))}
eval("const wood='',dark='',gold='',paper='',red='',lit='',round={},places=[];"+code('wall','function lamp')+code('prop','let guard')+code('dressInn','function build')+code('build','// Independent movable')+code('blocked','// Independent movable')+
`for(level=0;level<6;level++){
 for(unlocked of [false,true]){
 world=null;build()
 let queue=[[0,7]],seen=new Set(),reachable=new Set()
 for(let [x,z] of queue){
 if(seen.has(x+','+z)||blocked(x,z)||targets.some(t=>t.group&&Math.hypot(x-t.x,z-t.z)<.54))continue
 seen.add(x+','+z);P.set(x,1,z)
 for(let t of targets)if(dist(t.x,t.z)<2.55&&visible(t.x,t.z,t.group?.1:.72))reachable.add(t)
 queue.push([x+.25,z],[x-.25,z],[x,z+.25],[x,z-.25])
 }
 for(let t of targets)if(level||unlocked||!['두 찻잔','봉인병','봉인지'].includes(t.id))assert(reachable.has(t),t.id)
 if(!level&&!unlocked)assert(![...reachable].some(t=>['두 찻잔','봉인병','봉인지'].includes(t.id)))
 }
}
console.log('PASS: walkable approach and locked room isolation')`)

grace=0
eval(code('blocked','// Independent movable')+`
solid=[[0,0,1,.12]]
let g={x:0,z:-2,heading:0,group:new Dummy()}
P.set(0,0,2);alarm=chase=0;dir=1;hidden=false
patrol(g,.02,true,false,true);assert.equal(chase,0)
const path=route(g,0,2);assert(path&&Math.abs(path.x)>1.18)
P.set(6,0,6)
for(let i=0;i<220;i++){patrol(g,.02,false,false,false);assert(!blocked(g.x,g.z,.18))}
assert(g.z>2)
P.set(g.x,0,g.z+1.5);patrol(g,.02,true,false,true);assert(chase>0)
hidden='병풍';patrol(g,.02,false,false,false);assert(!chase&&!g.last)
hidden=false;solid=[];P.set(0,0,0);g.x=0;g.z=-2;g.heading=0
patrol(g,.02,false,false,false);assert(chase)
solid=[[0,-1,1,.12]];P.set(.2,0,1);patrol(g,.02,false,false,false)
assert.equal(g.last.z,0)
console.log('PASS: occlusion, corner routing, hiding and last known position')
`)
eval(code('blocked','// Independent movable')+code('teaArc','const handoff')+`
solid=[[5,4.9,.48,.31,.75]]
P.set(5,1.55,6.5)
assert(visible(5,4,.1)&&blocked(5,4.9))
solid[0][4]=1.91;assert(!visible(5,4,.1))
let a={x:5.07,y:1.25,z:5.92},b={x:5,y:.8,z:4.9}
assert.deepStrictEqual(teaArc(a,b,0),[a.x,a.y,a.z])
assert.deepStrictEqual(teaArc(a,b,1),[5,.8,4.9])
for(let i=0;i<=60;i++)assert(teaArc(a,b,i/60)[1]>=.8)
console.log('PASS: counter sightlines and handoff landing')
`)
eval(code('blocked','// Independent movable')+`
solid=[[0,0,1,.12,.75]]
let g={x:0,z:-.4,heading:0,group:new Dummy()}
hidden=false;grace=0;dir=1;alarm=chase=0
P.set(0,1.55,.4)
assert(!patrol(g,.02,true,false,false));assert(chase>0)
let caught=false
for(let i=0;i<200;i++){
 if(patrol(g,.02,true,false,false)){caught=true;break}
 assert(!blocked(g.x,g.z,.18))
}
assert(caught)
console.log('PASS: guard sees over low furniture but must go around to catch')
`)
// One continuous run with real map geometry, static actors and no rendering.
level=0;night=false;world=null
scene.remove=()=>{}
Dummy.prototype.traverse=()=>{}
eval(story+"\nconst wood='',dark='',gold='',paper='',red='',lit='',round={};"+code('wall','function lamp')+code('prop','let guard')+code('dressInn','// Independent movable')+`
build()
function visit(id){
 const target=targets.find(t=>t.id===id)
 assert(target,id)
 const queue=[[P.x,P.z]],seen=new Set()
 for(const [x,z] of queue){
  const key=x+','+z
  if(seen.has(key)||blocked(x,z)||targets.some(t=>t.group&&Math.hypot(x-t.x,z-t.z)<.54))continue
  seen.add(key);P.set(x,1.55,z)
  if(dist(target.x,target.z)<2.55&&visible(target.x,target.z,target.group?.1:.72)){
   assert(objective());act(id);return
  }
  queue.push([x+.25,z],[x-.25,z],[x,z+.25],[x,z-.25])
 }
 assert.fail('No path to '+id)
}
assert.match(objective(),/접수대/)
for(const id of ['연','무','찻상','단','연','두 찻잔','봉인병','봉인지','칠 호실'])visit(id)
pick(1);pick(1);assert.match(objective(),/물독/)
for(const id of ['물독','주방 물길','깨진 병','매표소','수레길','거래 장부','골목패'])visit(id)
pick(0)
for(const id of ['기둥의 흠집','조수종','종루','소리'])visit(id)
pick(0);pick(0);pick(1);visit('수문')
visit('귀환선');assert(!ending);visit('소리');assert.match(objective(),/서쪽/)
visit('서쪽 손잡이');assert.match(objective(),/귀환선/)
visit('귀환선');pick(1);assert(!ending)
visit('귀환선');pick(0);assert(ending)
console.log('PASS: connected six-map route, notebook and optional boarding')
`)
