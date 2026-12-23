# 천등여관 · 블렌더 + 자바스크립트 판

민서 지시(2026-12-16 18:08 KST): 언리얼은 다시 요청할 때까지 전부 멈춤. 지금은 자바스크립트와 블렌더 기반으로만 만든다.

- 블렌더: 여관 건물·소품·인물 배치를 `tools/blender/build_inn.py`로 만들고 `web/assets/*.glb`로 내보낸다. (블렌더 자동화 스크립트는 블렌더가 파이썬만 받아서 파이썬)
- 게임: `web/` 안의 자바스크립트. 브라우저에서 실행. 3D 화면 도구는 three.js (민서 확인 중).
- 그대로 옮길 것: layout.md 배치, 인물 13명 리깅 모델, 1인칭 WASD·Shift·Ctrl·E·G, 낮밤(N), 밤 추격·숨기, 단계 잠금(stages.md), 단서 수첩·모순 찌르기·지목, Gemini 방별 소품(PR #26 댓글 7765013634).

## 진행 상황
- [x] 여관 건물 (블렌더) `tools/blender/build_inn.py` → `web/assets/inn.glb`, 충돌·등불·숨을 곳 `web/assets/inn.json`
- [x] 방별 소품 (Gemini 목록), 조사 물건
- [x] 1인칭 조작, 충돌, 계단
- [x] 인물 8명(연·윤·무·서리·단·묵·그을·결), 걷기·대화·인사, 인물끼리 대화
- [x] 낮밤(N), 밤 추격, 숨을 곳에서 웅크리면 안 보임
- [x] 추리: 단서·모순·대조·지목, 단계 잠금 3개 (자동 시험으로 처음부터 사건 해결까지 확인)
- [ ] 사계절 정령·소리 배치 (Gemini 답 기다림)

## 고치는 법
- 여관 모양: `build_inn.py` 고친 뒤 `blender -b --factory-startup --python tools/blender/build_inn.py`
- 이야기·대사·단서·위치: `web/data/story.json` (블렌더와 게임이 같이 읽음)
- 인물 그림 줄이기: `blender -b --factory-startup --python tools/blender/shrink_glb.py -- web/assets/chars`
- 화면 사진: docs/shots/web/
