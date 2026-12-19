"""v0.19.0 met: 지표 어휘(TBox·SHACL·지표 정의) 시험.

정본 데이터는 읽지 않는다. 파생 스냅숏(MetricResult)의 형식만 검사한다.
입력 해시와 실제 입력의 일치, 독립 평가 표본 구성 같은 재현성 검사는 계산기 책임이라 여기서 다루지 않는다.
"""
from pathlib import Path

import pytest

rdflib = pytest.importorskip("rdflib")
pyshacl = pytest.importorskip("pyshacl")

REF = Path(__file__).resolve().parent.parent / "references"
TBOX = REF / "tbox" / "metric-tbox.ttl"
SHAPES = REF / "shapes" / "metric-shapes.ttl"
METRICS = REF / "metrics" / "execution-metrics.ttl"

PFX = """@prefix met: <https://mso.dev/ontology/metric#> .
@prefix kpi: <https://mso.dev/id/metric/> .
@prefix r: <https://mso.dev/id/metric-result/> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
"""
H = "a" * 64
COMMON = (f'met:logSha256 "{H}" ; met:inputManifest "file:///tmp/m.json"^^xsd:anyURI ; '
          'met:computedAt "2026-12-20T00:00:00Z"^^xsd:dateTime ; met:calculatorVersion "test" ')


def _validate(data):
    g = rdflib.Graph()
    for f in (TBOX, METRICS):
        g.parse(f, format="turtle")
    g.parse(data=PFX + data, format="turtle")
    sg = rdflib.Graph().parse(SHAPES, format="turtle")
    ok, _, txt = pyshacl.validate(g, shacl_graph=sg, advanced=True, inference="none")
    return ok, txt


def _result(body, definition="kpi:TraceCoverage-v1", sha=H):
    return f"r:x a met:MetricResult ; met:metricDefinition {definition} ; {COMMON.replace(H, sha)} ; {body} ."


def test_files_parse_and_definitions_conform():
    ok, txt = _validate("")
    assert ok, txt


@pytest.mark.parametrize("name,data,ok", [
    ("computed 0/219, 정수 리터럴", _result('met:calculationStatus "computed" ; met:value 0.0 ; met:numerator 0 ; met:denominator 219'), True),
    ("computed 17/26", _result('met:calculationStatus "computed" ; met:value 0.653846 ; met:numerator 17 ; met:denominator 26',
                               "kpi:DecisionTraceCoverage-v1"), True),
    ("not-computable + 사유", _result('met:calculationStatus "not-computable" ; met:unavailableReason "missing-exit-code"',
                                      "kpi:RetryAfterFailure-v1"), True),
    ("분모 0", _result('met:calculationStatus "computed" ; met:value 0.0 ; met:numerator 0 ; met:denominator 0'), False),
    ("음수 분자", _result('met:calculationStatus "computed" ; met:value 0.0 ; met:numerator -1 ; met:denominator 3'), False),
    ("분자 > 분모", _result('met:calculationStatus "computed" ; met:value 1.0 ; met:numerator 3 ; met:denominator 2'), False),
    ("비율 1 초과", _result('met:calculationStatus "computed" ; met:value 1.5 ; met:numerator 2 ; met:denominator 2'), False),
    ("not-computable 인데 값", _result('met:calculationStatus "not-computable" ; met:value 0.0 ; met:unavailableReason "x"'), False),
    ("not-computable 사유 누락", _result('met:calculationStatus "not-computable"'), False),
    ("SHA 63자리", _result('met:calculationStatus "computed" ; met:value 0.0 ; met:numerator 0 ; met:denominator 1', sha="a" * 63), False),
    ("정의 없는 결과", 'r:x a met:MetricResult ; ' + COMMON + ' ; met:calculationStatus "not-computable" ; met:unavailableReason "x" .', False),
])
def test_metric_result(name, data, ok):
    got, txt = _validate(data)
    assert got is ok, f"{name}\n{txt}"


def test_independent_basis_requires_flag():
    bad = ('kpi:Bad a met:MetricDefinition ; met:definitionVersion "1" ; met:unit "ratio" ; met:calculationRule "x" ; '
           'met:denominatorBasis met:IndependentFailures ; met:requiresIndependentEvaluation false ; '
           'met:requiresInitialHumanJudgment false .')
    ok, _ = _validate(bad)
    assert ok is False


def test_untyped_definition_is_caught():
    data = 'kpi:NoType met:unit "ratio" . ' + _result(
        'met:calculationStatus "not-computable" ; met:unavailableReason "x"', "kpi:NoType")
    ok, _ = _validate(data)
    assert ok is False
