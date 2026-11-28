"""wf_resolve: 저장소 워크플로 ABox(v0.6·v0.7, 하위 폴더 포함)에서 IRI 를 해석한다."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))
import wf_resolve as wr  # noqa: E402

P = "@prefix wf: <https://mso.dev/ontology/workflow#> .\n"
WF06 = "https://example.org/r/workflow/delivery"
N06 = "https://example.org/r/node/upload"
WF07 = "https://example.org/r/workflow/research#workflow"
Z, M, A = (f"https://example.org/r/node/{x}" for x in ("z-first", "m-second", "a-third"))
DEC = "https://example.org/r/node/gate"


@pytest.fixture()
def repo(tmp_path):
    d = tmp_path / "agent-context" / "workflow"
    (d / "sub").mkdir(parents=True)
    (d / "delivery.abox.ttl").write_text(P + f"""
<{WF06}> a wf:Workflow ; wf:label "배달" ; wf:description "배달 흐름" ; wf:hasNode <{N06}> .
<{N06}> a wf:Node, wf:Step, wf:Task ; wf:label "업로드" ; wf:instruction "하네스로 등록한다" .
""", encoding="utf-8")
    (d / "sub" / "research.abox.ttl").write_text(P + f"""
<{WF07}> a wf:Workflow ; wf:label "리서치" .
<{Z}> a wf:Node, wf:Execution, wf:Task ; wf:label "첫째" ; wf:instruction "범위를 좁힌다" ; wf:inWorkflow <{WF07}> ; wf:next <{M}> .
<{M}> a wf:Node, wf:Execution, wf:Task ; wf:label "둘째" ; wf:instruction "조사한다" ; wf:inWorkflow <{WF07}> .
<{A}> a wf:Node, wf:Execution, wf:Task ; wf:label "셋째" ; wf:inWorkflow <{WF07}> .
<{DEC}> a wf:Node, wf:Decision ; wf:label "게이트" ; wf:decisionCriteria "근거가 있다" ; wf:inWorkflow <{WF07}> .
<https://example.org/r/e1> a wf:Edge, wf:Rail ; wf:from <{M}> ; wf:to <{A}> .
<https://example.org/r/e2> a wf:Edge, wf:Rail ; wf:from <{A}> ; wf:to <{DEC}> .
""", encoding="utf-8")
    return tmp_path


def test_v06_node_resolves_with_workflow_via_hasNode(repo):
    r = wr.resolve(wr.load_graph(repo), N06)
    assert r["kind"] == "execution-task" and r["text"] == "하네스로 등록한다" and r["workflow"] == "배달"


def test_v07_subfolder_node_resolves_with_workflow_via_inWorkflow(repo):
    r = wr.resolve(wr.load_graph(repo), Z)
    assert r["kind"] == "execution-task" and r["workflow"] == "리서치"


def test_workflow_steps_follow_flow_not_iri_order(repo):
    r = wr.resolve(wr.load_graph(repo), WF07)
    assert [s["label"] for s in r["steps"]] == ["첫째", "둘째", "셋째", "게이트"]  # IRI 순서(a, gate, m, z)와 다르다
    assert r["entry"]["label"] == "첫째" and r["entry"]["text"] == "범위를 좁힌다"


def test_step_option_resolves_nth_step(repo):
    g = wr.load_graph(repo)
    assert wr.resolve(g, WF07, step=2)["label"] == "둘째"
    assert wr.resolve(g, WF07, step=9) is None


def test_decision_without_instruction_uses_criteria(repo):
    assert wr.resolve(wr.load_graph(repo), DEC)["text"] == "근거가 있다"
    assert wr.resolve(wr.load_graph(repo), DEC)["kind"] == "decision"


def test_missing_iri_is_none_and_check_fails(repo, capsys):
    g = wr.load_graph(repo)
    assert wr.resolve(g, "https://example.org/r/node/none") is None
    assert wr.main(["check", "--repo", str(repo), "--iri", N06, "--iri", "https://x/none"]) == 1


def test_brief_is_progressive_for_workflow_and_full_for_node(repo):
    g = wr.load_graph(repo)
    wf_line = wr.brief(wr.resolve(g, WF07), str(repo))
    assert "1.첫째 → 2.둘째" in wf_line and "첫 단계 절차: 범위를 좁힌다" in wf_line and "--step N" in wf_line
    assert "조사한다" not in wf_line  # 둘째 단계의 절차는 펼칠 때만
    node_line = wr.brief(wr.resolve(g, N06))
    assert "하네스로 등록한다" in node_line and "워크플로: 배달" in node_line


def test_long_text_is_clipped(repo):
    d = repo / "agent-context" / "workflow" / "long.abox.ttl"
    d.write_text(P + f'<https://example.org/r/node/long> a wf:Node, wf:Task ; wf:label "긴" ; wf:instruction "{"가" * 1500}" .', encoding="utf-8")
    line = wr.brief(wr.resolve(wr.load_graph(repo), "https://example.org/r/node/long"))
    assert "전문은 저장소 워크플로" in line and len(line) < 900


def test_cli_json_roundtrip(repo):
    out = subprocess.run([sys.executable, str(SCRIPTS / "wf_resolve.py"), "resolve", "--repo", str(repo), "--iri", N06],
                         capture_output=True, text=True)
    assert out.returncode == 0 and json.loads(out.stdout)["label"] == "업로드"
