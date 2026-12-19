# Multi-Swarm Orchestrator (MSO) v0.18

MSO는 **Repository Execution System**이다.

Claude Code, Codex 같은 provider runtime을 대체하지 않는다. 그 위에서 repository 구조, workflow topology, artifact supply chain, work-memory를 선언하고 관측해 에이전트가 같은 작업을 이어갈 수 있는 실행 환경을 만든다.

> **MSO의 eval은 evolve를 위한 것이고, 그 eval과 evolve 또한 하나의 Oracle workflow다.**
> AI 시대의 workflow에는 고정된 phase 가 없다 — 대신 workflow와 Oracle이 순환한다. 산출물을 Oracle이 평가(eval)하고, 그 평가가 workflow 자신을 진화(evolve)시키며, 그 진화를 수행하는 oracle 또한 workflow다. 평가와 진화가 맞물려 도는 이 phase-less 루프, 그 순환 자체가 AI 시대의 phase다.

변경 이력은 [docs/changelog.md](docs/changelog.md)에 정리한다. README에는 현재 버전에서 사용자가 바로 알아야 할 업데이트만 요약한다.

## Current Version Update

> README에는 **현재 마이너 버전의 운영 의미**만 남긴다. 패치와 이전 버전의 상세 변경은 changelog로 이동한다.

### v0.18 (2026-12-04) — 루트 번호 소유 검사, 충돌 사본 차단, optimizer 오탐 정리

**1. 루트 번호 하나는 폴더 하나만 쓴다.**
`wf:numberingPattern`(YAML `project.numbering_pattern`)을 선언하면 `sf_node.py inventory` 가 실제 루트 폴더의 번호 중복을 `[NUMBERING]` 으로, `validate` 가 루트 모듈 선언의 번호 중복을 오류로 보고한다. 선언하지 않으면 동작은 그대로다(v0.18.0).

**2. 자동 커밋 훅이 iCloud/Finder 충돌 사본을 커밋하지 않는다.**
`commit-work-memory.sh` 는 새로 추가되는 "이름 2.jsonl", ".gitkeep 2" 같은 파일을 스테이징에서 뺀다. 복사본 설치(`.claude/scripts`, `.codex/scripts`)는 새 훅으로 바꿔야 한다(v0.18.1).

**3. optimizer 가 서브모듈 경로와 기록 형식 차이에 강해졌다.**
인용 경로는 기록의 `path_base`, `linked-repos.yaml` 의 `path_bases`, 서브모듈·연관 저장소 루트 순으로 찾는다. 이미 EP 로 분석된 기록은 회고 후보에서 빠지고, `scope` 가 리스트여도 멈추지 않는다. `wm_node relate --prune-invalid` 로 깨진 관계를 지우고, `validate` 는 경로 없이 실행할 수 있다(v0.18.2–v0.18.3).

**4. 관측·artifact 점검이 v0.7 어휘를 읽는다.**
`observe_graph.py` 의 artifact-stream-report·subgraph index 는 `wf:has` 멤버로 scope 를, Stream·Rail(`reads`·`measured_by`)로 입출력을 집계하고, `check_artifact_index.py` 는 locator 없는 Artifact 를 IRI id 로 registry 와 맞춘다(v0.18.4).

**5. artifact 보고서가 registry 이름·유형을 쓴다.**
artifact-stream-report 는 v0.7 artifact 의 이름·유형을 artifact registry(`agent-context/index/*.abox.ttl`)의 id·label·`wf:hasArtifactType` 으로 적고, 등록되지 않은 artifact 는 IRI 로컬 이름과 `unregistered` 로 표시한다(v0.18.5).

**6. 산출물 오류의 영향 범위·원인을 질의로 찾는다.**
`wf_resolve.py impact|cause` 가 Stream·소비 Rail 을 따라 여러 단계를 추적해, 틀린 산출물이 영향을 주는 하류 산출물·다시 할 Execution 과, 산출물이 기대는 상류·원천·주체를 보여 준다(추론기 불필요, v0.18.6).

