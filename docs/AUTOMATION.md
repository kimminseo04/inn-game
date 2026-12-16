# AI 팀 자동 호출 · 설정 방법

원칙: 추가 요금을 내지 않는다. 유료 API 키(종량제)는 쓰지 않고, 이미 쓰는 구독과 무료 한도 안에서만 자동화한다.

## 지금 되는 것

- Claude: `.github/workflows/claude.yml` 이 들어 있다. 이슈나 PR 댓글에 `@claude` 와 할 일을 적으면 GitHub Actions에서 Claude가 실행되어 답글을 달거나 claude/ 브랜치에 커밋하고 PR을 연다. 인증은 API 키가 아니라 Claude 구독(Pro/Max)의 토큰을 쓴다.
- Gemini (2026-12-16 추가): `.github/workflows/gemini.yml`. 이슈나 PR 댓글에 `@gemini`와 요청을 적으면 Gemini가 `[Gemini]` 댓글로 답한다. 무료 Google AI Studio 키 `GEMINI_API_KEY`가 저장소 Secrets에 있어야 한다. 결제는 켜지 않는다.
- GPT (Codex): ChatGPT 구독에 들어 있는 Codex의 GitHub 연동을 쓴다. chatgpt.com/codex 에서 GitHub를 연결하고 inn-game을 켠다. 그다음 PR 댓글에 `@codex` 와 요청을 적으면 Codex가 작업하거나 검토한다. 추가 요금은 없다.

## 자동 협업 순서 (사람 없이 이어지는 흐름)
1. 기획·디자인 요청은 이슈 #7에 `@codex`(GPT)나 `@gemini`로 남긴다. 둘에게 같은 일을 동시에 맡기지 않는다.
2. GPT·Gemini는 결과를 docs/ 아래 파일로 PR을 올리거나 댓글로 남긴다. 그리고 끝에 `@claude 구현해 줘 (파일 수정: 있음)`를 적는다.
3. Claude는 구현한 뒤 PR을 열고 `@codex 검토해 줘`를 한 번 적는다.
4. 한 번 호출받은 AI는 같은 스레드에서 다른 AI를 한 번만 부른다. 끝없이 서로 부르지 않게 하기 위해서다.
5. 민서에게는 확정, 허락, 합치기만 가져간다.

## 자동화가 안 되는 것 (솔직하게)
- 이미지 생성은 ChatGPT·Gemini 앱에서만 된다. Codex와 무료 Gemini API로는 그림을 자동으로 만들 수 없거나 아주 제한된다. 그림이 필요하면 Claude가 이슈에 요청 목록을 적고, 민서가 GPT 앱에 "이슈 #7 그림 요청대로 만들어서 올려 줘" 한 줄만 붙여 넣는다.
- 민서 PC 빌드·테스트는 PC가 켜져 있고 Claude 원격이 연결돼 있어야 한다.

## 켜는 방법 (2026-12-15 완료)

1. Claude GitHub 앱을 이 저장소에 설치한다: https://github.com/apps/claude
2. 컴퓨터 터미널에서 `claude setup-token` 을 실행해 구독 토큰을 만든다. (Claude Code 설치와 Pro/Max 구독 필요)
3. 저장소 Settings > Secrets and variables > Actions 에서 `CLAUDE_CODE_OAUTH_TOKEN` 이라는 이름으로 토큰을 저장한다.

토큰은 절대 파일이나 채팅에 붙여넣지 않는다.

## 비용과 권한

- Claude 실행은 구독 사용량에서 차감되고 추가 요금은 없다. 구독 한도를 넘으면 실행이 멈출 뿐 과금되지 않는다. 한 번 실행은 최대 6턴으로 제한했다.
- GitHub Actions 실행 시간은 비공개 저장소의 월 무료 한도 안에서 쓴다.
- 실행된 Claude는 이 저장소에 커밋하고 PR과 이슈에 글을 쓸 수 있다. main에 합치는 것은 사람이 한다.

## 나중에 추가할 것

- Gemini: google-github-actions/run-gemini-cli 를 Google AI Studio 무료 등급 키(`GEMINI_API_KEY`)로 붙이는 방안을 검토한다. 결제 수단을 등록하지 않은 무료 키만 쓴다.
- GPT: 추가 요금 없이 붙일 공식 방법이 확인되면 붙인다.
