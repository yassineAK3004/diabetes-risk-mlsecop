#!/usr/bin/env bash
set -euo pipefail
: "${GITHUB_SHA:?GITHUB_SHA required}"
: "${RUN_KEY:?RUN_KEY required}"
: "${REPORT_DIR:?REPORT_DIR required}"
command -v dvc >/dev/null 2>&1 || { echo "dvc is not installed" >&2; exit 1; }
dvc repro
python -m src.data.report --report-dir "$REPORT_DIR"