**7. `wf:version` 이 Workflow 를 Project·Directory 로 바꾸지 않는다.**
`wf:version` 에 domain 이 두 개(`wf:Project`, `wf:Directory`) 선언돼 있어, RDFS 추론을 돌리면 버전을 단 Workflow·Artifact 가 Project·Directory 로도 분류됐다. domain 을 지우고 SHACL `wf:VersionSubjectShape` 가 허용 대상(Project·Directory·Workflow·Artifact)을 검사한다. 기존 ABox 는 그대로 통과한다(v0.18.7).

**범위 밖**: 다른 프로젝트에 복사된 훅 사본은 각 프로젝트에서 갱신한다. 패치 변경(v0.18.x)은 [changelog](docs/changelog.md)에 있다.

### 이전 마이너 버전

| 버전 | 날짜 | 한 줄 요약 |
|---|---|---|
| v0.17 | 2026-11-29 | 워크플로 노드 전이를 그 노드가 속한 저장소의 worklog 에 기록하고, 주입도 그 저장소에서 한다 |
| v0.16 | 2026-11-18 | work-memory 를 점진적으로 주입하고 TTL 정본으로 옮긴다(N-Triples 정본, SPARQL 질의, 타입별 metadata 명세) |
| v0.15 | 2026-11-05 | 정본 index 를 TTL 하나로, 디렉터리를 별도 객체로 |
| v0.14 | 2026-10-07 | TTL 컴파일 제거, optimizer 를 분석 도구로, 관측은 brief 중심 |
| v0.13 | 2026-10-05 | 여러 저장소를 횡단하는 work-memory 기록·커밋, TTL artifact 층, PROV-O 정렬 주석 |

각 버전의 변경 내용, 업그레이드 방법, 알려진 한계는 [docs/changelog.md](docs/changelog.md)에 있다.

## Core Philosophy

### Repository First

MSO의 실행 단위는 채팅 세션이 아니라 repository다. 에이전트는 매번 처음부터 탐색하는 대신, repository 안에 선언된 index, workflow, memory, ontology를 읽고 현재 작업의 위치를 파악한다.

### Workflow Before Directory

디렉토리를 먼저 만들고 그 안에 작업을 끼워 넣지 않는다. 먼저 workflow topology를 보고 어떤 task가 어떤 artifact를 생산하고 소비하는지 확인한다. 디렉토리는 그 artifact 흐름을 지원할 때만 유지한다.

소비자가 없는 artifact가 많다면, 디렉토리도 줄이거나 합쳐야 한다.

### Artifact Supply Chain

MSO는 Data Pipeline이 아니라 **Artifact Supply Chain**을 관리한다.

파일도 데이터의 한 형태지만 workflow는 데이터를 직접 소비하지 않는다. 에이전트는 repository 안의 Artifact를 읽고, 내부 표현을 Data로 파싱하거나 질의하고, 의미를 Knowledge로 해석한 뒤, 다시 새로운 Artifact로 직렬화한다.

```text
Artifact
  -> Read
Data
  -> Parse / Query / Reasoning
Knowledge
  -> Serialize
Artifact
```

Artifact stream review의 핵심 질문은 하나다.

> 이 Artifact를 소비하는 Agent, User, eval, handoff, 또는 delivery 경로가 workflow 안에 있는가?

Markdown document에 소비자가 없으면 생략한다. 장기 조회, 추론, 재사용이 목적이면 Markdown을 계속 늘리지 않고 JSONL, TTL/schema, SQLite 같은 machine-native Artifact로 구조화한다.

상세 모델은 [docs/artifact-model.md](docs/artifact-model.md)를 본다.

### Decision And Eval Separation

Decision gate와 Eval gate는 다르다.

Decision은 workflow의 진행과 분기를 제어한다. Eval은 산출물의 품질, 정합성, 수용 가능성을 평가한다. `oracle`은 Eval을 수행하는 주체 또는 권위 필드다. 순환 workflow 자체는 허용하지만, 산출물이 재귀적으로 소비되는 feedback loop에는 별도 Eval gate가 있어야 한다.

### TTL As Workflow SSOT

workflow topology의 정본은 TTL ABox다. YAML은 신규 작성 대상이 아니라 legacy migration input으로만 남긴다.

