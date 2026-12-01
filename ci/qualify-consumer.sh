#!/bin/sh
# Run from the clean consumer checkout. Invoke in a worker with the pinned SEF on PATH.
set -u
export PYTHONDONTWRITEBYTECODE=1
sef validate || exit $?
result=0
sef verify --run || result=1
sef gates || result=1
mkdir -p .sef/state/reports || exit 2
sef report > .sef/state/reports/coverage.json || result=1
sef report --format markdown > .sef/state/reports/coverage.md || result=1
sef audit > .sef/state/reports/assessment.json || result=1
exit "$result"
