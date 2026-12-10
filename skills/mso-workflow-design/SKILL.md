---
name: mso-workflow-design
description: >
  Repository Scaffolding(directory/reference/convention) 위에서 워크플로우를
  규정한다. mso-scaffold-design이 정의한 디렉토리 구조(index.yaml)를 입력으로
  받아, 그 위에서 동작하는 step·decision·group 노드를 선언한다. 정본(SSOT-of-record)은
  TTL ABox 이다. YAML 은 신규 작성/역생성 대상이 아니라 legacy migration input 으로만
  허용한다.
  MOTIF 패턴(Workflow/Step/Decision/Eval/Deliverable/Dependencies/Success Criteria/
  Key Decisions)으로 일관성을 강제하고, 노드 단위 스키마(references/schemas/)와
  TTL ABox와 graph observability 툴로 validate·observe를 지원한다. Mermaid 자동 시각화는
  관측성을 위한 후순위 산출물이다. 다음 상황에서 사용한다:
  (1) scaffold가 정의된 모듈에 워크플로우 규정 추가,
  (2) 기존 워크플로우의 step/decision 노드 추가·수정,
  (3) Discovery→Development→Testing 표준 흐름 정의,
  (4) user/agent decision subject 명시,
  (5) 모듈 간 dependencies 선언.
metadata:
  version: "0.14.5"
---

# MSO Workflow Design v2

**Primary**: Repository Scaffolding 위에 workflow, artifact stream, eval의 **node/edge shape**를 TTL ABox로 규정한다. **정본(SSOT-of-record)은 TTL ABox** 이다. YAML 은 legacy migration input 으로만 허용하며, TTL→YAML 역생성 경로는 제공하지 않는다.

> **v0.7.0 Repository Graph (edge-first)**: 정본 어휘가 Rail/Stream 온톨로지로 재설계됐다 —
> `Repository Graph = Execution Graph(Control Plane, wf:Rail) + Artifact Stream Graph(Data Plane, wf:Stream)`.
> `wf:Execution ⊃ Task|Decision|Eval` + `hasSubject`(self|human|model|system|workflow) + hand_off
> (`delegates_to`/`escalates_to` — HITL은 escalates_to→Decision(human) rail) + Start/End Terminal +
> `measures`(WorkflowGraph closure 측정) + Property Chain(`consumed_by ∘ produces_to = evidence_of`) +
> Provenance(§6/§7) + Trust 계산(`trust_v07.py`, 저장 금지).
> 어휘 SSOT는 [references/schemas/v07/](references/schemas/v07/) — `schemas_to_tbox.py`가 TBox/SHACL을 생성한다.
> 신규 워크플로는 v0.7 어휘로 작성한다. 기존 v0.6 ABox는 `scripts/migrate_abox_v06_to_v07.py`로
> 변환하고, `validate_abox.py`가 두 어휘를 파일 단위 자동 감지해 검증하며, 관측은 v0.7 native
> 렌더러(observe_v07)가 담당한다. 아래 본문의 v0.6 어휘 서술은 legacy 호환 대상이다.

**Secondary**: `mso-graph-observability`가 읽을 수 있도록 `wf:Workflow`/`wf:Step`/`wf:Decision`/`wf:Eval`, `wf:directory`, `wf:targetArtifact`, `wf:orderTarget`, `wf:orderArtifact`의 구조 정합성을 점검한다.

> **워크플로 층위 어휘 (3층)**: `global`(전 프로젝트/엄브렐라 루트) = **UUG 영역**. MSO 는 한
> 프로젝트 안에서 **root-workflow**(프로젝트 루트, 모듈 조율) + **sub-workflow**(모듈·lifecycle 단위)
> 만 다룬다. 과거 `global-workflow-template.yaml`은 legacy migration template으로만 취급한다.

> **확장 네임스페이스 (`x_*`)**: MSO 구조를 baseline 으로 쓰는 소비자(예: MSM)는 도메인 필드를
> top-level `x_<consumer>:` 키에 둔다(OpenAPI `x-` 패턴). wf_node·wf_to_ttl 은 `x_*`/`x-*` 최상위
> 키를 **workflow 가 아닌 확장으로 무시**한다 → 한 워크플로가 MSO 구조 검증을 통과하면서 소비자
> 실행 메타(예: MSM `x_msm`: inputs/outputs/runtime/governance)를 함께 실을 수 있다.

## Abstraction Principle

이 스킬은 **구조적 검증**과 **decision subject taxonomy** 만 강제한다. 네이밍 패턴·동사 어휘·workflow 이름·directory role 어휘 등은 **프로젝트 영역**.

| 스킬이 강제하는 것 | 프로젝트가 정의하는 것 |
|----------------|------------------|
| `type ∈ {step, decision, eval, group}` | `id` 네이밍 패턴 (예: `{abbr}-s-{NNN}`) |
| 노드 id unique, label 존재 | 모듈 약어 매핑 (acp/sdm/…) |
| `decision_subject ∈ {user, agent}` | label 동사 어휘 (분석/생성/검증 …) |
| `branches.on` routing case 존재 | workflow id 어휘 (discovery/development/testing …) |
| agent decision → branch case/criteria 명시 | `directories.role` 어휘 (input/output/reference/…) |
| status ∈ {completed, active, pending} | `success_criteria` 강제 여부·개수 |
| `directories[].path` 존재 | `owner` 형식 (이메일/팀명/…) |

> 프로젝트별 컨벤션은 [assets/conventions-example.md](assets/conventions-example.md) 를 복사·수정해 `docs/` 또는 `CLAUDE.md` 에 둔다.

## v0.5.0 Design Lenses: Slot-Filling Conversation

Repository workflow를 design 할 때 이 스킬은 세 관점을 동시에 본다. 각 관점은 TTL graph shape requirements의 slot group이다. slot이 비어 있으면 에이전트는 임의로 채우지 않고, 필요한 질문을 던져 conversation으로 slot-filling을 유도한다.

| Lens | Shape requirement slots | Slot-filling 질문 |
|------|-------------------------|------------------|
| **Agentic Workflow** | `wf:Workflow`, `wf:Step`, `wf:Decision`, `wf:Eval`, `wf:next`, `wf:hasBranch` | 어떤 agentic task가 실행되고, 어떤 순서·분기·평가로 진행되는가? |
| **Artifact Supply Chain** | `wf:directory`, `wf:dirPath`, `wf:dirRole`, `wf:deliverables`, artifact type/index locator | 각 task가 어떤 artifact를 소비·생산하며, 그 artifact의 consumer와 repository 위치는 무엇인가? |
| **Eval Gate** | `wf:Eval`, `wf:targetArtifact`, `wf:criteria`, `wf:oracle`, `wf:oracleType`, `wf:orderTarget`, `wf:orderArtifact` | 어떤 산출물을 누가 어떤 기준으로 평가하고, 평가 결과가 어떤 step/report로 이어지는가? |

운영 원칙:

