#!/usr/bin/env python3
"""
init.py — MSO Repository Setup CLI

사용법:
  init.py --target <path> [--name "Project Name"] [--id <project-id>]
  init.py --check <path>
  init.py --migrate <path>
  init.py --hook <path>

생성 구조:
  <target>/agent-context/
    ├── index/index.yaml          (root_offset: "../..")
    ├── workflow/
    └── work-memory/
        ├── schema.yaml
        ├── auditlog/  worklog/                       # 일별/시각별 append JSONL
        ├── track-record/                             # <type>.nt (N-Triples 정본, v0.16.0)  예: user-decision.nt
        └── insight-record/                           # <type>.nt  예: episode.nt, pattern.nt

  <target>/.gitignore  (agent-context/work-memory/.zvec/, .mso/state/ 등록)
  <target>/.claude/settings.json  (--hook 시 Claude Code hook 등록)
  <target>/.codex/hooks.json      (--hook --provider codex 시 Codex hook 등록, compatibility)
  <target>/.codex/config.toml     (--hook --provider codex 시 Codex hook 등록)
  <target>/.agents/hooks.json     (--hook --provider antigravity 시 Antigravity lifecycle hook 등록,
                                    adapter_antigravity.py 로 camelCase I/O 변환)
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import shutil
import sys
from pathlib import Path

ASSETS_DIR = Path(__file__).parent.parent / "assets"

# schema v1.4.0 (v0.16.0): track/insight/release 는 타입별 aggregate <type>.nt(N-Triples)로 저장된다.
# (auditlog/worklog 런타임 로그는 JSONL.) 이행 전 <type>.jsonl 도 읽힌다.
# 타입별 하위디렉토리를 미리 만들지 않고 부모 디렉토리만 둔다 — 파일은 첫 append
# (wm_node.py new) 시점에 생성된다. 빈 부모 디렉토리는 .gitkeep 으로 추적한다.
AGENT_CONTEXT_TREE = [
    "index",
    "workflow",
    "work-memory/auditlog",
    "work-memory/worklog",
    "work-memory/track-record",
    "work-memory/release-record",
    "work-memory/insight-record",
]

GITIGNORE_LINES = [
    "",
    "# MSO work-memory zvec index (regenerable)",
    "agent-context/work-memory/.zvec/",
    "",
    "# MSO hook runtime state (local)",
    ".mso/state/",
    "# Legacy Claude-only runtime state (v0.10.0 and earlier)",
    ".claude/state/",
]


def cmd_init(target: Path, name: str, project_id: str):
    if not target.exists():
        target.mkdir(parents=True)
        print(f"  + 프로젝트 디렉토리 생성: {target}")

    # 디렉토리 트리
    created = []
    for rel in AGENT_CONTEXT_TREE:
        p = target / "agent-context" / rel
        if not p.exists():
            p.mkdir(parents=True)
            created.append(rel)
        # work-memory 하위 빈 디렉토리는 .gitkeep 으로 git 추적 (첫 entry append 전까지).
        if rel.startswith("work-memory/") and not any(p.iterdir()):
            (p / ".gitkeep").touch()
    if created:
        print(f"  + agent-context/ 트리 생성 ({len(created)} 디렉토리)")
    else:
        print(f"  · agent-context/ 트리 (이미 존재)")

    # index.abox.ttl (정본, TTL Only). 템플릿 yaml 은 임시로 만들어 변환한 뒤 버린다.
    index_path = target / "agent-context" / "index" / "index.abox.ttl"
    if not index_path.exists():
        _write_index_ttl(index_path, name, project_id)
        print(f"  + agent-context/index/index.abox.ttl 생성 (TTL Only)")
    else:
        print(f"  · agent-context/index/index.abox.ttl (이미 존재)")

    # work-memory/schema.yaml
    schema_path = target / "agent-context" / "work-memory" / "schema.yaml"
    if not schema_path.exists():
        # mso-work-memory 스킬의 references/schema.yaml 을 복사 (있을 경우)
        wm_schema = _find_wm_schema()
        if wm_schema:
            shutil.copy(wm_schema, schema_path)
            print(f"  + work-memory/schema.yaml 복사 (mso-work-memory 표준)")
        else:
            _write_minimal_schema(schema_path)
            print(f"  + work-memory/schema.yaml 생성 (minimal — 표준 스킬 미발견)")
    else:
        print(f"  · work-memory/schema.yaml (이미 존재)")

    # .gitignore
    gi_path = target / ".gitignore"
    _ensure_gitignore(gi_path)

    print()
    print(f"✓ MSO repository setup 완료: {target}")
    print()
    print("다음 단계:")
    print("  1. scaffold 정의:  mso-scaffold-design  (index.yaml 모듈·subdir 등록)")
    print("  2. workflow 정의:  mso-workflow-design  (workflow TTL ABox 작성 / legacy YAML 마이그레이션)")
    print("  3. work-memory 사용: mso-work-memory   (entry 생성·검색·그래프)")


def _find_wm_schema() -> Path | None:
    """mso-work-memory 스킬의 references/schema.yaml 위치 탐색."""
    candidates = [
        Path.home() / ".claude" / "skills" / "mso-work-memory" / "references" / "schema.yaml",
        Path.home() / ".codex" / "skills" / "mso-work-memory" / "references" / "schema.yaml",
        Path.home() / ".agents" / "skills" / "mso-work-memory" / "references" / "schema.yaml",
        Path(__file__).parent.parent.parent / "mso-work-memory" / "references" / "schema.yaml",
    ]
    return next((p for p in candidates if p.exists()), None)


def _write_index_ttl(path: Path, name: str, project_id: str):
    """템플릿을 임시 yaml 로 만들고 mso-workflow-design 의 변환기로 index.abox.ttl 을 쓴다(빈 레지스트리)."""
    import tempfile
    sib = Path(__file__).resolve().parents[2] / "mso-workflow-design" / "scripts"
    if str(sib) not in sys.path:
        sys.path.insert(0, str(sib))
    from index_yaml_to_ttl import build  # noqa: E402
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        _write_index_template(tmp / "index.yaml", name, project_id)
        (tmp / "registry.ttl").write_text("", encoding="utf-8")
        rc = build(root=tmp, yaml_path=tmp / "index.yaml", registry=tmp / "registry.ttl", out=path, check=False)
    if rc != 0:
        raise SystemExit("index.abox.ttl 생성 실패(변환기 오류)")


def _write_index_template(path: Path, name: str, project_id: str):
    today = dt.date.today().isoformat()
    content = f"""project:
  name: "{name}"
  id: "{project_id}"
  description: "TODO: 프로젝트 한 문장 요약"
  owner: "TODO@example.com"
  updated: "{today}"
  version: "0.1.0"
  root_offset: "../.."

