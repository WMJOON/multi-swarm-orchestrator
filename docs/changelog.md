## v0.19.1 (2026-12-29) — `mso-work-memory` 문서의 저장 형식 표기 정정

### Fixed

- **정본 표기** (`mso-work-memory` 0.18.1): v0.16.0 부터 큐레이션 기록(track-record·insight-record·release-record)의 정본은 `<type>.nt`(N-Triples)인데, `SKILL.md` 의 frontmatter 설명·소개·핵심 원리·폴더 구조·공통 스키마 예시·CLI 설명에는 JSONL 이 정본이라고 남아 있었다. '저장 형식' 절과 실제 동작에 맞췄다.
- `source_path` 는 저장하지 않고 읽을 때 계산한다는 설명을 스키마 예시 앞에 적었다.
- `auditlog`·`worklog` 의 JSONL 표기와 이행 설명은 그대로다. 코드 변경은 없다.

### 알려진 한계

- `SKILL.md` 가 가리키는 `references/cli.md`·`references/lifecycle.md` 가 저장소에 없다(이전부터 끊긴 링크).

## v0.19.0 (2026-12-20) — 실행 이력 기록(`wm_exec.py`)과 지표 어휘(`met:`)

### Added

- **실행 기록 타입 3종** (`mso-work-memory` 0.18.0): `execution-step`(EX-), `workflow-run`(WR-), `run-evaluation`(EV-)을 `metadata-spec.yaml` 에 정의하고 TBox·shapes·`metadata-spec.json` 을 재생성했다. 저장은 `execution/<type>.nt`(N-Triples, 한 기록 한 줄)이며 `CURATED_DIRS` 에 넣지 않아 기존 검증·optimizer·주입은 읽지 않는다.
- **`scripts/wm_exec.py`**: `run-start`·`step-start`·`step-finish`·`run-finish`·`evaluate`·`pending`·`validate`. 쓰기 전에 메타데이터 검사를 하고 오류면 쓰지 않는다. 끝나지 않은 실행의 평가, 한 실행의 두 번째 평가, 노드가 IRI 가 아닌 단계, 끝나지 않은 단계를 가리키는 재시도를 거부한다. 프로젝트 `schema.yaml` 에 새 타입이 없으면 실패한다.
- **`met:` 지표 어휘** (`mso-workflow-optimizer` 1.1.0): `metric-tbox.ttl`, `metric-shapes.ttl`, `execution-metrics.ttl`(지표 정의 6개).
- 시험: `tests/test_wm_exec.py` 12건, `tests/test_metric_vocab.py` 14건.

### 확인

- `wm_gen_vocab.py --check` 동기. mso-work-memory 290 passed, optimizer 42 passed·1 skipped. 엄브렐러·MSO 실제 work-memory 의 `wm_node validate` 결과는 변경 전과 같다.
- 결정 근거: UD-01a28f3e4fe4(`met:`·EX-/WR-·integer), UD-01a28f6b580d(`.nt` 저장), UD-01a28f68807a(H-07·H-11·H-12), ADR D-29·D-30.

## v0.18.7 (2026-12-20) — `wf:version` domain 충돌 정비

### Fixed

- **`wf:version` 의 중복 domain** (`mso-workflow-design` 0.14.6): `workflow-tbox.ttl`(생성기 `schemas_to_tbox.py`)은 `rdfs:domain wf:Project`, `workflow-artifact-layer-tbox.ttl` 은 `rdfs:domain wf:Directory` 를 선언했다. 여러 domain 은 각각 타입을 함의하므로, 두 TBox 를 합쳐 RDFS 추론을 하면 `wf:version` 을 가진 모든 주어가 Project 이자 Directory 가 됐다. 실제 workflow ABox 39개 파일에서 `wf:version` 주어는 Project 22, Workflow 12, Directory 5건이다. 두 곳의 `rdfs:domain` 을 지웠다(`workflow-tbox-v07.ttl` 은 원래 domain 이 없다).

### Added

- **`wf:VersionSubjectShape`** (`workflow-shapes.ttl`, `workflow-shapes-v07.ttl`; v0.7 소스 `references/schemas/v07/shapes.ttl`): `wf:version` 주어가 Project·Directory·Workflow·Artifact 중 하나가 아니면 위반.
- 시험 14건(`tests/test_version_domain.py`): domain 부재, RDFS 추론 뒤 Workflow 타입 유지, 두 shape 파일에서 허용 4종 통과·Step·무타입 위반.

### 확인

- 기존 시험 전체 통과. 실제 workflow ABox 39개 파일의 `validate_abox.py --json` 결과가 v0.18.6 과 파일마다 같다(19개는 이전부터 실패, 이번 변경과 무관).
- v0.19.0(실행 이력 기반 워크플로 최적화)의 선행 정비다. 설계 버전은 기존 `wf:version` 을 그대로 쓴다.

## v0.18.6 (2026-12-11) — 산출물 오류 전파 질의(영향 범위·원인 역추적)

### Added

- **오류 전파 질의** (`mso-workflow-design` 0.14.5): 산출물 하나가 틀렸을 때 다시 해야 할 하류 산출물·Execution(영향 범위)과, 산출물이 기대는 상류 산출물·생산 Execution·주체(원인 역추적)를 여러 단계로 구한다. 정본 `*.abox.ttl` 만 읽고 추론기·`.inferred.ttl` 은 필요 없다.
  - `references/queries/stream-projection.rq`: Stream(`consumed_by`·`produces_to`·`evidence_of`), Rail `reads`·`measured_by`(출발점이 Execution 이 아닐 때), v0.6 `consumes`·`produces` 를 술어 트리플로 메모리 투영한다. Stream 과 Rail 이 `wf:from`/`wf:to` 를 같이 써서 투영 없이 경로를 걸면 제어 흐름(default Rail)을 타고 무관한 Task 로 샌다.
  - `references/queries/artifact-impact.rq`·`artifact-root-cause.rq`: 투영 위에서 `(wf:consumed_by/wf:produces_to|wf:evidence_of)+` 로 따라간다. 순환이 있어도 끝난다. 원인 쪽은 생산자가 없는 상류를 원천(`origin`)으로 표시하고, 주체는 `wf:hasSubject`(없으면 self)·`wf:subjectDetail`, 산출물은 `wf:author` 로 보인다. `.inferred.ttl` 을 쓰는 짧은 변형(`wf:evidence_of+`)은 주석으로 둔다.
  - `wf_resolve.py impact|cause --repo R --iri <Artifact IRI> [--format json|brief]`: 위 질의를 pyoxigraph 로 실행한다(이 두 명령만 pyoxigraph 필요). IRI 가 그래프에 없으면 종료 코드 1.
- 시험 8건(`test_error_propagation.py`, 가상 '교재 제작' workflow 3개 + v0.6 노드: workflow 경계·분기·합류, 제어 Rail 누출 없음, Execution 단위, 원인·원천·주체, 순환 종료, CLI, `.rq` 단독 실행, Execution 출발 Rail 제외). 수정 전 코드에서 기능 시험 7건 실패.
- 총 리스크(재실행·후속 승인 단계의 시간·비용 합) 산출은 설계 초안, 미구현.

### 알려진 한계

- 단위가 Execution 이다. 입력 하나만 틀려도 그 Execution 의 모든 출력을 영향으로 본다(의도한 과대 근사, 시험으로 고정). 산출물 단위로 좁히려면 명시 `evidence_of` 가 필요하다.
- v0.7 Execution 에는 사람 단위 담당자(owner) 속성이 없어 주체는 `hasSubject`·`subjectDetail`·`author` 로만 보인다.
- v0.6 `wf:measures`·`wf:check`(Eval 입력)는 투영하지 않는다.
- artifact registry(`agent-context/index/*.abox.ttl`)는 읽지 않는다(`wf_resolve` 의 기존 범위 `agent-context/workflow/**/*.abox.ttl`).

## v0.18.5 (2026-12-11) — artifact-stream-report 의 v0.7 artifact 이름·유형을 artifact registry 에서

### Fixed

- **v0.7 artifact 표시** (`mso-graph-observability` 0.12.3): `artifact-stream-report.md` 가 locator 없는 v0.7 artifact 를 `deliverable:<해시>` 로, 유형을 모두 `document` 로 적었다(label 문자열로 유형을 추론했기 때문). 이제 artifact registry(`agent-context/index/*.abox.ttl` 합집합의 `wf:RegisteredArtifact`, `validate_artifact_layer` 와 같은 범위)를 읽어 이름 = registry id(IRI 로컬 이름, `check_artifact_index.artifact_id` 와 같은 규칙), Detail = registry label(없으면 workflow label), 유형 = `wf:hasArtifactType` 으로 적는다.
- **registry 에만 선언된 artifact 의 Rail `reads` 입력 누락**: `observe_v07.artifact_io` 가 Rail 출발점을 workflow 그래프의 `wf:Artifact` 선언으로만 판정해, registry 에만 선언된 artifact 를 읽는 입력이 빠졌다. registry IRI 도 artifact 로 본다(`artifact_io(g, known_artifacts)`, 인자 없으면 기존 동작).

### Added

- **유형 `unregistered`**: registry 에 없고 `wf:artifactType` 도 없는 v0.7 artifact 는 IRI 로컬 이름 + 유형 `unregistered`, 힌트 `unregistered artifact`(제안: registry 등록 또는 `wf:artifactType` 선언)로 적고, Summary 에 미등록 수 한 줄을 더한다(v0.7 에만 나온다). label 로 유형을 추측하지 않는 이유: 추측이 이번 결함(모두 document)의 원인이었고, 미등록은 registry 정비 대상이라는 신호가 더 유용하다.
- `load_artifact_registry`(pyoxigraph SPARQL, 없으면 rdflib 같은 질의). 시험 4건(`test_artifact_report_v07.py`, 가상 '주방' workflow + registry Table·Tool·Document·EventStore, 미등록 2개): 수정 전 코드에서 4건 모두 실패.

### 알려진 한계

- 미등록이지만 `wf:artifactType` 이 있는 artifact 는 그 유형으로 적히고 미등록 표시가 행에 드러나지 않는다(Summary 미등록 수에도 들어가지 않음).
- registry 는 `--root` 아래 `agent-context/index/` 만 읽는다. 다른 위치의 registry 는 아직 지정할 수 없다.
- 미등록 artifact 끼리 IRI 로컬 이름이 같으면(이름공간만 다른 경우) 한 행으로 합쳐진다.
- v0.7 native 그래프 뷰(`artifact-stream-graph.md`)의 노드 이름은 이번 변경 대상이 아니다.
- registry 매칭은 전체 IRI 일치다(check_artifact_index 는 로컬 이름 비교). 실사용 저장소에서는 v0.7 artifact 30개 모두 매칭, 미등록 0.
- 등록 artifact 는 registry 가 locator 보다 우선이라, 같은 locator 의 여러 IRI 를 묶는 v0.18.4 동작이 적용되지 않는다.

## v0.18.4 (2026-12-10) — observe_graph·check_artifact_index v0.7 어휘(Task·Stream·Rail) 지원

### Fixed

- **`observe_graph.py` scope·artifact 집계** (`mso-graph-observability` 0.12.2): `workflow_scopes` 가 v0.6 클래스(Phase·Step·Decision·Eval·Event·Group)의 node URI 에서만 scope 를 뽑아, Task 만 있는 v0.7 workflow 는 scope 로 잡히지 않았다. `collect_data_streams`·`data_keys` 는 `wf:directory`/`dirPath`·`wf:produces`/`consumes`·`wf:deliverables` 만 읽어 Stream 을 0건으로 셌다(실사용 저장소에서 workflowType 이 있는 workflow 9개 중 scope 5개, Stream 집계 0건). 이제 v0.7 은 `wf_v07.py` 대응표대로 읽는다.
  - scope = `wf:workflowType` 이 있는 workflow 의 `wf:has` Execution 멤버(Start/End/Artifact 제외). scope 이름은 v0.7 native 렌더와 같은 `observe_v07.v07_workflows` 값이고, v0.7 멤버는 URI 기반 scope 계산에서 뺀다.
  - 생산 = Stream `produces_to`, 소비 = Stream `consumed_by` + Rail `reads`/`measured_by`. `evidence_of` 는 v0.6 등가물이 없어 제외한다.
  - Artifact 는 `wf:locator` 로 묶고(같은 파일을 가리키는 여러 IRI 가 한 데이터 노드), 없으면 IRI·label 로 둔다. subgraph index 의 Workflows 수에 v0.7 workflow 를 포함한다.
- **`check_artifact_index.py` 참조 0건** (`mso-scaffold-design` 0.13.1): literal 값(`wf:locator` 등)만 읽어, Artifact 를 locator 없이 IRI 로만 참조하는 v0.7 workflow 에서 참조가 0건이었다(실사용 저장소: Artifact 24개, locator 0개). 이제 locator 가 workflow 디렉토리 어디에도 없는 Artifact(선언 또는 Stream·소비 Rail 끝점)는 IRI 마지막 세그먼트(artifact id)를 참조값(속성 칸 `artifact`)으로 보고 index registry id 와 맞춘다. 실사용 저장소에서 0건 → 43건(고유 29개, 모두 mapped-registry).

### Added

- **공용 헬퍼** `observe_v07.scope_members`·`artifact_io`·`is_execution`: observe_graph 의 v0.6 관측 경로가 v0.7 멤버·입출력을 읽을 때 쓴다.
- **판정 `unmapped-artifact`**: artifact id 가 registry 에 없으면 이 상태로 보고하고 `--strict` 에서 실패한다(현재 `--strict` 호출 훅·스크립트 없음).
- 시험: observability 4건(`test_observe_v07_vocab.py`, 가상 fixture v0.7 workflow 5개·v0.6 ABox 1개: scope 수, Stream·Rail 입출력 수, workflow 간 연결, end-to-end 출력 폴더, v0.6 결과 고정값), scaffold 3건(IRI 참조·registry 매칭, unmapped-artifact strict 실패, v0.6 참조 수 유지). 수정 전 코드에서 v0.7 시험 5건이 실패하고 v0.6 시험은 전후 모두 통과한다. v0.6 입력의 전체 산출물은 수정 전과 같다(README 실행 경로만 다름).

### 알려진 한계

- v0.6·v0.7 ABox 가 한 디렉토리에 섞이면(마이그레이션 중) 두 표현이 함께 집계된다. locator 가 같으면 한 ref 로 묶이고, 다르면 중복될 수 있다.
- v0.7 locator 가 URL 이면 기존 `local_file` 정규화가 `https:/…` 로 표기한다(v0.6 dirPath 와 같은 동작).
- `wf:workflowType` 이 없는 v0.7 workflow 는 scope 가 되지 않는다(native 렌더 기준과 같음).
- `check_artifact_index` 는 workflow 디렉토리의 최상위 `*.ttl` 만 읽는다(observe 는 하위 폴더까지 읽음).
- `workflow-subgraph-index.md` 에 v0.7 scope 가 표와 'v0.7 Rail/Stream Scopes (native)' 절에 두 번 나온다(링크 대상은 같다).
- 새 질의는 기존 rdflib 그래프에서 observe_v07 헬퍼를 재사용했고 pyoxigraph SPARQL 은 추가하지 않았다.

## v0.18.3 (2026-12-08) — optimizer 경로 기준(path_base): 서브모듈 아래 공통 폴더 기준 경로 오탐 수정

### Fixed

- **`wm_analyze.py` stale·quality 경로 판정** (`mso-workflow-optimizer` 1.0.5): v0.18.2 는 서브모듈 루트까지만 찾아, 기록의 경로가 서브모듈 아래 공통 폴더(예: `04.modules/tok/ontology/`) 기준이면 여전히 '사라진 경로'로 오탐했다(실사용 저장소에서 서브모듈 경로 후보 10건 중 8건). 경로 기준을 세 단계로 찾는다.
  1. 기록 metadata `path_base`(문자열·리스트, 프로젝트 루트 기준): 가장 먼저 탐색한다.
  2. `linked-repos.yaml` 의 `path_bases: {<component>: [...], "*": [...]}`: component/module 값으로 고르고 `"*"` 는 모든 기록에 붙는다. 스킬에서 복사되는 `schema.yaml` 대신 이 파일에 둔 이유는 프로젝트별 연관 저장소 위치 등록부이고, optimizer 가 이미 탐색 루트용으로 읽으며, `wm_link` 가 모르는 최상위 키를 보존하기 때문이다.
  3. 자동 보조(기본 켬, `path_base_auto: false` 로 끔): 서브모듈·연관 저장소 루트 바로 아래 1단계 폴더 중 경로 전체가 있는 곳을, 모든 루트를 통틀어 정확히 하나일 때만 인정한다. 프로젝트 루트 하위는 보지 않는다. 명시 기준(1·2)을 선언한 기록에는(디렉터리가 없어도) 쓰지 않는다. `"*"` 는 모든 기록에 붙어 자동 보조를 모두 끄므로, 서브모듈마다 기준이 다르면 component 매핑을 쓴다.
- quality 의 끊긴 경로 판정이 v0.18.2 changelog 와 달리 기록별 힌트를 쓰지 않았다. 이제 stale 과 같은 기록별 루트·자동 보조 규칙을 쓴다.

### Added

- **metadata 명세 `path_base`** (`mso-work-memory` 0.17.5): `common` 에 `{property: pathBase, datatype: string, multiple: true}` 를 추가해 `wm_node validate` 가 명세에 없는 키로 경고하지 않는다. `wm_gen_vocab.py` 로 TBox·shapes·`metadata-spec.json` 을 다시 생성했다.
- 시험: optimizer 7건(공통 폴더 기준 경로 오탐 아님·진짜 사라진 경로 보고, 모호하면 자동 보조 안 씀, metadata path_base 우선·자동 보조 차단, `linked-repos.yaml` `path_bases` 의 component·`"*"`·자동 끔, quality 끊긴 경로 같은 규칙, .nt 저장소 왕복 후 판정, 없는 디렉터리를 선언해도 자동 보조 차단), work-memory 1건(path_base 문자열·리스트 경고 없음, 빈 값 오류).

### 알려진 한계

- 파일 이름이 바뀐 경로는 어느 기준으로도 찾지 못해 계속 보고된다. 이때는 `moved_paths` 를 쓴다.
- 명시 기준은 최상위 디렉터리 필터에도 쓰이므로, 예전에 '외부 경로'로 건너뛰던 경로 중 그 기준 아래에서 이름이 바뀐 것이 새로 보고될 수 있다(진짜 양성). 자동 보조는 이 필터를 넓히지 않는다.
- 루트 `tests/test_skill_interactions.py::test_readme_reflects_current_version_and_structure` 는 README 헤더(v0.17)가 changelog 최신 minor(v0.18)와 달라 이 변경 전부터 실패한다.

## v0.18.2 (2026-12-08) — optimizer 오탐·멈춤 수정, relate 무효 관계 정리, validate 경로 선택

### Fixed

- **`wm_analyze.py analyze_stale`** (`mso-workflow-optimizer` 1.0.4): 사라진 경로를 프로젝트 루트 기준으로만 찾아, 서브모듈 기준 상대경로를 인용한 결정을 '사라진 경로'로 오탐했다. 이제 기록의 `component`/`module` 힌트, `.gitmodules` 서브모듈, `linked-repos.yaml` 저장소 루트도 찾는다. 어느 루트에도 최상위 디렉터리가 없으면 예전처럼 외부 경로로 보고 건너뛴다. quality 의 끊긴 경로 판정도 같은 루트를 쓴다.
- **`analyze_promotion`**: 회고됨 판정이 EP/PT/PR 쪽 관계의 대상만 모아, 출발 기록에 단 관계(IN ──analyzed-in──> EP)를 놓쳐 이미 분석된 IN 을 EP 후보로 재제안했다. 출발 기록 쪽 관계도 본다. 본문·metadata 의 id 추출 정규식이 십진 id 만 잡아 v0.16.0 hex id 를 놓쳤고, 캡처 그룹 때문에 문자열 metadata 에서는 `findall` 이 접두어("TS")만 돌려줘 십진 id 도 놓쳤다. 둘 다 고쳤다.
- **scope 가 리스트인 기록에서 그래프 전체가 멈춤**: `metadata.scope in {...}` 이 리스트 값에서 `TypeError: unhashable type: 'list'` 를 냈다. metadata 값을 문자열·리스트·None 모두 집합으로 정규화해 교집합으로 판정한다(`_vals`/`_meta_in`). 같은 패턴의 status/severity 판정(workflow 핫스팟·재발, quality, stats)도 함께 바꿨다. mso-work-memory 쪽(`wm_metadata`, `wm_context`, `wm_migrate_fields`)은 이미 리스트를 처리해 변경 없음.

### Added

- **`wm_node.py relate --prune-invalid`** (`mso-work-memory` 0.17.4): 빈/누락 target, 모르는 type, 형식이 깨진 관계를 한 번에 지운다(.nt·jsonl 모두). `relate <id> <type> "" --remove`(또는 target 생략)는 빈·누락 target 관계를 지운다. 허용된 type 이라도 빈 target 관계는 새로 저장하지 않는다.
- **`wm_node.py validate [path]`**: path 를 선택 인자로 바꿨다. 생략하면 `WORKMEM_DIR`(없으면 `./agent-context/work-memory`)를 검증한다.
- 시험: optimizer 5건(서브모듈 경로, linked-repos·component 힌트, 출발 쪽 analyzed-in, hex id metadata, 리스트 metadata), work-memory 5건(빈 target 제거, prune-invalid jsonl·.nt, 빈 target 저장 거부, validate 기본 경로).

### 알려진 한계

- '릴리스 뒤 미확인'은 scope `structural`/`policy` 를 찾는데, 현행 scope 어휘(repository·workflow·task 등)에는 이 값이 없어 옛 기록에서만 걸린다. 어휘 대응은 별도 결정이 필요하다.

## v0.18.1 (2026-12-08) — 자동 커밋 훅이 iCloud 충돌 사본을 커밋하지 않음, relate 관계 종류 검사

### Fixed

- **`hooks/commit-work-memory.sh`** (`mso-work-memory` 0.17.3): work-memory 폴더를 통째로 `git add` 하면서 다른 기기에서 생긴 iCloud/Finder 충돌 사본("이름 2.jsonl", "이름 3.nt", ".gitkeep 2")까지 커밋했다. 사본에 든 기록이 원본과 중복으로 쌓였다. 이제 새로 추가되는 파일 중 이름이 " 숫자"(확장자 앞 포함)로 끝나는 것은 스테이징에서 뺀다. 이미 추적 중인 파일은 건드리지 않는다. 시험 1건 추가(`test_nested_work_memory_hooks.py`).
- **`wm_node.py relate`**: 모르는 관계 종류를 경고만 하고 저장해, validate 의 [REL] 오류가 정본에 남고 지울 방법이 없었다. 이제 거부하고, 인자 순서가 바뀐 경우(`relate <source> <type> <target>`)를 안내한다. `--remove` 로 관계를 지울 수 있다(옛 잘못된 관계 포함). 시험 추가(`test_wm_node_relate.py`).

### 업그레이드

- copy-form 으로 설치한 프로젝트는 `.claude/scripts/commit-work-memory.sh`(Codex 는 `.codex/scripts/`)를 새 훅으로 바꾼다. 저장소 `.gitignore` 에 `* [0-9]`, `* [0-9].*` 를 함께 두면 손으로 하는 `git add` 도 막힌다.

## v0.18.0 (2026-12-04) — 루트 번호 접두어 단독 소유 검사, copy-form 훅의 TTL index 읽기

ADR: `planning/mso-v0.18.0-ADR-numbering-ownership.md`

### Added

- **`wf:numberingPattern`** (`mso-scaffold-design` 0.13.0, `mso-workflow-design` 0.14.4): 루트 노드의 선택 속성(YAML `project.numbering_pattern`). 값이 있으면 루트 번호 하나를 폴더 하나만 쓴다. `sf_node.py inventory` 는 실제 폴더(선언 여부 무관)의 번호 중복을 `[NUMBERING]` 으로, `validate` 는 루트 모듈 선언의 번호 중복을 ERROR 로 보고한다. 하위 폴더(`99_history/*` 등)는 검사하지 않는다. 속성이 없으면 동작 불변.
- TBox·`index_ttl.py`(읽기)·`index_yaml_to_ttl.py`(쓰기)가 `numberingPattern` 을 다룬다.
- 시험: 00 두 폴더 실패, 미선언 중복 폴더 실패, 히스토리 안 중복 통과, 메타·번호 없는 폴더 무시, 패턴 없음 무검사, 로더 왕복, 훅 보고.

### Fixed

- `init.py --hook`(`mso-repository-setup` 0.13.4): copy-form 으로 복사한 `sf_node.py` 가 형제 스킬의 `index_ttl.py` 를 찾지 못해 정본 `index.abox.ttl` 을 YAML 로 읽다 실패했다. `index_ttl.py` 를 `sf_node.py` 옆에 함께 복사한다. 로더가 없으면 `sf_node.py` 는 YAML 로 오독하지 않고 원인을 밝힌 오류를 낸다. 시험 1건 추가.

## v0.17.2 (2026-12-01) — Turtle 긴 문자열 닫힘 따옴표 규격화, 연관 저장소 점검의 .nt 인식

### Fixed

- `wm_to_ttl.py` 가 rdflib 직렬화 결과를 그대로 쓰면, 내용이 큰따옴표로 끝나는 삼중 따옴표 문자열이 따옴표 4개 이상으로 닫혀 PyOxigraph 같은 엄격한 파서가 읽지 못했다. `serialize_turtle()` 이 내용 쪽 따옴표를 `\"` 로 이스케이프한다. 시험 `test_wm_to_ttl_turtle_quotes.py` 추가.
- `hooks/work-memory-check.sh` 의 연관 저장소 점검이 track-record·insight-record 의 `*.jsonl` 만 보고 최신 기록 시각을 계산했다. v0.16 정본인 `*.nt` 와 이행 전 `*.jsonl` 을 함께 본다.

## v0.17.1 (2026-11-29) — 복사본(copy-form) 설치에서도 `cursor set --repo` 동작

### Fixed

- `wm_context.py cursor set --repo` 가 `.claude/scripts` 같은 복사본 설치에서 `wf_resolve.py` 를 찾지 못해 실패했다. 이제 찾는 순서는 (1) 스크립트 옆 `wf_resolve.py`(복사본), (2) 스킬 레이아웃의 `mso-workflow-design/scripts`, (3) `~/.claude/skills/mso-workflow-design/scripts` 다. 모두 없으면 아무것도 쓰지 않고 실패한다.
- 시험 1건 추가: 복사본 디렉터리(`wm_context`·`wm_store`·`metadata-spec`·`wf_resolve`)에서 `cursor set --repo` 가 대상 저장소에 WL 을 쓴다.

## v0.17.0 (2026-11-29) — 워크플로 노드 전이를 해당 저장소의 worklog(N-Triples)에 기록

### Added

- **`cursor set --repo <저장소>`** (`mso-work-memory`): 노드를 옮기면 그 노드가 속한 저장소의 `agent-context/work-memory/worklog/worklog.nt` 에 WL 한 건을 덧붙인다. 노드·워크플로·직전 노드는 ABox IRI 객체로 적는다(`nodeIri`·`workflowIri`·`fromNodeIri`, `sh:nodeKind sh:IRI`). 해석은 `mso-workflow-design/scripts/wf_resolve.py` 의 `find_nodes`·`workflow_of` 가 한다.
- `metadata-spec.yaml` 에 `worklog` 타입과 `WorkflowNode` 범위(IRI)를 추가했다. TBox·shapes·spec JSON 은 `wm_gen_vocab.py` 로 생성했다.
- 시험 6건(`tests/test_wm_worklog_transition.py`): 대상 저장소에만 기록, 해석 실패 시 무기록, work-memory 없는 저장소, 직전 노드 연결, SHACL 적합, 훅의 대상 저장소 주입.

### Changed

- **`workflow-context-hook.py`**: 커서에 `repo` 가 있으면 그 저장소의 work-memory 에서 주입한다.
- 노드 모드(`mapped_only`) 주입이 `worklog` 를 포함한다(노드에 매핑된 전이 기록만 걸린다).
- `--repo` 가 없는 `cursor set` 은 기존 동작을 유지한다.

### Not included

- 다른 저장소의 WL 은 자동 커밋되지 않는다. 각 저장소에서 직접 커밋한다.
- `.claude/` 아래 훅 사본(`sync-hooks`)은 이 릴리스에서 갱신하지 않는다. 승격 뒤 반영한다.

# 변경 이력

## v0.16.5 (2026-11-29) — `scaffold-check.sh` 훅 출력을 JSON 으로 (Codex/Claude `invalid post-tool-use JSON output` 수정)

> 훅 실행 때 일반 텍스트를 stdout 으로 내면 훅 출력을 JSON 으로 파싱하는 Codex·Claude Code 가 "invalid post-tool-use JSON output" 으로 처리했다.

### Fixed