1. 세 lens 중 하나라도 핵심 slot이 비어 있으면 topology가 안정적이라고 보지 않는다.
2. 질문은 slot 단위로 한다. 예: “이 artifact의 consumer는 누구인가?”, “eval 실패 시 어느 step으로 돌아가는가?”
3. 사용자가 답한 내용은 TTL ABox의 node/edge로 기록하고, 관측 결과는 `mso-graph-observability`로 재생성한다.
4. 대화는 설계 보조 수단이고, 최종 정본은 TTL ABox다.
5. work-memory의 `IN/TS/AD/UD/EP/PT/PR` entry는 workflow 업데이트 evidence로 사용한다. 반복 실패·결정 drift·artifact consumer 누락이 보이면 Markdown graph가 아니라 TTL ABox를 수정하고 관측 뷰를 재생성한다.

## Cross-Reference: mso-scaffold-design ↔ mso-workflow-design

두 스킬은 **양방향 의존** 관계다.

| 스킬 | 책임 | 산출물 |
|------|------|--------|
| **mso-scaffold-design** | Repository 구조(directory/reference/convention) 규정 | `index.yaml` (정본) |
| **mso-workflow-design** | scaffold 위 동작 시퀀스 규정 | `workflow/*.abox.ttl` |

### 의존 규칙

1. **workflow TTL ABox의 `wf:dirPath`** 는 scaffold(`index.yaml`)에 등록된 디렉토리만 참조한다.
   - workflow 작성 시 새 경로가 필요하면 **scaffold(index.yaml)에 먼저 등록**.
2. **scaffold(index.yaml) 수정** 시 — 디렉토리 rename·삭제·이동이 발생하면 workflow TTL의 `wf:dirPath`를 영향 분석한다.
3. legacy YAML을 import할 때만 `migrate_workflows_to_ttl.py`를 사용한다. import와 검증이 끝난 legacy YAML은 제거하고, 이후 신규 변경은 TTL에서 한다.

> 한쪽 수정이 일어나면 다른 쪽 검토가 필수다.

## SSOT 원칙 (TTL-first)

> **TTL ABox(`*.abox.ttl`)가 SSOT-of-record 다. YAML 은 legacy migration input, md/mermaid 는 시각화 산출물이다.**
>
> 3층 위상: **TTL ABox**(정본·커밋 대상) → **md/mermaid**(시각화·읽기 전용). YAML은 이 흐름 바깥의 일회성 import 입력이다.
>
> - **편집**: 신규 workflow 변경은 TTL ABox에서 한다.
> - **마이그레이션 (YAML → TTL)**: 기존 YAML이 남아 있을 때만 `migrate_workflows_to_ttl.py`로 sibling `.abox.ttl`을 생성한다. 생성된 TTL 검증이 끝나면 legacy YAML은 제거한다.
> - **역생성 금지**: TTL → YAML 생성기는 제공하지 않는다. YAML을 되살리면 SSOT 경계가 다시 흔들린다.
> - **관측 재생성**: `mso-graph-observability`로 repository topology와 workflow별 sub-graph를 재생성한다.
>
> ⚠️ md/YAML 을 정본처럼 직접 손대지 않는다 — 변경은 정본 `.abox.ttl`로 흐른다.

## Core Workflow

### Step 1. Scaffold

프로젝트 루트에 workflow SSOT 디렉토리 생성:

```bash
mkdir -p agent-context/workflow
```

신규 workflow는 `agent-context/workflow/workflow-<slug>.abox.ttl`로 작성한다. 기존 YAML이 남아 있는 repository만 migration script로 TTL ABox를 만들고, 검증 후 YAML을 제거한다.

### Step 2. Define (MOTIF 패턴 적용)

각 workflow TTL ABox는 7개 필수 MOTIF를 RDF instance로 표현한다:

| Motif | Required Fields |
|-------|----------------|
| Workflow Structure | 하나 이상의 workflow/sub-workflow (id 어휘는 프로젝트 — MSO 권장: discovery/development/testing) |
| Step Definition | `type: step` — `id`, `label`, `status`, `directories` (optional), `deliverables` |
| **Decision Gate** | **`type: decision` — process branch/진행 판단. 단일 `Decision` class에 `decision_subject` property(user/agent)로 판단 주체를 표현** |
| **Eval Gate** | **`type: eval` — 산출물 측정·평가·검증 게이트. `oracle_type` ∈ {user/agent/metric}, `criteria` 필수. feedback loop의 drift 개입점. legacy YAML의 `type: validation`/`type: oracle`은 import 시 `wf:Eval`로 투영** |
| Deliverable Taxonomy | `type`, `location`, `status` |
| Dependencies | `requires` (입력), `provides` (출력) |
| Success Criteria | 측정 가능한 기준 (강제 개수는 프로젝트 컨벤션) |
| Key Decisions | `decision`, `rationale`, `status` |

#### Decision vs Eval

| 항목 | `decision` | `eval` |
|------|----------|----------|
| 의미 | 선택/판단/라우팅/process branch | 산출물 측정/평가/검증 권위 |
| 필수 필드 | `decision_subject`, `branches[].on` | `oracle_type`, `criteria` |
| 역할 | process branch subject. 후보 선택, 승인 여부, 라우팅 판단 | user/agent/metric eval gate. 산출물 검증은 `oracle_type=metric` + `harness` |
| loop 통제 | `decision_subject=user`인 HITL 루프와 criteria가 붙은 agent Decision은 process loop 제어점. 산출물 검증 루프의 제어점은 Eval | feedback/evolve loop의 개입점 |

`decision_subject=agent`인 decision은 사람이 매번 승인하지 않으므로 판단 기준을 property로 남긴다. 우선순위는 `decision_criteria` → `threshold` → `pass_criteria` → `success_criteria`이며, 관측 그래프에서는 branch edge label에 조건으로 표시한다. HITL/HITLFE/HOTL/HOOTL은 node property가 아니라, 경로 안에 user decision 또는 user eval이 있는지로 파생하는 repository 운영 분류다.

여러 후보 artifact 중 하나를 고르거나 재생산 여부를 판단하는 경우는 `Eval`이 아니라 `decision_subject=user` 또는 `decision_subject=agent`인 `Decision`이다. `Decision`은 선택과 판단, 라우팅을 담당한다. 산출물의 품질·정합·수용 가능성·스키마 적합성처럼 산출물을 측정/평가/검증하는 경우는 `Eval`이다. `Eval`은 NLU engine process, evaluator, corpus 품질, 배포 가능성처럼 대상 artifact/process 자체의 품질·정합성을 판정할 때 사용한다. 이때 `[[process]]`/`[[processing artifact]]`는 workflow control node가 아니라 tool use를 가리키는 artifact-like target으로 다룬다.