modules: []

root_files: []
"""
    path.write_text(content, encoding="utf-8")


def _write_minimal_schema(path: Path):
    content = """# Work-Memory JSONL 공통 스키마 (minimal — mso-work-memory 설치 후 표준으로 교체 권장)
version: "0.1.0"
required_fields:
  id: "TYPE-NNNN"
  type: "issue-note | agent-decision | alternatives-record | user-decision | trouble-shooting | episode | pattern | principle | auditlog | worklog"
  description: "본문을 펼칠지 판단하는 문구 (최대 200자)"
  content: "본문"
  tags: "list[str]"
  created_at: "ISO 8601"
types:
  issue-note: {prefix: IN, dir: track-record}
  agent-decision: {prefix: AD, dir: track-record}
  alternatives-record: {prefix: AR, dir: track-record}
  user-decision: {prefix: UD, dir: track-record}
  trouble-shooting: {prefix: TS, dir: track-record}
  episode: {prefix: EP, dir: insight-record}
  pattern: {prefix: PT, dir: insight-record}
  principle: {prefix: PR, dir: insight-record}
  auditlog: {prefix: AU, dir: auditlog}
  worklog: {prefix: WL, dir: worklog}
relation_types:
  raised: "issue/case raises decision or alternatives"
  followed-by: "next lifecycle step"
  resolved-by: "issue resolved by troubleshooting"
  references: "reference edge"
  supersedes: "newer decision replaces older decision"
  refines: "newer decision refines older decision"
type_specific:
  alternatives-record:
    metadata:
      - provided_by: "agent | user"
      - options: "list[{n, name, description, trade_off}]"
      - recommended: "int"
  user-decision:
    metadata:
      - boundary: "policy/criterion boundary id for drift tracking"
      - criterion: "decision criterion in comparable one-line form"
