#!/bin/bash
# Phase 1 attempt start: Orchestra connector test (init + tools/list, no API call), then a fresh session.
set -u
N=$(printf %02d "$1")
ROOT=/Users/<user>/deepseek-delegate-prerelease
RAW=$ROOT/benchmark/phase1/raw
cd /tmp || exit 1
now() { python3 -c 'import datetime;print(datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="milliseconds"))'; }
TASK=$(python3 -I -c "import json;print(json.load(open('$ROOT/benchmark/phase0/fixture-answer-key.json'))['phase1_task'])")

T0=$(now)
CT=$(ao connector test ddtest 2>&1); CT_EXIT=$?
T1=$(now)
printf '{"attempt":"%s","connector_test_started":"%s","connector_test_finished":"%s","connector_test_exit":%d,"connector_test_output":%s}\n' \
  "$N" "$T0" "$T1" "$CT_EXIT" "$(python3 -c 'import json,sys;print(json.dumps(sys.argv[1]))' "$CT")" > "$RAW/attempt$N-connector-test.json"

PROMPT="PRE-RELEASE TEST attempt $1/10. Do exactly these steps and nothing else. Do not run shell commands, do not read or write files, do not send reports, do not use any tool other than the one named below.
1. Count the tools available to you whose name ends with deepseek_ask, and list their full names.
2. Call the tool mcp__ddtest__deepseek_ask exactly once with arguments files = [\"fixtures/phase1-known-answer.md\"] and task = \"$TASK\".
3. Reply with one line TOOLS=<count>: <full names>, then the tool result text verbatim in a code block. Then stop."

echo "$(now)" > "$RAW/attempt$N-spawn-requested-at.txt"
ao spawn -p dd-prerelease --mode chat --name "ddtest P1 attempt $N" --effort low --prompt "$PROMPT" --json > "$RAW/attempt$N-spawn.json" 2>&1
echo "connector_test_exit=$CT_EXIT ($CT)"
python3 -I -c "import json;print(json.load(open('$RAW/attempt$N-spawn.json'))['session']['id'])"
