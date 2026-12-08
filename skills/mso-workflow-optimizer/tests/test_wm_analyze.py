import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import analyze_work_memory as awm  # noqa: E402
import wm_analyze as wa  # noqa: E402

NOW = dt.datetime(2026, 10, 7, tzinfo=dt.timezone.utc)
NOW_ISO = NOW.isoformat()
OLD = "2026-07-01T00:00:00Z"


def entry(id_, type_, title="t", text="", tags=None, meta=None, rel=None, created="2026-09-01T00:00:00Z"):
    return {"id": id_, "type": type_, "title": title, "text": text, "tags": tags or [], "created_at": created,
            "author": "agent", "metadata": meta or {}, "relations": rel or []}


def write(root: Path, rows: list[dict]) -> Path:
    wm = root / "agent-context" / "work-memory"
    dirs = {"issue-note": "track-record", "agent-decision": "track-record", "user-decision": "track-record",
            "trouble-shooting": "track-record", "release-note": "release-record",
            "episode": "insight-record", "pattern": "insight-record", "principle": "insight-record"}
    files: dict[Path, list[str]] = {}
    for row in rows:
        files.setdefault(wm / dirs[row["type"]] / f"{row['type']}.jsonl", []).append(json.dumps(row, ensure_ascii=False))
    for path, lines in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return wm


def ids(proposals):
    return {p["id"] for p in proposals}


def test_load_skips_broken_lines_and_reports_them(tmp_path):
    wm = write(tmp_path, [entry("IN-0001", "issue-note")])
    with (wm / "track-record" / "issue-note.jsonl").open("a") as f:
        f.write("{not json}\n")
    loaded = wa.load_entries(wm)
    assert [e["id"] for e in loaded["entries"]] == ["IN-0001"] and loaded["broken_lines"] == ["issue-note.jsonl:2"]


def test_quality_flags_integrity_and_missing_fields(tmp_path):
    rows = [
        entry("IN-0001", "issue-note", meta={"status": "open", "severity": "low", "module": "m"}, rel=[{"type": "resolved-by", "target": "TS-0001"}]),
        entry("IN-0002", "issue-note", meta={"status": "resolved", "severity": "minor"}),
        entry("IN-0003", "issue-note", meta={}),
        entry("TS-0001", "trouble-shooting", meta={}, rel=[{"type": "resolved-by", "target": "IN-9999"}]),
        entry("AD-0001", "agent-decision", meta={"rationale": "x"}),
        entry("AD-0001", "agent-decision", meta={"rationale": "x"}),
        entry("IN-0004", "issue-note", tags=["korean_tax", "Korean-Tax"], meta={"status": "open", "severity": "minor"}),
    ]
    found = ids(wa.analyze_quality(wa.load_entries(write(tmp_path, rows))["entries"], now=NOW))
    assert {"quality:duplicate-ids", "quality:dangling-relations", "quality:issue-missing-fields", "quality:vocab-drift",
            "quality:resolved-without-ts", "quality:open-but-resolved", "quality:ts-missing-fields", "quality:ad-missing-fields",
            "quality:tag-drift"} <= found


def test_promotion_suggests_ep_for_uncovered_cluster_but_not_for_covered_ones(tmp_path):
    same = "등록 순서를 지키지 않아 라벨 스크립트가 신규 개체를 읽지 못했다 abox compile 이후 inject 실행 순서 오류"
    rows = [entry(f"TS-000{i}", "trouble-shooting", title=same, meta={"root_cause": same}) for i in range(1, 5)]
    rows.append(entry("TS-0009", "trouble-shooting", title="전혀 다른 주제 환율 계산 반올림", meta={"root_cause": "반올림 규칙"}))
    entries = wa.load_entries(write(tmp_path, rows))["entries"]
    found = wa.analyze_promotion(entries, now=NOW)
    ep = [p for p in found if p["id"].startswith("promotion:EP")]
    assert len(ep) == 1 and set(ep[0]["evidence"]) == {"TS-0001", "TS-0002", "TS-0003", "TS-0004"}
    covered = entries + [entry("EP-0001", "episode", rel=[{"type": "references", "target": f"TS-000{i}"} for i in range(1, 5)])]
    assert not [p for p in wa.analyze_promotion(covered, now=NOW) if p["id"].startswith("promotion:EP")]


