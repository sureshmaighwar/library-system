#!/usr/bin/env bash
#
# Prepare the Python environment for the Django backend.
#
# Creates a virtualenv in `.venv` and installs the backend requirements.
# It is safe to run more than once: an existing environment is reused and
# only the requirements are refreshed.

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV="$ROOT/.venv"
PYTHON="${PYTHON:-python3}"

cd "$ROOT"

if [ ! -x "$VENV/bin/python" ]; then
  echo "Creating the virtualenv in .venv"
  if ! "$PYTHON" -m venv "$VENV" 2>/dev/null; then
    # Some distributions ship Python without ensurepip. Fall back to the
    # official bootstrap script.
    "$PYTHON" -m venv --without-pip "$VENV"
    GET_PIP="$VENV/get-pip.py"
    if [ ! -f "$GET_PIP" ]; then
      curl -fsSL https://bootstrap.pypa.io/get-pip.py -o "$GET_PIP"
    fi
    "$VENV/bin/python" "$GET_PIP"
    rm -f "$GET_PIP"
  fi
fi

echo "Installing the backend requirements"
"$VENV/bin/python" -m pip install --quiet --upgrade pip
"$VENV/bin/python" -m pip install --quiet -r backend/requirements.txt

echo "The backend environment is ready."
