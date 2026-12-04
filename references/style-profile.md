# 개인 선호의 적용 범위

기본 프로필은 비어 있다. 원문이 저자의 목소리를 판단할 첫 자료다. 지정되고 읽을 수 있는 파일·첨부만 사용한다. 사용자가 본인 글로 확인한 샘플만 특성 후보의 근거가 된다. 대필·편집본·타인 글·작성자 미상 자료에서 저자 특성을 추론하지 않는다. 한 번의 “이 글처럼 써줘”는 그 세션과 장르 안에서만 반영한다.

## 후보와 승인

샘플 문단에서 관찰한 특징을 언어·장르별로 적는다. 적용 예와 지켜야 할 반례, 출처 문단을 한 쌍으로 제시한다. 사용자가 항목·범위·저장 위치를 승인해야 그 revision을 지속 적용한다. 세션 밖 자동 저장은 하지 않는다. 전문 대신 지정한 참조와 문단 번호를 남길 수 있다.

아래는 승인 절차를 설명하는 합성 데이터다. 설치할 때 읽어 적용하는 기본값으로 쓰지 않는다.

```json
{"schema_version":1,"profile_id":"example-lab","revision":2,"scope":{"language":"ko","genre":"lab"},"state":"approved","samples":[{"ref":"demo","role":"self_authored","scope":"lab"}],"traits":[{"key":"ending","value":"관측은 한다체","evidence":["demo#p2"],"basis":"observed","state":"approved"}],"keep":[{"expression":"판독값","context":"관측 기록","evidence":["demo#p2"],"basis":"explicit","state":"approved"}],"prefer":[],"avoid":[],"approved_revision":2}
```

scope.language는 common/ko/en/mixed, genre는 common 또는 해당 장르 코드다. traits.key에는 sentence_length, vocabulary, terminology, punctuation, ending, register, argument_order, density, preferred_expression을 쓴다. keep은 원문에 있는 표현, prefer는 from/to/context, avoid는 expression/context를 기록한다. 각 항목에 evidence, basis(explicit/observed), state(proposed/approved/revoked)를 둔다. 관찰한 길이·빈도를 목표치로 삼지 않는다.

현재 요청 > 승인된 해당 언어·장르 > 해당 언어 공통 > 사용자 공통 순이다. 승인된 revision과 그 안의 승인 항목만 적용한다. 위 예에서는 관측문의 ‘판독값’을 살리고 메일 속 직접 인용의 종결은 건드리지 않는다. ‘시사한다’를 피한다는 선호도 결과가 입증했다는 단정을 허용하지 않는다. 같은 우선순위의 충돌은 그 축만 원문 유지, 필수일 때만 질문한다. 혼용은 해당 구간에만 반영한다.

수정은 다음 revision의 diff로 제안하고 승인 전에는 직전 승인본을 쓴다. 철회는 즉시 적용을 중단하고 허용된 저장본에서만 정리한다. 원문에 없던 사건·감정·성과를 프로필에서 가져오지 않는다.

추적 · req:F08/F10, rule:HW05/KW11/X03.
