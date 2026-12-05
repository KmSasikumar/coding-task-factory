#!/bin/bash
# Participant-guide name for the verifier entry; delegates to test.sh
# (the entry Harbor 0.25 actually executes).
set -e
exec /tests/test.sh