TTL 모델링 가이드: tool 위임은 실행 노드의 `wf:usesTool`로 선언하고, DB는 가능하면 table 단위 artifact(`table:<name>` 또는 sqlite locator `path.db#table`)로 노출한다. `consumes`/`produces`는 1개로 제한하지 않는다 — 예를 들어 NLU engine tool은 `labels` table을 읽고 쓰면서 다른 table도 소비할 수 있다. tool 내부 스크립트는 artifact가 아니라 구현이므로 `implementation`/`tool_internal`/`internal` role로 둔다.

> **렌더링 규칙 소유권**: 위 선언들이 Mermaid에서 어떤 edge/shape로 그려지는지(`measured_by`/`delegates_to`/tool 중심 stream 등)는 `mso-graph-observability` SKILL.md가 단일 소유한다. 이 스킬은 TTL 어휘의 의미만 규정한다.

#### Eval 필수 패턴: `artifact -.-> eval --target--> workflow; eval --on:fail--> task --evolves--> workflow; eval --on:pass--> end`

Eval 노드는 반드시 평가 대상 workflow(`wf:target`), 측정 대상 artifact(`wf:targetArtifact`), `on=fail` 개선 task, `on=pass` terminal branch를 선언해야 한다. 결과 report artifact가 있으면 `wf:orderArtifact`로 별도 선언한다.

| 방향 | TTL 프로퍼티 | 의미 |
|------|------------|------|
| **measured_by** | `wf:Eval.wf:targetArtifact` 또는 target tool의 produced artifact | artifact/tool 산출물이 어떤 Eval에 의해 측정되는지 표시. plain artifact locator는 Eval의 target workflow 안에 있는 `Task`/`Decision` 노드가 `wf:produces`/`wf:deliverables`/output directory로 생산한 artifact여야 한다. |
| **target** | `wf:Eval.wf:target` | Eval이 평가 대상으로 삼는 `wf:Workflow` |
| **target** | `wf:Step.wf:targetArtifact`가 tool일 때 | Eval이 요청한 개선 task가 수정·조정 대상으로 삼는 tool/process |
| **on: fail / on: pass** | `wf:Eval.wf:hasBranch/wf:on`, `wf:Eval.wf:hasBranch/wf:gotoNode` | fail branch는 downstream remediation/optimization Task로, pass branch는 terminal end로 진행 |
| **evolves** | downstream `wf:Task.wf:evolves` | Eval 결과를 반영해 개선되는 대상 `wf:Workflow`이며, 해당 Eval의 `wf:target`과 일치해야 함 |
| **delegates_to** | non-Eval node의 `wf:usesTool` | agentTask가 위임하는 tool/capability |
| **report** | `wf:orderArtifact` | 평가 결과 report/manifest artifact |

SHACL shape가 `Eval`의 `wf:target`, `wf:targetArtifact`, `Eval --on:fail--> Task --evolves--> target Workflow`, `Eval --on:pass--> end`, `Eval` 직접 `wf:next` 금지를 강제한다. Eval target은 자기 자신이 속한 workflow가 될 수 없고, measured artifact는 target workflow의 `Task`/`Decision`이 생산한 artifact여야 한다. Decision은 `wf:hasBranch` 2개 이상이 필수이며, branch와 같은 방향의 `wf:next` 중복은 금지한다.

이 검증 스택 전체는 `scripts/validate_abox.py`가 TTL ABox를 직접 파싱해 실행한다. 소비 프로젝트는 [hooks/workflow-check.sh](hooks/workflow-check.sh)를 `.claude/scripts/`(또는 `.codex/scripts/`)로 복사해 PostToolUse hook으로 등록하면 `.abox.ttl` 저장 시 자동 실행된다 — 검증(설계 게이트)이 먼저 돌고, 통과 시 `observe_graph.py --root .`가 observability 산출물을 재생성한다(투영 전용). hook 등록 절차는 `mso-repository-setup` init 을 따른다.

**Slot-filling Eval**: `wf:hasSlot` + `wf:EntitySlot` 을 선언하면 slot-filling 방식으로 동작한다. 모든 슬롯(`slotFilled=true`)이 충족될 때 `wf:orderArtifact`를 생성하고 `orderTarget` step에 전달한다. 이 경우 `orderArtifact`도 필수다.

```ttl
# 예시 — slot-filling eval
<wf:node/my-d-001> a wf:Eval, wf:Node ;
    wf:label "문서 선별 게이트" ;
    wf:oracle "human reviewer" ;
    wf:oracleType "user" ;
    wf:evaluator "owner@example.com" ;
    wf:targetArtifact "data/labeling.db#labels" ; # DB table artifact
    wf:orderTarget "my-s-007" ;                 # requests_revision 수신 step
    wf:orderArtifact "01.raw-data/manifest.csv" ;
    wf:hasSlot <wf:node/my-d-001_slot_cluster_a>,
               <wf:node/my-d-001_slot_quality> ;
    wf:threshold "ALL hasSlot[*].slotFilled == true" ;
    wf:onFail "my-s-005" .                      # 재수집 경로

<wf:node/my-d-001_slot_cluster_a> a wf:EntitySlot ;
    wf:slotName "cluster_a" ;
    wf:slotConstraint "selected_docs >= 5" ;
    wf:slotFilled false .
```

**공급망 주의**: `orderTarget` step이 eval의 `orderArtifact`를 소비하려면 해당 step의 `wf:directory` 에 `dirRole=input` 으로 선언해야 공급망 뷰에서 연결이 보인다. eval의 `wf:orderTarget`만 선언하면 제어 흐름은 맞지만 artifact stream이 끊겨 보인다.

**bypass 방지**: eval 하위 step(corpus 정리, QA 생성 등)이 eval 이전 artifact(`raw-data/`)를 직접 소비하면 eval을 우회하는 `next` 엣지가 공급망에서 자동 추론된다. eval 이후에만 실행돼야 하는 step은 eval의 `orderArtifact`를 input으로 추가해 의존 관계를 명시한다.

#### Artifact Directory Node 필수 구조

`wf:directory` 노드는 `wf:dirPath`와 `wf:dirRole`이 반드시 있어야 한다. `validate_abox.py`가 강제한다.

| 프로퍼티 | 필수 | 유효값 |
|---------|------|--------|
| `wf:dirPath` | ✅ | 상대 경로 또는 파일 경로 |
| `wf:dirRole` | ✅ | 프로젝트 자유 어휘. 기본: `input` \| `output` \| `input_output` \| `reference` \| `instruction`; 내부 구현: `implementation` \| `tool_internal` \| `internal` |
| `wf:dirNote` | 선택 | cross-workflow 의존·보안·TTL 힌트 등 자유 텍스트 |
| `wf:artifactType` | 선택 | `knowledge_store` \| `event_store` \| `local_database` \| `table` \| `tool` \| `document` \| `media` |

```ttl
# 예시 — input directory
<wf:node/my-s-001_dir_data__in> wf:dirPath "01.data/" ;
    wf:dirRole "input" ;
    wf:dirNote "cross-workflow input: eval-pipeline(ep-s-005) 생성물." .

# 예시 — output directory
<wf:node/my-s-002_dir_reports__out> wf:dirPath "03.reports/" ;
    wf:dirRole "output" .
```

