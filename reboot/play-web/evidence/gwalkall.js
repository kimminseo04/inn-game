// 처음부터 엔딩까지 실제로 걸어서 플레이: 순간이동 없이 W 키로 걷는다. 길은 게임의 route()로 고르고, 시선(yaw)만 맞춘다.
// 길 찾기만 보는 시험이라 윤의 감지는 calm()으로 끈다 (추격·은신·붙잡힘은 gchase2.js, ghide2.js에서 따로 시험).
const { chromium } = require('playwright');
const must = (ok, what) => { console.log(ok ? 'PASS' : 'FAIL', what); if (!ok) process.exitCode = 1; };
const steps = [
 ['주방 물길'],['단'],['찻상'],['연'],['무'],['단'],['찻상'],['찻상'],['찻상'],['단'],['단'],['무'],['찻상'],['연'],
 ['칠 호실'],['봉인지'],['두 찻잔'],['봉인병'],['칠 호실',[0]],
 ['연'],['단'],['칠 호실',[1,1]],['병풍'],['병풍'],['물독'],['주방 물길'],
 ['수레길'],['깨진 병'],['매표소'],['수레길'],['거래 장부'],['골목패',[0]],
 ['기둥의 흠집'],['종루'],['조수종'],['종루'],['소리',[1,0,0]],['소리',[0,0,1]],['수문'],
 ['서쪽 손잡이'],['소리'],['서쪽 손잡이'],['귀환선',[0]]];
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: { width: 320, height: 180 } });
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  const T = (f, a) => p.evaluate(f, a);
  const st = () => T(() => window.__t.st());
  const closeAll = async () => { for (let i = 0; i < 6; i++) { const s = await st(); if (!s.ui || s.btn.length !== 1 || s.ending || s.over) return s; await p.click('section button'); await p.waitForTimeout(250); } return st(); };
  await p.goto('http://localhost:8768/index.html'); await p.waitForTimeout(2000);
  await T(() => localStorage.clear()); await p.reload(); await p.waitForTimeout(3500);
  await p.click('section button'); await p.waitForTimeout(2000);
  let n = 0, caught = 0, walked = 0, stuckSteps = [];
  for (const [id, picks] of steps) {
    n++;
    let done = false, tries = 0;
    while (!done && tries < 3) {
      tries++;
      // 대상 둘레의 빈 자리들을 가까운 순으로 (순간이동 없음)
      const cands = await T(id => { const t = window.__t.targets().find(t => t.id === id), me = window.__t.me(), out = [];
        for (const r of [1.1, 1.5, 0.8, 1.9]) for (let i = 0; i < 24; i++) { const a = i * Math.PI / 12, x = t.x + r * Math.sin(a), z = t.z + r * Math.cos(a); if (!window.__t.blocked(x, z)) out.push({ x, z, d: Math.hypot(x - me.x, z - me.z) }); }
        return { t, c: out.sort((a, b) => a.d - b.d).slice(0, 8) }; }, id);
      for (const c of cands.c) {
        let last = null, still = 0, ok = false;
        for (let k = 0; k < 120; k++) {
          await T(() => window.__t.calm());
          const s = await st(); if (s.ui) break;
          const me = await T(() => window.__t.me());
          if (last) { const m = Math.hypot(me.x - last.x, me.z - last.z); walked += m; still = m < .02 ? still + 1 : 0; } last = me;
          if (still > 5) break;
          const d = Math.hypot(c.x - me.x, c.z - me.z);
          if (d < .35) { ok = true; break; }
          const wp = await T(([x, z]) => window.__t.route(x, z), [c.x, c.z]);
          if (!wp) break;
          await T(y => window.__t.face(y), Math.atan2(-(wp.x - me.x), -(wp.z - me.z)));
          await p.keyboard.down('w'); await p.waitForTimeout(250); await p.keyboard.up('w');
        }
        let s = await st();
        if (s.ui && s.h1 === '현관') { caught++; await closeAll(); break; }
        if (!ok) continue;
        const me = await T(() => window.__t.me());
        await T(y => window.__t.face(y), Math.atan2(-(cands.t.x - me.x), -(cands.t.z - me.z)));
        await p.waitForTimeout(600);
        if (await T(() => window.__t.near()) !== id) continue;
        await p.keyboard.press('e'); await p.waitForTimeout(400);
        for (const k of picks || []) { const bs = await p.$$('section button'); if (!bs[k]) break; await bs[k].click(); await p.waitForTimeout(400); }
        s = await closeAll();
        if (s.h1 === '현관') { caught++; await closeAll(); break; }
        done = true; break;
      }
    }
    const s = await st();
    if (!done) stuckSteps.push(n + ' ' + id);
    console.log('STEP', n, id, done ? 'ok' : 'FAIL', JSON.stringify({ notes: s.notes.length, lv: s.level, night: s.night, oil: s.oil, walked: +walked.toFixed(1) }));
    if (s.ending || s.over) break;
  }
  await p.screenshot({ path: '/home/user/test/walkall_end.png' });
  const s = await st();
  must(caught === 0, 'never caught (guard sensing off)');
  console.log('caught', caught, 'walked m', walked.toFixed(1), 'stuck', stuckSteps.join(', '));
  must(s.ending === true, 'reached the ending by walking');
  must(stuckSteps.length === 0, 'no step where walking could not reach the target');
  must(errs.length === 0, 'no page errors');
  await b.close();
})();