- **`mso-scaffold-design` v0.12.2 (`hooks/scaffold-check.sh`)**: 표준입력 JSON 의 `hook_event_name` 이 있으면(훅 실행) 불일치 보고서를 `{"hookSpecificOutput": {"hookEventName": ..., "additionalContext": ...}}` JSON 으로 내보낸다. 이벤트가 없는 수동 실행은 이전처럼 일반 텍스트다. 명령 안내의 따옴표를 큰따옴표에서 작은따옴표로 바꿨다(JSON 안에서 읽기 쉽게).
- 시험 3건 추가(`tests/test_scaffold_check_hook.py`): 훅 실행의 JSON 출력(PostToolUse, SessionStart), 수동 실행의 일반 텍스트, 정상일 때 두 모드 모두 무출력. 수정 전 스크립트에서는 첫 시험이 실패한다.

## v0.16.4 (2026-11-29) — Antigravity(`agy`) provider 실규격 정합 및 standing-context 훅 패리티

> (작업은 2026-11-20 에 이뤄졌고, 그 사이 v0.16.3 이 먼저 나가 v0.16.4 로 낸다.) Antigravity(`agy` CLI / 2.0) 공식 `hooks.json` 규격(hook 프로세스 `cwd`, 도구명·PascalCase 인자, `lastUserInput`, `continuationActive`)과 v0.16.0 에서 추가된 `standing-context-hook.py` 를 `--provider antigravity` 에 맞춰 정합화했다.

### Fixed & Changed

- **`mso-work-memory` v0.12.2 (`hooks/adapter_antigravity.py`, `hooks/uug-context-hook.py`)**:
  - **도구명·인자 정규화**: `write_file` → `Write`, `edit_file` → `Edit` 매핑을 추가하고, Antigravity 의 PascalCase 도구 인자(`CommandLine` → `command`, `Path`/`TargetFile` → `file_path`)를 보강해 `auditlog.py` 가 빈 요약 대신 실제 명령과 파일 경로를 기록한다.
  - **`PreInvocation` 발화 추출**: 공통 입력 필드 `lastUserInput` 을 우선 사용하고, 폴백인 `transcript.jsonl` 파서도 Antigravity 실제 레코드 형식(`type: "USER_INPUT"` / `source: "USER_EXPLICIT"`)을 인식한다.
  - **`Stop` 무한루프 방지**: `continuationActive` 입력 필드를 `stop_hook_active` 로 전달한다.
  - **실행 `cwd` 및 경로 해석**: Antigravity 는 `hooks.json` 이 위치한 디렉터리(`.agents/`)를 hook 프로세스 `cwd` 로 삼으므로, `adapter_antigravity.py` 가 대상 스크립트를 `project_dir` 및 어댑터 자신의 디렉터리 기준으로도 해석하고 하위 훅 실행 `cwd` 를 `project_dir` 로 고정한다.
  - **전역 스킬 탐색 경로**: `uug-context-hook.py` 의 `UG_CANDIDATES` 에 `~/.gemini/config/skills/` 및 `~/.gemini/antigravity/skills/` 를 추가했다.
- **`mso-repository-setup` v0.13.3 (`scripts/init.py`)**:
  - **`standing-context-hook.py` 등록**: `--hook --provider antigravity` 시 `PreInvocation`(`session` 모드)에 `standing-context-hook.py` 를 등록해 Claude/Codex 와 패리티를 맞췄다.
  - **`PostToolUse` matcher 확장**: `run_command|write_file|edit_file|write_to_file|replace_file_content|multi_replace_file_content`.
  - **`.agents/hooks.json` `cwd` 보정**: 명령 앞에 `[ -d .agents ] || cd ..; ` 를 붙여 hook 프로세스 `cwd` 가 `.agents/` 여도 프로젝트 루트 기준으로 어댑터를 호출한다.
  - **전역 스킬 탐색 후보**: `_hook_candidates`, `_find_uug_ug`, `_scaffold_skill_candidates` 에 `~/.gemini/config/skills/` 와 `~/.gemini/antigravity/skills/` 를 추가했다.
- **`mso-scaffold-design` v0.12.1 (`hooks/scaffold-check.sh`)**:
  - `sf_node.py` 전역 스킬 탐색 경로에 `~/.gemini/config/skills/` 와 `~/.gemini/antigravity/skills/` 를 추가했다.

## v0.16.3 (2026-11-29) — 워크플로 노드·워크플로 IRI 리졸버 (`wf_resolve.py`)

> UUG 같은 호출자가 `라벨 → IRI` 까지만 알고, 그 IRI 가 무엇인지는 MSO 가 답하도록 해석을 MSO 쪽으로 모았다. 호출자가 ABox 형식(v0.6·v0.7, 하위 폴더, 흐름 순서, 판단 기준 문장)을 따로 알아 어휘가 바뀔 때마다 깨지던 문제를 없앤다.

### Added

- **`mso-workflow-design` v0.14.3 — `scripts/wf_resolve.py`**: 저장소 워크플로 ABox(`agent-context/workflow/**/*.abox.ttl`)를 읽기 전용으로 해석한다. v0.6(`hasNode`·`Step`)과 v0.7(`inWorkflow`·`Execution`·`Edge`) 형식을 모두 읽고 하위 폴더도 읽는다.
  - `resolve --repo R --iri IRI [--step N] [--format json|brief]`: 종류(`workflow`/`execution-task`/`decision`/`eval`/`event`, `rdf:type` 으로 판별), label, 절차 문구(`instruction` → `description` → `decisionCriteria`), 소속 워크플로. 워크플로는 흐름 순서(`wf:next`·분기·`wf:Edge`)의 단계 목록과 첫 단계를 주고 나머지는 `--step N` 으로 펼친다(요약 우선).
  - `list`, `find`, `check`(해석 안 되는 IRI 가 있으면 종료 코드 1).
  - 테스트 9건 추가.

### 알려진 후속

- `wm_context.py node --ttl` 의 `node_fields_from_ttl` 은 v0.6 한 파일만 읽는다. v0.7 ABox 를 다루려면 이 리졸버로 이전한다.

## v0.16.1 (2026-11-18) — 투영 회귀 수정 (존재하지 않는 대상의 `references`)

> v0.16.0 에서 relation 대상 판정을 알려진 id 형식으로 좁히면서 생긴 회귀다. 실제 기록(이행 후)의 SHACL 검증에서 발견했다.

### Fixed

- **`mso-work-memory` v0.12.1**: `references` 가 투영에 없는 기록(런타임 로그 `WL-…`/`AU-…` 등 로드되지 않은 entry)을 가리키면 entry 링크가 되어 코어 shape(`references` 는 Entry 또는 ExternalReference)를 위반했다(이행 후 `wm_to_ttl.py validate` 가 `Conforms: False`). 이제 대상이 로드된 entry 일 때만 entry 링크이고, 아니면 외부 참조로 투영한다(원문은 `wm:externalValue` 로 보존). 이전 구현과 같은 동작이다.
- 참고(데이터 문제, 코드 아님): 일부 프로젝트의 release-note 가 `verified-in` 으로 release-note 가 아닌 기록(UD)을 가리키는 방향 오류가 있어 SHACL 이 그 위반을 계속 보고한다(옛 구현도 동일). 방향을 바로잡거나 `UD → verified-in → RN` 으로 옮겨야 한다.

## v0.16.0 (2026-11-18) — work-memory: 점진적 주입, N-Triples 정본, 타입별 metadata 명세, SPARQL 질의

> 기록을 "펼칠지 판단하는 문구(`description`)"와 "본문(`content`)"으로 나누고, 훅은 요약 목록만 넣는다. 폐기된 기록은 파생 속성으로 걸러 낸다. work-memory schema 는 **v1.4.0** 이다. 설계 근거는 `planning/mso-v0.16.0-SPEC-memory-progressive-disclosure.md`.

### Changed (호환 변경 — 읽기는 옛 필드를 폴백으로 계속 인정)

- **`mso-work-memory` v0.12.0 — schema v1.4.0**
  - `title` → `description`(필수, 최대 200자), `text` → `content`. 읽는 쪽(`wm_node`, `wm_context`, `wm_release`, `wm_to_ttl`, `simple_kb`, optimizer, `pattern_to_workflow_draft`)은 `description or title`, `content or text` 로 읽는다. 쓰기는 새 필드만 쓴다.
  - `wm_node.py new --description/--content/--node`. `--title`/`--text` 는 deprecated 별칭(경고 후 매핑). 200자 초과는 `new` 가 거절하고 `validate` 가 `[LEN]` 으로 보고한다. 최상위 선택 필드 `node`(list[str])는 `validate` 가 타입을 검사한다.
  - `auditlog`/`worklog`(런타임 로그)는 필드명을 바꾸지 않는다.
  - TTL: `wm:description`(SHACL `sh:maxLength 200`), `wm:content`, `wm:relatedNode`, `wm:relatedNodeId`. `wm:title`/`wm:text` 는 `owl:deprecated` 이며 더 이상 내보내지 않는다.
- **주입(훅)이 요약 우선·매핑 전용으로 바뀐다.** `workflow-context-hook.py`:
  - 커서 node 에 매핑된(`entry.node`) 기록의 `id [type] description` 목록만 넣는다. **매핑이 없으면 침묵**한다(`MSO_WORKFLOW_CONTEXT_FALLBACK=score` 로 이전 점수 폴백 opt-in). 본문은 `wm_context.py show <id>` 로 펼친다.
  - 총량 예산 `MSO_WORKFLOW_CONTEXT_MAX_CHARS`(기본 1200), 같은 세션 중복 방지(UserPromptSubmit stdin 의 `session_id`; 없으면 중복 방지 없이 동작).
  - `superseded`/`invalidated` 기록은 제외한다. `suspended`(롤백으로 무효화가 보류된 재유효 후보)는 제외하지 않는다.

### Changed (저장 형식 — 계약 변경)

