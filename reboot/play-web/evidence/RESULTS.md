# 최종 회귀 검사 (2026-12-21, 소스 66eefa4 기준, 게임 코드 변경 없음)

준비: `node evidence/make-test-copy.cjs /tmp/gt3` 후 `/tmp/gt3`를 8768 포트로 띄우고 각 스크립트를 `node`로 실행. 헤드리스 Chromium(swiftshader).

| 검사 | 스크립트 | 결과 |
|---|---|---|
| 처음부터 엔딩까지 6지역 | gfull.js | 43단계 모두 OK, ending true, 붙잡힘 0, 오류 0 (`shots/full_end.jpg`) |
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
- gfull.js는 각 대상 옆으로 순간이동한 뒤 실제 E/버튼을 눌렀다. 지역 사이를 실제로 걸어서 이동한 것은 아니다.
- 무가 부엌 조리대 모서리에서 0.25~0.46m 거리로 지나간다. 몸 반경 밖이라 겹치지 않는다고 판단했지만, 넓은 소매 끝이 반경 밖으로 나오는지는 숫자로 확인하지 못했다.
