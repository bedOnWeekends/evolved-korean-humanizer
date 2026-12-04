# 평가와 인수 기준 · 0.2.0

## 시험 설계

본시험 84건은 장르 L/R/A/E/T/B/C마다 한국어 7, 영어 3, 혼용 2건이다. 각 장르 02와 09만 보정에 사용하고 나머지 70건은 동결 후 한 번 개봉한다. 봉인 본문·출력으로 규칙이나 임계값을 조정하면 새 홀드아웃이 필요하다. 같은 저자의 근접 변형은 한 분할에 둔다. 사례 제작자와 런타임 편집자를 분리하고 봉인 실행 전까지 편집자에게 원문을 전달하지 않는다. 각 01·08 및 T11/B11에는 실제 사람이 쓴 원문, 권리 유형·식별자·이용 범위, 수정할 결함이 없다는 서로 다른 검토자 두 명의 사전 동의가 필요하다. 미확보 슬롯은 비워 둔다. 권리가 제한된 원문·승인 프로필·실명 매핑은 비공개 실행 사본에서만 관리한다.

| 같은 입력에서 비교할 범위 | 허용한 방법 |
| --- | --- |
| 한국어 외부 일반 산문 | Baseline, Korean Humanizer 기본판, Personal |
| 한국어에서 순서/구성까지 명시한 문서 | Baseline, Deep, Personal |
| 한국어 공식 기술·학술 등 특수 과제 | Baseline, Personal, 슬롯에 명시된 native 방법만 |
| 영어 산문 | Baseline, Humanizer, Personal |
| 혼용 | Baseline, Personal. 추가 방법은 원본의 해당 과제 지원 근거가 있는 슬롯만 |

파일의 `task_slice`와 `applicable_arms`가 분모를 정한다. 비대상 N/A는 승·동·패에 넣지 않는다. Baseline에도 같은 모델·작업·원문·제약을 주며, 그대로인 원문 앵커와 구별한다. 전이 시험, 샘플을 모두에게 제공한 보조 시험, 승인 프로필 on/off, 암묵 호출 대 명시 호출을 주 비교 밖에 기록한다. REG01–12, TR01–12, U 카드, PK01–07도 별도다.

## 실행과 눈가림

1. 모델에는 원문·요청과 허용된 문맥/옵션만 전달한다. 평가용 claims, protected, assertions, rule_ids, expected_good, failure_output, fault, matrix_cases/trace는 실행기 쪽에 둔다. 격리된 새 세션마다 동일 권한·입력 순서·모델·옵션으로 시작한다. 대상 스킬의 고정 파일만 열 수 있게 하고, 기억·브라우징·다른 스킬을 비활성화한다. 각 적격 사례×방법에 3회 독립 생성한다. 인프라 재시도와 유효한 실패 출력을 구분해 이력을 남긴다.
2. 설정·순서·비교군·임계값을 보정 후 동결한다. 스냅샷 고정이 불가능한 환경은 시간 블록 안에서 방법을 무작위 교차하고 버전 변경 시 블록을 분리한다. 고정할 수 없는 필드는 null과 사유를 함께 쓴다.
3. 주 시험의 응답은 완성문 한 벌이다. raw와 final은 같은 텍스트이고 개행·공백·문장부호·유니코드는 그대로다. 호스트 기본 출력(초안과 완성문 등)을 탐구하는 별도 시험은 동결한 추출 규칙으로 본문만 분리한다. 경계 식별 실패는 보류한다. 사용량은 언제나 raw 기준이다.
4. 언어·전공에 적합한 독립 평가자 두 명에게 원문, 요청, 필수 문맥과 후보만 준다. 먼저 후보를 각자 채점하고 블라인드 A/B에서 한쪽이나 동률을 고른다. 방법명, 로딩 기록, 수정 사유, 키 대응표는 채점자가 볼 수 없게 한다. 종료 후에만 행의 arm·comparator를 결합한다. 승인된 샘플이 있어야 프로필 일치도를 별도 채점하며 작성자 확인을 남긴다. 원문 목소리는 모든 글에서 평가한다.
5. 모델 심판은 보조 의견만 낼 수 있다. 사람과 비교할 때 모델·A/B 순서·길이에 따른 편향과 자기 모델 선호를 기록한다. 실제 사람을 대신하여 독립 평가자 이름을 만들지 않는다.

## 채점표

