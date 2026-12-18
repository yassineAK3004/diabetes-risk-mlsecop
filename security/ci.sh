#!/usr/bin/env bash
set -euo pipefail
if command -v gitleaks >/dev/null; then
  gitleaks git --redact --no-banner .
else
  MSYS_NO_PATHCONV=1 docker run --rm -v "$PWD:/repo:ro" -w /repo \
    zricethezav/gitleaks:v8.24.3 git --redact --no-banner .
fi
python -m pip_audit --strict --local
bash security/dvc.sh
