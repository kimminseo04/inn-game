// merge_cast.py가 합친 인물이 원본과 같은지: 뼈대를 움직인 점 위치, 면, 색·재질 값을 하나씩 비교한다
// node merge-check.mjs   (python3 필요)
import fs from 'fs'
import os from 'os'
import path from 'path'
import { execFileSync } from 'child_process'
import { fileURLToPath, pathToFileURL } from 'url'
import { register } from 'module'
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..'), three = path.join(root, 'reboot/play-web/vendor/three')
register('data:text/javascript,' + encodeURIComponent(`export const resolve=(s,c,n)=>s==='three'?{url:${JSON.stringify(pathToFileURL(three + '/build/three.module.js').href)},shortCircuit:true,format:'module'}:n(s,c)
export const load=async(u,c,n)=>u.includes('/vendor/three/')?{format:'module',source:(await import('fs')).readFileSync(new URL(u)),shortCircuit:true}:n(u,c)`))
globalThis.self = globalThis
const T = await import('three'), { GLTFLoader } = await import(pathToFileURL(three + '/examples/jsm/loaders/GLTFLoader.js').href)
const read = f => { const b = fs.readFileSync(f); return new GLTFLoader().parseAsync(b.buffer.slice(b.byteOffset, b.byteOffset + b.length), '') }
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'cast-'))
const spec = m => .5 * Math.min(1, (m.specularIntensity ?? 1) * (m.specularColor ? .2126 * m.specularColor.r + .7152 * m.specularColor.g + .0722 * m.specularColor.b : 1))
let bad = 0
for (const key of ['Yeon', 'Mu', 'Dan', 'Yun', 'Sori']) {
  execFileSync('python3', [path.join(root, 'tools/unreal/merge_cast.py'), path.join(root, 'reboot/play-web/cast', key + '.glb'), path.join(tmp, key + '.glb'), '--exact'])
  const [a, b] = await Promise.all([read(path.join(root, 'reboot/play-web/cast', key + '.glb')), read(path.join(tmp, key + '.glb'))])
  const list = (g, merged) => {
    const mix = new T.AnimationMixer(g.scene), out = new Map(), v = new T.Vector3()
    mix.clipAction(g.animations[0]).play(); mix.setTime(1.2); g.scene.updateMatrixWorld(true)
    g.scene.traverse(m => {
      if (!m.isSkinnedMesh) return
      m.skeleton.update()
      const at = m.geometry.attributes, n = at.position.count, p = new Float64Array(n * 3)
      for (let i = 0; i < n; i++) { m.getVertexPosition(i, v); p.set([v.x, v.y, v.z], i * 3) }
      const glow = m.material.emissive.clone().multiplyScalar(m.material.emissiveIntensity)
      for (let i = 0; i < m.geometry.index.count; i += 3) {
        const row = []
        for (let k = 0; k < 3; k++) {
          const j = m.geometry.index.getX(i + k)
          row.push(p[j * 3], p[j * 3 + 1], p[j * 3 + 2], at.normal.getX(j), at.normal.getY(j), at.normal.getZ(j))
          if (merged) row.push(at.uv.getX(j), at.uv.getY(j), at.uv1.getX(j), at.uv1.getY(j), at.uv2.getX(j), at.uv3.getX(j))
          else row.push(m.material.color.r, m.material.color.g, m.material.color.b, m.material.metalness, m.material.roughness, spec(m.material))
        }
        // 합친 쪽의 빛 색은 재질칸 이름으로 따로 들어가므로 칸 구분만 본다
        const slot = merged ? m.material.name !== 'Skin' : glow.r + glow.g + glow.b > 0
        const id = row.map(x => Math.fround(x).toFixed(4).replace('-0.0000', '0.0000')).join() + slot
        out.set(id, (out.get(id) || 0) + 1)
      }
    })
    return out
  }
  const A = list(a, false), B = list(b, true)
  let miss = 0, faces = 0
  for (const [id, n] of A) { faces += n; if (B.get(id) !== n) miss += n }
  if (miss || A.size !== B.size) bad++
  console.log(key, '면', faces, '다른 면', miss, A.size === B.size ? '같음' : '개수 다름')
}
fs.rmSync(tmp, { recursive: true })
console.log(bad ? 'FAIL' : 'PASS')
process.exit(bad ? 1 : 0)
