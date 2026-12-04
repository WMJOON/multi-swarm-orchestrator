"""scaffold-check.sh: 훅 실행(표준입력에 hook_event_name)은 JSON 으로, 수동 실행은 일반 텍스트로 보고한다.

훅 stdout 을 JSON 으로 파싱하는 Claude Code/Codex 에서 일반 텍스트는 "invalid post-tool-use JSON output" 이 된다.
"""
import json
import os
import subprocess
from pathlib import Path

HOOK = Path(__file__).resolve().parent.parent / "hooks" / "scaffold-check.sh"

STUB_TOOL = """import sys
print("[ERROR] 인덱스와 파일시스템이 어긋남(시험용)")
sys.exit(1)
"""


def _project(tmp_path):
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    idx = tmp_path / "agent-context" / "index"
    idx.mkdir(parents=True)
    (idx / "index.yaml").write_text("modules: []\n", encoding="utf-8")   # 미추적 변경이라 dirty 로 잡힌다
    tool = tmp_path / "sf_node.py"
    tool.write_text(STUB_TOOL, encoding="utf-8")
    return tool


def _run(tmp_path, tool, stdin_text):
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(tmp_path), "MSO_SCAFFOLD_TOOL": str(tool)}
    for k in ("CODEX_PROJECT_DIR", "PROJECT_DIR", "MSO_SCAFFOLD_CHECK_STRICT"):
        env.pop(k, None)
    return subprocess.run(["bash", str(HOOK)], input=stdin_text, capture_output=True, text=True, env=env, cwd=tmp_path)


def test_hook_event_input_gets_json_additional_context(tmp_path):
    tool = _project(tmp_path)
    for event in ("PostToolUse", "SessionStart"):
        out = _run(tmp_path, tool, json.dumps({"hook_event_name": event}))
        assert out.returncode == 0
        data = json.loads(out.stdout)   # 일반 텍스트면 여기서 실패한다
        spec = data["hookSpecificOutput"]
        assert spec["hookEventName"] == event
        assert "[scaffold-check]" in spec["additionalContext"] and "[ERROR]" in spec["additionalContext"]


def test_manual_run_without_event_prints_plain_text(tmp_path):
    tool = _project(tmp_path)
    out = _run(tmp_path, tool, "")
    assert out.returncode == 0
    assert out.stdout.startswith("[scaffold-check]")
    try:
        json.loads(out.stdout)
    except ValueError:
        pass
    else:
        raise AssertionError("수동 실행은 JSON 이 아니라 일반 텍스트여야 한다")


def test_clean_scaffold_stays_silent_in_both_modes(tmp_path):
    tool = _project(tmp_path)
    tool.write_text("print('ok')\n", encoding="utf-8")
    for stdin in (json.dumps({"hook_event_name": "PostToolUse"}), ""):
        out = _run(tmp_path, tool, stdin)
        assert out.returncode == 0 and out.stdout == ""


def test_numbering_conflict_is_reported_by_real_tool(tmp_path):
    """실제 sf_node.py 로: 루트 번호 중복만 있어도(선언·실제 일치) 훅이 [NUMBERING] 을 보고한다."""
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    idx = tmp_path / "agent-context" / "index"
    idx.mkdir(parents=True)
    (idx / "index.abox.ttl").write_text(
        '@prefix wf: <https://mso.dev/ontology/workflow#> .\n@prefix d: <urn:test:dir:> .\n'
        'd:root a wf:Directory ; wf:dirKind "root" ; wf:projectId "p" ; wf:projectName "p" ; wf:description "p" ; '
        'wf:owner "o" ; wf:updated "2026-12-04" ; wf:rootOffset "../.." ; wf:path "./" ; '
        'wf:numberingPattern "^(\\\\d{2})_" .\n'
        'd:a a wf:Directory ; wf:dirKind "module" ; wf:moduleId "00_a" ; wf:path "00_a/" ; wf:description "a" .\n'
        'd:b a wf:Directory ; wf:dirKind "module" ; wf:moduleId "00_b" ; wf:path "00_b/" ; wf:description "b" .\n',
        encoding="utf-8")
    (tmp_path / "00_a").mkdir()
    (tmp_path / "00_b").mkdir()
    tool = Path(__file__).resolve().parents[1] / "scripts" / "sf_node.py"
    out = _run(tmp_path, tool, json.dumps({"hook_event_name": "PostToolUse"}))
    ctx = json.loads(out.stdout)["hookSpecificOutput"]["additionalContext"]
    assert "[NUMBERING]" in ctx and "번호 00: 00_a, 00_b" in ctx, ctx
