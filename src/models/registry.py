"""Train on processed partitions and promote the exact staged version."""
from builtins import ExceptionGroup

import hashlib
import json
import os
import sys
from pathlib import Path

import mlflow
import mlflow.sklearn
import pandas as pd
import yaml
from mlflow.models import infer_signature
from mlflow.tracking import MlflowClient
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score, precision_score, recall_score, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from src.release_gate import evaluate, read

NAME = "DiabetesRisk"
FIELDS = (
    "HighBP HighChol CholCheck BMI Smoker Stroke HeartDiseaseorAttack "
    "PhysActivity Fruits Veggies HvyAlcoholConsump AnyHealthcare NoDocbcCost "
    "GenHlth MentHlth PhysHlth DiffWalk Sex Age Education Income"
).split()
TARGET = "Diabetes_binary"


def write(folder, name, report):
    tmp = folder / (name + ".tmp")
    tmp.write_text(json.dumps(report, allow_nan=False), encoding="utf-8")
    tmp.replace(folder / (name + ".json"))


def partition(path):
    frame = pd.read_csv(path, dtype=float)
    if list(frame) != FIELDS + [TARGET] or set(frame[TARGET]) != {0, 1}:
        raise ValueError("Invalid schema or missing class")
    return frame[FIELDS], frame[TARGET].astype(int)


def scores(model, x, y):
    pred = model.predict(x)
    return dict(
        recall=float(recall_score(y, pred)),
        precision=float(precision_score(y, pred, zero_division=0)),
        f1=float(f1_score(y, pred)),
        roc_auc=float(roc_auc_score(y, model.predict_proba(x)[:, 1])),
    )


def choose(results, reference):
    floor = results["logistic"]["precision"]
    eligible = [
        k
        for k, m in results.items()
        if m["precision"] >= floor and m["recall"] >= reference
    ]
    if not eligible:
        raise ValueError("Recall or precision regression")
    return max(
        eligible,
        key=lambda k: tuple(
            results[k][m] for m in ("recall", "precision", "f1", "roc_auc")
        ),
    )


def alias_versions(client):
    # SQLite returns integers while the REST API uses strings.
    return {k: str(v) for k, v in client.get_registered_model(NAME).aliases.items()}


def train(folder, identity, client):
    (folder / "model.json").unlink(missing_ok=True)
    data = read(folder, "data")
    root = Path("data/processed")
    digest = hashlib.sha256()
    for split in ("train", "validation", "test"):
        with (root / f"{split}.csv").open("rb") as stream:
            for chunk in iter(lambda: stream.read(1048576), b""):
                digest.update(chunk)
    identity = dict(identity, data_hash=digest.hexdigest())
    if data.get("data_validation") is not True or any(
        data[k] != v for k, v in identity.items()
    ):
        raise ValueError("Unverified data or mismatched identity")
    x, y = partition(root / "train.csv")
    vx, vy = partition(root / "validation.csv")
    config = yaml.safe_load(Path("params.yaml").read_text(encoding="utf-8"))
    seed = config["seed"]
    models = {
        "logistic": make_pipeline(
            StandardScaler(),
            LogisticRegression(random_state=seed, **config["logistic"]),
        ),
        "forest": make_pipeline(
            StandardScaler(),
            RandomForestClassifier(random_state=seed, **config["forest"]),
        ),
    }
    results, uris = {}, {}
    mlflow.set_experiment(NAME)
    for key, model in models.items():
        with mlflow.start_run(run_name=key, tags=identity) as run:
            mlflow.log_params(dict(config[key], seed=seed, classifier=key))
            model.fit(x, y)
            results[key] = scores(model, vx, vy)
            mlflow.log_metrics(results[key])
            mlflow.sklearn.log_model(
                model,
                "pipeline",
                signature=infer_signature(x, model.predict(x)),
                skops_trusted_types=["sklearn.tree._tree.Tree"] if key == "forest" else [],
                pip_requirements=mlflow.sklearn.get_default_pip_requirements(),
            )
            uris[key] = f"runs:/{run.info.run_id}/pipeline"
    try:
        client.create_registered_model(NAME)
    except mlflow.exceptions.MlflowException as exc:
        if exc.error_code != "RESOURCE_ALREADY_EXISTS":
            raise
    prod = alias_versions(client).get("production")
    reference = results["logistic"]["recall"]
    if prod:
        current = mlflow.pyfunc.load_model(f"models:/{NAME}/{prod}")
        reference = float(recall_score(vy, current.predict(vx)))
    key = choose(results, reference)
    version = mlflow.register_model(
        uris[key], NAME, tags={**identity, "reference_version": prod or "none"}
    )
    if version.status != "READY":
        raise RuntimeError("Model registration incomplete")
    client.set_registered_model_alias(NAME, "candidate", version.version)
    write(
        folder,
        "model",
        dict(
            identity,
            model_version=str(version.version),
            model_registered=True,
            recall=results[key]["recall"],
            precision=results[key]["precision"],
            reference_recall=reference,
            baseline_precision=results["logistic"]["precision"],
        ),
    )


def promote(folder, identity, client):
    (folder / "promote.json").unlink(missing_ok=True)
    errors = evaluate(folder, identity["sha"], identity["run"])
    if errors:
        raise ValueError(errors)
    stage = read(folder, "staging")
    version = stage["model_version"]
    aliases = alias_versions(client)
    old = aliases.get("production")
    tags = client.get_model_version(NAME, version).tags
    if (
        aliases.get("candidate") != version
        or tags.get("reference_version") != (old or "none")
        or any(tags.get(k) != stage[k] for k in ("sha", "run", "data_hash"))
    ):
        raise ValueError("Stale candidate or changed production")
    changes = {"previous": old, "production": version}
    attempted = []
    try:
        for alias, target in changes.items():
            if aliases.get(alias) == target:
                continue
            attempted.append(alias)
            if target:
                client.set_registered_model_alias(NAME, alias, target)
            else:
                client.delete_registered_model_alias(NAME, alias)
        write(
            folder,
            "promote",
            {k: stage[k] for k in ("sha", "run", "data_hash", "model_version", "image")}
            | {"previous_version": old, "promoted": True},
        )
    except Exception as exc:
        failures = []
        for alias in reversed(attempted):
            try:
                if alias in aliases:
                    client.set_registered_model_alias(NAME, alias, aliases[alias])
                elif alias in client.get_registered_model(NAME).aliases:
                    client.delete_registered_model_alias(NAME, alias)
            except Exception as restore_error:
                failures.append(restore_error)
        if failures:
            raise ExceptionGroup("Alias recovery failed", [exc, *failures])
        raise


def main(step):
    uri = os.environ["MLFLOW_TRACKING_URI"]
    if not uri.strip():
        raise ValueError("Missing MLflow URI")
    mlflow.set_tracking_uri(uri)
    identity = dict(sha=os.environ["GITHUB_SHA"], run=os.environ["RUN_KEY"])
    {"model": train, "promote": promote}[step](
        Path(os.environ["REPORT_DIR"]), identity, MlflowClient()
    )


if __name__ == "__main__":
    main(sys.argv[1])
