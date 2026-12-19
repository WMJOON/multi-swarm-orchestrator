#!/usr/bin/env python3
"""wm_exec.py — 워크플로 실행 이력 기록 (MSO v0.19.0, 기록 시점 B).

정본: <work-memory>/execution/<type>.nt  (N-Triples aggregate, wm_store 로 append. UD-01a28f6b580d)
  execution-step  EX-<12 hex>  설계 노드 하나를 실행한 기록. finish 때 한 번만 쓴다.
  workflow-run    WR-<12 hex>  워크플로 한 번의 실행. run-finish 때 한 번만 쓴다.
  run-evaluation  EV-<12 hex>  run 의 대표 평가 1건(H-07). 늦게 와도 run 을 고치지 않고 이 기록을 더한다.
정본이 아닌 상태: <work-memory>/execution/pending.json — 시작했지만 끝나지 않은 run·step.
  끝나지 않은 step 은 기록 누락률을 재는 근거라 지우지 않는다(`pending` 으로 본다).

실행 기록은 설계 노드(wf:Execution)의 개체가 아니다(D-29). 워크플로·노드는 workflow ABox 의 IRI 로 가리킨다.
이 스크립트는 wm_node validate·optimizer 의 대상 디렉터리를 바꾸지 않는다. 검증은 `wm_exec.py validate` 로 한다.

사용:
  wm_exec.py run-start   --workflow IRI --version V [--description T]
  wm_exec.py step-start  --run WR --node IRI --subject S [--method M] [--resource-id R] [--resource-version V]
                         [--task-type T] [--context-ref C] [--retry-of EX] [--used EX ...]
  wm_exec.py step-finish EX [--exit-code N]
  wm_exec.py run-finish  WR [--alarm-count N] [--human-intervention true|false]
  wm_exec.py evaluate    WR --status success|failure --independent true|false --ref R --evaluator AGENT
                         [--method M] [--first-error-node IRI] [--detected-node IRI] [--failure-type T]
  wm_exec.py pending
  wm_exec.py validate
공통 옵션: --workmem DIR (기본 ./agent-context/work-memory 또는 $WORKMEM_DIR)
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wm_metadata  # noqa: E402
import wm_store  # noqa: E402

EXEC_DIR = "execution"
TYPES = {"execution-step": "EX", "workflow-run": "WR", "run-evaluation": "EV"}
ID_WIDTH = 12


class ExecError(Exception):
    pass


# ── 경로·시각·id ───────────────────────────────────────────────────────────────

def now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def parse_iso(value: str) -> dt.datetime:
    return dt.datetime.fromisoformat(value.replace("Z", "+00:00"))


def exec_dir(root: Path) -> Path:
    return root / EXEC_DIR


def type_file(root: Path, etype: str) -> Path:
    return exec_dir(root) / f"{etype}.nt"


def pending_file(root: Path) -> Path:
    return exec_dir(root) / "pending.json"


def check_schema(root: Path) -> None:
    """프로젝트 schema.yaml 의 types: 블록이 실행 이력 타입을 모르면 멈춘다(조용히 다른 곳에 쓰지 않는다)."""
    sp = root / "schema.yaml"
    if not sp.is_file():
        return
    try:
        import yaml
        types = (yaml.safe_load(sp.read_text(encoding="utf-8")) or {}).get("types")
    except Exception:
        return
    if isinstance(types, dict) and types:
        missing = [t for t in TYPES if t not in types]
        if missing:
            raise ExecError(f"{sp} 의 types: 에 {', '.join(missing)} 가 없다. "
                            "스킬 references/schema.yaml 의 v0.19.0 항목을 이 저장소 schema 에 먼저 추가한다.")


def all_ids(root: Path) -> set[str]:
    ids: set[str] = set()
    for etype in TYPES:
        f = type_file(root, etype)
        if f.is_file():
            ids |= wm_store.nt_entry_ids(f)
    for kind in ("runs", "steps"):
        ids |= set(load_pending(root)[kind])
    return ids


def new_id(root: Path, etype: str) -> str:
    prefix = TYPES[etype]
    taken = all_ids(root)
    ms = int(dt.datetime.now(dt.timezone.utc).timestamp() * 1000)
    while f"{prefix}-{ms:0{ID_WIDTH}x}" in taken:
        ms += 1
    return f"{prefix}-{ms:0{ID_WIDTH}x}"


# ── 상태 파일(정본 아님) ───────────────────────────────────────────────────────

def load_pending(root: Path) -> dict[str, dict[str, Any]]:
    f = pending_file(root)
    if not f.is_file():
        return {"runs": {}, "steps": {}}
    data = json.loads(f.read_text(encoding="utf-8"))
    data.setdefault("runs", {})
    data.setdefault("steps", {})
    return data


def save_pending(root: Path, data: dict[str, Any]) -> None:
    f = pending_file(root)
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, f)


# ── 기록 읽기·쓰기 ─────────────────────────────────────────────────────────────

def load_entries(root: Path, etype: str) -> list[dict[str, Any]]:
    f = type_file(root, etype)
    if not f.is_file():
        return []
    entries, _bad = wm_store.load_nt_entries(f)
    return entries


def write_entry(root: Path, entry: dict[str, Any]) -> None:
    spec = wm_store.load_spec()
    problems = [m for lvl, m in wm_metadata.check_entry(entry, wm_metadata.load_spec(),
                                                        wm_metadata.load_agents(root, wm_metadata.load_spec()))
                if lvl == "error"]
    if problems:
        raise ExecError(f"{entry['id']} metadata 오류: " + "; ".join(problems))
    wm_store.append_entry(type_file(root, entry["type"]), entry, spec)


def envelope(etype: str, eid: str, description: str, content: str, metadata: dict[str, Any],
             author: str, tags: list[str]) -> dict[str, Any]:
    return {
        "id": eid, "type": etype, "description": description[:200], "content": content,
        "tags": ["execution", *tags], "created_at": now_iso(), "author": author,
        "metadata": {"scope": ["workflow"], **metadata},
    }


def _duration_ms(start: str, end: str) -> int:
    return max(0, int((parse_iso(end) - parse_iso(start)).total_seconds() * 1000))


# ── 명령 ──────────────────────────────────────────────────────────────────────

def run_start(root: Path, workflow: str, version: str, description: str | None, author: str) -> str:
    check_schema(root)
    if not workflow.startswith(("http://", "https://")):
        raise ExecError("--workflow 는 workflow ABox 의 IRI 여야 한다")
    rid = new_id(root, "workflow-run")
    data = load_pending(root)
    data["runs"][rid] = {"workflow": workflow, "version": version, "started_at": now_iso(),
                         "description": description or "", "author": author}
    save_pending(root, data)
    return rid


def step_start(root: Path, run: str, node: str, subject: str, author: str, **opt: Any) -> str:
    check_schema(root)
    data = load_pending(root)
    if run not in data["runs"]:
        raise ExecError(f"진행 중인 run 이 아니다: {run}")
    if not node.startswith(("http://", "https://")):
        raise ExecError("--node 는 workflow ABox 노드의 IRI 여야 한다")
    known_steps = {e["id"] for e in load_entries(root, "execution-step")}
    for ref in [opt.get("retry_of"), *(opt.get("used") or [])]:
        if ref and ref not in known_steps:
            raise ExecError(f"끝난 step 이 아니다: {ref}")
    sid = new_id(root, "execution-step")
    data["steps"][sid] = {"run": run, "node": node, "subject": subject, "started_at": now_iso(),
                          "author": author, **{k: v for k, v in opt.items() if v not in (None, [], "")}}
    save_pending(root, data)
    return sid


def step_finish(root: Path, sid: str, exit_code: int | None) -> dict[str, Any]:
    data = load_pending(root)
    st = data["steps"].get(sid)
    if st is None:
        raise ExecError(f"진행 중인 step 이 아니다: {sid}")
    run = data["runs"].get(st["run"])
    if run is None:
        raise ExecError(f"step 의 run 이 진행 중이 아니다: {st['run']}")
    end = now_iso()
    md: dict[str, Any] = {
        "workflowIri": run["workflow"], "nodeIri": st["node"], "workflow_version": run["version"],
        "run_id": st["run"], "subject": st["subject"], "started_at": st["started_at"], "completed_at": end,
        "duration_ms": _duration_ms(st["started_at"], end),
    }
    for key in ("method", "resource_id", "resource_version", "task_type", "context_ref", "retry_of", "used"):
        if st.get(key):
            md[key] = st[key]
    if exit_code is not None:
        md["exit_code"] = exit_code
    node_name = st["node"].rsplit("/", 1)[-1].rsplit("#", 1)[-1]
    entry = envelope("execution-step", sid, f"{node_name} 실행 ({st['subject']})",
                     f"run {st['run']} 의 노드 {st['node']} 실행.", md, st["author"], [])
    write_entry(root, entry)
    del data["steps"][sid]
    save_pending(root, data)
    return entry


def run_finish(root: Path, rid: str, alarm_count: int | None, human: bool | None) -> dict[str, Any]:
    data = load_pending(root)
    run = data["runs"].get(rid)
    if run is None:
        raise ExecError(f"진행 중인 run 이 아니다: {rid}")
    open_steps = [s for s, v in data["steps"].items() if v["run"] == rid]
    steps = [e for e in load_entries(root, "execution-step") if e["metadata"].get("run_id") == rid]
    end = now_iso()
    md: dict[str, Any] = {
        "workflowIri": run["workflow"], "workflow_version": run["version"],
        "started_at": run["started_at"], "completed_at": end, "duration_ms": _duration_ms(run["started_at"], end),
        "step_count": len(steps), "retry_count": sum(1 for e in steps if e["metadata"].get("retry_of")),
    }
    if alarm_count is not None:
        md["alarm_count"] = alarm_count
    if human is not None:
        md["human_intervention"] = human
    content = f"workflow {run['workflow']} ({run['version']}) 실행. 끝난 step {len(steps)}개."
    if open_steps:
        content += f" 끝나지 않은 step {len(open_steps)}개는 pending 에 남는다: {', '.join(sorted(open_steps))}."
    wf_name = run["workflow"].rsplit("/", 1)[-1].rsplit("#", 1)[-1]
    entry = envelope("workflow-run", rid, run["description"] or f"{wf_name} 실행", content, md, run["author"], [])
    write_entry(root, entry)
    del data["runs"][rid]
    save_pending(root, data)
    return entry


def evaluate(root: Path, rid: str, status: str, independent: bool, ref: str, evaluator: str,
             author: str, **opt: Any) -> dict[str, Any]:
    if rid not in {e["id"] for e in load_entries(root, "workflow-run")}:
        raise ExecError(f"끝난 run 이 아니다(먼저 run-finish): {rid}")
    if any(e["metadata"].get("run_id") == rid for e in load_entries(root, "run-evaluation")):
        raise ExecError(f"{rid} 에는 이미 평가가 있다(run 당 대표 평가 1건, H-07)")
    md: dict[str, Any] = {"run_id": rid, "eval_status": status, "independent": independent,
                          "evaluation_ref": ref, "evaluator": evaluator}
    for key in ("method", "first_error_node", "detected_node", "failure_type"):
        if opt.get(key):
            md[key] = opt[key]
    eid = new_id(root, "run-evaluation")
    entry = envelope("run-evaluation", eid, f"{rid} 평가: {status}" + (" (독립)" if independent else ""),
                     f"근거: {ref}", md, author, [])
    write_entry(root, entry)
    return entry


def validate(root: Path) -> list[str]:
    """실행 이력의 metadata·id·참조·평가 개수를 검사한다. 오류 메시지 목록(비면 통과)."""
    spec = wm_metadata.load_spec()
    agents = wm_metadata.load_agents(root, spec)
    errors: list[str] = []
    by_type = {t: load_entries(root, t) for t in TYPES}
    for etype, entries in by_type.items():
        f = type_file(root, etype)
        if f.is_file():
            for eid, field in wm_store.duplicate_single_valued(f):
                errors.append(f"[DUP] {eid} 의 {field} 가 둘 이상")
        for e in entries:
            if not str(e.get("id", "")).startswith(TYPES[etype] + "-"):
                errors.append(f"[ID] {e.get('id')} 는 {etype} 접두어({TYPES[etype]}-)가 아니다")
            for lvl, msg in wm_metadata.check_entry(e, spec, agents):
                if lvl == "error":
                    errors.append(f"[META] {e['id']}: {msg}")
    runs = {e["id"] for e in by_type["workflow-run"]}
    pending = load_pending(root)
    steps = {e["id"] for e in by_type["execution-step"]}
    for e in by_type["execution-step"]:
        md = e["metadata"]
        if md.get("run_id") not in runs and md.get("run_id") not in pending["runs"]:
            errors.append(f"[REF] {e['id']} 의 run {md.get('run_id')} 가 없다")
        for ref in [md.get("retry_of"), *(md.get("used") or [])]:
            if ref and ref not in steps:
                errors.append(f"[REF] {e['id']} 가 가리키는 step {ref} 가 없다")
    seen: dict[str, str] = {}
    for e in by_type["run-evaluation"]:
        rid = e["metadata"].get("run_id")
        if rid not in runs:
            errors.append(f"[REF] {e['id']} 의 run {rid} 가 없다")
        if rid in seen:
            errors.append(f"[EVAL] {rid} 에 평가가 둘 이상: {seen[rid]}, {e['id']} (H-07)")
        seen.setdefault(rid, e["id"])
    return errors


# ── CLI ───────────────────────────────────────────────────────────────────────

def _bool(v: str) -> bool:
    if v.lower() in ("true", "1", "yes"):
        return True
    if v.lower() in ("false", "0", "no"):
        return False
    raise argparse.ArgumentTypeError("true 또는 false")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="wm_exec.py", description=__doc__.split("\n")[0])
    ap.add_argument("--workmem", default=os.environ.get("WORKMEM_DIR", "./agent-context/work-memory"))
    ap.add_argument("--author", default="agent")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("run-start"); p.add_argument("--workflow", required=True); p.add_argument("--version", required=True)
    p.add_argument("--description")
    p = sub.add_parser("step-start"); p.add_argument("--run", required=True); p.add_argument("--node", required=True)
    p.add_argument("--subject", required=True)
    for o in ("--method", "--resource-id", "--resource-version", "--task-type", "--context-ref", "--retry-of"):
        p.add_argument(o)
    p.add_argument("--used", nargs="*", default=[])
    p = sub.add_parser("step-finish"); p.add_argument("step"); p.add_argument("--exit-code", type=int)
    p = sub.add_parser("run-finish"); p.add_argument("run"); p.add_argument("--alarm-count", type=int)
    p.add_argument("--human-intervention", type=_bool)
    p = sub.add_parser("evaluate"); p.add_argument("run")
    p.add_argument("--status", required=True, choices=["success", "failure"])
    p.add_argument("--independent", required=True, type=_bool)
    p.add_argument("--ref", required=True); p.add_argument("--evaluator", required=True)
    for o in ("--method", "--first-error-node", "--detected-node", "--failure-type"):
        p.add_argument(o)
    sub.add_parser("pending")
    sub.add_parser("validate")
    a = ap.parse_args(argv)
    root = Path(a.workmem).resolve()
    try:
        if a.cmd == "run-start":
            print(run_start(root, a.workflow, a.version, a.description, a.author))
        elif a.cmd == "step-start":
            print(step_start(root, a.run, a.node, a.subject, a.author, method=a.method, resource_id=a.resource_id,
                             resource_version=a.resource_version, task_type=a.task_type, context_ref=a.context_ref,
                             retry_of=a.retry_of, used=a.used))
        elif a.cmd == "step-finish":
            print(step_finish(root, a.step, a.exit_code)["id"])
        elif a.cmd == "run-finish":
            print(run_finish(root, a.run, a.alarm_count, a.human_intervention)["id"])
        elif a.cmd == "evaluate":
            print(evaluate(root, a.run, a.status, a.independent, a.ref, a.evaluator, a.author, method=a.method,
                           first_error_node=a.first_error_node, detected_node=a.detected_node,
                           failure_type=a.failure_type)["id"])
        elif a.cmd == "pending":
            print(json.dumps(load_pending(root), ensure_ascii=False, indent=2, sort_keys=True))
        elif a.cmd == "validate":
            errs = validate(root)
            for e in errs:
                print(e)
            print("✓ 실행 이력 검증 통과" if not errs else f"✗ 오류 {len(errs)}건")
            return 1 if errs else 0
    except ExecError as e:
        print(f"[wm_exec] {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
