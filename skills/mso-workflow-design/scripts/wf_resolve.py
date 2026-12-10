#!/usr/bin/env python3
"""wf_resolve.py — 저장소 워크플로 ABox 에서 노드·워크플로 IRI 를 해석한다 (읽기 전용).

UUG 같은 호출자가 '라벨 → IRI' 까지만 알고, 그 IRI 가 무엇인지(종류, label, 절차 문구, 소속 워크플로,
흐름 순서의 단계)는 이 리졸버가 답한다. ABox 형식(v0.6 hasNode/Step, v0.7 inWorkflow/Execution/Edge)과
저장소 레이아웃(agent-context/workflow/**/*.abox.ttl) 지식은 여기 한 곳에 둔다.

  resolve --repo R --iri IRI [--step N] [--format json|brief] [--max-chars N]
      노드: {kind, label, text, workflow}. 워크플로: {kind, label, text, steps:[{n, iri, label}], entry}
      --step N 은 워크플로 IRI 의 N 번째(흐름 순서, 1부터) 단계를 해석한다.
  list  --repo R                  저장소의 워크플로(label, iri) 목록
  find  --repo R TEXT             label 에 TEXT 가 들어간 워크플로·실행 노드
  check --repo R --iri IRI ...    해석되지 않는 IRI 가 있으면 종료 코드 1
  impact --repo R --iri ARTIFACT  산출물이 틀렸을 때 영향받는 하류 산출물과 다시 실행할 Execution
  cause  --repo R --iri ARTIFACT  산출물이 의존한 상류 산출물(원천 표시), 생산 Execution 과 주체
      impact·cause 는 references/queries/{stream-projection,artifact-impact,artifact-root-cause}.rq 를
      pyoxigraph 로 실행한다(정본 *.abox.ttl 만, 추론기 불필요). IRI 가 그래프에 없으면 종료 코드 1.

종류(kind): workflow | execution-task | decision | eval | event | unknown. 구분은 클래스 이름이 아니라
존재하는 rdf:type 으로 한다. text 는 wf:instruction → wf:description → wf:decisionCriteria 순으로 고른다.
의존성: rdflib. impact·cause 는 pyoxigraph 도 필요하다(다른 명령은 필요 없다).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

try:
    from rdflib import Graph, Namespace, URIRef
    from rdflib.namespace import RDF
except ImportError:  # pragma: no cover
    raise SystemExit("[ERROR] rdflib 가 필요하다 (pip install rdflib)")

WF = Namespace("https://mso.dev/ontology/workflow#")
WORKFLOW_GLOB = "agent-context/workflow/**/*.abox.ttl"

_KINDS = (
    (WF.Workflow, "workflow"),
    (WF.Task, "execution-task"),
    (WF.Decision, "decision"),
    (WF.Eval, "eval"),
    (WF.Execution, "execution-task"),
    (WF.Event, "event"),
)
_STEP_TYPES = (WF.Task, WF.Decision, WF.Eval, WF.Execution)
WORKFLOW_TEXT_LIMIT = 280
NODE_TEXT_LIMIT = 700


QUERIES = Path(__file__).resolve().parent.parent / "references" / "queries"
PROPAGATION = {"impact": ("artifact-impact.rq", "changed"), "cause": ("artifact-root-cause.rq", "target")}


def load_graph(repo: Path | str) -> Graph:
    g = Graph()
    for f in sorted(Path(repo).glob(WORKFLOW_GLOB)):
        try:
            g.parse(f, format="turtle")
        except Exception:
            continue  # 깨진 ABox 하나가 전체 조회를 막지 않게 한다
    return g


def _text(g: Graph, node) -> str | None:
    for pred in (WF.instruction, WF.description, WF.decisionCriteria):
        v = g.value(node, pred)
        if v:
            return str(v)
    return None


def _kind(g: Graph, node) -> str:
    for cls, name in _KINDS:
        if (node, RDF.type, cls) in g:
            return name
    return "unknown"


def flow_order(g: Graph, members: set) -> list:
    """멤버 노드를 흐름 순서로 정렬한다: wf:next, 분기(hasBranch→gotoNode), 엣지(from→to)를 따라 시작점부터 BFS.
    연결이 없거나 닿지 않는 노드는 IRI 순으로 뒤에 붙인다."""
    succ = {m: [] for m in members}
    indeg = {m: 0 for m in members}

    def link(a, b):
        if a in succ and b in succ and b not in succ[a]:
            succ[a].append(b)
            indeg[b] += 1

    for m in members:
        for b in g.objects(m, WF.next):
            link(m, b)
        for br in g.objects(m, WF.hasBranch):
            for b in g.objects(br, WF.gotoNode):
                link(m, b)
    for e in g.subjects(RDF.type, WF.Edge):
        for a in g.objects(e, WF["from"]):
            for b in g.objects(e, WF.to):
                link(a, b)
    order, seen = [], set()
    queue = sorted((m for m in members if indeg[m] == 0), key=str)
    while queue:
        n = queue.pop(0)
        if n in seen:
            continue
        seen.add(n)
        order.append(n)
        queue.extend(b for b in sorted(succ[n], key=str) if b not in seen)
    order.extend(sorted((m for m in members if m not in seen), key=str))
    return order


def members_of(g: Graph, workflow) -> list:
    members = set(g.objects(workflow, WF.hasNode)) | set(g.subjects(WF.inWorkflow, workflow))
    return [m for m in flow_order(g, members) if any((m, RDF.type, c) in g for c in _STEP_TYPES)]


def resolve(g: Graph, iri: str, step: int | None = None) -> dict | None:
    """IRI 를 해석한다. 없으면 None. workflow 이고 step 이 주어지면 그 단계를 해석한다."""
    node = URIRef(iri)
    if (node, None, None) not in g:
        return None
    kind = _kind(g, node)
    if kind == "workflow" and step is not None:
        steps = members_of(g, node)
        if not 1 <= step <= len(steps):
            return None
        return resolve(g, str(steps[step - 1]))
    label = g.value(node, WF.label)
    out = {"iri": iri, "kind": kind, "label": str(label) if label else None, "text": _text(g, node)}
    if kind == "workflow":
        out["steps"] = [{"n": i, "iri": str(m), "label": str(g.value(m, WF.label) or m)}
                        for i, m in enumerate(members_of(g, node), 1)]
        out["entry"] = resolve(g, out["steps"][0]["iri"]) if out["steps"] else None
    else:
        wfs = list(g.subjects(WF.hasNode, node)) + list(g.objects(node, WF.inWorkflow))
        out["workflow"] = str(g.value(wfs[0], WF.label) or wfs[0]) if wfs else None
    return out


def find_nodes(g: Graph, local_id: str) -> list[str]:
    """IRI 의 마지막 경로 조각이 local_id 와 같은 노드 IRI 목록(v0.6·v0.7 공통). 워크플로 레일 밖 id 는 빈 목록."""
    out = set()
    for s in set(g.subjects(RDF.type, WF.Node)) | {s for c in _STEP_TYPES for s in g.subjects(RDF.type, c)}:
        if isinstance(s, URIRef) and str(s).rstrip("/").rsplit("/", 1)[-1] == local_id:
            out.add(str(s))
    return sorted(out)


def workflow_of(g: Graph, node: str) -> str | None:
    """노드가 속한 워크플로 IRI. v0.6 은 hasNode 역방향, v0.7 은 inWorkflow 로 찾는다. 없으면 None."""
    n = URIRef(node)
    for wf in list(g.subjects(WF.hasNode, n)) + list(g.objects(n, WF.inWorkflow)):
        return str(wf)
    return None


def _clip(s: str | None, limit: int) -> str:
    s = s or ""
    return s if len(s) <= limit else s[:limit].rstrip() + "…(전문은 저장소 워크플로)"


def brief(r: dict, repo: str | None = None) -> str:
    """주입용 한 줄 요약. 워크플로는 설명과 단계 목록과 첫 단계만, 나머지 단계는 --step 으로 펼친다."""
    head = f"[{r['kind']}] {r.get('label') or r['iri']}"
    if r["kind"] == "workflow":
        out = head + (f" — {_clip(r['text'], WORKFLOW_TEXT_LIMIT)}" if r.get("text") else "")
        if r.get("steps"):
            out += " | 단계: " + " → ".join(f"{s['n']}.{s['label']}" for s in r["steps"][:12])
            e = r.get("entry")
            if e and e.get("text"):
                out += f" | 첫 단계 절차: {_clip(e['text'], 300)}"
            out += f" | 다른 단계 절차: wf_resolve.py resolve --repo {repo or '<repo>'} --iri {r['iri']} --step N"
        return out
    if r.get("workflow"):
        head += f" (워크플로: {r['workflow']})"
    return head + (f" — {_clip(r['text'], NODE_TEXT_LIMIT)}" if r.get("text") else "")


def propagation_store(repo: Path | str):
    """정본 ABox 를 pyoxigraph Store 에 싣고 stream-projection.rq 의 술어 트리플을 더한다."""
    try:
        import pyoxigraph as ox
    except ImportError:  # pragma: no cover
        raise SystemExit("[ERROR] impact/cause 는 pyoxigraph 가 필요하다 (pip install pyoxigraph)")
    store = ox.Store()
    for f in sorted(Path(repo).glob(WORKFLOW_GLOB)):
        try:
            store.load(path=str(f), format=ox.RdfFormat.TURTLE)
        except Exception:
            continue  # load_graph 와 같다: 깨진 ABox 하나가 전체 조회를 막지 않게 한다
    projection = (QUERIES / "stream-projection.rq").read_text(encoding="utf-8")
    store.extend([ox.Quad(t.subject, t.predicate, t.object) for t in store.query(projection)])
    return store


def propagation(repo: Path | str, iri: str, which: str) -> list[dict] | None:
    """which = impact | cause. IRI 가 그래프에 없으면 None (길이 0 경로가 자기 자신을 내는 것을 막는다)."""
    import pyoxigraph as ox
    store = propagation_store(repo)
    node = ox.NamedNode(iri)
    if next(store.quads_for_pattern(node, None, None), None) is None and \
            next(store.quads_for_pattern(None, None, node), None) is None:
        return None
    qfile, var = PROPAGATION[which]
    solutions = store.query((QUERIES / qfile).read_text(encoding="utf-8"), substitutions={ox.Variable(var): node})
    names = [v.value for v in solutions.variables]
    rows = []
    for sol in solutions:
        row = {}
        for name in names:
            term = sol[name]
            if term is not None:
                row[name] = term.value
        rows.append(row)
    return rows


def _cmd_propagation(a) -> int:
    rows = propagation(a.repo, a.iri, a.cmd)
    if rows is None:
        print(json.dumps({"found": False, "iri": a.iri}, ensure_ascii=False) if a.format == "json" else f"[없음] {a.iri}")
        return 1
    if a.format == "json":
        print(json.dumps({"found": True, "iri": a.iri, "rows": rows}, ensure_ascii=False, indent=2))
        return 0
    title = {"impact": "영향", "cause": "원인"}[a.cmd]
    print(f"[{title}] {a.iri}")
    for r in rows:
        extra = []
        if r.get("origin") == "true":
            extra.append("원천")
        if r.get("subject"):
            extra.append(f"주체 {r['subject']}" + (f"({r['subjectDetail']})" if r.get("subjectDetail") else ""))
        if r.get("author"):
            extra.append(f"작성 {r['author']}")
        if r.get("workflow"):
            extra.append(f"워크플로 {r['workflow']}")
        print(f"  {r['kind']:9} {r.get('label') or r['node']}" + (f"  [{', '.join(extra)}]" if extra else ""))
    return 0


def _cmd_resolve(a) -> int:
    g = load_graph(a.repo)
    r = resolve(g, a.iri, a.step)
    if r is None:
        print(json.dumps({"found": False, "iri": a.iri}, ensure_ascii=False) if a.format == "json" else f"[없음] {a.iri}")
        return 1
    print(json.dumps({"found": True, **r}, ensure_ascii=False, indent=2) if a.format == "json" else brief(r, a.repo))
    return 0


def _cmd_list(a) -> int:
    g = load_graph(a.repo)
    for w in sorted(g.subjects(RDF.type, WF.Workflow), key=str):
        print(f"{g.value(w, WF.label) or ''}\t{w}")
    return 0


def _cmd_find(a) -> int:
    g = load_graph(a.repo)
    q = "".join(a.text.split()).lower()
    for n in sorted(set(g.subjects(RDF.type, WF.Workflow)) | {s for c in _STEP_TYPES for s in g.subjects(RDF.type, c)}, key=str):
        lab = str(g.value(n, WF.label) or "")
        if q in "".join(lab.split()).lower():
            print(f"{_kind(g, n):15} {lab}\n    {n}")
    return 0


def _cmd_check(a) -> int:
    g = load_graph(a.repo)
    missing = [i for i in a.iri if resolve(g, i) is None]
    for m in missing:
        print(f"[없음] {m}")
    return 1 if missing else 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("resolve"); p.add_argument("--repo", required=True); p.add_argument("--iri", required=True)
    p.add_argument("--step", type=int); p.add_argument("--format", choices=("json", "brief"), default="json")
    p.set_defaults(fn=_cmd_resolve)
    p = sub.add_parser("list"); p.add_argument("--repo", required=True); p.set_defaults(fn=_cmd_list)
    p = sub.add_parser("find"); p.add_argument("--repo", required=True); p.add_argument("text"); p.set_defaults(fn=_cmd_find)
    p = sub.add_parser("check"); p.add_argument("--repo", required=True)
    p.add_argument("--iri", action="append", required=True); p.set_defaults(fn=_cmd_check)
    for name in PROPAGATION:
        p = sub.add_parser(name); p.add_argument("--repo", required=True); p.add_argument("--iri", required=True)
        p.add_argument("--format", choices=("json", "brief"), default="json"); p.set_defaults(fn=_cmd_propagation)
    a = ap.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
