import hashlib
from pathlib import Path

import mlflow
import numpy as np
import pandas as pd
import pytest
from mlflow.tracking import MlflowClient

from src.models import registry as r


@pytest.fixture
def local(tmp_path, monkeypatch):
    original = mlflow.get_tracking_uri()
    monkeypatch.chdir(tmp_path)
    uri = "sqlite:///" + str(tmp_path / "tracking.db")
    mlflow.set_tracking_uri(uri)
    monkeypatch.setenv("MLFLOW_TRACKING_URI", uri)
    monkeypatch.setenv("REPORT_DIR", str(tmp_path))
    monkeypatch.setenv("GITHUB_SHA", "a" * 40)
    monkeypatch.setenv("RUN_KEY", "12-1")
    Path("params.yaml").write_text(
        "seed: 42\nlogistic: {}\nforest: {n_estimators: 5}\n"
    )
    root = Path("data/processed")
    root.mkdir(parents=True)
    rng = np.random.default_rng(42)
    digest = hashlib.sha256()
    for name in ("train", "validation", "test"):
        frame = pd.DataFrame(rng.integers(0, 2, (120, 21)), columns=r.FIELDS)
        frame[r.TARGET] = frame.HighBP
        content = (
            frame.to_csv(index=False).encode() if name != "test" else b"sealed test"
        )
        (root / f"{name}.csv").write_bytes(content)
        digest.update(content)
    r.write(
        tmp_path,
        "data",
        dict(
            sha="a" * 40, run="12-1", data_hash=digest.hexdigest(), data_validation=True
        ),
    )
    try:
        yield tmp_path, MlflowClient()
    finally:
        mlflow.set_tracking_uri(original)


def evidence(folder):
    result = r.read(folder, "model")
    info = {key: result[key] for key in ("sha", "run", "data_hash", "model_version")}
    info["image"] = "ghcr.io/yassineak3004/diabetes-risk-mlsecop/api@sha256:" + "1" * 64
    for name, extra in (
        ("build", {}),
        ("security", {"security": True}),
        ("staging", {"staging_ready": True}),
        ("ci", {"tests": True}),
    ):
        r.write(folder, name, info | extra)
    return result


def test_registry_lifecycle(local, monkeypatch):
    folder, client = local

    def aliases():
        return {
            k: str(v) for k, v in client.get_registered_model(r.NAME).aliases.items()
        }

    r.main("model")
    first = evidence(folder)
    assert first["model_registered"] is True
    assert first["reference_recall"] == first["recall"] == 1
    assert aliases() == {"candidate": "1"}
    model = mlflow.pyfunc.load_model("models:/DiabetesRisk/1")
    assert model.metadata.signature.inputs.input_names() == r.FIELDS
    runs = client.search_runs([client.get_experiment_by_name(r.NAME).experiment_id])
    assert len(runs) == 2
    for run in runs:
        assert run.data.tags["data_hash"] == first["data_hash"]
        assert run.data.tags["sha"] == first["sha"]
        assert run.data.params["seed"] == "42"
        assert set(run.data.metrics) >= {"recall", "precision", "f1", "roc_auc"}
    r.main("promote")
    assert aliases()["production"] == "1"
    with monkeypatch.context() as ctx:
        ctx.setattr(
            r,
            "scores",
            lambda *args: dict(recall=0.5, precision=1.0, f1=0.66, roc_auc=0.8),
        )
        with pytest.raises(ValueError, match="regression"):
            r.main("model")
        assert aliases() == {"candidate": "1", "production": "1"}
        assert not (folder / "model.json").exists()
    r.main("model")
    assert aliases() == {"production": "1", "candidate": "2"}
    with pytest.raises(ValueError):
        r.main("promote")
    evidence(folder)
    original = MlflowClient.set_registered_model_alias

    def fail_after_write(self, name, alias, version):
        original(self, name, alias, version)
        if alias == "production" and version == "2":
            raise RuntimeError("lost acknowledgement")

    with monkeypatch.context() as ctx:
        ctx.setattr(MlflowClient, "set_registered_model_alias", fail_after_write)
        with pytest.raises(RuntimeError, match="lost acknowledgement"):
            r.main("promote")
    assert aliases() == {"production": "1", "candidate": "2"}
    assert not (folder / "promote.json").exists()
    r.main("promote")
    assert aliases()["production"] == "2"
    assert aliases()["previous"] == "1"
    assert r.read(folder, "promote")["previous_version"] == "1"


def test_regression():
    metrics = {
        "logistic": dict(precision=0.8, recall=0.6),
        "forest": dict(precision=0.79, recall=0.95),
    }
    with pytest.raises(ValueError, match="regression"):
        r.choose(metrics, 0.7)


def test_changed_data(local):
    folder, _ = local
    Path("data/processed/test.csv").write_bytes(b"changed")
    with pytest.raises(ValueError, match="identity"):
        r.main("model")
    assert not (folder / "model.json").exists()
