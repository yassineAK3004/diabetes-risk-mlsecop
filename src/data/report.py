"""Validate delivered DVC outputs and write the release-gate data contract."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import pandas as pd
from .prepare import OUTPUT_FILES, SEED, compute_hash
from .schema import COLUMNS, validate_frame


def write_report(data_dir: str | Path, report_dir: str | Path, sha: str, run: str) -> Path:
    if not sha or not run:
        raise ValueError("GITHUB_SHA and RUN_KEY must be non-empty")
    directory = Path(data_dir)
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    if manifest["columns"] != list(COLUMNS) or manifest["seed"] != SEED:
        raise ValueError("Manifest schema or seed mismatch")
    counts = {}
    for filename in OUTPUT_FILES:
        part = validate_frame(pd.read_csv(directory / filename))
        counts[filename.removesuffix(".csv")] = len(part)
    if counts != manifest["counts"]:
        raise ValueError("Partition counts differ from manifest")
    digest = compute_hash(directory)
    if digest != manifest["data_hash"]:
        raise ValueError("Data hash differs from manifest")
    report = {"sha": sha, "run": run, "data_hash": digest, "data_validation": True}
    destination = Path(report_dir) / "data.json"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(report, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    print(f"Data release report generated: {destination}")
    return destination


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", default="data/processed")
    parser.add_argument("--report-dir", default=os.environ.get("REPORT_DIR", "reports/release"))
    args = parser.parse_args()
    write_report(args.data_dir, args.report_dir, os.environ.get("GITHUB_SHA", ""), os.environ.get("RUN_KEY", ""))