`artifact_type`은 directory bnode 또는 `wf:Artifact` 노드에 `wf:artifactType`으로 **TTL에 직접 선언할 수 있다** (v0.6.7). 우선순위는 TTL 명시값 > index(`data_registry`) 명시값 > 관측기 추론(`dirPath` 확장자·경로 휴리스틱) 순이다. 의미 분류의 정본은 이 스킬(TBox)이 소유하고, 관측기 추론은 미선언 시 fallback일 뿐이다.

```ttl
# 예시 — artifact_type 명시 선언
<wf:node/my-s-003_dir_db__out> wf:dirPath "data/labeling.db" ;
    wf:dirRole "output" ;
    wf:artifactType "local_database" .
```

#### Event Node 필수 구조

스케줄러·webhook·수동 실행 같은 workflow 진입점은 `wf:Event`로 TTL ABox에 명시한다. 관측기는 `.github/workflows`나 `index.yaml`을 보고 스케줄러를 추론하지 않고, 선언된 `wf:Event`를 그대로 렌더링한다.

```ttl
<wf:node/my-e-001> a wf:Event, wf:Node ;
    wf:label "정기 실행 스케줄러" ;
    wf:eventKind "scheduler" ;
    wf:source ".github/workflows/weekly.yml" ;
    wf:status "active" ;
    wf:next <wf:node/my-s-001> .
```

`Event`는 실행 `Task`가 아니므로 `wf:Task` 타입을 붙이지 않는다.

#### Decision Node 필수 구조

`wf:Decision` 노드는 `wf:hasBranch`를 **2개 이상** 선언해야 한다. 단일 경로라면 `step`으로 대체한다. `validate_abox.py`가 강제한다. branch target과 같은 `wf:next`를 동시에 두면 관측 그래프에서 `on:<case>`와 `next`가 같은 방향으로 중복되므로 금지한다.

```ttl
<wf:node/my-d-001> a wf:Decision, wf:Node ;
    wf:label "품질 게이트" ;
    wf:decisionSubject "user" ;
    wf:owner "owner@example.com" ;
    wf:hasBranch <wf:node/my-d-001_branch_approved_my-s-010>,
                 <wf:node/my-d-001_branch_rejected_my-s-005> .

<wf:node/my-d-001_branch_approved_my-s-010> a wf:Branch ;
    wf:on "approved" ; wf:goto "my-s-010" .

<wf:node/my-d-001_branch_rejected_my-s-005> a wf:Branch ;
    wf:on "rejected" ; wf:goto "my-s-005" .
```

### Artifact 층 (TTL registry, v0.10 additive)

workflow 의 Execution 이 소비·생산하는 artifact 를 TTL 로 정의하고 SHACL/SPARQL 로 검증한다. YAML 레지스트리는 두지 않는다.

**두 층: 개념과 규약 버전.**
- **개념**(`wf:RegisteredArtifact`, 안정된 IRI `art:<name>`)은 정체성이다: description(`rdfs:comment`), `wf:hasArtifactType`, `wf:consumerType`, `wf:inModule`, `wf:artifactInstruction`(선택). workflow 의 Stream 은 개념 IRI 를 가리키므로 규약이 바뀌어도 workflow 는 그대로다.
- **규약 버전**(`wf:ArtifactConvention`, `art:<name>_cN`)은 `wf:directoryTemplate`, `wf:namingConvention`, `wf:fileFormat` 각각 정확히 하나와 변수(`wf:hasParam`), 메타데이터 스키마(`wf:hasMetadata`), 유효 구간(`wf:validFrom` 포함, `wf:validUntil` 제외), `wf:supersededBy`, `wf:changeKind`, `wf:migrationNote` 를 가진다. 규약은 정확히 한 개념(`wf:hasConvention`)에 속한다.
- 규약이 바뀌면 개념은 그대로 두고 **새 규약 버전**을 만든다. 이전 것에 `validUntil` 과 `supersededBy` 를 붙인다. 같은 개념의 규약은 유효 구간이 겹치면 Violation, 서로 다른 개념의 규약이 세 요소가 같으면 Violation 이다.
- **규약 불변**: git HEAD 에 이미 커밋된 규약의 세 요소를 바꾸거나 규약을 지우면 검증기가 Violation 으로 잡는다(바꾸려면 새 규약 + supersededBy). 오타 수정처럼 규약 밖의 변경은 영향이 없다. `--no-history-check` 로 끌 수 있다.
- **변형 파일은 별도 artifact**다. `main.md` → `main_v1.md` → `main_v2.pass1.md` 는 Execution 이 소비하고 생산하는 서로 다른 artifact 이고, 그 계보는 workflow 의 Stream 이 맡는다.

```turtle
art:publishedReport a wf:Artifact, wf:RegisteredArtifact ;
    rdfs:comment "발행된 리포트 본문"@ko ;
    wf:hasArtifactType wf:Document ; wf:consumerType wf:Hybrid ; wf:inModule "reports" ;
    wf:hasConvention art:publishedReport_c1, art:publishedReport_c2 .
art:publishedReport_c1 a wf:ArtifactConvention ;                        # 2026-06 이전: 필수 메타 없음
    wf:directoryTemplate "reports/published/[month]/[date]_[slug]/" ; wf:namingConvention "main" ; wf:fileFormat "md" ;
    wf:validUntil "2026-06-01"^^xsd:date ; wf:supersededBy art:publishedReport_c2 ; wf:changeKind "metadataChange" ;
    wf:hasParam [ wf:paramName "month" ; wf:paramType wf:MonthYm ], [ wf:paramName "date" ; wf:paramType wf:DateYmd ], [ wf:paramName "slug" ; wf:paramType wf:Slug ] .
art:publishedReport_c2 a wf:ArtifactConvention ;                        # 2026-06 이후: title, date, status 필수
    wf:validFrom "2026-06-01"^^xsd:date ; ... wf:hasMetadata [ a wf:MetadataField ; wf:fieldName "title" ; wf:fieldType "string" ; wf:fieldRequired true ] .
```

