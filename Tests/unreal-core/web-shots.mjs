// 같은 입력(TRACE 파일)을 진짜 브라우저의 웹 완성판에 넣고 X 자리마다 화면을 찍는다. 언리얼 -InnReplay 사진과 나란히 본다.
// node Tests/unreal-core/web-shots.mjs <TRACE 파일> <출력 폴더>
import fs from 'node:fs'
import http from 'node:http'
import path from 'node:path'
import { createRequire } from 'node:module'
import { fileURLToPath } from 'node:url'
const web = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../reboot/play-web'), [, , trace, out] = process.argv
fs.mkdirSync(out, { recursive: true })
let html = fs.readFileSync(path.join(web, 'index.html'), 'utf8')
const swap = (a, b) => { if (!html.includes(a)) throw Error('못 찾음 ' + a); html = html.replace(a, () => b) }
swap('r.render(scene,cam);requestAnimationFrame(frame)}', '}')
swap('Math.random()', '.5')   // 게임 안의 난수만 고정한다. 전체를 고정하면 three.js 재질 번호가 겹쳐 인물 색이 섞인다
swap('\nrequestAnimationFrame(frame)', `
window.__ready=()=>Object.keys(loading).length===0
let __ms=0
window.__run=list=>{for(const l of list){const [c,a,b,d]=l.split(' ');const e={code:a,repeat:false}
 if(c==='D')onkeydown(e);else if(c==='U')onkeyup(e);else if(c==='P')$('section div').children[+a].onclick();else if(c==='T'){P.x=+a;P.z=+b;yaw=+d;pitch=-.12}else if(c==='Y'){yaw=+a;pitch=-.12}
 else if(c==='F'){last=__ms/1;__ms+=+a*1000;frame(__ms)}else if(c!=='V'&&c!=='H')throw Error(c)}}
window.__shot=()=>new Promise(k=>requestAnimationFrame(()=>{r.render(scene,cam);k()}))`)
const types = { '.js': 'text/javascript', '.html': 'text/html', '.glb': 'model/gltf-binary' }
const srv = http.createServer((q, s) => { const f = decodeURI(q.url.split('?')[0]); if (f === '/') { s.setHeader('content-type', 'text/html'); return s.end(html) } const p = path.join(web, f); if (!p.startsWith(web) || !fs.existsSync(p)) { s.statusCode = 404; return s.end() } s.setHeader('content-type', types[path.extname(p)] || 'application/octet-stream'); fs.createReadStream(p).pipe(s) }).listen(0)
const { chromium } = createRequire(import.meta.url)('playwright')
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] })
const p = await b.newPage({ viewport: { width: 1280, height: 720 } }); p.on('pageerror', e => { console.log('오류', e.message); process.exitCode = 1 })
await p.goto(`http://localhost:${srv.address().port}/`); await p.waitForFunction(() => window.__ready?.())
let list = [], n = 0
for (const l of fs.readFileSync(trace, 'utf8').trim().split('\n')) {
  if (l[0] !== 'X') { list.push(l); continue }
  await p.evaluate(a => window.__run(a), list); list = []
  await p.waitForFunction(() => window.__ready()); await p.evaluate(() => window.__shot()); await p.screenshot({ path: path.join(out, l.split(' ')[1] + '.png') }); n++
}
await b.close(); srv.close(); console.log('사진', n)
