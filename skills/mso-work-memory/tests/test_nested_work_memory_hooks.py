"""Nested Git repository support for MSO work-memory hooks."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path


HOOKS = Path(__file__).resolve().parents[1] / "hooks"


def run(*args: str, cwd: Path, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        args,
        cwd=cwd,
        env=env,
        check=True,
        text=True,
        capture_output=True,
    )


def init_git(path: Path) -> None:
    run("git", "init", "-q", cwd=path)
    run("git", "config", "user.email", "test@example.invalid", cwd=path)
    run("git", "config", "user.name", "MSO Test", cwd=path)


def test_commit_hook_commits_to_nested_work_memory_repository(tmp_path: Path) -> None:
    project = tmp_path / "project"
    project.mkdir()
    init_git(project)
    (project / "README.md").write_text("root\n", encoding="utf-8")
    run("git", "add", "README.md", cwd=project)
    run("git", "commit", "-qm", "root", cwd=project)

    nested = project / "agent-context"
    nested.mkdir()
    init_git(nested)
    workmem = nested / "work-memory"
    workmem.mkdir()
    note = workmem / "issue-note.jsonl"
    note.write_text('{"id":"IN-0001"}\n', encoding="utf-8")
    run("git", "add", "work-memory", cwd=nested)
    run("git", "commit", "-qm", "initial work-memory", cwd=nested)

    note.write_text('{"id":"IN-0001"}\n{"id":"IN-0002"}\n', encoding="utf-8")
    env = {
        **os.environ,
        "PROJECT_DIR": str(project),
        "WORKMEM_DIR": str(workmem),
    }
    subprocess.run(
        ["bash", str(HOOKS / "commit-work-memory.sh")],
        cwd=project,
        env=env,
        check=True,
        text=True,
        capture_output=True,
    )

    assert run("git", "status", "--short", "--", "work-memory", cwd=nested).stdout == ""
    assert "chore(work-memory): auto log trail [hook]" in run(
        "git", "log", "-1", "--format=%s", cwd=nested
    ).stdout
    assert "auto log trail" not in run("git", "log", "-1", "--format=%s", cwd=project).stdout


def test_check_hook_accepts_nested_work_memory_repository(tmp_path: Path) -> None:
    project = tmp_path / "project"
    project.mkdir()
    init_git(project)

    nested = project / "agent-context"
    nested.mkdir()
    init_git(nested)
    workmem = nested / "work-memory"
    (workmem / "track-record").mkdir(parents=True)
    (workmem / "insight-record").mkdir()
    (workmem / "schema.yaml").write_text("version: '1'\n", encoding="utf-8")
    run("git", "add", "work-memory", cwd=nested)
    run("git", "commit", "-qm", "initial work-memory", cwd=nested)

    env = {
        **os.environ,
        "PROJECT_DIR": str(project),
        "WORKMEM_DIR": str(workmem),
        "WM_WORTHY_PATHS": "workflow index",
    }
    result = subprocess.run(
        ["bash", str(HOOKS / "work-memory-check.sh")],
        cwd=project,
        env=env,
        input='{"hook_event_name":"SessionStart"}',
        check=True,
        text=True,
        capture_output=True,
    )
    assert result.returncode == 0


def test_commit_hook_skips_new_icloud_conflict_copies(tmp_path: Path) -> None:
    project = tmp_path / "project"
    workmem = project / "agent-context" / "work-memory"
    (workmem / "auditlog").mkdir(parents=True)
    (workmem / "track-record").mkdir()
    init_git(project)
    log = workmem / "auditlog" / "AU-1.jsonl"
    log.write_text('{"id":"AU-1"}\n', encoding="utf-8")
    run("git", "add", "-A", cwd=project)
    run("git", "commit", "-qm", "init", cwd=project)

    log.write_text('{"id":"AU-1"}\n{"id":"AU-2"}\n', encoding="utf-8")
    (workmem / "auditlog" / "AU-1 2.jsonl").write_text('{"id":"AU-1"}\n', encoding="utf-8")
    (workmem / "track-record" / "user-decision 3.nt").write_text("x\n", encoding="utf-8")
    (workmem / "track-record" / ".gitkeep 2").write_text("", encoding="utf-8")
    (workmem / "track-record" / "v1.2.nt").write_text("y\n", encoding="utf-8")
    env = {**os.environ, "PROJECT_DIR": str(project), "WORKMEM_DIR": str(workmem), "MSO_WM_LINKED": "0"}
    subprocess.run(["bash", str(HOOKS / "commit-work-memory.sh")], cwd=project, env=env,
                   check=True, text=True, capture_output=True)

    committed = run("git", "show", "--name-only", "--format=", "HEAD", cwd=project).stdout.split("\n")
    assert "agent-context/work-memory/auditlog/AU-1.jsonl" in committed
    assert "agent-context/work-memory/track-record/v1.2.nt" in committed
    assert not any(" 2" in f or " 3" in f for f in committed)
    untracked = run("git", "status", "--porcelain", "--untracked-files=all", cwd=project).stdout
    assert "AU-1 2.jsonl" in untracked and "user-decision 3.nt" in untracked and ".gitkeep 2" in untracked