- **템플릿**: 변수는 `[name]`. 정규식이 아니라 템플릿이라 agent 가 이름을 **만들 수** 있고, 검증기가 정규식으로 컴파일해 **검사**한다. 같은 변수는 두 템플릿에서 같은 값(역참조)이다. 변수는 `wf:hasParam` 으로 선언하고 형식은 `wf:paramType`(DateYmd, MonthYm, Slug, ProjectId, Hash, Integer, AnyToken) 또는 `wf:paramRegex` 중 정확히 하나다. 선언 없는 `[변수]` 는 Violation.
- **consumerType**: `Machine`(agent 친화) | `Hybrid` | `Human`(사람 친화) 중 정확히 하나. 유형(`wf:hasArtifactType`: KnowledgeStore, EventStore, LocalDatabase, Tool = Machine / Table, Document = Hybrid / Media = Human)의 audience 는 기본값이다. 소비 Execution 의 `hasSubject` 와 교차 점검한다.
- **producer/consumer 는 저장하지 않고 Stream 에서 도출**한다. 소비하는데 생산자가 없으면 Violation(`wf:externalSource true` 면제), 생산하는데 소비자가 없으면 Violation(사람이 소비하면 `hasSubject human` Execution 으로). 어떤 Stream 도 쓰지 않는 등록 artifact 와 미등록 artifact 를 가리키는 Stream 은 Warning.
- **계보 조회**: `references/queries/artifact-lineage.rq` 를 registry 와 workflow ABox 를 합친 그래프에 실행하면 "어떤 artifact 가 어떤 Execution 을 거쳐 어떤 artifact 가 되는가"를 얻는다. 소비 프로젝트가 `main → main_vN → published` 같은 단계를 workflow 로 정의하면 이 질의로 계보를 얻는다. 여러 단계의 영향·원인은 `wf_resolve.py impact`/`cause`(아래 '노드·워크플로 해석')를 쓴다.
- **어휘 위치**: `references/tbox/workflow-artifact-layer-tbox.ttl`(손 유지, `workflow-tbox-v07.ttl` 은 GENERATED 라 건드리지 않는다), `references/shapes/workflow-artifact-layer-shapes.ttl`. registry 는 `agent-context/index/*.abox.ttl` 전체의 합집합(파일 분할·이동 자유, 같은 IRI 를 다르게 정의하면 Violation; `validate_artifact_layer.py --registry` 는 여러 번 지정 가능), IRI 는 `https://mso.dev/id/<project>/artifact/<name>`.

```bash
python scripts/validate_artifact_layer.py --root . [--scan] [--json out.json] [--strict]   # rdflib, pyshacl 필요
```

`--scan` 은 registry 전체 기준으로 파일을 분류한다. 파일의 **항목 날짜**(템플릿의 date 또는 month 변수, 없으면 경로의 첫 날짜)로 유효한 규약을 골라 검사한다. 규약에 맞으면 **분류됨**, 규약 경로는 맞지만 유효 구간 밖이면 **기간 밖**, 어느 규약에도 안 맞으면 미분류다. 미분류는 날짜가 마지막으로 끝난 규약의 `validUntil` 이전이면 `legacy`, 날짜를 못 읽으면 `undated`, 그 외는 **현행 미분류**(정의되지 않은 파일 종류이거나 규약 이탈, 형태별 목록을 보고 판단)다. 필수 메타데이터는 **적용 규약 기준 누락**과 **현행 규약 대비 갭**(옛 규약 항목이 현행 스키마를 못 채운 정도, 마이그레이션 규모)으로 나눠 센다. 디렉토리가 변수로 시작하면 탐색 시작점이 없어 건너뛴다. 디렉토리 층(index.yaml)과는 `wf:inModule` 과 템플릿 접두부로만 교차 점검한다.

### 패턴에서 draft workflow 만들기 (pattern_to_workflow_draft.py)

work-memory 의 pattern(PT)이 에피소드 2개 이상으로 일반화돼 있고 본문이 번호 매긴 절차("1. ... 2. ...")이면, 결정론적으로 순차 Task 체인 ABox 초안을 만든다. 모델을 부르지 않는다.

```bash
python scripts/pattern_to_workflow_draft.py --pattern PT-0001 [--root .] [--workmem DIR] [--min-episodes 2] [--dry-run]
```

- 산출물: `<workflow-dir>/drafts/workflow-pt-NNNN.abox.ttl`, 항상 `wf:status "draft"`. `drafts/` 는 활성 workflow 로 관측되지 않는다.
- 검증/게이트 성격 단계는 `wf:description` 에 "Gate candidates" 로만 적는다. Decision, 분기 rail, artifact stream 은 사람이 설계한다.
- 승격(정식 workflow 로 이동)은 **사용자 승인 후 수동**이다. workflow topology 변경 규칙을 따른다.
- 종료 코드: 0 생성, 2 패턴 없음 또는 절차 아님, 3 근거 에피소드 부족.

### 다중 Workflow 패턴 (Repo당 N개 workflow)

하나의 레포에 여러 workflow 가 공존할 수 있다. (예: 정책 사이클, 데이터 파이프라인, 평가, 릴리즈, lifecycle 등)

**명명 컨벤션**:
```
agent-context/workflow/
├── workflow-lifecycle.abox.ttl
├── workflow-policy-cycle.abox.ttl
├── workflow-data-pipeline.abox.ttl
├── workflow-evaluation.abox.ttl
└── workflow-release.abox.ttl
```

→ 패턴: `workflow-<slug>.abox.ttl`

각 workflow scope는 workflow/node URI에 포함한다. 예: `wf:workflow/lifecycle/discovery`, `wf:node/lifecycle/lc-s-010`.

**legacy YAML 일괄 마이그레이션**:
```bash
python skills/mso-workflow-design/scripts/migrate_workflows_to_ttl.py agent-context/workflow
python skills/mso-workflow-design/scripts/migrate_workflows_to_ttl.py agent-context/workflow --check
```

legacy YAML 내부의 `phases`→`workflows`, `type: validation`→`type: eval` 정리는 별도 마이그레이션 스크립트로 선행한다:

```bash
python skills/mso-workflow-design/scripts/migrate_phases_to_workflows.py agent-context/workflow --apply
```

각 workflow TTL ABox는 독립 그래프로 관측되며, repository 전체 graph와 workflow별 sub-graph가 `mso-graph-observability`에서 생성된다.
마이그레이션 검증이 끝난 legacy YAML은 repository workflow topology에 남기지 않는다.

### 계층 참조 (Monorepo/Subrepo 패턴)

대형 워크플로우는 root → sub workflow 로 분리할 수 있다. lifecycle 단계도 sub workflow 이며, 계층은 `wf:has_subWorkflow` 하나로 표현한다.

TTL ABox에서는 `wf:has_subWorkflow` 직접 edge로 계층 참조를 표현한다. legacy YAML의 `phase.workflows[]`는 migration compatibility로 읽되 정본 생성물에는 `wf:WorkflowRef`를 만들지 않는다.

**규칙**:
- `ref` 는 legacy migration provenance 또는 외부 sub workflow 파일 참조로 남길 수 있다.
- `module` 이 있으면 scaffold `module:{module}.path` 와 sub 파일의 `module.id`를 cross-check 한다.
- `ref` 의 anchor (`#...`) 는 sub 파일의 workflow/group id 와 일치해야 함.
- 계층 depth 상한 **3** (root + 2단계). 순환 차단.
- node id 는 **계층 전역 unique**.

