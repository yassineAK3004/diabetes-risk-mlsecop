import pytest
from src.release_gate import CHECKS, failures


@pytest.fixture
def report():
    return dict(tests=True, data_validation=True, model_registered=True,
                security=True, staging_ready=True, recall=.8, reference_recall=.8,
                precision=.7, baseline_precision=.6)


def test_accept(report):
    assert failures(report) == []


@pytest.mark.parametrize("key", CHECKS)
def test_required(report, key):
    report[key] = False
    assert key in failures(report)
    del report[key]
    assert key in failures(report)


@pytest.mark.parametrize("value", [True, None, "0.9", float("nan"), 1.1, -1])
def test_invalid_metric(report, value):
    report["recall"] = value
    assert "recall" in failures(report)


def test_regressions(report):
    report.update(recall=.7, precision=.5)
    assert failures(report) == ["recall regression", "precision below baseline"]
