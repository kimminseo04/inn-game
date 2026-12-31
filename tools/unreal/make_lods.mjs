// 멀리 선 인물에 쓸 가벼운 면 목록을 만든다. 점은 옮기지 않고 원본의 점 일부만 이어, 그 거리에서는 한 화소보다 작은 차이만 남긴다.
// npm i meshoptimizer 한 폴더를 NODE_LIB로 주고: NODE_LIB=/tmp/lod node tools/unreal/make_lods.mjs   (merge_cast.py나 cast가 바뀌면 다시)
import fs from 'fs'
import os from 'os'
import path from 'path'
import zlib from 'zlib'
import { createRequire } from 'module'
import { execFileSync } from 'child_process'
import { fileURLToPath, pathToFileURL } from 'url'
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..')
const { MeshoptSimplifier: S } = await import(pathToFileURL(path.join(process.env.NODE_LIB, 'node_modules/meshoptimizer/index.js')))
await S.ready
const errors = [.0005, .001, .0022]   // 허용 오차(m): 3.2m 안, 8m 안, 그 밖. InnStage의 거리와 짝이다. 빛나는 눈과 등은 작아서 늘 자세히 둔다
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'lod-')), out = path.join(root, 'RawAssets/cast_lod')
fs.mkdirSync(out, { recursive: true })
for (const key of ['Yeon', 'Mu', 'Dan', 'Yun', 'Sori']) {
  const file = path.join(tmp, key + '.glb')
  execFileSync('python3', [path.join(root, 'tools/unreal/merge_cast.py'), path.join(root, 'reboot/play-web/cast', key + '.glb'), file])
  const d = fs.readFileSync(file), n = d.readUInt32LE(12), g = JSON.parse(d.subarray(20, 20 + n)), bin = d.subarray(28 + n), head = { crc: [], counts: [] }, lists = []
  for (const p of g.meshes[0].primitives) {
    const a = g.accessors[p.attributes.POSITION], v = g.bufferViews[a.bufferView], ia = g.accessors[p.indices], iv = g.bufferViews[ia.bufferView], N = a.count
    const pos = new Float32Array(N * 3), nor = new Float32Array(N * 3), idx = new Uint32Array(ia.count)
    for (let i = 0; i < ia.count; i++) idx[i] = bin.readUInt32LE(iv.byteOffset + i * 4)
    for (let i = 0; i < N; i++) for (let c = 0; c < 3; c++) { pos[i * 3 + c] = bin.readFloatLE(v.byteOffset + i * 76 + c * 4); nor[i * 3 + c] = bin.readFloatLE(v.byteOffset + i * 76 + 12 + c * 4) }
    head.crc.push(zlib.crc32(bin.subarray(v.byteOffset, v.byteOffset + v.byteLength)))
    head.counts.push(errors.map(v => { const e = g.materials[p.material].name === 'Skin' ? v : .0005, w = e * 8, [r] = S.simplifyWithAttributes(idx, pos, 3, nor, 3, [w, w, w], null, 0, e, ['ErrorAbsolute']); lists.push(r); return r.length }))
  }
  const text = Buffer.from(JSON.stringify(head)), size = Buffer.alloc(4), body = Buffer.alloc(lists.reduce((s, l) => s + l.length, 0) * 4)
  size.writeUInt32LE(text.length)
  let o = 0
  for (const l of lists) { let last = 0; for (const i of l) { body.writeInt32LE(i - last, o); last = i; o += 4 } }
  fs.writeFileSync(path.join(out, key + '.bin'), zlib.deflateSync(Buffer.concat([size, text, body]), { level: 9 }))
  console.log(key, '면', errors.map((_, l) => head.counts.reduce((s, c) => s + c[l], 0) / 3).join(' / '))
}
fs.rmSync(tmp, { recursive: true })
