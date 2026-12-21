# GPT 판 그대로 실행 (reboot/play-web)

GPT가 만든 `reboot/play/index.html`(725624f)과 인물 `reboot/characters/cast/*.glb`를 그대로 쓴다. 바꾼 것은 실행 연결뿐이다.
- three.js 0.170.0을 jsDelivr 대신 `vendor/three/`에서 읽음 (같은 버전).
- 인물은 비공개 저장소 raw 주소 대신 `cast/`에서 읽음. 인물 모양·색·가면·동작은 그대로이고 Draco 압축만 풀었다 (gltf-transform).
- 미리보기 화면(claude 페이지)은 `.gltf.json`으로 받는다 (`EXT`만 다름).
게임 내용(맵·이야기·진행)은 손대지 않았다. GPT의 `node test.cjs` 6개 모두 통과.
