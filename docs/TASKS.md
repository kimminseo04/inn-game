# 다음 작업 · 담당 (2026-12-16 갱신)

## 지금 상태
- 엔진 UE 5.9, 브랜치 `claude/ue5-photoreal` (PR 예정). 민서 PC(Windows)에 UE 5.9, Visual Studio 2022 설치 완료, 첫 빌드 성공.
- 1장 「두 장의 배표」 사건 데이터, 여관 전체(16칸, 2층) 레이아웃, 3인칭, 다가가 E 대화, 수첩·단서 내밀기·지목·등불 3개 동작.
- 원화(docs/art)와 Blender 임시 모델(game/assets/models, tools/blender) 있음. Poly Haven CC0 재질 6종을 PC에 받음(RawTextures, 커밋 안 함).

## 할 일
- [ ] GPT — 이슈 #7 댓글 7756118747: 모델 검사, 캐릭터 14명 새 디자인 3면도(A포즈), 여관 내부 공간 설계(평면도·단면도·방별 이미지·layout.md)
- [ ] Claude — GPT 3면도 → hull.py → rig.py → UE (사진을 GPT 검사)
- [ ] Claude — GPT 공간 설계 그대로 InnLayout/InnInterior 다시 짜기
- [x] Claude — 뼈대+동작 5종, 속도별 동작 전환, NPC 돌아다니기 (102c25f)
- [x] Claude — 천장·들보, 벽지 색 조정 (61e8266)
- [ ] Claude — 재질 적용, 대사 넘기기 수정 확인 (PC 빌드)
- [ ] Claude — 사람 인물 5명(주인공, 소리, 연, 윤, 무) MetaHuman으로 실사 3D, 옷·색은 원화대로
- [ ] Claude — 여관 배경 전체를 Fab/Megascans 실사 스캔 모델로 교체, Lumen 조명
- [ ] GPT — 인물 10명 앞·옆·뒤 3면 그림, 5~9호실 소품 정면 그림 → `docs/art/turnaround/` (이슈 #7)
- [ ] Claude — 3면 그림으로 정령 손님 3D 조각 (Blender)
- [ ] Gemini — 저장소 접근 확인 (아직 연결 안 됨)

## 끝난 것
- [x] @claude 자동 호출 (구독 토큰, 무료) — 이슈 #2
- [x] Godot 임시판 (game/) — UE5로 대체됨
