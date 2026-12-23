const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: { width: 960, height: 540 } });
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.goto('http://localhost:8768/index.html'); await p.waitForTimeout(2000);
  const out = [];
  for (const [lv, night] of [[0, false], [0, true], [1, true], [2, true], [3, false], [4, true], [5, true]]) {
    await p.evaluate(a => localStorage.setItem('inn042-save-v1', JSON.stringify({ level: a[0], night: a[1], notes: [['연과 단','x'],['소리','y']], tea: 3, oil: 3, unlocked: true })), [lv, night]);
    await p.reload(); await p.waitForTimeout(3500);
    await p.click('section button'); await p.waitForTimeout(500); await p.click('section button'); await p.waitForTimeout(5000);
    const npcs = await p.evaluate(() => window.__t.targets().filter(t => t.npc));
    for (const t of npcs) {
      const name = `L${lv}${night ? 'n' : 'd'}_${t.id}`;
      if (out.includes(t.id + night)) continue; out.push(t.id + night);
      const ok = await p.evaluate(t => { for (const r of [1.7, 2.1, 1.4]) for (let i = 0; i < 24; i++) { const a = i * Math.PI / 12, x = t.x + r * Math.sin(a), z = t.z + r * Math.cos(a);
        if (window.__t.blocked(x, z)) continue; window.__t.go(x, z, Math.atan2(-(t.x - x), -(t.z - z))); if (window.__t.vis(t.x, t.z, true)) return true; } return false; }, t);
      await p.waitForTimeout(1500);
      await p.screenshot({ path: `/home/user/test/shot_${name}.png` });
      console.log(name, ok);
    }
  }
  console.log('errors', errs.length);
  await b.close();
})();
