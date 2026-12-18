"""Exercise the release adapters without a registry, cluster, or secrets."""

import io
import json
from pathlib import Path
import subprocess
import sys

import pytest
import yaml

from k8s import release, smoke

BASE = dict(sha="a" * 40, run="42-1", data_hash="b" * 64, model_version="17")
IMAGE = release.REPO + "@sha256:" + "c" * 64
IDENTITY = dict(BASE, image=IMAGE)
OLD = {"model_version": "12", "image": release.REPO + "@sha256:" + "d" * 64}


@pytest.fixture
def reports(tmp_path, monkeypatch):
    for name, value in dict(REPORT_DIR=str(tmp_path), IMAGE_REPO=release.REPO,
                            GITHUB_SHA=BASE["sha"], RUN_KEY=BASE["run"]).items():
        monkeypatch.setenv(name, value)
    release.record("model", dict(BASE, model_registered=True, recall=1))
    release.record("build", IDENTITY)
    release.record("security", dict(IDENTITY, security=True))
    return tmp_path


def test_build_pins_published_manifest(reports, monkeypatch):
    def docker(*args):
        assert args[:2] == ("docker", "buildx")
        if args[2] == "build":
            assert "--push" in args
            path = Path(args[args.index("--metadata-file") + 1])
            path.write_text(json.dumps({"containerimage.digest": "sha256:" + "e" * 64}))
        else:
            assert args[-1] == release.REPO + "@sha256:" + "e" * 64
            return json.dumps({"manifests": [
                {"platform": {"os": "unknown", "architecture": "unknown"}},
                {"platform": {"os": "linux", "architecture": "amd64"},
                 "digest": IMAGE.split("@")[1]},
            ]})

    monkeypatch.setattr(release, "run", docker)
    release.build()
    assert release.read("build") == IDENTITY


def test_failed_build_removes_stale_evidence(reports, monkeypatch):
    def unavailable(*args):
        raise FileNotFoundError()

    monkeypatch.setattr(release, "run", unavailable)
    with pytest.raises(FileNotFoundError):
        release.build()
    assert not release.report("build").exists()


class Cluster:
    def __init__(self):
        self.pairs = {"production": OLD.copy()}
        self.bad_digest = False
        self.fail_version = None
        self.checked = []

    def __call__(self, namespace, *args, stdin=None):
        pair = self.pairs.get(namespace)
        if args[:2] == ("get", "deployment"):
            if not pair:
                return ""
            container = {"name": "diabetes-api", "image": pair["image"],
                         "env": [{"name": "MODEL_VERSION", "value": pair["model_version"]}]}
            return json.dumps({"spec": {"template": {"spec": {"containers": [container]}}}})
        if args[:2] == ("get", "pods"):
            status = {"name": "diabetes-api", "ready": True,
                      "imageID": OLD["image"] if self.bad_digest else pair["image"]}
            return json.dumps({"items": [{"metadata": {"name": "pod"},
                                          "status": {"containerStatuses": [status]}}]})
        if args[0] == "exec":
            assert args[-1] == pair["model_version"]
            assert "/predict" in stdin
            self.checked.append((namespace, pair.copy()))
            if self.fail_version == args[-1]:
                raise subprocess.CalledProcessError(1, "smoke")
        elif args == ("apply", "-f", "-"):
            spec = json.loads(stdin)["spec"]["template"]["spec"]
            container, = spec["containers"]
            version, = [e["value"] for e in container["env"] if e["name"] == "MODEL_VERSION"]
            self.pairs[namespace] = dict(image=container["image"], model_version=version)
        elif args[0] == "delete":
            del self.pairs[namespace]
        else:
            assert args == ("apply", "-f", "k8s/resources.yaml") or args[0] == "rollout"


@pytest.fixture
def cluster(reports, monkeypatch):
    fake = Cluster()
    monkeypatch.setattr(release, "kube", fake)
    return fake


