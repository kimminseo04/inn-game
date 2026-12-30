// 처음부터 엔딩까지 실제로 걸어서 플레이: 순간이동 없이 W 키로 걷는다. 길은 게임의 route()로 고르고, 시선(yaw)만 맞춘다.
// 경비 감지를 켠 채로 한다 (calm 없음). 밤 여관에서는 Ctrl로 웅크려 걷고, 윤이 가까이서 이쪽을 보면 그의 길에서 옆으로 비켜선다.
// 낮에 틀린 답으로 들키면 윤보다 먼저 닿는 숨을 곳(병풍, 빨래 바구니)에 숨었다가 나온다. 붙잡히면 그 횟수를 센다.
const { chromium } = require('playwright');
const must = (ok, what) => { console.log(ok ? 'PASS' : 'FAIL', what); if (!ok) process.exitCode = 1; };
const steps = [
 ['주방 물길'],['단'],['찻상'],['연'],['무'],['단'],['찻상'],['찻상'],['찻상'],['단'],['단'],['무'],['찻상'],['연'],
 ['칠 호실'],['봉인지'],['두 찻잔'],['봉인병'],['칠 호실',[0]],
 ['연'],['단'],['칠 호실',[1,1]],['병풍'],['병풍'],['물독'],['주방 물길'],
 ['수레길'],['깨진 병'],['매표소'],['수레길'],['거래 장부'],['골목패',[0]],
 ['기둥의 흠집'],['종루'],['조수종'],['종루'],['소리',[1,0,0]],['소리',[0,0,1]],['수문'],
 ['서쪽 손잡이'],['소리'],['서쪽 손잡이'],['귀환선',[0]]];
