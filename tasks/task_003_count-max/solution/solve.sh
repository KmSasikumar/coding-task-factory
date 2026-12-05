#!/bin/bash
# Oracle: apply the reference solution to the repo at /app.
set -e
cd /app
git apply /solution/solution.patch
