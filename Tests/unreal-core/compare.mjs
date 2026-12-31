// 웹 완성판과 언리얼 규칙(InnCore)이 같은지 검사: node Tests/unreal-core/compare.mjs [walk|day|random 시작 끝]
// 인자가 없으면 셋을 차례로 다 한다. 나눠서 동시에 돌리면 빠르다.
// 같은 입력을 양쪽에 넣고 매 프레임 창·대사·위치·추격·일과·저장·소리·맵을 비교한다. 하나라도 다르면 1로 끝난다.
import { spawnSync, execFileSync } from 'node:child_process'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { Web } from './web.mjs'
const here = path.dirname(fileURLToPath(import.meta.url)), src = path.join(here, '../../Source/InnGame')
const bin = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'inn-')), 'runner')
execFileSync('g++', ['-std=c++17', '-O2', '-Wall', '-Wextra', '-Wshadow', '-Werror', '-Wno-unused-value', path.join(here, 'runner.cpp'), path.join(src, 'InnCore.cpp'), path.join(src, 'InnCoreMap.cpp'), '-o', bin], { stdio: 'inherit' })
// 몸 폭은 InnCore의 값을 그대로 웹판에 준다
const cpp = fs.readFileSync(path.join(src, 'InnCore.cpp'), 'utf8')
const radius = Object.fromEntries([...cpp.matchAll(/BODY (\w+) ([\d.]+)/g)].map(m => [m[1], +m[2]]))
if (Object.keys(radius).length !== 5) throw Error('몸 폭 5명을 못 읽음')