brief, report, Mermaid Markdown, runtime analysis는 모두 파생 산출물이다. 관측 결과를 직접 고치지 않고 TTL 원본을 수정한 뒤 다시 생성한다.

### Work Memory As Operational Memory

MSO는 실행 기록을 단순 로그로만 보지 않는다. auditlog와 worklog는 자동으로 쌓고, 중요한 결정과 이슈는 `agent-decision`, `user-decision`, `issue-note`, `trouble-shooting`, `episode`, `pattern`, `principle`로 구조화한다.

작업 기억은 다음 세션의 context가 되고, 반복 실패와 구조적 drift를 발견하는 관측 입력이 된다.

## Repository Topology

MSO repository workflow를 설계할 때는 세 관점을 동시에 본다.

| Design Lens | 질문 | Shape Slot |
|---|---|---|
| Agentic Workflow | 어떤 agentic task가 어떤 순서와 조건으로 실행되는가? | step, decision, validation, next/branch edge |
| Artifact Supply Chain | 어떤 artifact가 생산되고, 누가 소비하며, 어디에 저장되는가? | directory, deliverable, artifact type, consumes/produces edge |
| Eval Gate | 어떤 산출물을 누가 어떤 기준으로 평가하고, 결과가 어떤 step과 report로 이어지는가? | eval, targetArtifact, orderTarget, orderArtifact, criteria |

이 세 관점은 graph shape requirements이며, workflow-design 대화에서는 이를 slot으로 본다. 비어 있는 slot이 있으면 에이전트는 바로 TTL을 채우기보다 필요한 질문을 던져 slot-filling을 유도하고, 충분히 채워진 뒤 안정적인 repository workflow topology로 기록한다.

MSO repository에는 다음 그래프가 함께 존재한다 (v0.7.0 Repository Graph).

| Graph | 역할 | 대표 산출물 |
|---|---|---|
| Execution Rail (Control Plane) | Execution 간 실행·분기·주체 전환(`wf:Rail`)을 정의한다. | `workflow/*.abox.ttl`, `observability/graph/<scope>/execution-rail.md` |
| Artifact Stream Graph (Data Plane) | Artifact의 소비·생산·근거 계보(`wf:Stream`)를 정의한다. | `observability/graph/<scope>/artifact-stream-graph.md`, `observability/artifact-stream-report.md` |
| Knowledge Graph | artifact 안에 저장되는 의미와 관계를 정의한다. | ontology TTL, SHACL, work-memory projection |

Execution Rail + Artifact Stream Graph = **Repository Graph** 이며, 여기에 Semantic 계층(RDF→RDFS→OWL→SHACL)이 의미와 제약을, Trust/Provenance 계층이 신뢰도 계산을 얹는다.

## Artifact Types

| Type | Examples | Primary Consumer | Purpose |
|---|---|---|---|
| `knowledge_store` | `ontology.ttl`, `workflow.ttl`, SHACL, JSON Schema | Agent | 구조화된 지식과 관계를 저장하고 추론한다. |
| `event_store` | `work-memory/*.nt`(큐레이션 기록), auditlog·worklog(JSONL) | Agent | 실행 기록과 이벤트를 누적한다. |
| `local_database` | `cache.sqlite`, DuckDB cache | Agent | 빠른 조회와 질의를 제공한다. |
| `document` | `README.md`, `report.md`, `prompt.md` | Human + Agent | 사람과 에이전트가 함께 읽고 수정하는 협업 인터페이스다. |
| `media` | `html`, `pdf`, `pptx`, `png`, `svg` | Human | 외부 전달을 위한 human-native deliverable이다. |
| `table` | `csv`, `tsv`, `xlsx` | Human + Agent | 사람도 열어 보는 표 형태 데이터다. |
| `tool` | `py`, `sh` 스크립트 | Agent | 에이전트가 실행하는 도구다. |

v0.13.0부터 artifact는 TTL registry에서 **개념(안정 IRI)과 규약 버전**으로 정의하고, 개별 artifact마다 소비자 유형
`consumerType`(Machine / Hybrid / Human)을 선언한다. 위 표의 Primary Consumer는 유형의 기본값이다. 자세한 모델은
[docs/artifact-model.md](docs/artifact-model.md)를 본다.