def test_promotion_suggests_pr_for_stable_pattern_and_pt_for_similar_episodes(tmp_path):
    ep_text = "게이트 없이 수동으로 등록해 누락이 반복됐다 검증 순서 자동화 필요"
    rows = [entry("PT-0001", "pattern", meta={"instances": ["EP-0001", "EP-0002", "EP-0003"]}),
            entry("EP-0001", "episode"), entry("EP-0002", "episode"), entry("EP-0003", "episode"),
            entry("EP-0010", "episode", title=ep_text, meta={"what_happened": ep_text}),
            entry("EP-0011", "episode", title=ep_text, meta={"what_happened": ep_text})]
    found = ids(wa.analyze_promotion(wa.load_entries(write(tmp_path, rows))["entries"], now=NOW))
    assert "promotion:PR:PT-0001" in found and any(i.startswith("promotion:PT:EP-0010") for i in found)


def test_workflow_flags_recurring_root_cause_and_module_hotspot(tmp_path):
    cause = "SHACL VALUES 금지 제약을 몰라 검증이 실패했다 pySHACL conforms False 원인 확인 누락"
    rows = [entry("TS-0001", "trouble-shooting", meta={"root_cause": cause, "module": "shacl"}),
            entry("TS-0002", "trouble-shooting", meta={"root_cause": cause + " 재발", "module": "shacl"})]
    rows += [entry(f"IN-000{i}", "issue-note", title=f"서로 다른 문제 {i} 항목{i}", meta={"status": "open", "severity": "critical", "module": "korean_tax"}) for i in range(1, 4)]
    rows += [entry(f"IN-001{i}", "issue-note", title=f"또 다른 이슈 {i} 건{i}", meta={"status": "open", "severity": "minor", "module": "korean-tax"}) for i in range(1, 3)]
    found = ids(wa.analyze_workflow(wa.load_entries(write(tmp_path, rows))["entries"], now=NOW))
    assert "workflow:cause:TS-0001" in found
    assert "workflow:hotspot:korean-tax" in found  # korean_tax 와 korean-tax 를 하나로 센다


def test_stale_flags_missing_paths_only_inside_existing_top_dirs(tmp_path):
    (tmp_path / "ontology").mkdir()
    (tmp_path / "ontology" / "alive.ttl").write_text("x")
    rows = [entry("UD-0001", "user-decision", text="정본은 ontology/gone.ttl 이다"),
            entry("UD-0002", "user-decision", text="ontology/alive.ttl 이 정본"),
            entry("UD-0003", "user-decision", text="모델 qwen/qwen3-1.7b 와 other/place/x.py 는 외부")]
    found = wa.analyze_stale(wa.load_entries(write(tmp_path, rows))["entries"], now=NOW, project_root=tmp_path)
    paths = next(p for p in found if p["id"] == "stale:missing-paths")
    assert paths["evidence"] == ["UD-0001"]


def test_stale_unverified_after_latest_release_and_low_confidence(tmp_path):
    rows = [entry("UD-0001", "user-decision", meta={"scope": "structural"}, created="2026-08-01T00:00:00Z"),
            entry("UD-0002", "user-decision", meta={"scope": "structural"}, created="2026-08-01T00:00:00Z", rel=[{"type": "verified-in", "target": "RN-0001"}]),
            entry("RN-0001", "release-note", created="2026-09-01T00:00:00Z"),
            entry("AD-0001", "agent-decision", meta={"confidence": 0.4}, created=OLD)]
    found = wa.analyze_stale(wa.load_entries(write(tmp_path, rows))["entries"], now=NOW, project_root=None)
    unver = next(p for p in found if p["id"].startswith("stale:unverified-after"))
    assert "UD-0001" in unver["evidence"] and "UD-0002" not in unver["evidence"]
    assert "stale:low-confidence-ad" in ids(found)


def _rows_for_graph():
    same = "순서 오류로 신규 개체 라벨이 주입되지 않았다 abox compile inject 실행 순서"
    return [entry(f"TS-000{i}", "trouble-shooting", title=same, meta={"root_cause": same, "fix_summary": "f"}, rel=[{"type": "resolved-by", "target": "IN-9"}]) for i in range(1, 4)]


