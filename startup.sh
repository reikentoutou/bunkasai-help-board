#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"
export PYTHONPATH="$PWD/vendor${PYTHONPATH:+:$PYTHONPATH}"
exec python -m gunicorn --bind "0.0.0.0:${PORT:-8000}" 'app:create_app()'
