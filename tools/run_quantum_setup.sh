#!/usr/bin/env bash
set -euo pipefail

# Load environment variables from .env if present
if [ -f .env ]; then
  # Export non-comment lines
  set -a
  source .env
  set +a
fi

echo "Running Modal quantum setup job..."
uv run --no-project --python /usr/local/bin/python3 --with modal modal run tools/modal_quantum_setup.py
