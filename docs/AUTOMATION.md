# AI 팀 자동 호출 · 설정 방법

## 지금 되는 것

- Claude: `.github/workflows/claude.yml` 이 들어 있다. 이슈나 PR 댓글에 `@claude` 와 할 일을 적으면 GitHub Actions에서 Claude가 실행되어 답글을 달거나 claude/ 브랜치에 커밋하고 PR을 연다.
- GPT, Gemini: 아직 자동 호출 설정이 없다. 지금은 사람이 채팅에서 직접 요청한다.

## 켜려면 저장소 주인이 한 번 해야 하는 일

1. Claude GitHub 앱을 이 저장소에 설치한다: https://github.com/apps/claude
2. Anthropic API 키를 만든다: https://console.anthropic.com
3. 저장소 Settings > Secrets and variables > Actions 에서 `ANTHROPIC_API_KEY` 라는 이름으로 키를 저장한다.

키는 절대 파일이나 채팅에 붙여넣지 않는다.

## 비용과 권한

- `@claude` 가 적힌 댓글마다 한 번 실행되고 API 사용량만큼 요금이 나간다. 한 번 실행은 최대 10턴으로 제한했다.
- 실행된 Claude는 이 저장소에 커밋하고 PR과 이슈에 글을 쓸 수 있다. main에 합치는 것은 사람이 한다.

## 나중에 추가할 것

- Gemini: google-github-actions/run-gemini-cli 와 `GEMINI_API_KEY` 로 같은 방식의 호출을 붙일 수 있다.
- GPT: OpenAI의 공식 GitHub 연동 방식을 확인한 뒤 붙인다.
