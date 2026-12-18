"""Evaluate a normalized report. Only trusted CI should assemble this report."""
import json
import sys
from pathlib import Path

CHECKS = ("tests", "data_validation", "model_registered", "security", "staging_ready")
METRICS = ("recall", "reference_recall", "precision", "baseline_precision")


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


if __name__ == "__main__":
    try:
        result = failures(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8-sig")))
    except (IndexError, OSError, ValueError):
        result = ["missing or unreadable report"]
    print("BLOCKED: " + ", ".join(result) if result else "PASSED")
    sys.exit(int(bool(result)))
