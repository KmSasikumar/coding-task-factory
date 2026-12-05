#!/bin/bash
# Coding Task Factory — entry points.
#   ./run.sh generate   write all 5 Harbor task packages (no Docker needed)
#   ./run.sh leakage    leakage check only (no Docker needed)
#   ./run.sh run        full lifecycle incl. pytest + Harbor validation
set -e
cd "$(dirname "$0")"
exec python3 -m factory "$@"