## What MSO Provides

| 문제 | MSO의 답 | 주요 파일 |
|---|---|---|
| 구조 없음 | repository index와 artifact registry | `index.yaml`, `agent-context/index/index.yaml` |
| 절차 없음 | TTL workflow topology | `agent-context/workflow/*.abox.ttl` |
| 소비 관계 불명확 | artifact stream observability | `agent-context/observability/brief/` (요약·보고서) + `observability/` (리포트), 시각화는 선택 |
| 결정/품질 판단 혼재 | decision/eval gate 분리 | workflow TTL, SHACL |
| 신뢰 근거 없음 | provenance + trust 계산 (저장 아님) | `trust_v07.py`, `observability/trust-report.md` |
| 기억 없음 | work-memory N-Triples(`.nt`) 정본 + SPARQL 질의 | `agent-context/work-memory/`, `wm_query.py` |

## Skills

MSO는 다음 스킬을 중심으로 동작한다. 스킬별 버전은 각 `SKILL.md`의 `metadata.version`이 정본이다.

| Skill | 역할 |
|---|---|
| `mso-orchestration` | 사용자 요청을 MSO 하위 스킬로 라우팅한다. |
| `mso-repository-setup` | 새 repository에 `agent-context/` 구조와 hook을 부트스트랩한다. |
| `mso-scaffold-design` | repository index와 artifact registry를 관리한다. |
| `mso-workflow-design` | TTL workflow/artifact/eval node-edge shape와 migration tooling을 관리한다. |
| `mso-work-memory` | 작업 기억(큐레이션 기록은 N-Triples 정본), 타입별 metadata 명세·검증, SPARQL 질의(`wm_query.py`), 점진적·상시 주입 훅을 관리한다. 워크플로 노드 전이를 해당 저장소 worklog 에 기록(`cursor set --repo`)하고, 연관 저장소 기록·커밋을 지원한다. |
| `mso-work-memory-link` | 연관 저장소 work-memory 등록·점검(status/add/autocommit/sync-hooks/verify). |
| `mso-graph-observability` | workflow TTL에서 **brief**(에이전트용 한 장 요약)와 **사람 보고서**를 만들고, artifact stream·runtime 리포트와 선택적 시각화를 제공한다. |
| `mso-workflow-observation` | (후속 릴리스에서 제거 예정) workflow 시각화 alias. `mso-graph-observability`의 workflow scope를 호출해 `execution-rail.md`, `artifact-stream-graph.md`, `repository-graph.md`를 생성한다. |
| `mso-workflow-optimizer` | **도구**. work-memory를 읽기 전용으로 분석해 회고 승격·workflow 개선·낡은 결정·기록 품질 제안 리포트를 만든다(LangGraph, 모델 요약은 선택). TTL 컴파일은 하지 않는다. |
| `mso-intent-analytics` | UUG가 제공한 intent를 MSO action으로 dispatch하고 분석한다. |
| `mso-conversation-analytics` | de-routed 레거시 기능이다. 사용자/turn 패턴 분석은 UUG `uug-pattern-analytics` 흡수 대상이고, MSO runtime tier 신호는 `mso-intent-analytics`가 받는다. |

## Generated Structure

새 repository에 MSO를 적용하면 보통 다음 구조가 생긴다.

```text
agent-context/
├── index/
│   ├── index.yaml                  # 디렉토리 층 SSOT
│   └── artifacts.abox.ttl          # artifact 층 SSOT (v0.13.0, 선택)
├── workflow/
│   └── *.abox.ttl
├── observability/
│   └── graph/
│       ├── README.md
│       ├── workflow-subgraph-index.md
│       ├── <workflow-scope>/
│       │   ├── repository-graph.md
│       │   ├── execution-rail.md
│       │   └── artifact-stream-graph.md
│       ├── artifact-stream-report.md
│       ├── workflow-ssot-report.md
│       ├── class-layer-map.md
│       ├── property-map.md
│       └── runtime-analysis.md
└── work-memory/
    ├── schema.yaml
    ├── auditlog/  worklog/         # 런타임 로그 (JSONL)
    ├── track-record/               # <type>.nt  (N-Triples 정본: issue-note, agent-decision, user-decision, ...)
    ├── insight-record/             # <type>.nt  (episode, pattern, principle)
    ├── release-record/             # release-note.nt
    ├── agents.yaml                 # 주체 등록부 (선택: User/SoftwareAgent/BackgroundAgent, 소속 onBehalfOf)
    └── linked-repos.yaml           # 연관 저장소 등록부 (v0.13.0, 선택)
```

