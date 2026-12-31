# 어려움 밤 전용 악몽형 — 성인 대상 공포 아트 목표 (2026-12-31)
현행 #44를 기반으로 보통 밤 상처와 쉬움·낮 원래 외형을 유지하고, 어려움 밤만 별도 3D 가면·의상 표면·동작으로 바꾼다. 실제 이용등급은 심의로 결정되며 본 작업은 공식 19세 등급 인증이 아니다.

| 인물 | 어려움 밤 전용 외형 |
|---|---|
| 연 | 창백한 부식 표면, 비대칭 함몰 눈, 갈라진 뺨, 어두운 피자국 및 고르지 않은 치열 |
| 단 | 어두워진 꽃장식, 검은 눈물과 메마른 가면, 작은 뒤틀린 입 |
| 무 | 그을린 붉은 가면, 손과 옷의 오염, 깊은 입과 불규칙한 송곳니 |
| 윤 | 부식된 녹흑색 가면, 이마의 균열과 붉은 얼룩, 깊은 입과 기괴한 추격 자세 |
| 손님 | 회백색 빈 얼굴, 크게 함몰된 눈·길어진 입, 비대칭 얼룩 |
| 소리 | 변화 없음 |

## 실제 3D 구현
- 6종의 원본 GLB를 읽어 기본 가면 POSITION/NORMAL 및 dominant Head weight를 확인(각 7,254 정점). 원본 가면의 기본 표면을 복제하고 눈·입의 실제 굴곡을 12mm 이내로 조각, 별도 입체 조각/치열 메시를 추가했다. 원본 vertex buffer, rig, animations, map, collision, gameplay logic을 수정하지 않는다.
- 어려움 밤에만 원본 가면 재질 파트의 visible을 보존한 뒤 숨기고, 별도 Head bone 부착 가면 2 mesh를 활성화. 낮/쉬움/보통으로 바꾸면 원래 visible 및 pose 복원. 새 추격자/공격 없음.
- 피부·의상·장식은 표면 셰이더(원본 rest position)로 부식/오염/얼룩. Sori 불변. 기본 상처 셰이더는 #44 그대로; 새 가면은 고유 표면 아트로 대체.
- 실제 Head, Neck, Yun Chest에 소폭 quaternion 추가 회전. 플레이어 방향을 clamp ±0.5rad, 인물별 위상으로 자연스럽게 지연된 시선, 고개 비틀림. 기존 애니메이션/이동 규칙 유지. **추가 화면 점멸 없음**, 기존 공포 설정 유지.

## UE 인계
`node nightmare-export.cjs <output-folder>` (Edge/Chrome + Node22, EDGE_PATH로 브라우저 지정)
5종 `*_Nightmare.glb`: Head bone local 좌표(m), ID와 원본 bind 변환 `headToModel` 4x4 column-major matrix를 glTF node extras에 포함. 원본 좌표가 필요하면 이 행렬 적용. UE glTF importer의 축/단위 변환 및 Head socket relative transform을 실제로 확인하고 Hard+Night일 때만 원래 가면 material sections을 숨겨 대체. 머리/뿔/의상 유지. 모든 3D 파츠는 10,000삼각형 이하의 LOD. 1024×1024 내장 baseColor PNG(원본 웹 shader의 동일 색 bake), 별도 파편 COLOR_0, metallic=0, roughness .86/.80. 기존 wound shader, 의상 shader는 별도 이식 필요. 
- `nightmare.mjs` profiles와 bodyProfiles, poseNightmare가 공통 원형. `nightmare-export.html`에서 headToModel 및 삼각형 수, 클러스터 이동량 확인.
- GLB export: 연 8878, 단 8403, 무 9919, 윤 8787, 손님 8222 삼각형, 클러스터 최대 이동량 1.94mm 이하. 실제 5종 export 성공. UE에서 실제 가져오기/텍스처/붙이기 및 애니메이션 렌더는 아직 검증 전.

## 검수
실제 Windows Edge WebGL, 5종 normal→hard 얼굴 변경 픽셀 11,952~22,573, torso 4,361~12,889, easy/day 복원 0px, shader 예외 0, 원본 position array 불변. Head bind-space 최대 거리 13.47mm 이하, 애니메이션 중 위치 비교와 새로운 pose 변화 통과, Sori 제외. `node nightmare-qa.cjs` 실행.
난이도/저장/노출/3모드 시작→엔딩 renderless 전부 통과. Web 실제 전체 완주 및 사용자 PC 성능, UE 신규 가면 통합·패키징은 따로 검수한다.
