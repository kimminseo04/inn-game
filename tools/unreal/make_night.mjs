// GPT의 악몽 가면(PR #45)을 언리얼이 읽을 자료로 옮긴다.
// node tools/unreal/make_night.mjs <nightmare-export.cjs가 만든 폴더> [nightmare.mjs]  뒤에 make_lods.mjs도 다시 돌린다
// RawAssets/night/<인물>.glb 가면(처음 자세의 자리, m)과 <인물>_mask.png, tools/unreal/night.json 옷과 살갗 구분, Source/InnGame/InnNight.h 색과 자세
import fs from 'fs'
import os from 'os'
import path from 'path'
import { fileURLToPath, pathToFileURL } from 'url'
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..'), from = process.argv[2]
const text = fs.readFileSync(path.resolve(process.argv[3] ?? path.join(root, 'reboot/play-web/horror/nightmare.mjs')), 'utf8')
const three = pathToFileURL(path.join(root, 'reboot/play-web/vendor/three/build/three.module.js')).href
const tmp = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'night-')), 'nightmare.mjs')
fs.mkdirSync(path.join(path.dirname(tmp), 'three')); fs.copyFileSync(fileURLToPath(three), path.join(path.dirname(tmp), 'three/three.mjs'))
if (!text.includes("from 'three'") || !text.includes('\nconst bodyProfiles=')) throw Error('nightmare.mjs의 모양이 바뀜')
fs.writeFileSync(tmp, text.replace("from 'three'", "from './three/three.mjs'").replace('\nconst bodyProfiles=', '\nexport const bodyProfiles='))
const { profiles, bodyProfiles } = await import(pathToFileURL(tmp).href)
const out = path.join(root, 'RawAssets/night'), sorts = {}
fs.mkdirSync(out, { recursive: true })
const lin = h => [h >> 16 & 255, h >> 8 & 255, h & 255].map(v => v / 255).map(v => v <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4), row = a => a.map(v => `${(+v).toFixed(4)}f`).join(', ')
let cpp = '// tools/unreal/make_night.mjs가 만든다. 손으로 고치지 않는다. 그림과 값은 GPT의 nightmare.mjs\n#pragma once\n\n// 어려움 밤의 모습. Ash 그을음 색, Blood 얼룩 색, Pose 고개 기울기·끄덕임·떨림, Seed 사람마다 다른 때\nstruct FInnNight { const char* Key; float Ash[3], Blood[3], Pose[3], Seed; };\nconstexpr FInnNight InnNights[] = {\n'
for (const key of ['Yeon', 'Mu', 'Dan', 'Yun']) {
  const d = fs.readFileSync(path.join(from, key + '_Nightmare.glb')), n = d.readUInt32LE(12), g = JSON.parse(d.subarray(20, 20 + n)), bin = d.subarray(28 + n), node = g.nodes[0], m = node.extras.headToModel
  if (node.extras.parentBone !== 'Head' || node.extras.units !== 'meters') throw Error(key + ': 뜻밖의 가면')
  const get = i => { const a = g.accessors[i], v = g.bufferViews[a.bufferView], w = { SCALAR: 1, VEC2: 2, VEC3: 3 }[a.type], T = { 5121: Uint8Array, 5123: Uint16Array, 5125: Uint32Array, 5126: Float32Array }[a.componentType], o = (v.byteOffset ?? 0) + (a.byteOffset ?? 0); return new T(Uint8Array.from(bin.subarray(o, o + a.count * w * T.BYTES_PER_ELEMENT)).buffer) }
  const pos = [], nor = [], uv = [], red = [], blue = [], index = []
  for (const p of g.meshes[0].primitives) {
    const P = get(p.attributes.POSITION), N = get(p.attributes.NORMAL), U = p.attributes.TEXCOORD_0 !== undefined && get(p.attributes.TEXCOORD_0), C = p.attributes.COLOR_0 !== undefined && get(p.attributes.COLOR_0), first = pos.length / 3, count = P.length / 3
    if (!U === !C) throw Error(key + ': 색을 알 수 없는 면')
    for (let i = 0; i < count; i++) {
      const [x, y, z] = P.subarray(i * 3), [a, b, c] = N.subarray(i * 3)
      for (let k = 0; k < 3; k++) { pos.push(m[k] * x + m[4 + k] * y + m[8 + k] * z + m[12 + k]); nor.push(m[k] * a + m[4 + k] * b + m[8 + k] * c) }
      uv.push(...(U ? U.subarray(i * 2, i * 2 + 2) : [.5, .5]))
      red.push(...(C ? C.subarray(i * 3, i * 3 + 2) : [1, 1]))
      blue.push(C ? C[i * 3 + 2] : 1, C ? 1 : 0)   // 뒤의 값이 1이면 그림 대신 점의 색을 쓴다
    }
    for (const i of p.indices !== undefined ? get(p.indices) : Uint32Array.from({ length: count }, (_, i) => i)) index.push(first + i)
  }
  const parts = [], views = [], accessors = []; let size = 0
  const add = (array, type, w, extra) => { const b = Buffer.from(array.buffer); views.push({ buffer: 0, byteOffset: size, byteLength: b.length }); parts.push(b); size += b.length; accessors.push({ bufferView: views.length - 1, componentType: array instanceof Uint32Array ? 5125 : 5126, count: array.length / w, type, ...extra }); return accessors.length - 1 }
  const side = k => pos.filter((_, i) => i % 3 === k), f = a => new Float32Array(a), low = [0, 1, 2].map(k => Math.min(...f(side(k)))), high = [0, 1, 2].map(k => Math.max(...f(side(k))))
  const attributes = { POSITION: add(f(pos), 'VEC3', 3, { min: low, max: high }), NORMAL: add(f(nor), 'VEC3', 3), TEXCOORD_0: add(f(uv), 'VEC2', 2), TEXCOORD_1: add(f(red), 'VEC2', 2), TEXCOORD_2: add(f(blue), 'VEC2', 2) }, indices = add(new Uint32Array(index), 'SCALAR', 1)
  let json = JSON.stringify({ asset: { version: '2.0' }, scene: 0, scenes: [{ nodes: [0] }], nodes: [{ name: key + 'Night', mesh: 0 }], meshes: [{ name: key + 'Night', primitives: [{ attributes, indices, material: 0 }] }], materials: [{ name: 'Night', doubleSided: true }], accessors, bufferViews: views, buffers: [{ byteLength: size }] })
  while (Buffer.byteLength(json) % 4) json += ' '
  const head = Buffer.alloc(20), mid = Buffer.alloc(8), jl = Buffer.byteLength(json)
  head.writeUInt32LE(0x46546c67); head.writeUInt32LE(2, 4); head.writeUInt32LE(28 + jl + size, 8); head.writeUInt32LE(jl, 12); head.writeUInt32LE(0x4e4f534a, 16)
  mid.writeUInt32LE(size); mid.writeUInt32LE(0x4e4942, 4)
  fs.writeFileSync(path.join(out, key + '.glb'), Buffer.concat([head, Buffer.from(json), mid, ...parts]))
  const v = g.bufferViews[g.images[0].bufferView]
  fs.writeFileSync(path.join(out, key + '_mask.png'), bin.subarray(v.byteOffset, v.byteOffset + v.byteLength))
  const b = bodyProfiles[key], p = profiles[key]
  sorts[key] = { cloth: b.cloth, adorn: b.adorn, skin: [b.skin] }
  cpp += `\t{"${key}", {${row(lin(b.color))}}, {${row(lin(b.stain))}}, {${row(p.pose)}}, ${row([p.seed])}},\n`
  console.log(key, '면', index.length / 3)
}
fs.writeFileSync(path.join(root, 'tools/unreal/night.json'), JSON.stringify(sorts) + '\n')
fs.writeFileSync(path.join(root, 'Source/InnGame/InnNight.h'), cpp + '};\n')
