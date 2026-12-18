"""Fail closed on missing, stale or inconsistent release evidence."""
import argparse
import json
import re
from pathlib import Path

CHECKS = ("tests", "data_validation", "model_registered", "security", "staging_ready")
METRICS = ("recall", "reference_recall", "precision", "baseline_precision")
SOURCES = {
    "data": ("data_validation",),
    "model": ("model_registered", *METRICS),
    "build": (),
    "security": ("security",),
    "staging": ("staging_ready",),
    "ci": ("tests",),
}


def failures(report):
    if not isinstance(report, dict):
        return ["invalid report"]
    errors = [key for key in CHECKS if report.get(key) is not True]
    for key in METRICS:
        value = report.get(key)
        if type(value) not in (int, float) or not 0 <= value <= 1:
            errors.append(key)
    if not set(errors).intersection(METRICS):
        if report["recall"] < report["reference_recall"]:
            errors.append("recall regression")
        if report["precision"] < report["baseline_precision"]:
            errors.append("precision below baseline")
    return errors


def read(folder, name):
    obj = json.loads((folder / (name + ".json")).read_text(encoding="utf-8-sig"))
    if not isinstance(obj, dict):
        raise ValueError(name)
    return obj


def evaluate(folder, sha, run):
    if not re.fullmatch("[0-9a-f]{40}", sha) or not re.fullmatch(r"[0-9]+-[0-9]+", run):
        raise ValueError("invalid run identity")
    expected = {"sha": sha, "run": run}
    merged = {}
    for name, keys in SOURCES.items():
        obj = read(folder, name)
        if name == "data":
            expected["data_hash"] = obj["data_hash"]
            if not re.fullmatch("[a-f0-9]{64}", expected["data_hash"]):
                raise ValueError("data hash")
        if name == "model":
            expected["model_version"] = obj["model_version"]
            if not re.fullmatch("[1-9][0-9]*", expected["model_version"]):
                raise ValueError("model version")
        if name == "build":
            expected["image"] = obj["image"]
            if not re.fullmatch("ghcr.io/yassineak3004/diabetes-risk-mlsecop/api@sha256:[a-f0-9]{64}", expected["image"]):
                raise ValueError("image digest")
        if any(obj.get(k) != v for k, v in expected.items()):
            raise ValueError("identity mismatch: " + name)
        merged.update({k: obj[k] for k in keys})
    return failures(merged)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("sha")
    parser.add_argument("run")
    args = parser.parse_args()
    try:
        errors = evaluate(args.folder, args.sha, args.run)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        errors = [str(exc)]
    print("BLOCKED: " + ", ".join(errors) if errors else "PASSED")
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
