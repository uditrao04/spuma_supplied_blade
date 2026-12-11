#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 1 ]]; then
    echo "Usage: $0 <OpenFOAM-log-file>" >&2
    exit 2
fi

log_file="$1"
if [[ ! -r "$log_file" ]]; then
    echo "Cannot read log file: $log_file" >&2
    exit 1
fi

source "$HOME/python-envs/pyfoam-env/bin/activate"

temporary_log="/tmp/pyfoam_clean.log"
rm -f -- "$temporary_log"
grep -v "ExecutionTime" "$log_file" > "$temporary_log"

(
    tail -F "$log_file" \
        | grep --line-buffered -v "ExecutionTime"
) >> "$temporary_log" &
tail_pid=$!
trap 'kill "$tail_pid" 2>/dev/null || true' EXIT

export GNUTERM=x11
pyFoamPlotWatcher.py "$temporary_log"
