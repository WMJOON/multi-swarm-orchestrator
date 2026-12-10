"""오류 전파 질의(references/queries/artifact-impact.rq, artifact-root-cause.rq)와 wf_resolve impact·cause.

fixtures/error-propagation: 가상 '교재 제작' workflow 3개(research → draft → publish)와 v0.6 archive 노드.
분기(notes → Summarise·Draw chart), 합류(summary + chart → Write manuscript), workflow 경계 인계,
Rail reads(manuscript → Typeset book), Rail measured_by(book → Check layout), 그리고 영향받는 Task 뒤에
default Rail 로만 이어지는 무관 Task(Build glossary, Approve print)가 있다.
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

ox = pytest.importorskip("pyoxigraph")

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))
import wf_resolve as wr  # noqa: E402

REPO = Path(__file__).resolve().parent / "fixtures" / "error-propagation"
ART = "https://mso.dev/id/demo-textbook/artifact/"
NODE = "https://mso.dev/ontology/workflow#node/"


def labels(rows, kind):
    return sorted(r.get("label", r["node"]) for r in rows if r["kind"] == kind)


def test_impact_crosses_workflows_branch_merge_and_v06():
    rows = wr.propagation(REPO, ART + "sources", "impact")
    assert labels(rows, "artifact") == ["Archive bundle", "Book PDF", "Chart", "Manuscript", "Notes", "Outline", "Summary"]
    assert labels(rows, "execution") == ["Archive book", "Check layout", "Collect notes", "Draw chart", "Summarise",
                                         "Typeset book", "Write manuscript"]
    wfs = {r["label"]: r.get("workflow", "").rsplit("/", 1)[-1] for r in rows}
    assert wfs["Manuscript"] == "draft" and wfs["Typeset book"] == "publish" and wfs["Archive book"] == "archive"


def test_impact_does_not_leak_along_control_rails():
    """Build glossary / Approve print follow affected Executions on default Rails but consume nothing affected."""
    rows = wr.propagation(REPO, ART + "sources", "impact")
    names = {r.get("label") for r in rows}
    assert not names & {"Build glossary", "Glossary", "Style guide", "Approve print", "Source list"}
    # a naive path over the reified edges (no projection) does leak: this is why stream-projection.rq exists
    store = ox.Store()
    for f in sorted(REPO.glob("agent-context/workflow/*.abox.ttl")):
        store.load(path=str(f), format=ox.RdfFormat.TURTLE)
    naive = {s["x"].value for s in store.query(
        "PREFIX wf: <https://mso.dev/ontology/workflow#> SELECT ?a ?x WHERE { ?a (^wf:from/wf:to)+ ?x }",
        substitutions={ox.Variable("a"): ox.NamedNode(ART + "sources")})}
    assert ART + "glossary" in naive


def test_impact_from_one_branch_and_execution_granularity():
    rows = wr.propagation(REPO, ART + "chart", "impact")
    # Summary is on the sibling branch: not affected. Outline is: Write manuscript consumed chart (Execution unit).
    assert labels(rows, "artifact") == ["Archive bundle", "Book PDF", "Manuscript", "Outline"]
    assert labels(rows, "execution") == ["Archive book", "Check layout", "Typeset book", "Write manuscript"]


def test_root_cause_upstream_origin_and_subjects():
    rows = wr.propagation(REPO, ART + "book", "cause")
    arts = {r["label"]: r for r in rows if r["kind"] == "artifact"}
    assert sorted(arts) == ["Chart", "Manuscript", "Notes", "Source list", "Summary"]
    assert [k for k, r in arts.items() if r["origin"] == "true"] == ["Source list"]
    assert arts["Source list"]["author"] == "research team"
    execs = {r["label"]: r for r in rows if r["kind"] == "execution"}
    assert sorted(execs) == ["Collect notes", "Draw chart", "Summarise", "Typeset book", "Write manuscript"]
    assert execs["Write manuscript"]["subject"] == "model" and execs["Write manuscript"]["subjectDetail"] == "drafting model"
    assert execs["Typeset book"]["subject"] == "self"  # wf:hasSubject 미선언 → self


def cyc_repo(tmp_path):
    d = tmp_path / "agent-context" / "workflow"
    d.mkdir(parents=True)
    (d / "loop.abox.ttl").write_text('''@prefix wf: <https://mso.dev/ontology/workflow#> .
@prefix a: <https://example.org/loop/artifact/> .
@prefix n: <https://example.org/loop/node/> .
<https://example.org/loop/wf> a wf:Workflow ; wf:workflowType "base" ; wf:has n:t1 , n:t2 , n:t3 .
n:t1 a wf:Execution , wf:Task . n:t2 a wf:Execution , wf:Task . n:t3 a wf:Execution , wf:Task .
<https://example.org/loop/s1> a wf:Stream ; wf:from a:x ; wf:to n:t1 ; wf:streamType "consumed_by" .
<https://example.org/loop/s2> a wf:Stream ; wf:from n:t1 ; wf:to a:y ; wf:streamType "produces_to" .
<https://example.org/loop/s3> a wf:Stream ; wf:from a:y ; wf:to n:t2 ; wf:streamType "consumed_by" .
<https://example.org/loop/s4> a wf:Stream ; wf:from n:t2 ; wf:to a:x ; wf:streamType "produces_to" .
<https://example.org/loop/s5> a wf:Stream ; wf:from a:log ; wf:to n:t3 ; wf:streamType "consumed_by" .
<https://example.org/loop/s6> a wf:Stream ; wf:from n:t3 ; wf:to a:log ; wf:streamType "produces_to" .
''', encoding="utf-8")
    return tmp_path


def test_cycles_terminate(tmp_path):
    repo = cyc_repo(tmp_path)
    nodes = lambda rows, kind: sorted(r["node"].rsplit("/", 1)[-1] for r in rows if r["kind"] == kind)  # noqa: E731
    rows = wr.propagation(repo, "https://example.org/loop/artifact/x", "impact")
    assert nodes(rows, "artifact") == ["x", "y"] and nodes(rows, "execution") == ["t1", "t2"]
    rows = wr.propagation(repo, "https://example.org/loop/artifact/log", "impact")   # same artifact read and written
    assert nodes(rows, "artifact") == ["log"] and nodes(rows, "execution") == ["t3"]
    rows = wr.propagation(repo, "https://example.org/loop/artifact/x", "cause")
    assert nodes(rows, "artifact") == ["x", "y"] and nodes(rows, "execution") == ["t1", "t2"]


def test_rail_from_execution_is_not_supply_chain(tmp_path):
    """reads Rail 의 출발점이 Execution 이면 소비로 투영하지 않는다(cause 에 Execution 이 artifact 로 나오지 않음)."""
    d = tmp_path / "agent-context" / "workflow"
    d.mkdir(parents=True)
    (d / "rail.abox.ttl").write_text('''@prefix wf: <https://mso.dev/ontology/workflow#> .
@prefix n: <https://example.org/rail/node/> .
@prefix a: <https://example.org/rail/artifact/> .
n:t1 a wf:Execution , wf:Task . n:t2 a wf:Execution , wf:Task . a:in a wf:Artifact . a:out a wf:Artifact .
<https://example.org/rail/s1> a wf:Stream ; wf:from a:in ; wf:to n:t1 ; wf:streamType "consumed_by" .
<https://example.org/rail/r1> a wf:Rail ; wf:from n:t1 ; wf:to n:t2 ; wf:railType "reads" .
<https://example.org/rail/s2> a wf:Stream ; wf:from n:t2 ; wf:to a:out ; wf:streamType "produces_to" .
''', encoding="utf-8")
    rows = wr.propagation(tmp_path, "https://example.org/rail/artifact/out", "cause")
    assert sorted(r["node"].rsplit("/", 1)[-1] for r in rows) == ["t2"]
    assert all(r["kind"] == "execution" for r in rows)


def test_cli_json_brief_and_unknown_iri():
    cmd = [sys.executable, str(SCRIPTS / "wf_resolve.py")]
    r = subprocess.run(cmd + ["impact", "--repo", str(REPO), "--iri", ART + "chart"], capture_output=True, text=True)
    assert r.returncode == 0 and json.loads(r.stdout)["found"] is True
    r = subprocess.run(cmd + ["cause", "--repo", str(REPO), "--iri", ART + "book", "--format", "brief"],
                       capture_output=True, text=True)
    assert r.returncode == 0 and "원천" in r.stdout and "주체 model(drafting model)" in r.stdout
    r = subprocess.run(cmd + ["impact", "--repo", str(REPO), "--iri", ART + "missing"], capture_output=True, text=True)
    assert r.returncode == 1 and json.loads(r.stdout)["found"] is False


def test_queries_run_standalone_with_values():
    """.rq 파일을 투영 결과와 합친 그래프에 VALUES 로 바인딩해 단독 실행할 수 있다."""
    store = wr.propagation_store(REPO)
    q = (wr.QUERIES / "artifact-impact.rq").read_text(encoding="utf-8").replace(
        "SELECT DISTINCT ?changed ?kind ?node ?label ?workflow WHERE {",
        f"SELECT DISTINCT ?changed ?kind ?node ?label ?workflow WHERE {{ VALUES ?changed {{ <{ART}chart> }}", 1)
    got = sorted(s["label"].value for s in store.query(q) if s["kind"].value == "artifact")
    assert got == ["Archive bundle", "Book PDF", "Manuscript", "Outline"]
