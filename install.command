#!/bin/bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else "Python 3.11 oder neuer erforderlich.")'
python3 -m venv .venv
.venv/bin/python -m pip install .
.venv/bin/flin-image-mcp configure
.venv/bin/flin-image-mcp desktop-config
