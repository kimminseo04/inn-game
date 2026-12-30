// Renderless runner adapted from the game's UE/web comparison harness.
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'
const web = path.dirname(fileURLToPath(import.meta.url))
export const THREE = await import(pathToFileURL(path.join(web, 'vendor/three/build/three.module.js')).href)
const html = fs.readFileSync(path.join(web, 'index.html'), 'utf8')
let code = html.match(/<script type=module>([\s\S]*)$/)[1].replace(/<\/script>[\s\S]*$/, '').replace(/^import .*$/gm, '')
const swap = (a, b) => { if (!code.includes(a)) throw Error('웹판에서 못 찾음: ' + a); code = code.replace(a, () => b) }
swap('\n consolidate()\n}', '\n __world(world)\n consolidate()\n}')
swap('function body(t){', 'function body(t){return t.rad=__radius(t.key);')
code += `
;return{frame,key:e=>onkeydown(e),up:e=>onkeyup(e),blur:()=>onblur(),down:e=>onpointerdown(e),lift:()=>onpointerup(),move:e=>onpointermove(e),
 press:i=>$('section div').children[i].onclick(),
 look:(y)=>{yaw=y;pitch=-.12},go:(x,z,y)=>{P.x=x;P.z=z;yaw=y;pitch=-.12},day:v=>{dayClock=v},
 blocked:(x,z)=>blocked(x,z),route:(x,z)=>route({x:P.x,z:P.z},x,z),
 act:id=>act(id), mode:()=>difficulty, cfg:()=>rules(), settings:()=>({...effects}), state:()=>({clock,panel:!ui.hidden,title:$('h1').textContent,text:$('p').textContent,btn:$('section div').children.map(b=>b.textContent),
  aside:$('aside').textContent,focus:$('#focus').textContent,P:[P.x,P.y,P.z,yaw,pitch],level,night,hidden:hidden||'',alarm,oil,tea,unlocked,ending,exposed,chase,day:dayClock,
  notes:[...notes],near:near?targets.indexOf(near):-1,
  t:targets.map(t=>[t.x,t.z,t.group?t.group.rotation.y:0,t.walk?1:0,t.label?.visible?1:0]),
  anim:Object.fromEntries(Object.entries(mix).filter(([k])=>targets.some(t=>t.key===k)).map(([k,m])=>[k,m.time])),
  water:water?water.position.y:null,gate:gate?gate.position.y:null,glow:night&&!level&&guard?guard.group.children.find(o=>o.isPointLight).intensity:null,
  cup:[cup.visible,cup.parent===carry,cup.visible?cup.position.toArray():0,cup.rotation.x,carry.position.toArray(),steam.map(p=>[...p.position.toArray(),p.material.opacity,p.scale.x])]}),
 ids:()=>targets.map(t=>t.id),npc:k=>targets.find(t=>t.key===k)}`

const element = () => {
  const e = { hidden: false, textContent: '', style: {}, children: [], replaceChildren() { this.children = [] }, append(b) { this.children.push(b) }, click() { this.onclick() } }
  return e
}
const canvas = () => { const c = { width: 0, height: 0 }; c.getContext = () => new Proxy({}, { get: (t, k) => k === 'fillText' ? (s => { c.label = s }) : k === 'createRadialGradient' ? () => ({ addColorStop() {} }) : k in t ? t[k] : () => {}, set: (t, k, v) => (t[k] = v, true) }); return c }

