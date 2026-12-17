// 인물·요괴가 벽·소품을 뚫는지: 모든 NPC를 낮 100초 + 밤 추격 100초 직접 돌리며 매 걸음 검사
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: { width: 320, height: 200 } });
  p.on('pageerror', e => console.log('ERR', e.message));
  await p.goto('http://localhost:8765/index.html');
  await p.waitForFunction(() => window.__inn, null, { timeout: 240000 });
  const r = await p.evaluate(() => {
    const i = window.__inn, g = i.game, w = g.world;
    const res = { npcs: g.npcs.length, inside: [], through: [], moved: 0, start_inside: [] };
    for (const n of g.npcs) { const q = n.root.position; if (w.blocked(q.x, q.z, .15, q.y, q.y + 1.4, .4)) res.start_inside.push([n.name || n.id, q.x.toFixed(1), q.y.toFixed(1), q.z.toFixed(1)]); }
    for (const phase of ['day', 'night']) {
      g.night = phase === 'night' ? 1 : 0; g.exposed = phase === 'night';
      for (let s = 0; s < 2000; s++) {
        if (phase === 'night' && s % 200 === 0) { const n = g.npcs[(s / 200) % g.npcs.length | 0]; const q = n.root.position; i.player.pos.set(q.x + 3, q.y, q.z + 3); }
        for (const n of g.npcs) {
          const q = n.root.position, a = q.clone();
          n.update(.05); g.night = phase === 'night' ? 1 : 0;
          if (a.distanceTo(q) > 1e-4) res.moved++;
          if (w.blocked(q.x, q.z, .15, q.y, q.y + 1.4, .4) && res.inside.length < 30) res.inside.push([phase, n.name || n.id, q.x.toFixed(2), q.y.toFixed(2), q.z.toFixed(2)]);
          if (a.distanceTo(q) > 1e-4 && w.segmentBlocked(a.clone().setY(a.y + 1), q.clone().setY(q.y + 1)) && res.through.length < 30) res.through.push([phase, n.name || n.id, a.x.toFixed(2), a.z.toFixed(2), q.x.toFixed(2), q.z.toFixed(2)]);
        }
      }
    }
    return res;
  });
  console.log(JSON.stringify(r, null, 0));
  await b.close();
})();
