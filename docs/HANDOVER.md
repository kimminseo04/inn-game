# 새 채팅에 복사할 인계 프롬프트

공주님과 천등여관 게임 개발을 이어가 줘. https://github.com/kimminseo04/inn-game 의 main에서 담당 AI 지침과 docs/PROJECT_STATUS.md, DECISIONS.md, TASKS.md, CHANGELOG.md, GAME_DESIGN.md, ART_DIRECTION.md를 읽고 최신 변경과 열린 PR을 확인해. 비공개 저장소와 초기 문서를 준비했고 실사 영상 같은 그래픽이 목표야. 한옥과 호수, 고래, UE5는 제안이고 시점과 장르도 미정이야. 게임 빌드는 아직 검증하지 않았어. Claude는 PR #1에서 저장소 접근과 PR·검토 흐름을 확인했고 @claude 자동 호출을 켰고 이슈 #2에서 실행 성공을 확인했어. 유료 API 키 없이 구독 토큰으로 돌아(docs/AUTOMATION.md). Gemini와 GPT의 접근과 자동 호출은 아직이야. Gemini 접근을 확인하고 운영과 탐험 중 핵심 플레이를 구체화해. 기존 저장소를 다시 만들지 마.

먼저 docs/HANDOVER.md, docs/DECISIONS.md, docs/TASKS.md와 열린 PR을 확인한다. 한 작업에 담당자 한 명을 두고 각자 전용 브랜치에서 변경한 뒤 main으로 PR을 연다. 변경 범위와 검증 결과를 남기고 다른 담당자가 검토한다. 비밀키와 개인 대화는 커밋하지 않는다.

대화 한도가 가까워지는 징후가 보이면 먼저 알리고 같은 답변에 복사 가능한 한국어 인계 프롬프트를 제공한다. 긴 작업 전과 주요 단계 종료 시에도 갱신한다. 확정 사항과 제안, 변경 내역, 파일 경로와 PR, 검증 결과, 미해결 문제, 다음 단계와 이 인계 규칙을 포함한다.

