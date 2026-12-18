#!/usr/bin/env bash
set -euo pipefail
: "${GITHUB_SHA:?GITHUB_SHA required}"
: "${RUN_KEY:?RUN_KEY required}"
: "${REPORT_DIR:?REPORT_DIR required}"
bin=.venv/dvc-pp80/bin
if [[ -d .venv/dvc-pp80/Scripts ]]; then bin=.venv/dvc-pp80/Scripts; fi
"$bin/dvc" repro
python -m src.data.report --report-dir "$REPORT_DIR"
