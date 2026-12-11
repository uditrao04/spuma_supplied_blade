#!/usr/bin/env bash
set -euo pipefail

CASE_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
PV_BIN="/opt/paraview-5.13.1-MPI/bin/paraview"
if [[ ! -x "$PV_BIN" ]]; then
    PV_BIN="$(command -v paraview)"
fi

exec "$PV_BIN" --script="$CASE_DIR/view_blade_diagnosis.py"
