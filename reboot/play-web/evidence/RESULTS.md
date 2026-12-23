# 최종 회귀 검사 (2026-12-21~23, 게임 코드 afdc8df)

준비: `node evidence/make-test-copy.cjs /tmp/gt3` 후 `/tmp/gt3`를 8768 포트로 띄우고 각 스크립트를 `node`로 실행. 헤드리스 Chromium(swiftshader).

| 검사 | 스크립트 | 결과 |
|---|---|---|
| 처음부터 엔딩까지 6지역 | gfull.js | 43단계 모두 OK, ending true, 붙잡힘 0, 오류 0 (`shots/full_end.jpg`) |
| 걸어서 처음~엔딩 | gwalkall.js | 순간이동 없이 W 키로만 6지역 43단계를 걸어서 끝까지 감(258m), 막힌 곳 0, 오류 0. 길 찾기만 보려고 윤의 감지는 껐다 (`shots/walkall_end.jpg`) |
| 옷과 가구 겹침 | gsleeve.js | 고치기 전: 무 점심 자리에서 소매가 기둥에 3.2cm. 고친 뒤(e8da336, a359fd1): 무·단·연·윤 모두 0cm, 모델 로딩을 8초 늦춰도 0cm |
| 고친 뒤 일과 | groutine2.js | 12자리 모두 도착해 멈춤 |
| 경비 감지 켠 채 걸어서 처음~엔딩 | gwalkguard.js | 순간이동·calm 없이 W·Ctrl·Shift·E만 씀. 1차: 엔딩 도착, 붙잡힘 1번, 오류 0 (`logs/walkguard_run1.log`). 2차: 밤 여관에서 7번 붙잡혀 25단계에서 등불 0 (`logs/walkguard_run2.log`). 밤 시작(23단계)부터: 엔딩 도착, 붙잡힘 1번 (`logs/walkguard_from23.log`). 두 판 모두 6단계 '단'(걸어 다니는 중)에게는 못 닿았지만 진행에는 필요 없었음 |
| 낮 추격 끝 (GPT PR #38) | gdayend.js | 오답 뒤 15초 만료·병풍 은신 모두 경고·추격·마지막 위치가 0으로 정리됨, 9/9 |
| 수첩 기록 | gfull.js | 단서를 조사할 때마다 수첩이 0→16개로 늘어남. 끝 직전 J로 연 수첩에 16개 모두 있음 (`shots/notebook.jpg`, 긴 목록은 상자 안에서 스크롤) |
| 증언 모순·지목 | gfull.js | 19단계 칠 호실 틀린 지목 → 등불 3→2, 진실 안 밝혀짐. 22단계 맞는 지목 → 수첩 기록 후 황혼으로 진행 |
| 저장 복구 | gsave.js | 이어하기 복원, 처음부터 누르면 저장 삭제 |
| 6지역 로드 | glevels.js | 모두 로드, 오류 0 (`shots/lvgrid.jpg`) |
| 하루 일과 | groutine.js | 연·단·무·윤이 아침/점심/저녁 자리에 도착 |
| 오답 → 낮 추격 | gchase2.js | 칠 호실 오답 → 등불 감소 → 윤이 걸어서 추격·붙잡음, 등불 0이면 저장 즉시 삭제 |
| 밤 은신 | ghide2.js | 병풍 앞 실제 E로 숨음, 20초 동안 안 잡힘. 나와서 윤 옆에서 움직이면 붙잡힘(등불 2→1, 저장도 1) (`shots/hide.jpg`, `shots/caught.jpg`) |
| 마지막 등불 오답 → 재시작 | grestart.js | 장터 골목패 오답 → 등불 0, 저장 삭제 → '마지막 등불' → 처음부터 → 첫 화면 '눈을 뜬다', 1지역·등불 3·수첩 0, 새로고침해도 이어하기 없음 (`shots/lastlamp.jpg`, `shots/restart.jpg`) |
| 의상 왜곡 | gshots.js, gwalk.js | 9장 + 걷기 장면, 늘어짐·찢어짐 안 보임 (`shots/shots_grid.jpg`, `shots/walk_grid.jpg`) |
| 인물 가구 뚫림 | gnpcclip.js | 낮 아침/점심/저녁 동안 걷는 연·단·무·윤 위치를 0.25초마다 확인. 몸 반경(0.24m) 안으로 가구가 들어온 순간 0번 |
| GPT test.cjs | (GPT 저장소 시험) | 6/6 PASS (66eefa4) |

## 미검증
- 경비 감지를 켠 자동 플레이는 2판 중 1판만 엔딩까지 갔다. 밤 여관에서 시작점 (0,7)이 윤의 순찰 끝이라 바로 옆으로 비켜야 하고, 자동 플레이는 사람보다 굼뜨다. 사람이 하기에 어려운지는 사람 플레이로만 판단할 수 있다.