- **큐레이션 기록의 정본이 N-Triples(`<dir>/<type>.nt`)가 된다.** track-record·insight-record·release-record 는 한 줄에 triple 하나(Turtle 의 부분집합 = TTL)로 저장하고, `auditlog`/`worklog`(런타임 로그)는 JSONL 을 유지한다. 투영 단계(JSONL → TTL)가 사라져 정본과 투영이 어긋나지 않는다.
- **쓰기·편집은 스크립트로만**: `wm_node.py new`(append), `relate`/`map-node`/**`edit`(신규)**(제자리 교체, 위치 유지, 원자적). `show --nt`. 이행 전 `<type>.jsonl` 도 계속 읽힌다(공존 가능).
- **기록 ↔ triple 변환 규칙은 `scripts/wm_store.py`(stdlib) 한 곳**. 손실 없는 왕복을 테스트로 고정했다(줄바꿈·따옴표·유니코드·외부 참조 원문·options·scope 리스트·알 수 없는 키). 명세로 표현할 수 없는 항목은 `wm:unmapped`(JSON 리터럴)에 원문 보존한다. IRI 구성요소는 percent-encoding 이라 되돌릴 수 있다(`a b` 와 `a_b` 가 섞이지 않는다).
- `wm_context.py`·`wm_release.py`·`wm_to_ttl.py`·`simple_kb.py`·optimizer(v1.0.3)·`pattern_to_workflow_draft.py`(workflow-design v0.14.2)·`observe_graph.py`(**mso-graph-observability v0.12.1**) 가 `.nt` 를 읽는다. 파일을 읽는 모든 경로는 **원본을 iCloud 충돌 복제본(`x 2.jsonl`)보다 먼저** 읽는다(단순 정렬하면 복제본이 앞서 first-seen-wins 에서 이긴다). 쓰기 명령(`relate`·`map-node`·`edit`)은 같은 id 가 둘 이상의 파일에 있거나 `[DUP-FIELD]` 상태면 거부한다. `wm_query.py` 는 충돌 복제본을 적재하지 않고 경고한다. relation 대상이 entry id 인지는 알려진 접두어와 id 형식(십진 4자리 이상·밀리초 hex·로그 시각형)으로만 판정한다(`PR-123`·`ADR-7` 같은 외부 참조는 원문 그대로 외부 참조가 된다). 투영(`wm_to_ttl.py`)은 `wm_store` 의 변환을 그대로 쓰고 주체·모듈·관련 노드·파생 validity 만 더한다(실제 기록 복사본에서 옛 구현과 투영 그래프가 같음을 확인; 옛 자유 서술 `confidence` 는 원문 보존을 위해 typed 로 만들지 않는다).
- **복사되는 훅은 `wm_store.py` 와 `metadata-spec.json` 이 같은 디렉터리에 있어야 `.nt` 를 읽는다**(`init.py --hook` 이 복사). 없으면 `.nt` 는 건너뛰고 훅은 침묵한다. `metadata-spec.json` 은 `wm_gen_vocab.py` 가 `metadata-spec.yaml` 에서 생성한다(YAML 을 못 읽는 stdlib 소비자용).
- 병합·iCloud 충돌 복제본으로 같은 기록에 단일값 필드가 둘 이상 생기면 조용히 합치지 않고 `validate` 가 `[DUP-FIELD]` 로 보고한다.

### Added

- **`wm_query.py`**: `.nt` 정본을 변환 없이 RDF 저장소에 적재해 SPARQL 로 질의한다(`list`, `run <번들 질의>|--file|--sparql`, `--param`, `--format table|json|tsv`). **pyoxigraph(선택 의존성)를 우선 쓰고 없으면 rdflib 으로 폴백**한다(결과 동일, 테스트로 고정). 적재 직후 `references/queries/derive.rq`(SPARQL UPDATE)가 파생 validity·버전 정렬 키를 도출하고, 주체·모듈·관련 node individual 을 더한다. 번들 `.rq` 는 `{{이름:기본값}}` 자리표시자를 쓴다. 측정(합성 3,000건): pyoxigraph 적재+파생+개체 118 ms·질의 6.5 ms, rdflib 1,093 ms·92 ms. 파생 규칙은 `wm_release`·`wm_to_ttl`·`derive.rq` 세 곳에 있으며 parity 테스트가 같은 결과를 고정한다. SHACL 은 pyshacl(rdflib)이라 범위 밖이다.
- **`wm_migrate_store.py`**: 필드 이행(title/text → description/content) + metadata 이행(module → component 등) + JSONL → `.nt` 를 한 번에. 기본 dry-run, 쓰기 전 모든 기록의 왕복(고정점)을 검증하고 하나라도 어긋나면 중단, 같은 타입에 `.nt` 가 이미 있으면 건너뜀(공존 금지), 원본은 `.migration-archive/store-<시각>/` 로 이동, 멱등. **글로벌 스킬이 v0.15.x 인 동안에는 이행하지 않는다 — 그 버전은 `.nt` 를 못 읽어 기록이 보이지 않는다.**
- **id 형식이 밀리초 hex 가 된다**: 새 기록의 id 는 `<PREFIX>-<epoch 밀리초 12자리 hex>`(예: `UD-019a3c5e4f21`). 무작위가 없고 id 가 발생 시각을 담는다(`wm_node.id_time`). 옛 십진 id(`UD-0012`)는 그대로 유효하며 마이그레이션하지 않는다. 이전 방식의 두 문제를 없앤다: 최대 번호 스캔이라 두 머신·세션이 동기화 전에 기록하면 같은 번호가 생기던 것, 4자리 정규식이라 9999 를 넘으면 같은 id 가 다시 나오던 것.
- **`wm_migrate_fields.py`**: 옛 기록을 `description`/`content` 로 이행한다. 기본 dry-run, 멱등, 원본은 `.migration-archive/fields-<시각>/` 에 백업, iCloud 복제본(`* 2.jsonl`)과 `auditlog`/`worklog` 는 건너뛴다. `description = title`(200자 초과는 `…` 로 자르고), 본문이 `TODO` 로 시작하는 기록과 잘린 기록에는 `metadata.needs_review=true` 를 단다. LLM 을 쓰지 않는다.
- **파생 validity (TTL 투영 전용, UD-0012 유지)**: `wm:validity`(`active`/`superseded`/`invalidated`/`suspended`), `wm:supersededBy`, `wm:validFromVersion`/`wm:invalidatedInVersion`, 버전 정렬 키 `wm:versionKey`/`wm:validFromKey`/`wm:invalidatedInKey`(`major*1000000+minor*1000+patch`, xsd:integer). JSONL 에는 저장하지 않으며 `wm_release.derive_validity` 하나가 규칙의 정본이다(`wm_context` 는 copy-form 이라 복제하고 테스트로 동일성을 고정한다).
- **`wm_node.py map-node <id> --node <node-id> [--remove]`**: 기존 기록에 related 매핑(`node`)을 제자리에서 붙이거나 뗀다(`relate` 와 같은 방식). 이행 스크립트는 매핑을 만들지 않으므로 기존 기록은 이 명령으로 매핑한다. 매핑이 없으면 훅은 침묵한다.
- 주입 출력의 마지막 줄에 본문을 펼칠 **실행 가능한 명령**(`wm_context.py show --root <경로> <id>`)이 붙는다(예산에는 포함하지 않음).
- 세션 중복 방지는 **만료(기본 900초, `--seen-ttl`)** 가 있다. `/compact` 등으로 앞서 주입한 내용이 사라졌을 수 있어 일정 시간이 지나면 다시 낸다. 압축 후에도 `session_id` 가 같은지는 확인하지 못했다.
- 질의: `references/queries/memory-active.rq`, `memory-valid-at-version.rq`, `memory-for-node.rq`. `wm_context.py show <id>`, `--full`, `--max-chars`, `--seen-file`, `--include-inactive`, `node --fallback {score,none}`.

### Changed (TTL·검증 — 계약 변경)

- **타입별 metadata 명세 `references/metadata-spec.yaml`(SSOT)**: 타입마다 metadata 키, TTL 프로퍼티 이름(lowerCamelCase), 종류(ObjectProperty/DatatypeProperty), 통제 어휘, 필수 여부를 선언한다. `wm_gen_vocab.py` 가 TBox(`work-memory-metadata-tbox.ttl`)와 SHACL(`work-memory-metadata-shapes.ttl`)을 생성한다(`--check` 로 동기화 검사). 표기는 Class=UpperCamelCase, property·individual=lowerCamelCase.
- **개체·통제 어휘는 ObjectProperty, 서술·숫자·날짜는 DatatypeProperty**: 예) `severity`·`status`·`confidence`·`releaseKind`·`principleStatus` 는 통제 어휘 individual, `reportedBy`·`providedBy`·`participant`·`author` 는 주체, `inModule` 은 모듈, `source` 는 entry 를 가리킨다. 옛 `wm:metadata<Key>` 프로퍼티는 더 이상 내보내지 않는다(`wm:metadata` JSON 리터럴은 명세 밖 키 보존용으로 유지).
- **주체(Agent) 모델**: `User` / `SoftwareAgent` / `BackgroundAgent`. SoftwareAgent 는 `onBehalfOf` 로 계정 주인을 가리키고 BackgroundAgent 는 `trigger` 로 구분한다. `<work-memory>/agents.yaml`(선택)에 등록하고 없으면 내장 기본(`user`, `agent`). `reporter: user|agent` 가 `User`/`SoftwareAgent` 로 구분된다. `wm:author` 는 ObjectProperty 가 된다.
- **IRI 표준화**: 어휘는 `https://mso.dev/ontology/work-memory#`, 인스턴스는 `https://mso.dev/id/{memory|agent|module|external|vocab/…}/<id>`. **기존 IRI 와 `wm:metadata<Key>` 를 쓰던 SPARQL 질의·소비자는 바뀐 IRI·프로퍼티로 옮겨야 한다**(번들 `.rq` 는 갱신).
- **검증 강화(새 기록부터)**: `wm_node.py validate` 와 SHACL 이 타입별 필수 metadata·값 집합·형식을 검사한다. `created_at >= 2026-11-17` 인 기록은 오류, 그 이전 기록과 `metadata.needs_review=true` 기록은 경고다. `new` 는 필수가 빠지면 기록하지 않는다(`--allow-incomplete` 로 우회) — issue-note 는 `--meta severity=…` 가 필요하고 reporter(=author)·status(open)는 기본으로 채운다.
- `module` 은 스캐폴드 index 의 module id 를 가리킨다(`wm:inModule` → `wm:Module`). 실제 기록의 값은 스킬 이름이라 일치하지 않을 수 있다.
- **severity 정본은 `minor|major|critical`** 이다. `mso-workflow-optimizer` 의 어휘·안내 문구(`SEVERITY_VOCAB`)를 같은 값으로 맞췄다(`low→minor`, `medium→major`, `high→critical`). `low|medium|high` 를 쓴 기록은 새 기록에서 오류, 옛 기록에서 경고다.
- **`scope`(강제)와 `scope_note`(자유 서술)는 별개다.** 모든 타입(런타임 로그 제외)에 필수 metadata `scope` 가 생긴다 — 이 기록이 적용되는 **대상의 층**: `repository`, `workflow`, `task`, `artifact`, `directory`, `memory`, `global`(통제 어휘, `wm:scope` → `wm:Scope`). **대상이 여러 개일 수 있어 리스트이며 최소 1개**다(`new --scope repository --scope workflow`; 스칼라 하나도 옛 기록 호환으로 받는다). 기록마다 다르므로 기본값이 없다. 자유 서술은 `scope_note`(`skos:scopeNote`, 외부 어휘 주석 프로퍼티)에 쓴다. 옛 어휘 `project`→`repository`, `module`→`directory` 는 별칭으로 받는다.
- **`module` 이 `component` 와 `module` 로 갈라진다**: `component` 는 구성요소 이름(스킬·패키지, 문자열), `module` 은 스캐폴드 index 의 module id(개체 `wm:inModule`)다. `new --component`/`--in-module`, 옛 `--module` 은 `--component` 의 deprecated 별칭이다. `wm_context.py`·optimizer 는 `component` 를 우선 읽고 옛 `module` 로 폴백한다.
- **이행 스크립트가 metadata 도 옮긴다**(옛 기록만, 멱등): `metadata.module → component`, 통제 어휘 밖의 자유 서술 `scope → scope_note`(이때 `scope` 는 사람이 골라야 하므로 비우고 `needs_review`).
- **alternatives-record 의 `options` 는 Option 노드로 구조화된다**: JSONL 은 그대로(`options: [{n, name, description, trade_off}]`, `recommended: <n>`)이고 TTL 에서 각 항목이 `wm:Option` 노드(IRI `…/memory/<id>/option/<n>`, `wm:optionNumber`·`wm:optionName`·`wm:optionDescription`·`wm:tradeOff`)가 되며 `wm:option` 으로 연결된다. `recommended` 는 숫자 리터럴이 아니라 해당 Option 노드를 가리키는 `wm:recommendedOption`(ObjectProperty)이다 — "추천된 선택지의 트레이드오프" 같은 질의가 가능하다. 검증: 새 기록은 각 option 의 `n`(정수)·`name` 필수, `n` 유일, `recommended` 는 존재하는 `n` 이어야 한다(옛 기록은 경고).
- `scope` 가 필수가 되므로 **`wm_node.py new` 를 쓰는 스크립트·훅·문서는 `--scope` 를 넘겨야 한다**(옛 기록과 `needs_review` 기록은 경고).

- **`edit` 의 범위(append-only 보호)**: `description`/`content`(이력)는 `needs_review` 기록(보정 경로)에서만 고칠 수 있고, 확정된 기록은 `--allow-rewrite` 없이는 거부한다. `scope`·`scope_note`·`component`·`module`·`tags`·기타 metadata 같은 상태성 필드는 제한이 없다.
- **파생 validity `deprecated`**: `status: deprecated` 인 principle 은 파생 validity 가 `deprecated` 가 되어 주입에서 제외된다(우선순위 invalidated > superseded > deprecated > suspended > active). 규칙은 `wm_release`·`wm_context`·`derive.rq` 세 곳이며 parity 테스트가 고정한다. `wm:validity` 의 SHACL 허용 값에 `deprecated` 가 추가된다.
- **경고 두 가지**: 등록되지 않은 `--author`(→ `agents.yaml` 등록 안내), `scope` 에 `task`/`workflow` 가 있는데 `node` 매핑이 없는 기록(훅이 노드별로 주입하지 못한다). 둘 다 오류가 아니다.

- **노드 무관 상시 주입 (standing context)**: `standing-context-hook.py`(SessionStart: startup·compact·resume)가 scope 가 `repository`/`global` 인 `accepted` principle(폐기·대체·draft 제외)의 요약 목록을 한 번 주입한다. 워크플로우 커서가 없는 작업이나 노드와 무관한 원칙도 보이게 하는 것이 목적이다. `wm_context.py standing`(`--types`, `--scopes`, `--top-k`, `--max-chars`), 환경변수 `MSO_STANDING_*`. `init.py --hook` 이 Claude·Codex 에 등록하고 사본에 복사한다(훅 사본 갱신이 필요하다).
- **자동 기록의 주체**: `auditlog` 훅의 `author` 가 `agent` 에서 **`auditlog-hook`**(내장 BackgroundAgent, `trigger: hook`, 계정 주인 `user` 소속)으로 바뀌고, 도구를 호출한 에이전트는 `metadata.actor`(`MSO_AGENT_ID`, 기본 `agent`)에 남는다. 기존 auditlog 기록은 그대로 둔다(런타임 로그). 이 변경을 읽는 코드는 저장소 안에 없었다(`author` 로 분기하는 소비자 없음).

### Fixed

- `wm_context.py`: `top_k` 가 관계 확장 *전에* 적용되어 확장된 이웃이 상한을 넘던 문제를 고쳤다. 건수와 예산을 확장 후에 적용한다(직접 선택 뒤에 남는 자리만 이웃이 채운다).
- 기존 `references/queries/*.rq` 가 `wm:title` 대신 `wm:description` 을 쓴다.

### Upgrade

0. **먼저(승격 직후, 새 기록을 쓰기 전에) 모든 프로젝트에서 `init.py --hook` 을 실행한다.** 훅 사본이 구버전이면 새로 쓴 `.nt` 기록이 훅에 보이지 않는다(`wm_node.py new/edit/relate/map-node` 가 구버전 사본을 감지하면 경고한다). 기존 지침·스크립트가 `wm_node.py new` 를 `--title` 만으로 호출하면(`--scope`·타입별 필수 metadata 가 없으면) 거부되므로 호출부에 `--scope` 등을 추가한다(또는 임시로 `--allow-incomplete`).
1. 기록 이행(프로젝트마다): `wm_migrate_store.py`(필드·metadata·저장 형식을 한 번에; 승격 후 새 기록이 이미 `.nt` 를 만들었어도 id 가 겹치지 않으면 옛 기록을 앞에 두고 합친다). 이행 전에 iCloud 충돌 복제본(`* 2.*`)을 정리하는 것이 좋다 — 복제본은 이행하지 않고 그대로 남는다. 필드 이행만 필요하면 `wm_migrate_fields.py`(dry-run 후 `--apply`). 이행하지 않아도 읽기는 폴백으로 동작한다. 이전 항목: 먼저 `wm_migrate_fields.py`(dry-run)로 영향을 확인하고, 이상이 없으면 `--apply`. 이행하지 않아도 읽기는 폴백으로 동작한다. `needs_review` 가 붙은 기록의 `description` 은 사람이나 에이전트가 보정한다.
2. **프로젝트에 복사된 훅 사본 갱신**: `mso-repository-setup` 의 `init.py --hook` 을 다시 실행한다(훅과 `wm_context.py` 를 덮어써 복사). 갱신하지 않으면 각 프로젝트의 copy-form 훅이 이전 동작(점수 폴백)을 유지한다. 주의: `mso-work-memory-link sync-hooks` 는 `commit-work-memory.sh`·`work-memory-check.sh`·`wm_repos.py` 만 다루므로 `workflow-context-hook.py`/`wm_context.py` 는 갱신하지 않는다.
3. 노드별 주입을 쓰려면 기록에 `--node <node-id>` 로 매핑을 단다. 매핑이 없으면 훅은 아무것도 넣지 않는다(이전에는 점수로 채웠다).
4. 프로젝트의 `agent-context/work-memory/schema.yaml` 사본은 안내용이라 갱신해도 되고 두어도 동작한다.
5. `uug-user-memory` 는 `wm_node.py`/`schema.yaml` 을 vendoring 하므로 이 변경의 영향을 받지 않는다. 같은 규약으로 옮길지는 별도로 정한다.
6. `title`/`text` 폴백 제거 여부는 v1.0 에서 결정한다.

## v0.15.1 (2026-11-17) — PROV-O 대응 annotation, repository 점검 보정

> 정렬 방식은 D-23 을 그대로 지킨다. PROV-O 대응을 주석에서 한 걸음 나아가 기계가 읽는 annotation 으로 남기되, 공리가 아니므로 추론·SHACL 대상 확장이 없다.

### Added

- **`mso-workflow-design` v0.14.1**: TBox 에 annotation property `wf:provEquivalentTo`, `wf:provInverseOf` 를 추가하고 다음 대응을 기록했다. `prov:` 는 import 하지 않고 prefix 도 선언하지 않는다(IRI lint gate 영향 없음).
  - `wf:Execution` ≈ `prov:Activity`, `wf:Artifact` ≈ `prov:Entity`
  - `wf:consumed_by` ↔ `prov:used`, `wf:produces_to` ↔ `prov:wasGeneratedBy`, `wf:evidence_of` ↔ `prov:wasDerivedFrom` (역 대응; `evidence_of` 방향은 W3C 명세로 재확인 필요)
- **`mso-work-memory` v0.11.1**: `hooks/posttooluse-json.py` — auditlog·scaffold-check PostToolUse 훅을 실행하고 Codex 호환 JSON(`{}`)을 stdout 으로 돌려주는 래퍼. 훅 출력은 stderr 로 보낸다.

### Fixed

- **`mso-repository-setup` v0.13.1**: `init.py check` 가 `index.yaml` 부재를 필수 누락으로 보고하던 것을 고쳤다. v0.15.0 이후 정본은 `index.abox.ttl` 이며, 둘 다 없을 때만 누락으로 본다(레거시 `index.yaml` 도 허용).
- 테스트: README 버전 검사가 마이너 버전만 비교한다(UD-0001: README 는 마이너까지만 노출).

## v0.15.0 (2026-11-05) — 정본 index 를 TTL 로 일원화 (디렉터리 층)

> 디렉터리와 아티팩트를 별도 객체로 나눈다. 정본은 `agent-context/index/index.abox.ttl` 하나이고 `index.yaml` 은 폐기한다. 옛 `artifacts.abox.ttl` 은 전환기 폴백(경고와 함께 읽음)으로만 남긴다.

### Added

- **`mso-workflow-design` v0.14.0**
  - TBox: `wf:Directory`(path·moduleId·parentDirectory·storedIn 과 루트·모듈·하위 폴더 속성). 아티팩트는 `wf:storedIn` 으로 디렉터리를 가리킨다.
  - SHACL: 디렉터리 경로 규칙(끝 `/`, 유일, 상위 접두어, 모듈 id)과 아티팩트 저장 디렉터리 규칙(정확히 하나, 규약 경로 일치, inModule 일치). 옛 레지스트리에서는 이 층의 shape 를 끈다.
  - `scripts/index_ttl.py`: TTL 을 index.yaml 과 같은 dict 모양으로 읽는 로더. `scripts/index_yaml_to_ttl.py`: 변환기(멱등).
  - 시험: `tests/test_directory_layer.py`(반례 4건, `MSO_INDEX_TTL` 지정 시 실행).
- 검증기: 기본 레지스트리가 `index.abox.ttl` 이고, 없으면 옛 이름을 deprecation 경고와 함께 읽는다. 모듈 교차 검사도 TTL 을 읽는다.

### Changed

- **`mso-scaffold-design` v0.12.0**: `sf_node.py`, `check_artifact_index.py`, `hooks/scaffold-check.sh` 가 `index.abox.ttl` 을 우선 읽는다(yaml 폴백).
- **`mso-repository-setup` v0.13.0**: `init.py` 는 새 프로젝트에 `index.abox.ttl` 만 만든다(TTL Only).
- **`mso-graph-observability` v0.12.0**: `observe_graph.py` 가 `index.abox.ttl` 을 우선 읽는다.

### Migration

- 이 저장소: `artifacts.abox.ttl` → `index.abox.ttl`(이름만), `index.yaml` 삭제. 정본은 TTL 하나.
- 다른 MSO 프로젝트: `index.yaml` 을 쓰는 동안은 자동으로 폴백한다. 옮기려면 `scripts/index_yaml_to_ttl.py --root <프로젝트>` 를 실행하고 `index.yaml` 을 지운다.
- 남은 과제(범위 밖): `wf:recursive` 중첩 경로 규약, `directoryTemplate` 중복 제거(`_c2`·`supersededBy`), docx·csv 허용 형식, `data_registry`·`sub_index` 의 TTL 이관.

## v0.14.4 (2026-10-13) — 패치: optimizer 의 이동 경로 오탐 수정

> 기능 변경 없음. 경로 이동을 `metadata.moved_paths` 로 이미 기록한 결정을 optimizer 가 "사라진 경로 인용"으로 다시 잡던 오탐을 고친다.
> 실제 work-memory 실행(2026-10-13)에서 `stale:missing-paths` 근거 7건 중 5건이 이 오탐이었고, 실제 점검 대상은 2건뿐이었다.

### Fixed

- **`mso-workflow-optimizer` v1.0.2**
  - `stale:missing-paths`: 옛 경로가 entry 의 `metadata.moved_paths`(`{옛경로: 새경로}`)에 있으면 건너뛴다. `moved_paths_verified` 가 있으면 그대로 신뢰하고, 없으면 새 경로가 프로젝트에 실제로 있을 때만 건너뛴다. 새 경로도 없으면 계속 잡는다.
  - promotion·workflow·quality 분석은 바꾸지 않았다. 시험 1개 추가(15개 통과, 1개 skip 은 기존 그대로).

## v0.14.3 (2026-10-12) — `Spec` 을 `Structured` 로 개명

> `Spec` 은 "명세"라는 뜻이라 스키마 원본·설정 같은 정형 단일 파일을 다 담지 못했다. 유형 이름을 역할이 아닌 형태 중심의 `Structured` 로 바꾼다.
> v0.14.2 에서 추가한 `Spec` 의 기능과 허용 형식은 그대로다. 이름만 바뀐다.

### Changed

- **`mso-workflow-design` v0.13.4**: TBox 의 `wf:Spec`(artifactTypeKey `spec`)을 `wf:Structured`(artifactTypeKey `structured`)로 개명했다. audience `wf:Hybrid`, `allowedFormat` `yaml`, `yml`, `json` 은 그대로다.
- **`mso-graph-observability` v0.11.2**: 렌더러의 `ARTIFACT_TYPES`·`ARTIFACT_LABELS`(`STRUCTURED`)·`ARTIFACT_PRIMARY_CONSUMERS`·classDef 를 `structured` 로 바꿨다. SKILL.md 목록도 갱신했다.

### Migration

- v0.14.2 에서 `wf:Spec` 으로 등록한 concept 이 있으면 `wf:Structured` 로 바꾼다.

## v0.14.2 (2026-10-12) — Spec artifact 유형 추가

> yaml·json 명세를 artifact 레지스트리에 등록할 수 있도록 `Spec` 유형을 추가한다. 기존 유형은 바꾸지 않았다.
> 배경: `scenario_spec` 의 노드·열거 yaml 은 생성기(`generate.py`)의 입력이고 사람도 고친다. 어느 유형에도 맞지 않아 레지스트리에 둘 수 없었고,
> `KnowledgeStore` 는 yaml 을 허용하지 않는다.

### Added

- **`mso-workflow-design` v0.13.3**: TBox 에 `wf:Spec` 개체를 추가했다. `artifactTypeKey` `spec`, `audience` `wf:Hybrid`, `allowedFormat` `yaml`, `yml`, `json`.
- **`mso-graph-observability` v0.11.1**: 관측 렌더러의 `ARTIFACT_TYPES`·`ARTIFACT_LABELS`(`SPEC`)·`ARTIFACT_PRIMARY_CONSUMERS`(`Human + Agent`)·classDef 에 `spec` 을 추가했다. SKILL.md 의 지원 유형 목록도 갱신했다.

### Verified

- `mso-workflow-design` 테스트 32개, `mso-graph-observability` 테스트 40개 통과.
- yaml 규약을 가진 concept 을 레지스트리에서 검증해 위반 0건을 확인했다.

## v0.14.1 (2026-10-12) — 패치: optimizer 오탐 수정, Oracle workflow 의 registry artifact 검사 수정

> 기능 변경 없음. v0.14.0 이후 main 에 쌓인 수정(`validate_abox`)과 optimizer 의 오탐 세 가지를 고친다.
> optimizer 는 work-memory 에서 **이미 확인된 항목**을 다시 묻지 않도록 `path_missing_acknowledged` 표시를 인정한다.

### Fixed

- **`mso-workflow-optimizer` v1.0.1**
  - `dangling-relations` 오탐: 관계 대상 id 를 work-memory 전체(worklog·auditlog 포함)에서 확인하고, 파일 경로 대상은 프로젝트 루트에 있는지로 판정한다. 이전에는 `references` 의 파일 경로와 worklog id 를 끊긴 관계로 잡았다.
  - `PATH_RE`: `artifacts.abox.ttl` 이 `artifacts.abox` 로 잘리던 문제(확장자 backtracking).
  - `ts-missing-fields`: 스키마의 trouble-shooting 필드 `resolution` 을 `fix_summary` 와 같은 뜻으로 인정한다.
  - `stale:missing-paths`: `metadata.path_missing_acknowledged` 가 있는 entry 는 건너뛴다. 확인 표시가 없는 entry 는 계속 잡힌다.
  - 시험 4개 추가(14개 통과, 1개 skip 은 기존 그대로).

- **`mso-workflow-design` v0.13.2** — Oracle workflow 가 registry 에 선언된 artifact 를 evolve 할 수 있게

> `validate_abox.py` 가 registry 의 artifact 를 `wf:RegisteredArtifact ⊑ wf:Artifact` 로만 합쳐서, `?t a wf:Artifact` 를 SPARQL 로 직접 검사하는 shape(`evolves_to`/`tests_to` 의 대상 검사 등)는
> 하위 클래스를 따라가지 못했다. artifact 층을 쓰는 repo 에서 Oracle workflow 를 처음 만들면 "evolves_to/tests_to Rail의 to는 Workflow 또는 Artifact여야 함" 이 나온다
> (korean-tax 의 개정 조문 분류기 Oracle workflow 에서 발견).

### Fixed

- `validate_abox.py`: registry 의 `wf:RegisteredArtifact` 개체에 `rdf:type wf:Artifact` 를 v0.7 검증 그래프 안에서 직접 부여한다. 시험 1개 추가(수정 없이는 실패).

## v0.14.0 (2026-10-07) — TTL 컴파일을 없애고 optimizer 를 분석 도구로, 관측은 그림보다 brief 로

> 두 가지가 바뀐다. (1) workflow TTL → LangGraph 컴파일 기능을 과감하게 없애고 `mso-workflow-optimizer` 를 **work-memory 분석 도구**로 바꿨다.
> (2) `mso-graph-observability` 가 시각화(Mermaid)보다 **brief**(글로 된 요약) 중심이 됐다.
> 배경: TTL 에서 컴파일되는 것은 제어 구조뿐이고 노드가 실제로 하는 일은 TTL 에 없어서 컴파일 결과는 실행되지 않는 골격이었다.
> 화면을 읽을 일도 줄었다. 두 스킬 모두 "구조를 찍어내거나 그리는 일" 대신 "기록과 정의에서 읽어낸 것을 글로 알려주는 일"로 옮겼다.

### Breaking

- **`mso-workflow-optimizer` v1.0.0**: `compile_workflow.py`(v0.13.1 에서 도입한 TTL→LangGraph 컴파일), `--bindings`·`--strict-bindings`, `graph.py`/`workflow_ir.json` 생성,
  `references/langgraph-adapter.md`·`bindings.md`, `examples/` 를 모두 제거했다. 컴파일 시험도 함께 제거했다.
  - 노드 본문 바인딩(`script`/`agent`/`interrupt`)과 체크포인터 재개는 main 에 병합됐으나 릴리스된 적이 없다(`v0.9.0` 으로 표기된 항목은 이 릴리스에서 없던 일이 된다).
  - v0.13.2 의 "미결정 decision 은 halt" 는 컴파일러와 함께 의미가 사라진다.
  - **업그레이드**: `generated/langgraph/` 는 더 쓰지 않으니 지워도 된다. `requirements-langgraph.txt` 는 optimizer 의 모델 요약 단계에서만 필요하다(`langgraph-checkpoint-sqlite` 추가).

### Changed

- **`mso-workflow-optimizer` 는 도구다.** `scripts/analyze_work_memory.py` 가 work-memory 를 읽기 전용으로 분석해 `report.md`/`report.json` 을 쓴다.
  - LangGraph: `load → (promotion | workflow | stale | quality) → collect → [draft] → publish`. langgraph 가 없으면 같은 노드를 선형으로 실행한다.
  - 결정적 분석(`wm_analyze.py`), 모든 제안에 근거 entry id:
    - 회고 승격 후보: 회고되지 않은 유사 IN/TS 군집 → EP, 비슷한 EP → PT, 인스턴스 3건 이상 PT → PR
    - workflow 개선안: 같은 root cause 로 해결된 TS 군(게이트·테스트·hook 후보), 열린 issue 가 몰린 모듈, 해결 뒤 다시 열린 유사 issue
    - 낡은 결정·교훈: 사라진 경로를 인용한 결정, 최신 릴리스 뒤 재확인(verified-in) 없는 구조·정책 UD, supersede 누락, 확신 낮은 미채택 AD
    - 기록 누락·품질: 끊긴·중복 id, 필수 필드 누락, resolved↔TS 불일치, 태그·어휘 드리프트
  - 모델 요약은 선택: `--draft` 는 체크포인터가 있을 때 LangGraph `interrupt` 로 멈추고 `draft_pack.json` 을 남긴다. control plane 이 `{summary, proposals:{id:{rewrite}}}` 를 `--resume` 으로 돌려준다.
  - work-memory 에는 쓰지 않는다. 실제 work-memory(약 430 entry)에서 제안 28건, 같은 입력이면 같은 제안(시험으로 고정).
  - 기준과 임계값: `skills/mso-workflow-optimizer/references/analysis.md`.
- **`mso-graph-observability` v0.11.0 은 brief 중심이다.** `scripts/brief_workflows.py` 가 `agent-context/observability/brief/` 에 쓴다.
  - 에이전트용: `<scope>.brief.md|json`(흐름 순서, 판단과 분기, 사람 승인 지점, 되돌림 루프, 입출력 artifact, 결함), `project-brief.md`(목록·인계·공유 저장소).
  - 사람용: `report.md` — 한눈에 보기, 사람이 결정해야 하는 곳, workflow 끼리 이어지는 곳, 여러 workflow 가 함께 쓰는 자료, 주의할 점, 각 workflow 설명(쉬운 한국어).
  - 4개 이상의 workflow 가 쓰는 artifact 는 인계가 아니라 **공유 저장소**로 분리한다(공용 저장소가 모든 쌍을 잇는 노이즈 제거).
  - 사람 보고서가 짚는 것: 사람 승인 지점에 판단 기준(`wf:instruction`/`wf:criteria`)이 없음, 모델이 판단하는 단계가 2개 이상인데 사람 승인이 없음, 만들고도 아무도 쓰지 않는 산출물, 어느 workflow 도 만들지 않는 입력, 정의 오류·경고.
  - TTL 은 수정하지 않고 LLM 도 쓰지 않는다. 제어 흐름 추출은 `mso-workflow-design` 의 `wf_v07.control_graph` 를 그대로 쓴다.
- **`mso-workflow-design` v0.13.1**: `workflow-check.sh` 훅이 검증 통과 뒤 brief 를 기본으로 생성한다(`MSO_BRIEF_TOOL`, 끄려면 `MSO_WORKFLOW_CHECK_NO_BRIEF=1`). 기존 `observe_graph.py` 단계는 그대로다.
  `wf_v07.control_graph` 가 v0.6 `wf:Event` 를 진입 트리거 노드(`event`)로 받는다.
  `validate_abox.py` 가 artifact 층 registry(`agent-context/index/artifacts.abox.ttl`, v0.13.0)를 workflow 검증에 합친다. 이전에는 registry 를 v0.6 스택으로 따로 검증하고
  v0.7 SHACL 은 workflow 파일만 합친 그래프에서 돌려서, registry 에 `wf:RegisteredArtifact` 로 선언된 artifact 도 Stream 의 `sh:class wf:Artifact` 를 만족하지 못했다
  (korean-tax: 선언된 12개 artifact 에 대해 138건 오탐, 훅이 검증 단계에서 멈춰 brief 까지 가지 못함). 디렉토리 target 의 인접 `index/artifacts.abox.ttl` 을 자동으로 찾고,
  명시적으로 넘긴 registry 파일은 v0.6 이 아니라 registry 로 분류한다. 결과 JSON 에 `artifact_registry_files` 가 추가된다. 시험 3개 추가.
- 라우팅·문서: `mso-orchestration`, `mso-work-memory`, README, `docs/` 를 새 역할에 맞췄다. 시각화·관측은 `mso-graph-observability`, 개선 제안은 `mso-workflow-optimizer` 로 나눈다.

### 남겨 둔 것 (후속 릴리스에서 정리 예정)

- Mermaid 뷰(`observe_graph.py` 의 `graph/`)와 `artifact-stream-report`·`workflow-ssot-report`·`runtime-analysis` 는 호환을 위해 그대로다. `mso-workflow-observation` 별칭도 남아 있다.
- observability 의 work-memory/auditlog 런타임 분석은 optimizer 와 겹친다. 이관 후 제거한다.
- `mso-work-memory` 의 `wm_context.py` 는 런타임 질의용으로 남는다. 컴파일 타임 ContextPack 재사용은 없어졌다.

## v0.13.2 (2026-10-06) — mso-workflow-optimizer: 미결정 decision은 halt

> v0.14.0 에서 컴파일러와 함께 제거됐다. 아래는 당시 기록이다.

> 생성된 LangGraph에서 `decisions[node]`가 없거나 분기에 없는 값이면 `branches[0]`으로 조용히 진행하던 문제를 고친다. 검증이 실행되지 않았는데 `gates_ok`가 `pass`로 처리되는 식이다.
> korean-tax 법령 개정 반영 workflow 점검에서 발견했다.

### Changed

- `mso-workflow-optimizer` v0.8.1: decision 노드에 유효한 결정이 없으면 `awaiting_decision:<node>`로 halt한다(LangGraph 모드). 선형 fallback은 분기를 무시하므로 적용하지 않는다.
- 시험 1개 추가(미결정 분기 halt).
- 이미 컴파일된 `graph.py`는 재컴파일해야 반영된다. decision을 비워 두고 기본 분기에 기대던 실행 코드는 이제 멈춘다.

## v0.13.1 (2026-10-06) — mso-workflow-optimizer: v0.7 네이티브 컴파일, 사람 승인 halt, 로컬 서빙 엔진

> v0.14.0 에서 컴파일 기능이 제거됐다(`mso-workflow-design` 의 `control_graph` 는 유지). 아래는 당시 기록이다.

> v0.7 Rail/Stream workflow를 `compile_workflow.py`에 넣으면 에러 없이 일부 노드(Decision만)와 엣지 0개로 컴파일되고, 사람 결정 노드가 로컬 LLM에 배정되는 문제를 고친다.

### Added

- `mso-workflow-optimizer` v0.8.0: v0.7 어휘를 직접 읽는다. Task→step, Decision→decision, Eval→validation, End→end, Rail→branch(`wf:on`)·순차 엣지, Start→진입점.
  `wf:hasSubject`를 judge로 옮긴다(human=HITL, model=HOTL, system=HOOTL, self=HOTL). v0.6(Project/Phase/Step) 어휘는 그대로 지원한다.
- `hasSubject=human` 노드는 `requires_human`: `decisions`/`node_results` 없이는 `awaiting_human:<node>`로 halt한다(자동 승인 없음). halt 상태의 조건부 edge는 END로 간다.
- 정책 `loop_limit`(기본 5): 되돌림 루프가 넘으면 `loop_limit:<node>`로 halt한다(이전에는 `GraphRecursionError`).
- 로컬 AI 서빙 엔진 `ollama | vllm | sglang | lmstudio | omlx`(OpenAI 호환 `/v1`): 정책 `local_engine`·`--local-engine`, `engines.<name>.base_url` 덮어쓰기,
  생성 `graph.py`의 `engine_for(node_id)`. 알 수 없는 엔진은 오류로 중단한다.
- `mso-workflow-design` v0.13.0: `wf_v07.control_graph(g)` 추가 — v0.7 workflow의 제어 흐름 추출 정본. 제어 Rail(`default`·`escalates_to`)만 edge로 돌려주고
  `reads`·`delegates_to`·oracle Rail은 `ignored`로 분리한다. 끝점이 Execution/Start/End가 아니거나 출구 없는 Decision은 `errors`, subject 누락·미지·`workflow`는 `warnings`.
  원본 불변·결정론. 실행 엔진이 어휘를 각자 해석하지 않도록 design이 소유한다(`mso-workflow-optimizer`가 소비). 시험 3개 추가.
- `mso-workflow-optimizer`는 자체 v0.7 파서를 두지 않고 `control_graph`를 소비한다(design >=0.13.0 필요, 없으면 컴파일 중단).
- 시험 7개 추가(v0.7 컴파일, 잘못된 rail 오류, human halt, 루프 상한, 엔진 선택·base_url 덮어쓰기, 비제어 rail 건너뛰기).

### Changed

- v0.7인데 읽을 수 없는 rail(없는 노드 참조)이나 출구 없는 decision은 조용히 넘기지 않고 `ValueError`로 중단한다.
- 패키지 동기 버전은 v0.13.1로 올렸다. 스킬 독립 semver: `mso-workflow-design` 0.13.0, `mso-workflow-optimizer` 0.8.0(design >=0.13.0 의존). 변경 없는 스킬은 유지한다.
- 의존성 정리: `requirements.txt`에 `pyshacl>=0.31` 추가, 선택 파일 `requirements-langgraph.txt`(langgraph) 분리, `install.sh --venv`(저장소 밖 `~/.mso/venv`, `MSO_VENV`로 변경).
  venv·패키지는 퍼블릭 저장소에 내장하지 않는다. 컴파일러는 rdflib 누락 시 설치 안내 오류를, langgraph 누락 시 fallback 안내(stderr)를 낸다.

### Known limits

- 생성 `graph.py`의 `_run_node`는 여전히 `planned`만 기록한다. 서빙 엔진 호출 러너는 후속 작업이다.

## v0.13.0 (2026-10-05) — 연관 저장소 work-memory, TTL artifact 층, PROV-O 정렬 주석

> 핵심은 **여러 저장소를 횡단하면서 작업할 수 있게 하고, 작업 맥락을 TTL 지식 그래프로 구조화해 찾을 수 있게 한 것**이다. 세 갈래로 낸다. (1) 엄브렐러 repo 루트 세션이 하위·별도 경로 MSO 저장소의 work-memory에 기록·커밋하지 못하던 공백을 메운다.
> (2) artifact를 YAML이 아니라 TTL로 정의해 이름 규약, 형식, 디렉토리, 소비자 유형을 SHACL/SPARQL로 검증한다.
> (3) PROV-O 정렬을 주석으로 확장한다(D-23 유지).

### Added

- `mso-work-memory`: `wm_node.py`에 `--repo <경로>`, `--repo-name <이름>`(명령 앞뒤 어디든). `scripts/wm_repos.py`가
  `agent-context/work-memory/linked-repos.yaml`과 `.gitmodules`(work-memory가 있는 서브모듈 자동 발견)를 해석한다.
  `commit-work-memory.sh`는 `autocommit: true`인 연관 저장소의 work-memory만 각자의 git에서 커밋한다
  (push 없음, 서브모듈 포인터 불변, `MSO_WM_LINKED=0`으로 끔). `work-memory-check.sh`는 SessionStart에서 연관 저장소에
  work-memory 최신 기록 이후의 작업 흔적이 있으면 알린다(파일 수정 시각 기준, 오탐 가능). 시험 `tests/test_linked_repos.py`.
- `mso-work-memory-link`(신규 스킬, v0.1.0): `status`/`add`/`remove`/`autocommit`/`sync-hooks`(기본 dry-run)/`verify`.
  포함하는 git의 HEAD 손상도 `verify`가 표시한다. `install.sh` 설치 목록에 추가.
- `mso-workflow-design` artifact 층(TBox/SHACL은 additive 파일, GENERATED `workflow-tbox-v07.ttl`은 소스 주석만 변경):
  - `references/tbox/workflow-artifact-layer-tbox.ttl`, `references/shapes/workflow-artifact-layer-shapes.ttl`.
  - 개념 `wf:RegisteredArtifact`(안정 IRI, 유형·소비자·설명)과 규약 버전 `wf:ArtifactConvention`(`directoryTemplate`,
    `namingConvention`, `fileFormat` 각각 1개, 변수 `[name]`+`wf:hasParam`, 메타데이터 `wf:hasMetadata`, `validFrom`/`validUntil`/`supersededBy`).
  - `consumerType`(Machine|Hybrid|Human)과 소비 Execution `hasSubject` 교차 점검. producer/consumer는 속성으로 저장하지 않고
    `wf:Stream`에서 도출(소비하는데 생산자 없음, 생산하는데 소비자 없음은 Violation, `wf:externalSource` 면제).
  - `scripts/validate_artifact_layer.py`: SHACL/SPARQL + git HEAD와 비교한 규약 불변 검사(커밋된 규약의 세 요소 변경·삭제는 Violation)
    + `--scan`(항목 날짜로 유효 규약을 골라 파일 규약, 기간 밖, 레거시, 현행 미분류, 필수 메타데이터 누락과 현행 규약 대비 갭 집계, `--json`).
  - `references/queries/artifact-lineage.rq`: 어떤 artifact가 어떤 Execution을 거쳐 어떤 artifact가 되는지(변형 파일 계보).
  - `scripts/pattern_to_workflow_draft.py`: 절차형 pattern(에피소드 2개 이상 + 번호 단계)에서 draft 순차 Task 체인 ABox를 만든다
    (결정론, 모델 호출 없음, 항상 `draft`, 승격은 사람 승인).
- `mso-scaffold-design/scripts/check_artifact_index.py`: workflow TTL의 경로·locator 참조가 index와 artifact registry에 매핑되는지 읽기 전용 점검.
- 시험: `test_validate_artifact_layer.py`, `test_pattern_to_workflow_draft.py`, `test_check_artifact_index.py`, `test_linked_repos.py`, `test_wm_link.py`.

### Changed

- `mso-repository-setup`: `--hook`이 `wm_repos.py`도 프로젝트 hook 디렉토리로 복사한다(없으면 새 프로젝트에서 연관 저장소 기능이 조용히 빠진다).
- PROV-O 정렬 주석(D-23a): `wf:Execution`/`wf:Artifact`(equivalentClass 표기), `wf:consumed_by`/`wf:produces_to`/`wf:evidence_of`의
  inverseOf(`prov:used`/`prov:wasGeneratedBy`/`prov:wasDerivedFrom`)를 TBox 소스(`schemas/v07/tbox.ttl`)에 주석으로 명시하고
  `schemas_to_tbox.py`로 생성 TBox를 재생성했다. 공리로 단언하지 않고 `prov:`를 import하지 않는다. 방향 주의(역 관계)를 주석에 적었다.
- `tests/test_skill_interactions.py`: 하드코딩된 `0.10.1` 요구를 위 방식으로 교체.
- 패키지 동기 버전은 v0.13.0으로 올렸다. 스킬 독립 semver: `mso-work-memory` 0.11.0, `mso-scaffold-design` 0.11.0,
  `mso-workflow-design` 0.12.0(IRI lint 0.11.0 위), `mso-repository-setup` 0.12.2. 변경 없는 스킬은 유지한다.

### Fixed

- `sf_node.py`, `wf_node.py`, `wf_to_ttl.py`, `schemas_to_tbox.py`, `workflow_to_markdown.py`, `workflow_to_mermaid.py`, `init.py`,
  `workflow-context-hook.py`에 `from __future__ import annotations`를 넣었다. 시스템 python3(3.9)에서 `X | None` 문법으로 죽어
  `scaffold-check` 훅이 비차단이라 조용히 실패하던 문제다.

### Tests

- Python 3.11 + `pyshacl`, `rdflib`, `pytest` 환경에서 이 브랜치에 실행: `mso-workflow-design` `126 passed`, `mso-work-memory` `78 passed`,
  `mso-repository-setup` `16 passed`, `mso-work-memory-link` `6 passed`, `mso-scaffold-design` `5 passed`, 패키지 `tests/` `15 passed`(합계 246).
- 패키지 `tests/test_skill_interactions.py`는 원격 `main`에서 이미 3건 실패하던 상태였다. README 헤더와 모든 스킬 버전이 `0.10.1`이라고
  하드코딩해 두었기 때문이다. 이번에 README 헤더가 changelog 최신 버전과 같은지, 각 스킬 버전이 semver 형식인지만 확인하도록 바꿨다
  (스킬 독립 semver 방침과 맞춤). 나머지 1건(`scaffold-check` 인벤토리 불일치)은 3.9 호환 수정으로 통과한다.
- 시스템 python 3.9에서는 기존 시험 일부(`X | None`을 시험 코드가 직접 쓰는 파일, `tomllib`)가 수집 단계에서 실패한다. 이 변경과 무관한 기존 한계다.

### Known Gaps / 미검증

- `evidence_of`의 PROV-O 정렬 주석 중 "PROV는 사용·생성만으로 파생을 함의하지 않는다"는 서술은 W3C 명세로 확인하지 못했다.
- 연관 저장소 넛지는 파일 수정 시각 기준이라 체크아웃·풀로 바뀐 파일도 흔적으로 센다.
- artifact 층의 디렉토리 층 연결(`wf:inModule`)은 임시 문자열이다. 디렉토리 층(index.yaml)을 TTL로 옮기면 객체 속성으로 바꾼다.
- `pattern_to_workflow_draft.py`는 순차 Task 체인만 만든다(분기·Decision·artifact stream은 사람이 설계).
- 이 저장소에는 artifact registry 예시를 두지 않았다(소비 프로젝트의 `agent-context/index/artifacts.abox.ttl`).

### Note

- 바로 아래 `v0.11.0 (2026-09-28)` 항목은 `mso-workflow-design` 스킬의 독립 버전 라벨(IRI lint)이다. 패키지 동기 버전은 v0.12.1까지 진행돼 있어 이번 릴리스를 v0.13.0으로 올렸다.

## v0.11.0 (2026-09-28) — mso-workflow-design IRI Lint Gate

> `mso-workflow-design`의 `validate_abox.py`가 SHACL(v06/v07 shape) 옆에 IRI 표기
> 자체를 검사하는 lint 게이트를 추가한다. 기존 shape 위반 검출이 필수 property 누락
> 등 구조적 결함을 잡는다면, 이번 게이트는 IRI 문자열의 오탈자·대소문자 충돌·
> 미등록 타입 접두사를 잡는다(skb-ontology `ttl_validate.py`의 D3 case-folded
> collision 검사와 대응 개념).

### Added

- `mso-workflow-design/scripts/validate_abox.py`에 `find_iri_lint_issues()` 함수 추가.
  v06/v07 파일 전체를 합친 그래프에서 다음을 검사한다:
  - `[I0]`/`[I1]` IRI ASCII-only, 공백 금지
  - `[I2]` `wf:<type-prefix>/<slug>...` 형태 인스턴스 IRI의 타입 접두사가
    `KNOWN_IRI_TYPE_PREFIXES`(`artifact`, `criticaldep`, `keydecision`, `milestone`,
    `module`, `node`, `phase`, `project`, `rail`, `sc`, `stream`, `workflow`)에
    등록되어 있는지
  - `[I3]`/`[I4]` 경로 세그먼트가 비어있지 않고 `lowercase [a-z0-9_.-]` 패턴을 따르는지
  - `[I5]` case-fold 시 서로 다른 IRI가 충돌하는지 (예: `Workflow/Foo` vs `workflow/foo`)
  - 단일 세그먼트(vocabulary term, class/property camelCase)는 검사 대상에서 제외한다.
- `validate_abox()` 반환 dict에 `iri_lint_issues` 키 추가. 위반이 있으면 SHACL/기타
  구조 검사와 동급으로 `ok=False` 처리된다.
- `mso-workflow-design/tests/test_iri_lint.py` 신규(6개 테스트) — ASCII/공백,
  case-folded 충돌, 미등록 타입 접두사, 세그먼트 표기 위반, 정상 케이스 통과를 검증.
- `SKILL.md` Step 3 검사 항목 목록에 `⑦ IRI lint`를 추가.

### Changed

- `mso-workflow-design` 버전을 0.10.1 → 0.11.0으로 올렸다(기존 게이트에 새 검증
  차원을 추가하는 additive minor bump).

> Claude Code, Codex 두 provider만 지원하던 `init.py --hook`의 work-memory/scaffold-check
> hook 자동 등록을 Antigravity로 확장한다. Antigravity는 camelCase I/O에
> `PreToolUse`/`PostToolUse`/`PreInvocation`/`PostInvocation`/`Stop` 5개 이벤트만 제공하고
> `SessionStart`/`UserPromptSubmit`/`PreCompact`에 대응하는 이벤트가 없어, 어댑터를 통해
> 기존 snake_case 훅 계약을 그대로 재사용한다.

### Added

- `init.py --hook --provider antigravity`: `.agents/scripts/`(hook 스크립트 + `sf_node.py` +
  scaffold schema 사본)와 `.agents/hooks.json`을 생성한다. hooks.json 최상위는 event가 아니라
  hook-name(`mso-work-memory`)으로 키잉되며, `PostToolUse`만 Claude/Codex처럼 matcher(`run_command|
  write_to_file|replace_file_content|multi_replace_file_content`)+hooks 그룹 구조이고
  `Stop`/`PreInvocation`은 matcher 없는 flat 배열이다. hooks.json 스펙은
  [Antigravity Hooks 공식 문서](https://antigravity.google/docs/hooks/)로 검증했다(확인: 2026-08-28).
- `mso-work-memory/hooks/adapter_antigravity.py` (신규): Antigravity camelCase JSON을
  기존 훅이 기대하는 snake_case(`tool_name`/`tool_input`/`hook_event_name`/`session_id`/`prompt`)로
  변환해 훅 스크립트를 서브프로세스로 그대로 실행하고, 그 stdout을 Antigravity 출력 스키마로
  되감는다. 4가지 모드:
  - `posttooluse` → `PostToolUse` 그대로. 출력은 항상 `{}` (텍스트 채널 없음 — 공식 스펙 제약).
  - `stop` → `Stop` 그대로. `{"decision": "continue", "reason": "..."}`. 터미널 렌더링을
    가정한 ANSI 색상 코드(`stop-check.sh`)는 제거한다.
  - `session` → `PreInvocation`, `invocationNum==0`에서만 실행 (`SessionStart` 근사) —
    work-memory-check.sh, release-context.sh.
  - `turn` → `PreInvocation`, 매 호출 실행 (`UserPromptSubmit` 근사) — workflow-context-hook.py,
    uug-context-hook.py. 프롬프트 원문은 `transcriptPath`의 마지막 user 턴으로 근사한다
    (Antigravity `PreInvocation` 입력에는 프롬프트 필드가 없음).
- 테스트: `mso-repository-setup/tests/test_init_hook.py`에 antigravity 케이스 5종
  (full parity, uug install-gating, idempotency, worthy-paths 보존, 기존 hooks.json 보존),
  `mso-work-memory/tests/test_adapter_antigravity.py` 신규(4모드 단위 테스트).

### Changed

- `install.sh` 사용법 주석에 기존에 이미 존재했던 `--gemini`(→ `~/.gemini/antigravity/skills`)
  플래그를 반영했다(기능 변경 없음, 문서 누락 정정).
- 패키지 동기 버전은 v0.12.1로 올렸다. 독립 semver인 `mso-work-memory`는 v0.10.0에서
  v0.10.1로 올랐고, 변경 없는 `mso-workflow-optimizer`는 v0.7.0을 유지한다.

### Known Gaps / 미검증

- `PreCompact`에 대응하는 Antigravity 이벤트가 없어 등록하지 않는다.
- hook 프로세스의 cwd가 workspace root라는 가정(상대경로 command 생성 근거),
  `command` 문자열이 셸을 통해 실행되는지, 비정상 종료·비-JSON stdout 처리,
  `.agents/hooks.json`(워크스페이스) vs `~/.gemini/config/hooks.json`(전역) 우선순위,
  `PreInvocation`의 `invocationNum`이 대화 재개(resume) 시 리셋되는지 —
  모두 공식 문서 미기재. 실제 Antigravity 프로세스로 검증하지 못했다.
- `mso-repository-setup`의 §3.3(규칙 파일 정렬: `AGENTS.md`/`GEMINI.md`/`.agents/rules/*.md`)은
  미착수. 단 스킬 심볼릭 링크 자체(`~/.gemini/antigravity/{skills,rules,global_workflows}`)는
  `00_agents_global_links/sync-agents-global.sh`가 이 작업 이전부터 이미 지원하고 있었다.
- 상세 근거·항목별 설명은 `planning/mso-PLAN-antigravity-provider-support.md` §2, §7.

### Tests

- `mso-repository-setup` 스위트: `16 passed`.
- `mso-work-memory` 스위트: `69 passed`.
- 실제 Antigravity 프로세스 없이 수동 payload로 adapter I/O만 확인했다(§7 참조) — Phase 4
  통합 검증은 아직 미완료.

### Note

- 이 항목은 원래 로컬 작업 채널(`repository-test`)에서 `v0.10.2`로 준비됐으나, 병합 시점에
  `main`이 이미 `v0.11.0`/`v0.12.0`(zvec 검색 자체완결 + Qwen3-Reranker 재정렬)까지 진행돼
  있어 `v0.12.1`로 재라벨링했다. 코드 변경분(`init.py`/`adapter_antigravity.py`/테스트)은
  두 버전 사이에 변경되지 않은 파일이라 충돌 없이 그대로 적용됐다.

## v0.12.0 (2026-08-27) — zvec 검색에 Qwen3-Reranker 재정렬 추가

> v0.11.0의 다국어 임베딩 벡터 검색은 주제가 살짝만 겹쳐도 무관한 항목과 진짜 관련 항목의 유사도 구간이 겹쳐 정밀도가 떨어졌다. Qwen3-Reranker-0.6B(LM Studio 로컬, OpenAI 호환 API)로 후보 풀을 재정렬해 해소한다.

### Added

- `simple_kb.py`: `rerank_score(query, document, base_url, model)` — Qwen3-Reranker 공식 프롬프트 템플릿(system: yes/no 지시, user: `<Instruct>/<Query>/<Document>`, assistant: `<think>\n\n</think>\n\n` 프리필)으로 첫 생성 토큰의 "yes"/"no" logprob을 얻어 `softmax(yes, no)`를 [0,1] 관련성 점수로 반환.
- `rerank(query, docs, base_url, model)` — 벡터 검색 후보 풀을 관련성 점수 내림차순으로 재정렬. LM Studio/모델 불가 시 경고 후 원래(벡터 유사도) 순서로 자동 폴백.
- `search` 서브커맨드에 `--no-rerank`(기본은 rerank 켜짐), `--lmstudio-url`(기본 `LMSTUDIO_URL` env 또는 `http://localhost:1234/v1`), `--rerank-model`(기본 `qwen3-reranker-0.6b`) 추가.
- 후보 풀 상한 `RERANK_POOL_CAP=30` — reranker 호출은 후보 하나당 LLM 요청 1번이라 레이턴시 상한을 둔다.
- 검색 결과 출력에 `rerank=`/`vec=` 두 점수를 모두 표시(재정렬 여부와 근거를 함께 보여줌).

### Fixed / Discovered (LM Studio API 제약)

- LM Studio `/v1/chat/completions`는 OpenAI의 `response_format: {"type":"json_object"}`(느슨한 JSON 모드)를 지원하지 않고 `json_schema`만 받는다(2026-08-27 실측: 400 `'response_format.type' must be 'json_schema' or 'text'`). 빈 스키마(`{"type":"object"}`)로 감싸면 기존과 동일한 느슨한 JSON 강제 효과를 낸다 — 이 프로젝트 안의 다른 OpenAI 호환 호출부에도 동일 제약이 적용된다.
- LM Studio는 chat/completions의 `messages` 배열 마지막에 `role: "assistant"`로 부분 응답을 주면 그 지점부터 이어서 생성한다(프리필 지원 확인) — Qwen3-Reranker가 `<think></think>` 이후 곧바로 yes/no만 내도록 강제하는 데 필수.
- 임베딩 모델은 `GET /v1/models`에 `text-embedding-<hf-name>` 접두사가 붙어 노출된다(예: `nomic-embed-text-v2-moe` → `text-embedding-nomic-embed-text-v2-moe`) — 채팅 모델과 네이밍 규칙이 다르므로 `model` 파라미터에 그대로 쓰면 404가 난다.

### Changed

- 패키지 동기 버전을 v0.12.0으로 올렸다. 독립 semver인 `mso-work-memory`는 v0.10.0, 변경 없는 `mso-workflow-optimizer`는 v0.7.0을 유지한다.

### Tests

- 실 프로젝트(외부 Chatbot-1.0 레포) work-memory 17,900+ entry 인덱스에 실제 질의 — rerank 끈 상태에서 무관 항목 3건(vec 0.377~0.447)이 진짜 관련 항목 2건(vec 0.382~0.449)과 유사도 구간이 겹쳐 구분 불가였음을 확인. rerank 켠 상태에서는 무관 항목 전부 `rerank=0.000`(명확한 "no")으로 걸러지고 진짜 관련 항목만 `rerank=0.536~0.926`으로 남아 정밀도 개선을 실측 확인.
- LM Studio(`google/gemma-4-e4b`, `qwen3-reranker-0.6b`, `text-embedding-nomic-embed-text-v2-moe`) 로컬 서버 대상 chat completion / embeddings / rerank 3개 엔드포인트 전부 실 호출로 검증.

## v0.11.0 (2026-08-26) — work-memory zvec 시맨틱 검색 자체완결

> `wm_node.py search`/`reindex`가 참조하던 외부 스킬 `simple-knowledge-zvec`이 실제로는 이 저장소에도, 어떤 설치 환경에도 존재한 적이 없었다(파일시스템 전체 탐색으로 확인) — 문서·코드상으로만 존재하고 실행 불가능한 기능이었다. 이번 릴리스에서 `mso-work-memory` 내부로 흡수해 자체완결시키고, 기본 임베더를 해시(어휘 유사도)에서 다국어 시맨틱으로 바꿨다.

### Added

- `skills/mso-work-memory/scripts/simple_kb.py` — zvec 기반 로컬 지식 인덱스. `init`(컬렉션 생성) / `add`(전체 재빌드, 384-dim) / `search`(topk 코사인 유사도, `--tags` 후처리 필터) 3개 서브커맨드로 `wm_node.py`의 기존 호출 계약을 그대로 만족한다.
- `--embedder multilingual`(신규 기본값) — `sentence-transformers`의 `paraphrase-multilingual-MiniLM-L12-v2`(384-dim). zvec 자체 내장 `DefaultLocalDenseEmbedding`은 기본 모델이 영어 전용 `all-MiniLM-L6-v2`라 한국어 위주 work-memory에 부적합해 별도로 채택했다. 모델 로드 실패(미설치/오프라인) 시 문자 n-gram 해싱 기반 `hash` 임베더로 자동 폴백한다.
- 인덱스 embedder 사이드카 마커(`.{collection}.embedder`) — `add`가 쓴 embedder 이름을 기록하고, `search`가 다른 embedder를 지정해도 인덱스가 실제로 빌드된 embedder에 자동으로 맞춘다. 벡터 공간이 다른 embedder로 잘못 질의해 무의미한 유사도가 나오는 사고를 방지한다.

### Fixed

- `wm_node.py`의 `cmd_search`/`cmd_reindex`가 찾던 `simple_kb.py` 경로 후보 목록에 `Path(__file__).parent / "simple_kb.py"`(colocated 버전)를 최우선으로 추가했다. 과거 외부 `~/.claude/skills/simple-knowledge-zvec/scripts/simple_kb.py` 경로는 하위호환 fallback으로만 유지한다.
- `_build_graph()`가 `relations` 필드를 `list[{type,target}]`이 아닌 형식(예: 실수로 `dict`를 쓴 entry)을 만나면 `AttributeError`로 전체가 죽던 걸, 해당 entry의 relations만 경고 후 skip하도록 방어 처리했다 — `stats`/`show`/`graph` 전부에 영향을 미치던 크래시였다.

### Changed

- 패키지 동기 버전을 v0.11.0으로 올렸다. 독립 semver인 `mso-work-memory`는 v0.9.0, 변경 없는 `mso-workflow-optimizer`는 v0.7.0을 유지한다.

### Tests

- 실 프로젝트(외부 Chatbot-1.0 레포) work-memory 17,800+ entry 전체를 `reindex`로 재인덱싱 — 52초 완료.
- 시맨틱 임베더 검증: 실제로 같은 주제를 다루는 issue-note 쌍이 완전히 무관한 도메인 쌍보다 코사인 유사도가 확실히 높음을 확인(0.667 vs 0.234~0.436, 실제 인덱싱 원문 기준). 손으로 축약한 짧은 문구로 재현했을 땐 반대로 나왔는데, 이는 테스트 스크립트가 실제 인덱싱 텍스트와 다른 문구를 써서 생긴 진단 오류였음을 재확인 후 정정.
- `stats`/`graph` 명령이 relations 포맷이 깨진 entry가 섞인 17,900+ entry 저장소에서도 크래시 없이 정상 동작함을 확인.

### Compatibility

- 기존에 `hash` embedder로 빌드된 `.zvec` 인덱스는 embedder 마커가 없어 다음 `search` 시 새 기본값(`multilingual`)으로 재질의될 수 있다 — `wm_node.py reindex`로 재빌드할 것을 권장한다.
- `sentence-transformers` 패키지와 최초 1회 모델 다운로드(~420MB, Hugging Face)가 필요하다. 오프라인이거나 미설치된 환경에서는 자동으로 `hash`로 폴백하므로 기능 자체는 깨지지 않는다.

## v0.10.1 (2026-08-20) — Codex Hook Parity Patch

> Claude Code 중심으로 작성된 v0.10.0 기능을 provider-neutral runtime contract로 정리하고, Codex 프로젝트 훅의 누락을 복구한다.

### Fixed

- `init.py --hook --provider codex`가 `.codex/config.toml`에 `PostToolUse` auditlog/scaffold-check, `UserPromptSubmit` workflow-context/UUG-context, `SessionStart(startup/compact/resume)` release-context를 등록한다. 이벤트 이름과 `UserPromptSubmit` stdout의 컨텍스트 주입 의미론은 [OpenAI Codex Hooks 공식 문서](https://learn.chatgpt.com/codex/hooks)로 검증했다.
- v0.10.0에서 빠진 `agent-context/work-memory/release-record/` 부트스트랩을 복구했다.
- `--worthy-paths` 없이 hook 설치를 재실행해도 기존 Claude `settings.json` 또는 Codex `config.toml`의 `WM_WORTHY_PATHS` 값을 보존한다.
- `_ensure_gitignore`가 `.zvec/` 한 줄만 보고 조기 종료하던 로직을 고쳐, 기존 프로젝트에도 새 `.mso/state/` ignore를 보강한다.
- Codex `PostToolUse`의 `apply_patch` 입력을 auditlog가 추적하고 `tool_input.command`에서 요약한다.

### Changed

- workflow cursor 정본을 `.claude/state/workflow-cursor.json`에서 `.mso/state/workflow-cursor.json`으로 옮겼다. 구 경로는 읽기·삭제 fallback으로 유지해 v0.10.0 프로젝트를 깨지 않는다.
- 프로젝트 루트 환경변수는 `PROJECT_DIR` → `CODEX_PROJECT_DIR` → `CLAUDE_PROJECT_DIR` 순서로 정규화한다.
- `install.sh --codex`의 대상은 [Codex Skills 공식 문서](https://learn.chatgpt.com/codex/build-skills)에 명시된 user-scope `~/.agents/skills`다. `~/.codex/skills` 설치는 `--codex-legacy`로 분리했다. 설치 스크립트가 기존 전역 링크를 자동 삭제하거나 마이그레이션하지는 않는다.
- 모든 MSO `SKILL.md` frontmatter의 비표준 최상위 `version`/`triggers`/role 필드를 `metadata` 아래로 이동해 Codex skill validator 허용 스키마에 맞췄다.
- 패키지 동기 버전은 v0.10.1로 올렸다. 독립 semver인 `mso-work-memory`는 v0.8.1, 변경 없는 `mso-workflow-optimizer`는 v0.7.0을 유지한다.

### Compatibility

- `.codex/hooks.json`은 중복 실행을 피하기 위한 빈 compatibility 파일로 유지하고, Codex hook 정본은 `.codex/config.toml` 하나로 둔다.
- `uug-grounding`이 설치되지 않은 환경에서는 UUG hook의 복사와 등록을 계속 생략한다.
- 기존 사용자 프로젝트의 `.codex/`, `.claude/`, `agent-context/`는 이 소스 패치만으로 자동 변경되지 않는다. 적용하려면 대상 프로젝트에서 `init.py --hook ... --provider codex`를 명시적으로 다시 실행해야 한다.

### Tests

- 전체 repository test suite: `269 passed`.
- MSO 스킬 10개: Codex `skill-creator/scripts/quick_validate.py` 전부 통과.
- 임시 프로젝트에 Codex hook을 copy-form 설치한 뒤 `codex -C <temp> --strict-config doctor`에서 project config load 통과.

## v0.10.0 (2026-08-20) — Runtime Context-Pack Retrieval

> 기억 회수의 키는 사용자 발화가 아니라 workflow 실행 위치다. mono/umbrella-repo에서 workflow가 많아질 때 스코프 밖 기록이 스코프 안 기록을 밀어내던 문제를, 하드 필터와 cursor 기반 자동 주입으로 해결한다.

### Added

| 추가 | 내용 |
|------|------|
| `skills/mso-work-memory/scripts/wm_context.py` | 런타임 context-pack 검색. `node --node <id> [--ttl <abox>]` / `query "<자유 질의>"` / `cursor set\|show\|clear`. lexical 랭킹(타입 우선순위 + 18×태그 교집합 + 토큰 매치 + module 보너스)이라 zvec 인덱스가 필요 없다. core는 stdlib only, rdflib는 `--ttl` 경로에서만 lazy import. **ContextPack 스코어링의 단일 정본.** |
| 하드 필터 / 멀티 루트 | `--filter-tag`(반복, AND) / `--filter-module`은 스코어링·relation 확장 *이전에* 풀을 잘라 스코프 밖 entry의 재진입을 차단한다. `--extra-root`(반복)로 umbrella-repo의 다른 work-memory 루트를 병합한다(id는 first-seen-wins, 메인 루트 우선). |
| workflow cursor | `.claude/state/workflow-cursor.json` — "지금 어느 node를 수행 중인가". 가변 상태라 append-only JSONL에 두지 않는다(RN의 "current는 derived view — 저장 금지"와 같은 경계). `stop-check.state` 선례를 따른 gitignore 대상. |
| `skills/mso-work-memory/hooks/workflow-context-hook.py` | `UserPromptSubmit` 훅. cursor가 가리키는 node의 pack을 plain stdout으로 주입한다. cursor 부재·파손, 스크립트 부재, workmem 부재, 빈 결과는 모두 무출력·exit 0. `MSO_WORKFLOW_CONTEXT_TOP_K`(기본 3 — 매 턴 주입이라 보수적), `MSO_WORKFLOW_CONTEXT_DISABLED=1`. |
| `wm_node.py new --metadata` / `--meta` | 타입별 스키마 필수 metadata를 CLI로 기록한다. `--metadata '<json>'`은 리스트·중첩(AR의 `options`)용, `--meta key=value`(반복)는 스칼라용. `--meta`는 semver 보존을 위해 값을 JSON 파싱하지 않고 `true`/`false`/`null`만 리터럴로 변환한다. |
| `wm_node.py relate <source> <type> <target>` | 사후 라이프사이클 엣지 확정. `followed-by`(AR→UD), `resolved-by`(IN→TS), `released-in`/`verified-in`/`invalidated-by`(*→RN)는 target이 나중에 생겨 entry 작성 시점에 달 수 없다. |

### Changed

- `mso-workflow-optimizer` v0.7.0 — 컴파일 타임 ContextPack의 스코어링·선택을 `wm_context.py`에 위임한다(`MemoryEntry`/`_entry_score`/`_expand_related`/`build_context_pack` 제거). sibling `skills/` 우선, `~/.claude/skills/` fallback — 후자를 우선하면 승격본(`repository/`) 심링크를 읽어 개발 중 stale 코드가 걸린다. 부수 효과로 컴파일 타임 로딩에도 dot-dir 스킵(`.zvec`, `.migration-archive`)과 id dedup이 적용된다.
- `mso-work-memory` SKILL.md v0.8.0 — "런타임 Context Pack" 섹션 신설(node/query 모드, 하드 필터 vs 소프트 부스트, cursor, 가중치 감각).
- `mso-repository-setup` `init.py --hook` — `workflow-context-hook.py`를 `UserPromptSubmit`에 등록하고, `release-context.sh`↔`wm_release.py` 선례대로 `wm_context.py`를 copy-form 동봉한다. Claude provider 한정(Codex는 SessionStart 밖 stdout 전달 의미론 미검증).
- `tokenize` 정규식에 한글을 추가했다(`[A-Za-z0-9_.-]{3,}|[가-힣]{2,}`). 한국어 질의의 토큰 기여가 0이던 문제를 해소한다. 다만 토큰 매치는 개당 1점이라 타입 우선순위(12~30) 격차를 넘지 못하므로, 타입을 가로지르는 랭킹은 `--tags`(18×)로 잡아야 한다. 교착어 조사 변형(`검토` ≠ `검토했다`)은 형태소 분석이 필요해 미해결로 남는다.

### Fixed

- `wm_node.py validate`가 `list[str]` 필드를 truthiness로 검사해, `new`가 `--tags` 없이 만든 entry가 자기 validate를 통과하지 못하던 왕복 불일치를 수정했다(`LIST_REQUIRED_FIELDS` 분리 → 타입 검사). 부수적으로 `tags`가 list가 아닌 경우를 새로 잡는다. 스칼라 필드의 빈 값 탐지력은 유지된다.
- `new`가 태그 없이 entry를 만들면 stderr로 힌트를 낸다 — context-pack 검색에서 태그 교집합이 18× 가중치를 갖게 되면서 무태그 entry는 회수되기 어려워졌기 때문이다.

### 왜 UserPromptSubmit인가 (기각된 대안)

plain stdout이 모델 컨텍스트에 주입되는 이벤트는 `SessionStart`/`UserPromptSubmit`/`UserPromptExpansion` 뿐이다. `PreToolUse`는 tool args(파일 경로 → `wf:dirPath`)로 node 식별 신호가 가장 풍부하지만, 모델에 닿는 유일한 경로가 `permissionDecision=deny`라 **tool을 차단해야만 전달되고**, 타이밍도 이미 결정이 내려진 뒤여서 provisioning에 부적합하다. 향후 "이 Edit이 이전 UD와 충돌한다"를 잡는 drift guard로 분리한다.

훅은 에이전트 판단을 제거하지 못하고 **분할상환**한다 — cursor를 쓰려면 'node 진입'을 이미 알아야 하기 때문이다. 대신 한 번 쓰면 그 node에 머무는 이후 턴은 자동으로 받는다.

### 테스트

`mso-work-memory` 60 pass — 신규 `test_wm_context.py`(13), `test_wm_node_metadata.py`(11), `test_wm_node_relate.py`(8), `test_wm_node_validate.py`(5), `test_workflow_context_hook.py`(10). `mso-workflow-optimizer` 4 pass(cross-skill 위임 경로 end-to-end). `mso-repository-setup` 신규 `test_init_hook.py` 5 pass — 훅 등록·copy-form 동봉·멱등성·기존 settings 보존. 이 스킬의 최초 테스트다.

## v0.9.2 (2026-07-22) — Nested Work-Memory Repository Hooks

> work-memory가 별도 Git 저장소여도 hook이 상위 저장소를 오인하지 않는다.

### Fixed

- `commit-work-memory.sh`가 `WORKMEM_DIR`을 소유한 Git 저장소를 자동 탐색해, 중첩 `agent-context` 저장소의 work-memory만 stage·commit하도록 수정했다.
- `work-memory-check.sh`가 중첩 work-memory를 상위 저장소 pathspec으로 조회해 SessionStart가 지연되는 문제를 수정했다. 이제 work-memory 소유 저장소에서만 Git 이력과 working tree를 검사한다.
- 중첩 저장소 자동 커밋·SessionStart 점검 회귀 테스트를 추가했다.

## v0.9.0 (2026-07-17) — Work-Memory Release Governance

> 교훈에 유효기간을 부여한다. release-note(RN)가 상태 축의 앵커가 되어, 릴리스가 전제를 바꿀 때 어떤 UD/AD/TS/PT/PR 이 더 이상 동작하지 않는지를 append-only 그래프에서 도출한다.

### Added

| 추가 | 내용 |
|------|------|
| `release-record/release-note.jsonl` (RN) | work-memory 9번째 entry 타입. `metadata.version/released_at/kind(release\|rollback)/scope`. current 는 저장하지 않고 derived view 로 도출한다. |
| relation 4종 | `released-in`(TS/UD/AD → RN), `verified-in` / `invalidated-by`(UD/AD/TS/PT/PR → RN), `rolls-back`(RN → RN). 롤백은 기존 RN 수정이 아니라 `kind=rollback` RN append + `rolls-back` 엣지다. |
| `skills/mso-work-memory/scripts/wm_release.py` | `current` / `validity` / `context` CLI. stdlib-only — copy-form hook 배포를 위해 wm_node.py 와 독립. |
| `skills/mso-work-memory/references/queries/` | TTL projection 용 SPARQL 3종 (`release-current`, `release-invalidated-active`, `release-revalidation-candidates`). JSONL CLI 와 같은 파생 규칙의 두 구현. |
| `skills/mso-work-memory/hooks/release-context.sh` | SessionStart(startup/compact/resume) 훅. 현재 릴리스·무효화 교훈·재유효 후보를 컨텍스트로 주입. RN 미사용 프로젝트에서는 무출력. |

### Changed

- `mso-work-memory` schema v1.3.0 / SKILL.md v0.7.0 — "릴리스·유효성 거버넌스" 섹션 신설 (derived current, 롤백 이벤트, 롤백 캐스케이드 derived, PR.status 근거 트레일).
- TBox 에 `wm:ReleaseNote` 클래스와 4개 ObjectProperty 추가, SHACL 에 RN target 제약 + `rolls-back` subject 제약(`sh:targetSubjectsOf`) 추가.
- `wm_node.py` 기본 어휘와 `wm_to_ttl.py` TYPE_CLASS/RELATION_PREDICATE/디스커버리에 `release-record/` 반영.
- `mso-repository-setup` `init.py --hook` 이 `release-context.sh` + `wm_release.py` 를 copy-form 으로 복사하고 SessionStart(startup 포함)에 등록한다.
- 테스트 확장: release lifecycle e2e(릴리스→무효화→롤백→재유효 후보), `rolls-back` subject 제약, hook 전달 의미론 (10 passed).

## v0.8.2 (2026-07-09) — Workflow Observation alias

> workflow graph 노출을 `mso-workflow-observation`이라는 좁은 public rail로 제공한다.

### Added

| 추가 | 내용 |
|------|------|
| `skills/mso-workflow-observation/` | `mso-graph-observability`의 workflow scope를 감싸는 alias skill. `execution-rail.md`, `artifact-stream-graph.md`, `repository-graph.md`를 관측 산출물로 삼는다. |
| `scripts/mso-workflow-observation.py` | 내부적으로 `skills/mso-graph-observability/scripts/observe_graph.py`를 호출하는 wrapper. |

### Changed

- `mso-orchestration` 라우팅에 `mso-workflow-observation`, `workflow observation`, `workflow graph 노출` 트리거를 추가했다.
- `install.sh` 설치 대상에 `mso-workflow-observation`을 포함했다.
- Mermaid node label line break를 `<br/>`로 통일해 GitHub/Obsidian 계열 Mermaid renderer에서 graph가 깨질 가능성을 낮췄다.
- control-only 뷰는 `workflow-graph.md` 대신 `execution-rail.md`로 생성한다. artifact 소비/생산까지 포함한 통합 뷰는 `repository-graph.md`가 담당한다.
- `execution-rail.md`는 Artifact node와 Artifact Node Index를 제외한다. Artifact 소비/생산 및 provenance는 `artifact-stream-graph.md`와 `repository-graph.md`에서 확인한다.

## v0.8.1 (2026-07-08) — Hermes Bridge 지원 폐기

> `mso-hermes-bridge`를 MSO 기본 실행 plane에서 제거한다. Hermes Agent를 외부 Executor로 붙이는 방식은 skill/runtime 배선을 늘려 오류 표면이 커졌으므로, work-memory/workflow 정리와 실행 자동화는 LangGraph 기반 artifact 경로로 집중한다.

### Removed

| 제거 | 내용 |
|------|------|
| `skills/mso-hermes-bridge/` | Hermes Agent 외부 Executor 위임 스킬 디렉토리를 제거했다. |
| `mso-orchestration` 라우팅 | Hermes Bridge 트리거와 초기화 커맨드를 제거했다. |
| `install.sh` | `SKILLS` 배열에서 `mso-hermes-bridge`를 제거했다. |
| README `## Skills` 테이블 | `mso-hermes-bridge` 행을 제거했다. |
| `mso-repository-setup` | `init.py --cleanup-hermes <project>`를 추가해 v0.8.0 적용 후 남은 Hermes Bridge 설정을 정리할 수 있게 했다. |

### Direction

- execution plane은 `mso-workflow-optimizer`를 통해 TTL workflow를 LangGraph artifact로 컴파일하는 경로를 우선한다.
- 외부 agent 위임은 MSO core skill을 늘리는 방식이 아니라 provider policy / generated graph adapter 수준에서 재검토한다.
- cleanup은 MSO가 만든 `.hermes/mso-context.md`, `.hermes/bridge.sh`, 전역 `mso-hermes-bridge` skill symlink만 대상으로 하며, Hermes 본체 설정(`~/.hermes/.env`, gateway/launchd)은 건드리지 않는다.

## v0.8.0 (2026-07-06) — 폐기됨: Hermes Bridge 외부 Executor 위임

> Hermes Agent를 MSO workflow의 외부 Executor로 위임하는 `mso-hermes-bridge` 스킬 추가. `wf:delegates_to :hermes-executor`로 선언된 step을 Hermes API Server(OpenAI-compatible, port 8642)로 HTTP 위임하고 Runs API 폴링으로 결과를 수집한다. MSO ROADMAP §7 Execution Metadata의 ExecutionMethod=api 구현 사례.

> 상태: v0.8.1에서 기본 지원 폐기. 이 항목은 실험 이력으로만 유지한다.

### Added

| 추가 | 내용 |
|------|------|
| `skills/mso-hermes-bridge/` | Hermes Agent 외부 Executor 위임 스킬. `scripts/hermes_bridge.py`(HTTP 위임 + Runs API 폴링), `scripts/setup-with-hermes.sh`(MSO init + Hermes 세팅 통합), `scripts/workflow_context.py`, `scripts/bridge.sh`(cron/launchd 호출용 wrapper), `hooks/hermes-repo-setup.sh`(기존 repository에 Hermes만 추가), `references/cron-examples.md`(crontab/launchd 예시). |
| `mso-orchestration` 라우팅 | Hermes 위임 트리거(`hermes 위임`, `hermes-bridge`, `외부 에이전트 위임`, `delegates_to hermes`)와 초기화 커맨드를 SKILL.md에 등록. |
| `install.sh` | `SKILLS` 배열에 `mso-hermes-bridge` 등록. |
| README `## Skills` 테이블 | `mso-hermes-bridge` 행 추가. |

### Design

- ExecutionSubject=Agent(Hermes), ExecutionMethod=api — MSO ROADMAP §7 Execution Metadata에서 선언한 실행 방식의 첫 구현체.

## v0.7.1 (2026-07-03) — UUG grounding 연동 넛지

> UUG(uug-grounding)가 발화에서 grounding한 `target_project`가 현재 레포와 다를 때만, 그 프로젝트의 `agent-context/` 위치를 `UserPromptSubmit` 훅으로 1줄 넛지한다. MSO만 설치하고 UUG를 세팅하지 않은 사용자에게는 어떤 흔적도 남기지 않는다(설치 시점 + 런타임 이중 게이팅).

### Added

| 추가 | 내용 |
|------|------|
| `hooks/uug-context-hook.py` (mso-work-memory) | `UserPromptSubmit` 훅. `ug.py dispatch --json`을 read-only subprocess로 호출해 `intent_id`/`target_project`를 읽는다. 게이팅 intent(기본 `work-on-project`)에 걸리고 `target_project ≠ $CLAUDE_PROJECT_DIR`이며 그 프로젝트에 `agent-context/`가 있을 때만 1줄 넛지, 그 외에는 항상 침묵·항상 exit 0. `ug.py` 부재/오류/timeout 시 조용히 no-op. 게이팅은 `MSO_UUG_CONTEXT_INTENTS`, 비활성화는 `MSO_UUG_CONTEXT_DISABLED=1`. |
| `init.py --hook` 설치 시점 게이팅 (mso-repository-setup) | `_find_uug_ug()`로 이 머신에 uug-grounding이 있는지 먼저 확인한다. 없으면 `uug-context-hook.py` 복사와 `settings.json` `UserPromptSubmit` 등록 자체를 생략한다 — MSO만 쓰는 사용자의 설정 파일에는 이 훅이 전혀 나타나지 않는다. |

### Design

- uug-grounding SKILL.md의 "MSO는 UUG를 모른다(단방향)" 경계에 대한 의도적 예외 — MSO가 UUG의 안정된 public CLI(`ug.py`)를 **read-only**로만 호출한다(역방향 없음, UUG는 여전히 MSO를 모름).
- 참조 대상은 cwd 프로젝트가 아니라 **UUG가 grounding한 target_project** — UUG 도입 목적 자체가 발화가 가리키는 프로젝트가 cwd와 다를 수 있다는 것이므로, cwd 비교만으로는 UUG를 쓰는 의미가 없다.
- Claude provider 전용 등록 — Codex는 `SessionStart` 밖 `UserPromptSubmit` stdout 전달 의미론이 미검증이라 보류(`work-memory-check.sh`가 SessionStart에만 넛지를 거는 것과 동일한 근거).

## v0.7.0 (2026-07-02) — Repository Graph: edge-first ontology (Rail/Stream)

> **Repository Graph = Execution Graph(Control Plane) + Artifact Stream Graph(Data Plane).** edge를 일급 인스턴스로 승격하고, Execution 주체(hand_off)·WorkflowGraph 평가 단위·Property Chain·Provenance·Trust 계산까지 온톨로지 레이어 v0.7~v0.10을 한 릴리스로 담았다.

### Added

| 추가 | 내용 |
|------|------|
| Rail/Stream 온톨로지 | `wf:Edge ⊃ Rail(제어)/Stream(공급망)` reification. railType: default/reads/delegates_to/escalates_to/measured_by/measures/evolves_to/tests_to. streamType: consumed_by/produces_to/evidence_of. 소스 SSOT는 `references/schemas/v07/{tbox,shapes}.ttl`, `schemas_to_tbox.py`가 생성·drift 가드. |
| Execution 모델 | `wf:Execution ⊃ Task/Decision/Eval` + `hasSubject`(self\|human\|model\|system\|workflow, 기본 self) + `subjectDetail`/`realizedBy`(Skill=sub-workflow). hand_off는 Execution→Execution 주체 전환 — HITL은 `escalates_to → Decision(human)` rail로 파생. |
| Terminal | `wf:Terminal ⊃ Start/End`. workflow당 Start=1, End≥1. Task out default-Rail 정확히 1 — 다중 분기는 shape 수준에서 불가능. |
| WorkflowGraph 평가 | `Eval --measures--> Workflow` = 소비 Artifact + Execution + 생산 Artifact closure 측정. `metricDimension` 7종. oracle 대상(evolves_to/tests_to)은 Workflow ∪ **Artifact** — 지식 artifact(prompt/ontology/KB)도 개선 대상. |
| Property Chain | `consumed_by ∘ produces_to = evidence_of` — OWL 공리(술어 projection) + `materialize_v07.py` SPARQL 파생. derived Stream은 `wf:derived`+`derivedFrom`로 표시, `.inferred.ttl` sibling 출력(정본 불변·멱등), 관측 `evidence_of*` 표기. |
| Provenance | Artifact: author/version/timestamp/validation/coverage/confidence (PROV-O 정렬 주석). Execution: method/policy/timestamp. SHACL은 값 형식만 오류, 충족은 validator 커버리지 경고. |
| Trust 계산 | `trust_v07.py` — Trust Policy(내장+YAML 재정의) 기반 Artifact/Execution/WorkflowGraph/repository trust + evidence 계보 전파(GIGO) + `measures` rail별 Oracle Decision 제안. **Trust는 저장하지 않는다** — 산출물은 리포트/JSON뿐. |
| validate_abox.py | TTL ABox(SSOT) 직접 검증 진입점. v0.6/v0.7 파일 단위 자동 감지 이중 스택. v0.7: SHACL + oracle disjoint/partition/loop control python 검사. v0.6: SHACL + directory shape + step multi-outgoing/legacy YAML 거버넌스 경고. |
| migrate_abox_v06_to_v07.py | v0.6→v0.7 변환. legacy Phase→Workflow 승격, judge→hasSubject, goto 문자열 전역 해석, usesTool→위임 Execution 합성, Start/End 합성, wf:target→measures rail. |
| observe_v07.py | Rail/Stream native 렌더러 — 호환 projection 없이 직접 순회. Start/End 정본 렌더, hand_off/measures edge, artifactType 무추론(unspecified 표기), provenance 열. |
| workflow-check.sh | hook 자산: `.abox.ttl` 저장 시 validate → materialize → trust report → observe 체인 자동 실행. |

### Changed

| 변경 | 내용 |
|------|------|
| 출력 규약 | 분석 리포트는 `agent-context/observability/*`, 시각화 md는 `agent-context/observability/graph/*`로 분리. 구 배치 리포트 잔재는 자동 제거. |
| 경계 정리 (v0.6.7) | Mermaid 렌더 규칙 서술을 observability SKILL 단일 소유로 이동. 관측기의 Step→Decision 조용한 승격 제거(shape-violation 표기). artifact_type은 TTL 명시 선언(`wf:artifactType`) > index > 추론. SSOT 거버넌스 판정은 validate_abox 소유. |
| v0.6 호환 | `wf_v07.project_v06_compat`는 deprecated — 외부 v0.6 소비자 전환 지원용만 유지. |


## v0.6.6 (2026-07-02) — Workflow shape and observability hardening

> **Workflow는 workflow로, 선택은 Decision으로, 산출물 측정은 Eval로 고정.** phase/validation 잔재를 정본 topology에서 제거하고, graph observability가 Mermaid 문서형 노드와 Eval target/measured artifact 관계를 명확히 렌더링하도록 강화했다.

### Changed

| 변경 | 내용 |
|------|------|
| workflow shape guard | Eval은 target workflow와 targetArtifact를 가져야 하며, targetArtifact는 target workflow의 Task/Decision 산출물이어야 한다. Eval/Decision은 2개 이상의 branch를 가져야 하고, branch와 같은 방향의 중복 `next` edge를 금지한다. |
| decision/eval wording | 선택·판단·라우팅은 Decision, 산출물 측정·평가·검증은 Eval이라는 설명을 `mso-workflow-design`에 정렬했다. |
| legacy migration | YAML의 `phases`를 `workflows`로, `type: validation`을 `type: eval`로 전환하는 migration script와 regression test를 추가했다. |
| observability renderer | repository/workflow/artifact graph가 Mermaid 문서형 artifact, Eval `target` edge, measured artifact identity, dotted `delegates_to` edge를 안정적으로 렌더링하도록 개선했다. |
| TBox/SHACL sync | workflow TBox와 generated SHACL shape를 새 Eval/Decision/Artifact stream 제약에 맞춰 재생성했다. |
| 민감정보 정리 | 배포 파일에 남아 있던 개인 식별 예시 owner/evaluator를 generic fixture로 치환하고, secret/token/absolute path 후보 스캔을 통과했다. |
| 버전 정렬 | README, changelog, 모든 MSO skill frontmatter 버전을 v0.6.6으로 정렬. |

## v0.6.5 (2026-07-01) — Eval artifact provenance

> **Oracle Eval이 평가하는 artifact를 target workflow의 실제 산출물로 고정.** TTL ABox가 SSOT인 상황에서 Eval의 `targetArtifact`가 target workflow 내부 task/decision 산출물과 어긋나면 shape 검증이 실패하고, 관측 그래프는 같은 산출물을 `produces`와 `measured_by`가 공유하는 단일 data node로 렌더링한다.

### Changed

| 변경 | 내용 |
|------|------|
| eval targetArtifact shape | `Eval --target--> workflow`의 plain `targetArtifact`는 target workflow의 `wf:hasNode` 아래 `Task`/`Decision`이 생산한 `wf:deliverables` 또는 output directory artifact와 일치해야 함. |
| workflow validator | `wf_to_ttl.py validate`에 `eval_target_artifact_mismatches` 검증 결과를 추가하고, 위반 시 `ok=false`로 실패 처리. |
| graph observability | Eval measured artifact가 target workflow 산출물과 일치하면 producer의 data ref를 재사용해 `produces`와 `measured_by`가 같은 Mermaid node에 붙도록 수정. |
| target scope | root-scoped workflow에서 sibling workflow를 Eval target/evolves로 참조할 때 workflow URI scope가 현재 node scope로 잘못 좁혀지지 않도록 보정. |
| templates/tests | root workflow template의 testing Eval target을 development 산출물 평가로 정렬하고, provenance shape 및 rendering identity regression test 추가. |
| 버전 정렬 | README, changelog, 모든 MSO skill frontmatter 버전을 v0.6.5로 정렬. |

## v0.6.4 (2026-07-01) — Decision/Validation loop gates

> **Eval을 산출물 평가/evolve gate로 좁히고, 결정적 검증·HITL 승인 루프는 Decision gate로 표현.** TTL ABox가 SSOT인 상황에서 `wf:Decision + wf:Validation` 검증 게이트와 `decisionSubject="user"` 승인 게이트를 loop control shape가 인식하도록 정리했다.

### Changed

| 변경 | 내용 |
|------|------|
| loop control shape | `wf:next`/branch 순환의 제어점을 `wf:Eval`뿐 아니라 `wf:Validation` gate, `decisionSubject="user"`인 `wf:Decision` gate까지 인정. agent Decision만 있는 재귀 루프는 계속 실패. |
| workflow validator | `wf_to_ttl.py` 내부 feedback-loop detector를 SHACL과 같은 정책으로 정렬. |
| eval shape guard | Eval은 직접 `wf:next`를 쓰지 않고 fail/pass branch를 사용하며, fail branch downstream Task가 Eval target workflow를 `wf:evolves`로 선언해야 한다는 v0.6.3 이후 정책 유지. |
| regression tests | user Decision loop, TTL-only `Decision + Validation` loop, Eval-controlled loop, uncontrolled agent Decision loop 테스트를 분리해 회귀 방지. |
| observability contract | TTL 관측에서 deterministic validation gate는 Eval이 아니라 Decision으로 렌더링될 수 있음을 명확화. |
| 버전 정렬 | README, changelog, 모든 MSO skill frontmatter 버전을 v0.6.4로 정렬. |

## v0.6.3 (2026-06-30) — Stop reminder throttle

> **Stop hook이 매 턴 사용자에게 같은 안내를 반복하는 문제를 상태 파일로 완화.** reminder 출력은 1회 표시 뒤 다음 Stop 1회를 억제하지만, work-memory 자동 커밋 백스톱은 계속 실행한다.

### Changed

| 변경 | 내용 |
|------|------|
| stop-check hook | `mso-work-memory/hooks/stop-check.sh` 추가. `.claude/state/stop-check.state`를 사용해 첫 Stop 출력 후 다음 Stop 1회를 무출력으로 통과시키고 state를 삭제. |
| setup copy-form | `mso-repository-setup init.py --hook --provider claude`가 `stop-check.sh`를 `.claude/scripts/`로 복사하고 Stop hook에 등록. |
| state gitignore | setup 대상 `.gitignore`에 `.claude/state/` 추가. 상태 파일은 local runtime artifact로 유지. |
| hook 경계 | throttle은 사용자 reminder 출력에만 적용. `commit-work-memory.sh`는 Stop/PreCompact에서 계속 실행해 work-memory 변경분 커밋 백스톱을 유지. |
| 버전 정렬 | README, changelog, `mso-work-memory`, `mso-repository-setup` 버전을 v0.6.3으로 정렬. |

## v0.6.2 (2026-06-30) — Worklog semantic boundary + cloud hand-off

> **worklog를 workflow TTL node 실행 기록으로 재정의하고, Stop hook 자동 생성과 cloud hook side effect 의존을 제거.** `auditlog`는 도구 실행 사실, `worklog`는 workflow `node -> node` 레일 실행, `AD/IN/TS`는 레일 밖 판단과 예외 기록을 담당한다.

### Changed

| 변경 | 내용 |
|------|------|
| worklog 의미 | `worklog`는 세션 종료 요약이나 auditlog 요약이 아니라 workflow TTL node 실행 기록으로 제한. workflow node를 특정할 수 없으면 `AD` 또는 `IN/TS` 후보로 기록. |
| hook 정책 | Stop/PreCompact는 `commit-work-memory.sh`만 수행. Stop hook은 worklog를 자동 생성하지 않음. `work-memory-check`는 SessionStart(compact/resume)에서 기록 판단 넛지만 제공. |
| cloud hand-off | Codex cloud 같은 ephemeral runtime에서 project hook side effect나 로컬 커밋을 다음 에이전트 기억 보장으로 보지 않음. 최종 답변, diff, 커밋 가능한 tracked file을 hand-off 기준으로 명시. |
| repository setup | `mso-repository-setup` hook 생성 메시지와 `init.py` 주석을 `worklog.py`/Stop worklog 중심에서 `commit-work-memory` + 판단 넛지 구조로 정정. |
| 운영 문서 | `architecture.md`, `getting-started.md`의 hook 흐름, 파일 레이아웃, 수동 hook 테스트 예시에서 자동 worklog 표현 제거. |
| work-memory guide | `work-memory-judgment.md`에 workflow TTL node를 특정할 수 있을 때만 `worklog`를 쓰고, 레일 밖 작업은 `AD` 또는 `IN/TS`로 기록한다는 판단 모델 추가. |
| schema 문구 | `schema.yaml`의 WL 설명을 자동 일별 로그가 아니라 workflow TTL node 실행 기록으로 정정. |
| hook script 주석 | `commit-work-memory.sh`, `work-memory-check.sh` 주석을 수동 worklog/track/insight까지 포함하는 work-memory 변경분 기준으로 정정. |
| 버전 정렬 | README, changelog, `mso-work-memory`, `mso-repository-setup` 버전을 v0.6.2로 정렬. |

## v0.6.1 (2026-06-30) — Phase-less Workflow Model

> **phase 중간 계층을 workflow 재귀로 흡수하는 구현 완료.** v0.6.0 oracle graph의 `has_subWorkflow` 재귀 계층을 끝까지 밀어 `wf:Phase`/`wf:Validation`/`wf:dependsOn`/`wf:WorkflowRef`를 정본 생성물에서 제거했다.

### Changed

| 항목 | 내용 |
|------|------|
| phase-less 모델 | `workflow -> phase -> node` 대신 `workflow --hasNode--> node`와 `workflow --has_subWorkflow--> workflow`로 멤버십과 lifecycle을 표현. |
| TBox/SHACL | `Phase`, `WorkflowRef`, `dependsOn`, `hasWorkflowRef`, `Validation` 정본 생성을 제거하고 `Workflow`, `hasNode`, `has_subWorkflow`, `inWorkflow`, `Eval` 중심으로 재생성. |
| YAML import | top-level `workflows[]`를 정본 입력으로 승격. legacy `phases[]`/named phase는 읽기 호환으로 `wf:Workflow`에 투영하고 warning을 낸다. |
| validation 정리 | legacy `type: validation`은 `wf:Eval` + `oracle_type=metric`으로 투영. 신규 scaffold/docs는 `eval`을 사용. |
| observability | process unit을 workflow/sub-workflow 중심으로 정리하고 legacy `wf:Phase`는 읽기 호환으로만 포함. |
| templates/tests | root/module workflow template, generated ABox 예시, workflow-design/graph-observability tests를 phase-less 모델에 맞춰 갱신. |

상세 설계: `planning/mso-v0.6.1-SPEC-phase-less-workflow.md`.

## v0.6.0 (2026-06-30) — Oracle Graph (self-improvement stratification)

> **workflow self-improvement loop 의 자기참조를 edge 종류(base/oracle)로 차단하는 oracle graph 레이어 추가.** skill = sub-workflow 이므로 self-improvement 를 base workflow 에 직접 넣으면 evolve 행위가 자기 자신으로 되돌아오는 순환이 생긴다. design-time SHACL 이 자기참조를 막고, run-time optimizer governance 가 evolve 확정을 control plane 으로 gate 하는 이중 방어.

### Added

| 항목 | 내용 |
|------|------|
| oracle graph 모델 | 레이어를 노드 type 아닌 **edge** 로 구분. `delegatesTo`(base 수단) ↔ `exercises`(평가 실행, 대상 불변)·`evolves`(개선) (oracle 대상), 경계 `measures`. 계층 `workflow --has_subWorkflow--> workflow`(대칭: oracle-workflow = sub-workflow 의 meta). evolves/exercises/has_subWorkflow 모두 workflow→workflow. |
| SHACL invariant | `EvolvesSelfShape`(자기 evolve) + `EvolvesStratificationShape`(C·W 가 `has_subWorkflow*` 연결 시 위반 — C∩W=∅) + `SubWorkflowPartitionShape`(workflow 부모 ≤1 — 형제·oracle disjoint). 실 yaml→TTL emission 데이터로 검출. |
| artifact 노드화 | `wf:Artifact` + `produces`/`consumes`/`check`/`measures` (orphan 탐지·supply-chain view). |
| oracle view | `mso-graph-observability` 가 `oracle-graph.md`(`evolves`/`exercises`/`has_subWorkflow`/`target` edge-필터) 자동 생성. |
| control plane governance | `mso-workflow-optimizer` `governance.evolves`(execution=propose-only / control=confirm-after-human-or-metric-oracle) + halt_on `propose_evolution` — evolve 확정은 control plane oracle 권위(SPEC §5). |

상세 설계: `planning/mso-v0.6.0-SPEC-oracle-graph.md`.

## v0.5.0 (2026-06-29) — Workflow/Artifact/Eval graph observability

> **workflow, artifact stream, eval node/edge를 분리해 관측 가능하게 정리.** repository workflow design을 agentic workflow, artifact supply-chain, eval gate 세 관점으로 보고, 각 관점의 graph shape requirements를 slot으로 다룬다. 대화는 비어 있는 slot을 채우기 위한 slot-filling 과정이며, 최종 정본은 TTL ABox다. `wf:Oracle` 노드 타입을 `wf:Eval`로 전환하고, `oracle`은 eval 수행 주체/권위 필드로 남긴다. legacy YAML의 `type: oracle`은 import 시 `wf:Eval`로 투영하고, TTL migration 검증 후 legacy YAML은 제거한다.

### Changed

| 변경 | 내용 |
|------|------|
| v0.5.0 design lens | agentic workflow / artifact supply-chain / eval gate 3관점을 graph shape slot group으로 보고, 대화를 통해 slot-filling 후 안정적인 workflow topology로 기록하는 원칙 추가 |
| `mso-workflow-design` | TTL ABox에서 workflow, artifact stream, eval의 node/edge shape 생성과 검증 책임을 명시. `wf:Eval`, `wf:targetArtifact`, `wf:orderTarget`, `wf:orderArtifact`, `wf:dirNote` 반영 |
| `mso-scaffold-design` / `mso-repository-setup` | artifact stream TTL 확인 뒤 index/sub_index/data_registry를 스캔·연결하는 책임 경계 정리. setup은 부트스트랩/후속 진입점, scaffold는 index 연결 규칙 소유 |
| `mso-graph-observability` | TTL 가시화와 개선 리포트 생성 책임으로 정리. workflow view, artifact-stream view, eval edge, runtime analysis를 읽기 전용 산출물로 생성 |
| TTL-only migration policy | workflow YAML은 migration input으로만 허용. sibling TTL이 있으면 제거 후보, 없으면 migration blocker로 보고하며 topology 입력은 항상 TTL ABox만 사용 |
| `mso-conversation-analytics` | de-routed 잔존 상태를 재확인. 전환행렬·funnel·reprompt율·많이 사용하는 workflow 후보 등 user/turn 패턴 분석은 UUG `uug-pattern-analytics` 흡수 대상 |
| `mso-intent-analytics` | MSO runtime tier-escalation 신호와 intent-level dispatch analytics의 귀속지로 명시 |
| 전체 버전 | README, install script, SKILL.md version field, manifest version을 v0.5.0으로 정렬 |

## v0.4.0 (2026-06-27) — Artifact stream observability

> **Task-only topology에서 artifact stream topology로 확장.** workflow sub-graph에서 `wf:directory`와 `wf:deliverables`를 Artifact node로 파생해 `artifact --upstream--> task --downstream--> artifact` supply chain을 볼 수 있게 했다. MSO는 Data Pipeline이 아니라 Repository Artifact Supply Chain을 관측한다. `data_type`은 접근 매체(local_file/api/mcp/database 등), `artifact_type`은 Knowledge Store/Event Store/Local Database/Document/Media 같은 소비·운영 의미를 표현한다.

### Changed

| 변경 | 내용 |
|------|------|
| `mso-graph-observability` | workflow별 subgraph에 Artifact node와 input/output edge 추가 |
| `observe_graph.py` | `wf:directory`를 `data_type=local_file` Artifact로 해석. 명시 `artifact_type`이 없으면 locator/detail/role/data_type으로 knowledge_store, event_store, local_database, document, media를 추론 |
| Deliverables | `wf:deliverables`는 detail 기반으로 Artifact Type 추론. `*.ttl`, `*.json`, `*.yaml` 등 구조화 산출물은 machine-native artifact로 분류 가능 |
| View separation | workflow별 `integrated`, `workflow`, `artifact-stream` view 생성. `workflow` view는 공유 Artifact id 기반 task spine으로 `((start)) --next--> task --next--> ((end))`를 표시 |
| Observability output cleanup | 중복 파일을 줄이기 위해 `resource-stream-*`, `data-stream-*` deprecated alias 출력을 제거하고 canonical `artifact-stream-*`만 생성 |
| Artifact stream report | `artifact-stream-report.md` 추가. produced-but-unconsumed artifact를 cross-workflow artifact, missing agent consumer, terminal/review document, terminal media deliverable 후보로 분류 |
| Consumer fit heuristic | Markdown/document Artifact에 Agent/User 소비자가 없으면 생략하거나 JSONL/TTL/SQLite 같은 machine-native Artifact로 구조화하도록 report와 문서에 기준 추가 |
| Directory boundary | 디렉토리는 workflow topology와 Artifact 소비 관계에서 파생되는 구현 경계로 보고, 소비자가 없는 Artifact boundary는 축소/병합 후보로 판단 |
| Workflow semantics | 같은 target Artifact id로 이어지는 stream은 하나의 workflow, 분기되거나 다르게 소비되는 stream은 별도 workflow boundary 후보로 해석 |
| Mermaid shape | task `["label"]`, document `@{ shape: doc }`, machine-native artifact cylinder, media stadium, decision `{{"label"}}`, oracle `[/"label"\]` 적용 |
| Phase containment | workflow별 subgraph에서 `hasNode` edge 대신 Mermaid `subgraph` 블록으로 phase membership 표현 |
| Node id labels | Mermaid label에 `id: <node-id>`를 표시해 사용자가 특정 workflow node를 지목할 수 있도록 개선 |
| Artifact registry location | Mermaid node label은 `DOCUMENT|MEDIA|KNOWLEDGE STORE|EVENT STORE|LOCAL DATABASE`와 `id`만 표시하고, `location=index:<artifact-id>`와 실제 접근자 `locator`는 `Artifact Node Index` 표로 분리 |
| `workflow-subgraph-index.md` | workflow별 Artifact node 개수 컬럼 추가 |
| 전체 버전 | README와 SKILL.md version field를 v0.4.0으로 정렬 |

## v0.4.0 (2026-06-27) — Decision/Oracle gate separation

> **Decision gate와 Oracle gate 분리.** workflow topology는 task/decision/oracle node와 process edge로 관측한다. 순환 자체는 금지하지 않고, 산출물 재귀 소비 loop 안에 별도 Oracle gate가 없을 때만 uncontrolled feedback loop로 판정한다.

### Added

| 변경 | 내용 |
|------|------|
| `oracle.schema.yaml` | `type: oracle`, `oracle_type ∈ {user, agent, metric}`, `criteria`, `target_artifact`, `on_fail`을 갖는 산출물 평가 gate 추가 |
| `wf_to_ttl.py` | `oracle` 노드를 `wf:Oracle`로 투영하고, ordered phase steps를 `wf:next`, branch goto를 `wf:gotoNode` process edge로 투영 |
| `mso-graph-observability` | repository topology에서는 내부 node flow를 숨기고, workflow별 subgraph에서 `next`와 `on:<condition>` edge를 표시 |

### Changed

| 변경 | 내용 |
|------|------|
| feedback loop validation | DAG/비순환 강제가 아니라 Oracle gate 없는 feedback loop를 오류로 판정 |
| `decision.schema.yaml` | `judge`에 `AGENT` 추가. decision은 process branch/진행 판단만 담당하고 산출물 품질평가는 `oracle`로 분리 |
| 전체 버전 | README와 SKILL.md version field를 v0.4.0로 정렬 |

## v0.4.0 (2026-06-27) — TTL-only workflow observability patch

> **YAML 생성 루프 제거 + workflow sub-graph 관측 추가.** workflow SSOT는 TTL ABox만 사용한다. YAML은 신규 작성/역생성 대상이 아니라 legacy migration input으로만 남긴다.

### Changed

| 변경 | 내용 |
|------|------|
| `mso-graph-observability` | repository 전체 `workflow-topology.md`와 workflow별 `workflow-subgraphs/<scope>.md`를 함께 생성. topology 입력은 TTL ABox만 사용 |
| `observe_graph.py` | `workflow-ssot-report.md`와 `--strict-ssot`로 legacy YAML 잔존을 drift로 감지. sibling `.abox.ttl`이 있으면 제거 후보, 없으면 migration blocker로 분리 |
| `wf_to_ttl.py` | YAML authoring compiler가 아니라 legacy migration backend로 문서화. workflow/module/project scope 기반 phase/node URI로 multi-workflow 충돌 방지 |
| `ttl_to_wf.py` | TTL→YAML 역생성 경로 제거. YAML을 되살리지 않도록 SSOT 경계 고정 |
| `mso-workflow-design` | YAML edit layer/양방향 무손실 표현 제거. 신규 workflow는 TTL ABox로 작성하고, legacy YAML은 `migrate_workflows_to_ttl.py`로만 흡수 |
| `mso-work-memory` | JSONL SSOT는 유지하고 `wm_to_ttl.py` projection + `work-memory-shapes.ttl` SHACL gate 추가. `references`는 `ExternalReference` 허용, lifecycle relation은 target class 검증 |

## v0.4.0 (2026-06-27) — Graph Observability + Codex hook adapter 정식화

> **MSO graph observability 내장 + v0.4.0 정식 버전 bump.** workflow TTL/ABox는 Mermaid view로, work-memory/auditlog/worklog/intent turn은 runtime analysis로 관측하는 `mso-graph-observability`를 추가했다. 동시에 Codex hook adapter의 Stop 잡음/중복 실행을 제거하고, §11 NLU 경계 재편을 정식 버전에 포함했다.

### Added

| 변경 | 내용 |
|------|------|
| `mso-graph-observability` | workflow topology/class/property Mermaid view + runtime JSONL analysis(`runtime-analysis.md`) 생성 |
| `observe_graph.py` | workflow TTL/TBox를 읽어 `agent-context/observability/graph/` 산출물 생성. work-memory/auditlog/worklog/intent JSONL에서 실패 hotspot, workflow/intent 사용 빈도, 반복 ID, parse error를 요약 |
| `requirements.txt` | graph observability와 기존 TTL tooling에 필요한 `rdflib>=7.0` 명시 |

### Changed

| 변경 | 내용 |
|------|------|
| 전체 버전 | README, install script, SKILL.md version field, manifest version을 v0.4.0으로 정렬 |
| `mso-orchestration` | graph 관측·분석 의도를 `mso-graph-observability`로 라우팅 |

## v0.4.0 Included — Codex hook adapter 안정화 (2026-06-26)

> **Codex Stop hook 잡음/중복 실행 제거.** `work-memory-check.sh` 의 Stop `hookSpecificOutput.additionalContext` 경로는 Codex에서 출력 잡음과 중복 hook 실행을 만들 수 있어 폐기했다. 기록 판단 넛지는 provider 간 컨텍스트 도달이 확인된 `SessionStart(compact|resume)` 에만 둔다. `Stop`은 worklog 파일 기록만 수행한다.

### Changed

| 변경 | 내용 |
|------|------|
| `hooks/work-memory-check.sh` | Stop/PreCompact/SessionEnd 에서 조용히 종료. SessionStart 또는 수동 실행에서만 plain stdout 출력. Codex root fallback(`CODEX_PROJECT_DIR`/`PROJECT_DIR`) 반영 |
| `mso-repository-setup/scripts/init.py` | Codex `config.toml` 생성 시 Stop에는 worklog만 등록하고, work-memory-check는 SessionStart(compact/resume)에만 등록. `.codex/hooks.json`은 중복 실행 방지를 위한 빈 compatibility 파일로 갱신 |
| `settings-hook-snippet.json` / docs | Stop additionalContext 설명 제거. 수동 스니펫도 Stop check hook을 제거해 자동 생성 경로와 일치 |

## v0.4.0 Included — §11 NLU 경계 재편 (2026-06-17)

> **utterance→intent = UUG / intent→action = MSO.** NLU 앞단(자연어→intent 분류)을 UUG(`01_user-utterance-grounding`)로 흡수하고, MSO 는 intent→action(뒷단 slot/dispatch)만 보유. 스킬 8→7.

### Changed
| 변경 | 내용 |
|------|------|
| `mso-intent-registry` → `mso-intent-analytics` | 개명. registry SoT 유지 + 뒷단 dispatch(`src/pipeline.py`) 흡수. role `data`→`data+runtime`. (analytics 본체·tier-escalation 흡수는 미구현 — §11.1) |
| `mso-utterance-grounding` | **해체.** 앞단(normalize/router/serve)은 UUG 흡수로 제거. 뒷단(slot_filler/resolver/validator/turn_writer/pipeline)은 `mso-intent-analytics/src/` 로 이전. `pipeline.ground(utterance, intent_id)` — intent_id 는 UUG 가 공급(디커플). |
| `mso-conversation-analytics` | **de-route.** orchestration 라우팅에서 제외(잔존). 분석 메서드는 UUG(`uug-pattern-analytics`) 흡수 대기 — 흡수 완료 후 제거. depends_on → `mso-intent-analytics`. |
| `mso-orchestration` | 운영 명령 라우팅 = UUG `ug ground`→intent_id→`mso-intent-analytics` dispatch. utterance-grounding 라우팅 제거, conversation-analytics de-route. |
| UUG `uug-grounding` | namespace-agnostic 멀티-레지스트리 lookup + `projects.yaml intent_registry` + 도메인 intent commit 정책(MSO decisiveness 동등, fixture 84%≥80%). |

> **비고**: v0.4.0에서 정식 버전 bump와 함께 포함.
>
> ⚠ **capability 회귀 (미해소)**: 구 `mso-utterance-grounding/slots/inference/serve.py` 는 **실제 Lv30 LLM(Claude Haiku) fallback + Lv20 모델 경로**를 가졌고, Lv10 keyword-miss(~20%)를 프로덕션에서 복구했다. 앞단 제거로 이 serve.py 가 삭제됐고 **UUG 의 Lv30 은 미빌드(후속)** → keyword-miss 발화의 LLM 복구 경로가 현재 **없음**. 비회귀 측정(UUG 84% ≥ MSO 80%)은 **양쪽 `GROUNDING_SKIP_LLM=1` Lv10-only** 수치라 이 Lv30 격차를 반영하지 않는다. serve.py 로직은 git history 에 보존 — UUG Lv30 으로 포팅 필요(미결).

## v0.3.6 (2026-06-19) — work-memory Decision Governance + workflow TTL-first

> **status: `repository-test/` 검증 완료 후 `repository/` 승격 완료.** 위 §11 Unreleased(NLU 경계 재편)와 **독립 트랙** — §11 은 v0.4.0 행, 본 건은 work-memory 한정 additive + workflow TTL-first 기준이라 v0.3.6 으로 선행.

> **work-memory 에 의사결정 거버넌스 레이어 추가 — alternatives-record(AR) + UD boundary 거버넌스.** Decision-Centric Governance Loop(GPT 논의 통합). 척추 원리 = **Deliberation is a View**: 코어는 이벤트(IN/AR/AD/UD)와 관계만 저장하고, 의사결정 케이스·drift 사건은 그래프 쿼리로 재구성하는 view 로 둔다. v0.3.4 schema-driven 덕에 **엔진 코드 무변경**(순수 additive). 동시에 workflow는 TTL ABox를 SSOT로 두고 legacy YAML은 마이그레이션/edit layer로 격하한다. 기원: NLU `00.raw-data` 운영 학습(PR-0003/PR-0004/AR-0001).

### Added

| 변경 | 내용 |
|------|------|
| `references/schema.yaml` — `alternatives-record`(AR) 타입 | 결정 전 단계에서 옵션 집합+득실 기록(`provided_by`/`options`/`recommended`). `AR ──followed-by──> UD`. 결정은 안 함 — agent/user 제안을 동일 형식에 담음 |
| `references/schema.yaml` — UD `boundary`/`criterion` metadata | UD 가 지배하는 정책/기준 식별자(boundary) + 기준 한 줄(criterion). 같은 boundary 의 UD 체인 `supersedes`/`refines` 링크 = **drift event(derived)** |
| `references/schema.yaml` — oracle ∈ {human, metric} 주석 | 결정 권위는 사람만이 아니라 metric/KPI 게이트도 포함(지표 기반 eval 대조 시) |
| `SKILL.md` — 거버넌스 컨벤션 섹션 | AD/AR 구분 규칙, DriftEvent=derived, DecisionCase=view→episode(EP), policy→stale 캐스케이드=프로젝트 영역 |
| `mso-workflow-design` — workflow TTL-first | `*.abox.ttl` 을 workflow SSOT로 두고 `migrate_workflows_to_ttl.py` 로 legacy YAML을 TTL 정본으로 변환 |
| `mso-workflow-optimizer` | workflow TTL ABox를 LangGraph generated artifact로 컴파일. provider routing은 TTL 밖 policy로 분리. Vertex별 work-memory ContextPack과 `memory_writeback_queue` 계약 추가. Claude Code/Codex=control plane, LangGraph=execution plane 경계와 `control_plane_events` 추가 |

### 결정 (planning `mso-v0.3.6-PLAN.md`)

- **A1**: AD 유지 + AR 병존 (AD=agent 권한 내 결정·실행 / AR=oracle 에 옵션 제시). AD 은퇴는 자율 에이전트 표현 불가 → MSO 본질과 충돌이라 기각.
- **B2**: policy→stale 캐스케이드(drift_scan/relabel_queue)는 산출물 모델 의존 → 코어는 신호(boundary+supersedes)까지만, *구현*은 레퍼런스 패턴.
- DecisionCase 는 신규 타입 추가 없이 기존 `episode`(EP)로 흡수(live=view, closed=EP).

### 비고

schema version 1.0.0 → 1.1.0 (additive). 기존 AD 마이그레이션 없음(이력 보존). GPT governance 노드(DriftEvent/PolicyUpdateCase 등)의 1급 노드화는 미채택 — v0.4.0 사안(PLAN §8).

## v0.3.4 (2026-06-13)

> **work-memory 엔진 타입 어휘를 schema-driven 화 — 같은 엔진을 다른 스코프로 재사용 가능.** `wm_node.py` 가 타입 prefix/dir(과 relation 어휘)을 하드코딩 대신 `WORKMEM_DIR/schema.yaml` 의 `types:`/`relation_types:` 에서 읽는다. **하위호환**: `types:` 섹션이 없으면 기존 work-memory 7타입 기본값으로 fallback(기존 프로젝트 무영향). 이로써 동일 엔진(jsonl+zvec+graph)을 user-memory(UC/UP/UF) 같은 다른 스코프로 재사용 — `user-utterance-grounding` user-memory 레이어의 토대. 스킬 수 8개 유지.

### Changed

| 변경 | 내용 |
|------|------|
| `scripts/wm_node.py` | `TYPE_PREFIX`/`TYPE_DIR`/`ALLOWED_RELATIONS` 하드코딩 → `_load_vocab()` 으로 `schema.yaml` 로딩(없으면 기본값 fallback). `REQUIRED_FIELDS` 는 스코프 불변이라 하드코딩 유지 |
| `references/schema.yaml` | 머신리더블 `types:` 섹션 추가(SSOT — wm_node 가 prefix/dir 을 여기서 읽음). 기존 `id_patterns:` 는 사람용 미러로 잔존 |

### 검증

격리 테스트: 신 template(types: 포함) + 옛 schema(types: 없음 → fallback) 양쪽 기존 7타입 동작 동일; user 티어(UC/UP/UF) 스키마로 new/validate/graph full cycle 통과. 기존 work-memory 동작 무변경.

## v0.3.3 (2026-06-13)

> **IN/TS 비대칭 누락 보완 + 넛지 전달 메커니즘 수정.** UD는 사용자 발화라는 외부 트리거로 잘 기록되지만 issue-note(IN)/trouble-shooting(TS)는 에이전트 내부 작업에서만 촉발돼 누락되기 쉬웠다. (a) 판단 기준(상시 로드 레버)에 "IN/TS 회고 기록 정상" + 트리거 앵커(테스트 green·fix 검증·`fix:`/`revert:` 커밋·접근 전환)를 명시하고, (b) fix 커밋 탐지(1b)·세션 회고(4) 넛지를 더했다. **핵심: 기존 넛지는 Stop/PreCompact 의 plain stdout 으로 떠서 모델에 도달하지 않았다(공식 문서상 plain stdout 주입은 SessionStart·UserPromptSubmit 한정).** 전달을 이벤트별로 교정 — Stop 은 `hookSpecificOutput.additionalContext` JSON, 넓은 회고는 SessionStart(compact/resume)의 plain stdout. ⚠️ additionalContext-on-Stop 의 실제 주입 여부는 **문서 근거이며 실측 1회 확인 필요**(안 닿으면 UserPromptSubmit 으로 대체). 스킬 수 8개 유지.

### Changed

| 변경 | 내용 |
|------|------|
| `assets/work-memory-judgment.md` | IN 기준 "문제 발견 즉시(해결 전)" → "발견했거나 해결한 직후 — 같은 턴에 고쳤다면 IN+TS 회고 공동 기록". 트리거 이벤트(red→green·fix 검증·`fix:`/`revert:` 커밋·접근 전환) 명시. "이미 고쳤으니 늦었다"는 누락 사유 아님 + TS 단독 기록 금지 명문화 |
| `SKILL.md` 원리 6 / 넛지 섹션 | IN/TS 회고 기록 정상·트리거 앵커·TS 단독 금지를 always-on 책임에 반영. 넛지 섹션에 전달 의미론(이벤트별 주입 방식) + (1b)·(4) 넛지 문서화. 훅=백스톱, always-on 텍스트=주 레버 명시 |
| `hooks/work-memory-check.sh` | **넛지 전달 메커니즘 교정** — Stop 은 `hookSpecificOutput.additionalContext` JSON(비차단, 다음 턴 주입; `stop_hook_active` 루프 가드), SessionStart 는 plain stdout. stdin 파싱을 python3 로(BSD/GNU sed `\|` 차이 비의존). **(1b) IN/TS 넛지** — fix/revert 커밋(WM 최신 기록 이후) 있는데 IN/TS 대기 없으면 IN+TS 권유, track 넛지(WORTHY_PATHS)와 독립. **(4) 세션 회고 넛지** — 미커밋 소스 변경(WM 밖) 남아 IN/TS 대기 없으면 점검 권유, SessionStart 전용. 비차단(exit 0) |
| `mso-repository-setup` init.py / settings-hook-snippet.json | work-memory-check 등록을 **출력이 모델에 도달하는 이벤트로 한정** — Stop + SessionStart(compact·resume). PreCompact·SessionEnd 등록 제거(plain stdout 미도달). worklog 는 Stop·PreCompact 유지 |

## v0.3.2 (2026-06-10)

> **기록 판단 넛지 레이어 추가 — 무엇을 했는지(자동 로깅)와 무엇을 기록할지(판단)를 분리.** `auditlog`/`worklog` 자동 로깅 위에, track/insight entry 를 *언제* 남길지 상기시키는 비차단 hook(`work-memory-check.sh`)을 더했다. `mso-repository-setup --hook` 은 hook 을 프로젝트 `.claude/scripts/` 로 copy-form 등록해 절대경로 의존 없이 CI·타 머신 이식성을 확보한다. 스킬 수는 8개 유지.

### Added

| 추가 | 내용 |
|------|------|
| `mso-work-memory` 넛지 hook | `hooks/work-memory-check.sh` — Stop/PreCompact 에서 비차단 넛지. (1) track 넛지: 결정 가치 있는 변경(`WM_WORTHY_PATHS`)이 최신 기록보다 앞서면 UD/AD/IN/TS 권유. (2) insight 넛지: 종결된 TS 이후 EP 회고가 없으면 episode 회고 권유 |
| `assets/work-memory-judgment.md` | 어떤 상황에 어떤 entry 를 남기는지 판단 *기준* 텍스트. 프로젝트 rules(CLAUDE.md/AGENTS.md)에 드롭인해 상시 로드 |

### Changed

| 변경 | 내용 |
|------|------|
| `mso-repository-setup --hook` | copy-form 으로 전환 — hook 스크립트를 `.claude/scripts/` 로 복사하고 settings.json 은 `$CLAUDE_PROJECT_DIR` 상대로만 참조(절대·스킬 경로를 커밋 파일에 박지 않음 → CI·타 머신 이식성). `--worthy-paths` 로 `WM_WORTHY_PATHS` 주입 지원 |
| `init.py` / SKILL.md / `settings-hook-snippet.json` | 3-hook(auditlog·worklog·work-memory-check) 체제 + copy-form 반영. 문서-구현 불일치 해소 |

## v0.3.1 (2026-06-04)

> **Utterance Grounding Layer 추가 — 자연어 운영 명령 레이어.** v0.3.0의 5개 스킬(Design/Ops/Infra) 위에, 오퍼레이터 자연어 발화를 실행 가능한 `GroundedCommand`로 변환하는 Runtime/NLU 레이어 3개 스킬을 더해 8개 스킬 체제로 확장했다. `mso-orchestration`은 자연어 운영 명령을 첫 라우팅 분기로 흡수한다.

### Added

| 추가 | 내용 |
|------|------|
| `mso-utterance-grounding` | 자연어 발화 → `GroundedCommand` 변환 Smart Tool. 4-slot pipeline(input_norm→rules→inference→script). Lv10 keyword 라우터 + Lv30 LLM fallback, analytics 누적 후 Lv20 경량 모델로 escalation-down |
| `mso-intent-analytics` | MSO 도메인 NLU 어휘 단일 정본. LinkML schema(`nlu_intent.yaml`) · TTL instances · SKOS taxonomy · intent matrix 소유. `lookup.py` lookup API(list_intents/lookup_intent/lookup_target) 제공 |
| `mso-conversation-analytics` | `turns.jsonl`을 DuckDB in-memory로 분석. 전환 행렬·퍼널·reprompt율·미해결 발화 측정 + Closed-loop 환류 보고서 + Tier Escalation 신호 생성 (`duckdb` 선택 의존성) |

### Changed

| 변경 | 내용 |
|------|------|
| 스킬 수 5 → 8 | Runtime/NLU 레이어 3개 스킬 추가 (Design/Ops/Infra 5개는 유지) |
| `mso-orchestration` 라우팅 | 자연어 운영 명령을 첫 분기(0번)로 흡수 → `mso-utterance-grounding` 디스패치 |
| `workflow_to_markdown.py` | 하드코딩된 discovery/development/testing phase 순서를 `_collect_phases_aggr`로 일반화. mermaid cross-phase goto 해석 · decision 끝 자동 edge 생략 · 중복 edge 제거 |

## v0.3.0 (2026-05-26)

> **스킬팩 전면 재설계 — Working System First.** v0.2.x의 복잡한 13개 스킬을 5개로 재편했다. `mso-repository-setup`, `mso-scaffold-design`, `mso-workflow-design`, `mso-work-memory`, `mso-orchestration`이 실제로 동작하는 단일 스킬팩을 구성한다. Python 스크립트 기반 CLI(`init.py`, `sf_node.py`, `wf_node.py`, `wm_node.py`)와 hook 자동 등록(`auditlog.py`, `worklog.py`)으로 provider-free 운영이 가능해졌다.

### Added

| 추가 | 내용 |
|------|------|
| `mso-repository-setup` | `agent-context/` 트리 부트스트랩 CLI(`init.py`). `--hook` 옵션으로 `.claude/settings.json` 자동 등록 |
| `mso-scaffold-design` | `index.yaml` SSOT. `sf_node.py` — show/scaffold/validate/inventory/tree 명령. sub_index 계층 참조 지원 |
| `mso-workflow-design` | workflow YAML SSOT. `wf_node.py` — show/scaffold/validate/harness-manifest. `workflow_to_markdown.py`, `workflow_to_mermaid.py` 변환 스크립트 |
| `mso-work-memory` | JSONL entry CLI(`wm_node.py`). 9종 타입, zvec 시맨틱 검색, relations 그래프 traversal |
| `hooks/auditlog.py` | PostToolUse hook — Bash·Edit·Write 호출을 `auditlog/AU-YYYY-MM-DD.jsonl`에 일별 append |
| `hooks/worklog.py` | Stop hook — 세션 종료를 `worklog/WL-YYYY-MM-DD.jsonl`에 일별 append |
| `install.sh` | 5개 스킬을 `~/.{claude,codex,gemini}/skills/`에 symlink 등록 |

### Changed

| 변경 | 내용 |
|------|------|
| 스킬 수 13 → 5 | v0.2.x 스킬 전체 폐기. 5개 스킬로 완전 재편 |
| `.skill-modules/` 구조 폐기 | 모든 스킬이 직접 `skills/` 하위에 위치. on-demand 로딩 없음 |
| `mso-orchestration` 역할 축소 | 실행자 → name-only 라우터. 실제 동작은 각 sub-skill |
| `agent-context/` 표준 구조 도입 | `index/`, `workflow/`, `work-memory/` 3개 축으로 정리 |
| Python 의존성 | `PyYAML>=6.0`, `jsonschema>=4.24.0` (stdlib 외 최소화) |

### Fixed

| 수정 | 내용 |
|------|------|
| `sf_node.py inventory` EXTRA 오탐 | `agent-context/` 디렉토리가 항상 unregistered로 감지되던 문제 수정 |
| `wm_node.py` DeprecationWarning | `datetime.utcnow()` → `datetime.now(timezone.utc)` 교체 |

---

## v0.2.3 (2026-05-13)

> **mso-task-execution → mso-harness-setup 흡수 + 리포지토리 구조 정리.** 실행 조율(execution_graph 소비, Fallback Policy, node snapshot)을 `mso-harness-setup`에 통합하여 스킬 수를 11 → 10개로 줄였다. 더불어 폐기된 훅, 중복 스크립트, 고아 마이그레이션 파일 등 15건을 정리했다.

### Changed

| 변경 | 내용 |
|------|------|
| **mso-task-execution 흡수** | 실행 조율·Fallback Policy Registry·wrapper module 명세를 `mso-harness-setup` Phase 6–7로 통합. `mso-task-execution` 스킬 삭제 |
| **mso-harness-setup 역할 확장** | 기존 Harness Design(Phase 1–5)에 Execution Orchestration(Phase 6–7) 추가. `build_plan.py`, `execution_plan.schema.json`, execution 관련 모듈 5개 이전 |
| **docs 전면 반영** | usage_matrix, getting-started, pipelines, README, architecture에서 `mso-task-execution` 참조를 `mso-harness-setup`으로 교체 |

### Removed

| 항목 | 이유 |
|------|------|
| `mso-task-execution` 스킬 | `mso-harness-setup`에 흡수 |
| `skills/mso-agent-audit-log/hooks/` (Python/sh 스크립트) | `skills/`에 정본 존재. `skills/`는 참조 문서 레이어 |
| `skills/mso-agent-audit-log/hooks/stop_hook.sh` | Stop hook 폐기 (v0.2.2에서 3-hook 체계로 대체) |
| `skills/mso-agent-audit-log/schema/migrate_*.sql` (3개) | 마이그레이션 완료. 스냅샷은 `history/`에서 관리 |
| `docs/diagrams/` | 빈 디렉토리 |
| `docs/knowledge-object-mapping.md` | v0.1.1 시대 산출물 |
| `skills/mso-workflow-optimizer/.env.local` | `.env.example` 중복 |

---

## v0.2.2 (2026-05-12 ~ 2026-05-13)

> **Runtime Harness Toolkit planning 추가 + audit-log 인프라 재설계.** provider runtime 위에 올라가는 semantic runtime governance layer를 `mso-harness-setup` 스킬로 정의했다. 동시에 `mso-agent-audit-log`를 감사 인프라의 단일 소유자로 재정의하고, 세션 훅을 스크립트 기반으로 전환하여 토큰 소비를 0으로 줄였다.

### Added — mso-harness-setup

| 추가 | 내용 |
|------|------|
| **신규 스킬** | `repository/skills/mso-harness-setup/` 추가 |
| **Workflow Repository Setup 스킬** | `repository/skills/mso-workflow-repository-setup/` 추가. workflow-design + scaffolding-design을 repository setup 계약으로 승격 |
| **Canonical Event Schema** | provider/native/capability/execution/semantic/governance/audit block을 분리한 `canonical_event.schema.json` 추가 |
| **YAML Runtime Spec** | adapter, policy, evaluator, escalation, checkpointing, audit 설정을 담는 `runtime_harness_config.schema.json` 및 예시 YAML 추가 |
| **Provider Adapter 명세** | Claude Code, Codex, OpenClaw, Hermes, LangGraph, OpenAI Agents SDK, Google ADK, MCP-based systems의 native event를 canonical lifecycle로 매핑하는 adapter contract 초안 |
| **Policy/Evaluator 명세** | capability/risk/lifecycle 기반 policy engine, semantic entropy/topology stability/loop risk evaluator 설계 |

### Changed — mso-orchestration 라우팅 확장

| 변경 | 내용 |
|------|------|
| **[F] Runtime Harness 설계 파이프라인 추가** | 트리거: "harness-setup", "runtime harness", "canonical event", "provider adapter", "event ontology", "semantic runtime" |
| **[F-0] Workflow Repository Setup 파이프라인 추가** | `workflow_repository.yaml`, `scaffolding_contract.md`, `memory_layer.md`, `harness_setup_input.yaml` 산출 |
| **mso-execution-design alias 제거** | deprecated symlink를 제거하고 `mso-task-execution` 본체만 유지 |
| **pack_config version 갱신** | `v0.2.2`, required skill에 `mso-harness-setup`, `mso-workflow-repository-setup` 추가 |

### 하위 호환 — Harness

- 기존 [A]~[E] 파이프라인 동작 변경 없음.
- `mso-harness-setup`은 planning/spec 스킬이며 runtime 실행 경로에 자동 삽입되지 않는다.
- provider-native payload는 canonical event 내부에서 별도 block으로 격리하는 방향만 정의했다.
- `mso-execution-design` 이름은 더 이상 required skill이 아니다. 실행 본체는 `mso-task-execution`이다.

---

### Added — mso-agent-audit-log 세션 훅 재설계 (2026-05-13)

| 추가 | 내용 |
|------|------|
| **`setup.py`** | DB 생성 + worklog 디렉터리 생성 + 세션 훅 주입을 한 번에 처리. `--target claude\|codex\|all`, `--dry-run` 지원 |
| **`session_start_hook.py`** | 최근 worklog 3개의 마지막 `##` 블록을 요약해 SessionStart 시 컨텍스트로 주입. Claude Code / Codex 런타임 자동 감지 |
| **`pre_compact_hook.py`** | transcript JSONL 파싱 → Write/Edit 파일 목록 + 마지막 assistant 메시지를 worklog에 직접 기록. Claude 호출 없음 |
| **`session_end_hook.py`** | `pre_compact_hook.py`와 동일 로직, `SessionEnd` 레이블로 기록 |
| **Codex 지원** | `.codex/hooks.json`에 `SessionStart`만 등록. `session_start_hook.py`가 stdin의 `model` 필드로 런타임 감지 → `{"systemMessage": "..."}` 출력 |
| **`inject_hooks.py` 리팩터** | `inject_claude` / `inject_codex` / `inject(unified)` 세 함수로 분리. `--target` 플래그로 대상 선택 |

### Changed — mso-agent-audit-log 역할 재정의

| 변경 | 내용 |
|------|------|
| **단일 소유자(SoT)** | DB 생성, 세션 훅 설정, 실행 로그 기록 세 책임을 통합. 다른 스킬은 읽기 전용 |
| **훅 이벤트 변경** | `Stop` hook 폐기 → `SessionStart · PreCompact · SessionEnd` 3-hook 체계로 전환 |
| **토큰 소비 0** | 기존: `additionalContext`를 통해 Claude가 worklog 작성(토큰 소비). 변경: 스크립트가 transcript를 직접 파싱해 worklog 기록 |
| **`mso-workflow-repository-setup` 연동** | Phase 4 거버넌스 훅 목록을 `SessionStart · PreCompact · SessionEnd`로 갱신. `setup.py` 호출로 일괄 초기화 |

### Deprecated

| 항목 | 내용 |
|------|------|
| **`Stop` hook** | `SessionEnd`로 대체. `Stop`은 더 이상 등록하지 않는다 |
| **`additionalContext` 방식 worklog 기록** | 스크립트 직접 파싱 방식으로 전환. Claude 호출 불필요 |

### 하위 호환 — 세션 훅

- 기존에 `Stop` hook이 등록된 프로젝트는 수동 제거 후 `setup.py --project-root <path> --target claude`로 재설정한다.
- `session_start_hook.py`는 `WORKLOG_DIR` 미설정 또는 worklog 파일 없으면 `exit(0)`으로 조용히 종료한다.
- Codex는 `PreCompact`/`SessionEnd`를 지원하지 않으므로 `SessionStart`만 등록한다.

---

## v0.2.1 (2026-05-08)

> **ai-collaborator 완전 흡수.** 별도 스킬로 운영되던 ai-collaborator(Codex·Claude·Gemini 멀티 프로바이더 CLI)를 `mso-agent-collaboration`으로 통합. 외부 의존성 제거, 라우팅 테이블에 [E] 파이프라인 추가.

### Changed — mso-agent-collaboration 기능 확장

| 변경 | 내용 |
|------|------|
| **ai_collaborator 패키지 이전** | `executor.py`·`swarm.py`·`bus.py`·`cli.py`·`providers.py`·`schemas.py`·`utils.py` 전체를 `scripts/ai_collaborator/`로 이전 |
| **collaborate.py 통합** | 멀티 프로바이더 CLI 진입점을 `scripts/collaborate.py`로 통합 |
| **보조 스크립트 이전** | `discover_models.py`·`normalize_results.py`·`embed_prd_to_tasks.py` → `scripts/` |
| **config/providers.yaml 이전** | Codex·Claude·Gemini 프로바이더 기본 설정을 `config/providers.yaml`로 이전 |
| **dispatch.py swarm 실행 구현** | `execute_dispatch`의 `swarm` 모드에서 티켓 `swarm_db`+`swarm_agents` 필드가 있을 때 `ai_collaborator.swarm.start_swarm_session` 직접 호출 |
| **SKILL.md 멀티 프로바이더 섹션 추가** | `collaborate.py` 빠른 시작, swarm 티켓 필드, 보조 유틸리티 명세 |

### Changed — mso-orchestration 라우팅 확장

| 변경 | 내용 |
|------|------|
| **[E] 멀티 프로바이더 실행 파이프라인 추가** | 트리거: "second opinion", "멀티 프로바이더", "여러 모델 비교", "collaborate" 등 |
| **description 트리거 키워드 추가** | "멀티 프로바이더", "second opinion", "provider 비교", "ai-collaborator" 등 |

### Deprecated

| 항목 | 내용 |
|------|------|
| **ai-collaborator 스킬 (v0.0.2)** | SKILL.md에 deprecated 표시. 동일 기능을 `mso-agent-collaboration`에서 사용 |

### 하위 호환

- `dispatch.py` `run`/`batch` 모드 동작 변경 없음. swarm 모드만 확장 실행 추가.
- `config/providers.yaml` 미수정 시 기본 프로바이더(codex/claude/gemini) 그대로 동작.

---

## v0.2.0 (2026-04-28)

> 스킬 13개 → 10개 통합 재편. 얇게 많이 → 굵게 적게. 프로세스 규약과 티켓 관리를 실제 소유자 스킬로 흡수하고, 전체 cross-reference 정합을 완료했다.

### Changed — 스킬 구조 재편

| 변경 | 내용 |
|------|------|
| **mso-vertex-design + mso-mental-model-design → `mso-mental-model`** | Directive Registry + Local Chart + mental_model_bundle 생성 + GT Angle Policy를 단일 진입점으로 통합 |
| **mso-process-template 배포** | Fallback Policy Registry → `mso-task-execution` 인라인. Hand-off 템플릿 6종(PRD/SPEC/ADR/HITL/Retrospective/Design Handoff) → `mso-agent-collaboration/templates/` |
| **mso-task-context-management → `mso-agent-collaboration` 흡수** | 티켓 lifecycle 스크립트 5개 + 모듈 3개(node-bootstrap/ticket-lifecycle/validation-archive) 통합. 티켓 생성·상태 전이·dispatch 단일 진입점 |

### Fixed — Cross-reference 정합

- `CLAUDE.md` MSO 정책 참조 경로 갱신 (`mso-process-template` → `mso-task-execution`/`mso-agent-collaboration`)
- `mso-skill-governance` registry-scan 필수 스킬 목록 10개 반영, `governance_baseline.json` v0.0.5 갱신
- `mso-mental-model/core.md` 제목·경로 참조 정합
- `mso-task-execution` 입력 출처 `mso-vertex-design` → `mso-mental-model` 갱신

---

## v0.1.3 (2026-04-01)

### 핵심 변경: 스킬 구조 전면 개편 + Agent Lightning 통합 (spec)

v0.1.x 시리즈 최대 규모의 구조 변경. 스킬 명칭 개편, 실행 책임 레이어 재설계, Agent Lightning 기능(OTel/Guardrails/NHI/APO) spec 수준 통합.

#### Part A: 스킬 명칭 개편

| 변경 | 내용 |
|------|------|
| **mso-mental-model-design → mso-vertex-design** | 디렉티브(Vertex) 설계 역할을 더 정확히 반영하는 명칭으로 변경. deprecated symlink(`mso-mental-model-design` → `mso-vertex-design`) v0.1.4에서 제거 예정 |
| **mso-execution-design → mso-task-execution** | 오케스트레이션 실행 역할 명칭 명확화. deprecated symlink(`mso-execution-design` → `mso-task-execution`) v0.1.4에서 제거 예정 |
| **global_links symlink 신규** | `00_agents_global_links/skills/mso-vertex-design`, `00_agents_global_links/skills/mso-task-execution` 추가 (repository 외부). `~/.claude/skills/`가 이 경로를 경유하여 글로벌 접근 |

#### Part B: 실행 책임 레이어 재설계

| 변경 | 내용 |
|------|------|
| **2레이어 분리** | mso-task-execution을 **Orchestration Core**(스킬 본체)와 **Runtime Wrapper Modules**(`_shared/` 하위)로 분리. 역할 과부하 해소 |
| **폴백 정책 SoT 이전** | 에러 유형·severity·max_retry 정책 정의가 mso-task-execution → **mso-process-template 소유**로 이전. task-execution은 참조·트리거만 담당 |
| **Runtime Role Registry 신설** | mso-process-template에 에이전트 역할 매핑 테이블 추가 (Provisioning/Execution/Handoff/Branching/Critic·Judge/Sentinel) |
| **Fallback Policy Registry 신설** | mso-process-template에 에러 유형별 severity·action·max_retry 테이블 추가 |
| **execution_graph.json 신설** | mso-workflow-topology-design Phase A6 산출물. `graph_id`, `schema_version("1.0")`, `nodes[]` 필수. CC-01 계약에 추가 |

#### Part C: Agent Lightning 통합 [spec-only]

| 변경 | 내용 |
|------|------|
| **wrapper.otel** | LLM 호출 전후 OTel Span 생성·종료. 로컬 OTLP stdout 출력 (opt-in: Phoenix). `trace_id` Core에 반환 후 node_snapshots optional 저장 |
| **wrapper.guardrails** | pre-snapshot JSON Schema 검증 + PII 스캔. 실패 시 auto-reprompt. v0.1.4+에서 외부 SDK 교체 검토 |
| **NHI Attestation** | mso-skill-governance Phase 5 추가. `nhi_policy.json` 정의, 위반 시 mso-task-execution으로 에스컬레이션 신호 전송. fail-open 정책 |
| **APO 피드** | mso-workflow-optimizer Phase 6 추가. Macro-loop(Run 단위) vs Micro-loop(프롬프트 단위) 경계 정의 |
| **trace_id 컬럼** | node_snapshots 테이블에 `trace_id TEXT` optional 컬럼 추가. DB schema v1.5.0 → **v1.6.0** |

### 수정 파일

**수정**

| 파일 | 변경 |
|------|------|
| `skills/mso-vertex-design/SKILL.md` | 명칭 변경 반영. 자기 참조 및 Pack 내 관계 업데이트 |
| `skills/mso-task-execution/SKILL.md` | 전면 재작성. 2레이어 구조(Orchestration Core + Wrapper Modules), 폴백 정책 참조형 에러 라우팅, 4단계 실행 프로세스 |
| `skills/mso-workflow-topology-design/SKILL.md` | Phase A6 추가 (execution_graph.json 산출). Pack 관계 명칭 업데이트. scoring_weights 자동 정규화 통일 |
| `skills/mso-agent-audit-log/SKILL.md` | schema_version 1.5.0 → 1.6.0. node_snapshots에 trace_id 컬럼 추가. Pack 관계 명칭 업데이트 |
| `skills/mso-skill-governance/SKILL.md` | Phase 5 NHI Attestation [spec-only] 추가. nhi_policy.json 구조 정의 |
| `skills/mso-workflow-optimizer/SKILL.md` | Phase 6 APO 피드 [spec-only] 추가. Macro-loop / Micro-loop 경계 정의 |
| `skills/mso-process-template/SKILL.md` | Runtime Role Registry + Fallback Policy Registry 추가. Pack 내 관계 신설 |
| `skills/mso-observability/SKILL.md` | Pack 내 관계 명칭 업데이트 (mso-vertex-design) |
| `README.md` | v0.1.3 반영. 스킬 아키텍처 테이블·다이어그램 업데이트 |
| `docs/changelog.md` | v0.1.3 변경 이력 추가 |

**신규**

| 파일 | 설명 |
|------|------|
| `skills/mso-vertex-design/` | mso-mental-model-design 디렉토리 명칭 변경 (신규 디렉토리로 이전) |
| `skills/mso-task-execution/` | mso-execution-design 디렉토리 명칭 변경 (신규 디렉토리로 이전) |
| `skills/mso-mental-model-design` | deprecated symlink → `mso-vertex-design` |
| `skills/mso-execution-design` | deprecated symlink → `mso-task-execution` |
| `00_agents_global_links/skills/mso-vertex-design` | 글로벌 링크 신규 (repository 외부 경로) |
| `00_agents_global_links/skills/mso-task-execution` | 글로벌 링크 신규 (repository 외부 경로) |

### 하위 호환

- **스킬 명칭**: deprecated symlink로 기존 참조 유지. **v0.1.4에서 symlink 제거** 예정.
- **execution_graph.json**: CC-01 추가 입력. 미제공 시 mso-task-execution이 경고 후 실행 계속.
- **trace_id**: node_snapshots nullable 컬럼. 기존 INSERT 쿼리 영향 없음.
- **`[spec-only]` 기능**: SKILL.md 규약 정의 완료, 스크립트 구현은 v0.1.4에서 진행.

---

## v0.1.2 (2026-03-31)

### 핵심 변경: Harness Convention v0.1.2 — 에이전트 런타임 협업 규약 전면 통합

에이전트 간 협업 규약을 표준화하고 4개 핵심 스킬에 통합. Execution Model 3종, compression_event 감지 체계, audit_ref 포인터 패턴, optimizer 제안 포맷 정의.

| 변경 | 내용 |
|------|------|
| **Execution Model** | `single_instance` / `bus` / `direct_spawn` 3종 표준 정의. 모든 topology 노드에 `execution_model` 필수, `optimizer_hint` null 초기화 MUST. |
| **initial_context 포맷** | 에이전트 소환 시 표준 포맷 확정. `run_id`, `phase`, `role`, `objective`, `policy`, `state_summary`, `handoff_from` 구조. 전체 히스토리 포함 금지(MUST NOT). |
| **handoff_context 포맷** | 에이전트 완료 시 표준 포맷 확정. `agent_id`, `phase_completed`, `status`, `output`, `state_updates`, `next_phase_suggestion` 구조. |
| **소환 트리거 5종** | `phase_enter`, `eval_point`, `drift_detected`, `guard_escalate`, `fan_out`. |
| **compression_event 스키마** | 압축 감지 이벤트 스키마 정의. 감지 시 실행 중단 금지(MUST NOT). `message_count`만으로도 기록 충분. |
| **audit_ref 포인터 패턴** | `{run_id}#{step}` 포인터만 에이전트 context에 유지. 원문은 `audit_global.db`에만 보관. |
| **optimization_proposal 포맷** | optimizer 제안 YAML 포맷 확정. `requires_human_approval: true` 항상(MUST). 자동 topology 변경 금지(MUST NOT). |
| **compression_events / guard_events 쿼리** | optimizer의 Phase 1 필수 조회 SQL 규약 추가. |
| **버그 수정** | `bind_directives.py` line 211: `registry_path`를 list가 아닌 `", ".join(...)` 문자열로 저장 (jsonschema `string` 타입 준수). |

### 수정 파일

**수정**

| 파일 | 변경 |
|------|------|
| `skills/mso-workflow-topology-design/core.md` | Execution Model 섹션 추가 (3종 정의 + 노드 YAML 포맷) |
| `skills/mso-workflow-topology-design/modules/module.node_design.md` | Output Pattern에 `execution_model`, `optimizer_hint` 필드 추가 |
| `skills/mso-agent-collaboration/core.md` | initial_context / handoff_context 포맷, 5개 소환 트리거, dispatch_mode:swarm=bus 규약 추가 |
| `skills/mso-workflow-optimizer/core.md` | compression_events / guard_events SQL 쿼리, optimization_proposal 포맷, `requires_human_approval: true` 규약 추가 |
| `skills/mso-agent-audit-log/core.md` | Harness Convention v0.1.2 섹션 추가 (compression_event 수용, audit_ref 포인터, 4개 기본 테이블) |
| `skills/mso-agent-audit-log/modules/module.schema-contract.md` | 4개 기본 테이블 정의, compression_event YAML 스키마, audit_ref 포인터 패턴 추가 |
| `skills/mso-vertex-design/scripts/bind_directives.py` | `registry_path` 저장 방식 list → 문자열 변환 버그 수정 (v0.1.3에서 mso-mental-model-design → mso-vertex-design 명칭 변경) |
| `docs/architecture.md` | Execution Model 섹션 추가 |
| `docs/changelog.md` | v0.1.2 변경 이력 추가 |
| `README.md` | v0.1.2 반영 |

### 하위 호환

- **Execution Model**: 기존 노드 YAML에 `execution_model` 미포함 시 기본값 `single_instance`로 해석. 기존 topology 파일 변경 불필요.
- **compression_event**: 신규 테이블. 기존 audit 흐름에 영향 없음.
- **optimization_proposal**: 신규 출력 포맷. 기존 레벨 리포트와 병행 출력 가능.
- **bind_directives.py**: 버그 수정. 기존에 list로 저장하던 `registry_path`를 문자열로 변환 — jsonschema 검증 통과.

---

## v0.1.1 (2026-03-28)

### 핵심 변경: Infrastructure Completion + Explicit Knowledge Foundation

v0.0.10 Phase 3 미착수 항목(Tool Registry, Observability 연동, Tool Lifecycle)을 완성하면서, v0.2.0(Explicit Knowledge Architecture)의 기초 개념을 프로토타입 수준으로 도입하는 브릿지 릴리스.

#### Part A: Infrastructure Completion

| 변경 | 내용 |
|------|------|
| **Tool Registry** | `tool_registry.json` 스키마 정의. Knowledge Object 구조(decisional/operational/relational) 포함. 첫 번째 명시지 객체. |
| **module.tool-lifecycle** | mso-skill-governance에 Tool Lifecycle 관리 모듈 추가. Local→Symlinked→Global 승격 판정 기준, 절차, 강등 정책 공식화. |
| **module.model-monitoring** | mso-observability에 모델 모니터링 모듈 추가. rolling_f1/latency_p95/error_rate 수집 + 신호 발생 규칙. |
| **CC-15 신설** | mso-observability → mso-skill-governance 승격 제안 계약. `promotion_suggestion` event로 tool-lifecycle 모듈 트리거. |
| **collect_observations.py 확장** | `detect_model_performance` + `detect_promotion_candidates` 함수 추가. 모델 모니터링 + 승격 후보 탐지 로직. |
| **observability_callback.schema.json 확장** | event_type에 `model_monitoring`, `promotion_suggestion` 추가. |
| **Symlink 규약 공식화** | `references/symlink-convention.md` — 경로 패턴, 생성 절차, 쓰기 권한, 충돌 방지 규칙. |

#### Part B: Explicit Knowledge Foundation

| 변경 | 내용 |
|------|------|
| **Knowledge Object Schema** | `knowledge_object.schema.json` — 결정형/실행형/연결형 3유형 분류 체계 + `ko_meta` 공통 메타데이터. |
| **Workspace Convention** | `mso-convention.default.yaml` + `mso-convention.schema.json` — 명시지(`mso-outputs/`)와 암묵지(`.mso-context/`)의 파일시스템 수준 분리. 프로젝트별 커스터마이징 가능. |
| **module.workspace-convention** | mso-skill-governance에 convention 로딩/검증/투영 모듈 추가. 3단계 우선순위(프로젝트 > 사용자 글로벌 > MSO 기본). |
| **Gate Output Schema** | `gate_output.schema.json` — situation/evidence/options 3블록. Gate as Knowledge Projector (v0.2.0)의 첫 번째 구체적 스키마. |
| **Semantic Handoff: self_assessment** | `handoff_payload.schema.json`에 `self_assessment` 블록 추가 (선택적). 발신 측이 행동 가능성을 자기 진단. |
| **KO 매핑 문서** | `docs/knowledge-object-mapping.md` — 기존 산출물의 명시지 분류 매핑표 + 개선 우선순위. |

### 수정 파일

**신규**

| 파일 | 설명 |
|------|------|
| `skills/mso-skill-governance/schemas/knowledge_object.schema.json` | 명시지 분류 체계 기초 스키마 |
| `skills/mso-skill-governance/schemas/tool_registry.schema.json` | KO 구조 포함 Tool Registry 스키마 |
| `skills/mso-skill-governance/schemas/mso-convention.schema.json` | Workspace Convention 검증 스키마 |
| `skills/mso-skill-governance/schemas/gate_output.schema.json` | Gate Output Schema |
| `skills/mso-skill-governance/defaults/mso-convention.default.yaml` | 기본 Workspace Convention |
| `skills/mso-skill-governance/modules/module.tool-lifecycle.md` | Tool Lifecycle 관리 모듈 |
| `skills/mso-skill-governance/modules/module.workspace-convention.md` | Convention 로딩/검증/투영 모듈 |
| `skills/mso-skill-governance/references/symlink-convention.md` | Symlink 경로 규약 참조 문서 |
| `skills/mso-observability/modules/module.model-monitoring.md` | 모델 모니터링 모듈 |
| `docs/knowledge-object-mapping.md` | 기존 산출물 KO 매핑 문서 |

**수정**

| 파일 | 변경 |
|------|------|
| `skills/mso-observability/scripts/collect_observations.py` | 모델 모니터링 + 승격 탐지 함수 추가 |
| `skills/mso-observability/schemas/observability_callback.schema.json` | event_type 2개 추가 |
| `skills/mso-observability/modules/modules_index.md` | model-monitoring 모듈 등록 |
| `skills/mso-skill-governance/scripts/_cc_defaults.py` | CC-15 등록, 버전 v0.1.1 |
| `skills/mso-skill-governance/scripts/validate_cc_contracts.py` | CC-15 매핑 + 검증 범위 확장 |
| `skills/mso-skill-governance/modules/modules_index.md` | tool-lifecycle, workspace-convention 모듈 등록 |
| `skills/mso-model-optimizer/schemas/handoff_payload.schema.json` | self_assessment 블록 추가 |
| `docs/pipelines.md` | CC-15 추가, mermaid 다이어그램 갱신 |
| `docs/changelog.md` | v0.1.1 변경 이력 추가 |
| `README.md` | v0.1.1 반영 |

### 하위 호환

- **CC-15**: 순수 추가. CC-01~14 변경 없음.
- **observability_callback.schema.json**: event_type enum에 2개 추가. 기존 event_type은 변경 없음.
- **handoff_payload.schema.json**: `self_assessment`는 선택적 필드. `required`에 미포함. 기존 payload와 완전 호환.
- **collect_observations.py**: 기존 함수 변경 없음. 신규 함수 2개 추가 + `build_events`에서 호출.
- **mso-convention.yaml**: 파일 미존재 시 기본 convention으로 fallback. 기존 워크플로우에 영향 없음.
- **tool_registry.json**: 파일 미존재 시 승격 탐지를 건너뜀. 기존 워크플로우 차단 없음.

---

## v0.1.0 (2026-03-24)

### 핵심 변경: mso-model-optimizer — Label Strategy + PEFT 통합

소량 라벨 환경에서도 Automation Escalation이 가능하도록 `mso-model-optimizer`를 대폭 확장.

#### Part 1: Label Strategy (Phase 1.5) 신설

| 변경 | 내용 |
|------|------|
| **Phase 1.5: Label Strategy (LS-0~3)** | 라벨 부족 시 최적 라벨 확보 전략을 자동 선택하는 Phase. LS-0(Zero-shot) → LS-1(Few-shot+증강) → LS-2(Active Learning) → LS-3(충분→직행) |
| **module.label-strategy.md** | Zero-shot NLI, Clustering, Active Learning, Weak Supervision, LLM 합성 데이터 전략을 통합한 라벨 확보 모듈 |
| **module.data-augmentation.md** | EDA, Back-Translation, LLM Paraphrase 3가지 증강 전략. 자동 선택 + 품질 검증(NLI 일치도) |
| **임베딩 캐싱** | kNN baseline 단계에서 계산된 임베딩을 `embeddings_cache.npy`로 저장, Phase 4 평가/Clustering/AL에서 재사용 |

#### Part 2: TL-20 PEFT 확장

| 변경 | 내용 |
|------|------|
| **TL-20 3경로 라우팅** | 경로 A(SetFit, 50~200), 경로 B(LoRA/QLoRA, 200~2K), 경로 C(표준 FT, 2K~10K) 자동 라우팅 |
| **SetFit 경로** | Sentence Transformer contrastive fine-tuning. 클래스당 8개 라벨로 GPT-3급 성능 |
| **LoRA/QLoRA 경로** | 저랭크 어댑터 파인튜닝. VRAM 10~20배 절감. QLoRA: 4-bit 양자화 |
| **NER 오버라이드** | NER/tagging 태스크는 per-entity 라벨 수 기반 라우팅 (< 500 → LoRA 강제) |
| **경로 간 강등** | SetFit → LoRA → 표준 FT → TL-10 순서 강등 정책 |

#### Part 3: Signal A 확장

| 변경 | 내용 |
|------|------|
| **effective_count** | `labeled + 0.7 × (augmented + weak + synthetic)`. 소스별 품질 가중치 적용 (인간=1.0, 증강=0.7, 합성=0.5, pseudo=0.3) |
| **labeled/unlabeled 분리** | `total_count` 단일 기준 → `labeled_count` + `unlabeled_count` 분리 |
| **deploy_spec 확장** | `reproducibility`에 `labeled_count`, `augmented_count`, `effective_count`, `label_strategy`, `training_route` 추가 |

#### Part 4: TL-30 DAPT 명시

| 변경 | 내용 |
|------|------|
| **Stage 1 명칭 변경** | "Domain Pretrain" → "Domain-Adaptive Pretraining (DAPT)" |
| **DAPT 자동 권고** | `unlabeled_count > 10K`이면 DAPT 권고, 사용자 승인 후 실행 |

### 수정 파일

**신규**

| 파일 | 설명 |
|------|------|
| `skills/mso-model-optimizer/modules/module.label-strategy.md` | Phase 1.5: LS-0~3 라벨 확보 전략 |
| `skills/mso-model-optimizer/modules/module.data-augmentation.md` | EDA, Back-Translation, LLM Paraphrase 증강 |
| `skills/mso-model-optimizer/docs/changelog.md` | 스킬 레벨 변경 이력 |
| `skills/mso-model-optimizer/docs/architecture.md` | 스킬 아키텍처 개요 |
| `skills/mso-model-optimizer/docs/getting-started.md` | 시나리오별 시작 가이드 |

**수정**

| 파일 | 변경 내용 |
|------|----------|
| `skills/mso-model-optimizer/SKILL.md` | Phase 1.5 삽입, TL-20 3경로, deploy_spec 확장, version: 0.1.0 |
| `skills/mso-model-optimizer/core.md` | 용어 5개 추가, Processing Rules 13개로 확장, Error Handling 강화 |
| `skills/mso-model-optimizer/modules/module.model-decision.md` | Signal A effective_count 기반, 소스 품질 가중치, base_model 가이드 확장 |
| `skills/mso-model-optimizer/modules/module.training-level.md` | TL-20 SetFit/LoRA/QLoRA 3경로, NER 오버라이드, TL-30 DAPT |
| `skills/mso-model-optimizer/modules/modules_index.md` | 신규 모듈 2개 등록 |
| `README.md` | v0.0.10 → v0.1.0, 변경 이력 + Roadmap 갱신 |
| `docs/changelog.md` | v0.1.0 섹션 추가 |

### 하위 호환

- v0.0.10의 5-Phase 구조는 유지. Phase 1.5는 Phase 1과 Phase 2 사이에 **조건부 삽입**되며, 라벨이 충분하면(LS-3) 기존과 동일하게 건너뜀.
- `dataset_stats.json`에 `labeled_count`, `unlabeled_count` 필드 추가. 기존 `total_count`는 유지되며, `label_strategy_output.json` 미존재 시 `total_count`로 fallback.
- TL-20의 기존 표준 Fine-tuning은 경로 C로 유지. 신규 경로 A(SetFit), B(LoRA)가 추가.
- `deploy_spec.json`의 `reproducibility` 블록에 선택 필드 추가. 기존 필수 필드 변경 없음.

---

## v0.0.10

### 핵심 변경

#### Part 1: mso-model-optimizer 스킬 신설

| 변경 | 내용 |
|------|------|
| **mso-model-optimizer 스킬 추가** | Smart Tool의 `slots/inference/` 슬롯을 채울 경량 특화 모델을 학습·평가·배포하는 스킬. 5-Phase 파이프라인 (트리거→데이터수집→TL판단→학습→평가→배포) |
| **Training Level (TL-10/20/30)** | TL-10: Rule/Heuristic, TL-20: 경량 파인튜닝, TL-30: 전체 학습. `TL-` 접두어로 Automation Level과 명시적 구분 |
| **deploy_spec.json** | 모델 배포 계약. reproducibility(재현성 메타데이터) + evaluation(평가 지표) + rollback(Fallback 전략) 포함 |
| **model-retraining 모듈** | data drift 감지 → 데이터 병합(Append/Window/Replace) → 재학습 → regression guard |
| **rollback 모듈** | rolling_f1/latency_p95/error_rate 모니터링 → Degradation 3단계 → Fallback(llm_passthrough/previous_version/rule_fallback) |

#### Part 2: Smart Tool 구조 표준

| 변경 | 내용 |
|------|------|
| **Smart Tool manifest.json** | Tool의 메타정보(name, version, lifecycle_state)와 슬롯 구조(input_norm/rules/inference/script)를 선언하는 표준 스키마 |
| **Thin Agent, Thick Smart Tools 패턴** | Agent는 orchestration에 집중, 실제 기능은 Smart Tool 내부로 이동하는 설계 원칙 공식화 |
| **Tool Lifecycle** | Local → Symlinked → Global 3단계 승격. pattern_stability + workspace_count + abstraction_score 기반 |
| **Tier Escalation vs Tool Lifecycle 직교 분리** | Tier Escalation = "어떤 수준으로 처리할 것인가"(처리 전략), Tool Lifecycle = "어디에 배치할 것인가"(배치 scope). 별개의 축 |

#### Part 3: CC-11~14 계약 추가

| 변경 | 내용 |
|------|------|
| **CC-11: workflow-optimizer → model-optimizer** | Tier Escalation 시 Handoff Payload 전달. activation_condition: model_replacement_needed=true |
| **CC-12: model-optimizer → audit-log** | 모델 평가 결과를 audit_global.db에 기록 (work_type: model_optimization/model_retraining/model_rollback) |
| **CC-13: model-optimizer → task-context** | deploy_spec.json 배포 지시를 TKT 티켓으로 등록 |
| **CC-14: observability → model-optimizer** | rolling_f1 모니터링 → 재학습 트리거. activation_condition: 배포된 모델 존재 시 |
| **CC_VERSION 0.0.10** | _cc_defaults.py 버전 갱신, validate_cc_contracts.py에 CC-11~14 매핑 추가 |

#### Part 4: mso-workflow-optimizer 연동

| 변경 | 내용 |
|------|------|
| **Tier Escalation → model-optimizer 연동** | SKILL.md에 model-optimizer 트리거 섹션 추가. Handoff Payload 생성 과정 명시 |
| **Pack 내 관계 확장** | model-optimizer 2행 추가 (→ Handoff, ↔ llm-as-a-judge 공유) |

### 수정 파일

**신규**

| 파일 | 설명 |
|------|------|
| `skills/mso-model-optimizer/SKILL.md` | 5-Phase 정의 + Handoff Payload + Rollback + Retraining |
| `skills/mso-model-optimizer/core.md` | Terminology + I/O Interface + Processing Rules |
| `skills/mso-model-optimizer/modules/modules_index.md` | Core + Operational 모듈 인덱스 |
| `skills/mso-model-optimizer/modules/module.model-decision.md` | 3-Signal Training Strategy 판단 |
| `skills/mso-model-optimizer/modules/module.training-level.md` | TL-10/20/30 실행 흐름 + 강등 정책 |
| `skills/mso-model-optimizer/modules/module.model-retraining.md` | 재학습 루프 + drift 감지 + regression guard |
| `skills/mso-model-optimizer/modules/module.rollback.md` | Degradation 정책 + Fallback 전략 |
| `skills/mso-model-optimizer/schemas/deploy_spec.schema.json` | 모델 배포 계약 스키마 |
| `skills/mso-model-optimizer/schemas/handoff_payload.schema.json` | workflow-optimizer → model-optimizer Handoff 스키마 |
| `skills/mso-model-optimizer/schemas/smart_tool_manifest.schema.json` | Smart Tool manifest 표준 스키마 |

**수정**

| 파일 | 변경 |
|------|------|
| `skills/mso-workflow-optimizer/SKILL.md` | Tier Escalation → model-optimizer 연동 섹션 추가 + Pack 내 관계 2행 추가 |
| `skills/mso-skill-governance/scripts/_cc_defaults.py` | CC-11~14 등록, CC_VERSION 0.0.10 |
| `skills/mso-skill-governance/scripts/validate_cc_contracts.py` | CC-11~14 매핑 + 검증 로직 |
| `skills/mso-skill-governance/SKILL.md` | CC 검증 범위 CC-14로 확장 |
| `docs/pipelines.md` | mermaid 다이어그램에 Model Optimizer + CC-11~14 추가, CC-11~14 계약 설명 |
| `docs/changelog.md` | v0.0.10 변경 이력 추가 |
| `README.md` | v0.0.10 반영 + Roadmap 조정 |

### 하위 호환 (v0.0.9 → v0.0.10)

- **mso-model-optimizer**: 순수 신규 스킬. 기존 워크플로우에 영향 없음
- **Smart Tool manifest**: 기존 tool에 manifest.json이 없어도 기존 동작에 영향 없음
- **CC-11~14**: 순수 추가. CC-01~10 변경 없음
- **CC-11 activation_condition**: Tier Escalation + model_replacement_needed 미발생 시 warn 처리 (파이프라인 차단 없음)
- **CC-14 activation_condition**: 배포된 모델 미존재 시 warn 처리
- **Handoff Payload**: workflow-optimizer goal에 `model_replacement_needed` 필드가 없으면 CC-11은 트리거되지 않음
- **Tool Lifecycle**: 기존 스킬에 lifecycle_state 개념이 부재하더라도 영향 없음. 신규 Smart Tool 생성 시부터 적용

---

## v0.0.9

### 핵심 변경

#### Categorical Relation Inference — ontology.json 도입

| 변경 | 내용 |
|------|------|
| **ontology.json 신설** | chart.json(Ob 좌표)과 분리하여 Morphism(Hom) + Composition Table을 별도 파일로 관리. `20_mental-model/` 내 저장 |
| **Mode D Step 8: Morphism Inference** | 축 간 임베딩 강도 계산(R_ij) → 사상 유형 판별(`causes`, `requires`, `constrains`, `informs`, `contrasts_with`) → ontology.json 저장 |
| **Mode D Step 9: HITL 확인** | 추론된 morphisms를 사용자에게 제시 → 추가/수정/삭제 후 확정 |
| **Lazy Composition** | derived morphisms는 ontology.json에 저장하지 않고, `build_ontology.py --query` 실행 시 composition_table 기반 동적 계산 |
| **contrasts_with 합성 규칙** | 합성을 차단하지 않되 `"warning": "contrasts_with chain"` 플래그 표시. 소비자가 필터링/가중치 조정 판단 |

### 수정 파일

**신규**

| 파일 | 설명 |
|------|------|
| `skills/mso-mental-model-design/scripts/build_ontology.py` | chart.json → ontology.json 생성 + 스키마 검증(`--validate`) + lazy composition 쿼리(`--query "A→?"`, `"?→B"`, `"all"`) |
| `skills/mso-mental-model-design/schemas/ontology.schema.json` | ontology.json JSON Schema (category, objects, morphisms, composition_table) |

**수정**

| 파일 | 변경 |
|------|------|
| `skills/mso-mental-model-design/SKILL.md` | 핵심 정의에 Morphism/Composition Table/ontology.json/contrasts_with 규칙 추가. 저장 경로에 ontology.json 추가. Mode D에 Step 8(Morphism Inference) + Step 9(HITL) 추가. 상세 파일 참조에 build_ontology.py + ontology.schema.json 추가 |

### 하위 호환 (v0.0.8 → v0.0.9)

- **chart.json**: 변경 없음. 기존 chart.json 소비자에 영향 없음
- **ontology.json**: 순수 추가. Mode D 실행 시 자동 생성되나, 기존 워크플로우에서 참조하지 않으면 무시 가능
- **CC Contracts**: CC-01~CC-10 변경 없음
- **스크립트 CLI**: 기존 스크립트(`bootstrap_chart.py`, `bind_directives.py` 등) 인터페이스 변경 없음
- **directive_binding.json**: 스키마 변경 없음

---

## v0.0.8

### 핵심 변경

#### Part 1: Global Registry (`~/.mso-registry/`)

| 변경 | 내용 |
|------|------|
| **글로벌 레지스트리 경로** | Vertex Registry + Workflow Registry를 `~/.mso-registry/`로 승격. 프로젝트 간 공유 기본 |
| **이원 구조 해석(Resolution)** | 글로벌 → 워크스페이스 로컬 → seed 순서. UNION 머지, id 충돌 시 글로벌 우선 |
| **`registry_config.json`** | `_meta/` 하위에 버전, 해석 순서, 도메인 목록 관리 |
| **`init_global_registry.py`** | 글로벌 registry 초기화 + seed directive 복사 스크립트 |
| **`_load_registry_multi()`** | `bind_directives.py`에 다중 경로 로딩 함수 추가. 글로벌 + 로컬 동시 탐색 |

#### Part 2: Local Chart (Mode C/D)

| 변경 | 내용 |
|------|------|
| **chart.json** | 도메인별 의미 좌표계. axes(축 정의) + vertices(좌표 캐시) + metrics(직교성) |
| **Mode C: Chart Projection** | 기존 chart에 새 vertex 투영. `project_vertex.py` scaffold 구현 |
| **Mode D: Chart Bootstrap** | Purpose 기반 7단계 좌표계 구성. `bootstrap_chart.py` scaffold 구현 |
| **Sparsity 원칙** | 주도 축 ≥ 0.7, 보조 축 ≤ 0.3. 1 vertex = 1 핵심 관심사 |
| **LLM 의미 근사** | Embedding 모델 대신 LLM이 유사도 판단 (추후 교체 포인트) |
| **Purpose 정의** | Mode D 기준점. 문제 공간 경계를 정의하여 좌표계 안정성 확보 |

#### Part 3: Workflow Registry 글로벌화

| 변경 | 내용 |
|------|------|
| **`graph_search.py`** | **신규** — 글로벌 + 로컬 workflow_registry.json에서 intent 기반 워크플로우 검색 |
| **`registry_upsert.py`** | **신규** — 완료된 topology spec을 글로벌 레지스트리에 등록 |
| **Mode B 이원 구조** | topology SKILL.md + core.md에 글로벌 우선 해석 규칙 반영 |

### 수정 파일

**신규 스크립트**

| 파일 | 설명 |
|------|------|
| `skills/mso-mental-model-design/scripts/init_global_registry.py` | 글로벌 registry 초기화 + seed 복사 |
| `skills/mso-mental-model-design/scripts/project_vertex.py` | Mode C: 기존 chart에 vertex 투영 |
| `skills/mso-mental-model-design/scripts/bootstrap_chart.py` | Mode D: 도메인 chart.json 골격 생성 |
| `skills/mso-workflow-topology-design/scripts/graph_search.py` | Mode B: intent 기반 워크플로우 검색 |
| `skills/mso-workflow-topology-design/scripts/registry_upsert.py` | 워크플로우 메타데이터 글로벌 등록 |

**수정 스크립트**

| 파일 | 변경 |
|------|------|
| `skills/mso-mental-model-design/scripts/bind_directives.py` | `_load_registry_multi()` 추가, `--registry` default `~/.mso-registry`, `--local-registry` 옵션 |
| `skills/mso-mental-model-design/scripts/search_directives.py` | `--registry` default 변경, `--local-registry` 옵션, `_load_registry_multi` 사용 |
| `skills/mso-mental-model-design/scripts/register_directive.py` | `--registry` default 변경, `--local` 플래그, `registry_config.json` domains 자동 갱신 |

**문서**

| 파일 | 변경 |
|------|------|
| `skills/mso-mental-model-design/SKILL.md` | Registry 해석 순서 테이블, Mode C/D 스크립트 참조, Local Chart 개념 |
| `skills/mso-mental-model-design/core.md` | Input Interface 이원 구조, init 안내 |
| `skills/mso-workflow-topology-design/SKILL.md` | Mode B 글로벌 경로, graph_search/registry_upsert 참조 |
| `skills/mso-workflow-topology-design/core.md` | Registry 해석 규칙 (Mode B) 섹션 추가 |
| `README.md` | v0.0.8 변경 이력 |

### 하위 호환 (v0.0.7 → v0.0.8)

- **레지스트리 경로**: `~/.mso-registry/` 미존재 시 `init_global_registry.py` 실행 필요. 워크스페이스 로컬 경로는 fallback으로 유지되어 기존 데이터 접근 가능
- **스키마**: DB 스키마 v1.5.0 유지. chart.json은 순수 추가
- **CC Contracts**: CC-01~CC-10 변경 없음
- **스크립트 CLI**: `--registry` 기본값 변경(빈 문자열 → `~/.mso-registry`). 명시적으로 `--registry`를 지정하던 기존 호출은 영향 없음
- **Mode B fallback**: workflow_registry.json 미존재 시 자동 Mode A fallback 유지

---

## v0.0.7

### 핵심 변경

#### Part 1: Agent Teams + Jewels

| 변경 | 내용 |
|------|------|
| **Agent Teams + Jewels 패턴** | mso-workflow-optimizer에 4-teammate 아키텍처 도입. Proactive Async 패턴으로 audit_global.db 상시 모니터링 |
| **provider-free mso-agent-collaboration 연계** | 단일 세션 외에 티켓 dispatch 방식으로 Jewels 패턴 구현 가능 (CC-10) |
| **CC-10 계약 추가** | optimizer(Phase 0) → mso-agent-collaboration teammate dispatch 계약 |
| **CC-07~09 governance 등록** | _cc_defaults.py에 CC-07~09 계약 추가, CC_VERSION 0.0.7 갱신 |
| **tier_downgrade Jewel 타입** | module.agent-team.md에 tier_downgrade 타입 명세 추가 |
| **Claude Code Hook 3종** | PostToolUse(jewels 경로) + PostToolUse(report 경로) + SubagentStop(jewel-producer) |

#### Part 2: Topology Motif + Graph Search Loader + Tier Escalation

| 변경 | 내용 |
|------|------|
| **Topology Motif 도입** | 6가지 표준 구조 패턴(Chain/Star/Fork-Join/Loop/Diamond/Switch) 정의. 기존 topology_type과 매핑 |
| **Vertex Composition** | Task Node에 실행 단위 유형(agent/skill/tool/model) 지정 체계. `Workflow Graph = Motif + Vertex Mapping` |
| **Graph Search Loader (Mode B)** | mso-workflow-topology-design에 Mode A(신규 설계)/Mode B(레지스트리 검색) 이원화 |
| **Tier Escalation** | mso-workflow-optimizer에 `pattern_stability = frequency × success_rate` 기반 자동 에스컬레이션. L30→L20→L10 |

#### Part 3: Vertex Registry (mso-mental-model-design 재설계)

| 변경 | 내용 |
|------|------|
| **Directive 도입** | Vertex에 바인딩되는 도메인 지식 단위. type: framework / instruction / prompt |
| **Vertex Registry** | Directive를 택소노미로 분류·검색·관리하는 MD 파일 기반 저장소 |
| **mental_model_bundle.json → directive_binding.json** | CC-02 출력 형식 변경 |
| **Seed Directives** | `directives/analysis/` (MECE, Root Cause Analysis) + `directives/general/` (Generic Reasoning) |

#### Part 4: 스킬 표준화

| 변경 | 내용 |
|------|------|
| **frontmatter 표준화** | 전체 10개 스킬 frontmatter를 skill-creator 표준(`name` + `description`만)으로 통일 |
| **description 보강** | 전체 10개 스킬에 "Use when" 트리거 추가 |
| **extraneous file 삭제** | mso-workflow-optimizer/DIRECTORY.md 제거 |

### 수정 파일

**Part 1 파일**

| 파일 | 변경 |
|------|------|
| `skills/mso-workflow-optimizer/modules/module.agent-team.md` | tier_downgrade 추가, Hook 3종 추가 |
| `skills/mso-workflow-optimizer/modules/module.agent-decision.md` | Signal C에 Jewels 입력 추가 |
| `skills/mso-agent-collaboration/core.md` | when_unsure 레거시 텍스트 교체 |
| `skills/mso-skill-governance/SKILL.md` | CC 검증 범위 CC-10으로 확장 |
| `skills/mso-skill-governance/scripts/_cc_defaults.py` | CC-07~10 등록 |
| `skills/mso-skill-governance/scripts/validate_cc_contracts.py` | CC-07~10 매핑 |
| `docs/pipelines.md` | CC-10 계약 + Mermaid 업데이트 |

**Part 2 파일**

| 파일 | 변경 |
|------|------|
| `skills/mso-workflow-topology-design/SKILL.md` | Mode A/B 이원화, JSON 스키마 축약 |
| `skills/mso-workflow-topology-design/modules/module.motif-vocabulary.md` | **신규** — Motif 6종 정의·매핑·구분 기준 |
| `skills/mso-workflow-topology-design/modules/module.vertex-composition.md` | **신규** — Vertex 4종 정의·선택 기준 |
| `skills/mso-workflow-topology-design/modules/module.graph-search-loader.md` | **신규** — 레지스트리 구조·검색 점수·Vertex Binding |
| `skills/mso-workflow-topology-design/modules/module.topology-selection.md` | Motif 식별 Step 추가, 중복 축약 |
| `skills/mso-workflow-optimizer/SKILL.md` | Tier Escalation 섹션 추가 |

**Part 3 파일 (Vertex Registry)**

| 파일 | 변경 |
|------|------|
| `skills/mso-mental-model-design/SKILL.md` | 전면 재설계 — Vertex Registry + Directive 택소노미 |
| `skills/mso-mental-model-design/core.md` | 재작성 — Directive 인터페이스 |
| `skills/mso-mental-model-design/modules/module.directive-taxonomy.md` | **신규** — 택소노미 구조, reserved domains |
| `skills/mso-mental-model-design/modules/module.vertex-binding.md` | **신규** — 검색·바인딩 규칙, CC-02 호환 |
| `skills/mso-mental-model-design/schemas/directive_binding.schema.json` | **신규** — 바인딩 출력 스키마 |
| `skills/mso-mental-model-design/schemas/directive.frontmatter.schema.json` | **신규** — frontmatter 스키마 |
| `skills/mso-mental-model-design/directives/` | **신규** — seed directives (3개) |
| `skills/mso-mental-model-design/schemas/mental_model_bundle.schema.json` | **삭제** |
| `skills/mso-mental-model-design/scripts/build_bundle.py` | **삭제** |
| `skills/mso-mental-model-design/modules/module.bundle-contract.md` | **삭제** |
| `skills/mso-mental-model-design/modules/module.loading-policy.md` | **삭제** |
| `skills/mso-mental-model-design/modules/module.routing-kpi.md` | **삭제** |
| `skills/mso-process-template/core.md` | 수정 — `mental_model_bundle.json` → `directive_binding.json` |
| `docs/getting-started.md` | 수정 — Vertex Registry 디렉토리·스크립트 반영 |
| `docs/pipelines.md` | 수정 — Design 파이프라인 설명 업데이트 |
| `docs/usage_matrix.md` | 수정 — mental-model-design 설명 업데이트 |

**Part 4 파일**

- 전체 10개 `SKILL.md` — frontmatter 표준화 (`disable-model-invocation`, `version` 제거)
- `skills/mso-workflow-optimizer/DIRECTORY.md` — **삭제**

### 하위 호환 (v0.0.6 → v0.0.7)

- **스키마**: DB 스키마 v1.5.0 유지. workflow_topology_spec.json에 `vertex_type`, `metadata.motif`, `metadata.motif_composition` 필드 추가 (optional)
- **CC Contracts**: CC-01~09 변경 없음. CC-10 순수 추가
- **단일 세션 모드**: 변경 없음. Phase 0는 선택적
- **Mode B**: 레지스트리(`workflow_registry.json`) 미존재 시 자동 Mode A fallback
- **Tier Escalation**: audit_global.db 기반 동적 계산. 기존 3-Signal 판단 로직과 병행
- **Hook**: Claude Code 환경에서만 활성화. 미지원 환경에서는 무시됨
- **CC-10 governance**: 단일 세션 모드 사용자는 warn 처리 (파이프라인 차단 없음)

---

## v0.0.6

### 핵심 변경

| 변경 | 내용 |
|------|------|
| **mso-workflow-optimizer 스킬 추가** | 워크플로우 성과 평가 → 3-Signal 기반 Automation Level(10/20/30) 판단 → 최적화 리포트 + goal 생성 |
| **CC-07/08/09 계약 추가** | observability → optimizer(CC-07), optimizer → audit-log(CC-08), optimizer → task-context(CC-09) |
| **work_type 확장** | `audit_logs.work_type`에 `workflow_optimization` 값 추가 |
| **user_feedback 매핑 규칙** | optimizer HITL 피드백을 기존 user_feedback 스키마에 매핑하는 규칙 정의 (feedback_text JSON 직렬화) |

### 수정 파일

**스킬 (신규)**
- `{mso-workflow-optimizer}/SKILL.md` — 5-Phase 실행 프로세스, Pack 내 관계
- `{mso-workflow-optimizer}/DIRECTORY.md` — 디렉토리 구성 명세, 모듈 추가 규약
- `{mso-workflow-optimizer}/core.md` — Input/Output 인터페이스, 처리 규칙, 에러 핸들링
- `{mso-workflow-optimizer}/.env.example` — llm-as-a-judge API 키 템플릿
- `{mso-workflow-optimizer}/configs/llm-model-catalog.yaml` — Provider별 분석 중심 모델 카탈로그
- `{mso-workflow-optimizer}/modules/modules_index.md` — Core/Operational 모듈 인덱스
- `{mso-workflow-optimizer}/modules/module.analysis-optimizing.md` — Phase 1–5 전체 오케스트레이션
- `{mso-workflow-optimizer}/modules/module.agent-decision.md` — 3-Signal(A/B/C) 판단 상세
- `{mso-workflow-optimizer}/modules/module.automation-level.md` — Level 10/20/30 실행 흐름 + 강등 정책
- `{mso-workflow-optimizer}/modules/module.hitl-feedback.md` — HITL 수렴 + goal 산출 + 타임아웃 처리
- `{mso-workflow-optimizer}/modules/module.process-optimizing.md` — 프로세스 실행·분석·평가 반복 워크플로우
- `{mso-workflow-optimizer}/modules/module.llm-as-a-judge.md` — LLM 라벨링 + TF-PN 정량 검증 + HITL 루프
- `{mso-workflow-optimizer}/schemas/optimizer_result.schema.json` — decision_output + goal JSON 스키마
- `{mso-workflow-optimizer}/scripts/select_llm_model.py` — 카탈로그 조회/검증 + env export 헬퍼

**기존 파일 수정**
- `{mso-agent-audit-log}/core.md` — work_type enum에 `workflow_optimization` 추가
- `{mso-observability}/SKILL.md` — Pack 내 관계에 CC-07 (→ optimizer) 추가
- `docs/pipelines.md` — CC-07/08/09 계약 정의 + Mermaid 다이어그램 업데이트
- `docs/usage_matrix.md` — 실행 방식/Phase/Swarm/운영 순서 매트릭스 + Sequence Diagram에 optimizer 반영
- `README.md` — Mermaid 아키텍처 다이어그램에 S10[Workflow Optimizer] 노드 추가

### 하위 호환 (v0.0.5 → v0.0.6)

- **스키마**: 변경 없음. DB 스키마 v1.5.0 유지. `work_type`은 nullable TEXT 컬럼이므로 신규 값 추가는 하위 호환
- **CC Contracts**: CC-01~CC-06 변경 없음. CC-07/08/09 순수 추가
- **스크립트**: 실행 스크립트 변경 없음
- **신규 추가만**: 기존 동작에 영향 없음

---

## v0.0.5

### 핵심 변경

| 변경 | 내용 |
|------|------|
| **Worktree 용어 도입** | branch, pull request(PR), merge를 명시적 운영 개념으로 정의. worktree 단위 작업 관리 체계 확립 |
| **Workspace Main 사용 원칙** | workflow topology 변경, orchestration 규칙 수정 등 핵심 변경은 반드시 worktree branch process를 통해서만 진행 |
| **Worktree Branch Process** | "생각 → 미리보기 → 실행" 단계 분리. Mermaid 기반 topology preview를 실행 전 필수 생성 |
| **Work Process 정의** | Planning Process(2-depth Planning)와 Discussion Process(Critique Discussion) 표준화 |
| **Hand-off Templates 확장** | PRD, SPEC, ADR, HITL Escalation Brief, Run Retrospective, Design Handoff Summary 6종 |
| **mso-process-template 스킬 분리** | `rules/ORCHESTRATOR.md`를 불변 정책만 남기고, 운영 상세를 `{mso-process-template}/SKILL.md`로 분리 |

### 수정 파일

**스킬 (신규)**
- `{mso-process-template}/SKILL.md` — 프로세스 규약, Hand-off 템플릿 레퍼런스
- `{mso-process-template}/core.md` — 실행 모델, 라우팅, Work Process, 에러 분류, 인프라 노트

**템플릿 (SoT: mso-process-template/templates/)**
- `{mso-process-template}/templates/PRD.md`
- `{mso-process-template}/templates/SPEC.md`
- `{mso-process-template}/templates/ADR.md`
- `{mso-process-template}/templates/HITL_ESCALATION_BRIEF.md`
- `{mso-process-template}/templates/RUN_RETROSPECTIVE.md`
- `{mso-process-template}/templates/DESIGN_HANDOFF_SUMMARY.md`

### 하위 호환 (v0.0.4 → v0.0.5)

- **스키마**: 변경 없음. DB 스키마 v1.5.0 유지
- **CC Contracts**: CC-01~CC-06 변경 없음
- **스크립트**: 실행 스크립트 변경 없음
- **신규 추가만**: 기존 동작에 영향 없음

---

## v0.0.4

### 핵심 변경

| 변경 | 내용 |
|------|------|
| **Global Audit DB** | Run-local DB → `audit_global.db`로 통합. Cross-Run 패턴 분석 기반 마련 |
| **스키마 v1.5.0** | `audit_logs`에 8개 work tracking 컬럼 추가. `suggestion_history` 테이블, 분석 뷰 3개 |
| **WAL 모드** | `PRAGMA journal_mode=WAL` 적용으로 동시 읽기 성능 향상 |
| **스크립트 독립화** | `init_db.py`, `append_from_payload.py`에서 `_shared` 의존성 제거. 4단계 DB 경로 resolve |
| **패턴 분석 시그널** | work_type imbalance, pattern_tag candidate, error hotspot 탐지 추가 |
| **Suggestion History** | 패턴 제안의 승인/거절 이력 기록. 3회 거절 시 자동 제안 제외 |

### work_type별 패턴 분석 시그널

| 시그널 | 조건 | 이벤트 |
|--------|------|--------|
| **Work Type Imbalance** | 단일 work_type > 50% | `improvement_proposal` |
| **Pattern Tag Candidate** | (work_type, files_affected) 3회+ 반복 | `improvement_proposal` |
| **Error Hotspot** | 동일 파일 fail 2회+ | `anomaly_detected` |

### 검증 결과

Claude Code(Opus 4.6)로 4개 에이전트 병렬 리뷰 수행. Schema 정합성·Script 로직·문서 정합성·Observability 스크립트 모두 PASS.

### 하위 호환 (v0.0.3 → v0.0.4)

- **DB 경로**: Global DB가 기본. 기존 Run-local 경로도 레거시 fallback으로 지원
- **스키마**: 8개 신규 컬럼은 모두 nullable. 기존 INSERT 쿼리는 수정 없이 동작
- **CC Contracts**: CC-01~CC-06 변경 없음

---

## v0.0.3

### 핵심 변경

| 변경 | 내용 |
|------|------|
| **execution_graph 도입** | flat 구조 → execution_graph DAG로 전면 교체. branch/merge/commit 노드 타입, SHA-256 tree_hash_ref 포함 |
| **node_snapshots 테이블** | Audit DB v1.4.0에 불변 스냅샷 기록용 테이블 추가. FTS5 + 인덱스 + lineage 뷰 |
| **에러 분류 체계** | 4가지 에러 유형(schema_validation_error / hallucination / timeout / hitl_block) × severity/action/max_retry 매핑 |
| **CC-06 계약** | mso-execution-design → mso-agent-audit-log 신규 계약. execution_graph 노드가 node_snapshots로 기록 가능해야 함 |
| **lifecycle_policy** | branch_ttl_days(7), artifact_retention_days(30), archive_on_merge(true), cleanup_job_interval_days(1) |
| **6개 에이전트 역할** | Provisioning, Execution, Handoff, Branching, Critic/Judge, Sentinel — 4단계 런타임 Phase에 매핑 |

### 검증 결과

Codex CLI(`gpt-5.3-codex-spark`, reasoning effort `xhigh`)로 2회 검증. 1차 `runtime-v003`/`runtime-v0.0.3` 태그 불일치 수정 후 7/7 PASS.

### 하위 호환 (v0.0.2 → v0.0.3)

- **스키마**: `additionalProperties: true` 유지. v0.0.2 아티팩트 로드는 가능하나 validation은 실패
- **build_plan.py**: 기존 flat 키 제거. `execution_graph` 구조만 출력 (clean break)
- **SQL**: `node_snapshots`는 순수 추가. 기존 테이블/트리거 변경 없음
- **CC Contracts**: CC-01~CC-05 유지, CC-06 추가