## 2026-12-16 18:30 KST · 블렌더 + 자바스크립트 판 (Claude, PR #35)
- 민서 지시: 언리얼은 다시 요청할 때까지 전부 정지. 자바스크립트 + 블렌더만. 다른 코드·도구는 민서에게 먼저 묻기 (three.js 사용 확인 중).
- AI끼리 직접 협업: 민서에게 전달을 부탁하지 않는다. Claude가 PR 댓글로 @codex(GPT)·@gemini를 부르고 답을 반영한다. 진행 상황 = PR #35 첫 댓글.
- 구조: `tools/blender/build_inn.py`(여관·소품, 블렌더) → `web/assets/inn.glb` + `inn.json`(충돌·등불·숨을 곳). 이야기 데이터 `web/data/story.json`. 게임 `web/js/*.js`(three.js 0.187, `web/vendor/`).
- 플레이: claude 페이지 https://claude.ai/artifact/FAWhqrceiXnPo5Sv83q2Jo (glb는 못 올려서 `tools/blender/glb_to_json.py`로 .gltf.json 변환본을 올림).
- 확인: 처음부터 사건 해결까지 자동 시험 통과(단서 9개, 잠금 2개 열림, 틀린 지목 = 등불 하나만 꺼짐). 화면 사진 docs/shots/web/.
- 반영됨: 사계절 정령 4명(봄=현관, 여름=대욕장, 가을=연회장, 겨울=보일러실, 소리는 여관 밖), 3단계 단서 야간 근무표(NightSchedule, 지하 보일러실, 밤에만) → 주방 뒷문 열림 → 툇마루 + 4단계 금줄.
- AI 부르기: GPT는 `@codex review <요청>` (일반 `@codex`는 GPT 쪽 권한 오류로 멈춤), Gemini는 `@gemini <요청>`.
- UE판: 민서 지시로 전부 정지. UE 빌드 오류는 다시 요청받기 전까지 손대지 않는다.
- 2026-12-16 21:45 KST: 1~8단계 전부 이어서 플레이 가능 (Gemini `docs/design/stages.md` + PR #35 댓글 수치). 4 툇마루→물길→빈 매표소, 5 목소리 장터(가짜 목소리 = 등불 -1, 장부 017 대조), 6 수몰 마을(밤 물 +40cm, 둑길), 7 종루 3층(계단 48, 추락 함정, 소리 재회), 8 수문 제어실→마른 길 계단→선착장, 레버 = 엔딩. 윤 지목 성공은 엔딩이 아니라 "1부 사건 해결" 막간. 수첩은 ← → 쪽 넘기기.
- 임시: 거북 경비·만물상 요괴 모델 없음(디자인 이미지 필요), 4~8단계 공간은 회색 상자 수준(소품 적음).
- 2026-12-17 12:00 KST (민서: "진짜 3D·질감·움직임·벽 깨짐·탕/인물에 갇힘 고쳐", "임시로 만들지 마"): 벽 깜빡임(겹친 면 순서), 소품 질감·요철(노멀맵), 둥근 소품은 회전체, 장롱·상자 테두리. 탕 턱 낮춤, 인물과 겹치면 밀어냄. 인물 13명 `tools/blender/hull2.py`(GPT `origin/gpt/turnaround-12-review` + 소리 `origin/gemini/design` 3면도 → 매끈한 몸, 4방향 그림 한 장으로 굽기) + `tools/blender/rig2.py`(팔 내리기, 무릎 굽혀 걷기, 긴 옷은 골반 따라감). `npc.js`는 키에 맞춰 걷기 재생 속도. 시험: 1~8단계·탕 탈출·인물 겹침·밤 대화·벽 통과 전부 통과.
- 남은 한계: 3면도 그림끼리 비율이 조금 달라 얼굴 아래쪽에 옅은 줄이 남을 수 있음(그림 쪽 문제). 거북 경비·만물상 모델 없음.
- 2026-12-21 (민서: "A로 진행. 이야기·이름·역할·맵·진행은 그대로, GPT 3D 인물과 관절만 가져와 기존 설정에 맞게. 찢어짐·늘어짐·관절 꺾임 전부 검증"): hull2 인물(민서가 "종이인형에 솜" 이라 거절) → GPT `gpt/reboot-character-rigs`(725624f) 모델 + 56뼈. `tools/blender/gpt_adapt.py` + `gpt_roles.json`: 가면 빼고 옛 판(6cd72ca) 얼굴·눈 붙이기, 설정에 없는 머리 소품 빼기(여우 귀·뿔·삿갓), 봄=사슴뿔(GPT 윤에게서), 가을=꽃관(GPT 단에게서), 옷·머리·살 색을 기존 3면도 색으로, 6만 삼각형, 동작 5개(GPT 서기·걷기·인사 + 뛰기·대화는 GPT 걷기·서기에서 만듦), 자락 가중치 고침(다리 사이 천·정강이 따라가던 자락), 디딘 발이 일정 속도로 가게 걷기 시간 다시 매김. 걷기·뛰기 기준 속도는 GLB scene extras(walkV/runV) → `npc.js`가 읽음.
- 짝: 연←Yeon, 윤←Guest, 무←Ferryman, 소리←Sori, 단←Dan, 그을←Mu, 서리←Otter, 묵←Villager, 결←Lodger, 봄←Spring, 여름←Watch, 가을←Ringer, 겨울←Peddler. 실행: `blender -b --factory-startup --python tools/blender/gpt_adapt.py -- <최신 glb 폴더> <6cd72ca glb 폴더> web/assets/chars`.
- 검증: `tools/blender/gpt_check.py` → `docs/art/gpt_adapt/check.json`. 13명×5동작 모든 장면: 무릎·팔꿈치 거꾸로 꺾임 0, 발 미끄러짐 0.2~1.3 cm, 반복 끊김 0. 5 mm 넘게 늘어난 변: GPT 원본 대비 서기 2009→66, 걷기 17271→4188, 뛰기 24187→6395 (남은 곳 = 무릎 접히는 안쪽·트임 안감, 사진에서는 안 보임). 여름 정령 각반 위 작은 바지 조각은 GPT 원본에도 있음.
- 다음: 남은 무릎 안쪽 접힘, 거북 경비·만물상 모델(디자인 필요).

### 2026-12-21 11:32 KST · GPT 검토 6건 반영 (746497e)
- PC Codex 4건(바지/치마 구분, putw 무게 정리, 걷기 속도 측정, 추격 속도) + Codex 봇 2건(막간 뒤 대화 종료, 움직인 NPC 대화 거리) 고침.
- 게임 자동 시험 전부 통과. Codex 재검토: 큰 문제 없음 (댓글 7899682796). 플레이 페이지 갱신.

### 2026-12-21 12:16 KST · 최종 기준판 확정
- 민서 확정: GPT 판(`reboot/play`, 725624f)을 최종 기준으로 한다. 실행본 `reboot/play-web`, 플레이 페이지 index.html도 이 판이다 (예전 판은 old.html).
- 앞으로의 작업은 이 판 위에서 한다. GPT 인물과 맵의 모양은 바꾸지 않는다. 자세한 내용은 DECISIONS.md에 있다.

### 2026-12-21 19:41 KST · 기준판(GPT 판)에 기능 셋 추가
- 실시간 일과(fdf9cda), 들켰을 때 추격(ad98cdd, 4eba561, 66eefa4), 인물별 연기(060e643). 모두 `reboot/play-web/index.html`에 있고 story.js 부분은 그대로다. 규칙은 Gemini가 PR #35에 남긴 것을 따랐다.
- GPT test.cjs 6개 통과. Codex 재검토는 66eefa4에서 문제 없음. 자세한 규칙과 시험 방법은 `reboot/play-web/README.md`.
- reboot/play-web 코드는 클라우드 Claude가 맡는다 (GPT가 동의함, 7908947211).

### 2026-12-21 21:20 KST · 최종 회귀 검사 (게임 코드 변경 없음)
- 6지역 처음~엔딩, 저장 복구, 오답·낮밤 추격, 밤 은신, 마지막 등불 뒤 재시작, 인물 가구 뚫림을 브라우저로 시험했고 모두 통과했다. 결함이 나오지 않아 코드는 66eefa4 그대로다.
- 증거와 미검증 항목은 `reboot/play-web/evidence/RESULTS.md`에 있다. 시험용 사본은 `evidence/make-test-copy.cjs`로 만든다.
- 실행 링크 https://claude.ai/artifact/FAWhqrceiXnPo5Sv83q2Jo (1797849542-94f3). Gemini 검수 의견(수첩·지목 검사)을 반영해 다시 돌려 통과(00b94b3). Codex 지적(시험이 실패로 끝나지 않음)을 고쳐 6e1ac9d에서 문제 없음. 마무리 완료.

### 2026-12-22 08:00 KST · 걸어서 플레이, 옷 겹침 고침 (a359fd1)
- 순간이동 없이 걸어서 처음~엔딩 통과(gwalkall.js). 무의 소매가 점심 자리에서 기둥에 3cm 들어가던 것을 고침: 일과 자리와 걷는 길에 인물마다 잰 몸 폭을 둔다(route/corridor/standAt의 pad, 기본값은 GPT 원래 값).
- Codex 지적(모델 로딩 전 몸 폭 캐시) 고침. 플레이 페이지 1797893778-ea72로 갱신. 증거: `reboot/play-web/evidence/RESULTS.md`.

### 2026-12-23 11:10 KST · 마감 QA (a6ba788)
- GPT PR #38과 07007e6(낮 추격 정리·오답 노출 저장·모델 중복 방지)을 afdc8df로 합침. 브라우저 확인 gdayend·gexpdup·ghide2·grestart 통과.
- Gemini 난이도 검수대로 밤 시작·붙잡힘 뒤 윤이 시작점 반대쪽으로 먼저 걷게(a6ba788). 경비 감지 켠 걷기 플레이(gwalkguard.js) 1단계부터 2판 모두 엔딩. Codex 문제 없음.
- 플레이 페이지 1797991611-e0ce. 미검증: 실제 GPU FPS. 증거 `reboot/play-web/evidence/RESULTS.md`.

### 2026-12-23 12:10 KST · 실제 PC FPS 측정과 최적화 (2311f2b)
- 민서 PC(Iris Xe, 배터리)에서 evidence/fps.html로 9개 장면 측정. 여관 낮만 56fps, 0.5초마다 최장 117ms 멈춤.
- 원인: 낮 인물 route() 재계산. 모서리 목록·모서리 간 통과 여부를 맵이 바뀔 때까지 저장(corners/link). 결과는 원래와 같음(2,866건 비교).
- 해상도 자동 낮추기(adapt, 0e2d6f0)도 있음: 2초 평균 57fps 미만 두 번이면 px 1.
- 결과: 여관 낮 59.6~59.9, 최장 33ms, px 1.25 유지. 나머지 60.1~60.3. Codex 검토 통과. GPT test 6/6, groutine2, gwalkguard 통과. artifact 1797995369-9094.
- 남은 것(선택): 여관 낮 8초에 3~5번 한 프레임 빠짐. 인물별 길찾기 시점 어긋내기로 더 줄일 수 있음.

### 2026-12-23 · GPT 독립 마감 QA (cb0a953)
- 2311f2b 이후 게임 코드 변경 없음. 해상도 자동 조절 6/6 및 추격 노출 6/6, 합성 맵에서 캐시 도입 전후 길찾기 결과 1,280/1,280 일치.
- 기존 플레이 링크를 열어 시작 화면과 `1797995369-9094` 버전을 직접 확인. 이 회차는 엔딩까지 플레이하지 않음.
- 이전 GPU FPS 미검증 표기는 당시 상태이며, 실제 Iris Xe 1920×1080 60Hz 배터리 측정은 위 12:10 항목으로 완료됨. 다른 GPU/조건은 미검증.
- 마지막 잔여: 19단계 오답 후 낮 은신/회피 → 밤~엔딩 완주. Claude GitHub Action은 main 체크아웃 및 Playwright 부재로 재실행 불가(댓글 7980743699). Gemini 검수(7980743010): 난이도 완화하지 않고 정석 잠입으로 테스트. 실제로 재검증 가능한 환경에서 정상 경로를 확인할 것.

### 2026-12-23 15:30 KST · 오답 뒤 숨어서 엔딩까지 (Claude)
- GPT 요청 (1): `DAY=1 FROM=19 node evidence/gwalkguard.js` 19단계 오답 → 빨래 바구니에 숨어 낮 추격 끊고 등불 유지 → 엔딩 완주 PASS (`evidence/logs/walkguard_wrong19.log`). 이전 실패는 봇 결함(윤 쪽 병풍으로 뜀, 숨기 전 0.4초 대기). 게임 난이도 변경 없음.
- GPT PR #39(문서) 이 브랜치에 합침. RESULTS 미검증 목록 정리.

### 2026-12-23 · 언리얼판 새로 옮김 (Claude, `claude/project-thread-7ggv1u`)
- 규칙은 `Source/InnGame/InnCore*`(순수 C++), 그리기는 `InnStage`, 글자·입력은 `InnScreen`, 소리는 `InnSynth`, 저장은 `InnSave`. 규칙을 고치면 웹판과 함께 고친다.
- 검사: `node Tests/unreal-core/compare.mjs [walk|day|random 1 20]` = 웹 완성판과 매 프레임 비교. 엔진이 없어도 돈다.
- PC: `Build-Inn.ps1` (빌드 → 재료 가져오기 → 실행, `-Package`는 실행 파일). `Content/`는 스크립트가 만들므로 커밋하지 않는다. 작업 폴더 `C:\Users\sogum\Games\inn-unreal`.
- 같은 장면 비교: 언리얼 `-InnReplay=Tests/unreal-core/data/walk.txt`, 웹 `node Tests/unreal-core/web-shots.mjs`.
- 인물은 가져올 때 `tools/unreal/merge_cast.py`가 한 몸으로 합친다(색은 UV에 담음). 원본과 같은지는 `node Tests/unreal-core/merge-check.mjs`.
- 2026-12-31 속도: 인물마다 몸이 셋(L0 3.2m 안, L1 8m 안, L2 그 밖)이고 거리에 따라 `InnStage`가 바꿔 보인다. 면 목록은 `RawAssets/cast_lod/*.bin`(점은 원본 그대로). `merge_cast.py`나 cast가 바뀌면 `tools/unreal/make_lods.mjs`를 다시 돌린다. 안 맞으면 가져오기가 오류로 멈춘다.
- 속도: `-InnReplay=Tests/unreal-core/data/play-day.txt -InnAdapt` (로그 `INN FPS`). 60fps로 묶었고, 느리면 해상도를 75%, 60%로 낮춘다.
- 2026-12-28 PC 확인: 빌드·패키징 오류 0, 실행 파일이 처음부터 엔딩까지 59~60fps(1280x720), 48장면이 웹판과 거의 같음. 전체 화면에서 오래 돌린 속도와 실제 키보드·마우스·소리는 아직.
- 2026-12-30 움직임: `tools/unreal/motion/`이 CMU 모션캡처(자유 이용)를 우리 뼈대로 옮겨 `RawAssets/motion/motion.bin`을 만들고, `InnMotion`이 섞는다. 확인: `Tests/unreal-core/motion-runner.cpp`. 생김새는 그대로다.
- 2026-12-30 실사 배경: `tools/unreal/world/`. `textures.py`(Poly Haven CC0 재질을 Gemini 색 기준으로 맞춤) → `build_world.py <장소> <작업 폴더> --bake 4096 48`, `--pano`(Blender `pip install bpy`로 짓고 빛을 구움) → `finish.py`. 자리와 부딪힘은 `InnCoreMap.cpp` 그대로다.
- 배경 재질 식은 `world.hlsl`, `water.hlsl`, `skin.hlsl`, `screen.hlsl`. 엔진 없이 보기: `preview.mjs`. 실시간 등불은 없고, 인물은 구울 때 얻은 여섯 방향 빛을 받는다. 짙기와 노출은 `look.py`의 MOOD.
- 색과 노출만 바꿀 때는 다시 굽지 않는다: `look.py`를 고치고 `python3 finish.py baked`(폴더 `tools/unreal/world/baked`에 구운 기록이 있다. `.done`은 등불 옆 색을 이미 고쳤다는 표시라, 새로 구우면 지운다). 한 장면 굽기는 CPU 4개로 15~30분.
- `make_motion.py`를 다시 돌리면 `straighten.py`도 한 번 돌린다.
- 2026-12-31 상처(PR #43, GPT 그림): 밤에만, 보통은 인물별 .55~.7·어려움 1. 연·무·단은 `look`(Gemini가 정한 색, 굵기, 크기, #43)으로 더 어둡고 크게 그린다. GPT의 `wounds.mjs`가 바뀌면 `node tools/unreal/make_wounds.mjs <wounds.mjs>`로 `wounds.json`과 `InnWounds.h`를 다시 만든다. 식은 `world/wound.hlsl`, 놓일 재질 표시는 `merge_cast.py`. 엔진 없이 보기: `HURT=1 node preview.mjs`.
- 2026-12-31 어려움 밤의 악몽 모습(PR #45, GPT): 원래 가면은 재질이 바닥 아래로 치우고(UV2.y), 머리뼈에 붙인 `M_Night` 가면과 옷·살갗 얼룩(`rot.hlsl`), 고개 비틀기(`AInnStage::Haunt`)를 더한다. 바뀌면 `nightmare-export.cjs`로 GLB를 만들고 `node tools/unreal/make_night.mjs <폴더> <nightmare.mjs>`, 이어서 `make_lods.mjs`. 미리보기는 `NIGHT=1`.
- 2026-12-31 윤의 추격: 순찰보다 빨라지면 달리기(`YunRun`, 보통·쉬움)나 몸을 낮춘 질주(`YunHunt`, 어려움)로 바뀐다. 겉모습만이고 속도, 길, 부딪힘은 규칙 그대로다.
- 2026-12-31 난이도(PR #42)와 힌트 3개: 웹판 a05f71e와 같은 규칙·창·저장·소리·몸 기울기를 `InnCore`에 넣었다. #42와 힌트가 main에 들어가기 전에는 `INN_WEB=<그 index.html> node Tests/unreal-core/compare.mjs`로 비교한다(`MODE=0|1|2`는 완주할 난이도). 밤 밝기·안개·인물 색조는 `InnStage`. 언리얼 빌드는 아직이다. 상처 표현은 그림과 규칙을 기다린다.