## Quick Start

### Install

```bash
./install.sh --codex
```

### Initialize A Repository

```bash
python3 skills/mso-repository-setup/scripts/init.py --hook . --provider codex \
  --worthy-paths "agent-context .mso .codex .gitmodules AGENTS.md README.md"
```

Claude Code hook을 만들 때는 `--provider claude`를 사용한다. Antigravity hook을 만들
때는 `--provider antigravity`를 사용한다 (`.agents/hooks.json` 등록, 상세는
[docs/getting-started.md](docs/getting-started.md)).

### Validate Scaffold

```bash
python3 skills/mso-scaffold-design/scripts/sf_node.py validate .
```

### Generate Workflow Brief

```bash
# 에이전트용 한 장 요약 + 사람 보고서 (agent-context/observability/brief/)
python3 skills/mso-graph-observability/scripts/brief_workflows.py --root .
```

### Analyze Work-Memory

```bash
# 회고 승격·workflow 개선·낡은 결정·기록 품질 제안 (work-memory는 수정하지 않는다)
python3 skills/mso-workflow-optimizer/scripts/analyze_work_memory.py agent-context/work-memory
```

### Generate Graph Observability (선택)

```bash
python3 skills/mso-graph-observability/scripts/observe_graph.py --root .
```

### Expose Workflow Observation

```bash
python3 skills/mso-workflow-observation/scripts/mso-workflow-observation.py --root .
```

### Validate / Materialize / Trust (v0.7)

```bash
# TTL ABox(SSOT) 직접 검증 — v0.6/v0.7 자동 감지
python3 skills/mso-workflow-design/scripts/validate_abox.py agent-context/workflow

# property chain 파생 (consumed_by ∘ produces_to = evidence_of) → .inferred.ttl
python3 skills/mso-workflow-design/scripts/materialize_v07.py agent-context/workflow

# Trust 계산 + Oracle Decision 제안 (계산 전용 — TTL 비저장)
python3 skills/mso-workflow-design/scripts/trust_v07.py agent-context/workflow \
  --report agent-context/observability/trust-report.md
```

v0.6 ABox는 v0.7로 마이그레이션한다 (sibling `.v07.abox.ttl` 생성 후 검토·교체):

```bash
python3 skills/mso-workflow-design/scripts/migrate_abox_v06_to_v07.py agent-context/workflow
```

legacy workflow YAML이 남아 있는 repository에서만 TTL migration을 실행한다. TTL 검증이 끝난 뒤 legacy YAML은 제거한다.

```bash
python3 skills/mso-workflow-design/scripts/migrate_workflows_to_ttl.py agent-context/workflow
```

### Record Work Memory

```bash
# scope(필수)는 이 기록이 적용되는 대상의 층이다. 타입별 필수 metadata 는 --meta 로 넘긴다.
python3 skills/mso-work-memory/scripts/wm_node.py new user-decision \
  --scope repository --description "Artifact consumers determine repository boundaries" \
  --meta rationale="소비자가 없는 artifact 는 디렉터리를 늘리지 않는다" \
  --tags artifact-stream,consumer-fit

python3 skills/mso-work-memory/scripts/wm_node.py validate agent-context/work-memory

# 기존 기록을 제자리에서 고친다(확정된 기록의 description/content 는 --allow-rewrite 필요)
python3 skills/mso-work-memory/scripts/wm_node.py edit UD-... --scope workflow --scope task --scope-note "보충 설명"

# SPARQL 질의 (pyoxigraph 우선, 없으면 rdflib)
python3 skills/mso-work-memory/scripts/wm_query.py run memory-active
python3 skills/mso-work-memory/scripts/wm_query.py run memory-for-node --param node=discovery-s-001

# 워크플로 노드 전이 기록 (v0.17): 노드가 속한 저장소의 worklog 에 남는다. 해석 실패 시 아무것도 쓰지 않는다.
python3 skills/mso-work-memory/scripts/wm_context.py cursor set ca-s-010 --repo /path/to/repository
```

