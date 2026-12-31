// 막힐 때 힌트 3개: 수첩(J)에서 쓰면 ◇가 45초 가리키고, 문답에서는 단계 힌트를 연다. 한 판에 3번, 저장된다. 쉬움은 원래처럼 무제한
const { chromium } = require('playwright');
const must = (ok, what) => { console.log(ok ? 'PASS' : 'FAIL', what); if (!ok) process.exitCode = 1; };
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: { width: 640, height: 360 } });
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  const T = (f, a) => p.evaluate(f, a), st = () => T(() => window.__t.st());
  const click = async label => { for (const x of await p.$$('section button')) if ((await x.textContent()).startsWith(label)) { await x.click(); await p.waitForTimeout(500); return true; } return false; };
  const saveHint = () => T(() => JSON.parse(localStorage.getItem('inn042-save-v1') || 'null')?.hint);
  await p.goto('http://localhost:8768/index.html'); await p.waitForTimeout(1500); await T(() => localStorage.clear());
  await p.reload(); await p.waitForTimeout(3500);
  await click('눈을 뜬다'); await click('보통'); if ((await st()).ui) await click('계속');
  must((await st()).oil === 3, 'normal new game');
  await p.keyboard.press('j'); await p.waitForTimeout(400);
  let s = await st(); must(s.btn.includes('힌트 쓰기 · 남은 3'), 'notebook offers 3 hints: ' + s.btn);
  await click('힌트 쓰기'); s = await st(); const body = await p.textContent('section p');
  must(s.h1 === '힌트' && /살펴볼 것　\S/.test(body) && body.includes('남은 힌트 2'), 'hint names the next thing to look at: ' + body.split('\n').join(' / '));
  await click('계속'); await p.waitForTimeout(800);
  const glow = async () => T(() => !document.querySelector('#clueGlow').hidden || document.querySelector('#focus').style.color !== '');
  let seen = false; for (let i = 0; i < 24 && !seen; i++) { await T(i => window.__t.face(i * Math.PI / 12), i); await p.waitForTimeout(250); seen = await glow(); }
  must(seen, '◇ points at it while the hint lasts');
  must(await saveHint() === 2, 'hint count saved');
  await p.reload(); await p.waitForTimeout(3500); await click('이어하기'); if ((await st()).ui) await click('계속');
  await p.keyboard.press('j'); await p.waitForTimeout(400); s = await st();
  must(s.btn.includes('힌트 쓰기 · 남은 2'), 'hint count survives reload');
  await click('힌트 쓰기'); await click('계속'); await p.keyboard.press('j'); await p.waitForTimeout(400); await click('힌트 쓰기'); await click('계속');
  await p.keyboard.press('j'); await p.waitForTimeout(400); s = await st();
  must(s.btn.includes('힌트 없음') && !s.btn.some(x => x.startsWith('힌트 쓰기')), 'no more hints after 3: ' + s.btn); await click('계속');
  // 문답 힌트: 칠 호실 앞에서 보통, 남은 힌트 1
  await T(() => localStorage.setItem('inn042-save-v1', JSON.stringify({ level: 0, night: false, notes: ['연','무','단','봉인지','두 찻잔','봉인병'].map(k => [k, k]), tea: 3, oil: 3, unlocked: true, difficulty: 'normal', hint: 1 })));
  await p.reload(); await p.waitForTimeout(3500); await click('이어하기'); if ((await st()).ui) await click('계속');
  const door = await T(() => window.__t.targets().find(t => t.id === '칠 호실'));
  let ok = false;
  for (const [dx, dz] of [[-1.2, 0], [0, 1.2], [-1, 1], [1.2, 0], [0, -1.2], [-0.9, -0.9], [0.9, 0.9]]) {
    if (await T(([x, z]) => window.__t.blocked(x, z), [door.x + dx, door.z + dz])) continue;
    await T(([x, z]) => window.__t.go(x, z, 0), [door.x + dx, door.z + dz]); await T(y => window.__t.face(y), Math.atan2(dx, dz)); await p.waitForTimeout(500);
    if (await T(() => window.__t.near()) === '칠 호실') { ok = true; break; }
  }
  must(ok, 'stood where E reaches 칠 호실');
  await p.keyboard.press('e'); await p.waitForTimeout(500); s = await st();
  must(s.btn.includes('수첩 힌트 · 남은 1'), 'quiz offers a hint (1 left): ' + s.btn);
  await click('수첩 힌트'); s = await st(); const q = await p.textContent('section p');
  must(q.includes('힌트 1 ·') && !s.btn.some(x => x.startsWith('힌트 한 단계 더')), 'quiz hint opened, none left: ' + s.btn);
  must(await saveHint() === 0, 'quiz hint used up and saved');
  must(s.oil === 3, 'using a hint costs no lamp');
  await click('물러서기'); await p.keyboard.press('e'); await p.waitForTimeout(500);
  must((await p.textContent('section p')).includes('힌트 1 ·') && await saveHint() === 0, 'reopening the quiz shows the opened hint again for free');
  await click('물러서기');
  await p.keyboard.press('j'); await p.waitForTimeout(400); await p.keyboard.press('Escape'); await p.waitForTimeout(400);
  must(!(await st()).ui, 'Esc closes the notebook even with a hint button');
  // 쉬움: 수첩 힌트 버튼 없음, 문답 힌트는 무제한
  await T(() => localStorage.setItem('inn042-save-v1', JSON.stringify({ level: 0, night: false, notes: [['연', 'x']], tea: 3, oil: 5, unlocked: true, difficulty: 'easy', hint: 0 })));
  await p.reload(); await p.waitForTimeout(3500); await click('이어하기'); if ((await st()).ui) await click('계속');
  await p.keyboard.press('j'); await p.waitForTimeout(400); s = await st();
  must(!s.btn.some(x => x.startsWith('힌트')), 'easy notebook has no limited hint button: ' + s.btn);
  must(errs.length === 0, 'no page errors ' + errs.slice(0, 2));
  await b.close();
})();
