# 새 채팅에 복사할 인계 프롬프트 (2026-12-16 갱신)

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
- 민서 지시(2026-12-16): ◆ 1인칭으로 변경, 주인공은 손·팔만 (DECISIONS). 컨셉 확정(12:13), 챕터 없이 끊김 없이 이어짐, 구현 재개. ★ 공포 추리, 낮(일상·요괴 친절)과 밤(공포·요괴가 쫓아옴)이 계속 번갈아 옴: InnDayNight + InnMotion::Hunt, Ctrl 웅크리기 (DECISIONS). ⓪ GTA처럼 여관 안 자유 플레이, 캐릭터끼리·주인공과 상호작용 (DECISIONS). ① 이미지·디자인(캐릭터, 여관 내부 공간 설계)은 전부 GPT가 만들고 Claude는 그대로 구현. ② 판을 부풀린 모델 금지, 앞·옆·뒤가 있는 진짜 3D. ③ 새 모델은 만들 때마다 사진을 GPT에게 검사받기. ④ 캐릭터는 자유롭게 움직여야 함(뼈대, 걷기·돌기·멈추기·인사·말하기, NPC도 돌아다님, 표정은 GPT 리깅 모델 단계). ⑤ 여관은 방 상자 연결 금지: 여러 층 뚫린 큰 홀, 난간 복도, 큰 계단, 칸막이 욕탕, 보일러실, 주방, 연회장, 기둥·처마·등불·미닫이. 센과 치히로는 분위기만, 공간·캐릭터는 오리지널. GPT 요청: 이슈 #7 댓글 7756118747.
- 뼈대: tools/blender/rig.py → `<name>_rig.glb` (UE 마네킹 뼈 이름 21개 + Idle/Walk/Run/Greet/Talk). Tools/ue/import_models.py가 /Game/Rigs/<name>/SK + 동작으로 가져옴. InnMotion이 속도에 맞춰 서기/걷기/뛰기 전환, 말 걸면 Greet/Talk, NPC는 제자리 주변을 걷다 쉬고 주인공이 오면 멈춰 바라봄.
- 3면도 → 3D: tools/blender/hull.py (앞·옆·뒤 실루엣 교차 + 면마다 맞는 그림 투영). GPT 3면도(docs/art/turnaround/<name>_front/side/back.png)가 오면: hull.py → rig.py → import_models.py.
- PC 그래픽: Intel Iris Xe라 SM6(나나이트·버추얼 섀도) 불가, SM5로 정상 실행. 하드웨어 한계.
- 미해결: 카메라 위아래 각도 제한 추가함(재확인 필요), 대사 넘기기 재확인, 욕탕·2층 미확인. 인물은 원화를 앞에서만 투영한 임시 모델이라 옆·뒤가 늘어짐 → MetaHuman/조각 모델로 교체 예정.
- 역할: GPT·Gemini는 기획·디자인·이미지, Claude는 코딩. 유료 API 요금 금지. 토큰 절약. 민서에게는 검토·허락이 필요한 것만 가져간다.
- 추리 규칙: 틀렸을 때 정답이나 힌트를 절대 알려 주지 않는다.

먼저 docs/HANDOVER.md, docs/DECISIONS.md, docs/TASKS.md와 열린 PR을 확인한다. 한 작업에 담당자 한 명을 두고 각자 전용 브랜치에서 변경한 뒤 main으로 PR을 연다. 변경 범위와 검증 결과를 남기고 다른 담당자가 검토한다. 비밀키와 개인 대화는 커밋하지 않는다.

대화 한도가 가까워지는 징후가 보이면 먼저 알리고 같은 답변에 복사 가능한 한국어 인계 프롬프트를 제공한다. 긴 작업 전과 주요 단계 종료 시에도 갱신한다. 확정 사항과 제안, 변경 내역, 파일 경로와 PR, 검증 결과, 미해결 문제, 다음 단계와 이 인계 규칙을 포함한다.

## 2026-12-16 12:59 · GPT 한도 → Gemini가 이어받음
- GPT가 이슈 #7에서 맡고 있던 일을 Gemini가 이어받는다. 민서 PC의 Gemini CLI(무료 로그인)로 문서를 만들어 `gemini/design` 브랜치에 올린다. 대상: docs/design/stages.md, world_flow.md, free_play.md, night_rules.md, docs/art/interior/layout.md.
- 그림(캐릭터 3면도, 손·팔, 낮밤 로비, 요괴 밤 모습, 평면도 그림)은 GitHub에서 자동으로 만들 수 없다. 민서가 Gemini 앱에서 만들어 이 채팅에 올리면 Claude가 docs/art/에 넣는다.
- GPT가 돌아오면: gemini/design 문서를 검토하고(다른 의견은 이슈 #7에 남김), 그림 요청 중 남은 것을 이어서 한다.
- Claude 진행: NPC 동작 수정 + F3 성능 표시는 PR #32 (claude/npc-motion-fix → claude/ue5-photoreal), 추리 단계 잠금은 InnStory/AInnGate.

## 2026-12-16 오후 (Claude)
- Gemini 앱(PC, 구독)으로 그림 생성: 소리 3면도, 손·팔 시트, 로비 낮/밤 → gemini/design 브랜치 docs/art/.
- 소리 진짜 3D 모델: tools/blender/hull.py(타원 단면, Gemini 검토 반영) → rig.py → UE 임포트 오류 0.
- InnStory::Stages = docs/design/stages.md 8단계. 1단계 Witness = 연의 지시(연에게 말 걸면 얻음), 옛 목격담은 Sighting.
- 다음: layout.md대로 InnLayout 재구성(중앙 홀·발코니·대계단·지하 온천/보일러실·주방·연회장), 2단계 지하 철문 게이트.
- 여관 배치를 layout.md대로 다시 만듦(InnLayout::DefaultInn, PlanScale 1, X=북 Y=동 cm): 현관-로비(2층까지 트임, 대계단)-대욕장/연회장/주방, 2층 발코니+5~9호실, 지하 보일러실(주방 계단). 잠금 3개: 대계단(1단계), 지하 철문(2단계), 주방 뒷문(3단계).
