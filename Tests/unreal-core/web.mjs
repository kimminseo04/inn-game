// 웹 완성판(reboot/play-web/index.html)을 화면 없이 그대로 돌린다. 게임 코드는 고치지 않고,
// 그리기·소리·모델 읽기만 빈 껍데기로 바꾸고 상태를 읽는 고리를 끝에 붙인다.
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..')
const web = path.join(root, 'reboot/play-web')
export const THREE = await import(path.join(web, 'vendor/three/build/three.module.js'))
// INN_WEB: 아직 합치지 않은 웹판(PR)의 index.html과 비교할 때
const html = fs.readFileSync(process.env.INN_WEB || path.join(web, 'index.html'), 'utf8')
let code = html.match(/<script type=module>([\s\S]*)$/)[1].replace(/<\/script>[\s\S]*$/, '').replace(/^import .*$/gm, '')
const swap = (a, b) => { if (!code.includes(a)) throw Error('웹판에서 못 찾음: ' + a); code = code.replace(a, () => b) }
swap('\n consolidate()\n}', '\n __world(world)\n consolidate()\n}')
swap('function body(t){', 'function body(t){return t.rad=__radius(t.key);')
code += `
;return{frame,key:e=>onkeydown(e),up:e=>onkeyup(e),blur:()=>onblur(),down:e=>onpointerdown(e),lift:()=>onpointerup(),move:e=>onpointermove(e),
 press:i=>$('section div').children[i].onclick(),
 look:(y)=>{yaw=y;pitch=-.12},go:(x,z,y)=>{P.x=x;P.z=z;yaw=y;pitch=-.12},day:v=>{dayClock=v},
 blocked:(x,z)=>blocked(x,z),route:(x,z)=>route({x:P.x,z:P.z},x,z),
 state:()=>({clock,panel:!ui.hidden,title:$('h1').textContent,text:$('p').textContent,btn:$('section div').children.map(b=>b.textContent),
  aside:$('aside').textContent,focus:$('#focus').textContent,P:[P.x,P.y,P.z,yaw,pitch],level,night,hidden:hidden||'',alarm,oil,tea,unlocked,ending,exposed,chase,day:dayClock,
  notes:[...notes],near:near?targets.indexOf(near):-1,
  t:targets.map(t=>[t.x,t.z,t.group?t.group.rotation.y:0,t.walk?1:0,t.label?.visible?1:0]),
  anim:Object.fromEntries(Object.entries(mix).filter(([k])=>targets.some(t=>t.key===k)).map(([k,m])=>[k,m.time])),
  water:water?water.position.y:null,gate:gate?gate.position.y:null,glow:night&&!level&&guard?guard.group.children.find(o=>o.isPointLight).intensity:null,
  cup:[cup.visible,cup.parent===carry,cup.visible?cup.position.toArray():0,cup.rotation.x,carry.position.toArray(),steam.map(p=>[...p.position.toArray(),p.material.opacity,p.scale.x])]}),
 clue:()=>{const e=$('#clueGlow');return e.hidden?[-1,-1]:[parseFloat(e.style.left)/100,parseFloat(e.style.top)/100]},roll:()=>cam.rotation.z,lean:()=>Object.fromEntries(targets.filter(t=>actors[t.key]).map(t=>[t.key,[actors[t.key].rotation.x,actors[t.key].rotation.z]])),
 busy:()=>serveTime>0,ids:()=>targets.map(t=>t.id),npc:k=>targets.find(t=>t.key===k)}`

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