const modes = ['easy', 'normal', 'hard']
class Play {
  constructor(save) {
    this.w = new Web(radius, save ? { 'inn042-save-v1': JSON.stringify({ ...save, notes: save.notes.map(k => [k, k]) }) } : {})
    this.cmd = [save ? ['V', save.level, +save.night, save.tea, save.oil, +save.unlocked, save.exp, modes.indexOf(save.difficulty ?? 'normal'), save.hint ?? 3, ...save.notes].join('\t') : 'V']; this.want = []; this.s = null; this.walked = 0; this.caught = 0; this.frame()
  }
  begin(mode) { this.press(0); this.press(mode); if (mode === 2) this.press(0) }   // 첫 화면에서 난이도를 골라 시작
  send(c) { this.cmd.push(c) }
  key(k) { this.w.g.key({ code: k, repeat: false }); this.w.after(); this.send('D ' + k) }
  up(k) { this.w.g.up({ code: k }); this.send('U ' + k) }
  press(i) { this.w.g.press(i); this.w.after(); this.send('P ' + i) }
  look(y) { this.w.g.look(y); this.send('Y ' + y) }
  go(x, z, y) { this.w.g.go(x, z, y); this.send(`T ${x} ${z} ${y}`) }
  frame(step = 16.7) {
    const dt = this.w.frame(step), s = this.w.g.state()
    const raw = this.w.disk['inn042-save-v1'], save = raw ? JSON.parse(raw) : null
    // 창이 떠 있거나 차를 건네는 동안 웹판은 화면 글자와 동작을 갱신하지 않으므로 그 프레임에서는 비교하지 않는다
    const ran = s.clock > 0 && s.clock !== this.clock, shown = { ...s }; this.clock = s.clock; delete shown.clock; if (!ran) { delete shown.aside; delete shown.focus; delete shown.anim } else { shown.roll = this.w.g.roll(); shown.clue = this.w.g.clue(); shown.lean = this.w.g.lean() }
    this.want.push({ ...shown, hidden: !!s.hidden, tea: s.tea === 2 ? 1 : s.tea, tones: this.w.tones.splice(0), save })
    this.send('F ' + dt); if (!this.s?.panel && s.panel && s.title === '현관') this.caught++; return this.s = s
  }
  run(n, step) { for (let i = 0; i < n; i++) this.frame(step) }
  closeAll() { for (let i = 0; i < 6 && this.s.panel && this.s.btn.length === 1 && !this.s.ending; i++) { this.press(0); this.frame() } }
  target(id) { const i = this.w.g.ids().indexOf(id); return i < 0 ? null : { x: this.s.t[i][0], z: this.s.t[i][1] } }
  face(t) { this.look(Math.atan2(-(t.x - this.s.P[0]), -(t.z - this.s.P[2]))) }
  // 사람처럼 걸어서 다가간다. 밤 여관에서는 웅크리고 왼쪽 벽을 따라간다
  walkTo(id) {
    for (let tries = 0; tries < 60; tries++) {
      const t = this.target(id); if (!t) return false
      const spots = []
      for (const r of [1.1, 1.5, .8, 1.9]) for (let i = 0; i < 24; i++) { const a = i * Math.PI / 12, x = t.x + r * Math.sin(a), z = t.z + r * Math.cos(a); if (!this.w.g.blocked(x, z)) spots.push({ x, z, d: Math.hypot(x - this.s.P[0], z - this.s.P[2]) }) }
      if (this.s.level === 0 && this.s.night) spots.splice(0, spots.length, ...spots.filter(c => c.x < (this.hard ? -3.7 : -2.9)))
      spots.sort((a, b) => a.d - b.d)
      for (const c of spots.slice(0, 8)) {
        let ok = false, still = 0, held = null
        for (let k = 0; k < 2500; k++) {
          if (this.s.panel) break
          const [x, , z] = this.s.P
          if (Math.hypot(c.x - x, c.z - z) < .3) { ok = true; break }
          const sneak = this.s.level === 0 && this.s.night
          if (k % 5 === 0 || !held) held = this.w.g.route(c.x, c.z)
          let wp = held; if (!wp) break
          if (sneak) { this.key('ControlLeft'); if (x > -4.2 && z > 5) wp = { x: -4.4, z } }   // 웅크리면 3m 안쪽에서만 들키므로 가운데 길을 먼저 벗어난다
          else this.up('ControlLeft')
          this.look(Math.atan2(-(wp.x - x), -(wp.z - z))); this.key('KeyW'); this.frame()
          const m = Math.hypot(this.s.P[0] - x, this.s.P[2] - z); this.walked += m; still = m < .001 ? still + 1 : 0; if (still > 90) break
        }
        this.up('KeyW')
        if (this.s.panel) { this.closeAll(); break }
        if (!ok) continue
        this.face(this.target(id)); this.frame()
        if (this.s.near >= 0 && this.w.g.ids()[this.s.near] === id) return true
      }
    }
    return false
  }
  verify(name) {
    const r = spawnSync(bin, { input: this.cmd.join('\n') + '\n', maxBuffer: 1 << 30, encoding: 'utf8' })
    if (r.status !== 0) throw Error(name + ' runner ' + r.signal + r.stderr)
    const lines = r.stdout.trim().split('\n'), worlds = lines.filter(l => l[0] === 'W').map(l => JSON.parse(l.slice(1))), got = lines.filter(l => l[0] !== 'W')
    same(this.w.worlds.length ? worlds.length : 0, this.w.worlds.length, name + ' 맵을 다시 지은 횟수')
    this.w.worlds.forEach((w, i) => { same(worlds[i].parts, w.parts, `${name} 맵${i}.parts`); same(worlds[i].lights, w.lights.filter(l => l[4] !== 7 || l[3] !== 0xff7129), `${name} 맵${i}.lights`); same(worlds[i].signs, w.signs.filter(s => s[4] === 1).map(s => s.slice(0, 4)), `${name} 맵${i}.signs`) })
    same(got.length, this.want.length, name + ' 프레임 수')
    this.want.forEach((w, i) => { const g = JSON.parse(got[i]); if (w.glow === null) delete g.glow, delete w.glow; if (!w.cup[0]) w.cup[2] = g.cup[2]; if (w.save) w.save = { ...w.save, difficulty: modes.indexOf(w.save.difficulty), hintSeen: ['칠 호실|해표 042에 ', '칠 호실|둘째 종 뒤의 ', '골목패|어디로 갈까?'].map(k => w.save.hintSeen?.[k] ?? 0) }; for (const k of Object.keys(w)) same(g[k], w[k], `${name} 프레임${i}.${k}`) })
    return this.want.length
  }
}
function same(a, b, where) {
  if (typeof b === 'boolean') b = +b; if (typeof a === 'boolean') a = +a
  if (typeof b === 'number' && typeof a === 'number') { if (Math.abs(a - b) > 1e-6 * Math.max(1, Math.abs(b))) fail(where, a, b); return }
  if (Array.isArray(b)) { if (!Array.isArray(a) || a.length !== b.length) fail(where + ' 개수', a, b); b.forEach((v, i) => same(a[i], v, where + '[' + i + ']')); return }
  if (b && typeof b === 'object') { if (!a) fail(where, a, b); for (const k of Object.keys(b)) same(a[k], b[k], where + '.' + k); return }
  if (a !== b) fail(where, a, b)
}
function fail(where, a, b) { console.log('FAIL', where, '\n  언리얼', JSON.stringify(a), '\n  웹    ', JSON.stringify(b)); process.exit(1) }

