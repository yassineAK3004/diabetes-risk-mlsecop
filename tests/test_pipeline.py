"""Run the actual shell orchestrator against isolated mock component adapters."""
import os
import shutil
import subprocess
from pathlib import Path

import pytest


@pytest.mark.parametrize("mode", ["ok", "blocked", "unhealthy", "missing"])
def test_delivery(tmp_path, mode):
    bash = os.environ.get("TEST_BASH") or shutil.which("bash")
    if not bash or (os.name == "nt" and not os.environ.get("TEST_BASH")):
        pytest.skip("Run with Git Bash or on Linux")
    root = Path(__file__).resolve().parents[1]
    for folder in ("src", "scripts"):
        shutil.copytree(root / folder, tmp_path / folder)
    ops = tmp_path / "ops"
    ops.mkdir()
    identity = '"sha":"' + "a" * 40 + '","run":"12-1","data_hash":"' + "b" * 64 + '"'
    model = identity + ',"model_version":"1"'
    image = model + ',"image":"ghcr.io/yassineak3004/diabetes-risk-mlsecop/api@sha256:' + "c" * 64 + '"'
    reports = {
        "data": identity + ',"data_validation":true',
        "model": model + ',"model_registered":true,"recall":1,"reference_recall":1,"precision":1,"baseline_precision":1',
        "build": image,
        "security": image + ',"security":' + ("false" if mode == "blocked" else "true"),
        "staging": image + ',"staging_ready":true',
    }
    for name in ("data", "model", "build", "security", "staging", "production", "smoke", "rollback", "promote"):
        if name == "model" and mode == "missing":
            continue
        script = f"echo {name} >> events\n"
        if name in reports:
            script += f"""echo '{{{reports[name]}}}' > "$REPORT_DIR/{name}.json"\n"""
        if name == "smoke" and mode == "unhealthy":
            script += 'test "$1" != production\n'
        (ops / (name + ".sh")).write_bytes(script.encode())
    env = dict(os.environ, GITHUB_SHA="a" * 40, RUN_KEY="12-1", MLFLOW_TRACKING_URI="mock")
    cmd = 'git() { echo "$GITHUB_SHA"; }; source scripts/release.sh'
    result = subprocess.run([bash, "-c", cmd], cwd=tmp_path, env=env)
    events = (tmp_path / "events").read_text().split() if (tmp_path / "events").exists() else []
    assert (result.returncode == 0) == (mode == "ok")
    assert ("production" in events) == (mode in ("ok", "unhealthy"))
    assert ("rollback" in events) == (mode == "unhealthy")
    assert ("promote" in events) == (mode == "ok")