export class Web {
  constructor(radius, disk = {}) { this.radius = radius; this.disk = disk; this.boot() }
  boot() {
    this.tones = []; this.worlds = []; this.reload = false
    const els = {}, self = this
    const document = {
      body: { prepend() {} },
      querySelector: s => s === 'button' ? els['section div'].children[0] : (els[s] ??= element()),
      createElement: t => t === 'canvas' ? canvas() : element()
    }
    class Renderer { constructor() { this.domElement = {}; this.capabilities = { getMaxAnisotropy: () => 4 }; this.px = 1 } setPixelRatio(v) { this.px = v } getPixelRatio() { return this.px } setSize() {} render() {} }
    const T = { ...THREE, WebGLRenderer: Renderer }
    class GLTFLoader { setDRACOLoader() { return this } load(url, ok) { ok({ scene: new THREE.Group(), animations: [new THREE.AnimationClip('all', 8.0416666, [])] }) } }
    class DRACOLoader { setDecoderPath() { return this } }
    class AudioContext {
      constructor() { this.currentTime = 0; this.state = 'running'; this.destination = {} }
      createOscillator() { const o = { frequency: { value: 0, exponentialRampToValueAtTime(v) { o.end = v } }, connect(n) { o.gain = n; return n }, start() { self.tones.push([o.frequency.value, o.gain.v, o.gain.sec, o.gain.pan?.pan.value ?? 0, o.end ?? o.frequency.value]) }, stop() {} }; return o }
      createGain() { const g = { gain: { set value(v) { g.v = v }, setValueAtTime(v) { g.v = v }, exponentialRampToValueAtTime(_, t) { g.sec = t } }, connect(n) { if (n?.pan) g.pan = n; return n } }; return g }
      createStereoPanner() { return { pan: { value: 0 }, connect(n) { return n } } }
    }
    const math = Object.create(Math); Object.defineProperty(math, 'random', { value: () => .5 })
    const disk = this.disk
    const localStorage = { getItem: k => disk[k] ?? null, setItem: (k, v) => { disk[k] = v }, removeItem: k => { delete disk[k] } }
    const names = ['T', 'GLTFLoader', 'DRACOLoader', 'document', 'Math', 'localStorage', 'AudioContext', 'devicePixelRatio', 'innerWidth', 'innerHeight', 'requestAnimationFrame', 'location', '__world', '__radius', 'fetch']
    this.g = new Function(...names, 'let onresize,onkeydown,onkeyup,onblur,onpointerdown,onpointerup,onpointermove;' + code)(
      T, GLTFLoader, DRACOLoader, document, math, localStorage, AudioContext, 1, 1600, 900, () => {}, { reload: () => { self.reload = true } },
      w => self.worlds.push(dump(w)), k => self.radius[k], () => { throw Error('fetch') })
    this.ms ??= 0; this.fresh = true
  }
  after() { if (this.reload) { const t = this.tones, w = this.worlds; this.boot(); this.tones = [...t, ...this.tones]; this.worlds = [...w, ...this.worlds] } }
  // 웹판이 계산한 dt를 돌려준다. C++에는 같은 값을 넣는다
  frame(step) { const was = this.fresh ? 0 : this.ms; this.fresh = false; this.ms = was + step; const dt = Math.min(.05, (this.ms - was) / 1000); this.g.frame(this.ms); this.after(); return dt }
}
function dump(w) {
  const parts = [], signs = [], lights = [], n = v => v
  for (const o of w.children) {
    if (o.isPointLight) lights.push([...o.position.toArray(), o.color.getHex(), o.intensity])
    if (!o.isMesh) continue
    if (o.geometry.type === 'PlaneGeometry') { signs.push([o.material.map.image.label, ...o.position.toArray(), o.scale.x]); continue }
    const m = o.material, geo = { BoxGeometry: 0, CylinderGeometry: 1, SphereGeometry: 2 }[o.geometry.type]
    parts.push([geo, ...o.position.toArray(), ...o.scale.toArray(), o.rotation.x, o.rotation.y, o.rotation.z, (m.isMeshBasicMaterial ? '!' : '') + '#' + m.color.getHexString()].map(n))
  }
  return { parts, signs, lights }
}

