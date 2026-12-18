import json
import subprocess
from unittest.mock import Mock

import pytest

from src.monitoring.security import check
from src.release_gate import evaluate


@pytest.fixture
def build(tmp_path):
    repo = "ghcr.io/yassineak3004/diabetes-risk-mlsecop/api"
    ids = dict(sha="a"*40, run="1-1", data_hash="b"*64, model_version="1",
               image=repo+"@sha256:"+"c"*64)
    for name, fields in {
        "data": dict(data_validation=True),
        "model": dict(model_registered=True, recall=1, reference_recall=1,
                      precision=1, baseline_precision=1),
        "build": {}, "staging": dict(staging_ready=True), "ci": dict(tests=True)
    }.items():
        (tmp_path / f"{name}.json").write_text(json.dumps(dict(ids, **fields)))
    return dict(IMAGE_REPO=repo, GITHUB_SHA=ids["sha"], RUN_KEY=ids["run"])


@pytest.mark.parametrize("error", [FileNotFoundError(), subprocess.CalledProcessError(1, "trivy")])
def test_gate(tmp_path, build, error):
    run = Mock()
    check(tmp_path, build, run)
    assert evaluate(tmp_path, "a"*40, "1-1") == []
    args = run.call_args.args[0]
    assert "HIGH,CRITICAL" in args and args[-1].endswith("c"*64)
    run.side_effect = [None, None, error]
    with pytest.raises(type(error)):
        check(tmp_path, build, run)
    assert evaluate(tmp_path, "a"*40, "1-1") == ["security"]


def test_tag_refused(tmp_path, build):
    path = tmp_path / "build.json"
    path.write_text(json.dumps(dict(json.loads(path.read_text()), image="api:latest")))
    with pytest.raises(ValueError):
        check(tmp_path, build, Mock())