if (process.env.NOWRONG) steps.splice(18, 1);   // 19단계의 일부러 틀린 답을 빼고 끝까지 간다 (오답·낮 추격은 gdayend.js, gchase2.js에서 따로 시험)
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: { width: 320, height: 180 } });
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  const T = (f, a) => p.evaluate(f, a);
  const st = () => T(() => window.__t.st());
  const closeAll = async () => { for (let i = 0; i < 6; i++) { const s = await st(); if (!s.ui || s.btn.length !== 1 || s.ending || s.over) return s; await p.click('section button'); await p.waitForTimeout(250); } return st(); };
  await p.goto('http://localhost:8768/index.html'); await p.waitForTimeout(2000);
  const FROM = +(process.env.FROM || 1);
  if (FROM > 1) await T(day => localStorage.setItem('inn042-save-v1', JSON.stringify({ level: 0, night: !day, notes: (day ? ['연','무','단','봉인지','두 찻잔','봉인병'] : ['연','무','단','봉인지','두 찻잔','봉인병','연과 단','칠 호실']).map(k => [k, k]), tea: 3, oil: 3, unlocked: true })), !!process.env.DAY);   // DAY=1 FROM=19: 낮, 오답 직전 상태
  else await T(() => localStorage.clear());
  await p.reload(); await p.waitForTimeout(3500);
  await p.click('section button'); await p.waitForTimeout(800);
  { const mode = { easy: '쉬움', normal: '보통', hard: '어려움' }[process.env.MODE || 'normal'];   // 난이도 선택 창이 있으면 고른다 (GPT #42). 없는 옛 판은 그냥 넘어간다
    for (const want of [mode, '어려움으로 시작']) { const b = (await p.$$('section button')); for (const x of b) if ((await x.textContent()) === want) { await x.click(); await p.waitForTimeout(800); break; } } }
  if ((await st()).ui) { await p.click('section button'); await p.waitForTimeout(800); } await p.waitForTimeout(1200);
  let held = false, wHeld = false;
  let n = 0, caught = 0, walked = 0, stuckSteps = [], dodges = 0, hides = 0;
  // 들켰을 때: 병풍까지 걸어가 E로 숨고, 노출이 풀리면 다시 E로 나온다
  const hide = async () => {
    hides++; let run = false;
    const t = await T(() => { const me = window.__t.me(), q = window.__t.g(), d = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);   // 숨을 곳 둘(병풍, 빨래 바구니) 중 윤보다 내가 먼저 닿는 가까운 곳
      const c = window.__t.targets().filter(t => t.id === '병풍' || t.id === '빨래 바구니').sort((a, b) => d(a, me) - d(b, me));
      return c.find(t => d(t, me) < d(t, q)) || c[0]; });
    const me0 = await T(() => window.__t.me()), ring = []; for (const r of [1.1, 1.5]) for (let i = 0; i < 24; i++) { const a = i * Math.PI / 12; ring.push([t.x + r * Math.sin(a), t.z + r * Math.cos(a)]); }
    ring.sort((a, b) => Math.hypot(a[0] - me0.x, a[1] - me0.z) - Math.hypot(b[0] - me0.x, b[1] - me0.z));   // 내 쪽에 가까운 자리부터
    let inE = false;
    for (const [x, z] of ring) {
      if (await T(([x, z]) => window.__t.blocked(x, z), [x, z])) continue;
      for (let k = 0; k < 200; k++) { const s = await st(); if (s.ui) { if (run) { run = false; await p.keyboard.up('w'); await p.keyboard.up('Shift'); } if (s.h1 === '현관') { caught++; await closeAll(); } return; }
        const me = await T(() => window.__t.me()); if (Math.hypot(t.x - me.x, t.z - me.z) < 2.5) { await T(y => window.__t.face(y), Math.atan2(-(t.x - me.x), -(t.z - me.z))); const nn = await T(() => window.__t.near()); if (process.env.DEBUG) console.log('  try E', t.id, 'd', Math.hypot(t.x - me.x, t.z - me.z).toFixed(2), 'near', nn); if (nn === t.id) { inE = true; break; } }   // E가 닿으면 바로 숨는다
        if (process.env.DEBUG) { const q = await T(() => window.__t.g()); console.log('  hide me', me.x.toFixed(1), me.z.toFixed(1), 'yun', q.x.toFixed(1), q.z.toFixed(1), 'chase', q.chase, 'exp', s.exposed); } if (Math.hypot(x - me.x, z - me.z) < .35) break;
        const wp = await T(([x, z]) => window.__t.route(x, z), [x, z]); if (!wp) break;
        await T(y => window.__t.face(y), Math.atan2(-(wp.x - me.x), -(wp.z - me.z))); if (!run) { run = true; await p.keyboard.down('Shift'); await p.keyboard.down('w'); } await p.waitForTimeout(60); }   // 달리기 키를 계속 누른 채 방향만 바꾼다 (윤 3.4m/s < 달리기 4m/s)
      if (run) { run = false; await p.keyboard.up('w'); await p.keyboard.up('Shift'); }
      if (!inE) { const me = await T(() => window.__t.me()); await T(y => window.__t.face(y), Math.atan2(-(t.x - me.x), -(t.z - me.z))); await p.waitForTimeout(400); }
      if (await T(() => window.__t.near()) !== t.id) { inE = false; continue; }
      await p.keyboard.press('e'); await p.waitForTimeout(400); if (process.env.DEBUG) { const q = await T(() => window.__t.g()), s2 = await st(); console.log('  hid at', t.id, 'yun', q.x.toFixed(1), q.z.toFixed(1), 'hidden', s2.hidden, 'h1', s2.h1, 'exp', s2.exposed, 'oil', s2.oil); } await closeAll();
      await p.waitForTimeout(1500); await p.keyboard.press('e'); await p.waitForTimeout(400); await closeAll(); return; }
  };
  for (const [id, picks] of steps) {
    n++; if (n < FROM) continue;
    let done = false, tries = 0;
    while (!done && tries < 6) {
      tries++;
      // 대상 둘레의 빈 자리들을 가까운 순으로 (순간이동 없음)
      const cands = await T(id => { const t = window.__t.targets().find(t => t.id === id), me = window.__t.me(), out = [];
        for (const r of [1.1, 1.5, 0.8, 1.9]) for (let i = 0; i < 24; i++) { const a = i * Math.PI / 12, x = t.x + r * Math.sin(a), z = t.z + r * Math.cos(a); if (!window.__t.blocked(x, z)) out.push({ x, z, d: Math.hypot(x - me.x, z - me.z) }); }
        return { t, c: out.sort((a, b) => a.d - b.d).slice(0, 8) }; }, id);
      for (const c of cands.c) {
        let last = null, still = 0, ok = false;
        for (let k = 0; k < 120; k++) {
          const s = await st(); if (s.ui) { if (held) { held = false; await p.keyboard.up('Control'); } break; }
          const me = await T(() => window.__t.me());
          if (last) { const m = Math.hypot(me.x - last.x, me.z - last.z); walked += m; still = m < .02 ? still + 1 : 0; } last = me;
          if (still > 12) break;
          const d = Math.hypot(c.x - me.x, c.z - me.z);
          if (d < .35) { ok = true; break; }
          const lv0n = s.level === 0 && s.night;
          if (s.level === 0 && s.exposed > 0 && id !== '병풍' && id !== '빨래 바구니') { await hide(); last = null; continue; }
          let wp = await T(([x, z]) => window.__t.route(x, z), [c.x, c.z]);
          if (!wp) break;
          if (lv0n && !held) { held = true; await p.keyboard.down('Control'); } else if (!lv0n && held) { held = false; await p.keyboard.up('Control'); }   // 밤 여관에서는 계속 웅크린다. 창이 열리면 게임이 키를 놓으므로 매번 다시 누른다
          let wait = false;
          if (lv0n) { const q = await T(() => window.__t.g()), sh = Math.sin(q.h), ch = Math.cos(q.h);
            const zone = (x, z) => { const dx = x - q.x, dz = z - q.z, fwd = dx * sh + dz * ch, lat = dx * ch - dz * sh; return { fwd, lat, d: Math.hypot(dx, dz), bad: (fwd > -1 && fwd < 9 && Math.abs(lat) < 3.4) || Math.hypot(dx, dz) < 3.4 }; };
            const here = zone(me.x, me.z), next = zone(me.x + (wp.x - me.x) * .5, me.z + (wp.z - me.z) * .5);
            if (here.bad) {   // 윤의 앞길에 있으면 옆으로 비켜선다 (벽이면 반대쪽)
              const cl = (c.x - q.x) * ch - (c.z - q.z) * sh; let side = Math.abs(here.lat) > .8 ? Math.sign(here.lat) : (cl >= 0 ? 1 : -1);
              const step = sd => ({ x: me.x + sd * ch * 1.2, z: me.z - sd * sh * 1.2 });
              const free = async (sd, k) => !(await T(([x, z]) => window.__t.blocked(x, z), [me.x + sd * ch * k, me.z - sd * sh * k]));
              let k = 1.2; if (!(await free(side, 1.2))) { if (await free(side, .5)) k = .5; else side = -side; }   // 가려는 쪽이 조금이라도 열려 있으면 그쪽으로
              wp = { x: me.x + side * ch * k, z: me.z - side * sh * k }; dodges++;
            } else if (next.bad) wait = true;   // 가려는 길이 윤의 앞길이면 그가 지나갈 때까지 웅크려 기다린다
          }
          if (process.env.DEBUG && lv0n) { const q = await T(() => window.__t.g()); console.log('  t', me.x.toFixed(1), me.z.toFixed(1), 'yun', q.x.toFixed(1), q.z.toFixed(1), q.h.toFixed(2), 'al', q.alarm, wait ? 'WAIT' : 'go', wp.x.toFixed(1), wp.z.toFixed(1), 'cand', c.x.toFixed(1), c.z.toFixed(1)); }
          if (wait) { if (wHeld) { wHeld = false; await p.keyboard.up('w'); } await p.waitForTimeout(300); still = 0; continue; }
          await T(y => window.__t.face(y), Math.atan2(-(wp.x - me.x), -(wp.z - me.z)));
          if (!wHeld) { wHeld = true; await p.keyboard.down('w'); } await p.waitForTimeout(150);   // 사람처럼 W를 누른 채 방향만 바꾼다
        }
        if (wHeld) { wHeld = false; await p.keyboard.up('w'); }
        let s = await st();
        if (s.ui && s.h1 === '현관') { caught++; await closeAll(); break; }
        if (!ok) continue;
        const me = await T(() => window.__t.me());
        await T(y => window.__t.face(y), Math.atan2(-(cands.t.x - me.x), -(cands.t.z - me.z)));
        await p.waitForTimeout(600);
        if (await T(() => window.__t.near()) !== id) continue;
        await p.keyboard.press('e'); await p.waitForTimeout(400);
        for (const k of picks || []) { const bs = await p.$$('section button'); if (!bs[k]) break; await bs[k].click(); await p.waitForTimeout(400); }
        s = await closeAll(); if (held) { held = false; await p.keyboard.up('Control'); }
        if (s.h1 === '현관') { caught++; await closeAll(); if (held) { held = false; await p.keyboard.up('Control'); } break; }
        if (s.level === 0 && !s.night && s.exposed > 0) await hide();   // 틀린 답 창을 닫자마자 숨으러 뛴다 (사람처럼 바로 반응)
        done = true; break;
      }
    }
    const s = await st();
    if (!done) stuckSteps.push(n + ' ' + id);
    console.log('STEP', n, id, done ? 'ok' : 'FAIL', JSON.stringify({ notes: s.notes.length, lv: s.level, night: s.night, oil: s.oil, walked: +walked.toFixed(1) }));
    if (s.ending || s.over) break;
  }
  await p.screenshot({ path: '/home/user/test/walkguard_end.png' });
  const s = await st();
  must(caught < 3, 'caught fewer than 3 times (lamps left)');
  console.log('dodges', dodges, 'hides', hides, 'caught', caught, 'walked m', walked.toFixed(1), 'stuck', stuckSteps.join(', '));
  must(s.ending === true, 'reached the ending by walking');
  must(stuckSteps.length === 0, 'no step where walking could not reach the target');
  must(errs.length === 0, 'no page errors');
  await b.close();
})();
