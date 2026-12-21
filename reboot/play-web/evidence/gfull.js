// 처음부터 엔딩까지 브라우저 플레이: 대상 옆으로 옮겨 서서 바라보고 실제 E 키를 누른다. 선택지는 실제 버튼을 누른다.
const { chromium } = require('playwright');
const steps = [
 ['주방 물길'],['단'],['찻상'],['연'],['무'],['단'],['찻상'],['찻상'],['찻상'],['단'],['단'],['무'],['찻상'],['연'],
 ['칠 호실'],['봉인지'],['두 찻잔'],['봉인병'],['칠 호실',[0]],
 ['연'],['단'],['칠 호실',[1,1]],['병풍'],['병풍'],['물독'],['주방 물길'],
 ['수레길'],['깨진 병'],['매표소'],['수레길'],['거래 장부'],['골목패',[0]],
 ['기둥의 흠집'],['종루'],['조수종'],['종루'],['소리',[1,0,0]],['소리',[0,0,1]],['수문'],
 ['서쪽 손잡이'],['소리'],['서쪽 손잡이'],['귀환선',[0]]];
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: { width: 960, height: 540 } });
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  const T = f => p.evaluate(f);
  const st = () => T(() => window.__t.st());
  const closeAll = async () => { for (let i = 0; i < 6; i++) { const s = await st(); if (!s.ui || s.btn.length !== 1 || s.ending || s.over) return s; await p.click('section button'); await p.waitForTimeout(250); } return st(); };
  await p.goto('http://localhost:8768/index.html'); await p.waitForTimeout(2000);
  await T(() => localStorage.clear()); await p.reload(); await p.waitForTimeout(3500);
  await p.click('section button'); await p.waitForTimeout(3000);
  let n = 0, caught = 0;
  for (const [id, picks] of steps) {
    n++;
    let ok = false;
    for (let attempt = 0; attempt < 4 && !ok; attempt++) {
      const spot = await p.evaluate(id => { const t = window.__t.targets().find(t => t.id === id); if (!t) return null;
        for (const r of [1.1, 1.5, 0.8, 1.9, 2.2]) for (let i = 0; i < 24; i++) { const a = i * Math.PI / 12, x = t.x + r * Math.sin(a), z = t.z + r * Math.cos(a);
          if (window.__t.blocked(x, z)) continue; const y = Math.atan2(-(t.x - x), -(t.z - z)); window.__t.go(x, z, y); if (window.__t.vis(t.x, t.z, t.npc)) return { x, z, y }; } return 'novis'; }, id);
      if (!spot || spot === 'novis') { console.log('STEP', n, id, 'no spot', spot); break; }
      await p.waitForTimeout(700);
      const near = await T(() => window.__t.near());
      if (near !== id) { await p.waitForTimeout(800); }
      if (await T(() => window.__t.near()) !== id) { console.log('STEP', n, id, 'near is', await T(() => window.__t.near())); continue; }
      await p.keyboard.press('e'); await p.waitForTimeout(400);
      for (const k of picks || []) { const bs = await p.$$('section button'); if (!bs[k]) { console.log('no button', k); break; } await bs[k].click(); await p.waitForTimeout(400); }
      let s = await closeAll();
      if (s.h1 === '현관') { caught++; await closeAll(); console.log('  caught, retry'); continue; }
      ok = true;
    }
    const s = await st();
    console.log('STEP', n, id, ok ? 'ok' : 'FAIL', JSON.stringify({ notes: s.notes.length, lv: s.level, night: s.night, oil: s.oil, tea: s.tea, hid: s.hidden, end: s.ending, h1: s.h1 }));
    if (s.ending) break;
    if (n === 42) { await p.keyboard.press('j'); await p.waitForTimeout(500); const j = await st(); console.log('수첩', j.h1, j.notes.join(',')); await p.screenshot({ path: '/home/user/test/notebook.png' }); await closeAll(); }
  }
  await p.screenshot({ path: '/home/user/test/full_end.png' });
  console.log('ending', (await st()).ending, 'caught', caught, 'errors', errs.length, errs.slice(0, 3).join(' | '));
  await b.close();
})();
