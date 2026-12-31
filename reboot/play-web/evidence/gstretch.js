// 어려움 밤 악몽 자세(GPT #45 poseNightmare: 목·머리·윤 가슴 추가 회전)로 피부가 늘어나거나 찢어지는지 잰다.
// 같은 장면을 보통 밤과 어려움 밤으로 돌려, 원래 모양(바인드) 대비 삼각형 변 길이 비율의 최댓값·최솟값을 비교한다.
const { chromium } = require('playwright');
const must = (ok, what) => { console.log(ok ? 'PASS' : 'FAIL', what); if (!ok) process.exitCode = 1; };
const run = async (p, mode) => {
  await p.evaluate(m => localStorage.setItem('inn042-save-v1', JSON.stringify({ level: 0, night: true, notes: [['연과 단', 'x']], tea: 3, oil: 2, unlocked: true, difficulty: m })), mode);
  await p.reload(); await p.waitForTimeout(4500); await p.click('section button'); await p.waitForTimeout(600);
  if (await p.evaluate(() => window.__t.st().ui)) await p.click('section button');
  await p.evaluate(() => { window.__t.calm && window.__t.calm(); });
  const out = {};
  for (let i = 0; i < 24; i++) {
    await p.evaluate(i => window.__t.go(Math.sin(i) * 3, 3 + Math.cos(i) * 2, 0), i);   // 플레이어 위치를 바꿔 시선 돌리기를 끌어낸다
    await p.waitForTimeout(350);
    const r = await p.evaluate(() => { const res = {};
      for (const k of ['Yeon', 'Dan', 'Mu', 'Yun', 'Guest']) { const g = window.__t.obj(k); if (!g) continue; g.updateMatrixWorld(true);
        let hi = 0, lo = 9; const a = new g.position.constructor(), b = a.clone();
        g.traverse(o => { if (!o.isSkinnedMesh || !o.visible || o.userData.nightmarePart) return; const pos = o.geometry.attributes.position, idx = o.geometry.index; if (!idx) return;
          for (let t = 0; t < idx.count; t += 3 * 7) for (const [u, w] of [[0, 1], [1, 2], [2, 0]]) { const i0 = idx.getX(t + u), i1 = idx.getX(t + w);
            const bl = Math.hypot(pos.getX(i0) - pos.getX(i1), pos.getY(i0) - pos.getY(i1), pos.getZ(i0) - pos.getZ(i1)); if (bl < 1e-4) continue;
            o.getVertexPosition(i0, a); o.getVertexPosition(i1, b); const q = a.distanceTo(b) / bl; if (q > hi) hi = q; if (q < lo) lo = q; } });
        res[k] = [hi, lo]; }
      return res; });
    for (const k in r) { const o = out[k] || (out[k] = [0, 9]); o[0] = Math.max(o[0], r[k][0]); o[1] = Math.min(o[1], r[k][1]); }
  }
  return out;
};
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: { width: 320, height: 180 } });
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.goto('http://localhost:8768/index.html'); await p.waitForTimeout(1500);
  const normal = await run(p, 'normal'), hard = await run(p, 'hard');
  for (const k of Object.keys(normal)) {
    const [nh, nl] = normal[k], [hh, hl] = hard[k] || [0, 9];
    console.log(k, 'normal stretch', nh.toFixed(3), 'squash', nl.toFixed(3), '| hard stretch', hh.toFixed(3), 'squash', hl.toFixed(3));
    must(hh <= Math.max(nh * 1.1, nh + .05) && hl >= Math.min(nl * .9, nl - .05), k + ' hard-night pose stretches skin no more than normal night (+10%)');
  }
  must(errs.length === 0, 'no page errors');
  await b.close();
})();
