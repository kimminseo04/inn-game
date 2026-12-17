// 보이는 벽·소품(메시)과 충돌 상자가 어긋난 곳 찾기: 걸을 수 있는 점에서 16방향으로 쏘아 본다
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: { width: 320, height: 200 } });
  p.on('pageerror', e => console.log('ERR', e.message));
  await p.goto('http://localhost:8765/index.html');
  await p.waitForFunction(() => window.__inn, null, { timeout: 240000 });
  const res = await p.evaluate(async () => {
    const i = window.__inn, g = i.game, w = g.world, THREE = (await import('three'));
    let inn = null, best = 0;
    for (const c of g.scene.children) { let n = 0; c.traverse(o => o.isMesh && n++); if (n > best) { best = n; inn = c; } }
    const meshes = []; inn.traverse(o => o.isMesh && meshes.push(o));
    const rc = new THREE.Raycaster(); rc.far = 2.5;
    const out = {}, R = .3;
    let pts = 0;
    for (let x = -20; x < 58; x += .7) for (let z = -38; z < 14; z += .7) {
      for (let fy of [-4.6, 0, 4.6, 9.25, 13.8]) {
        const gr = w.groundAt(x, z, .05, fy + .05, .4);
        if (gr < fy - .7 || gr === -Infinity) continue;
        if (w.blocked(x, z, R, gr, gr + 1.75, .4)) continue;
        pts++;
        for (let k = 0; k < 16; k++) {
          const a = k / 16 * Math.PI * 2, dx = Math.sin(a), dz = Math.cos(a);
          for (const hy of [.6, 1.3]) {
            rc.set(new THREE.Vector3(x, gr + hy, z), new THREE.Vector3(dx, 0, dz));
            const hit = rc.intersectObjects(meshes, false)[0];
            if (!hit || hit.distance < .35) continue;
            // 충돌로 막히는 곳까지 걸어 본다 (몸 반지름 .3)
            let d = 0, blocked = false;
            while (d < hit.distance + .05) { d += .05; if (w.blocked(x + dx * d, z + dz * d, R, gr, gr + 1.75, .4)) { blocked = true; break; } }
            if (!blocked) {
              const m = hit.object.material?.name || hit.object.name;
              const key = m + ' @' + Math.round(hit.point.x) + ',' + Math.round(hit.point.y) + ',' + Math.round(hit.point.z);
              out[key] = out[key] || { n: 0, o: [x.toFixed(1), gr.toFixed(2), z.toFixed(1), k] }; out[key].n++;
            }
          }
        }
      }
    }
    return { pts, meshes: meshes.length, out };
  });
  console.log('points', res.pts, 'meshes', res.meshes);
  const byMat = {};
  for (const [k, n] of Object.entries(res.out)) { const m = k.split(' @')[0]; byMat[m] = (byMat[m] || 0) + n.n; }
  console.log(JSON.stringify(byMat));
  require('fs').writeFileSync('/tmp/clip.json', JSON.stringify(res.out, null, 0));
  await b.close();
})();
