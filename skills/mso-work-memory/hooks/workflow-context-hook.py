#!/usr/bin/env python3
"""UserPromptSubmit hook — workflow cursor 가 가리키는 node 의 work-memory
context pack 을 컨텍스트에 주입한다 (UD-0015).

에이전트가 workflow node 에 진입할 때 `wm_context.py cursor set <node> [--ttl ...]`
로 커서를 남기면, 이후 매 발화마다 이 훅이 그 node 의 연관 기억을 주입한다.
즉 검색 키는 사용자 발화가 아니라 **workflow 실행 위치**다.

전달 의미론: Claude Code와 Codex의 UserPromptSubmit plain stdout은 모델
컨텍스트에 주입된다. PreToolUse는 tool 결정 이후라 provisioning에 부적합하다.

커서가 없거나(=workflow 레일 밖 작업) wm_context.py 를 못 찾거나 결과가 비면
**무출력·exit 0**. 절대 프롬프트를 막지 않는다.

v0.16.0 — 점진적 주입:
  - 주입 내용은 `id [type] description` 요약 목록이다. 본문은 `wm_context.py show <id>` 로 펼친다.
  - 커서 node 에 매핑된(entry.node) 기록만 주입한다. 매핑이 없으면 무출력(점수 폴백은 opt-in).
  - 총량 예산을 넘기지 않고, 같은 세션에서 이미 낸 id 는 다시 내지 않는다(stdin 의 session_id 가 있을 때).
  - superseded/invalidated 기록은 제외한다.

환경변수:
  MSO_WORKFLOW_CONTEXT_DISABLED=1   훅 비활성화
  MSO_WORKFLOW_CONTEXT_TOP_K        주입할 entry 수 상한 (기본 3 — 관계 확장 이웃 포함)
  MSO_WORKFLOW_CONTEXT_MAX_CHARS    요약 목록 총량 예산(글자, 기본 1200)
  MSO_WORKFLOW_CONTEXT_FALLBACK     score 로 두면 매핑이 없을 때 점수로 채운다 (기본 none=침묵)
  WORKMEM_DIR                       work-memory 루트 (미설정 시 프로젝트 기본 경로)
  PROJECT_DIR / CODEX_PROJECT_DIR / CLAUDE_PROJECT_DIR  현재 레포 절대경로
"""

from __future__ import annotations
import json
import os
import subprocess
import sys
from pathlib import Path

DEFAULT_TOP_K = "3"
DEFAULT_MAX_CHARS = "1200"
CURSOR_RELS = (
    Path(".mso") / "state" / "workflow-cursor.json",
    Path(".claude") / "state" / "workflow-cursor.json",
)


def _find_wm_context() -> Path | None:
    """copy-form(훅 옆) 우선, 스킬 레이아웃(../scripts/) 폴백."""
    here = Path(__file__).resolve().parent
    for cand in (here / "wm_context.py", here.parent / "scripts" / "wm_context.py"):
        if cand.exists():
            return cand
    return None


def _session_id() -> str | None:
    """UserPromptSubmit stdin(JSON)의 session_id. 없거나 읽을 수 없으면 None — 중복 방지 없이 동작한다."""
    try:
        if sys.stdin is None or sys.stdin.isatty():
            return None
        data = json.loads(sys.stdin.read() or "{}")
    except (OSError, ValueError):
        return None
    sid = data.get("session_id") if isinstance(data, dict) else None
    return str(sid) if sid else None


def _safe(value: str) -> str:
    return "".join(c if c.isalnum() or c in "-_." else "_" for c in value)[:80]


def main() -> None:
    if os.environ.get("MSO_WORKFLOW_CONTEXT_DISABLED") == "1":
        return

    project_dir = Path(
        os.environ.get("PROJECT_DIR")
        or os.environ.get("CODEX_PROJECT_DIR")
        or os.environ.get("CLAUDE_PROJECT_DIR")
        or "."
    )
    cursor_file = next((project_dir / rel for rel in CURSOR_RELS if (project_dir / rel).exists()), None)
    if cursor_file is None:
        return  # workflow 레일 밖 — 침묵

    try:
        cursor = json.loads(cursor_file.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return
    node = (cursor or {}).get("node") if isinstance(cursor, dict) else None
    if not node:
        return

    script = _find_wm_context()
    if script is None:
        return

    # v0.17.0: 커서가 저장소(repo)를 적고 있으면 그 저장소의 work-memory 에서 주입한다 — 전이 기록이 거기에 쓰이기 때문이다.
    cursor_repo = cursor.get("repo")
    if cursor_repo:
        workmem = str(Path(cursor_repo) / "agent-context" / "work-memory")
    else:
        workmem = os.environ.get("WORKMEM_DIR") or str(project_dir / "agent-context" / "work-memory")
    if not Path(workmem).exists():
        return

    cmd = [sys.executable, str(script), "node", "--node", str(node),
           "--top-k", os.environ.get("MSO_WORKFLOW_CONTEXT_TOP_K", DEFAULT_TOP_K),
           "--max-chars", os.environ.get("MSO_WORKFLOW_CONTEXT_MAX_CHARS", DEFAULT_MAX_CHARS),
           "--fallback", "score" if os.environ.get("MSO_WORKFLOW_CONTEXT_FALLBACK") == "score" else "none"]
    sid = _session_id()
    if sid:
        state_dir = cursor_file.parent  # .mso/state (커서와 같은 곳)
        cmd += ["--seen-file", str(state_dir / f"injected-{_safe(sid)}.json")]
    ttl = cursor.get("ttl")
    if ttl and Path(ttl).exists():
        cmd += ["--ttl", str(ttl)]

    try:
        result = subprocess.run(
            cmd, capture_output=True, text=True, timeout=10,
            env={**os.environ, "WORKMEM_DIR": workmem},
        )
    except Exception:
        return
    if result.returncode != 0:
        return

    output = (result.stdout or "").strip()
    if output:
        print(output)


if __name__ == "__main__":
    main()
