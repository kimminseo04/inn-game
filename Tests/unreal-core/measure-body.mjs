// InnCore의 BODY 값: 서 있는 자세에서 옷·소매까지 포함한 가로 반지름. 웹판 body()와 같은 방법으로 잰다.
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
const web = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../reboot/play-web')
globalThis.self = globalThis
const { registerHooks } = await import('node:module')
registerHooks({ resolve: (s, c, n) => s === 'three' ? n('file://' + web + '/vendor/three/build/three.module.js', c) : n(s, c) })
const T = await import('three'), { GLTFLoader } = await import(web + '/vendor/three/examples/jsm/loaders/GLTFLoader.js')
for (const key of ['Yeon', 'Dan', 'Mu', 'Yun', 'Sori']) {
  const b = fs.readFileSync(`${web}/cast/${key}.glb`)
  const g = await new Promise((ok, bad) => new GLTFLoader().parse(b.buffer.slice(b.byteOffset, b.byteOffset + b.length), '', ok, bad))
  const m = new T.AnimationMixer(g.scene); m.clipAction(g.animations[0]).play()
  const out = []
  for (const t of [.02, .45, .88]) {
    m.setTime(t); g.scene.updateMatrixWorld(true)
    let r = .3, top = 0; const v = new T.Vector3()
    g.scene.traverse(o => { if (o.isSkinnedMesh) for (let i = 0; i < o.geometry.attributes.position.count; i += 4) { o.getVertexPosition(i, v); v.applyMatrix4(o.matrixWorld); r = Math.max(r, Math.hypot(v.x, v.z)); top = Math.max(top, v.y) } })
    out.push(r.toFixed(3) + ' 키 ' + top.toFixed(2))
  }
  console.log(key, out.join('  '))
}
