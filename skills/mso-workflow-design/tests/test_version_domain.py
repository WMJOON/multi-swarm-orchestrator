"""v0.19.0: wf:version domain 충돌 정비 회귀 시험.

- TBox 에 wf:version 의 rdfs:domain 이 없어야 한다 (여러 domain → 교집합 타입 추론).
- RDFS 추론 뒤에도 wf:version 을 가진 Workflow 가 Project·Directory 로 분류되지 않아야 한다.
- wf:VersionSubjectShape 가 허용 대상(Project·Directory·Workflow·Artifact) 밖의 주어를 잡아야 한다.
"""
from pathlib import Path

import pytest

rdflib = pytest.importorskip("rdflib")
pyshacl = pytest.importorskip("pyshacl")
from rdflib import RDF, RDFS, Namespace  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
TBOX = ROOT / "references" / "tbox"
SHAPES = ROOT / "references" / "shapes"
WF = Namespace("https://mso.dev/ontology/workflow#")
PFX = "@prefix wf: <https://mso.dev/ontology/workflow#> . @prefix ex: <https://example.org/> .\n"
TBOX_FILES = ["workflow-tbox.ttl", "workflow-tbox-v07.ttl", "workflow-artifact-layer-tbox.ttl"]


def _tbox():
    g = rdflib.Graph()
    for f in TBOX_FILES:
        g.parse(TBOX / f, format="turtle")
    return g


def test_version_has_no_domain():
    g = _tbox()
    assert list(g.objects(WF.version, RDFS.domain)) == []


def test_rdfs_inference_does_not_retype_workflow():
    from owlrl import DeductiveClosure, RDFS_Semantics  # pyshacl 의존성
    g = _tbox()
    g.parse(data=PFX + 'ex:W a wf:Workflow ; wf:version "1.0.0" .', format="turtle")
    DeductiveClosure(RDFS_Semantics).expand(g)
    types = set(g.objects(rdflib.URIRef("https://example.org/W"), RDF.type))
    assert WF.Project not in types and WF.Directory not in types


@pytest.mark.parametrize("shapes", ["workflow-shapes.ttl", "workflow-shapes-v07.ttl"])
@pytest.mark.parametrize("data,ok", [
    ('ex:a a wf:Workflow ; wf:version "1" .', True),
    ('ex:a a wf:Project ; wf:version "1" .', True),
    ('ex:a a wf:Directory ; wf:version "1" .', True),
    ('ex:a a wf:Artifact ; wf:version "1" .', True),
    ('ex:a a wf:Step ; wf:version "1" .', False),
    ('ex:a wf:version "1" .', False),
])
def test_version_subject_shape(shapes, data, ok):
    sg = rdflib.Graph().parse(SHAPES / shapes, format="turtle")
    keep = rdflib.Graph()
    for t in sg.triples((WF.VersionSubjectShape, None, None)):
        keep.add(t)
    for s, p, o in sg:  # sh:or 리스트·blank node 포함
        if isinstance(s, rdflib.BNode):
            keep.add((s, p, o))
    dg = rdflib.Graph().parse(data=PFX + data, format="turtle")
    conforms, _, _ = pyshacl.validate(dg, shacl_graph=keep, inference="none")
    assert conforms is ok