"""
    path.write_text(content, encoding="utf-8")


def _ensure_gitignore(path: Path):
    existing = path.read_text() if path.exists() else ""
    missing = [line for line in GITIGNORE_LINES if line and line not in existing]
    if not missing:
        print(f"  · .gitignore (이미 등록됨)")
        return
    with open(path, "a", encoding="utf-8") as f:
        if existing and not existing.endswith("\n"):
            f.write("\n")
        for line in missing:
            f.write(line + "\n")
    print(f"  + .gitignore 갱신")


def cmd_check(target: Path):
    print(f"\nChecking MSO repository setup at: {target}\n")
    missing = []
    for rel in AGENT_CONTEXT_TREE:
        p = target / "agent-context" / rel
        if not p.exists():
            missing.append(rel)

    index_dir = target / "agent-context" / "index"
    must_files = [
        ("agent-context/work-memory/schema.yaml", target / "agent-context" / "work-memory" / "schema.yaml"),
        (".gitignore", target / ".gitignore"),
    ]
    missing_files = [name for name, p in must_files if not p.exists()]
    # 정본은 index.abox.ttl (TTL Only). 레거시 index.yaml 도 허용.
    if not (index_dir / "index.abox.ttl").exists() and not (index_dir / "index.yaml").exists():
        missing_files.insert(0, "agent-context/index/index.abox.ttl")

    if not missing and not missing_files:
        print("  ✓ 표준 구조에 부합합니다.")
        return 0
    if missing:
        print("[누락 디렉토리]")
        for m in missing:
            print(f"  ✗ agent-context/{m}")
    if missing_files:
        print("\n[누락 파일]")
        for m in missing_files:
            print(f"  ✗ {m}")
    print("\n→ `init.py --target {target}` 로 부트스트랩.")
    return 1


def cmd_migrate(target: Path):
    """기존 평탄 구조(index.yaml, workflow/ 가 루트에 있는) → agent-context/ 이전."""
    flat_index = target / "index.yaml"
    flat_workflow = target / "workflow"

    print(f"\nMigrating flat structure → agent-context/ at: {target}\n")

    # 구조 부트스트랩 (이미 있어도 무방)
    cmd_init(target, "TODO", "TODO")

    ac_index = target / "agent-context" / "index" / "index.yaml"
    ac_workflow = target / "agent-context" / "workflow"

    if flat_index.exists() and not (ac_index.exists() and ac_index.stat().st_size > 200):
        # 기존 index.yaml 을 agent-context/index/ 로 이동 (덮어쓰기)
        if ac_index.exists():
            ac_index.unlink()
        flat_index.rename(ac_index)
        print(f"  ↻ index.yaml → agent-context/index/index.yaml")
        print(f"  ! 이 파일에 'root_offset: \"../..\"' 를 project: 섹션에 수동 추가하세요.")

    if flat_workflow.exists() and flat_workflow.is_dir():
        for item in flat_workflow.iterdir():
            dest = ac_workflow / item.name
            if dest.exists():
                print(f"  · workflow/{item.name} (이미 존재, skip)")
                continue
            item.rename(dest)
            print(f"  ↻ workflow/{item.name} → agent-context/workflow/{item.name}")
        try:
            flat_workflow.rmdir()
            print(f"  - 빈 workflow/ 삭제")
        except OSError:
            print(f"  ! workflow/ 비어있지 않음 (수동 정리 필요)")

    print(f"\n✓ migrate 완료. `init.py --check {target}` 로 확인.")


WORK_MEMORY_HOOK_FILES = ["auditlog.py", "commit-work-memory.sh", "work-memory-check.sh", "stop-check.sh", "release-context.sh", "workflow-context-hook.py", "standing-context-hook.py"]
SCAFFOLD_HOOK_FILES = ["scaffold-check.sh"]
# uug-context-hook.py: UUG grounding 연동 넛지 (optional). uug-grounding 이 이 머신에
# 없으면 cmd_hook 이 복사·등록 자체를 생략한다(설치 시점 게이팅) — 훅 내부에도 동일한
# no-op degrade 가 있지만(런타임 게이팅), MSO만 쓰는 사용자의 settings.json 에 죽은
# 항목을 남기지 않기 위해 이중으로 거른다. Claude와 Codex 모두
# UserPromptSubmit stdout을 컨텍스트에 주입하므로 provider 공통으로 등록한다.
UUG_CONTEXT_HOOK_FILES = ["uug-context-hook.py"]
# Antigravity 전용: camelCase I/O <-> 기존 snake_case 훅 계약 변환 어댑터.
# claude/codex 프로젝트에는 불필요하므로 provider == "antigravity" 일 때만 복사한다.
ANTIGRAVITY_ADAPTER_FILES = ["adapter_antigravity.py"]

_WORTHY_PATHS_RE = re.compile(r'WM_WORTHY_PATHS="([^"]*)"')


def _find_worthy_paths_in_text(text: str) -> str | None:
    """임의 hook 설정 텍스트에서 WM_WORTHY_PATHS 값을 회수한다."""
    match = _WORTHY_PATHS_RE.search(text)
    return match.group(1) if match else None


def _find_worthy_paths_in_hooks(hooks_section: dict) -> str | None:
    """Claude hooks 트리에서 기존 WM_WORTHY_PATHS 커스터마이징을 회수한다."""
    for event_list in hooks_section.values():
        if not isinstance(event_list, list):
            continue
        for group in event_list:
            for hook in group.get("hooks", []):
                found = _find_worthy_paths_in_text(hook.get("command", ""))
                if found:
                    return found
    return None


def cmd_hook(target: Path, worthy_paths: str | None = None, provider: str = "claude"):
    """프로젝트의 provider 설정 디렉토리에 work-memory hook 을 등록한다 (copy-form).

    기본값은 기존 Claude Code 동작을 보존한다. `--provider codex` 를 지정하면
    <target>/.codex/scripts/ 를 만들고 <target>/.codex/config.toml 에 hook 을 등록한다.
    <target>/.codex/hooks.json 도 compatibility 파일로 함께 갱신한다. `--provider
    antigravity` 를 지정하면 <target>/.agents/scripts/ 를 만들고 <target>/.agents/hooks.json
    에 Antigravity lifecycle hook(PostToolUse/Stop/PreInvocation)을 등록한다 —
    Antigravity는 camelCase I/O 계약이라 adapter_antigravity.py 를 경유해 기존
    snake_case 훅을 그대로 재사용한다 (SessionStart/UserPromptSubmit 미대응 이벤트는
    PreInvocation 을 근사로 사용 — 상세: mso-PLAN-antigravity-provider-support.md).
    절대 경로(스킬의 로컬 심볼릭 경로, init 시점 workmem 절대경로)를 커밋 대상 파일에
    박지 않으므로 다른 머신·CI·경로 이동에도 견딘다.

    WM_WORTHY_PATHS 는 --worthy-paths 로 주입한다. 미지정 재실행 시 기존 provider
    설정에서 값을 회수해 보존하고, 최초 등록이면 스크립트 기본값을 따른다.
    """
    if provider not in {"claude", "codex", "antigravity"}:
        print(f"[ERROR] 지원하지 않는 provider: {provider}")
        return 1

    # hook 스크립트 원본 위치 탐색: mso-work-memory/hooks/ (sibling skill)
    hooks_dir = _find_hooks_dir()
    if hooks_dir is None:
        print("[ERROR] mso-work-memory/hooks/ 를 찾을 수 없습니다.")
        print("  탐색 경로:")
        for p in _hook_candidates():
            print(f"    {p}")
        return 1
    scaffold_skill_dir = _find_scaffold_skill_dir()
    if scaffold_skill_dir is None:
        print("[ERROR] mso-scaffold-design/ 를 찾을 수 없습니다.")
        print("  탐색 경로:")
        for p in _scaffold_skill_candidates():
            print(f"    {p}")
        return 1

    provider_dir_name = {"claude": ".claude", "codex": ".codex", "antigravity": ".agents"}[provider]
    settings_name = "settings.json" if provider == "claude" else "hooks.json"

    # 1) hook 스크립트를 프로젝트 provider scripts/ 로 복사 (self-contained)
    scripts_dst = target / provider_dir_name / "scripts"
    scripts_dst.mkdir(parents=True, exist_ok=True)
    copied = []
    for fn in WORK_MEMORY_HOOK_FILES:
        src = hooks_dir / fn
        if src.exists():
            shutil.copy(src, scripts_dst / fn)
            (scripts_dst / fn).chmod(0o755)
            copied.append(fn)
    # release-context.sh 가 호출하는 wm_release.py (derived release view, stdlib only)
    # 도 copy-form 으로 동봉한다 — 훅은 자기 옆의 wm_release.py 를 우선 탐색한다.
    wm_release_src = hooks_dir.parent / "scripts" / "wm_release.py"
    if wm_release_src.exists():
        shutil.copy(wm_release_src, scripts_dst / "wm_release.py")
        (scripts_dst / "wm_release.py").chmod(0o755)
        copied.append("wm_release.py")
    # workflow-context-hook.py 가 호출하는 wm_context.py (context pack 검색, stdlib core)
    # 도 같은 이유로 동봉한다 — 훅은 자기 옆의 wm_context.py 를 우선 탐색한다.
    wm_context_src = hooks_dir.parent / "scripts" / "wm_context.py"
    if wm_context_src.exists():
        shutil.copy(wm_context_src, scripts_dst / "wm_context.py")
        (scripts_dst / "wm_context.py").chmod(0o755)
        copied.append("wm_context.py")
    # v0.16.0: 큐레이션 기록은 N-Triples(.nt)다. wm_context.py·wm_release.py 가 .nt 를 읽으려면 같은 디렉터리에
    # wm_store.py(stdlib)와 metadata-spec.json(타입별 metadata 명세, YAML 을 못 읽는 훅용)이 있어야 한다.
    for fn, src_dir in (("wm_store.py", "scripts"), ("metadata-spec.json", "references")):
        src = hooks_dir.parent / src_dir / fn
        if src.exists():
            shutil.copy(src, scripts_dst / fn)
            if fn.endswith(".py"):
                (scripts_dst / fn).chmod(0o755)
            copied.append(fn)
    # commit-work-memory.sh / work-memory-check.sh 가 연관 저장소(linked-repos.yaml)를 해석하는 wm_repos.py
    # 도 동봉한다 — 훅은 자기 옆의 wm_repos.py 를 먼저 찾는다.
    wm_repos_src = hooks_dir.parent / "scripts" / "wm_repos.py"
    if wm_repos_src.exists():
        shutil.copy(wm_repos_src, scripts_dst / "wm_repos.py")
        (scripts_dst / "wm_repos.py").chmod(0o755)
        copied.append("wm_repos.py")
    scaffold_hooks_dir = scaffold_skill_dir / "hooks"
    for fn in SCAFFOLD_HOOK_FILES:
        src = scaffold_hooks_dir / fn
        if src.exists():
            shutil.copy(src, scripts_dst / fn)
            (scripts_dst / fn).chmod(0o755)
            copied.append(fn)
    # uug-context-hook.py 는 uug-grounding 이 이 머신에 설치돼 있을 때만 복사·등록한다.
    # MSO만 설치하고 UUG 를 세팅하지 않은 사용자의 settings.json 에는 아예 흔적을 남기지
    # 않는다 (런타임 no-op degrade 와 별개로, 설치 시점 자체에서 거른다).
    uug_present = _find_uug_ug() is not None
    if uug_present:
        for fn in UUG_CONTEXT_HOOK_FILES:
            src = hooks_dir / fn
            if src.exists():
                shutil.copy(src, scripts_dst / fn)
                (scripts_dst / fn).chmod(0o755)
                copied.append(fn)

    # antigravity 는 camelCase I/O 계약이라 훅 자체가 아니라 어댑터를 통해 호출된다.
    if provider == "antigravity":
        for fn in ANTIGRAVITY_ADAPTER_FILES:
            src = hooks_dir / fn
            if src.exists():
                shutil.copy(src, scripts_dst / fn)
                (scripts_dst / fn).chmod(0o755)
                copied.append(fn)

    # scaffold-check.sh uses sf_node.py and its schema directory. Copy them into
    # the provider dir so project hooks do not depend on the original skill path.
    sf_src = scaffold_skill_dir / "scripts" / "sf_node.py"
    schema_src = scaffold_skill_dir / "references" / "schemas"
    if sf_src.exists():
        shutil.copy(sf_src, scripts_dst / "sf_node.py")
        (scripts_dst / "sf_node.py").chmod(0o755)
        copied.append("sf_node.py")
    # sf_node.py reads the canonical index.abox.ttl through mso-workflow-design's
    # index_ttl.py. A copied sf_node.py cannot reach the sibling skill, so the loader
    # sits next to it (python puts the script directory on sys.path).
    idx_src = scaffold_skill_dir.parent / "mso-workflow-design" / "scripts" / "index_ttl.py"
    if idx_src.exists():
        shutil.copy(idx_src, scripts_dst / "index_ttl.py")
        copied.append("index_ttl.py")
    if schema_src.exists():
        schema_dst = target / provider_dir_name / "references" / "schemas"
        if schema_dst.exists():
            shutil.rmtree(schema_dst)
        schema_dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(schema_src, schema_dst)
        copied.append("scaffold schemas")

    # 2) hook 설정 구성 — 경로는 provider project dir 상대로만 참조
    settings_path = target / provider_dir_name / settings_name
    existing: dict = {}
    codex_config_path = target / provider_dir_name / "config.toml"
    codex_config_text = ""
    if provider == "codex":
        # Codex uses config.toml as the canonical hook surface. Keep hooks.json as
        # an inert compatibility file so older project-level hooks do not run twice.
        existing = {"hooks": {}}
        if codex_config_path.exists():
            codex_config_text = codex_config_path.read_text(encoding="utf-8")
    elif settings_path.exists():
        try:
            existing = json.loads(settings_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            print(f"  ! settings.json 파싱 실패 — 백업 후 새로 작성합니다.")
            settings_path.rename(settings_path.with_suffix(".json.bak"))

    if provider == "antigravity":
        # Antigravity hooks.json 은 event 가 아니라 hook-name 으로 최상위 키를 둔다:
        # {"<hook-name>": {"PostToolUse": [...], "Stop": [...], "PreInvocation": [...]}}
        agy_section = existing.setdefault(ANTIGRAVITY_HOOK_NAME, {})
        if worthy_paths is None:
            worthy_paths = _find_worthy_paths_in_agy(agy_section)
        return _write_antigravity_hooks(
            target, provider_dir_name, settings_path, existing, agy_section,
            worthy_paths, uug_present, copied,
        )

    hooks_section = existing.setdefault("hooks", {})
    if worthy_paths is None:
        worthy_paths = (
            _find_worthy_paths_in_text(codex_config_text)
            if provider == "codex"
            else _find_worthy_paths_in_hooks(hooks_section)
        )

    if provider == "claude":
        pd = '"$CLAUDE_PROJECT_DIR"'
        workmem_env = 'WORKMEM_DIR="$CLAUDE_PROJECT_DIR/agent-context/work-memory"'
        prefix = ""
    else:
        pd = '"$PROJECT_DIR"'
        workmem_env = 'WORKMEM_DIR="$PROJECT_DIR/agent-context/work-memory"'
        prefix = 'export PROJECT_DIR="${CODEX_PROJECT_DIR:-${CLAUDE_PROJECT_DIR:-$(git rev-parse --show-toplevel 2>/dev/null || pwd)}}"; '
    worthy_env = f'WM_WORTHY_PATHS="{worthy_paths}" ' if worthy_paths else ""

    auditlog_cmd = f"{prefix}{workmem_env} python3 {pd}/{provider_dir_name}/scripts/auditlog.py"
    commit_cmd = f"{prefix}{workmem_env} bash {pd}/{provider_dir_name}/scripts/commit-work-memory.sh"
    check_cmd = f"{prefix}{worthy_env}{workmem_env} bash {pd}/{provider_dir_name}/scripts/work-memory-check.sh"
    stop_check_cmd = f"{prefix}bash {pd}/{provider_dir_name}/scripts/stop-check.sh"
    release_ctx_cmd = f"{prefix}{workmem_env} bash {pd}/{provider_dir_name}/scripts/release-context.sh"
    scaffold_cmd = f"{prefix}MSO_SCAFFOLD_TOOL={pd}/{provider_dir_name}/scripts/sf_node.py bash {pd}/{provider_dir_name}/scripts/scaffold-check.sh"
    uug_context_cmd = f"{prefix}python3 {pd}/{provider_dir_name}/scripts/uug-context-hook.py"
    workflow_ctx_cmd = f"{prefix}{workmem_env} python3 {pd}/{provider_dir_name}/scripts/workflow-context-hook.py"
    standing_ctx_cmd = f"{prefix}{workmem_env} python3 {pd}/{provider_dir_name}/scripts/standing-context-hook.py"

    # Claude 설정은 JSON, Codex 설정은 아래 managed TOML block으로 생성한다.
    if provider == "claude":
        _upsert_hook(hooks_section, "PostToolUse", "Bash|Edit|MultiEdit|Write", auditlog_cmd, "auditlog.py")
        _upsert_hook(hooks_section, "PostToolUse", "Bash|Edit|MultiEdit|Write", scaffold_cmd, "scaffold-check.sh")
        _upsert_hook(hooks_section, "Stop", None, stop_check_cmd, "stop-check.sh")
        # UUG grounding target_project ≠ 현재 레포일 때만 agent-context 위치를 넛지.
        # UserPromptSubmit stdout 은 UUG 자신의 훅이 이미 검증한 전달 경로(SKILL.md 참조).
        # uug_present 가 False 면 등록 자체를 생략 — UUG 미설치 사용자의 settings.json 에는
        # 이 훅이 존재하지 않는다.
        if uug_present:
            _upsert_hook(hooks_section, "UserPromptSubmit", None, uug_context_cmd, "uug-context-hook.py")
        # workflow-context — cursor 가 가리키는 workflow node 의 work-memory context pack 을
        # 주입한다(UD-0015). 검색 키는 사용자 발화가 아니라 workflow 실행 위치다.
        # cursor 가 없으면(=workflow 레일 밖) 무출력이라 등록해도 잡음이 없다.
        # PreToolUse 는 stdout 이 모델에 미도달이라 AR-0002 에서 기각됨.
        _upsert_hook(hooks_section, "UserPromptSubmit", None, workflow_ctx_cmd, "workflow-context-hook.py")

        # Stop / PreCompact — work-memory 변경분을 훅 안에서 커밋한다.
        # 훅 커밋은 PostToolUse 를 재트리거하지 않아 auditlog append 무한루프를 피한다.
        # worklog 는 workflow TTL node 실행 기록이므로 Stop hook 에서 자동 생성하지 않는다.
        for event, matcher in (("Stop", None), ("PreCompact", "auto")):
            _upsert_hook(hooks_section, event, matcher, commit_cmd, "commit-work-memory.sh")
        # work-memory-check 넛지 — provider 간 공통으로 확인된 SessionStart 에만 둔다.
        for matcher in ("compact", "resume"):
            _upsert_hook(hooks_section, "SessionStart", matcher, check_cmd, "work-memory-check.sh")
            _upsert_hook(hooks_section, "SessionStart", matcher, scaffold_cmd, "scaffold-check.sh")
        # release-context — 현재 릴리스(RN) derived view 를 컨텍스트로 주입.
        # 릴리스 상태는 세션 최초 시작에 가장 가치가 크므로 startup 도 포함한다.
        # RN entry 가 없는 프로젝트에서는 훅이 무출력이라 등록해도 잡음이 없다.
        for matcher in ("startup", "compact", "resume"):
            _upsert_hook(hooks_section, "SessionStart", matcher, release_ctx_cmd, "release-context.sh")
            # standing-context — 노드와 무관하게 항상 적용되는 교훈(scope 가 repository/global 인 accepted principle)을 세션 시작·압축·재개 때 주입.
            # 해당 기록이 없으면 훅은 무출력이라 등록해도 잡음이 없다.
            _upsert_hook(hooks_section, "SessionStart", matcher, standing_ctx_cmd, "standing-context-hook.py")

    settings_path.write_text(
        json.dumps(existing, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    if provider == "codex":
        _upsert_codex_config_toml(
            codex_config_path,
            auditlog_cmd=auditlog_cmd,
            commit_cmd=commit_cmd,
            check_cmd=check_cmd,
            scaffold_cmd=scaffold_cmd,
            release_ctx_cmd=release_ctx_cmd,
            workflow_ctx_cmd=workflow_ctx_cmd,
            uug_context_cmd=uug_context_cmd if uug_present else None,
            standing_ctx_cmd=standing_ctx_cmd,
        )
    print(f"  + {provider_dir_name}/scripts/ 복사: {', '.join(copied)}")
    if provider == "claude":
        uug_note = " + UserPromptSubmit uug-context-hook" if uug_present else ""
        print(f"  + .claude/settings.json 갱신 (PostToolUse auditlog/scaffold-check + Stop stop-check/commit-work-memory + PreCompact commit-work-memory + SessionStart[compact,resume] work-memory-check/scaffold-check + SessionStart[startup,compact,resume] release-context + UserPromptSubmit workflow-context{uug_note})")
        if not uug_present:
            print("  · uug-grounding 미설치 감지 — uug-context-hook(UserPromptSubmit) 등록 생략. "
                  "UUG 설치 후 이 명령을 재실행하면 자동 등록된다.")
    else:
        uug_note = " + UserPromptSubmit uug-context" if uug_present else ""
        print(f"  + .codex/config.toml 갱신 (PostToolUse auditlog/scaffold-check + Stop·PreCompact commit-work-memory + SessionStart work-memory/scaffold/release-context + UserPromptSubmit workflow-context{uug_note})")
        print(f"  + .codex/hooks.json 갱신 (empty compatibility)")
    if worthy_paths:
        print(f"    WM_WORTHY_PATHS : {worthy_paths}")
    print()
    judgment = hooks_dir.parent / "assets" / "work-memory-judgment.md"
    print(f"✓ Hook 등록 완료: {settings_path}")
    print()
    print("권장: 기록 '판단 기준'을 상시 로드되도록 아래 템플릿 블록을")
    print(f"      프로젝트의 AGENTS.md / CLAUDE.md 에 붙여넣으세요 (always-on 강제):")
    print(f"      {judgment}")
    return 0


def _hook_candidates() -> list[Path]:
    """mso-work-memory/hooks/ 탐색 후보 목록."""
    skill_root = Path(__file__).parent.parent.parent  # repository/skills/
    return [
        skill_root / "mso-work-memory" / "hooks",
        Path.home() / ".claude" / "skills" / "mso-work-memory" / "hooks",
        Path.home() / ".codex" / "skills" / "mso-work-memory" / "hooks",
        Path.home() / ".gemini" / "config" / "skills" / "mso-work-memory" / "hooks",
        Path.home() / ".gemini" / "antigravity" / "skills" / "mso-work-memory" / "hooks",
        Path.home() / ".agents" / "skills" / "mso-work-memory" / "hooks",
    ]


def _find_hooks_dir() -> Path | None:
    return next((p for p in _hook_candidates() if (p / "auditlog.py").exists()), None)


def _find_uug_ug() -> Path | None:
    """uug-grounding 의 ug.py 탐색 (전역 스킬 심링크 표준 위치). 없으면 이 머신에
    uug-grounding 이 세팅되지 않은 것으로 간주 — uug-context-hook 등록을 생략한다."""
    candidates = [
        Path.home() / ".claude" / "skills" / "uug-grounding" / "scripts" / "ug.py",
        Path.home() / ".codex" / "skills" / "uug-grounding" / "scripts" / "ug.py",
        Path.home() / ".gemini" / "config" / "skills" / "uug-grounding" / "scripts" / "ug.py",
        Path.home() / ".gemini" / "antigravity" / "skills" / "uug-grounding" / "scripts" / "ug.py",
        Path.home() / ".agents" / "skills" / "uug-grounding" / "scripts" / "ug.py",
    ]
    return next((p for p in candidates if p.exists()), None)


def _scaffold_skill_candidates() -> list[Path]:
    """mso-scaffold-design/ 탐색 후보 목록."""
    skill_root = Path(__file__).parent.parent.parent  # repository/skills/
    return [
        skill_root / "mso-scaffold-design",
        Path.home() / ".claude" / "skills" / "mso-scaffold-design",
        Path.home() / ".codex" / "skills" / "mso-scaffold-design",
        Path.home() / ".gemini" / "config" / "skills" / "mso-scaffold-design",
        Path.home() / ".gemini" / "antigravity" / "skills" / "mso-scaffold-design",
        Path.home() / ".agents" / "skills" / "mso-scaffold-design",
    ]


def _find_scaffold_skill_dir() -> Path | None:
    return next((p for p in _scaffold_skill_candidates() if (p / "scripts" / "sf_node.py").exists()), None)


def _upsert_hook(hooks: dict, event: str, matcher: str | None, command: str, marker: str):
    """hooks dict 에 event/matcher/command 를 추가한다. 이미 marker 가 있으면 update."""
    event_list: list = hooks.setdefault(event, [])

    # matcher 가 일치하는 기존 항목 탐색
    target_group = None
    for group in event_list:
        if matcher is None or group.get("matcher") == matcher:
            target_group = group
            break

    if target_group is None:
        target_group = {"hooks": []}
        if matcher is not None:
            target_group["matcher"] = matcher
        event_list.append(target_group)

    inner: list = target_group.setdefault("hooks", [])

    # marker 로 기존 항목 업데이트 또는 신규 추가
    for h in inner:
        if marker in h.get("command", ""):
            h["command"] = command
            return
    inner.append({"type": "command", "command": command})


# Antigravity 는 hooks.json 최상위를 event 가 아니라 hook-name 으로 키잉한다:
# {"<hook-name>": {"PostToolUse": [...], "Stop": [...], "PreInvocation": [...]}}
# PostToolUse 는 Claude/Codex 와 같은 matcher+hooks 그룹 구조라 _upsert_hook 을 그대로
# 재사용한다. Stop/PreInvocation/PostInvocation 은 matcher 가 무시되고 handler 객체가
# event 배열에 바로 들어가는 flat 구조라 별도 helper 가 필요하다.
# (antigravity.google/docs/hooks/, 확인: 2026-08-28)
ANTIGRAVITY_HOOK_NAME = "mso-work-memory"
ANTIGRAVITY_TOOL_MATCHER = "run_command|write_file|edit_file|write_to_file|replace_file_content|multi_replace_file_content"


def _upsert_flat_hook(section: dict, event: str, command: str, marker: str):
    """Stop/PreInvocation 처럼 matcher 없이 handler 가 event 배열에 바로 들어가는
    Antigravity 이벤트에 command 를 추가한다. marker 로 기존 항목을 update."""
    handlers: list = section.setdefault(event, [])
    for h in handlers:
        if marker in h.get("command", ""):
            h["command"] = command
            return
    handlers.append({"type": "command", "command": command})


def _collect_agy_commands(section: dict) -> list[str]:
    out = []
    for event_list in section.values():
        if not isinstance(event_list, list):
            continue
        for item in event_list:
            if not isinstance(item, dict):
                continue
            if "hooks" in item:
                out.extend(h.get("command", "") for h in item.get("hooks", []))
            else:
                out.append(item.get("command", ""))
    return out


def _find_worthy_paths_in_agy(section: dict) -> str | None:
    """기존 antigravity hooks.json hook-name 섹션에서 WM_WORTHY_PATHS 값을 회수한다."""
    for cmd in _collect_agy_commands(section):
        found = _find_worthy_paths_in_text(cmd)
        if found:
            return found
    return None


def _write_antigravity_hooks(
    target: Path,
    provider_dir_name: str,
    settings_path: Path,
    existing: dict,
    agy_section: dict,
    worthy_paths: str | None,
    uug_present: bool,
    copied: list[str],
) -> int:
    """.agents/hooks.json 을 구성한다.

    Antigravity 에는 UserPromptSubmit/PreCompact 에 대응하는 이벤트가
    없다 — 대신 PreInvocation(모델 호출 직전, 매 턴)을 두 모드로 나눠 근사한다:
      session 모드 (invocationNum == 0 에서만 실행) : work-memory-check, release-context, standing-context-hook
      turn 모드    (매 invocation 마다 실행)         : workflow-context-hook, uug-context-hook
    또한 Antigravity 공식 규격상 hook 프로세스의 working directory 는 hooks.json 이 놓인
    디렉터리(.agents/)로 설정되므로 `[ -d .agents ] || cd ..; ` 프리픽스로 워크스페이스 루트에서도,
    .agents/ 에서도 동일하게 실행되도록 보장한다.
    adapter_antigravity.py 가 이 모드 게이팅과 camelCase 변환을 담당한다.
    """
    sd = f"{provider_dir_name}/scripts"
    adapter = f"{sd}/adapter_antigravity.py"
    worthy_env = f'WM_WORTHY_PATHS="{worthy_paths}" ' if worthy_paths else ""

    def wrap(mode: str, script: str, extra_env: str = "") -> str:
        return f"[ -d .agents ] || cd ..; {extra_env}python3 {adapter} {mode} -- {sd}/{script}"

    auditlog_cmd = wrap("posttooluse", "auditlog.py")
    scaffold_cmd = wrap("posttooluse", "scaffold-check.sh", f"MSO_SCAFFOLD_TOOL={sd}/sf_node.py ")
    stop_check_cmd = wrap("stop", "stop-check.sh")
    commit_cmd = wrap("stop", "commit-work-memory.sh")
    check_cmd = wrap("session", "work-memory-check.sh", worthy_env)
    release_ctx_cmd = wrap("session", "release-context.sh")
    standing_ctx_cmd = wrap("session", "standing-context-hook.py")
    workflow_ctx_cmd = wrap("turn", "workflow-context-hook.py")
    uug_context_cmd = wrap("turn", "uug-context-hook.py")

    _upsert_hook(agy_section, "PostToolUse", ANTIGRAVITY_TOOL_MATCHER, auditlog_cmd, "auditlog.py")
    _upsert_hook(agy_section, "PostToolUse", ANTIGRAVITY_TOOL_MATCHER, scaffold_cmd, "scaffold-check.sh")
    _upsert_flat_hook(agy_section, "Stop", stop_check_cmd, "stop-check.sh")
    _upsert_flat_hook(agy_section, "Stop", commit_cmd, "commit-work-memory.sh")
    _upsert_flat_hook(agy_section, "PreInvocation", check_cmd, "work-memory-check.sh")
    _upsert_flat_hook(agy_section, "PreInvocation", release_ctx_cmd, "release-context.sh")
    _upsert_flat_hook(agy_section, "PreInvocation", standing_ctx_cmd, "standing-context-hook.py")
    _upsert_flat_hook(agy_section, "PreInvocation", workflow_ctx_cmd, "workflow-context-hook.py")
    if uug_present:
        _upsert_flat_hook(agy_section, "PreInvocation", uug_context_cmd, "uug-context-hook.py")

    settings_path.write_text(
        json.dumps(existing, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print(f"  + {provider_dir_name}/scripts/ 복사: {', '.join(copied)}")
    uug_note = " + uug-context(turn)" if uug_present else ""
    print(f"  + .agents/hooks.json 갱신 (PostToolUse auditlog/scaffold-check + "
          f"Stop stop-check/commit-work-memory + PreInvocation[session] work-memory-check/"
          f"release-context/standing-context + PreInvocation[turn] workflow-context{uug_note})")
    if not uug_present:
        print("  · uug-grounding 미설치 감지 — uug-context-hook(PreInvocation turn) 등록 생략.")
    if worthy_paths:
        print(f"    WM_WORTHY_PATHS : {worthy_paths}")
    print()
    print(f"✓ Hook 등록 완료: {settings_path}")
    return 0


def _toml_literal(value: str) -> str:
    """Return a TOML literal string. Commands generated here do not contain single quotes."""
    if "'" in value:
        return json.dumps(value, ensure_ascii=False)
    return f"'{value}'"


def _ensure_codex_hooks_feature(text: str) -> str:
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if line.strip() == "[features]":
            j = i + 1
            while j < len(lines) and not lines[j].lstrip().startswith("["):
                if re.match(r"^\s*hooks\s*=", lines[j]):
                    indent = lines[j][: len(lines[j]) - len(lines[j].lstrip())]
                    lines[j] = f"{indent}hooks = true"
                    return "\n".join(lines) + ("\n" if text.endswith("\n") else "")
                j += 1
            lines.insert(i + 1, "hooks = true")
            return "\n".join(lines) + ("\n" if text.endswith("\n") else "")
    prefix = "[features]\nhooks = true\n\n"
    return prefix + text


def _upsert_codex_config_toml(
    config_path: Path,
    auditlog_cmd: str,
    commit_cmd: str,
    check_cmd: str,
    scaffold_cmd: str,
    release_ctx_cmd: str,
    workflow_ctx_cmd: str,
    uug_context_cmd: str | None,
    standing_ctx_cmd: str | None = None,
):
    """Add a managed MSO hook block to .codex/config.toml."""
    standing_block = (f"""
