"""artifact_registry.py — artifact 레지스트리 파일 탐색(두 검증기 공용).

레지스트리는 한 파일이 아니라 `agent-context/index/*.abox.ttl` 전체의 합집합 그래프다(파일 분할·이동 자유, 순서 무관).
같은 IRI 를 두 파일이 서로 다르게 정의하면 합쳐진 그래프에서 기존 SHACL 규칙(규약 세 요소 1개씩 등)이 Violation 으로 잡는다.
"""
from __future__ import annotations

from pathlib import Path

INDEX_REL = Path("agent-context") / "index"


def index_dir_files(index_dir: Path) -> list[Path]:
    """index 디렉터리 직속의 *.abox.ttl (이름순, 순서는 결과에 영향이 없다)."""
    return sorted(p for p in index_dir.glob("*.abox.ttl") if p.is_file()) if index_dir.is_dir() else []


def expand_registry_args(root: Path, args: list[str] | None) -> list[Path]:
    """--registry 값들(여러 번 지정 가능)을 파일 목록으로 푼다. 디렉터리는 그 안의 *.abox.ttl, 없으면 index 디렉터리 전체."""
    if not args:
        return index_dir_files(root / INDEX_REL)
    out: list[Path] = []
    for a in args:
        p = (root / a)
        found = index_dir_files(p) if p.is_dir() else ([p] if p.is_file() else [])
        for f in found:
            if f.resolve() not in {x.resolve() for x in out}:
                out.append(f)
    return out


def find_index_dir(start: Path, levels: int = 4) -> Path | None:
    """start(파일 또는 디렉터리)에서 위로 올라가며 레지스트리가 있는 index 디렉터리(`index/` 또는 `agent-context/index/`)를 찾는다."""
    start = start.resolve()
    base0 = start if start.is_dir() else start.parent
    for base in (base0, *list(base0.parents)[:levels - 1]):
        for rel in (Path("index"), INDEX_REL):
            cand = base / rel
            if index_dir_files(cand):
                return cand
    return None
