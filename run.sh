#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

if command -v poetry >/dev/null 2>&1 \
    && poetry_env="$(poetry env info --path 2>/dev/null)" \
    && [[ -x "$poetry_env/bin/python" ]]; then
    exec "$poetry_env/bin/python" -m uvicorn src.main:app --reload
fi

if [[ -x ".venv/bin/python" ]]; then
    exec ".venv/bin/python" -m uvicorn src.main:app --reload
fi

printf 'No Poetry or project virtual environment found. Run `poetry install` or create `.venv` first.\n' >&2
exit 1
