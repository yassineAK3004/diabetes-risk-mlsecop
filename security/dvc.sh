#!/usr/bin/env bash
set -euo pipefail

# Keep DVC's CLI isolated. Its pipeline commands still use the project's Python.
root=.venv/dvc-pp80
if [[ ! -f "$root/pyvenv.cfg" ]]; then
  # pygit2 publishes PyPy 3.12 wheels for the pp80 ABI.
  uv venv --python pypy@3.12.14 "$root"
fi
bin="$root/bin"
if [[ -d "$root/Scripts" ]]; then bin="$root/Scripts"; fi
py="$bin/python"
if [[ -f "$py.exe" ]]; then py="$py.exe"; fi
site=$("$py" -c 'import sys, sysconfig
if sys.implementation.name != "pypy" or sys.version_info[:2] != (3, 12):
    raise SystemExit("DVC requires PyPy 3.12")
print(sysconfig.get_path("purelib"))')
uv pip install --python "$py" --only-binary pygit2 'dvc==3.67.1'
uv pip check --python "$py"
python -m pip_audit --strict --path "$site"
"$bin/dvc" dag --dot