### Link Related Repositories (v0.13.0)

엄브렐러 repo 루트에서 연 세션도 하위·별도 경로 MSO 저장소의 work-memory에 기록하고 커밋한다.

```bash
LINK=skills/mso-work-memory-link/scripts/wm_link.py
python3 $LINK status                      # 등록·발견된 저장소, autocommit, 훅 사본 일치, git 건강
python3 $LINK add mso ~/path/to/mso --autocommit
python3 $LINK autocommit child-repo on
python3 $LINK sync-hooks                  # 훅 사본 vs 스킬 최신판 비교(기본 dry-run, --apply 로 교체)
python3 $LINK verify

# 연관 저장소에 기록
python3 skills/mso-work-memory/scripts/wm_node.py new agent-decision --scope repository --description "..." --meta rationale=... --meta confidence=high --repo-name child-repo
```

서브모듈 중 work-memory가 있는 곳은 자동 발견되며 자동 커밋은 꺼져 있다. 켜려면 `autocommit on`으로 등록부에 항목을 만든다.
push는 하지 않고 서브모듈 포인터도 건드리지 않는다.

### Validate The Artifact Layer (v0.13.0)

```bash
# artifact registry(TTL)와 workflow Stream을 SHACL/SPARQL로 검증하고, 실제 파일이 규약에 맞는지 스캔한다
python3 skills/mso-workflow-design/scripts/validate_artifact_layer.py --root . --scan [--json out.json]

# workflow의 경로·locator 참조가 index와 registry에 매핑되는지 점검
python3 skills/mso-scaffold-design/scripts/check_artifact_index.py --root . [--suggest]

# 변형 파일의 계보: registry + workflow ABox에 artifact-lineage.rq 를 실행한다
# (skills/mso-workflow-design/references/queries/artifact-lineage.rq)
```

## Design Principles

**Provider Free.** MSO는 Claude Code, Codex, Antigravity 등 provider runtime 위에서 동작하지만 특정 provider에 종속되지 않는다.

**SSOT First.** index, workflow TTL, work-memory N-Triples처럼 수정 가능한 원본과 Mermaid/report 같은 파생 산출물을 분리한다.

**Observable Before Automated.** 자동화보다 먼저 관측 가능해야 한다. workflow topology, artifact stream, runtime memory가 보이지 않으면 자동화는 drift를 키운다.

**Consumer Fit Over File Count.** 파일을 많이 만드는 것이 생산성이 아니다. 각 artifact가 적합한 소비자를 갖는지 확인하고, 없으면 생략하거나 더 적합한 machine-native artifact로 바꾼다.

**Working System First.** 완벽한 아키텍처보다 실제로 돌아가는 시스템을 먼저 만든다. 원칙은 실행과 관측을 통해 다듬는다.

## Dependencies

```text
python>=3.10
pyyaml>=6.0
rdflib>=7.0
pyshacl>=0.31
```

시험은 python 3.11 이상 환경을 권장한다(일부 시험이 `tomllib`을 쓰고 SHACL 시험은 `pyshacl`이 필요하다). 스크립트 자체는 python 3.9에서도 동작한다.

## References

- [docs/artifact-model.md](docs/artifact-model.md)
- [docs/architecture.md](docs/architecture.md)
- [docs/getting-started.md](docs/getting-started.md)
- [docs/changelog.md](docs/changelog.md)
- [skills/mso-graph-observability/SKILL.md](skills/mso-graph-observability/SKILL.md)
- [skills/mso-workflow-design/SKILL.md](skills/mso-workflow-design/SKILL.md)
- [skills/mso-work-memory/SKILL.md](skills/mso-work-memory/SKILL.md)
- [skills/mso-work-memory-link/SKILL.md](skills/mso-work-memory-link/SKILL.md)
- [skills/mso-scaffold-design/SKILL.md](skills/mso-scaffold-design/SKILL.md)
