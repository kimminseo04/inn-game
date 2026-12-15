# AI 팀 자동 호출 · 설정 방법

원칙: 추가 요금을 내지 않는다. 유료 API 키(종량제)는 쓰지 않고, 이미 쓰는 구독과 무료 한도 안에서만 자동화한다.

## 지금 되는 것

- Claude: `.github/workflows/claude.yml` 이 들어 있다. 이슈나 PR 댓글에 `@claude` 와 할 일을 적으면 GitHub Actions에서 Claude가 실행되어 답글을 달거나 claude/ 브랜치에 커밋하고 PR을 연다. 인증은 API 키가 아니라 Claude 구독(Pro/Max)의 토큰을 쓴다.
- GPT, Gemini: 아직 자동 호출 설정이 없다. 지금은 사람이 채팅에서 직접 요청한다.

## 켜려면 저장소 주인이 한 번 해야 하는 일

1. Claude GitHub 앱을 이 저장소에 설치한다: https://github.com/apps/claude
2. 컴퓨터 터미널에서 `claude setup-token` 을 실행해 구독 토큰을 만든다. (Claude Code 설치와 Pro/Max 구독 필요)
3. 저장소 Settings > Secrets and variables > Actions 에서 `CLAUDE_CODE_OAUTH_TOKEN` 이라는 이름으로 토큰을 저장한다.

토큰은 절대 파일이나 채팅에 붙여넣지 않는다.

## 비용과 권한

- Claude 실행은 구독 사용량에서 차감되고 추가 요금은 없다. 구독 한도를 넘으면 실행이 멈출 뿐 과금되지 않는다. 한 번 실행은 최대 10턴으로 제한했다.
- GitHub Actions 실행 시간은 비공개 저장소의 월 무료 한도 안에서 쓴다.
- 실행된 Claude는 이 저장소에 커밋하고 PR과 이슈에 글을 쓸 수 있다. main에 합치는 것은 사람이 한다.

## 나중에 추가할 것

- Gemini: google-github-actions/run-gemini-cli 를 Google AI Studio 무료 등급 키(`GEMINI_API_KEY`)로 붙이는 방안을 검토한다. 결제 수단을 등록하지 않은 무료 키만 쓴다.
- GPT: 추가 요금 없이 붙일 공식 방법이 확인되면 붙인다.
