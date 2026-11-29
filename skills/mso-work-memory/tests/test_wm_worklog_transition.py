"""워크플로 노드 전이(cursor set --repo) → 해당 저장소 worklog/worklog.nt 기록 (v0.17.0).

검증:
  - WL 은 --repo 저장소에 쓰이고 현재 세션 저장소에는 쓰이지 않는다.
  - 해석 못 하는 노드·work-memory 없는 저장소는 아무것도 쓰지 않고 종료 코드 1.
  - 같은 저장소 안의 연속 전이는 fromNodeIri 를 남긴다.
  - 결과 .nt 는 rdflib 로 파싱되고 SHACL 을 통과한다.
  - 훅은 커서가 가리키는 저장소의 work-memory 에서 주입한다.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from rdflib import Graph

SKILL = Path(__file__).resolve().parent.parent
WM_CONTEXT = SKILL / "scripts" / "wm_context.py"
HOOK = SKILL / "hooks" / "workflow-context-hook.py"
REFS = SKILL / "references"
WF_FIXTURE = Path(__file__).resolve().parent / "fixtures" / "worklog_workflow" / "workflow-sample.abox.ttl"


def _make_repo(root: Path) -> Path:
    (root / "agent-context" / "workflow").mkdir(parents=True)
    (root / "agent-context" / "work-memory").mkdir(parents=True)
    (root / "agent-context" / "workflow" / "workflow-sample.abox.ttl").write_text(WF_FIXTURE.read_text(encoding="utf-8"), encoding="utf-8")
    return root


def _run(*args: str, session: Path, stdin: str = "") -> subprocess.CompletedProcess:
    env = {**os.environ, "PROJECT_DIR": str(session), "CLAUDE_PROJECT_DIR": str(session)}
    env.pop("WORKMEM_DIR", None)
    return subprocess.run([sys.executable, str(WM_CONTEXT), *args], capture_output=True, text=True, env=env, input=stdin)


def _nt(repo: Path) -> Path:
    return repo / "agent-context" / "work-memory" / "worklog" / "worklog.nt"


@pytest.fixture()
def wf_fixture_ok():
    assert WF_FIXTURE.is_file(), "fixture 가 있어야 한다"


def test_transition_lands_in_target_repo_not_session(tmp_path, wf_fixture_ok):
    session = tmp_path / "session"; session.mkdir()
    target = _make_repo(tmp_path / "target")
    r = _run("cursor", "set", "s-010", "--repo", str(target), session=session)
    assert r.returncode == 0, r.stderr
    assert _nt(target).is_file()
    assert "WL-" in _nt(target).read_text(encoding="utf-8")
    assert not (session / "agent-context").exists()          # 세션 저장소에는 아무것도 쓰지 않는다


def test_unresolved_node_writes_nothing(tmp_path, wf_fixture_ok):
    session = tmp_path / "session"; session.mkdir()
    target = _make_repo(tmp_path / "target")
    r = _run("cursor", "set", "no-such-node", "--repo", str(target), session=session)
    assert r.returncode == 1
    assert not _nt(target).exists()
    assert not (session / ".mso" / "state" / "workflow-cursor.json").exists()


def test_repo_without_work_memory_writes_nothing(tmp_path, wf_fixture_ok):
    session = tmp_path / "session"; session.mkdir()
    target = _make_repo(tmp_path / "target")
    (target / "agent-context" / "work-memory").rmdir()
    r = _run("cursor", "set", "s-010", "--repo", str(target), session=session)
    assert r.returncode == 1
    assert not (session / ".mso" / "state" / "workflow-cursor.json").exists()


def test_consecutive_transitions_record_from_node(tmp_path, wf_fixture_ok):
    session = tmp_path / "session"; session.mkdir()
    target = _make_repo(tmp_path / "target")
    assert _run("cursor", "set", "s-010", "--repo", str(target), session=session).returncode == 0
    assert _run("cursor", "set", "s-020", "--repo", str(target), session=session).returncode == 0
    g = Graph().parse(_nt(target), format="nt")
    from_triples = [o for _, _, o in g.triples((None, _pred("fromNode"), None))]
    assert len(from_triples) == 1
    assert str(from_triples[0]).endswith("node/sample/s-010")


def test_nt_parses_and_conforms_to_shacl(tmp_path, wf_fixture_ok):
    pyshacl = pytest.importorskip("pyshacl")
    session = tmp_path / "session"; session.mkdir()
    target = _make_repo(tmp_path / "target")
    assert _run("cursor", "set", "s-010", "--repo", str(target), session=session).returncode == 0
    data = Graph().parse(_nt(target), format="nt")
    shapes = Graph().parse(REFS / "shapes" / "work-memory-metadata-shapes.ttl", format="turtle")
    onto = Graph()
    for f in ("tbox/work-memory-metadata-tbox.ttl", "tbox/work-memory-tbox.ttl"):
        onto += Graph().parse(REFS / f, format="turtle")
    ok, _, report = pyshacl.validate(data, shacl_graph=shapes, ont_graph=onto, inference="rdfs")
    assert ok, report


def test_context_hook_reads_the_cursor_repo_work_memory(tmp_path, wf_fixture_ok):
    session = tmp_path / "session"; session.mkdir()
    target = _make_repo(tmp_path / "target")
    assert _run("cursor", "set", "s-020", "--repo", str(target), session=session).returncode == 0
    env = {**os.environ, "PROJECT_DIR": str(session), "CLAUDE_PROJECT_DIR": str(session)}
    env.pop("WORKMEM_DIR", None)
    r = subprocess.run([sys.executable, str(HOOK)], capture_output=True, text=True, env=env,
                       input=json.dumps({"session_id": "t", "prompt": "구현"}))
    assert r.returncode == 0
    assert "워크플로 노드 진입: s-020" in r.stdout


def _pred(local: str):
    from rdflib import URIRef
    return URIRef(f"https://mso.dev/ontology/work-memory#{local}")


def test_copy_form_scripts_dir_resolves_wf_resolve_alongside(tmp_path, wf_fixture_ok):
    """copy-form(.claude/scripts): wm_context·wm_store·metadata-spec·wf_resolve 가 한 디렉터리에 있으면 cursor set --repo 가 된다."""
    import shutil
    copy = tmp_path / "project" / ".claude" / "scripts"
    copy.mkdir(parents=True)
    for name in ("wm_context.py", "wm_store.py", "wf_resolve.py"):
        src = SKILL / "scripts" / name if name != "wf_resolve.py" else SKILL.parent / "mso-workflow-design" / "scripts" / name
        shutil.copy(src, copy / name)
    shutil.copy(SKILL / "references" / "metadata-spec.json", copy / "metadata-spec.json")
    session = tmp_path / "session"; session.mkdir()
    target = _make_repo(tmp_path / "target")
    env = {**os.environ, "PROJECT_DIR": str(session), "CLAUDE_PROJECT_DIR": str(session)}
    env.pop("WORKMEM_DIR", None)
    r = subprocess.run([sys.executable, str(copy / "wm_context.py"), "cursor", "set", "s-010", "--repo", str(target)],
                       capture_output=True, text=True, env=env)
    assert r.returncode == 0, r.stderr
    assert _nt(target).is_file()
