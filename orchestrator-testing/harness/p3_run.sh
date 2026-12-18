#!/bin/bash
# Phase 3 driver. sequential: one task at a time. parallel: spawn all, then wait for each.
# Usage: p3_run.sh sequential 1 10 | p3_run.sh parallel 11 13
set -u
MODE=$1; FROM=$2; TO=$3
H=/Users/<user>/deepseek-delegate-prerelease/harness
OUT=/Users/<user>/deepseek-delegate-prerelease/benchmark/phase3
cd /tmp || exit 1
wait_idle() {  # ao session wait: 0 idle, 3 needs answer (approver handles), 4 still working
  local sid=$1 end=$((SECONDS + 600)) rc
  while [ $SECONDS -lt $end ]; do
    [ -e "$OUT/STOP-REAL-VAULT" ] && { echo "STOP flag"; exit 2; }
    ao session wait "$sid" >/dev/null 2>&1; rc=$?
    [ $rc -eq 0 ] && return 0
    [ $rc -eq 1 ] && { echo "$sid failed/terminated"; return 1; }
    sleep 2
  done
  echo "$sid timeout"; return 1
}
if [ "$MODE" = sequential ]; then
  for n in $(seq "$FROM" "$TO"); do
    sid=$($H/p3_start.sh "$n"); echo "$(date -u +%T) task $n -> $sid"
    wait_idle "$sid"
    python3 -I $H/p3_finish.py "$(printf %02d "$n")" "$sid" sequential "$(printf %02d "$n")${LABEL_SUFFIX:-}"
  done
else
  declare -a S
  for n in $(seq "$FROM" "$TO"); do
    S[$n]=$($H/p3_start.sh "$n"); echo "$(date -u +%T) task $n -> ${S[$n]}"
  done
  for n in $(seq "$FROM" "$TO"); do wait_idle "${S[$n]}"; done
  for n in $(seq "$FROM" "$TO"); do python3 -I $H/p3_finish.py "$(printf %02d "$n")" "${S[$n]}" parallel; done
fi
echo "$(date -u +%T) $MODE done"
