# Third-party notices

두 저장소의 고정판에서 채택·수정한 설계와 라이선스 원문을 아래에 기록한다. 이번 버전의 한국어 지시, 예외와 교정 예문은 인계 명세의 결정에 따라 새로 썼다. 개인 설계 v0.1.0의 세 가지 모드와 보존 우선순위를 이어받았다. [Implementation Specification](https://app.notion.com/p/42cd411cdb9781eabd5af82628b93008)

## Humanizer

blader/humanizer v4.0.0, commit `a32f24407364c74c812b43c15926d638bee1e072`. 원본 `SKILL.md` 26개 신호의 적용/예외 판단, 초안 재독, 본문과 변경 설명의 구분을 참고했다. 공통·영어 카드에는 원문에서 실제 독자 문제가 확인되는 조건과 보존 반례를 담았다. [고정 SKILL](https://github.com/blader/humanizer/blob/a32f24407364c74c812b43c15926d638bee1e072/SKILL.md) · [고정 LICENSE](https://github.com/blader/humanizer/blob/a32f24407364c74c812b43c15926d638bee1e072/LICENSE)

```text
MIT License

Copyright (c) 2025 Siqi Chen

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## Korean Humanizer와 Korean Humanizer Deep

dotoridot/korean-humanizer v1.1.0 이후 Unreleased 포함, commit `25070ec920774c4738fa8bd56805ff964d7ab49b`. Deep은 같은 커밋으로 식별한다. 기본판의 `SKILL.md`, `references/ko-ai-signals.md`, 장르별 예시에서 한국어 신호와 예외를 참고했다. Deep의 `skills/korean-humanizer-deep/SKILL.md`에서 독자·목차·선행 정의 확인을 참고했다. 새 카드에는 명세의 137개 행에 대한 결정과 원문 근거를 보존할 조건을 반영했다. [기본 스킬](https://github.com/dotoridot/korean-humanizer/blob/25070ec920774c4738fa8bd56805ff964d7ab49b/SKILL.md) · [카탈로그](https://github.com/dotoridot/korean-humanizer/blob/25070ec920774c4738fa8bd56805ff964d7ab49b/references/ko-ai-signals.md) · [Deep](https://github.com/dotoridot/korean-humanizer/blob/25070ec920774c4738fa8bd56805ff964d7ab49b/skills/korean-humanizer-deep/SKILL.md) · [고정 LICENSE](https://github.com/dotoridot/korean-humanizer/blob/25070ec920774c4738fa8bd56805ff964d7ab49b/LICENSE)

```text
MIT License

Copyright (c) 2026 dotoridot

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## 연구와 규범 자료

다음 출처는 언어 현상과 평가 방법에 대한 근거다. S1–S10의 논문은 관찰의 출처로 인용한다. 런타임의 교정 예문은 독립 작성했다.

| 명세 ID | 참고한 관찰 | 출처 |
| --- | --- | --- |
| S1 | 한국어 장르별 표면 신호 | [KatFishNet, ACL 2025](https://aclanthology.org/2025.acl-long.1030/) |
| S2 | 영한 수동문과 행위자 배경화 | [영한 수동문 번역](https://doi.org/10.15794/jell.2010.56.5.005) |
| S3 | 명시적 인칭 주어의 담화 기능 | [Oh 2007](https://doi.org/10.1177/1461445607079163) · [인칭 주어 연구](https://www.kci.go.kr/kciportal/ci/sereArtiView.kci?sereArticleSearchBean.artiId=ART001938399) |
| S4 | 화자 입장과 높임 전환, 주제와 대조 초점 | [높임 전환](https://www.benjamins.com/catalog/kl.20010.kim) · [은/는과 대조](https://journal.kci.go.kr/semantics/archive/articleView?artiId=ART002826735) |
| S5 | 절 경계를 드러내는 쉼표 | [국립국어원](https://www.korean.go.kr/front/onlineQna/onlineQnaView.do?mn_id=27&pageIndex=1&qna_seq=325878) |
| S6 | 생의학 초록의 집단적 어휘 변화와 도메인 편차 | [Kobak 등](https://pubmed.ncbi.nlm.nih.gov/40601754/) · [El Attar 등, preprint](https://arxiv.org/abs/2606.04177v2) |
| S7 | 분야·학술지에 따른 영어 초록의 평가어와 유보 | [Xie 등](https://doi.org/10.1002/leap.1515) |
| S8 | 충실도·자연스러움·문체의 분리 평가와 순서 편향 | [Mir 등](https://aclanthology.org/N19-1049/) · [평가 가이드](https://developers.openai.com/api/docs/guides/evaluation-best-practices) · [Agent Skills 평가](https://agentskills.io/skill-creation/evaluating-skills) |
| S9 | 명사화의 기능과 관형절 해석 | [명사화 분포](https://www.kci.go.kr/kciportal/landing/article.kci?arti_id=ART000882851) · [구어와 문어](https://www.kci.go.kr/kciportal/landing/article.kci?arti_id=ART003373295) · [관형절 읽기](https://www.kci.go.kr/kciportal/landing/article.kci?arti_id=ART001353947) |
| S10 | 가족 대화의 높임과 화자 태도 | [메신저 담화 분석](https://hub.hku.hk/bitstream/10722/355465/1/content.pdf) |

신규 작성분의 라이선스는 패키지의 [LICENSE](LICENSE)에 있다. 신규 저작권자 표기와 배포 권한은 배포 주체가 공개·별도 포장 전에 확인한다.

## 평가용 발췌와 개발 추적

소스 체크아웃의 `evals/cases.jsonl`에는 권리 확인된 인간 작성 원문이 있다. 해당 레코드의 `provenance`에서 저자·판본/원문 위치·라이선스·이용 조건을 확인할 수 있다. 이 발췌에는 각 출처의 표시, 동일조건 등 개별 이용 조건이 적용된다. 패키지의 MIT는 신규 작성 부분에 적용한다. 설치 예시는 평가 자료를 복사하지 않는다.

한국어 137개 매핑 행은 고정판의 줄 번호를 쓴다. 예를 들어 K037의 동작과 보존 예외는 회귀 `U-K037-P`와 `U-K037-N`에서 확인하고, 각 레코드의 `matrix_cases`로 관련 본시험 ID를 찾는다. H, HW/KW/DW, N, X 규칙도 같은 방식으로 역추적한다. [Rule Mapping Matrix](https://app.notion.com/p/42cd411cdb97818799f6e2f8686db568) · [한국어 1–6](https://app.notion.com/p/42cd411cdb97810996a1e7216c3c6dd2) · [한국어 7–12](https://app.notion.com/p/42cd411cdb978150b95cef10e0bc0e29)