import assert from 'node:assert/strict';
const R={Yeon:.35,Dan:.35,Mu:.35,Yun:.35,Sori:.35,Guest:.35};
const modes=['easy','normal','hard'], labels=['쉬움','보통','어려움'], caps=[5,3,2],times=[8,15,20],key='inn042-save-v1';
const choose=(w,label)=>{const i=w.g.state().btn.indexOf(label);assert(i>=0,'missing '+label+' in '+JSON.stringify(w.g.state().btn));w.g.press(i)};
const close=w=>{assert.equal(w.g.state().btn.length,1);w.g.press(0)};
const act=(w,k)=>{w.g.act(k);close(w)};
const start=i=>{const w=new Web(R,{});choose(w,'눈을 뜬다');choose(w,labels[i]);if(i===2)choose(w,'어려움으로 시작');return w};
const clues=w=>{for(let k of ['연','무','찻상','단','연','두 찻잔','봉인병','봉인지'])act(w,k)};
for(let i=0;i<3;i++){
 const w=start(i);assert.equal(w.g.mode(),modes[i]);assert.equal(w.g.state().oil,caps[i]);assert.equal(JSON.parse(w.disk[key]).difficulty,modes[i]);
 clues(w);w.g.act('칠 호실');assert.equal(w.g.state().btn.includes('수첩 힌트'),i===0);
 if(i===0){choose(w,'수첩 힌트');assert(w.g.state().text.includes('힌트 1'));choose(w,'힌트 한 단계 더');assert(w.g.state().text.includes('힌트 2'))}
 choose(w,'한 명');assert.equal(w.g.state().oil,caps[i]-1);assert.equal(w.g.state().exposed,times[i]);assert.equal(JSON.parse(w.disk[key]).exp,times[i]);close(w);
 const untouched=JSON.stringify(w.g.state().notes);const restored=new Web(R,w.disk);choose(restored,'이어하기');close(restored);assert.equal(restored.g.mode(),modes[i]);assert.equal(restored.g.state().oil,caps[i]-1);assert.equal(JSON.stringify(restored.g.state().notes),untouched);
 restored.g.key({code:'Escape'});choose(restored,'공포 연출 설정');choose(restored,'화면 흔들림 켜짐');assert.equal(restored.g.settings().shake,false);choose(restored,'뒤로');
 if(i>0){choose(restored,'난이도 낮추기');choose(restored,'쉬움');assert.equal(restored.g.mode(),'easy');assert.equal(restored.g.state().oil,4);assert.equal(JSON.stringify(restored.g.state().notes),untouched);assert.equal(restored.g.state().exposed,8)}
 choose(restored,'계속');restored.frame(16);console.log('PASS start/quiz/hint/save/resume/downgrade/options/update',modes[i]);
 const end=start(i);clues(end);end.g.act('칠 호실');choose(end,'두 명');choose(end,'찻잔의 온도와 봉인 시각');close(end);
 for(const k of ['물독','주방 물길','깨진 병','매표소','수레길','거래 장부'])act(end,k);
 end.g.act('골목패');choose(end,'버드나무');close(end);
 for(const k of ['기둥의 흠집','조수종','종루'])act(end,k);
 end.g.act('소리');choose(end,'짧게');choose(end,'짧게');choose(end,'길게');close(end);
 for(const k of ['수문','소리','서쪽 손잡이'])act(end,k);
 end.g.act('귀환선');choose(end,'소리의 손을 잡는다');assert(end.g.state().ending);assert.equal(end.disk[key],undefined);
 console.log('PASS same ending via story interactions (renderless)',modes[i]);
}
const legacy=new Web(R,{[key]:JSON.stringify({level:2,night:true,notes:[['연','메모']],tea:3,oil:2,unlocked:true})});
choose(legacy,'이어하기');close(legacy);assert.equal(legacy.g.mode(),'normal');assert.equal(legacy.g.state().level,2);assert.equal(JSON.parse(legacy.disk[key]).difficulty,'normal');console.log('PASS legacy resume');
