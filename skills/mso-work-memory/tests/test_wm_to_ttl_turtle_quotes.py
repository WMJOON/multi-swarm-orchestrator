"""wm_to_ttl.serialize_turtle 이 규격에 맞는 Turtle 을 낸다: 내용이 큰따옴표로 끝나는 긴 문자열 (IN-01a22aed50d4).

rdflib 직렬화만으로는 그런 문자열을 따옴표 4개 연속으로 닫는다. rdflib 파서는 읽지만 PyOxigraph 는 실패한다.
"""
import sys
from pathlib import Path

import pytest
from rdflib import Graph, Literal, Namespace

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))
import wm_to_ttl  # noqa: E402

EX = Namespace("https://example.org/t#")

CASES = [
    '줄 하나\n둘째 줄 "인용"',                 # 큰따옴표로 끝남
    'a\n"1세대"',                              # 따옴표 한 쌍으로 끝남
    'a\nb\\"',                                 # 내용이 역슬래시와 따옴표로 끝남
    'a\nb\\\\"',                               # 역슬래시 두 개 뒤 따옴표 (뒤 따옴표는 이스케이프되지 않음)
    'a\nb""',                                  # 따옴표 두 개로 끝남
    '앞에 "중간" 따옴표와\n끝 "',
    "따옴표 없는 여러 줄\n둘째 줄",
]


def make_graph():
    g = Graph()
    for i, text in enumerate(CASES):
        g.add((EX[f"s{i}"], EX.content, Literal(text)))
    return g


def test_roundtrip_with_rdflib():
    g = make_graph()
    out = wm_to_ttl.serialize_turtle(g)
    g2 = Graph().parse(data=out, format="turtle")
    assert {str(o) for o in g2.objects(None, EX.content)} == set(CASES)


def test_parses_with_strict_parser():
    ox = pytest.importorskip("pyoxigraph")
    out = wm_to_ttl.serialize_turtle(make_graph())
    store = ox.Store()
    store.bulk_load(out.encode("utf-8"), format=ox.RdfFormat.TURTLE)   # 위반 시 SyntaxError
    got = {str(t.object.value) for t in store.quads_for_pattern(None, None, None)}
    assert got == set(CASES)


def test_plain_text_is_unchanged():
    g = Graph()
    g.add((EX.s, EX.content, Literal("그냥 한 줄")))
    assert wm_to_ttl.serialize_turtle(g) == g.serialize(format="turtle")
