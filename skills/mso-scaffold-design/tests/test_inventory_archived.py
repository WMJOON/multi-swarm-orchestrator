"""sf_node.py inventory: wf:status "deprecated" 모듈·하위 디렉터리는 MISSING 에서 빼고 [ARCHIVED] 에 표시한다.

반례(negative fixture): active 인데 없는 항목은 계속 MISSING 으로 걸려야 한다.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "sf_node.py"
LOADER_DIR = Path(__file__).resolve().parents[2] / "mso-workflow-design" / "scripts"

TTL = '''@prefix wf: <https://mso.dev/ontology/workflow#> .
@prefix d: <urn:test:dir:> .
d:root a wf:Directory ; wf:dirKind "root" ; wf:projectId "p" ; wf:projectName "p" ; wf:rootOffset "../.." ; wf:path "./" .
d:live a wf:Directory ; wf:dirKind "module" ; wf:moduleId "live" ; wf:path "live/" ; wf:status "active" .
d:gone a wf:Directory ; wf:dirKind "module" ; wf:moduleId "gone" ; wf:path "gone/" ; wf:status "active" .
d:old a wf:Directory ; wf:dirKind "module" ; wf:moduleId "old" ; wf:path "old/" ; wf:status "deprecated" .
d:s1 a wf:Directory ; wf:dirKind "subdir" ; wf:moduleId "live" ; wf:subdirPath "keep/" ; wf:status "active" .
d:s2 a wf:Directory ; wf:dirKind "subdir" ; wf:moduleId "live" ; wf:subdirPath "lost/" ; wf:status "active" .
d:s3 a wf:Directory ; wf:dirKind "subdir" ; wf:moduleId "live" ; wf:subdirPath "retired/" ; wf:status "deprecated" .
'''


def _run(tmp_path: Path) -> str:
    idx = tmp_path / "agent-context" / "index"
    idx.mkdir(parents=True)
    (idx / "index.abox.ttl").write_text(TTL, encoding="utf-8")
    (tmp_path / "live" / "keep").mkdir(parents=True)
    r = subprocess.run(
        [sys.executable, str(SCRIPT), "inventory", str(idx / "index.abox.ttl"), "--root", str(tmp_path)],
        capture_output=True, text=True, check=True,
    )
    return r.stdout


def _section(out: str, head: str) -> str:
    if head not in out:
        return ""
    body = out.split(head, 1)[1]
    return body.split("\n\n", 1)[0]


def test_loader_keeps_subdir_status():
    sys.path.insert(0, str(LOADER_DIR))
    from index_ttl import load_index
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "i.ttl"
        p.write_text(TTL, encoding="utf-8")
        mods = {m["id"]: m for m in load_index(p)["modules"]}
    subs = {s["path"]: s.get("status") for s in mods["live"]["subdirs"]}
    assert subs == {"keep/": "active", "lost/": "active", "retired/": "deprecated"}


def test_active_missing_still_reported(tmp_path):
    missing = _section(_run(tmp_path), "[MISSING]")
    assert "module: gone/" in missing
    assert "subdir: live/lost" in missing


def test_deprecated_missing_excluded_and_archived(tmp_path):
    out = _run(tmp_path)
    missing = _section(out, "[MISSING]")
    assert "old" not in missing and "retired" not in missing
    archived = _section(out, "[ARCHIVED]")
    assert "(2개)" in archived
    assert "module: old/" in archived
    assert "subdir: live/retired" in archived
