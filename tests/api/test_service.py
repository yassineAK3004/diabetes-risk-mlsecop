from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from api.main import create_app

COLUMNS = (
    "HighBP HighChol CholCheck BMI Smoker Stroke HeartDiseaseorAttack PhysActivity "
    "Fruits Veggies HvyAlcoholConsump AnyHealthcare NoDocbcCost GenHlth MentHlth "
    "PhysHlth DiffWalk Sex Age Education Income"
).split()
SAMPLE = dict.fromkeys(COLUMNS, 0)
SAMPLE.update(BMI=25, GenHlth=2, Age=7, Education=4, Income=6)
AUTH = {"X-API-Key": "fixture"}


@pytest.fixture(autouse=True)
def settings(monkeypatch):
    monkeypatch.setenv("API_KEY", AUTH["X-API-Key"])
    monkeypatch.setenv("MODEL_VERSION", "17")
    monkeypatch.setenv("MLFLOW_TRACKING_URI", "file:///unused")


@pytest.fixture
def loader():
    schema = SimpleNamespace(
        input_names=lambda: COLUMNS,
        pandas_types=lambda: ["float64"] * len(COLUMNS),
    )
    model = Mock()
    model.metadata.get_input_schema.return_value = schema
    model.predict.return_value = [1]
    return Mock(return_value=model)


@pytest.fixture
def client(loader):
    with TestClient(create_app(loader)) as client:
        yield client


def test_pinned_prediction(client, loader):
    loader.assert_called_once_with("models:/DiabetesRisk/17")
    assert client.get("/health").status_code == client.get("/ready").status_code == 200
    assert client.get("/model/info", headers=AUTH).json() == {
        "model_name": "DiabetesRisk", "model_version": "17"
    }
    body = dict(reversed(list(SAMPLE.items())))
    response = client.post("/predict", headers=AUTH, json=body)
    assert response.json() == {"prediction": 1, "model_version": "17"}
    frame = loader.return_value.predict.call_args.args[0]
    assert list(frame.columns) == COLUMNS
    assert frame.to_dict("records") == [SAMPLE]
    assert all(frame.dtypes == "float64")


@pytest.mark.parametrize("headers", [{}, {"X-API-Key": "incorrect"}])
def test_auth(client, headers, loader):
    assert client.get("/model/info", headers=headers).status_code == 401
    assert client.post("/predict", json=SAMPLE, headers=headers).status_code == 401
    loader.return_value.predict.assert_not_called()


@pytest.mark.parametrize("field", COLUMNS)
def test_missing_field(client, field):
    body = SAMPLE.copy()
    del body[field]
    assert client.post("/predict", json=body, headers=AUTH).status_code == 422


@pytest.mark.parametrize("change", [
    {"Diabetes_binary": 1}, {"BMI": 0}, {"Age": 14}, {"GenHlth": 6},
    {"HighBP": True}, {"Stroke": 2}, {"MentHlth": -1}, {"PhysHlth": 31},
    {"Income": 9}, {"Education": 0}, {"Sex": "0"}, {"BMI": None},
])
def test_invalid_input(client, change):
    response = client.post("/predict", json=SAMPLE | change, headers=AUTH)
    assert response.status_code == 422
    assert response.json() == {"detail": "Invalid input"}


@pytest.mark.parametrize("problem", ["alias", "no_key", "no_registry", "unavailable", "signature"])
def test_not_ready(monkeypatch, loader, problem):
    if problem == "alias":
        monkeypatch.setenv("MODEL_VERSION", "production")
    elif problem == "no_key":
        monkeypatch.delenv("API_KEY")
    elif problem == "no_registry":
        monkeypatch.delenv("MLFLOW_TRACKING_URI")
    elif problem == "unavailable":
        loader.side_effect = RuntimeError()
    else:
        loader.return_value.metadata.get_input_schema.return_value = None
    with TestClient(create_app(loader)) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/ready").status_code == 503
        status = client.post("/predict", json=SAMPLE, headers=AUTH).status_code
        assert status == (401 if problem == "no_key" else 503)
    if problem in ("alias", "no_key", "no_registry"):
        loader.assert_not_called()


@pytest.mark.parametrize("value", [[], [2], [0.5], [1, 0], RuntimeError("private")])
def test_failure_is_redacted(client, loader, value):
    if isinstance(value, Exception):
        loader.return_value.predict.side_effect = value
    else:
        loader.return_value.predict.return_value = value
    response = client.post("/predict", json=SAMPLE, headers=AUTH)
    assert response.status_code == 503
    assert "private" not in response.text


def test_load_from_local_registry(monkeypatch, tmp_path):
    """Use a real MLflow signature and a synthetic classifier, independent of training."""
    import mlflow.sklearn
    import pandas as pd
    from mlflow.models import infer_signature
    from mlflow.tracking import MlflowClient
    from sklearn.dummy import DummyClassifier

    frame = pd.DataFrame([SAMPLE], dtype=float)
    model = DummyClassifier(strategy="constant", constant=0).fit(frame, [0])
    path = tmp_path / "classifier"
    mlflow.sklearn.save_model(
        model, str(path), signature=infer_signature(frame, model.predict(frame)),
        pip_requirements=mlflow.sklearn.get_default_pip_requirements(),
    )
    uri = "sqlite:///" + (tmp_path / "registry.db").as_posix()
    monkeypatch.setenv("MLFLOW_TRACKING_URI", uri)
    monkeypatch.setenv("MLFLOW_REGISTRY_URI", uri)
    client = MlflowClient(tracking_uri=uri, registry_uri=uri)
    client.create_registered_model("DiabetesRisk")
    first = client.create_model_version("DiabetesRisk", path.as_uri())
    monkeypatch.setenv("MODEL_VERSION", str(first.version))
    with TestClient(create_app()) as api:
        assert api.get("/ready").status_code == 200
        result = api.post("/predict", headers=AUTH, json=SAMPLE)
        assert result.json() == {"prediction": 0, "model_version": str(first.version)}