const steps = [['주방 물길'], ['단'], ['찻상'], ['연'], ['무'], ['단'], ['찻상'], ['찻상'], ['찻상'], ['단'], ['단'], ['무'], ['찻상'], ['연'], ['칠 호실'], ['봉인지'], ['두 찻잔'], ['봉인병'], ['연'], ['단'], ['칠 호실', 1, 1], ['병풍'], ['병풍'], ['물독'], ['주방 물길'], ['수레길'], ['깨진 병'], ['매표소'], ['수레길'], ['소리병'], ['거래 장부'], ['골목패', 0],
  ['기둥의 흠집'], ['종루'], ['조수종'], ['종루'], ['소리', 1, 0, 0], ['소리', 0, 0, 1], ['수문'], ['서쪽 손잡이'], ['귀환선'], ['소리'], ['서쪽 손잡이'], ['귀환선', 0]]
const mode = process.argv[2]
let frames = 0
if (!mode || mode === 'walk') { // 1. 처음부터 엔딩까지 걸어서
  const p = new Play(), level = +(process.env.MODE ?? 1), trace = process.env.TRACE; let shots = 0
  const places = new Set()
  p.shot = () => { if (!trace) return; p.send(`X ${String(++shots).padStart(2, '0')}`); const at = `${p.s.level}${p.s.night ? '밤' : '낮'}`; if (!p.s.panel && !places.has(at)) { places.add(at); p.send(`H 장소${at} 4`) } }   // TRACE=파일: 언리얼(-InnReplay)과 웹(web-shots.mjs)에서 같은 장면을 찍을 입력을 남긴다
  p.hard = level === 2; p.shot(); p.begin(level); p.run(5)
  for (const [id, ...picks] of steps) {
    if (!p.walkTo(id)) { console.log('FAIL 걸어서 못 감', id, JSON.stringify(p.s).slice(0, 400)); process.exit(1) }
    if (process.env.DEBUG) console.log(id, p.want.length, p.s.oil, (performance.now() / 1000).toFixed(0) + 's')
    p.shot()
    p.key('KeyE'); p.frame()
    for (const i of picks) { p.press(i); p.frame() }
    if (!p.s.ending) { p.closeAll(); p.key('KeyJ'); p.run(2); if (id === '귀환선' || id === '물독') p.shot(); if (p.s.panel) { p.press(0); p.frame() } if (p.hard && !p.s.level && p.s.night) p.key('ControlLeft'); p.run(100) }   // 어려움은 멀리서도 들키므로 서 있을 때도 웅크린다
  }
  p.shot()
  if (trace) fs.writeFileSync(trace, p.cmd.join('\n') + '\n')
  if (!p.s.ending) { console.log('FAIL 엔딩에 못 닿음'); process.exit(1) }
  p.press(0); p.run(3)
  frames += p.verify('완주'); console.log('PASS 걸어서 처음부터 엔딩까지', p.want.length, '프레임', p.walked.toFixed(0) + 'm', '붙잡힘', p.caught)
}
if (!mode || mode === 'day') { // 2. 하루 일과 한 바퀴
  const p = new Play(); p.begin(1); p.go(-2, 1.6, Math.PI); p.frame()
  for (const id of ['연', '무', '찻상', '단', '연', '봉인지', '두 찻잔', '봉인병', '연']) { if (!p.walkTo(id)) throw Error('일과 준비 ' + id); p.key('KeyE'); p.frame(); p.closeAll(); p.run(100) }
  p.go(7, 7.5, 0); p.run(13000, 50)
  frames += p.verify('일과'); console.log('PASS 하루 일과', p.want.length, '프레임')
}
// 3. 무작위 조작
const from = +(process.argv[3] || 1), to = mode && mode !== 'random' ? 0 : +(process.argv[4] || 60), seen = {}
for (let seed = from; seed <= to; seed++) {
  let r = seed * 2654435761 >>> 0; const rnd = () => ((r = (Math.imul(r ^ r >>> 15, 1 | r) + 0x6D2B79F5) >>> 0) / 4294967296), pick = a => a[Math.floor(rnd() * a.length)]
  const clue = ['연', '무', '단', '두 찻잔', '봉인병', '봉인지', '연과 단', '칠 호실'], out = [...clue, '물독', '깨진 병', '매표소', '거래 장부', '기둥의 흠집', '손장단', '소리']
  const mode3 = seed % 3, top = [5, 3, 2][mode3]
  const day = { level: 0, night: false, tea: 3, oil: top, unlocked: true, difficulty: modes[mode3], hint: pick([undefined, 0, 1, 3]), exp: pick([0, 0, [8, 15, 20][mode3]]), notes: clue.slice(0, pick([3, 6, 7])) }
  const night = { ...day, night: true, exp: 0, notes: pick([clue, [...clue, '물독']]) }
  const later = { ...night, level: 1 + Math.floor(rnd() * 5), night: rnd() < .7, oil: 1 + Math.floor(rnd() * top), notes: out.slice(0, 9 + Math.floor(rnd() * 7)) }
  const p = new Play([null, day, night, later][seed % 4]); if (seed % 4) p.press(0); else p.begin(mode3); p.frame()
  const keys = ['KeyW', 'KeyA', 'KeyS', 'KeyD', 'ShiftLeft', 'ControlLeft', 'ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown']
  for (let i = 0; i < 1500; i++) {
    const a = rnd()
    if (p.s.panel) { if (a < .3) p.press(Math.floor(rnd() * p.s.btn.length)); else if (a < .4) p.key(pick(['Escape', 'Enter', 'KeyE', 'KeyW'])) }
    else if (a < .15) p.key(pick(keys)); else if (a < .25) p.up(pick(keys))
    else if (a < .31) { const id = pick(p.w.g.ids()), t = p.target(id), b = rnd() * 6.283, x = t.x + 1.2 * Math.sin(b), z = t.z + 1.2 * Math.cos(b); if (!p.w.g.blocked(x, z) && !p.w.g.busy()) p.go(x, z, Math.atan2(-(t.x - x), -(t.z - z))) }
    else if (a < .5) p.key('KeyE'); else if (a < .505) p.key('KeyG'); else if (a < .515) p.key('KeyJ'); else if (a < .517) p.key('Escape'); else if (a < .519) { p.w.g.blur(); p.send('B') }
    else if (a < .53) { const x = Math.round(rnd() * 200 - 100), y = Math.round(rnd() * 60 - 30); p.w.g.down({}); p.send('d'); p.w.g.move({ movementX: x, movementY: y }); p.send(`M ${x} ${y}`); p.w.g.lift(); p.send('u') }
    else if (a < .532) { const v = Math.floor(rnd() * 600); p.w.g.day(v); p.send('S ' + v) }
    p.run(1 + Math.floor(rnd() * 6), pick([8, 16.7, 16.7, 33, 70]))
    seen['장소' + p.s.level] = 1; if (p.s.night && !p.s.level) seen['밤 여관'] = 1; if (p.s.alarm) seen['추격'] = 1; if (p.s.title === '힌트') seen['힌트'] = 1; if (p.s.text.includes('힌트 1')) seen['문답 힌트'] = 1; if (p.s.text.includes('힌트 2')) seen['문답 힌트 둘째'] = 1; if (p.s.hidden) seen['은신'] = 1; if (p.s.title === '현관') seen['붙잡힘'] = 1; if (p.s.title === '마지막 등불') seen['마지막 등불'] = 1; if (p.s.btn[0] === '이어하기') seen['이어하기'] = 1
  }
  frames += p.verify('무작위' + seed)
}
if (to) console.log('PASS 무작위', from, '~', to, '판. 지나간 상황:', Object.keys(seen).sort().join(', '))
console.log('PASS 전체', frames, '프레임이 웹 완성판과 같음')
