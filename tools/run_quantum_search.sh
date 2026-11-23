#!/usr/bin/env bash
set -euo pipefail

if [ -f .env ]; then
  set -a
  source .env
  set +a
fi

echo "Launching agentic search loop on Modal (detached)..."
uv run --no-project --python /usr/local/bin/python3 --with modal modal run -d tools/modal_quantum_search.py --benchmark invsqrt --iterations 15