def test_run_writes_report_without_touching_work_memory_and_is_deterministic(tmp_path):
    wm = write(tmp_path, _rows_for_graph())
    snapshot = lambda: {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(wm.rglob("*.jsonl"))}
    before = snapshot()
    a = awm.run(wm, tmp_path / "out-a", now=NOW_ISO)
    b = awm.run(wm, tmp_path / "out-b", now=NOW_ISO)
    assert snapshot() == before
    report_a = json.loads(Path(a["report_paths"]["json"]).read_text())
    report_b = json.loads(Path(b["report_paths"]["json"]).read_text())
    assert report_a["proposals"] == report_b["proposals"] and report_a["proposals"]
    md = Path(a["report_paths"]["markdown"]).read_text()
    assert "work-memory 는 수정하지 않았다" in md and "근거:" in md


def test_max_per_kind_limits_proposals(tmp_path):
    rows = [entry(f"IN-00{i}", "issue-note", meta={}) for i in range(1, 8)]
    wm = write(tmp_path, rows)
    full = awm.run(wm, tmp_path / "o1", now=NOW_ISO, max_per_kind=None)["ranked"]
    one = awm.run(wm, tmp_path / "o2", now=NOW_ISO, max_per_kind=1)["ranked"]
    assert len([p for p in full if p["kind"] == "quality"]) > 1 and len([p for p in one if p["kind"] == "quality"]) == 1


def test_draft_pauses_for_control_plane_and_resume_merges_narrative(tmp_path):
    pytest.importorskip("langgraph.checkpoint.sqlite")
    wm = write(tmp_path, _rows_for_graph())
    saver = awm.sqlite_checkpointer(str(tmp_path / "ck.sqlite"))
    params = awm.make_params(wm, tmp_path / "out", now=NOW_ISO)
    paused = awm.start("t", params, saver)
    value = paused["__interrupt__"][0].value
    assert value["reason"] == "awaiting_draft" and Path(value["pack"]).exists()
    pack = json.loads(Path(value["pack"]).read_text())
    assert pack["proposals"] and "expects" in pack
    pid = pack["proposals"][0]["id"]
    done = awm.resume("t", {"summary": "먼저 볼 것: 등록 순서", "proposals": {pid: {"rewrite": "다시 쓴 설명"}}}, saver)
    md = Path(done["report_paths"]["markdown"]).read_text()
    assert "먼저 볼 것: 등록 순서" in md and "다시 쓴 설명" in md and "모델 요약" in md


def test_linear_fallback_without_langgraph_still_writes_report(tmp_path, monkeypatch):
    monkeypatch.setattr(awm, "LANGGRAPH_AVAILABLE", False)
    wm = write(tmp_path, _rows_for_graph())
    result = awm.run(wm, tmp_path / "out", now=NOW_ISO)
    assert Path(result["report_paths"]["json"]).exists() and result["ranked"]


def test_dangling_ignores_ids_in_worklog_and_existing_paths(tmp_path):
    # 회귀: worklog id 와 존재하는 파일 경로 대상은 끊긴 관계가 아니다.
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "plan.md").write_text("x", encoding="utf-8")
    rows = [
        entry("UD-0001", "user-decision", rel=[{"type": "references", "target": "WL-20261006-000001"},
                                               {"type": "references", "target": "docs/plan.md"},
                                               {"type": "references", "target": "docs/missing.md"},
                                               {"type": "references", "target": "IN-9999"}]),
    ]
    wm = write(tmp_path, rows)
    (wm / "worklog").mkdir()
    (wm / "worklog" / "WL-20261006-000001.jsonl").write_text(json.dumps({"id": "WL-20261006-000001"}) + "\n", encoding="utf-8")
    loaded = wa.load_entries(wm)
    pairs = wa.analyze_quality(loaded["entries"], now=NOW, known_ids=set(loaded["known_ids"]), project_root=tmp_path)
    dangling = next(p for p in pairs if p["id"] == "quality:dangling-relations")
    assert {(p["from"], p["to"]) for p in dangling["data"]["pairs"]} == {("UD-0001", "docs/missing.md"), ("UD-0001", "IN-9999")}


def test_path_regex_keeps_full_extension_chain():
    # 회귀: artifacts.abox.ttl 을 artifacts.abox 로 자르지 않는다.
    assert wa.PATH_RE.findall("see agent-context/index/artifacts.abox.ttl, done.") == ["agent-context/index/artifacts.abox.ttl"]


