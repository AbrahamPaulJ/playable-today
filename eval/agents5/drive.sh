#!/bin/sh
# Runs the three model arms one after another (the PC is low on memory), each resuming from raw/<arm>.jsonl.
# No usage stop (run 4's 14% rule is not used in run 5; PLAN.md). Progress goes to raw/drive.log.
cd "$(dirname "$0")/../.." || exit 1
for arm in "$@"; do
  echo "$(date -u +%FT%TZ) start $arm" >> eval/agents5/raw/drive.log
  .venv/Scripts/python -I eval/agents5/run.py ask --arm "$arm" >> eval/agents5/raw/drive.log 2>&1 || { echo "FAIL $arm rc=$?" >> eval/agents5/raw/drive.log; exit 1; }
  echo "$(date -u +%FT%TZ) done $arm" >> eval/agents5/raw/drive.log
done
