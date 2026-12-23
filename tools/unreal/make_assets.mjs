// 언리얼로 가져갈 재료를 웹 완성판에서 뽑는다: node tools/unreal/make_assets.mjs
// 도형(three.js와 같은 UV), 나뭇결·발밑 그늘·간판 그림을 index.html의 코드 그대로 만들어 RawAssets/에 둔다.
// 필요: playwright, RawAssets/fonts/*.ttf (나눔명조·나눔고딕, OFL)
import fs from 'node:fs'
import path from 'node:path'
import { createRequire } from 'node:module'
import { fileURLToPath } from 'node:url'
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..'), out = path.join(root, 'RawAssets')
const T = await import(path.join(root, 'reboot/play-web/vendor/three/build/three.module.js'))
for (const d of ['meshes', 'textures']) fs.mkdirSync(path.join(out, d), { recursive: true })

function glb(name, g) {
  const n = g.attributes.position.count, uv = g.attributes.uv.array.slice(); for (let i = 1; i < uv.length; i += 2) uv[i] = 1 - uv[i]   // glTF는 v가 아래로 간다
  const idx = Uint32Array.from(g.index.array), parts = [g.attributes.position.array, g.attributes.normal.array, uv, idx], views = []; let at = 0
  for (const p of parts) { views.push({ buffer: 0, byteOffset: at, byteLength: p.byteLength }); at += p.byteLength }
  g.computeBoundingBox(); const b = g.boundingBox
  const j = { asset: { version: '2.0' }, scene: 0, scenes: [{ nodes: [0] }], nodes: [{ mesh: 0, name }], materials: [{ name: 'Slot' }],
    meshes: [{ name, primitives: [{ attributes: { POSITION: 0, NORMAL: 1, TEXCOORD_0: 2 }, indices: 3, material: 0 }] }],
    accessors: [{ bufferView: 0, componentType: 5126, count: n, type: 'VEC3', min: b.min.toArray(), max: b.max.toArray() }, { bufferView: 1, componentType: 5126, count: n, type: 'VEC3' }, { bufferView: 2, componentType: 5126, count: n, type: 'VEC2' }, { bufferView: 3, componentType: 5125, count: idx.length, type: 'SCALAR' }],
    bufferViews: views, buffers: [{ byteLength: at }] }
  let js = Buffer.from(JSON.stringify(j)); js = Buffer.concat([js, Buffer.alloc((4 - js.length % 4) % 4, 32)])
  const bin = Buffer.concat(parts.map(p => Buffer.from(p.buffer, p.byteOffset, p.byteLength))), h = Buffer.alloc(20), k = Buffer.alloc(8)
  h.writeUInt32LE(0x46546C67, 0); h.writeUInt32LE(2, 4); h.writeUInt32LE(28 + js.length + bin.length, 8); h.writeUInt32LE(js.length, 12); h.writeUInt32LE(0x4E4F534A, 16)
  k.writeUInt32LE(bin.length, 0); k.writeUInt32LE(0x004E4942, 4)
  fs.writeFileSync(path.join(out, 'meshes', name + '.glb'), Buffer.concat([h, js, k, bin]))
}
glb('Cube', new T.BoxGeometry()); glb('Round', new T.CylinderGeometry(1, 1, 1, 24)); glb('Ball', new T.SphereGeometry(1, 32, 24)); glb('Card', new T.PlaneGeometry(1, 1))
glb('CupSaucer', new T.CylinderGeometry(.109, .083, .012, 32)); glb('CupBowl', new T.CylinderGeometry(.074, .042, .096, 32))
glb('CupRim', new T.CylinderGeometry(.072, .072, .005, 32)); glb('CupTea', new T.CylinderGeometry(.066, .066, .006, 32))
glb('Sleeve', new T.CylinderGeometry(.052, .089, .36, 16)); glb('Finger', new T.CapsuleGeometry(.009, .043, 4, 8)); glb('Thumb', new T.CapsuleGeometry(.013, .04, 4, 8))

const html = fs.readFileSync(path.join(root, 'reboot/play-web/index.html'), 'utf8')
const cut = (a, b) => { const i = html.indexOf(a), j = html.indexOf(b, i); if (i < 0 || j < 0) throw Error('못 찾음 ' + a); return html.slice(i, j) }
const shade = cut("const shadeMap=", 'const footShade='), grain = cut("const grain=", 'const boards='), sign = cut(' let cv=document', ' let map=new T.CanvasTexture(cv)').replace('62px serif', '62px Inn')
const labels = ['천등여관', '마지막 나루', '목소리 장터', '수몰 마을', '종루', '귀환 수문', '칠 호실', '주방 물길', '수레길', '골목패', '수문', '귀환선', '연', '무', '단', '윤']
// InnStage.cpp의 SignName과 같은 이름 (UTF-8 FNV-1a)
const fnv = s => { let h = 0x811c9dc5; for (const b of Buffer.from(s)) h = Math.imul(h ^ b, 0x01000193) >>> 0; return h.toString(16).padStart(8, '0') }
const { chromium } = createRequire(import.meta.url)('playwright')
const b = await chromium.launch(), p = await b.newPage()
const font = fs.readFileSync(path.join(out, 'fonts/NanumMyeongjo.ttf')).toString('base64')
await p.setContent(`<style>@font-face{font-family:Inn;src:url(data:font/ttf;base64,${font})}</style><p style="font-family:Inn">천등</p>`)
await p.evaluate(() => document.fonts.load('62px Inn', '천등여관'))
const put = (name, url) => fs.writeFileSync(path.join(out, 'textures', name + '.png'), Buffer.from(url.split(',')[1], 'base64'))
put('Shade', await p.evaluate(shade + ';shadeMap.toDataURL()')); put('Boards', await p.evaluate(grain + ';grain.toDataURL()'))
for (const l of labels) put('Sign_' + fnv(l), await p.evaluate(`{const label=${JSON.stringify(l)};${sign};cv.toDataURL()}`))
await b.close(); console.log('RawAssets', labels.length, '간판')
