# 천등여관  ·  인물과 움직임

**2026.12.18  /  세 번째 시안 · 어깨선, 의복과 머리카락**  
[8초 MP4 받기](preview/Motion.mp4)  ·  [동작 미리보기](preview/Motion.gif)  ·  [얼굴 확대](preview/Portraits.jpg)  ·  [검증 데이터](verification.json)  ·  [작업 범위](SCOPE.md)

![왼쪽부터 주인공, 소리, 연, 윤, 무, 단](preview/Lanterns.jpg)

왼쪽부터 주인공, 소리, 연, 윤, 무, 단. 등불이 켜진 복도에서 색과 실루엣을 비교했다. [영상](https://openai.com/ko-KR/index/introducing-gpt-6-3-astra/?video=1254602440) 후반부의 주황빛과 차가운 역광, 젖은 표면의 반사를 참고했다. 얼굴과 의상은 새로 디자인한 제안이며, 복도는 조명 테스트용이다. 영상의 실사 수준과는 차이가 있다.

## 주인공의 옆모습과 옷맵시

[수정 전](progress/02-before.jpg) · [수정 후](progress/03-after.jpg) · [등불 아래에서 확대](preview/Guest.jpg)

![주인공의 어깨와 머리 모양을 앞, 옆, 뒤에서 비교한 세 번째 시안](progress/03-after.jpg)

- 목에서 어깨로 이어지는 경사를 낮추고 팔을 몸 쪽으로 당겼다. 손등과 손가락 형태도 다듬었다. 허리와 골반 사이에 여유를 주고 등까지 돌아가는 옷자락을 만들었다. 팔꿈치와 무릎에 주름이 모이고 옷깃과 허리띠 가장자리에 여러 겹의 천이 드러난다.
- 가르마에서 귀 뒤와 묶음으로 흐르는 모발의 방향, 길이, 굵기를 달리했다. 블렌더 원본에는 인물별로 4,233~5,793개의 헤어 커브가 있고 주인공은 5,793개다. `Head` 뼈를 따라 움직인다. 각 가닥이 중력이나 관성에 반응하는 시뮬레이션은 아직 없다.

### 원본과 게임용 파일 비교

![같은 장면 속 왼쪽 블렌더 원본, 오른쪽 GLB](preview/Formats.jpg)

**왼쪽은 편집 원본, 오른쪽은 GLB를 다시 불러온 모델이다.** 둘 다 블렌더 Cycles에서 렌더링했다. GLB에는 입체 머리 다발 위에 원본 가닥 네 개당 하나씩 가는 띠 모양의 메시로 변환해 얹었다. 주인공은 1,449가닥이다. 블렌더의 절차적 직물 무늬는 포함하지 않았으며, 옷이 희게 뜨는 현상을 줄이기 위해 천 표면의 반사를 조정했다. GLB를 읽는 쪽에 Draco 디코더(`KHR_draco_mesh_compression`)가 필요하다. [2차 버전](https://github.com/kimminseo04/inn-game/tree/efa0dcc67a13acaa954192b6ba7001d867e59bd5/reboot/characters)에는 이전 형태와 압축 전 형식이 남아 있다.

[비교 스크립트](formats.py)는 1, 23, 43, 95, 147, 191프레임에서 주인공의 뼈 56개 시작점을 비교한다. 이 표본에서 두 형식의 좌표 차이는 최대 0.001mm 미만이었다. 이 검사는 파일 변환 과정에서 자세가 유지됐는지를 확인한다.

## 가면 디자인

![주인공, 소리, 연](preview/Masks1.jpg)
![윤, 무, 단](preview/Masks2.jpg)

자매의 가면에는 방향이 서로 다른 초승달을 새겼다. 연의 볼에는 붉은 선을 세 겹 그었고 윤의 가면에는 등불 심지를 넣었다. 무의 엄니와 단의 매화는 옆모습에도 입체감이 남도록 조형했다. 이 사진에서는 얼굴을 비교하기 위해 눈높이를 맞췄다. 실제 키는 전신 사진을 참고한다.

가면은 머리뼈를 따라가는 별도 메시다. Blender에서 이름이 `_Mask`로 끝나는 오브젝트를 선택해 교체할 수 있다. 가면 안에는 검은 안감이 있으며 기존 얼굴은 제거했다. 가면이 등장하는 이유나 정체 공개 방식은 스토리에서 아직 확정하지 않았다.

## 주요 인물

| 배역 | Blender 편집 원본 | 게임용 교환 파일 | 디자인 제안 |
|---|---|---|---|
| 주인공 | [Guest.blend](cast/Guest.blend) | [Guest.glb](cast/Guest.glb) | 빌린 당번패와 사선 가죽끈 |
| 소리 | [Sori.blend](cast/Sori.blend) | [Sori.glb](cast/Sori.glb) | 언니와 같은 비취 매듭, 붉은 목도리 |
| 접수원 연 | [Yeon.blend](cast/Yeon.blend) | [Yeon.glb](cast/Yeon.glb) | 백여우 가면과 장부 |
| 등지기 윤 | [Yun.blend](cast/Yun.blend) | [Yun.glb](cast/Yun.glb) | 가지뿔, 등불 한 쌍과 청색 어깨 덮개 |
| 주방장 무 | [Mu.blend](cast/Mu.blend) | [Mu.glb](cast/Mu.glb) | 붉은 도깨비탈과 흰 앞치마 |
| 꽃비 손님 단 | [Dan.blend](cast/Dan.blend) | [Dan.glb](cast/Dan.glb) | 꽃으로 엮은 관과 꽃잎 자락 |

개별 파일을 열고 GitHub의 **Download raw file** 버튼으로 받는다. Blender 5.1에서 원본을 열고 마우스를 3D 화면에 놓은 뒤 스페이스바를 누르면 재생된다. 재질은 Material Preview에서 확인한다. 뼈대는 Outliner에서 캐릭터 이름을 선택하고 Pose Mode로 바꾼 다음 뼈대의 In Front를 켜면 옷 위로 보인다. 원본에 카메라와 복도는 포함하지 않았다.

![실제 리그의 인사, 경계와 제자리 보행](preview/Motion.gif)

### 동작 구성

| 프레임 · 24 fps | 동작 | 확인할 부분 |
|---|---|---|
| 1–24 | 대기와 호흡 | 흉곽과 시선 |
| 25–72 | 상체를 숙여 손 내밀기 | 쇄골, 팔꿈치, 손목과 손가락 |
| 73–120 | 경계하며 몸 낮추기 | 척추 굽힘, 골반 하강, 무릎과 발목 |
| 121–193 | 제자리 보행과 정지 | 양발 높이와 팔의 교차 운동 |

영상은 8초 동안 192장의 원본 렌더를 재생한다. MP4는 24fps로 인코딩했고 GIF는 40ms와 50ms를 섞어 평균 24fps에 맞췄다. 193번째 키는 반복 재생을 위해 첫 자세와 맞춘 끝점이다. GLB에는 연속 동작 한 클립이 있다. 게임용 걷기 루프를 만들려면 135–163프레임에서 한 주기를 추출하고 호흡과 시선의 연결을 조정한다.

**1차에서 2차로 넘어갈 때 측정한 움직임**

1차 GIF는 세 프레임마다 한 장을 표시했다. 같은 동작에서 주인공 발목이 한 번에 이동한 최대 거리는 8fps에서 141.47mm, 24fps에서 55.10mm였다. 2차에서 보폭과 보행 주기를 조절하고 발의 앞뒤 이동을 코사인 곡선으로 이어 방향 전환 때 감속하게 했다. 골반도 디딘 발 쪽으로 이동한다. 같은 24fps에서 최대 이동 거리는 40.98mm로 줄었다. 이 숫자는 특정 동작의 샘플 사이 거리이며, 게임 성능이나 인체 정확도를 측정한 값으로 해석할 수 없다.

[측정 결과](motion-check.json) · [비교 스크립트](measure.py) · [이전 모델](https://github.com/kimminseo04/inn-game/tree/544b90b743460329dd74435dab75d4551f5f10c3/reboot/characters)

### 검증과 한계

- 새 장면에서 Blender 원본 16개를 열어 뼈 56개, 손가락 뼈 30개, 가중치 합, 뼈대에 연결된 세 메시와 머리뼈에 연결한 헤어 커브를 확인했다. 54개 뼈에 로컬 회전 범위를 설정했다. Root와 Pelvis는 자유롭게 둔다.
- 발목 중심의 높이를 기준 자세와 비교한 결과 1–121프레임과 마지막 프레임에서 최대 차이는 소수 셋째 자리 기준 0.000 mm였다. 10개 표본 프레임에서 가장 낮은 신발 정점은 지면 기준 −0.819~+0.784 mm 범위였다. 보행 중 1 mm 미만으로 바닥에 닿거나 떠 있는 오차가 있다. 검사 범위에 경사면, 계단, 수평 미끄러짐은 포함하지 않았다.
- GLB 16개를 각각 다시 불러와 오른손의 이동, 머리 높이 변화, 양발의 교대 상승을 확인했다. 세부 측정값과 파일별 SHA-256은 [검사 기록](verification.json)에 있다. Blender의 회전 제약과 절차적 재질이 다른 엔진에 그대로 전송되지는 않는다.
- 애니메이션은 수식과 키프레임을 사용했다. 실제 사람의 모션 캡처와 대조하지 않았다. 관절 가동 범위는 제작용 근사치다. 엄지 맞섬, 견갑골 활주, 전완 비틀림과 표정 근육은 별도 정밀 리그가 필요하다. 손으로 물체를 정확히 잡는 기능, 옷자락과 몸의 충돌 처리, 머리카락 물리, 고유 연기, 야간 변신과 게임 동작 연결은 남아 있다.
- 이 단계는 캐릭터 자산에 한정한다. 1인칭 손 시점용 카메라 및 가까운 거리의 표면 디테일과 실제 플레이 환경에서의 성능은 아직 검증하지 않았다.

## 후보 배역

기획서에서 확정하지 않은 10개 역할의 변형 모델이다. 공통 체형과 복식 패턴을 활용했다. 스토리 배역으로 확정하지 않는다.

[뱃사공부터 투숙객까지](preview/Candidates6.jpg)  ·  [장터 상인부터 종지기까지](preview/Candidates11.jpg)

| 배역 | 편집 원본 | 게임용 |
|---|---|---|
| 뱃사공 | [Ferryman.blend](candidates/Ferryman.blend) | [Ferryman.glb](candidates/Ferryman.glb) |
| 행상 영혼 | [Peddler.blend](candidates/Peddler.blend) | [Peddler.glb](candidates/Peddler.glb) |
| 수달 요괴 | [Otter.blend](candidates/Otter.blend) | [Otter.glb](candidates/Otter.glb) |
| 물 정령 | [Spring.blend](candidates/Spring.blend) | [Spring.glb](candidates/Spring.glb) |
| 여관 투숙객 | [Lodger.blend](candidates/Lodger.blend) | [Lodger.glb](candidates/Lodger.glb) |
| 장터 상인 | [Vendor.blend](candidates/Vendor.blend) | [Vendor.glb](candidates/Vendor.glb) |
| 요괴 마을 주민 | [Villager.blend](candidates/Villager.blend) | [Villager.glb](candidates/Villager.glb) |
| 야간 순찰 요괴 | [Watch.blend](candidates/Watch.blend) | [Watch.glb](candidates/Watch.glb) |
| 나루터 검문관 | [Inspector.blend](candidates/Inspector.blend) | [Inspector.glb](candidates/Inspector.glb) |
| 종지기 | [Ringer.blend](candidates/Ringer.blend) | [Ringer.glb](candidates/Ringer.glb) |

## 작업을 이어갈 때

이 브랜치의 `reboot/characters`가 원본 위치다. 이 폴더만으로 재생성할 수 있다. 현재는 단독 작업이며 사용자가 요청하기 전까지 다른 AI에 배정하지 않는다. 최초 검토본은 [첫 의상 피팅](progress/01-fitting.jpg)에서 확인할 수 있다. 작업 중 변경 사항은 단계별로 커밋한다.

1. [skeleton.py](skeleton.py)에서 계층과 가동 범위, [form.py](form.py)에서 메시와 재질, [tailor.py](tailor.py)에서 체형과 의복, [groom.py](groom.py)에서 머리 다발과 가닥, [game.py](game.py)에서 GLB용 가닥 변환, [masks.py](masks.py)에서 가면, [cast.py](cast.py)에서 캐릭터별 형태와 장식을 관리한다. Blender의 Z축이 위, −Y가 전방이다. 코드의 cm 좌표는 모델별 배율을 적용해 m 단위로 저장한다.
2. 별도의 빈 작업 폴더에 이 디렉터리의 Python 파일을 복사하고 아래 명령을 실행한다. 같은 이름의 파일을 덮어쓰므로 수작업으로 고친 모델은 별도 버전으로 보관한다. Blender 5.1.1 기준이며 마지막 GIF 인코딩에만 Pillow가 필요하다.
3. 비교 렌더 After.jpg는 progress/03-after.jpg에 게시한다. 생성 결과는 스크립트와 같은 위치에 생긴다. 주요 배역 0–5는 cast, 6–15는 candidates, 렌더는 preview로 구분해 게시한다. 생성 시점에 따라 파일 해시가 달라질 수 있다.

```sh
blender -b --factory-startup --python-exit-code 1 -P build.py -- 0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15 export
blender -b --factory-startup --python-exit-code 1 -P verify.py
blender -b --factory-startup --python-exit-code 1 -P roundtrip.py
blender -b --factory-startup --python-exit-code 1 -P compare.py -- After
blender -b --factory-startup --python-exit-code 1 -P formats.py
blender -b --factory-startup --python-exit-code 1 -P stage.py
blender -b --factory-startup --python-exit-code 1 -P motion.py
blender -b --factory-startup --python-exit-code 1 -P movie.py
python encode.py
```

다음 검토는 주인공이 1인칭으로 당번패를 들어 올릴 때 손가락과 소매가 겹치는지, 연이 낮에 장부를 건네던 자세가 밤의 추격 동작으로 자연스럽게 이어지는지에 집중한다. 이 두 동작은 향후 테스트 제안이다.
