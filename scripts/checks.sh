#!/usr/bin/env bash
set -euo pipefail
shopt -s nullglob
deps=(requirements/*.txt)
python -m pip install pytest==9.2.0 bandit==1.8.6 ruff==0.12.10 "${deps[@]/#/-r}"
python -m pip check
ruff check --select E9,F .
bandit -r src -lll
python -m pytest -q
if [[ -f security/ci.sh ]]; then bash security/ci.sh; fi
