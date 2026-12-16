# 새 채팅에 복사할 인계 프롬프트 (2026-12-15 갱신)

천등여관 게임 개발을 이어가 줘. https://github.com/kimminseo04/inn-game 에서 담당 AI 지침(AGENTS.md / CLAUDE.md / GEMINI.md)과 docs/DECISIONS.md, docs/TASKS.md, 열린 PR을 먼저 확인해. 저장소를 다시 만들지 마.

- 게임: 기억을 잃은 주인공이 정령 온천 여관에서 동생 소리의 배표가 바뀐 사건을 추리하는 3인칭 3D 게임. Steam 먼저.
- 엔진: UE 5.9 (최종). 목표는 GTA6 같은 실사 그래픽. 인물 디자인과 색은 docs/art 원화 그대로, 절대 바꾸지 않음.
- 진행: `claude/ue5-photoreal` 브랜치. 민서 PC에서 빌드 성공. 다음은 MetaHuman 인물, Fab 실사 배경, Lumen 조명 (docs/TASKS.md).
- 민서 PC에서 빌드·실행 (Windows, 엔진 경로 C:\Users\sogum\Epic Games\UE_5.9, 게임 폴더 C:\Users\sogum\Games\inn-game):
  1. `git pull` (브랜치 claude/ue5-photoreal)
  2. 빌드: `& "C:\Users\sogum\Epic Games\UE_5.9\Engine\Build\BatchFiles\Build.bat" InnGameEditor Win64 Development -Project="C:\Users\sogum\Games\inn-game\InnGame.uproject" -WaitMutex -NoHotReload`
  3. 모델·재질 가져오기: `UnrealEditor-Cmd.exe InnGame.uproject -run=pythonscript -AllowCommandletRendering -script="Tools/ue/import_models.py"` 그리고 `.../make_materials.py`
  4. 실행: `UnrealEditor.exe InnGame.uproject -game -windowed -ResX=1600 -ResY=900`
- 확인됨(2026-12-15): 실사 나무 재질 보임, 인물 옆 두께 OK, WASD OK. 스크린샷 docs/shots/ue5/.
- 조작감(민서: 너무 빠름) 수정: 걷기 210, Shift 달리기 420, 느린 가속, 마우스 감도 0.8, 소품·등불도 카메라 충돌, 카메라 지연. 재확인 필요.
- GPT 피드백(2026-12-16) 1차 반영: 벽 아래 짙은 나무 판벽 + 위 붉은 잔무늬 벽지(MI_Wallpaper, RawTextures/Wallpaper), 누런 색 줄임(색온도 7200, 등불 색), 등불 그림자, 볼류메트릭 안개, 소품 체크무늬 제거(M_InnColor). 지붕·처마·외관은 아직.
- 인물: 지금은 뼈대 없는 고정 모델. GPT가 골격 모델을 만들면 UE5 Manny 골격(FBX) 기준으로 교체 (이슈 #7 규격).
- 미해결: 카메라 위아래 각도 제한 추가함(재확인 필요), 대사 넘기기 재확인, 욕탕·2층 미확인. 인물은 원화를 앞에서만 투영한 임시 모델이라 옆·뒤가 늘어짐 → MetaHuman/조각 모델로 교체 예정.
- 역할: GPT·Gemini는 기획·디자인·이미지, Claude는 코딩. 유료 API 요금 금지. 토큰 절약. 민서에게는 검토·허락이 필요한 것만 가져간다.
- 추리 규칙: 틀렸을 때 정답이나 힌트를 절대 알려 주지 않는다.

먼저 docs/HANDOVER.md, docs/DECISIONS.md, docs/TASKS.md와 열린 PR을 확인한다. 한 작업에 담당자 한 명을 두고 각자 전용 브랜치에서 변경한 뒤 main으로 PR을 연다. 변경 범위와 검증 결과를 남기고 다른 담당자가 검토한다. 비밀키와 개인 대화는 커밋하지 않는다.

대화 한도가 가까워지는 징후가 보이면 먼저 알리고 같은 답변에 복사 가능한 한국어 인계 프롬프트를 제공한다. 긴 작업 전과 주요 단계 종료 시에도 갱신한다. 확정 사항과 제안, 변경 내역, 파일 경로와 PR, 검증 결과, 미해결 문제, 다음 단계와 이 인계 규칙을 포함한다.
