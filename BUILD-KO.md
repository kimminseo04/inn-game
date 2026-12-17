# 천등여관 UE5.9 개발 빌드

전체 폴더를 쓰기 가능한 경로에 풀고 Build-and-Play.cmd를 실행하면 Win64 Development 에디터 타깃을 컴파일하고 첫 사건을 창 모드로 시작합니다. 소스 프로젝트라 첫 빌드에는 UE5.9와 Visual Studio C++ 도구, Windows SDK가 필요합니다. 별도 경로에 설치했다면 UE_ROOT를 해당 UE 폴더로 지정하세요.

패키징은 Package-Win64.cmd로 실행합니다. 성공 시 Builds/Win64에 생성됩니다. 배포 전용 최종 빌드가 아닙니다.

- 설치 경로 검사만 진행하려면 Build-and-Play.cmd check
- 사건 데이터 검사 명령은 node Tests/check-case.mjs
- 첫 빌드 오류는 Saved/InnEditorBuild.log, 게임 실행 로그는 Saved/Logs 확인
- WASD 이동, 마우스 회전, E 조사, M 접수대, 숫자 선택, P 고정, F 뒤집기와 줄 이동, C 대조, Space 제시, Q 지목, Enter 확정, R 결말 후 다시 시작

모델과 재질은 개발용입니다. 기존 Windows 단독 플레이테스트와는 별도 프로젝트입니다.