def test_ts_resolution_field_counts_as_fix_summary(tmp_path):
    # 스키마의 trouble-shooting 필드는 resolution 이다. fix_summary 와 같은 뜻으로 본다.
    rows = [entry("TS-0001", "trouble-shooting", meta={"root_cause": "r", "resolution": "fixed"}),
            entry("TS-0002", "trouble-shooting", meta={"root_cause": "r"})]
    found = ids(wa.analyze_quality(wa.load_entries(write(tmp_path, rows))["entries"], now=NOW))
    assert "quality:ts-missing-fields" in found
    loaded = wa.load_entries(write(tmp_path, rows))
    props = wa.analyze_quality(loaded["entries"], now=NOW)
    ts = next(p for p in props if p["id"] == "quality:ts-missing-fields")
    assert ts["evidence"] == ["TS-0002"]


def test_stale_skips_entries_whose_missing_path_was_acknowledged(tmp_path):
    # 사용자가 원본 부재를 확인하고 옛 경로를 그대로 둔 entry 는 stale 제안에서 빠진다. 확인 표시가 없는 entry 는 계속 잡힌다.
    (tmp_path / "docs").mkdir()
    rows = [
        entry("AD-0001", "agent-decision", text="근거: docs/gone.md 를 따른다", meta={"path_missing_acknowledged": "2026-10-12"}),
        entry("AD-0002", "agent-decision", text="근거: docs/gone.md 를 따른다"),
    ]
    props = wa.analyze_stale(wa.load_entries(write(tmp_path, rows))["entries"], now=NOW, project_root=tmp_path)
    missing = next(p for p in props if p["id"] == "stale:missing-paths")
    assert list(missing["data"]["paths"]) == ["AD-0002"]


def test_stale_honors_moved_paths(tmp_path):
    # moved_paths 로 이동이 기록된 옛 경로는 검증 표시가 있거나 새 경로가 실제로 있으면 통과, 둘 다 아니면 계속 잡는다.
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "new.md").write_text("x", encoding="utf-8")
    old = "근거: docs/old.md 를 따른다"
    rows = [
        entry("AD-0001", "agent-decision", text=old, meta={"moved_paths": {"docs/old.md": "docs/gone-too.md"}, "moved_paths_verified": "2026-10-08"}),
        entry("AD-0002", "agent-decision", text=old, meta={"moved_paths": {"docs/old.md": "docs/new.md"}}),
        entry("AD-0003", "agent-decision", text=old, meta={"moved_paths": {"docs/old.md": "docs/gone-too.md"}}),
        entry("AD-0004", "agent-decision", text="근거: docs/other.md", meta={"moved_paths": {"docs/old.md": "docs/new.md"}, "moved_paths_verified": "2026-10-08"}),
        entry("AD-0005", "agent-decision", text=old),
    ]
    props = wa.analyze_stale(wa.load_entries(write(tmp_path, rows))["entries"], now=NOW, project_root=tmp_path)
    missing = next(p for p in props if p["id"] == "stale:missing-paths")
    assert sorted(missing["data"]["paths"]) == ["AD-0003", "AD-0004", "AD-0005"]


def test_optimizer_loads_curated_nt_records_via_wm_store(tmp_path):
    """v0.16.0: 큐레이션 기록은 .nt 다. 옵티마이저가 .nt 의 기록과 id 를 읽는다."""
    import sys as _sys
    _sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "mso-work-memory" / "scripts"))
    import wm_store
    wm = tmp_path / "agent-context" / "work-memory"
    wm_store.append_entry(wm / "track-record" / "issue-note.nt", {
        "id": "IN-000000000001", "type": "issue-note", "description": "d", "content": "c", "tags": [], "created_at": "2026-06-01T00:00:00Z",
        "relations": [], "metadata": {"status": "open", "severity": "minor", "scope": ["repository"]}})
    loaded = wa.load_entries(wm)
    assert [e["id"] for e in loaded["entries"]] == ["IN-000000000001"] and loaded["broken_lines"] == []
    assert "IN-000000000001" in loaded["known_ids"]


# ── v0.18.2 회귀 시험 (가상 픽스처) ──────────────────────────────────────