상세 정의 및 예제:
- [references/yaml-schema.md](references/yaml-schema.md) — legacy YAML migration input 문법 스펙
- [references/motif-patterns.md](references/motif-patterns.md) — 전체 MOTIF 패턴
- [references/gate-levels.md](references/gate-levels.md) — user/agent decision subject와 파생 intervention level 분류
- [references/workflow-patterns.md](references/workflow-patterns.md) — Workflow Pattern (Local File Versioning, Git Versioning, Work-Memory Feedback Update)

> **MOTIF vs Pattern**: MOTIF는 `id`, `decision_subject` 같은 **필드 구조**가 고정된 단위.
> Pattern은 Local File Versioning처럼 **사이클 형태**는 같지만 edit 단계 내용이 모듈마다 다른 더 큰 단위.

### Step 3. Validate (필수)

**TTL ABox(정본) 검증** — `scripts/validate_abox.py`가 SSOT를 직접 파싱해 검증한다:

```bash
python skills/mso-workflow-design/scripts/validate_abox.py agent-context/workflow
python skills/mso-workflow-design/scripts/validate_abox.py path/to/one.abox.ttl --json
python skills/mso-workflow-design/scripts/validate_abox.py agent-context/workflow --strict  # warning도 실패로
```

검사 항목: ① SHACL 로컬 shape ② uncontrolled feedback loop ③ Eval targetArtifact 정합 ④ directory `dirPath`/`dirRole` 필수 ⑤ Step multi-outgoing(→ Decision 모델링) 경고 ⑥ legacy YAML 잔존 경고 ⑦ IRI lint(ASCII/공백, case-folded IRI 충돌, 인스턴스 IRI 타입 접두사·세그먼트 표기). ④~⑦은 SSOT 거버넌스 판정으로 이 스킬이 소유하며, `mso-graph-observability`는 판정 없이 리포트 렌더만 한다. IRI lint(⑦)는 v0.6/v0.7 파일 전체에 공통 적용되며, 위반 시 SHACL과 동급으로 `ok=False` 처리된다.

**legacy YAML 검증** — migration 입력에만 사용:

```bash
python skills/mso-workflow-design/scripts/wf_node.py validate path/to/workflow.yaml
python skills/mso-workflow-design/scripts/wf_to_ttl.py validate path/to/workflow.yaml
```

검증 실패 시 다음 단계로 진행할 수 없다.

### Step 3-B. Graph Validation — TTL TBox/ABox + SHACL/Feedback Loop Control

워크플로 구조를 **DL TBox/ABox** 로 형식화한다(intent 쪽 `intent_taxonomy.ttl`=TBox /
`instances/intents.ttl`=ABox 와 동일 패턴·네임스페이스 계열 `mso.dev/ontology/`).

