"""check_artifact_index.py: workflow artifact 참조 대 index 매핑 점검."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "check_artifact_index.py"

TTL = '''@prefix wf: <https://mso.dev/ontology/workflow#> .
<#A> a wf:Node, wf:Artifact ; wf:locator "Firestore:queue" .
<#B> a wf:Node, wf:Artifact ; wf:locator "reg-target/data.csv" .
<#C> a wf:Node, wf:Artifact ; wf:locator "content/draft/{id}.md" .
<#D> a wf:Node, wf:Artifact ; wf:locator "nowhere/file.md" .
<#E> a wf:Node, wf:Execution ; wf:dirPath "content/" .
'''
INDEX = '''project: {name: p, id: p, description: d, owner: o, updated: "2026-10-05"}
modules:
- id: content
  path: content/
  description: c
  status: active
data_registry:
- id: queue-db
  data_type: database
  locator: "Firestore:queue"
- id: reg-file
  data_type: local_file
  locator: "reg-target/data.csv"
'''


def project(tmp: Path, ttl: str = TTL) -> Path:
    (tmp / "agent-context/index").mkdir(parents=True); (tmp / "agent-context/workflow").mkdir(parents=True)
    (tmp / "agent-context/index/index.yaml").write_text(INDEX, encoding="utf-8")
    (tmp / "agent-context/workflow/w.abox.ttl").write_text(ttl, encoding="utf-8")
    return tmp


def run(root: Path, *a: str):
    return subprocess.run([sys.executable, str(SCRIPT), "--root", str(root), *a], text=True, capture_output=True)


def test_classifies_each_reference(tmp_path):
    out = run(project(tmp_path)).stdout
    assert "mapped-registry" in out and "index:queue-db" in out and "index:reg-file" in out
    rows = [l for l in out.splitlines() if l.startswith("mapped-module")]
    assert len(rows) == 2                            # content/draft/{id}.md, dirPath content/
    assert "unmapped-path" in out and "nowhere/file.md" in out


def test_strict_exit_code_and_suggest(tmp_path):
    root = project(tmp_path)
    assert run(root).returncode == 0
    assert run(root, "--strict").returncode == 1


def test_all_mapped_passes_strict(tmp_path):
    ttl = '@prefix wf: <https://mso.dev/ontology/workflow#> .\n<#A> a wf:Artifact ; wf:locator "Firestore:queue" .\n'
    assert run(project(tmp_path, ttl), "--strict").returncode == 0


def test_suggest_emits_registry_stub_for_external_only(tmp_path):
    ttl = '@prefix wf: <https://mso.dev/ontology/workflow#> .\n<#A> a wf:Artifact ; wf:locator "Storage:drafts/{id}.md" .\n'
    out = run(project(tmp_path, ttl), "--suggest").stdout
    assert "data_type: object_store" in out and 'locator: "Storage:drafts/{id}.md"' in out


def test_ttl_registry_maps_by_directory_prefix_and_id(tmp_path):
    root = project(tmp_path, ('@prefix wf: <https://mso.dev/ontology/workflow#> .\n'
                              '<#A> a wf:Artifact ; wf:locator "alpha/data/" .\n<#B> a wf:Artifact ; wf:locator "a-data" .\n'))
    (root / "agent-context/index/artifacts.abox.ttl").write_text(
        '@prefix wf: <https://mso.dev/ontology/workflow#> .\n@prefix art: <https://mso.dev/id/p/artifact/> .\n'
        'art:a-data a wf:Artifact, wf:RegisteredArtifact ; wf:hasConvention art:a-data_c1 .\n'
        'art:a-data_c1 a wf:ArtifactConvention ; wf:directoryTemplate "alpha/data/[date]/" .\n', encoding="utf-8")
    out = run(root).stdout
    assert len([l for l in out.splitlines() if l.startswith("mapped-registry")]) == 2


# ---------------------------------------------------------------- v0.7 vocabulary (Stream / Task / Rail)
# Fictional data. v0.7 workflows refer to Artifacts by IRI; wf:locator is optional. An Artifact without a
# locator anywhere in the workflow directory counts as a reference by its artifact id (IRI last segment),
# matched against the index registry (wf:RegisteredArtifact ids).
V07_PREFIX = '''@prefix wf: <https://mso.dev/ontology/workflow#> .
@prefix art: <https://mso.dev/id/demo/artifact/> .
@prefix n: <https://mso.dev/ontology/workflow#node/demo/> .
'''
V07_A = V07_PREFIX + '''
<https://mso.dev/ontology/workflow#workflow/demo/gather> a wf:Workflow ; wf:workflowType "base" ; wf:has n:t1 , art:notes , art:summary .
n:t1 a wf:Node , wf:Execution , wf:Task .
art:notes a wf:Node , wf:Artifact .
art:summary a wf:Node , wf:Artifact .
<https://mso.dev/ontology/workflow#stream/demo/a1> a wf:Edge , wf:Stream ; wf:from art:notes ; wf:to n:t1 ; wf:streamType "consumed_by" .
<https://mso.dev/ontology/workflow#stream/demo/a2> a wf:Edge , wf:Stream ; wf:from n:t1 ; wf:to art:summary ; wf:streamType "produces_to" .
'''
# second workflow: uses art:summary declared in the first file, an undeclared art:checklist via Rail reads,
# and an artifact with a locator (counted once, by its locator row)
V07_B = V07_PREFIX + '''
<https://mso.dev/ontology/workflow#workflow/demo/report> a wf:Workflow ; wf:workflowType "base" ; wf:has n:t2 , n:e1 , art:page .
n:t2 a wf:Node , wf:Execution , wf:Task .
n:e1 a wf:Node , wf:Execution , wf:Eval .
art:page a wf:Node , wf:Artifact ; wf:locator "content/page.md" .
<https://mso.dev/ontology/workflow#stream/demo/b1> a wf:Edge , wf:Stream ; wf:from art:summary ; wf:to n:t2 ; wf:streamType "consumed_by" .
<https://mso.dev/ontology/workflow#stream/demo/b2> a wf:Edge , wf:Stream ; wf:from n:t2 ; wf:to art:page ; wf:streamType "produces_to" .
<https://mso.dev/ontology/workflow#rail/demo/b3> a wf:Edge , wf:Rail ; wf:from art:checklist ; wf:to n:t2 ; wf:railType "reads" .
<https://mso.dev/ontology/workflow#rail/demo/b4> a wf:Edge , wf:Rail ; wf:from art:page ; wf:to n:e1 ; wf:railType "measured_by" .
<https://mso.dev/ontology/workflow#rail/demo/b5> a wf:Edge , wf:Rail ; wf:from n:t2 ; wf:to n:e1 ; wf:railType "default" .
'''
REGISTRY = '''@prefix wf: <https://mso.dev/ontology/workflow#> .
<https://mso.dev/id/demo/registry/notes> a wf:RegisteredArtifact .
<https://mso.dev/id/demo/registry/summary> a wf:RegisteredArtifact .
'''


def v07_project(tmp: Path) -> Path:
    root = project(tmp, V07_A)
    (root / "agent-context/workflow/w.abox.ttl").rename(root / "agent-context/workflow/gather.abox.ttl")
    (root / "agent-context/workflow/report.abox.ttl").write_text(V07_B, encoding="utf-8")
    (root / "agent-context/index/artifacts.abox.ttl").write_text(REGISTRY, encoding="utf-8")
    return root


def test_v07_artifact_iris_are_references(tmp_path):
    out = run(v07_project(tmp_path)).stdout
    # gather: notes, summary / report: summary, checklist (id) + page (locator)
    assert "workflow 참조 5건" in out, out
    rows = [l for l in out.splitlines() if l.startswith(("mapped", "unmapped"))]
    artifact_rows = sorted(l.split()[0] + " " + l.split()[-1] for l in rows if " artifact " in l)
    assert artifact_rows == ["mapped-registry index:notes", "mapped-registry index:summary",
                             "mapped-registry index:summary", "unmapped-artifact checklist"]
    assert any(l.startswith("mapped-module") and "content/page.md" in l for l in rows)
    assert not any(" artifact " in l and "page" in l for l in rows)  # page has a locator: no id row


def test_v07_unmapped_artifact_fails_strict(tmp_path):
    assert run(v07_project(tmp_path), "--strict").returncode == 1


def test_v06_reference_count_unchanged(tmp_path):
    """v0.6 literal references only: same count as before v0.7 support (4 locators + 1 dirPath)."""
    out = run(project(tmp_path)).stdout
    assert "workflow 참조 5건" in out and "unmapped-artifact" not in out