[[hooks.SessionStart.hooks]]
type = "command"
command = {_toml_literal(standing_ctx_cmd)}
statusMessage = "Loading MSO standing principles"
""" if standing_ctx_cmd else "")
    config_path.parent.mkdir(parents=True, exist_ok=True)
    text = config_path.read_text(encoding="utf-8") if config_path.exists() else ""
    text = _remove_managed_block(text, "MSO_WORK_MEMORY_HOOKS")
    text = _ensure_codex_hooks_feature(text)
    if text and not text.endswith("\n"):
        text += "\n"
    if text and not text.endswith("\n\n"):
        text += "\n"

    block = f"""# BEGIN MSO_WORK_MEMORY_HOOKS
# Managed by mso-repository-setup scripts/init.py --hook --provider codex.
[[hooks.PostToolUse]]
matcher = "^(Bash|apply_patch)$"

[[hooks.PostToolUse.hooks]]
type = "command"
command = {_toml_literal(auditlog_cmd)}
statusMessage = "Recording MSO audit log"

[[hooks.PostToolUse.hooks]]
type = "command"
command = {_toml_literal(scaffold_cmd)}
statusMessage = "Checking MSO scaffold inventory"

[[hooks.Stop]]

[[hooks.Stop.hooks]]
type = "command"
command = {_toml_literal(commit_cmd)}
statusMessage = "Committing MSO work-memory"