@pytest.mark.parametrize("step,change", [
    ("security", {"security": False}), ("security", {"run": "40-1"}),
    ("build", {"image": release.REPO + ":latest"}), ("model", {"model_version": "candidate"}),
    ("model", {"model_registered": False}), ("model", {"sha": "d" * 40}),
])
def test_reject_bad_evidence(cluster, step, change):
    release.record(step, release.read(step) | change)
    with pytest.raises(ValueError):
        release.staging()
    assert "staging" not in cluster.pairs
    assert not release.report("staging").exists()


def test_mismatched_runtime_digest_blocks_release(cluster):
    cluster.bad_digest = True
    with pytest.raises(ValueError, match="digest"):
        release.staging()
    assert release.read("staging") == dict(IDENTITY, staging_ready=False)
    with pytest.raises(ValueError):
        release.production()
    assert cluster.pairs["production"] == OLD


def test_production_rejects_different_staging_version(cluster):
    release.staging()
    release.record("staging", dict(IDENTITY, model_version="18", staging_ready=True))
    with pytest.raises(ValueError):
        release.production()
    assert cluster.pairs["production"] == OLD


def test_rollback_after_failed_prediction_restores_both_identifiers(cluster):
    release.staging()
    assert release.read("staging") == dict(IDENTITY, staging_ready=True)
    cluster.fail_version = "17"
    with pytest.raises(subprocess.CalledProcessError):
        release.production()
    assert cluster.pairs["production"] == cluster.pairs["staging"]
    assert release.read("previous")["previous"] == OLD
    release.rollback()
    assert cluster.pairs["production"] == OLD
    assert cluster.checked[-1] == ("production", OLD)
    assert release.read("rollback")["restored"] == OLD


def test_rollback_first_release_and_smoke(cluster, monkeypatch):
    cluster.pairs.clear()
    release.staging()
    release.production()
    for ns in ("staging", "production"):
        monkeypatch.setattr(sys, "argv", ["release", "smoke", ns])
        release.main()
        assert release.read("smoke-" + ns) == dict(IDENTITY, smoke=True)
    release.rollback()
    assert set(cluster.pairs) == {"staging"}


def test_rollback_refuses_newer_deployment(cluster):
    release.staging()
    release.production()
    cluster.pairs["production"]["model_version"] = "99"
    with pytest.raises(ValueError, match="changed"):
        release.rollback()


@pytest.mark.parametrize("version", ["17", "99"])
def test_real_smoke_checks_service(monkeypatch, version):
    paths = []

    def respond(request, timeout):
        paths.append(request.selector)
        if request.selector == "/health":
            body = {"status": "ok"}
        elif request.selector == "/ready":
            body = {"status": "ready"}
        else:
            assert request.get_header("X-api-key") == "fixture"
            body = {"model_version": version}
            if request.selector == "/predict":
                assert len(json.loads(request.data)) == 21
                body["prediction"] = 0
        return io.BytesIO(json.dumps(body).encode())

    monkeypatch.setenv("API_KEY", "fixture")
    monkeypatch.setattr("urllib.request.OpenerDirector.open", lambda self, *a, **kw: respond(*a, **kw))
    if version == "17":
        smoke.check("17")
        assert paths == ["/health", "/ready", "/model/info", "/predict"]
    else:
        with pytest.raises(ValueError, match="active model"):
            smoke.check("17")


def test_deployment_contract():
    root = release.ROOT
    namespaces = yaml.safe_load_all((root / "namespaces.yaml").read_text())
    assert {ns["metadata"]["name"] for ns in namespaces} == {"production", "staging"}
    objects = yaml.safe_load_all((root / "resources.yaml").read_text())
    resources = {obj["kind"]: obj for obj in objects}
    assert set(resources) == {"ConfigMap", "PersistentVolumeClaim", "Service"}
    pod = yaml.safe_load((root / "deployment.yaml").read_text())["spec"]["template"]
    assert resources["Service"]["spec"]["selector"] == pod["metadata"]["labels"]
    assert pod["spec"]["securityContext"]["runAsNonRoot"]
    container, = pod["spec"]["containers"]
    assert container["livenessProbe"]["httpGet"]["path"] == "/health"
    assert container["readinessProbe"]["httpGet"]["path"] == "/ready"
    key, = [e for e in container["env"] if e["name"] == "API_KEY"]
    assert key["valueFrom"]["secretKeyRef"]["key"] == "API_KEY"
