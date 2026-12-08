# 분석 기준

모든 분석기는 `scripts/wm_analyze.py` 의 순수 함수다. 입력은 entry 목록(`load_entries`)과 `now`, 출력은 제안 목록이다.
제안 = `{id, kind, priority, title, why, suggestion, evidence[entry id], data}`. 정렬은 종류 → 우선순위 → 근거 수 → id 로 결정적이다.

## 입력

`track-record/`, `insight-record/`, `release-record/` 의 `*.jsonl`. 깨진 줄은 건너뛰고 통계에 남긴다. `auditlog/`·`worklog/` 는 읽지 않는다(도구 호출 로그라 의미 분석 대상이 아니다).

## 군집 (promotion, workflow)

제목·본문·root_cause 등을 한글 음절 bigram + 영문 토큰으로 쪼개 TF-IDF cosine 유사도를 구하고 single-link 로 묶는다. 외부 의존이 없다.
기본 임계값 0.18 은 실제 work-memory(약 430 entry)에서 같은 원인으로 해결된 TS 가 묶이도록 낮춘 값이다. 군집이 너무 크거나 작으면 `analyze_*` 의 `threshold` 를 조정한다.

## promotion

| 제안 | 조건 |
|---|---|
| EP 후보 | EP/PT/PR 에 참조되지 않은 TS·IN 이 군집 3건 이상. 5건 이상이면 high |
| PT 후보 | 어떤 PT 의 instances 에도 없는 EP 가 군집 2건 이상 |
| PR 후보 | `crystallized-in` 이 없는 PT 중 `metadata.instances` 가 3건 이상 |

"참조됨" = EP/PT/PR 의 `relations`, `metadata.spans/instances/sources/crystallized_from/evidence`, 본문에 적힌 id(옛 십진·hex id 모두), 그리고 **출발 기록 쪽 관계**(IN/TS 가 `analyzed-in`·`generalized-in`·`shows-pattern`·`crystallized-in` 으로 EP/PT/PR 을 가리킴). EP 가 `generalized-in`/`shows-pattern` 으로 PT 를 가리키면 PT 후보에서도 뺀다.

## workflow

| 제안 | 조건 |
|---|---|
| 재발 root cause | `root_cause` 가 비슷한 TS 가 2건 이상(4건 이상이면 high). pattern 의 countermeasures 에 이미 언급된 수를 함께 적는다 |
| 모듈 핫스팟 | 모듈(표기 정규화: `_`↔`-`)에 열린 issue 5건 이상, 또는 3건 이상이고 고위험(열린 것만) 3건 이상 |
| 재발 issue | resolved issue 와 유사도 0.6 이상인 open/fixing issue |

모듈이 없는 issue 는 핫스팟에서 빼고 quality 로 보낸다.

## stale

| 제안 | 조건 |
|---|---|
| 사라진 경로 | UD/AD/PT/PR 본문의 경로 중 탐색 루트 어디에도 없는 것. 탐색 루트는 순서대로 명시 경로 기준(아래 '경로 기준'), 프로젝트 루트, 기록의 `component`/`module` 힌트(같은 이름의 하위 저장소·디렉터리를 먼저), `.gitmodules` 서브모듈, `linked-repos.yaml` 저장소다. 루트에서 못 찾으면 자동 보조를 한 번 더 본다. 어느 루트에도 **최상위 디렉터리가 없는** 경로는 외부 경로·모델 ID 로 보고 건너뛴다(보수적 기준). `metadata.path_missing_acknowledged` 가 있는 entry 와, 옛 경로가 `metadata.moved_paths`(`{옛경로: 새경로}`)에 있고 `moved_paths_verified` 가 있거나 새 경로가 실제로 존재하는 경우는 제외한다 |
| 릴리스 뒤 미확인 | 최신 RN 보다 오래된 구조·정책 UD(`metadata.scope` 가 문자열·리스트 어느 쪽이든 교집합으로 판정) 중 그 RN 으로의 `verified-in`/`invalidated-by` 가 없는 것 |
| supersede 누락 | 같은 모듈의 UD 쌍이 유사도 0.55 이상인데 어떤 관계로도 연결되지 않음 |
| 낮은 확신 AD | 30일 이상, confidence 낮음, `followed-by` 없음 |

### 경로 기준 (v0.18.3)

기록의 경로가 서브모듈 루트가 아니라 그 아래 공통 폴더(예: `04.modules/tok/ontology/`) 기준일 때를 위한 규칙이다. quality 의 끊긴 경로 판정도 같은 규칙을 쓴다.

1. **기록 metadata `path_base`**(문자열 또는 리스트, 프로젝트 루트 기준 상대경로·절대경로): 가장 먼저 탐색한다.
2. **프로젝트 설정** `agent-context/work-memory/linked-repos.yaml` 의 `path_bases`: `{<component>: [경로...], "*": [경로...]}`. 기록의 `component`/`module` 값으로 고르고, `"*"` 는 모든 기록에 붙는다. 이 파일을 쓰는 이유: 프로젝트마다 다른 '연관 저장소 위치' 등록부이고 optimizer 가 이미 탐색 루트용으로 읽으며, `wm_link` 가 모르는 최상위 키를 보존한다. `schema.yaml` 은 스킬에서 복사되는 어휘·형식 정의라 프로젝트 경로를 섞지 않는다.
3. **자동 보조**(기본 켬, `path_base_auto: false` 로 끔): 서브모듈·연관 저장소 루트 **바로 아래 1단계** 폴더 중 경로 전체가 실제로 있는 곳. 모든 루트를 통틀어 그런 폴더가 **정확히 하나일 때만** 인정한다. 프로젝트 루트의 하위 폴더는 보지 않는다(스냅샷·복사본 폴더가 진짜 사라진 경로를 가릴 수 있다). 1·2 의 명시 기준을 하나라도 선언한 기록에는(그 디렉터리가 없어도) 쓰지 않는다(명시가 추측보다 우선).

`"*"` 는 모든 기록에 붙으므로 모든 기록의 자동 보조를 끄고, 최상위 디렉터리 필터도 그 기준으로 넓혀 다른 서브모듈의 기록까지 그 기준으로 판정한다. 서브모듈마다 기준이 다르면 `"*"` 대신 component 매핑을 쓴다.

파일 이름이 바뀐 경로는 어느 기준으로도 찾지 못하므로 계속 보고된다. 이때는 `moved_paths` 가 맞는 처방이다.

## quality

중복 id, 끊긴 relation target, status/severity 누락, 권장 어휘 밖 값(`minor/major` 등), `resolved` 인데 해결 TS 연결 없음, TS 가 연결됐는데 issue 가 open, 60일 넘게 열린 무진행 issue, TS 의 root_cause/fix_summary 누락, issue 와 연결 없는 TS, AD 의 rationale/alternatives/confidence 누락, 표기만 다른 태그, module 누락(5건 이상).

## 모델 요약 (선택)

`draft_pack.json` = `{instruction, expects, stats, proposals[]}`. control plane 은 근거 entry 를 열어 확인하고 `{summary, proposals:{id:{rewrite}}}` 를 `resume` 으로 돌려준다.
`rewrite` 는 해당 제안의 설명을 대체해 `report.md` 에 들어간다. 근거에 없는 사실을 만들지 않는다.