def _submodule_project(tmp_path):
    (tmp_path / "ontology").mkdir()  # 루트에도 같은 최상위 디렉터리가 있어야 옛 코드가 오탐했다(실제 재현 조건)
    sub = tmp_path / "04.modules" / "tok-mod"
    (sub / "ontology" / "semantic").mkdir(parents=True)
    (sub / "ontology" / "semantic" / "alive.ttl").write_text("x")
    (tmp_path / ".gitmodules").write_text('[submodule "tok-mod"]\n\tpath = 04.modules/tok-mod\n\turl = x\n')
    return sub


def test_stale_resolves_paths_relative_to_submodule_root(tmp_path):
    _submodule_project(tmp_path)
    rows = [entry("UD-0001", "user-decision", text="정본은 ontology/semantic/alive.ttl 이다"),
            entry("UD-0002", "user-decision", text="정본은 ontology/semantic/gone.ttl 이다")]
    found = wa.analyze_stale(wa.load_entries(write(tmp_path, rows))["entries"], now=NOW, project_root=tmp_path)
    paths = next(p for p in found if p["id"] == "stale:missing-paths")
    assert paths["evidence"] == ["UD-0002"]  # 서브모듈에 있는 경로는 오탐하지 않고, 없는 경로는 여전히 잡는다


def test_stale_resolves_paths_via_linked_repos_and_component_hint(tmp_path):
    other = tmp_path / "elsewhere" / "repo-b"
    (other / "docs").mkdir(parents=True)
    (other / "docs" / "spec.md").write_text("x")
    reg = tmp_path / "agent-context" / "work-memory" / "linked-repos.yaml"
    reg.parent.mkdir(parents=True)
    reg.write_text(f"linked_repos:\n  - name: b\n    path: {other}\n")
    (tmp_path / "docs").mkdir()  # 루트에 같은 최상위 디렉터리를 둬서 루트만 보면 오탐이 나는 조건을 만든다
    (tmp_path / "conf").mkdir()
    hinted = tmp_path / "modules" / "c"
    (hinted / "conf").mkdir(parents=True)
    (hinted / "conf" / "a.yaml").write_text("x")
    rows = [entry("UD-0001", "user-decision", text="docs/spec.md 를 따른다"),
            entry("UD-0002", "user-decision", text="conf/a.yaml 을 고친다", meta={"component": "modules/c"})]
    found = wa.analyze_stale(wa.load_entries(write(tmp_path, rows))["entries"], now=NOW, project_root=tmp_path)
    assert "stale:missing-paths" not in ids(found)


def test_promotion_skips_sources_linked_to_episode_from_source_side(tmp_path):
    same = "등록 순서를 지키지 않아 라벨 스크립트가 신규 개체를 읽지 못했다 abox compile 이후 inject 실행 순서 오류"
    rows = [entry(f"IN-01a21b3b7f2{i}", "issue-note", title=same, rel=[{"type": "analyzed-in", "target": "EP-01a253f16f48"}]) for i in range(1, 4)]
    rows.append(entry("EP-01a253f16f48", "episode", title="회고"))
    found = wa.analyze_promotion(wa.load_entries(write(tmp_path, rows))["entries"], now=NOW)
    assert not [p for p in found if p["id"].startswith("promotion:EP")]


def test_promotion_ep_metadata_with_hex_ids_counts_as_covered(tmp_path):
    same = "등록 순서를 지키지 않아 라벨 스크립트가 신규 개체를 읽지 못했다 abox compile 이후 inject 실행 순서 오류"
    rows = [entry(f"TS-01a21b3b7f3{i}", "trouble-shooting", title=same) for i in range(1, 4)]
    rows.append(entry("EP-01a253f16f49", "episode", meta={"spans": "TS-01a21b3b7f31, TS-01a21b3b7f32, TS-01a21b3b7f33"}))
    found = wa.analyze_promotion(wa.load_entries(write(tmp_path, rows))["entries"], now=NOW)
    assert not [p for p in found if p["id"].startswith("promotion:EP")]


