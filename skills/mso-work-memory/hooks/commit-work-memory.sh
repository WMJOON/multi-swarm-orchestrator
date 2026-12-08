#!/usr/bin/env bash
# commit-work-memory.sh  (mso-work-memory)
# work-memory 변경분(auditlog, 수동 worklog, track/insight)을 커밋한다. 항상 exit 0 (non-blocking).
#
# ── 존재 이유 ────────────────────────────────────────────────────────────
# auditlog 는 PostToolUse(Bash|Edit|Write) 에서 append 된다. 따라서 에이전트가
# `git commit` 을 Bash 로 실행하면 그 커밋 행위 자체가 다시 auditlog 를 남겨
# 트리가 영구히 dirty 해진다 — 손으로는 절대 못 끊는 루프. 커밋을 "훅" 안에서
# 하면 그것은 Tool 호출이 아니라 PostToolUse 를 재트리거하지 않으므로, 커밋이
# 새 로그를 남기지 않는다. 즉 "로그 저장 → (훅)커밋 → 커밋은 로그 안 남김".
#
# ── 배치 ────────────────────────────────────────────────────────────────
# Stop / PreCompact 에서 호출한다. Stop hook 은 worklog 를 생성하지 않는다.
# worklog 는 workflow TTL node 실행을 명시할 수 있을 때 수동으로 남긴다.
#
# ── 경계 ────────────────────────────────────────────────────────────────
#  - 커밋 대상은 WORKMEM_DIR 경로뿐 — 코드/문서 변경은 절대 자동 커밋하지 않는다.
#  - push 는 하지 않는다 (원격 반영은 수동/별도 정책).
#  - 연관 저장소: <root>/agent-context/work-memory/linked-repos.yaml 에서 autocommit: true 로 켠
#    저장소의 work-memory 도 각자의 git 에서 같은 방식으로 커밋한다(wm_repos.py). 서브모듈 포인터,
#    다른 경로의 변경은 건드리지 않는다. MSO_WM_LINKED=0 으로 이 확장만 끌 수 있다.
#  - git repo 가 아니거나 변경이 없으면 조용히 종료.
#
# 환경변수:
#   WORKMEM_DIR         work-memory 루트 (미설정 시 <root>/agent-context/work-memory)
#   CLAUDE_PROJECT_DIR / CODEX_PROJECT_DIR / PROJECT_DIR  프로젝트 루트
#   MSO_WM_AUTOCOMMIT=0 으로 비활성화 가능 (기본 활성).
set -uo pipefail

[ "${MSO_WM_AUTOCOMMIT:-1}" = "0" ] && exit 0

ROOT="${CLAUDE_PROJECT_DIR:-${CODEX_PROJECT_DIR:-${PROJECT_DIR:-$(git rev-parse --show-toplevel 2>/dev/null || pwd)}}}"
WM="${WORKMEM_DIR:-$ROOT/agent-context/work-memory}"

# 한 work-memory 디렉토리를 그 소유 저장소에서 커밋한다. 실패해도 훅은 막지 않는다.
commit_one() {
  local wm="$1" repo rel
  [ -d "$wm" ] || return 0
  # work-memory가 프로젝트 루트와 다른 중첩 저장소에 있을 수 있다. 이 경우
  # 루트 저장소에는 해당 경로가 gitlink/비추적 경로로만 보이므로, 실제 소유
  # 저장소를 기준으로 stage/commit 해야 한다.
  repo=$(git -C "$wm" rev-parse --show-toplevel 2>/dev/null) || return 0
  git -C "$repo" rev-parse --is-inside-work-tree >/dev/null 2>&1 || return 0
  # work-memory 경로를 repo 루트 상대 pathspec 으로 변환 (절대경로 박지 않음).
  rel=$(python3 -c 'import os,sys; print(os.path.relpath(sys.argv[1], sys.argv[2]))' "$wm" "$repo" 2>/dev/null) || rel="work-memory"
  git -C "$repo" add -- "$rel" 2>/dev/null || return 0
  # iCloud/Finder 충돌 사본("이름 2.jsonl", ".gitkeep 2")은 새로 추가하지 않는다. 다른 기기에서 생긴 사본이
  # 폴더째 add 로 휩쓸려 들어가 같은 기록이 두 번 커밋된 사고가 있었다(2026-12-08). 이미 추적 중인 파일은 그대로 둔다.
  git -C "$repo" diff --cached --name-only --diff-filter=A -z -- "$rel" 2>/dev/null \
    | while IFS= read -r -d '' _f; do
        case "${_f##*/}" in
          *\ [0-9]|*\ [0-9][0-9]|*\ [0-9].*|*\ [0-9][0-9].*) git -C "$repo" reset -q -- "$_f" 2>/dev/null ;;
        esac
      done
  if ! git -C "$repo" diff --cached --quiet -- "$rel" 2>/dev/null; then
    git -C "$repo" commit -q -m "chore(work-memory): auto log trail [hook]" -- "$rel" 2>/dev/null || true
  fi
  return 0
}

commit_one "$WM"

# 연관 저장소(autocommit: true)
if [ "${MSO_WM_LINKED:-1}" != "0" ]; then
  HOOK_DIR="$(cd "$(dirname "$0")" && pwd)"
  HELPER=""
  for c in "$HOOK_DIR/../scripts/wm_repos.py" "$HOOK_DIR/wm_repos.py" "$HOME/.claude/skills/mso-work-memory/scripts/wm_repos.py"; do
    [ -f "$c" ] && { HELPER="$c"; break; }
  done
  if [ -n "$HELPER" ]; then
    python3 "$HELPER" list --root "$ROOT" --tsv --autocommit 2>/dev/null | while IFS=$'\t' read -r _name _wm _auto; do
      [ -n "$_wm" ] && [ "$_wm" != "$WM" ] && commit_one "$_wm"
    done
  fi
fi
exit 0
