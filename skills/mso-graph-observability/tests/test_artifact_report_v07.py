"""artifact-stream-report 의 v0.7 artifact 표시: 이름은 artifact registry id(없으면 IRI 로컬 이름),
유형은 registry 의 wf:hasArtifactType(없으면 wf:artifactType, 그것도 없으면 unregistered).

fixtures/artifact-report-v07: 가상 '주방' workflow 1개와 registry(Table·Tool·Document·EventStore).
수정 전 코드는 모든 v0.7 artifact 를 'deliverable:<해시>' 와 document 로 적었고, registry 에만 선언된
artifact 를 Rail reads 로 읽는 입력(cost-calculator)을 빠뜨렸다.
"""
from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
SCRIPT = SCRIPTS / "observe_graph.py"
REPO = Path(__file__).resolve().parent / "fixtures" / "artifact-report-v07"
SPEC = importlib.util.spec_from_file_location("observe_graph_artifact_report", SCRIPT)
observe_graph = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(observe_graph)


def streams():
    graph = observe_graph.parse_graph(sorted((REPO / "agent-context" / "workflow").glob("*.ttl")))
    return observe_graph.collect_data_streams(graph, observe_graph.load_data_registry(REPO))["kitchen"]


def test_registry_loaded_with_types_and_labels():
    reg = observe_graph.load_artifact_registry(REPO)
    got = {v["id"]: (v["artifact_type"], v["label"]) for v in reg.values()}
    assert got == {
        "ingredient-prices": ("table", "Ingredient price sheet"),
        "cost-calculator": ("tool", "Cost calculator"),
        "menu-draft": ("document", ""),
        "recipe-log": ("event_store", "Recipe log"),
    }


def test_v07_artifact_names_and_types():
    s = streams()
    got = {k: (r["artifact_type"], r["detail"]) for k, r in s["refs"].items()}
    assert got == {
        "ingredient-prices": ("table", "Ingredient price sheet"),
        "cost-calculator": ("tool", "Cost calculator"),       # Rail reads from a registry-only artifact
        "menu-draft": ("document", "Menu draft (workflow label)"),  # no registry label -> workflow label
        "recipe-log": ("event_store", "Recipe log"),
        "plating-notes": ("unregistered", "Plating notes"),   # not in registry, no wf:artifactType
        "photo-set": ("media", "Dish photos"),                 # not in registry, explicit wf:artifactType wins
    }
    assert not any(k.startswith("deliverable:") for k in s["refs"])
    assert sorted(s["consumers"]["cost-calculator"]) == ["t1"]


def test_report_rows(tmp_path):
    out = tmp_path / "out"
    r = subprocess.run([sys.executable, str(SCRIPT), "--root", str(REPO), "--output-dir", str(out)],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    report = (out / "artifact-stream-report.md").read_text(encoding="utf-8")
    assert "deliverable:" not in report
    assert "| `kitchen` | table | Tool + Agent | `ingredient-prices` | t1 | Ingredient price sheet | external input (table) |" in report
    assert "| `kitchen` | tool | Agent + Eval | `cost-calculator` | t1 | Cost calculator | external input (tool) |" in report
    assert "| `kitchen` | unregistered | - | `plating-notes` | t2 | Plating notes | unregistered artifact |" in report
    assert "| `kitchen` | event_store | Agent | `recipe-log` | t1 | Recipe log | missing agent consumer for event_store |" in report
    assert "- Unregistered v0.7 artifacts (not in agent-context/index registry): 1" in report


def test_without_registry_falls_back_to_local_names(tmp_path):
    """registry 가 없으면 모든 v0.7 artifact 가 IRI 로컬 이름 + unregistered(명시 wf:artifactType 은 유지)."""
    graph = observe_graph.parse_graph(sorted((REPO / "agent-context" / "workflow").glob("*.ttl")))
    s = observe_graph.collect_data_streams(graph, observe_graph.load_data_registry(tmp_path))["kitchen"]
    got = {k: r["artifact_type"] for k, r in s["refs"].items()}
    assert got == {"ingredient-prices": "unregistered", "menu-draft": "unregistered", "recipe-log": "unregistered",
                   "plating-notes": "unregistered", "photo-set": "media"}  # cost-calculator: untyped, Rail not counted
