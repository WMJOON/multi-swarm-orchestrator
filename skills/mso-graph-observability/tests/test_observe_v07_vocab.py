"""observe_graph 의 v0.6 관측 경로(workflow_scopes, collect_data_streams, data_keys)가
v0.7 어휘(Stream·Task·Rail, wf:has 멤버)도 읽는지, v0.6 결과는 그대로인지.

fixtures/v07-vocab/v07: 가상 뉴스레터 workflow 5개 (Task만 있는 workflow 2개, Decision, scope 세그먼트가
없는 node IRI + reads Rail, oracle Eval + measured_by). fixtures/v07-vocab/v06: v0.6 어휘 ABox 1개.
수정 전 코드는 v0.7 에서 scope 2개(review, publish-oracle), Stream 0건이었다.
"""
from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
SCRIPT = SCRIPTS / "observe_graph.py"
FIXTURES = Path(__file__).resolve().parent / "fixtures" / "v07-vocab"
SPEC = importlib.util.spec_from_file_location("observe_graph_v07_vocab", SCRIPT)
observe_graph = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(observe_graph)

V07_SCOPES = ["collect", "draft", "publish", "publish-oracle", "review"]
# scope -> (artifact refs, producer links, consumer links)
V07_STREAMS = {
    "collect": (3, 2, 2),         # source-list -> t1 -> raw-notes -> t2 -> clean-notes (evidence_of excluded)
    "draft": (2, 1, 1),           # clean-notes (from collect) -> t1 -> draft
    "publish": (2, 1, 1),         # draft --reads--> pub-t1 -> issue-page
    "publish-oracle": (1, 0, 1),  # issue-page --measured_by--> e1
    "review": (2, 1, 1),          # draft -> t1 -> review-notes
}


def graph(sub: str):
    return observe_graph.parse_graph(sorted((FIXTURES / sub).glob("*.ttl")))


def counts(streams: dict) -> dict:
    return {
        scope: (len(s["refs"]), sum(map(len, s["producers"].values())), sum(map(len, s["consumers"].values())))
        for scope, s in streams.items()
    }


def test_v07_scopes_come_from_workflow_membership():
    g = graph("v07")
    assert observe_graph.workflow_scopes(g) == V07_SCOPES
    # publish node IRIs have no scope segment: the scope is the wf:has membership
    nodes = observe_graph.workflow_node_terms(g, "publish")
    assert [str(n).rsplit("/", 1)[-1] for n in nodes] == ["pub-t1"]
    # Start / End / Artifact are not members (wf_v07 mapping: wf:has -> hasNode without them)
    assert [str(n).rsplit("/", 1)[-1] for n in observe_graph.workflow_node_terms(g, "review")] == ["d1", "t1"]


def test_v07_streams_and_consuming_rails_are_collected():
    g = graph("v07")
    streams = observe_graph.collect_data_streams(g)
    assert counts(streams) == V07_STREAMS
    # same artifact IRI across workflows -> same data ref (cross-workflow link)
    produced = set(streams["collect"]["producers"])
    consumed = set(streams["draft"]["consumers"])
    assert len(produced & consumed) == 1
    # an artifact with wf:locator is keyed by its locator
    assert "local_file:content/draft/issue.md" in streams["review"]["consumers"]
    assert "local_file:content/draft/issue.md" in streams["publish"]["consumers"]  # via Rail reads
    for scope, (refs, _, _) in V07_STREAMS.items():
        assert len(observe_graph.data_keys(g, scope)) == refs


def test_v07_end_to_end_report_and_output_dirs(tmp_path):
    out = tmp_path / "out"
    r = subprocess.run([sys.executable, str(SCRIPT), "--root", str(tmp_path), "--workflow-dir", str(FIXTURES / "v07"),
                        "--output-dir", str(out)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    report = (out / "artifact-stream-report.md").read_text(encoding="utf-8")
    assert "- Workflow scopes: 5" in report
    # one directory per v0.7 scope and no spurious v0.6 scope directory
    assert sorted(p.name for p in out.iterdir() if p.is_dir()) == V07_SCOPES
    index = (out / "workflow-subgraph-index.md").read_text(encoding="utf-8")
    for scope in V07_SCOPES:
        assert f"| `{scope}` |" in index


def test_v06_results_unchanged():
    """Values recorded from the pre-change code on the same fixture."""
    g = graph("v06")
    assert observe_graph.workflow_scopes(g) == ["archive", "intake"]
    streams = observe_graph.collect_data_streams(g)
    got = {s: {"producers": {k: sorted(v) for k, v in d["producers"].items()},
               "consumers": {k: sorted(v) for k, v in d["consumers"].items()}} for s, d in streams.items()}
    assert got == {
        "archive": {"producers": {"deliverable:59e6f6e5b2": ["s1"]}, "consumers": {"deliverable:afe6d7c966": ["s1"]}},
        "intake": {"producers": {"deliverable:459d4d19b5": ["d1"], "local_file:staging/sorted/": ["s1"]},
                   "consumers": {"local_file:inbox/": ["s1"]}},
    }
    assert {s: sorted(observe_graph.data_keys(g, s)) for s in ["archive", "intake"]} == {
        "archive": ["deliverable:59e6f6e5b2", "deliverable:afe6d7c966"],
        "intake": ["deliverable:459d4d19b5", "local_file:inbox/", "local_file:staging/sorted/"],
    }
    assert [str(n).split("#", 1)[1] for n in observe_graph.workflow_node_terms(g)] == [
        "node/archive/s1", "node/intake/d1", "node/intake/s1"]
