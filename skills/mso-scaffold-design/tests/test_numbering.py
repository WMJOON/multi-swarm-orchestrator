"""sf_node.py: project.numbering_pattern(TTL wf:numberingPattern)이 있으면 루트 번호 하나를 디렉토리 하나만 쓴다.

반례(negative fixture):
- 00 을 두 폴더가 쓰면 inventory 가 [NUMBERING] 으로, validate 가 ERROR 로 잡는다.
- 선언되지 않은 폴더가 번호를 다시 만들어도 inventory 가 잡는다.
통과 예:
- 하위 폴더(99_history/*) 안의 번호 중복은 검사하지 않는다.
- 패턴이 없으면 검사하지 않는다(기존 동작).
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "sf_node.py"
LOADER_DIR = Path(__file__).resolve().parents[2] / "mso-workflow-design" / "scripts"

HEAD = '''@prefix wf: <https://mso.dev/ontology/workflow#> .
@prefix d: <urn:test:dir:> .
d:root a wf:Directory ; wf:dirKind "root" ; wf:projectId "p" ; wf:projectName "p" ; wf:description "p" ;
    wf:owner "o" ; wf:updated "2026-12-04" ; wf:rootOffset "../.." ; wf:path "./" {pattern} .
'''
PATTERN = '; wf:numberingPattern "^(\\\\d{2})_"'


def _module(mid: str) -> str:
    key = mid.replace("_", "").replace("-", "")
    return f'd:{key} a wf:Directory ; wf:dirKind "module" ; wf:moduleId "{mid}" ; wf:path "{mid}/" ; wf:description "{mid}" .\n'


def _setup(tmp_path: Path, declared: list[str], on_disk: list[str], pattern: bool = True) -> Path:
    idx = tmp_path / "agent-context" / "index"
    idx.mkdir(parents=True)
    ttl = HEAD.format(pattern=PATTERN if pattern else "") + "".join(_module(m) for m in declared)
    (idx / "index.abox.ttl").write_text(ttl, encoding="utf-8")
    for d in on_disk:
        (tmp_path / d).mkdir(parents=True, exist_ok=True)
    return idx / "index.abox.ttl"


def _run(cmd: str, index: Path, root: Path) -> subprocess.CompletedProcess:
    args = [sys.executable, str(SCRIPT), cmd, str(index)]
    if cmd == "inventory":
        args += ["--root", str(root)]
    return subprocess.run(args, capture_output=True, text=True)


def test_loader_reads_numbering_pattern(tmp_path):
    sys.path.insert(0, str(LOADER_DIR))
    from index_ttl import load_index
    index = _setup(tmp_path, ["00_a"], ["00_a"])
    assert load_index(index)["project"]["numbering_pattern"] == r"^(\d{2})_"


def test_two_dirs_sharing_00_fail(tmp_path):
    mods = ["00_hub", "00_mso", "01_tool"]
    index = _setup(tmp_path, mods, mods)
    inv = _run("inventory", index, tmp_path).stdout
    assert "[NUMBERING]" in inv and "번호 00: 00_hub, 00_mso" in inv, inv
    val = _run("validate", index, tmp_path)
    assert val.returncode == 1 and "번호 00 를 루트 모듈 여럿이 쓴다" in val.stdout, val.stdout


def test_undeclared_duplicate_dir_fails(tmp_path):
    # 이름을 바꾼 뒤 옛 경로로 커밋된 파일이 같은 번호 폴더를 다시 만든 경우
    index = _setup(tmp_path, ["17_report-design"], ["17_report-design", "17_reportlab-design-system"])
    inv = _run("inventory", index, tmp_path).stdout
    assert "번호 17: 17_report-design, 17_reportlab-design-system" in inv, inv
    # 선언끼리는 겹치지 않으므로 validate 는 통과
    assert _run("validate", index, tmp_path).returncode == 0


def test_duplicates_inside_history_pass(tmp_path):
    mods = ["00_mso", "99_history"]
    index = _setup(tmp_path, mods, mods + ["99_history/00_old-a", "99_history/00_old-b"])
    inv = _run("inventory", index, tmp_path).stdout
    assert "[NUMBERING]" not in inv and "✓ 선언과 실제 트리가 일치합니다." in inv, inv


def test_unnumbered_and_meta_dirs_ignored(tmp_path):
    mods = ["00_mso", "_agents_global_links", "workspace"]
    index = _setup(tmp_path, mods, mods)
    assert "[NUMBERING]" not in _run("inventory", index, tmp_path).stdout


def test_no_pattern_means_no_check(tmp_path):
    mods = ["00_hub", "00_mso"]
    index = _setup(tmp_path, mods, mods, pattern=False)
    assert "[NUMBERING]" not in _run("inventory", index, tmp_path).stdout
    assert _run("validate", index, tmp_path).returncode == 0