def test_list_valued_metadata_does_not_crash_and_matches_by_intersection(tmp_path):
    rows = [entry("UD-0001", "user-decision", meta={"scope": ["structural", "tooling"]}, created="2026-08-01T00:00:00Z"),
            entry("UD-0002", "user-decision", meta={"scope": ["tooling"]}, created="2026-08-01T00:00:00Z"),
            entry("UD-0003", "user-decision", meta={"scope": None}, created="2026-08-01T00:00:00Z"),
            entry("RN-0001", "release-note", created="2026-09-01T00:00:00Z")]
    rows += [entry(f"IN-000{i}", "issue-note", title=f"문제 {i} 항목{i}", meta={"status": ["open"], "severity": ["major"], "component": "m"}) for i in range(1, 4)]
    entries = wa.load_entries(write(tmp_path, rows))["entries"]
    unver = next(p for p in wa.analyze_stale(entries, now=NOW, project_root=None) if p["id"].startswith("stale:unverified-after"))
    assert "UD-0001" in unver["evidence"] and "UD-0002" not in unver["evidence"] and "UD-0003" not in unver["evidence"]
    assert "workflow:hotspot:m" in ids(wa.analyze_workflow(entries, now=NOW))
    wa.analyze_quality(entries, now=NOW)
    assert wa.stats(entries, [])["open_issues"] == 3


# ── v0.18.3: 경로 기준(path_base) ─────────────────────────────────────────

def _common_folder_project(tmp_path):
    """실제 재현 조건: 루트에 없는 최상위 폴더(schema)가 서브모듈 루트에도 있고, 기록의 경로는 그 아래 공통 폴더(ontology/) 기준이다."""
    (tmp_path / "ontology").mkdir()
    sub = tmp_path / "04.modules" / "tok-mod"
    (sub / "schema").mkdir(parents=True)
    (sub / "ontology" / "schema" / "entity").mkdir(parents=True)
    (sub / "ontology" / "schema" / "entity" / "customer.ttl").write_text("x")
    (sub / "other").mkdir()
    (tmp_path / ".gitmodules").write_text('[submodule "tok-mod"]\n\tpath = 04.modules/tok-mod\n\turl = x\n')
    return sub


def _missing(found):
    return next((p for p in found if p["id"] == "stale:missing-paths"), None)


def test_stale_auto_base_resolves_paths_under_submodule_common_folder(tmp_path):
    _common_folder_project(tmp_path)
    rows = [entry("UD-0001", "user-decision", text="정본은 schema/entity/customer.ttl 이다"),
            entry("UD-0002", "user-decision", text="정본은 schema/entity/gone.ttl 이다")]
    found = wa.analyze_stale(wa.load_entries(write(tmp_path, rows))["entries"], now=NOW, project_root=tmp_path)
    assert _missing(found)["evidence"] == ["UD-0002"]  # 공통 폴더 기준 경로는 오탐이 아니고, 진짜 사라진 경로는 여전히 보고


def test_stale_auto_base_is_not_used_when_ambiguous(tmp_path):
    sub = _common_folder_project(tmp_path)
    (sub / "other" / "schema" / "entity").mkdir(parents=True)
    (sub / "other" / "schema" / "entity" / "customer.ttl").write_text("x")  # 같은 경로가 1단계 폴더 두 곳에 있다
    rows = [entry("UD-0001", "user-decision", text="정본은 schema/entity/customer.ttl 이다")]
    found = wa.analyze_stale(wa.load_entries(write(tmp_path, rows))["entries"], now=NOW, project_root=tmp_path)
    assert _missing(found)["evidence"] == ["UD-0001"]


def test_stale_metadata_path_base_takes_precedence_over_auto(tmp_path):
    _common_folder_project(tmp_path)
    rows = [entry("UD-0001", "user-decision", text="schema/entity/customer.ttl", meta={"path_base": "04.modules/tok-mod/ontology"}),
            entry("UD-0002", "user-decision", text="schema/entity/customer.ttl", meta={"path_base": ["04.modules/tok-mod/other"]}),
            entry("UD-0003", "user-decision", text="schema/entity/gone.ttl", meta={"path_base": ["04.modules/tok-mod/ontology"]})]
    found = wa.analyze_stale(wa.load_entries(write(tmp_path, rows))["entries"], now=NOW, project_root=tmp_path)
    # UD-0001: 명시 기준에서 찾음 / UD-0002: 명시 기준이 있으면 자동 보조를 쓰지 않는다 / UD-0003: 진짜 없음
    assert _missing(found)["evidence"] == ["UD-0002", "UD-0003"]


