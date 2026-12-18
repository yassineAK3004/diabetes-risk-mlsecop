#!/usr/bin/env bash
set -euo pipefail
export GITHUB_SHA="${GITHUB_SHA:-$(git rev-parse HEAD)}"
export RUN_KEY="${RUN_KEY:-$(date +%s)-1}"
export REPORT_DIR="$PWD/reports/release"
export IMAGE_REPO=ghcr.io/yassineak3004/diabetes-risk-mlsecop/api
[[ "$GITHUB_SHA" == "$(git rev-parse HEAD)" ]]
for file in data model build security staging production smoke rollback promote; do
  [[ -s "ops/$file.sh" ]] || { echo "Missing ops/$file.sh" >&2; exit 1; }
done
: "${MLFLOW_TRACKING_URI:?}"
mkdir -p "$REPORT_DIR"
for step in data model build security staging; do
  bash "ops/$step.sh"
done
# Verify the staged service before recording the CI result.
bash ops/smoke.sh staging
python - <<'PY'
import json
from pathlib import Path
p = Path("reports/release")
stage = json.loads((p / "staging.json").read_text())
identity = {k: stage[k] for k in ("sha", "run", "data_hash", "model_version", "image")}
(p / "ci.json").write_text(json.dumps(dict(identity, tests=True)))
PY
python src/release_gate.py "$REPORT_DIR" "$GITHUB_SHA" "$RUN_KEY"
if ! bash ops/production.sh || ! bash ops/smoke.sh production || ! bash ops/promote.sh; then
  echo "Deployment failed; restoring previous release" >&2
  bash ops/rollback.sh
  exit 1
fi
