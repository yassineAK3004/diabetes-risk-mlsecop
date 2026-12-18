"""Adapters for the five API steps of scripts/release.sh. Run from the repo root."""

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

import yaml

APP = "diabetes-api"
REPO = "ghcr.io/yassineak3004/diabetes-risk-mlsecop/api"
ROOT = Path(__file__).parent
FIELDS = ("sha", "run", "data_hash", "model_version")
PAIR = ("image", "model_version")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate_pair(pair):
    require(re.fullmatch(r"[1-9][0-9]*", pair["model_version"]), "Invalid version")
    require(re.fullmatch(re.escape(REPO) + r"@sha256:[a-f0-9]{64}", pair["image"]),
            "Expected immutable GHCR digest")
    return {key: pair[key] for key in PAIR}


def report(name):
    return Path(os.environ["REPORT_DIR"]) / (name + ".json")


def read(name):
    return json.loads(report(name).read_text(encoding="utf-8-sig"))


def record(name, data):
    path = report(name)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(data), encoding="utf-8")
    temp.replace(path)


def evidence(step):
    model = read("model")
    identity = {key: model[key] for key in FIELDS}
    require(model["model_registered"] is True, "Model not registered")
    require(identity["sha"] == os.environ["GITHUB_SHA"]
            and re.fullmatch("[0-9a-f]{40}", identity["sha"]), "Invalid commit")
    require(identity["run"] == os.environ["RUN_KEY"]
            and re.fullmatch("[0-9]+-[0-9]+", identity["run"]), "Invalid run")
    require(re.fullmatch("[a-f0-9]{64}", identity["data_hash"]), "Invalid data hash")
    require(re.fullmatch("[1-9][0-9]*", identity["model_version"]), "Invalid version")
    require(os.environ["IMAGE_REPO"] == REPO, "Unexpected repository")
    if step == "model":
        return identity

    for name, flag in (("build", None), ("security", "security"), ("staging", "staging_ready")):
        data = read(name)
        if name == "build":
            identity.update(image=data["image"])
            validate_pair(identity)
        require(all(data[k] == v for k, v in identity.items()), f"Stale {name}")
        if flag:
            require(data[flag] is True, f"Failed {name}")
        if name == step:
            return {key: data[key] for key in identity}
    raise ValueError(step)


def run(*args, stdin=None):
    return subprocess.run(args, check=True, input=stdin, stdout=subprocess.PIPE,
                          text=True, encoding="utf-8").stdout


def build():
    report("build").unlink(missing_ok=True)
    identity = evidence("model")
    tag = f"{REPO}:{identity['sha']}-{identity['run']}"
    with tempfile.TemporaryDirectory() as folder:
        metadata = Path(folder) / "metadata.json"
        run("docker", "buildx", "build", "--push", "--platform", "linux/amd64",
            "--metadata-file", str(metadata), "-f", "docker/Dockerfile", "-t", tag, ".")
        digest = json.loads(metadata.read_text(encoding="utf-8"))["containerimage.digest"]
    # BuildKit may publish an OCI index with attestations. Pin the runnable
    # manifest so the digest can be compared with the kubelet's imageID.
    image = f"{REPO}@{digest}"
    validate_pair(dict(identity, image=image))
    manifest = json.loads(run("docker", "buildx", "imagetools", "inspect", "--raw", image))
    if "manifests" in manifest:
        digest, = [item["digest"] for item in manifest["manifests"]
                   if item.get("platform", {}).get("os") == "linux"
                   and item["platform"].get("architecture") == "amd64"]
        image = f"{REPO}@{digest}"
    identity["image"] = image
    validate_pair(identity)
    record("build", identity)


def kube(namespace, *args, stdin=None):
    return run("kubectl", "-n", namespace, *args, stdin=stdin)


def deployed(namespace):
    output = kube(namespace, "get", "deployment", APP, "--ignore-not-found", "-o", "json")
    if not output.strip():
        return None
    containers = json.loads(output)["spec"]["template"]["spec"]["containers"]
    container, = [c for c in containers if c["name"] == APP]
    version, = [e["value"] for e in container["env"] if e["name"] == "MODEL_VERSION"]
    return validate_pair({"image": container["image"], "model_version": version})


def verify(namespace, expected):
    pair = validate_pair(expected)
    require(deployed(namespace) == pair, "Wrong deployment")
    result = kube(namespace, "get", "pods", "-l", "app=" + APP, "-o", "json")
    pod, = [p for p in json.loads(result)["items"] if not p["metadata"].get("deletionTimestamp")]
    status, = [c for c in pod["status"]["containerStatuses"] if c["name"] == APP]
    digest = status["imageID"].split("@")[-1].removeprefix("containerd://")
    require(status["ready"] is True and digest == pair["image"].split("@")[1],
            "Pod not ready or unexpected runtime digest")
    kube(namespace, "exec", "-i", pod["metadata"]["name"], "-c", APP,
         "--", "python", "-", pair["model_version"],
         stdin=(ROOT / "smoke.py").read_text(encoding="utf-8"))


def deploy(namespace, identity):
    pair = validate_pair(identity)
    deployment = yaml.safe_load((ROOT / "deployment.yaml").read_text(encoding="utf-8"))
    container = deployment["spec"]["template"]["spec"]["containers"][0]
    container["image"] = pair["image"]
    version, = [e for e in container["env"] if e["name"] == "MODEL_VERSION"]
    version["value"] = pair["model_version"]
    kube(namespace, "apply", "-f", "k8s/resources.yaml")
    kube(namespace, "apply", "-f", "-", stdin=json.dumps(deployment))
    kube(namespace, "rollout", "status", "deployment/" + APP, "--timeout=300s")
    verify(namespace, pair)


def staging():
    report("staging").unlink(missing_ok=True)
    identity = evidence("security")
    record("staging", dict(identity, staging_ready=False))
    deploy("staging", identity)
    record("staging", dict(identity, staging_ready=True))


def production():
    report("production").unlink(missing_ok=True)
    report("previous").unlink(missing_ok=True)
    identity = evidence("staging")
    previous = deployed("production")
    if previous:
        verify("production", previous)
    record("previous", dict(identity, previous=previous))
    deploy("production", identity)
    record("production", dict(identity, production_ready=True))


def rollback():
    report("rollback").unlink(missing_ok=True)
    saved = read("previous")
    require(saved["sha"] == os.environ["GITHUB_SHA"] and saved["run"] == os.environ["RUN_KEY"],
            "Stale backup")
    previous = saved["previous"]
    current = deployed("production")
    require(current in (None, validate_pair(saved), previous), "Production has changed")
    if previous:
        deploy("production", previous)
    elif current:
        # A failed first release has no validated pair to serve.
        kube("production", "delete", "deployment", APP, "--wait=true")
    record("rollback", {"sha": saved["sha"], "run": saved["run"], "restored": previous})


def main():
    actions = {"build": build, "staging": staging, "production": production, "rollback": rollback}
    parser = argparse.ArgumentParser()
    parser.add_argument("step", choices=[*actions, "smoke"])
    parser.add_argument("namespace", nargs="?", choices=["staging", "production"])
    args = parser.parse_args()
    if args.step == "smoke":
        if not args.namespace:
            parser.error("smoke requires a namespace")
        report("smoke-" + args.namespace).unlink(missing_ok=True)
        identity = evidence("staging")
        verify(args.namespace, identity)
        record("smoke-" + args.namespace, dict(identity, smoke=True))
    else:
        if args.namespace:
            parser.error("only smoke takes a namespace")
        actions[args.step]()


if __name__ == "__main__":
    main()
