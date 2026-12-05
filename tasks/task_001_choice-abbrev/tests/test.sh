#!/bin/bash
# Verifier entry (Harbor runs this from the working directory /app with
# /tests and /solution mounted). Applies the feature-test patch, runs the
# fail_to_pass and pass_to_pass sets, and writes the reward.
set -u
cd /app
git apply /tests/test_patch.diff
mkdir -p /logs/verifier
FTP=$(python3 -c "import json; print(' '.join(json.load(open('/tests/fail_to_pass.json'))))")
PTP=$(python3 -c "import json; print(' '.join(json.load(open('/tests/pass_to_pass.json'))))")
python3 -m pytest $FTP $PTP -q -p no:cacheprovider \
    --junitxml=/logs/verifier/junit.xml > /logs/verifier/pytest.log 2>&1 || true
python3 /tests/compute_reward.py \
    /logs/verifier/junit.xml \
    /tests/fail_to_pass.json \
    /tests/pass_to_pass.json \
    /logs/verifier/reward.txt \
    /logs/verifier/summary.json
cat /logs/verifier/reward.txt
