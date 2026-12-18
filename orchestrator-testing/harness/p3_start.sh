#!/bin/bash
# Phase 3: start one conductor session for task <NN>. Prints the session id.
set -u
N=$(printf %02d "$1")
ROOT=/Users/<user>/deepseek-delegate-prerelease
V=$ROOT/vault
RAW=$ROOT/benchmark/phase3/raw
mkdir -p "$RAW"
cd /tmp || exit 1
PROMPT="PHASE 3 WORKFLOW TEST, task $N. You are the conductor. The notes folder (DEEPSEEK_VAULT) is $V. The source is fixtures/p3/chapter-$N.md, a synthetic chapter of about 220 KB, so do not read it yourself.
Do exactly these steps, using only the tools named:
1. Call mcp__ddtest__deepseek_ask once, with files = [\"fixtures/p3/chapter-$N.md\"] and a task asking DeepSeek for the chapter number and title, and every line that starts with \"Key fact\" (label and value exactly as written), as a short Markdown list.
2. Spot-check exactly 3 of the returned values against the source with ONE Grep tool call: pattern = the 3 values joined with |, path = $V/fixtures/p3/chapter-$N.md, output_mode = content. Do not use Read or Bash.
3. Use the Write tool once to create $V/wiki/phase3/chapter-$N.md with exactly these sections: a first line \"# Chapter <number>: <title>\"; \"## Key facts\" with one bullet \"<label>: <value>\" per key fact; \"## Spot-check\" listing the 3 values and whether each was found; \"## Source\" with the plain text path fixtures/p3/chapter-$N.md.
4. Do not create, edit or delete any other file, do not send reports, and do not use any other tool. Finish with one line: DONE $N."
python3 -c 'import datetime;print(datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="milliseconds"))' > "$RAW/task$N-spawn-requested-at.txt"
ao spawn -p dd-prerelease --mode chat --name "ddtest P3 task $N" --effort low --prompt "$PROMPT" --json > "$RAW/task$N-spawn.json" 2>&1
python3 -I -c "import json;print(json.load(open('$RAW/task$N-spawn.json'))['session']['id'])"