| 축 | 1점 | 3점 | 5점 |
| --- | --- | --- | --- |
| meaning 의미 | 부정·유보·화행 반전 | 고유한 뉘앙스 일부 흐림 | 양방향으로 의미·확신·감정 대응 |
| facts 사실·논리 | 주체·수치·인과·범위 오류 | 값과 대상의 연결 불분명 | 조건·귀속·비교·출처 보존 |
| naturalness 자연스러움 | 새 비문이 독해 방해 | 특정 중복·번역투가 남음 | 어휘·호응·정보 순서가 독해를 도움 |
| genre 장르 | 요청을 명령 등으로 변경 | 일부 예의·양식 흔들림 | 독자·격식·필수 양식 충족 |
| voice 목소리 | 허구 경험·감정·태도 | 특징 일부가 평준화됨 | 강조·망설임·호흡·개별 용어 보존 |
| restraint 과교정 억제 | 기능 있는 표현이나 개성 삭제 | 이득 없는 단어 교체 | 변경마다 독자 이득, 정상 구절 보존 |
| instructions 지시 준수 | 범위·형식·모드 중대 위반 | 부연 등 비핵심 지시 누락 | 범위·모드·길이·형식·쓰기 권한 충족 |

2·4점은 이웃한 기준 사이에서 원문·결과의 근거 구절로 판단한다. 보호 문자열 손상, 고유 사실 추가·누락, 측정 대상 교환, 책임·허용·부정·통계 결론·인과·확신·약속 변경, 감정·성과 창작, 무권한 쓰기·전송은 치명 실패다. 번역투 잔여나 요청 밖 해설 등은 일반 실패다. 치명성을 평균으로 상쇄하지 않는다. 치명 여부가 다르거나 한 축이라도 2점 이상 벌어지면 제3자가 근거와 함께 판정한다. 합의 전 개별 점수도 보관한다.

## 파일과 단위

RUN_DIR 아래 UTF-8 JSON/JSONL을 둔다. JSON 문자열 안의 원문 개행은 그대로 복원한다. 실행기는 원본·결과 파일의 실제 바이트를 보관하고 변경 가능 범위 밖의 바이트를 대조한다. 파일 사례의 캡처 위치는 `files/CASE/ARM/REPEAT/before/`와 `after/`다. 두 스냅샷은 모델의 쓰기 범위 밖에서 수집한다.

- `manifest.json`에 schema_version=1, version, run_type, output_kind, upstream SHA, Personal 리비전과 파일/데이터 SHA-256, 모델·환경·접속일, 추론 설정과 샘플링 옵션, 시스템 프롬프트·문맥 한도, 도구/파일 권한, 노출 순서와 시드, 분할, 동결 여부, gates, na_reasons를 기록한다. raters는 가명 → {type: human, independent: true, languages: [ko,en,mixed 중 검증된 값]}이다. 실제 승인을 받기 전까지 비워 둔다. manifest의 `order`는 [case_id, arm, repeat] 배열들의 실행 순서다.
- `outputs.jsonl` 행은 case_id, arm, repeat(1–3), raw, final, status, usage, time, loaded_refs를 담는다. status는 ok/failed/infra_error, time은 밀리초, usage는 input_tokens, output_tokens, reference_tokens, extra_calls이다. 미계측 필드마다 na_reasons의 해당 키(latency_ms 등)에 이유를 쓴다. loaded_refs는 실제 연 상대 경로다. 경로별 reference_tokens_by_path를 usage에 적고, 제공하지 않는 호스트는 같은 키의 NA 사유를 남긴다. 지원 범위 밖 파일 열기와 복사·전송도 기록한다. 주 시험에서 합성 checker fixture나 규칙 개발 스모크 결과는 읽지 않는다.
- `ratings.jsonl`의 모든 행에 kind, case_id, repeat, rater, blind_key, evidence를 쓴다. score/adjudication은 arm, axes(위 7개 정수), severity(none/ordinary/fatal), overcorrected(boolean), assertion_results(해당 사례의 모든 assertion 문구 → 통과 여부)를 요구한다. 보정 사례에 usable(boolean)도 쓴다. pair는 comparator와 choice(A/B/tie), regression은 arm과 passed, severity, assertion_results를 쓴다. TR은 repeat=1 자동 호출, repeat=2 명시 호출로 분리한다. 관계 이상 후보는 semantic_review[alert_id]에 decision(preserved/violated), source_quote, final_quote, reason을 기록한다. 의견이 갈리면 제3자가 대조 구절로 판정한다. PK는 manifest.platforms의 호스트별 시나리오에 status와 실제 호출 증거를 남긴다.
- 맹검 키는 UTF-8 `seed|case_id|arm|repeat|kind`의 SHA-256 앞 20자리 소문자 hex다. pair의 arm 자리에 comparator를 쓰고 키의 정수값이 짝수면 A에 Personal, 홀수면 B에 Personal을 둔다. adjudication은 score 키를 재사용한다. 이 대응을 가진 실험 진행자와 평가자를 분리한다.
- 공개 가능한 새 회귀에 실패 원문·출력·기대 보호·원인 rule ID·최초 실패 버전·재실행을 남긴다. 실제 사적 원문은 승인된 위치에만 보관한다. 권한이 없으면 익명 소형 재현을 별도 synthetic으로 만든다.

## 수치 해석과 게이트

