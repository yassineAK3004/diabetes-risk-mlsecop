"""Bind scan results to the exact GHCR build consumed by the gate."""
import json
import os
import re
import subprocess
from pathlib import Path


def check(folder, env, execute=subprocess.run):
    target = folder / "security.json"
    target.unlink(missing_ok=True)
    build = json.loads((folder / "build.json").read_text(encoding="utf-8-sig"))
    identity = {key: build[key] for key in
                ("sha", "run", "data_hash", "model_version", "image")}
    image = identity["image"]
    repo = env["IMAGE_REPO"]
    if (repo != "ghcr.io/yassineak3004/diabetes-risk-mlsecop/api"
            or not re.fullmatch(re.escape(repo) + r"@sha256:[0-9a-f]{64}", image)
            or identity["sha"] != env["GITHUB_SHA"]
            or identity["run"] != env["RUN_KEY"]
            or not re.fullmatch("[0-9a-f]{64}", identity["data_hash"])
            or not re.fullmatch("[1-9][0-9]*", identity["model_version"])):
        raise ValueError("Invalid build identity")

    def record(ok):
        target.write_text(json.dumps(dict(identity, security=ok)), encoding="utf-8")

    record(False)
    execute(["bash", "security/ci.sh"], check=True)
    execute(["bandit", "-r", "src", "-lll"], check=True)
    execute(["trivy", "image", "--image-src", "remote", "--scanners", "vuln",
             "--severity", "HIGH,CRITICAL", "--exit-code", "1", image], check=True)
    record(True)


if __name__ == "__main__":
    check(Path(os.environ["REPORT_DIR"]), os.environ)
