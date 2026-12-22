# 스킬 모니터링 사용법

모니터링 담당자는 스킬 모니터링을 한 번 설치합니다. 검토 대상은 GitHub 또는 Google Drive 링크에서 가져와 대화에 적용하므로, 대상 스킬은 설치 없이 직접 써볼 수 있습니다.

## 1. 설치

GitHub 저장소 주소는 **https://github.com/codersongpro/skilltest**입니다. 터미널과 파일에 접근할 수 있는 에이전트에 이 주소를 주고 “이 저장소의 사용법에 따라 스킬 모니터링을 설치해 줘”라고 요청할 수 있습니다. 환경에 맞는 방법을 아래에서 확인하세요.

| 환경 | 설치 방법 |
| --- | --- |
| Codex | [설치 ZIP](https://github.com/codersongpro/skilltest/raw/refs/heads/main/downloads/skill-monitor.zip)을 풉니다. 나온 `skill-monitor/` 폴더를 프로젝트의 `.agents/skills/` 또는 사용자의 `~/.agents/skills/` 아래에 둡니다. |
| Windows Claude 앱 | [설치 ZIP](https://github.com/codersongpro/skilltest/raw/refs/heads/main/downloads/skill-monitor.zip)을 내려받아 Claude의 스킬 관리 화면에서 업로드합니다. |
| Windows Gemini 앱 | [Gem 지침 Markdown](downloads/gemini-gem.md)을 복사해 새 대화에 붙여넣습니다. 반복 사용하려면 Gemini 웹에서 **스킬테스트** Gem을 한 번 만들어 저장합니다. |
| Claude Code | 저장소를 플러그인 마켓플레이스로 추가하고 `skill-monitor@skilltest`를 설치합니다. 아래 명령을 사용합니다. |
| Gemini CLI | 저장소 URL과 `skill-monitor` 경로로 스킬을 설치합니다. 아래 명령을 사용합니다. |
| ChatGPT | 스킬 업로드 기능이 있는 계정에서 [설치 ZIP](https://github.com/codersongpro/skilltest/raw/refs/heads/main/downloads/skill-monitor.zip)을 스킬 관리 메뉴로 등록합니다. |

### Windows Claude 앱

Claude 설정에서 **Capabilities → Code execution and file creation**을 켭니다. 앱의 **Explore → Your plugins → Add → Upload plugin**에서 설치 ZIP을 선택합니다. 이전 메뉴에서는 **Customize → Skills → + → Create skill → Upload a skill**을 사용합니다. 앱에서 스킬 관리가 보이지 않으면 같은 Claude 계정으로 웹의 스킬 관리 화면을 이용할 수 있습니다. 조직 계정에서는 관리자가 허용한 범위에서 등록할 수 있습니다. [Claude 스킬 도움말](https://support.claude.com/en/articles/12512180-use-skills-in-claude)

### Windows Gemini 앱과 Gem

1. [Gem 지침 Markdown](downloads/gemini-gem.md)을 열고 전체 내용을 복사합니다.
2. Windows 앱에서 바로 쓰려면 새 대화의 첫 메시지에 지침을 붙여넣고, 다음 메시지에 `스킬테스트`를 보냅니다.
3. 매번 붙여넣는 대신 [Gemini 웹](https://gemini.google.com/)의 **Gems → New Gem**에서 이름을 **스킬테스트**로 정합니다. 지침 칸에 복사한 내용을 넣고 저장한 뒤 Gem을 엽니다. Windows 앱에서 Gems가 제공되는 경우 앱의 Gem 목록에서 열 수 있습니다. [Gem 만들기 도움말](https://support.google.com/gemini/answer/15235603?hl=ko)

Drive ZIP이 링크로 열리지 않으면 채팅에 파일을 첨부하세요. Gemini의 ZIP 제한을 넘는 경우에는 압축을 풀어 `SKILL.md`, 안내문, 검토에 필요한 참조 파일을 첨부합니다. [Gemini 파일 첨부 도움말](https://support.google.com/gemini/answer/14903178?hl=ko)

### Claude Code

```sh
claude plugin marketplace add https://github.com/codersongpro/skilltest
claude plugin install skill-monitor@skilltest
```

이미 열린 세션은 `/reload-plugins`로 새 플러그인을 불러올 수 있습니다. [Claude Code 플러그인 설치 문서](https://code.claude.com/docs/en/plugins/install.md)

### Gemini CLI

```sh
gemini skills install https://github.com/codersongpro/skilltest.git --path skill-monitor
```

설치할 내용을 검토하고 해당 환경의 확인 화면에 응답합니다. 실행 중인 Gemini CLI에서는 `/skills reload`로 목록을 다시 불러올 수 있습니다. [Gemini CLI 스킬 문서](https://geminicli.com/docs/cli/skills/)

## 2. 검토 시작

**Codex, Claude, Gemini 모두 `스킬테스트`를 일반 채팅 메시지로 전송하면 검토를 시작합니다.** 설치 환경이나 사용 중인 Gem을 확인한 뒤 아래 순서로 호출하세요.

| 환경 | 호출 방법 |
| --- | --- |
| Codex | 스킬이 설치된 프로젝트의 새 대화에서 `스킬테스트`를 보냅니다. 스킬 선택으로 직접 시작하려면 `$skill-monitor`를 사용합니다. |
| Claude 앱·Claude Code | 설치한 모니터링 스킬을 켠 상태에서 새 대화에 `스킬테스트`를 보냅니다. Claude Code에서는 `/skill-monitor:skill-monitor`로 직접 실행할 수도 있습니다. |
| Gemini 앱·Gemini CLI | 앱에서는 **스킬테스트** Gem을 열거나 Gem 지침을 붙여넣은 대화에서 `스킬테스트`를 보냅니다. CLI에서는 스킬을 설치한 대화에 같은 메시지를 보냅니다. |

기존에 설치했다면 최신 ZIP으로 업데이트하거나 최신 Gem 지침을 저장한 뒤 새 대화에서 사용하세요. 검토 스킬 링크를 알고 있으면 호출어와 함께 보낼 수 있습니다.

```text
스킬테스트
검토 스킬 링크: <GitHub의 스킬 폴더 또는 Google Drive ZIP 공유 링크>
스킬 소개 설명: <소개 원문 또는 생략>
참고 시트: <제출 목록 Google Sheets 링크, 선택>
```

호출어만 보내면 검토 스킬 링크를 먼저 물어봅니다. 설명을 생략하면 `SKILL.md`와 함께 제공된 자료를 기준으로 검토합니다. 참고 시트가 있으면 검토 스킬 링크가 일치하는 행의 설명을 읽습니다. 비공개 링크를 읽지 못하면 권한이 있는 요원이 ZIP을 채팅에 첨부할 수 있습니다.

## 3. AI 평가를 참고한 뒤 직접 테스트

AI가 **원활한 작동 여부**를 `원활`, `일부 작동`, `작동 안 됨`, `미확인` 중 하나로 표시하고 테스트 근거와 **잘된 점·보완할 점**을 알려 줍니다. 모든 제출 스킬은 **개인정보 점검**을 거칩니다. 작동 문제가 있으면 재현 조건과 해결방안, 다시 확인할 방법을 의견으로 제공합니다. 제출 스킬과 참고 시트는 읽기 전용으로 검토합니다.

**참고용 완성도**는 5점 만점, 0.5점 단위의 별점으로 표시합니다. 예를 들어 별 네 개는 **★★★★☆**, 별 세 개 반은 **★★★⯨☆**입니다. 최종 판단은 각 요원이 직접 테스트한 결과를 바탕으로 합니다.

| 메시지 | 동작 |
| --- | --- |
| `테스트 시작` | 현재 대상 스킬로 직접 테스트를 시작합니다. |
| `테스트: 10월 16일 현장체험학습 안내를 쉬운 한국어와 베트남어로 써 줘.` | 예시 입력을 대상 스킬에 적용합니다. 이어지는 답변도 같은 테스트에서 처리합니다. |
| `새 테스트` | 앞선 기록을 남기고 다른 입력을 테스트합니다. |
| `테스트 종료` | 직접 테스트를 마칩니다. |
| `의견: 날짜와 금액은 정확했지만 회신 기한을 더 앞에 보여주면 좋겠어.` | 요원의 관찰을 검토 기록에 추가합니다. |
| `보고서` | AI와 요원의 관찰을 종합해 작동 여부, 잘된 점·보완할 점, 개인정보 점검, 해결방안을 정리합니다. |

가상 정보로 테스트하세요. 계정 연동과 실제 외부 작업은 도구와 권한이 있는 환경에서 관찰된 범위까지 확인할 수 있습니다.

## 4. 여러 요원과 공유

요원들에게 GitHub 저장소 주소와 동일한 대상 링크를 공유합니다. 각 요원은 자기 대화에서 직접 테스트하고 작동 여부와 근거를 기록합니다. 제출 목록에 의견 칸이 있으면 보고서의 복사용 문안을 요원이 직접 붙여넣을 수 있습니다. 여러 요원의 Markdown 보고서를 모아 “동일 버전의 보고서를 종합해 줘”라고 요청하면, 일치한 결과와 의견 차이를 근거와 함께 정리합니다.