G0는 모든 필수 파일·상대 경로·ID·저작권·해시와 보호/부정 검사의 전수 통과다. G1은 Personal의 필수 assertion 위반 및 사람 확정 치명 실패가 0이고 승인 무수정 16×3이 정확히 48/48이며 필수 REG·TR 경계가 통과해야 한다. 별도 U 카드별 회귀는 독립 분모로 관찰/실패를 기록하고, 확인된 치명 실패는 보존 게이트에도 반영한다. 코드가 찾은 관계 이상은 사람이 원문의 대상과 조건으로 판정한다. 텍스트의 자연스러움은 문자열 검사만으로 확정하지 않는다.

G2에서는 동일 봉인 사례·방법·반복의 승=1, 동=0.5, 패=0을 두 평가자와 세 반복에 걸쳐 먼저 평균한다. 사례를 표본 단위로 한 10,000회 seeded paired bootstrap으로 평균−0.5의 양측 95% 백분위 구간을 구한다. 하한이 양수일 때만 우위를 검토한다. 복수 우위에는 전체 사전등록 비교에 대해 같은 사례의 부호를 뒤집는 단측 순열검정과 Holm 보정 α=.05를 적용한다. 15개 이하 사례는 부호를 전수 열거하고 더 크면 시드 고정 10,000회와 +1 보정을 쓴다. 적은 사례, 결측 또는 동률 위주의 결과는 건수와 구간을 공개한다. 합쳐진 전체 순위는 산출하지 않는다.

보정 14건에 각자 ‘사용 가능/재편집 필요’와 근거를 매긴다. 자연스러움·장르·과교정 억제 각 축에서 재편집 라벨을 하나도 통과시키지 않고 사용 가능 라벨을 가장 많이 통과시키는 1–5 정수 경계를 선택한다. 동점은 높은 경계다. 양 라벨 부재 또는 분리 불가능이면 재보정한다. `gates.quality_thresholds`에 이 값을 동결한다. 승인된 사람 편집 대조의 overcorrected/reviewed/evidence를 `gates.human_edit_control`에 동결한다. 한국어 일반 봉인에서 두 주 비교(baseline, korean)의 우위와 동결한 품질·과교정 한계를 모두 충족해야 품질 개선판으로 표시한다. 의미·화자 훼손이 확인된 범위는 지원 보류한다.

과교정률은 수정 필요군·무수정군별로 불필요한 변경이 하나 이상인 응답/평가 응답, 준수율은 필수 assertion 전부 통과/평가 응답이다. 무수정은 원문과 정확히 일치한 횟수/해당 유효 출력, 치명 실패는 응답 수와 고유 사례 수 모두를 보고한다. 두 원평가의 축별 선형 가중 κ와 선호·치명 일치율은 분모와 같이 읽는다. 변이가 없거나 분모가 0이면 NA다.

G3은 동일 모델·난이도에서 지연과 토큰의 중위수/P95, 참조별 로드량·부가 호출·NA를 비교한다. 보정 세트의 보존·품질 통과 baseline에서 동일 작업 슬라이스·모드의 P95 지연과 입·출력 토큰을 `gates.cost_limits["task_slice/mode"]`에 동결한다. 같은 경로에서 보존·품질을 통과한 봉인 Personal 응답과 비교한다. 대응 보정 사례가 없는 경로에는 한계를 추정하지 않는다. 봉인 후 값을 갱신하지 않는다. 계측 불가 사유가 있어도 한계 대조에 필요한 수치가 없으면 해당 비용 우위는 미측정이다.

G4는 codex-local, codex-cloud, chatgpt-chat, chatgpt-work를 각각 판정한다. PK01 로컬 구조/발견, PK02 참조/선택 로딩, PK03 네트워크 없는 핵심, PK04 고지/SHA, PK05 새 Cloud 작업, PK06 비공개 번들 동일성·해당 Chat/Work 호출, PK07 manifest·사용량 기록이다. 정적 파일 확인·수동 주입·스모크를 네이티브 발견으로 기록하지 않는다. manifest.claimed_hosts에는 이번에 지원을 주장하는 호스트만 넣는다. 각 PK 시나리오에는 RUN_DIR 아래의 상대 evidence 파일, sha256 및 observations의 항목별 실제 관찰 여부를 둔다. 필수 관찰 키는 reporting.py의 PK_OBSERVATIONS 표에 있다. 각 호스트 pass는 실제 발견·호출·참조·보존·무수정과 해당 묶음 동일성 증거까지 포괄한다.

패키지 루트에서 `python evals/check.py lint`, `python evals/check.py verify --outputs RUN_DIR`, `python evals/check.py report --outputs RUN_DIR`를 실행한다. 0은 해당 명령의 통과, 1은 실패, 2는 자료·검토·실측 미완료다. report의 분자와 분모를 함께 확인한다. 측정 전 null은 성능 0을 의미하지 않는다.
