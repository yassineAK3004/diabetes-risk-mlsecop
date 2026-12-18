import json
import pytest
from src.release_gate import evaluate

SHA = "a" * 40
RUN = "42-1"


@pytest.fixture
def evidence(tmp_path):
    identity = dict(sha=SHA, run=RUN, data_hash="b" * 64)

    def write(name, **values):
        (tmp_path / f"{name}.json").write_text(json.dumps(identity | values))

    write("data", data_validation=True)
    identity.update(model_version="2")
    write("model", model_registered=True, recall=.8, precision=.7,
          reference_recall=.75, baseline_precision=.6)
    identity.update(image="ghcr.io/yassineak3004/diabetes-risk-mlsecop/api@sha256:" + "c" * 64)
    write("build")
    write("security", security=True)
    write("staging", staging_ready=True)
    write("ci", tests=True)
    return tmp_path


def test_full_gate(evidence):
    assert evaluate(evidence, SHA, RUN) == []


@pytest.mark.parametrize("key", ["sha", "run", "data_hash", "model_version", "image"])
def test_reject_mixed_reports(evidence, key):
    path = evidence / "staging.json"
    path.write_text(json.dumps(json.loads(path.read_text()) | {key: "other"}))
    with pytest.raises(ValueError):
        evaluate(evidence, SHA, RUN)


def test_missing_report(evidence):
    (evidence / "security.json").unlink()
    with pytest.raises(FileNotFoundError):
        evaluate(evidence, SHA, RUN)


def test_blocked(evidence):
    path = evidence / "security.json"
    path.write_text(json.dumps(json.loads(path.read_text()) | {"security": False}))
    assert evaluate(evidence, SHA, RUN) == ["security"]
