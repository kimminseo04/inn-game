# GPT 판 그대로 실행 (reboot/play-web)

GPT가 만든 `reboot/play/index.html`(725624f)과 인물 `reboot/characters/cast/*.glb`를 그대로 쓴다. 바꾼 것은 실행 연결뿐이다.
- three.js 0.170.0을 jsDelivr 대신 `vendor/three/`에서 읽음 (같은 버전).
- 인물은 비공개 저장소 raw 주소 대신 `cast/`에서 읽음. 인물 모양·색·가면·동작은 그대로이고 Draco 압축만 풀었다 (gltf-transform).
- 미리보기 화면(claude 페이지)은 `.gltf.json`으로 받는다 (`EXT`만 다름).
게임 내용(맵·이야기·진행)은 손대지 않았다. GPT의 `node test.cjs` 6개 모두 통과.

## 저장·이어하기 (Claude, 2026-12-21)
- 패널을 닫을 때마다 장소·밤낮·수첩·찻잔·등불·빗장을 브라우저에 저장한다 (`inn042-save-v1`). 위치는 저장하지 않고 장소 시작점에서 이어간다. 엔딩에 닿으면 지운다.
- 첫 화면에 저장된 기록이 있으면 `이어하기 / 새로 시작`이 나온다. Esc → 처음부터는 저장을 지운다.
- 저장 코드는 story.js 부분 밖에 두었다 (GPT `test.cjs`의 일치 검사 통과). 시험: `node test.cjs` 6개 통과, `save-test.cjs` 통과.
