#!/usr/bin/env bash
# Operator ONLY, after collection. Never invokes a construction agent.
set -euo pipefail
umask 077
R=$(realpath "${2:?usage: bash bench/pilot-assess.sh prepare|finish RESULTS}")
P=${P:-.venv/bin/python}; B=$R/blind; SHARE=$R/reviewer-packet
[[ $(git rev-parse HEAD) == "$(jq -r .scorer "$R/freeze.json")" ]] || { echo 'Use the frozen operator checkout' >&2; exit 2; }
rerate() {
  local f
  for f in "$R"/slot-*/run.json; do
    test -f "$f" || continue
    "$P" bench/score.py run "${f%/*}" --brief "$(jq -r .brief "$f")" >> "$R/private-scoring.log"
  done
}
case $1 in
  prepare)
    test ! -e "$B" && test ! -e "$SHARE" || { echo 'Refusing to replace a blind packet' >&2; exit 2; }
    rerate
    "$P" bench/score.py sheets "$R" --out "$B"
    mkdir "$SHARE"; cp "$B/rubric.json" "$SHARE/"
    for s in "$B"/model-*; do
      test -d "$s" || continue
      id=${s##*/}; mkdir "$SHARE/$id"; cp "$s"/{home,front,right,top}.png "$SHARE/$id/"
      run=$(jq -er --arg id "$id" '.[$id]' "$B/key.json"); jq -r .case "$run/run.json" > "$SHARE/$id/subject.txt"
    done
    echo 'Give only the packet and neutral briefs/reference pictures to the independent reviewer.';;
  finish)
    # Require a complete returned rubric, not just the entries the reviewer remembered.
    "$P" - "$B/key.json" "$SHARE/rubric.json" <<'PY'
import json, sys
key, marks = (json.load(open(p)) for p in sys.argv[1:])
if set(key) != set(marks) or any(type(row.get(k)) is not int or not 1 <= row[k] <= 5
    for row in marks.values() for k in ('identity','features','construction','finish','character')):
    raise SystemExit('Incomplete or invalid blind ratings')
PY
    cp "$SHARE/rubric.json" "$B/rubric.json"
    "$P" bench/score.py unblind "$B"; rerate
    "$P" bench/score.py table "$R" > "$R/ordinary.md"
    "$P" bench/pilot_table.py "$R" > "$R/per-attempt.csv"
    "$P" bench/pilot_usage.py "$R" --out "$R/private-usage";;
  *) echo 'Expected prepare or finish' >&2; exit 2;;
esac
