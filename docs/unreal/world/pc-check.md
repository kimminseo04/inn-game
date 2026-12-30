# PC 확인: 실사 배경 (낮의 여관)

2026-12-30, UE 5.9, Intel Iris Xe, DX11(SM5), 창 1280x720 `-RenderOffscreen`

## 진행
1. C++ 빌드: `64b1bfc`까지 합쳐 성공. 오류 0, C++ 때문에 막힌 곳 없음.
2. 재료 가져오기: 첫 번째는 실패, 고친 뒤 성공 (아래 원문).
   - `cd88518`까지 합친 뒤 `Build-Inn.ps1 -NoRun`을 처음부터 다시 돌림: 빌드 성공, `INN import OK`, 오류 0. 창틀 옆 까만 면이 사라졌다.
3. 재생 사진: `pc-day-1.jpg` ~ `pc-day-6.jpg`. `preview.mjs`와 같은 자리에서 견줌.

## 고친 점
- `import_assets.py`: `-run=pythonscript`에서는 `StaticMeshEditorSubsystem`이 None이라 멈췄다. 직접 만들어 쓴다.
  - 원문: `AttributeError: 'NoneType' object has no attribute 'get_lod_build_settings'`
- `import_assets.py`: 아직 없는 `sky_night`를 M_Sky의 기본 그림으로 찾아 컴파일이 안 됐다. 없으면 `inn_day_around`를 쓴다.
  - 원문: `M_Sky: Failed to compile Material for platform PCD3D_SM5 ... (Node TextureObjectParameter) Param Tex Object> Requires valid texture`
- `import_assets.py`: 가져온 모형에 Nanite가 켜져 DX11에서 줄인 대체 모형이 그려졌다(여관 점 225,647개가 21,564개로). 등롱과 문살이 뭉개졌다. Nanite를 끈다.
- `InnStage.cpp`: 욕탕 물이 1m 두께 상자라 욕조 위로 솟았다. 2cm 수면으로 바꿨다.
- `InnStage.cpp`: 발밑 그늘 그림의 남색이 새 노출에서 바닥보다 밝아 빛나 보였다. 검은색으로 바꿨다.
- `InnStage.cpp`: 걸을 때 발이 2~6cm 떠서, 가장 낮은 발바닥이 바닥에 닿게 골반 높이를 맞춘다.
- `tools/unreal/motion/straighten.py`: 무와 윤의 걸음이 한 바퀴마다 옆으로 80cm, 55cm 밀렸다가 되돌아오던 것을 바로잡았다. `motion.bin`에는 이미 적용했다. **`make_motion.py`로 다시 만들면 이것도 한 번 돌려야 한다.**

## 본 것
- 배경은 뒤집히거나 90도 돌지 않았다. 창빛과 그림자 지도(UV1)도 대조 그림과 같은 자리에 있다.
- `INN 배경 재질 없음` 0줄, 빠진 재료 0.
- `INN 뼈대`: 연 0.918m, 무 0.945m, 단 0.909m, 윤 1.008m, 소리 0.819m, 다섯 모두 차이 0.03도. 사진에서 꺾인 자세 없음.
- 인물: 너무 어둡지 않다. 연의 붉은 저고리와 단의 분홍 옷, 얼굴은 어두운 배경보다 밝고 선명해 조금 떠 보인다. 고치지 않았다.
- 무의 걸음 9장: 발이 바닥에 붙고 옆으로 튀지 않는다.
- `walk.txt`로 처음부터 끝까지: 엔딩 1. `inn_night`, `p1`~`p5`의 '배경 자료/모형/그림 없음'은 아직 만들지 않은 곳이라 정상.
- 시작할 때의 `Null player input` 오류 2줄은 전부터 늘 나오던 것이다.

## INN FPS (에디터 -game, 전원 연결, `play-day.txt`)
| 자리 | 1~5회 평균 | 6회 |
|---|---|---|
| 현관에서 안쪽 | 54.4 ~ 65.8 | 49.6 |
| 접수대, 연 | 54.5 ~ 75.0 | 34.9 |
| 단과 창 | 76.0 ~ 78.4 | 76.2 |
| 칠호실 앞에서 현관 | 57.1 ~ 66.8 | 48.0 |
| 빈 벽 | 55.6 ~ 106.3 | 68.8 |

5회 끝부터 6회까지 141~284ms씩 멈칫했다. 원인은 확인하지 못했다(다른 프로그램도 켜져 있었다). 화면 밖에서 그린 값이라 실제 창과 다를 수 있고, 실행 파일로는 아직 재지 않았다.

## 남은 것
- `Dist`의 실행 파일은 예전 `74398d1` 그대로다. 새 배경과 움직임은 아직 들어 있지 않다.
