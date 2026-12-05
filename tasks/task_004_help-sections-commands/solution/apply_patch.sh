#!/bin/bash
# Apply the reference solution patch (same step as solve.sh, under the
# participant guide's file name).
set -e
cd /app
git apply /solution/solution.patch
