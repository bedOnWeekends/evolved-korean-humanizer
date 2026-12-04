# evolved-korean-humanizer v0.2.0

한국어·영어·한영 혼용 산문의 번역투와 중복을 다듬는 개인용 Agent Skill이다. 독자가 읽기 편해지는 구절만 고친다. 짧고 자연스러운 원문은 공백·문장부호·개행까지 그대로 돌려준다. 교정에는 `SKILL.md`와 필요한 Markdown 참조만 사용한다. Python은 개발용 검사에만 필요하다.

## 저장소별 로컬 설치

이 저장소의 루트가 스킬 루트다. **설치할 프로젝트의 루트**에서 아래 명령을 실행한다. 예시는 그 프로젝트에 패키지를 `evolved-korean-humanizer/`로 받아 둔 경우다. 이 소스 저장소 자체에서 사용할 때는 `src=.` 또는 `$src = "."`로 바꾼다. 코어, 사용 설명과 라이선스만 복사한다. 같은 이름이 이미 설치돼 있으면 작업을 멈추고 두 버전을 비교한다. Codex의 발견 경로와 버전에 따라 새 세션 또는 재시작이 필요할 수 있다. [Codex Agent Skills](https://developers.openai.com/codex/skills/)

**POSIX**

```sh
(
  set -eu
  src=./evolved-korean-humanizer
  dest=.agents/skills/evolved-korean-humanizer
  test ! -e "$dest" && test ! -L "$dest" || { echo "이미 설치 경로가 있습니다: $dest" >&2; exit 1; }
  mkdir -p .agents/skills
  mkdir "$dest"
  cp -R "$src/SKILL.md" "$src/references" "$src/README.md" "$src/LICENSE" "$src/THIRD_PARTY_NOTICES.md" "$dest/"
)
```

**PowerShell**

```powershell
$src = "./evolved-korean-humanizer"
$dest = ".agents/skills/evolved-korean-humanizer"
if (Test-Path -LiteralPath $dest) { throw "이미 설치 경로가 있습니다: $dest" }
New-Item -ItemType Directory -Force .agents/skills | Out-Null
New-Item -ItemType Directory -Path $dest -ErrorAction Stop | Out-Null
foreach ($name in "SKILL.md", "references", "README.md", "LICENSE", "THIRD_PARTY_NOTICES.md") {
    Copy-Item -LiteralPath (Join-Path $src $name) -Destination $dest -Recurse -ErrorAction Stop
}
```

POSIX 예시는 임시 프로젝트에서 복사본 11개와 기존 경로 재설치 거부를 확인했다. PowerShell 명령은 이번 환경에서 미실행이다. Codex CLI/IDE의 `/skills` 목록에서 이름을 확인한 뒤 채팅에서 호출한다. 제거할 때는 직접 설치한 `.agents/skills/evolved-korean-humanizer/` 한 폴더만 삭제하고 새 세션을 연다. 같은 이름의 사용자 홈 설치본이 있으면 사용할 버전을 하나 선택한다.

## 호출과 모드

```text
$evolved-korean-humanizer mode=conservative output=final
아래 실험 기록을 다듬어줘. 장치별 측정값과 결론의 강도를 유지해줘.

실험 결과에 대한 측정을 수행한 결과, 장치 A의 지연은 8 ms였고 장치 B의 지연은 12 ms였다. 두 장치 사이의 유의한 차이는 확인하지 못했다.
```

| 모드 | 선택할 때 | 허용 범위 |
| --- | --- | --- |
| Conservative | 논문, 실험, README, PR, 규범 문서 또는 대상이 불명확할 때의 기본값 | 문장 안에서 호응과 군더더기를 정리한다. |
| Standard | 메일, 지원서, 일반 산문의 기본값 | 같은 문단 안에서 다시 쓰거나 문장을 합치고 나눈다. |
| Structural | 문단 순서나 구성까지 바꾸라고 명시했을 때 | 주장·근거·예외를 함께 옮기고 고정 양식과 상호참조를 지킨다. |

기본 출력은 최종문 한 벌이다. `output=reasons`는 완성문 뒤에 변경 이유를 최대 다섯 개 덧붙인다. `output=diff`는 전체 unified diff를 반환한다. “이 파일의 두 번째 문단에 수정안을 제안해줘”처럼 요청하면 채팅에 제안만 준다. 파일 편집은 허용한 파일과 구간에 한한다.

## 개인 프로필

처음에는 프로필이 비어 있다. “이번 메일은 해요체로”는 이번 요청에만 적용된다. 직접 쓴 샘플과 원하는 언어·장르를 지정해 후보를 받을 수 있다. 근거가 맞는 항목, 범위, revision, 저장 위치를 승인한 뒤에만 다음 요청에서 해당 프로필을 명시해 적용한다. 예를 들어 “첨부한 승인 프로필 revision 2를 이 한국어 메일에 적용해줘”라고 요청한다. 철회할 항목을 지정하면 즉시 적용 대상에서 빠진다. [프로필 스키마](references/style-profile.md)

## 개발 검사

소스 체크아웃의 패키지 루트에서 Python 3.11 이상과 표준 라이브러리로 실행한다. 이번 검사에는 Python 3.12.14를 사용했다. `RUN_DIR`은 검증할 실행의 manifest, 응답, 채점 자료가 있는 디렉터리다.

```sh
RUN_DIR=evals/runs/2026-12-04
python evals/check.py lint
python evals/check.py verify --outputs "$RUN_DIR"
python evals/check.py report --outputs "$RUN_DIR"
python evals/test_checker.py
```

검사 종료값은 통과 0, 실패 1, 미완료 2다. 무채점 정상 출력과 대상별 수치 교환은 독립 검토 대상으로 남고, 부정 누락·인용/코드 변조·범위 밖 파일 쓰기·빈 출력은 음성 시험에서 실패한다. 검사기용 합성 출력은 임시 디렉터리에서만 만들며 정식 모델 출력과 구분한다.

소스의 `evals/rubric.md`에 입력·관계·채점·재현 계약이 있다. 본시험은 7장르의 한국어 49건·영어 21건·혼용 14건이다. 보정 14건과 봉인 70건을 분리한다. REG/TR/PK 및 규칙별 회귀 489건은 별도다. 실험군 ID `personal`이 이 스킬을 가리킨다. 본인 승인 프로필 효과, 승인된 인간 편집과의 비교, 품질 우위, 비용 한계는 각각 해당 근거가 필요하다.

원문의 권리 정보는 사례별 `provenance`에 있다. 인간 작성 무수정 대조군 16석 중 10석의 실제 글과 이용 조건을 확인했다. L01·A01·E01·C01·T11·B11은 원문이 비어 있다. 두 독립 검토자가 사전에 무수정으로 합의한 사례는 0건이다. 평가 원문과 개발 자료는 설치본에서 제외한다.

## 환경별 확인 상태

| 환경 | 확인할 경로 | v0.2.0 상태 |
| --- | --- | --- |
| Codex 로컬 CLI/IDE·데스크톱 | 프로젝트의 `.agents/skills/evolved-korean-humanizer/`에서 발견·명시 호출·참조 로딩 | 2026-12-04 격리 설치 사본의 파일 일치 확인. Cloud에 들어 있는 CLI 0.172.0-alpha.2는 세션 초기화 단계에서 읽기 전용 파일시스템 오류를 반환했다. 로컬 네이티브 호출 미확인 |
| Codex Cloud | 같은 코어를 담은 저장소를 새 작업으로 열고 발견·호출 | 2026-12-04 독립 모델 세션에 설치 사본을 지정한 수동 호출 확인. 새 Cloud 작업의 자동 발견은 미측정 |
| ChatGPT Chat / Work | 계정의 비공개 스킬 선택기와 해당 번들 비교 | 계정별 패키징·호출 미측정. 별도 포장 시 같은 SKILL.md와 7개 참조의 SHA-256을 원본과 대조한다. |

이번 실행에서 정적 계약 G0가 통과했다. 보정 L02는 같은 원문으로 기본 모델과 스킬 적용 모델을 각각 3회 호출했다. 정식 채점과 봉인 출력은 없다. G1 보존·G2 품질·G3 비용·G4 호스트 호환성은 미측정이다. 정식 실행의 manifest와 원출력은 소스의 `evals/runs/2026-12-04/`에 있다. 같은 디렉터리의 `manual-smoke.json`은 본시험 외 수동 호출 5건, `checker-fixtures.json`은 검사기 개발용 증거다. `report.json`에 게이트별 판정, `infrastructure.jsonl`에 L02의 응답 전 중단 및 재시도 근거를 남겼다.

버전 0.2.0은 개인 시험판이다. 고정 SHA, 원저작권자와 허가문 전문은 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)에 있다. 신규 작성분에는 [MIT 라이선스](LICENSE)를 적용했다. 배포 주체는 별도 배포 전에 신규 저작권자 표기와 배포 권한을 확인한다.
