#!/bin/sh
# Runs one Claude arm in chunks of 15 questions, reading weekly usage before each chunk (PLAN.md budget rule):
# stops when the week reaches 14%. Usage readings are appended to raw/usage.log.
arm="$1"
cd "$(dirname "$0")/../.." || exit 1
while :; do
  u=$(MSYS_NO_PATHCONV=1 claude -p "/usage" 2>/dev/null | grep -i "current week (all" | head -1)
  pct=$(echo "$u" | sed -n 's/.*: \([0-9]*\)% used.*/\1/p')
  echo "$(date -u +%FT%TZ) $arm before chunk: $u" >> eval/agents4/raw/usage.log
  if [ -z "$pct" ] || [ "$pct" -ge 14 ]; then echo "STOP $arm: weekly usage '$u'"; exit 4; fi
  out=$(.venv/Scripts/python -I eval/agents4/run.py ask --arm "$arm" --limit 15 2>&1); rc=$?
  echo "$out"
  [ $rc -ne 0 ] && exit $rc
  echo "$out" | grep -q ": 0 to ask" && exit 0
done