[[hooks.PreCompact]]
matcher = "auto"

[[hooks.PreCompact.hooks]]
type = "command"
command = {_toml_literal(commit_cmd)}
statusMessage = "Committing MSO work-memory before compaction"

[[hooks.SessionStart]]
matcher = "compact"

[[hooks.SessionStart.hooks]]
type = "command"
command = {_toml_literal(check_cmd)}
statusMessage = "Checking MSO work-memory reminders"

[[hooks.SessionStart.hooks]]
type = "command"
command = {_toml_literal(scaffold_cmd)}
statusMessage = "Checking MSO scaffold inventory"

[[hooks.SessionStart.hooks]]
type = "command"
command = {_toml_literal(release_ctx_cmd)}
statusMessage = "Loading MSO release context"
{standing_block}
[[hooks.SessionStart]]
matcher = "resume"

[[hooks.SessionStart.hooks]]
type = "command"
command = {_toml_literal(check_cmd)}
statusMessage = "Checking MSO work-memory reminders"

[[hooks.SessionStart.hooks]]
type = "command"
command = {_toml_literal(scaffold_cmd)}
statusMessage = "Checking MSO scaffold inventory"

[[hooks.SessionStart.hooks]]
type = "command"
command = {_toml_literal(release_ctx_cmd)}
statusMessage = "Loading MSO release context"
{standing_block}
[[hooks.SessionStart]]
matcher = "startup"