| 층위 | 파일 | 역할 |
|------|------|------|
| **schema (SSOT)** | [references/schemas/*.yaml](references/schemas/) | 노드 구조의 단일 진실원. 아래 TBox·SHACL 은 여기서 **생성**된다. |
| **TBox** (타입, 생성물) | [references/tbox/workflow-tbox.ttl](references/tbox/workflow-tbox.ttl) | 클래스 계층(Workflow/Node⊃Step·Decision·Eval·Group, Module/Milestone) + property domain/range + 통제어휘(decision subject skos). |
| **제약** (생성물) | [references/shapes/workflow-shapes.ttl](references/shapes/workflow-shapes.ttl) | SHACL — 카디널리티·enum·required_when 조건부·range-class. ABox↔TBox 정합 게이트. |
| **ABox** (인스턴스, **SSOT-of-record**) | 프로젝트별 workflow (`a wf:Workflow` …) `*.abox.ttl` | 실제 워크플로 정본. 신규 변경은 TTL에서 직접 수행한다. **커밋 대상은 이 파일.** |

> **schemas = SSOT, TBox/SHACL = 생성물**: `schemas/*.yaml` 의 `required`/`type`/`enum`/
> `required_when` 등을 `scripts/schemas_to_tbox.py` 가 TBox+SHACL 로
> 변환한다(손 동기화 없음, drift 0). TTL 두 파일은 **직접 편집 금지** — schema 수정 후 재생성.
> ```bash
> python scripts/schemas_to_tbox.py          # 재생성
> python scripts/schemas_to_tbox.py --check  # schemas↔TTL drift 가드 (CI/테스트)
> ```
> 생성 못 하는 것(산문 invariant, branch.on routing case 의미, 교차-스킬)은
> wf_to_ttl.py SPARQL + 수작업으로 분리 유지. schema 없는 root 개념(Module/
> Milestone/directory/workflow hierarchy)은 생성기 내 `_GRAPH_OVERLAY` 에 명시.

> **전환 상태(2026-06-27, TTL-only 확립)**: TTL ABox = SSOT-of-record. YAML은 legacy migration input으로만 허용하며, migration 검증 후 제거한다. TTL→YAML 역생성기는 제거했고, 관측/운영은 TTL graph를 직접 읽는다.

```bash
# 레거시 일괄 마이그레이션: workflow YAML → sibling *.abox.ttl
python migrate_workflows_to_ttl.py agent-context/workflow
python migrate_workflows_to_ttl.py agent-context/workflow --check  # CI drift gate
```

> **방향 (TTL-only)**: TTL ABox 가 SSOT-of-record. `wf_to_ttl.py`는 migration backend로만 남는다. 일반 운영자는 `migrate_workflows_to_ttl.py`를 사용하고, migration 이후에는 TTL만 수정한다.

검증은 두 엔진으로 분담한다. 순환 자체는 금지하지 않는다. 다만 산출물이 재귀적으로 소비되는 loop 안에 `eval`, `user decision`, 또는 criteria-bearing `agent decision` 제어점이 없으면 uncontrolled feedback loop로 본다. `decision` gate는 선택/판단/라우팅을 제어하고, 산출물 품질·정합·수용 가능성의 측정/평가/검증은 `eval` gate가 담당한다:

| 검사 | 엔진 | 잡는 것 |
|------|------|--------|
| **로컬/정합 shape** | pyshacl (추론 off) | status·decision_subject enum, eval=oracle_type+criteria, decision=decision_subject, label 존재, hasNode/has_subWorkflow/next/gotoNode/criticalDep/milestoneOf **range-class**(dangling ref 포함) |
| **Feedback loop control** | SHACL-SPARQL + rdflib SPARQL | `wf:next`/`wf:gotoNode` 순환 중 `wf:Eval`, `decisionSubject=user` Decision, 또는 deterministic criteria(`decisionCriteria`/`threshold`/`passCriteria`/`harness`)가 있는 Decision gate가 없는 loop를 오류로 판정. |
| **교차-스킬**(`--index`) | SPARQL containment join (`STRSTARTS`) | `directories[].path` 가 scaffold(index) 모듈 fs 루트의 자손인지 — 미등록 경로는 warning. scaffold 해소는 `wf_node._resolve_scaffold` **재사용**(중복 로직 안 만듦). 기존 wf_node 내장 사본은 2단계에서 제거 대상. |

| 노드 속성 핵심 | 의미 |
|---|---|
| `wf:label` | 서술격 — '무엇인지'. directive 아님 |
| `wf:instruction` | **지시격** — 실행 주체가 '이걸 하라'는 명령 본문. **Step 필수**(없으면 비실행 노드) |
| `wf:directory` | step 의 directories[] (blank node: `wf:dirRole`+`wf:dirPath`). dirPath = 교차-스킬 멤버십 대상 |

**자기-검증 배선**: legacy YAML migration 단계에서는 metric Eval 노드에서 `harness: wf_shape_validator`
(= `python wf_to_ttl.py validate <this.yaml>`)로 가리킬 수 있다. TTL-only 운영 단계에서는 graph observability와 TTL validation harness로 대체한다.

> RDF 어휘: `wf: <https://mso.dev/ontology/workflow#>` — 클래스/property 전수는 TBox 참조.

### Step 4. Visualize (Optional, 후순위)

> 시각화는 관측성 산출물이다. 정본은 TTL ABox이며, 마크다운/Mermaid는 단순 변환물.
> 워크플로우 규정·검증이 완료된 후에만 의미가 있다.

기본 관측은 `mso-graph-observability`가 담당한다:

```bash
python skills/mso-graph-observability/scripts/observe_graph.py --root .
```

생성되는 핵심 산출물:
- `workflow-topology.md` — repository 전체 workflow graph. workflow/module/milestone 수준의 topology를 보여주며, 내부 node 실행 흐름은 workflow별 sub-graph에서만 펼친다.
- `workflow-subgraph-index.md` — workflow scope별 sub-graph 인덱스
- `workflow-subgraphs/<scope>.md` — 특정 workflow 하나만 보는 Mermaid sub-graph
- `workflow-ssot-report.md` — legacy YAML 잔존 여부, 제거 후보, migration blocker 보고

`workflow_to_markdown.py`와 `workflow_to_mermaid.py`는 legacy YAML compatibility tooling이다. 신규 관측 경로에서는 사용하지 않는다.

## Oracle Graph — self-improvement stratification (v0.6.0)

workflow self-improvement loop 의 자기참조를 **edge 종류로 base/oracle 을 갈라** 막는다. skill = sub-workflow 이므로 workflow 를 개선하는 `evolves` 가 자기 자신으로 되돌아오면 순환이 된다 — 이를 SHACL 로 금지한다.

### 모델

- 레이어는 노드 type 이 아니라 **edge** 로 구분한다.
  - **base(수단)**: `delegatesTo`(task→workflow 실행), `consumes`/`produces`(공급망), `check`(artifact→task)
  - **oracle(대상)**: `exercises`(평가 목적 실행, 대상 불변), `evolves`(개선). `evolves`는 Eval 이후 Task가 대상 workflow를 개선한다는 edge다.
  - **경계**: `measured_by`(artifact/result→eval)
- 계층은 `workflow --has_subWorkflow--> workflow` (대칭: oracle-workflow = sub-workflow 의 meta-workflow). `has_subWorkflow` 형제는 disjoint(트리 파티션).

### YAML 표기

```yaml
workflow:
  id: oracle-wf
  exercises: target-wf    # 평가 목적 실행 (대상 불변)
workflows:
  - id: oracle-subworkflow
    name: Oracle Subworkflow
    status: active
    steps:
      - type: eval
        id: e-001
        target_artifact: generated/output.md
        oracle_type: metric
        criteria: ["quality gate passed"]
      - type: step
        id: s-002
        instruction: 평가 결과를 대상 workflow에 반영한다
        evolves: target-wf
    workflows:            # has_subWorkflow 로 resolve (module 기준)
      - { ref: "sub.yaml#workflow-id", module: sub-wf }
```

`node.evolves`/`workflow.exercises` 는 `wf:workflow/<id>` URI 로, `workflows[].workflows[].module` 은 `has_subWorkflow` edge 로 emit 된다. legacy `phases[].workflows[]`는 migration compatibility로만 읽는다.

### SHACL Invariant (자동 검출)

- **EvolvesSelfShape** — `C evolves C`(자기 evolve) 금지.
- **EvolvesStratificationShape** — `C evolves W` 인데 C·W 가 `has_subWorkflow*` 로 연결(조상/자손)되면 위반. oracle-workflow 와 대상은 **disjoint(C∩W=∅)** 여야 한다.
- **SubWorkflowPartitionShape** — 한 workflow 의 부모는 최대 1개(형제·oracle disjoint).

run-time 에서는 `evolves` 를 control plane 이 gate 한다(agent 는 제안만, 확정은 oracle 권위). 관측은 `mso-graph-observability` 의 `oracle-graph.md`(edge-필터 view). 상세: `planning/mso-v0.6.0-SPEC-oracle-graph.md`.

## Legacy YAML Migration 주의사항

### Nested list with dict 금지
```yaml
# Bad — YAML 파싱 오류
deliverables:
  - engine.py:
    - Metric: Faithfulness

# Good — 평면 string으로
deliverables:
  - "engine.py (Faithfulness metric)"
```

### Module ID 일관성
디렉토리명 = `module.id` = workflow scope prefix.
예: `04.vendor-x/` 디렉토리 → `id: 04.vendor-x` → `workflow-04.vendor-x.abox.ttl`

### Dependencies는 모듈 ID로 참조
```yaml
dependencies:
  - requires: 상담 데이터 분석 결과
    source: 01.ingestion
    status: ready
  - provides: 라우팅 정책
    consumers: [04.vendor-x]
```

## 검증 체크리스트

**Scaffold 정합성 (먼저 확인)**
- [ ] `wf:dirPath`/`wf:targetArtifact`/`wf:orderArtifact` 에 쓴 경로가 `index.yaml` 또는 `data_registry`에 등록되어 있는가
- [ ] scaffold가 최근 변경됐다면 영향 받은 workflow TTL을 재검증했는가

**Workflow 구조 (스킬이 검증)**
- [ ] 각 노드에 `type` ∈ {step, decision, eval, group} 명시
- [ ] 각 노드에 `id` 명시 (워크플로우 **계층 전역** unique)
- [ ] 각 노드에 `label` 명시
- [ ] 분기·판단 지점은 `type: decision` 노드로 분리
- [ ] 선택/판단/라우팅 지점은 `type: decision`, `decision_subject`, `branches`로 분리
- [ ] 산출물 측정·평가·검증과 개선 루프는 `type: eval`, `oracle_type`, `criteria`, `target`, `target_artifact`, fail/pass branch로 분리
- [ ] 각 decision 에 `decision_subject` ∈ {user, agent} 명시
- [ ] user decision → `owner`/`description`에 운영자가 선택할 branch/진행 판단 항목 명시 (권장)
- [ ] agent decision → `decision_criteria` 또는 `threshold`로 판단 기준 명시 (권장)
- [ ] 각 metric eval 에 `harness` (runner 식별자), `criteria` 명시
- [ ] `branches[].on` 이 stable routing case 로 명시됨
- [ ] workflow 에 `status` ∈ {completed, active, pending}

**계층 참조 (스킬이 검증)**
- [ ] `workflow.workflows[]` 항목에 `ref` 명시
- [ ] `ref` 의 file path 가 scaffold module path 의 자손 (cross-skill, `--scaffold` 옵션으로 확인)
- [ ] `ref` 의 anchor (`#...`) 가 sub 파일의 workflow/group id 와 일치
- [ ] 계층 depth ≤ 3, 순환 참조 없음
- [ ] 동일 harness runner id 가 여러 eval 노드에 등장 시 의도 확인 (WARN)

**프로젝트 컨벤션 (프로젝트가 정의·검증)**
- [ ] `id` 네이밍 패턴 (예: `{module-abbr}-s-{NNN}`)
- [ ] label 동사 어휘 일관성
- [ ] workflow id 어휘 (discovery/development/testing 등)
- [ ] `directories.role` 어휘 (input/output/reference/instruction 등)
- [ ] `success_criteria` 강제 workflow·개수
- [ ] dependencies·key_decisions 필수성

## Node Schema & Tool (wf_node.py)

노드 유형별 YAML 스키마 파일과 이를 읽는 CLI 툴.

### 스키마 파일 (`references/schemas/`)

| 파일 | 대상 노드 | 핵심 정의 |
|------|---------|---------|
| `step.schema.yaml` | `type: step` | 필수 필드 + structural invariants |
| `decision.schema.yaml` | `type: decision` | decision_subject(user/agent), routing case, `description` |
| `group.schema.yaml` | `type: group` | 필수 필드, steps 중첩 |

### wf_node.py 사용법

```bash
# 스키마 조회
# legacy YAML import 전 검증
python wf_node.py validate path/to/workflow.yaml
python wf_node.py validate path/to/workflow.yaml --scaffold path/to/index.yaml

# legacy YAML → TTL ABox import
python migrate_workflows_to_ttl.py agent-context/workflow
python migrate_workflows_to_ttl.py agent-context/workflow --check
```

> `--id` 의 네이밍 패턴은 프로젝트 컨벤션 영역. 스킬은 unique·존재 여부만 검증한다.

`wf_node.py scaffold`는 legacy YAML migration 보조용으로만 사용한다. 신규 workflow 생성은 TTL ABox로 한다.

## 의존성

```
pyyaml>=6.0
rdflib>=7.0      # TTL graph parsing + feedback-loop SPARQL 검증
pyshacl>=0.31    # migration gate 로컬 shape/feedback-loop 검증
```

## 참고 자료

- **TTL ABox 검증기 (SSOT 게이트)**: [scripts/validate_abox.py](scripts/validate_abox.py)
- **PostToolUse hook 자산**: [hooks/workflow-check.sh](hooks/workflow-check.sh) — validate → observe 순서로 실행
- **legacy YAML migration input 스펙**: [references/yaml-schema.md](references/yaml-schema.md)
- **MOTIF 패턴 상세**: [references/motif-patterns.md](references/motif-patterns.md)
- **Intervention Levels (derived HITL/HITLFE/HOTL/HOOTL)**: [references/gate-levels.md](references/gate-levels.md)
- **Workflow Patterns**: [references/workflow-patterns.md](references/workflow-patterns.md)
- **마이그레이션 스크립트 (YAML → TTL SSOT)**: [scripts/migrate_workflows_to_ttl.py](scripts/migrate_workflows_to_ttl.py)
- **관측 스킬**: `mso-graph-observability` — repository topology + workflow별 sub-graph 생성
- **legacy root-workflow 템플릿**: [assets/root-workflow-template.yaml](assets/root-workflow-template.yaml)
- **legacy 모듈 템플릿**: [assets/module-workflow-template-00.yaml](assets/module-workflow-template-00.yaml)

## 노드·워크플로 해석 (`wf_resolve.py`)

호출자(예: UUG)가 `라벨 → IRI` 까지만 알고, 그 IRI 가 무엇인지는 이 리졸버가 답한다. 저장소 워크플로 ABox
(`agent-context/workflow/**/*.abox.ttl`, v0.6 `hasNode`·`Step` 과 v0.7 `inWorkflow`·`Execution`·`Edge` 모두)를
읽기 전용으로 해석한다. 구분은 클래스 이름이 아니라 존재하는 `rdf:type` 으로 한다.

```
python3 scripts/wf_resolve.py resolve --repo <저장소> --iri <IRI> [--step N] [--format json|brief]
python3 scripts/wf_resolve.py list  --repo <저장소>
python3 scripts/wf_resolve.py find  --repo <저장소> <label 일부>
python3 scripts/wf_resolve.py check --repo <저장소> --iri <IRI> ...   # 해석 안 되면 종료 코드 1
python3 scripts/wf_resolve.py impact --repo <저장소> --iri <Artifact IRI> [--format json|brief]  # 오류 전파 범위
python3 scripts/wf_resolve.py cause  --repo <저장소> --iri <Artifact IRI> [--format json|brief]  # 원인 역추적
```

- **오류 전파 (`impact`·`cause`, pyoxigraph 필요)**: `references/queries/stream-projection.rq` 가 정본 Stream(과 Rail
  `reads`·`measured_by`, v0.6 `consumes`·`produces`)을 술어 트리플로 메모리 투영하고, `artifact-impact.rq`·
  `artifact-root-cause.rq` 가 그 위에서 `(wf:consumed_by/wf:produces_to|wf:evidence_of)+` 로 여러 단계를 따라간다.
  Stream 과 Rail 이 `wf:from`/`wf:to` 를 같이 써서 투영 없이 경로를 걸면 제어 흐름으로 새기 때문이다. 정본
  `.abox.ttl` 만 읽고 추론기·`.inferred.ttl` 은 필요 없다. 단위는 Execution 이다(입력 하나만 틀려도 그 Execution 의
  모든 출력을 영향으로 본다). `cause` 는 생산자가 없는 상류를 원천(`origin`)으로 표시하고 주체는 `wf:hasSubject`
  (없으면 self)·`wf:subjectDetail`, 산출물은 `wf:author` 로 보인다. IRI 가 그래프에 없으면 종료 코드 1.

- 종류: `workflow` | `execution-task` | `decision` | `eval` | `event`. 절차 문구는 `wf:instruction` →
  `wf:description` → `wf:decisionCriteria` 순으로 고른다.
- 워크플로는 흐름 순서(`wf:next`, 분기 `gotoNode`, `wf:Edge` 의 from→to)의 단계 목록과 첫 단계를 주고,
  나머지 단계는 `--step N` 으로 펼친다(요약 우선, 필요할 때 펼침: `wm_context.py` 의 점진적 주입과 같은 원칙).
- `wm_context.py node --ttl` 의 `node_fields_from_ttl` 은 v0.6 한 파일만 읽는다. v0.7 ABox 를 다루려면 이 리졸버를 쓰도록 이전하는 것이 후속 과제다.