def test_stale_path_bases_from_linked_repos_config(tmp_path):
    sub = _common_folder_project(tmp_path)
    (sub / "other" / "conf").mkdir(parents=True)
    (sub / "conf").mkdir()
    (sub / "other" / "conf" / "a.yaml").write_text("x")
    reg = tmp_path / "agent-context" / "work-memory" / "linked-repos.yaml"
    reg.parent.mkdir(parents=True)
    reg.write_text("path_base_auto: false\npath_bases:\n  tok:\n    - 04.modules/tok-mod/other\n  '*': 04.modules/tok-mod/ontology\n")
    rows = [entry("UD-0001", "user-decision", text="schema/entity/customer.ttl"),              # '*' 기본 기준
            entry("UD-0002", "user-decision", text="conf/a.yaml", meta={"component": "tok"}),   # component 매핑
            entry("UD-0003", "user-decision", text="conf/a.yaml"),                             # 매핑 없음 + 자동 끔
            entry("UD-0004", "user-decision", text="schema/entity/gone.ttl")]
    found = wa.analyze_stale(wa.load_entries(write(tmp_path, rows))["entries"], now=NOW, project_root=tmp_path)
    assert _missing(found)["evidence"] == ["UD-0003", "UD-0004"]


def test_quality_dangling_path_uses_same_path_base_rules(tmp_path):
    _common_folder_project(tmp_path)
    rows = [entry("UD-0001", "user-decision", rel=[{"type": "references", "target": "schema/entity/customer.ttl"}]),
            entry("UD-0002", "user-decision", rel=[{"type": "references", "target": "schema/entity/customer.ttl"}],
                  meta={"path_base": "04.modules/tok-mod/ontology"}),
            entry("UD-0003", "user-decision", rel=[{"type": "references", "target": "schema/entity/gone.ttl"}])]
    data = wa.load_entries(write(tmp_path, rows))
    found = wa.analyze_quality(data["entries"], now=NOW, known_ids=set(data["known_ids"]), project_root=tmp_path)
    dang = next(p for p in found if p["id"] == "quality:dangling-relations")
    assert dang["evidence"] == ["UD-0003"]


def test_path_base_round_trips_through_curated_nt_store(tmp_path):
    """명세에 들어간 path_base 는 .nt 에서 wm:pathBase 로 저장된다. 다시 읽어도 키·값이 유지되고 stale 판정에 쓰인다."""
    import sys as _sys
    _sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "mso-work-memory" / "scripts"))
    import wm_store
    sub = _common_folder_project(tmp_path)
    (sub / "other" / "conf").mkdir(parents=True)
    (sub / "other" / "conf" / "a.yaml").write_text("x")
    (sub / "conf").mkdir()
    wm = tmp_path / "agent-context" / "work-memory"
    for eid, text, base in (("UD-000000000001", "schema/entity/customer.ttl", "04.modules/tok-mod/ontology"),
                            ("UD-000000000002", "conf/a.yaml", ["04.modules/tok-mod/other", "04.modules/tok-mod/ontology"]),
                            ("UD-000000000003", "schema/entity/gone.ttl", ["04.modules/tok-mod/ontology"])):
        wm_store.append_entry(wm / "track-record" / "user-decision.nt", {
            "id": eid, "type": "user-decision", "description": text, "content": text, "tags": [], "created_at": "2026-12-01T00:00:00Z",
            "relations": [], "metadata": {"rationale": "r", "scope": ["repository"], "path_base": base}})
    loaded = {e["id"]: e for e in wa.load_entries(wm)["entries"]}
    assert loaded["UD-000000000001"]["metadata"]["path_base"] in ("04.modules/tok-mod/ontology", ["04.modules/tok-mod/ontology"])
    assert sorted(wa._vals(loaded["UD-000000000002"]["metadata"]["path_base"])) == ["04.modules/tok-mod/ontology", "04.modules/tok-mod/other"]
    found = wa.analyze_stale(list(loaded.values()), now=NOW, project_root=tmp_path)
    assert _missing(found)["evidence"] == ["UD-000000000003"]


def test_declared_but_missing_path_base_still_disables_auto(tmp_path):
    _common_folder_project(tmp_path)
    rows = [entry("UD-0001", "user-decision", text="schema/entity/customer.ttl", meta={"path_base": "04.modules/tok-mod/no-such-dir"})]
    found = wa.analyze_stale(wa.load_entries(write(tmp_path, rows))["entries"], now=NOW, project_root=tmp_path)
    assert _missing(found)["evidence"] == ["UD-0001"]  # 선언이 틀렸으면 추측으로 덮지 않고 보고한다
