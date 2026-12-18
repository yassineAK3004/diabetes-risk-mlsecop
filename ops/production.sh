#!/usr/bin/env bash
set -euo pipefail
exec python -m k8s.release production "$@"
