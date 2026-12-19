"""v0.19.0 wm_exec.py — 실행 이력(execution-step·workflow-run·run-evaluation) 기록 시험."""
import json
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
REF = Path(__file__).resolve().parent.parent / "references"
sys.path.insert(0, str(SCRIPTS))
import wm_exec  # noqa: E402
import wm_store  # noqa: E402

WF = "https://example.org/wf/textbook"
N1, N2 = WF + "/gather", WF + "/draft"


@pytest.fixture
def root(tmp_path):
    return tmp_path / "work-memory"


def _full_run(root):
    rid = wm_exec.run_start(root, WF, "1.0.0", None, "agent")
    a = wm_exec.step_start(root, rid, N1, "agent", "agent", method="tool")
    wm_exec.step_finish(root, a, 1)
    b = wm_exec.step_start(root, rid, N1, "agent", "agent", retry_of=a)
    wm_exec.step_finish(root, b, 0)
    c = wm_exec.step_start(root, rid, N2, "agent", "agent", used=[b])   # 끝나지 않는 step
    run = wm_exec.run_finish(root, rid, 1, False)
    return rid, a, b, c, run


def test_full_flow_writes_one_line_per_record(root):
    rid, a, b, c, run = _full_run(root)
    steps = wm_exec.load_entries(root, "execution-step")
    assert [s["id"] for s in steps] == [a, b]
    assert steps[1]["metadata"]["retry_of"] == a
    assert steps[0]["metadata"]["exit_code"] == 1
    assert run["metadata"]["step_count"] == 2 and run["metadata"]["retry_count"] == 1
    assert run["metadata"]["workflow_version"] == "1.0.0"
    pending = wm_exec.load_pending(root)
    assert list(pending["steps"]) == [c] and pending["runs"] == {}   # 누락 흔적이 남는다
    assert c in run["content"]
    assert wm_exec.validate(root) == []


def test_ids_have_type_prefixes(root):
    rid, a, b, *_ = _full_run(root)
    ev = wm_exec.evaluate(root, rid, "success", False, "UD-x", "user", "user")
    assert rid.startswith("WR-") and a.startswith("EX-") and ev["id"].startswith("EV-")
    assert all(len(x.split("-")[1]) == 12 for x in (rid, a, ev["id"]))


def test_evaluation_once_per_run(root):
    rid, *_ = _full_run(root)
    wm_exec.evaluate(root, rid, "failure", True, "TS-1", "user", "user", failure_type="wrong-summary")
    with pytest.raises(wm_exec.ExecError, match="H-07"):
        wm_exec.evaluate(root, rid, "success", False, "x", "user", "user")
    ev = wm_exec.load_entries(root, "run-evaluation")[0]["metadata"]
    assert ev["independent"] is True and ev["eval_status"] == "failure" and ev["evaluator"] == "user"


def test_evaluation_requires_finished_run(root):
    rid = wm_exec.run_start(root, WF, "1", None, "agent")
    with pytest.raises(wm_exec.ExecError, match="run-finish"):
        wm_exec.evaluate(root, rid, "success", False, "x", "user", "user")


@pytest.mark.parametrize("bad", ["gather", "WF:gather"])
def test_node_must_be_iri(root, bad):
    rid = wm_exec.run_start(root, WF, "1", None, "agent")
    with pytest.raises(wm_exec.ExecError, match="IRI"):
        wm_exec.step_start(root, rid, bad, "agent", "agent")


def test_retry_must_reference_finished_step(root):
    rid = wm_exec.run_start(root, WF, "1", None, "agent")
    with pytest.raises(wm_exec.ExecError, match="끝난 step"):
        wm_exec.step_start(root, rid, N1, "agent", "agent", retry_of="EX-000000000000")


def test_schema_without_new_types_fails_loudly(root):
    root.mkdir(parents=True)
    (root / "schema.yaml").write_text("types:\n  issue-note: {prefix: IN, dir: track-record}\n", encoding="utf-8")
    with pytest.raises(wm_exec.ExecError, match="types:"):
        wm_exec.run_start(root, WF, "1", None, "agent")


def test_validate_catches_second_evaluation_written_by_hand(root):
    rid, *_ = _full_run(root)
    first = wm_exec.evaluate(root, rid, "success", False, "x", "user", "user")
    dup = json.loads(json.dumps(first))
    dup["id"] = "EV-" + "f" * 12
    wm_store.append_entry(wm_exec.type_file(root, "run-evaluation"), dup)
    assert any("[EVAL]" in e for e in wm_exec.validate(root))


def test_validate_catches_missing_required_metadata(root):
    rid, a, *_ = _full_run(root)
    step = wm_exec.load_entries(root, "execution-step")[0]
    step["id"] = "EX-" + "e" * 12
    del step["metadata"]["workflow_version"]
    wm_store.append_entry(wm_exec.type_file(root, "execution-step"), step)
    assert any("[META]" in e and "workflow_version" in e for e in wm_exec.validate(root))


def test_generated_shapes_accept_records_and_records_are_not_design_nodes(root):
    rdflib = pytest.importorskip("rdflib")
    pyshacl = pytest.importorskip("pyshacl")
    rid, *_ = _full_run(root)
    wm_exec.evaluate(root, rid, "failure", True, "TS-1", "user", "user")
    g = rdflib.Graph()
    for f in (REF / "tbox" / "work-memory-tbox.ttl", REF / "tbox" / "work-memory-metadata-tbox.ttl"):
        g.parse(f, format="turtle")
    for t in wm_exec.TYPES:
        g.parse(wm_exec.type_file(root, t), format="nt")
    import wm_metadata
    import wm_to_ttl
    spec = wm_metadata.load_spec()
    agents = wm_metadata.load_agents(root, spec)
    for agent_id in ("user", "agent"):   # 주체 개체는 내보내기(wm_to_ttl)가 따로 붙인다
        wm_to_ttl.add_agent(g, agent_id, agents, spec, set())
    sg = rdflib.Graph().parse(REF / "shapes" / "work-memory-metadata-shapes.ttl", format="turtle")
    ok, _, txt = pyshacl.validate(g, shacl_graph=sg, inference="none", advanced=True)
    assert ok, txt
    wf_exec = rdflib.URIRef("https://mso.dev/ontology/workflow#Execution")
    assert not list(g.subjects(rdflib.RDF.type, wf_exec))   # D-29


def test_cli_roundtrip(root, capsys):
    rc = wm_exec.main(["--workmem", str(root), "run-start", "--workflow", WF, "--version", "2"])
    rid = capsys.readouterr().out.strip()
    assert rc == 0 and rid.startswith("WR-")
    assert wm_exec.main(["--workmem", str(root), "step-start", "--run", rid, "--node", N1, "--subject", "agent"]) == 0
    sid = capsys.readouterr().out.strip()
    assert wm_exec.main(["--workmem", str(root), "step-finish", sid, "--exit-code", "0"]) == 0
    assert wm_exec.main(["--workmem", str(root), "run-finish", rid]) == 0
    capsys.readouterr()
    assert wm_exec.main(["--workmem", str(root), "evaluate", rid, "--status", "success", "--independent", "false",
                         "--ref", "x", "--evaluator", "user"]) == 0
    assert wm_exec.main(["--workmem", str(root), "validate"]) == 0