[[hooks.SessionStart.hooks]]
type = "command"
command = {_toml_literal(release_ctx_cmd)}
statusMessage = "Loading MSO release context"
{standing_block}
[[hooks.UserPromptSubmit]]

[[hooks.UserPromptSubmit.hooks]]
type = "command"
command = {_toml_literal(workflow_ctx_cmd)}
statusMessage = "Loading MSO workflow context"
"""
    if uug_context_cmd:
        block += f"""
[[hooks.UserPromptSubmit.hooks]]
type = "command"
command = {_toml_literal(uug_context_cmd)}
statusMessage = "Grounding MSO target project"
"""
    block += """
# END MSO_WORK_MEMORY_HOOKS
"""
    config_path.write_text(text + block, encoding="utf-8")


def _remove_managed_block(text: str, name: str) -> str:
    start = f"# BEGIN {name}"
    end = f"# END {name}"
    if start not in text:
        return text
    before, rest = text.split(start, 1)
    if end not in rest:
        return before.rstrip() + "\n"
    _, after = rest.split(end, 1)
    return (before.rstrip() + "\n\n" + after.lstrip()).rstrip() + "\n"


def main():
    parser = argparse.ArgumentParser(description="MSO Repository Setup", formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    g = parser.add_mutually_exclusive_group(required=True)
    g.add_argument("--target", help="새 프로젝트 init")
    g.add_argument("--check", help="기존 구조 점검")
    g.add_argument("--migrate", help="평탄 구조 → agent-context/ 이전")
    g.add_argument("--hook", help="provider 설정 디렉토리에 work-memory hook 복사·등록 (copy-form)")
    parser.add_argument("--name", default="TODO Project", help="프로젝트 표시 이름")
    parser.add_argument("--id", default="TODO-project-id", dest="project_id", help="프로젝트 id")
    parser.add_argument("--provider", choices=("claude", "codex", "antigravity"), default="claude",
                        help="--hook 대상 provider. 기본값 claude 는 기존 동작을 보존한다.")
    parser.add_argument("--worthy-paths", dest="worthy_paths", default=None,
                        help="--hook 시 WM_WORTHY_PATHS 주입 (공백 구분 경로 목록). "
                             "예: \"scripts config .github/workflows .claude README.md\"")

    args = parser.parse_args()
    if args.target:
        cmd_init(Path(args.target).resolve(), args.name, args.project_id)
    elif args.check:
        sys.exit(cmd_check(Path(args.check).resolve()))
    elif args.migrate:
        cmd_migrate(Path(args.migrate).resolve())
    elif args.hook:
        sys.exit(cmd_hook(Path(args.hook).resolve(), args.worthy_paths, args.provider))


if __name__ == "__main__":
    main()
