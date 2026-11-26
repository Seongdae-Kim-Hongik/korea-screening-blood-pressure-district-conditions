#!/bin/bash
# Usage: 01_스크립트/rslot.sh Rscript 81_fit.R ...   (waits for a free slot, then runs)
N=${SK_RSLOTS:-7}; D="${ST_RSLOT_DIR:-${TMPDIR:-$HOME/.cache}/rslots}"; mkdir -p "$D"
while :; do
  for i in $(seq 1 "$N"); do
    if mkdir "$D/s$i" 2>/dev/null; then
      echo $$ > "$D/s$i/pid"; trap 'rm -rf "$D/s'$i'"' EXIT INT TERM
      nice -n 10 "$@"; exit $?
    fi
    # Reclaim slots held by dead processes
    p=$(cat "$D/s$i/pid" 2>/dev/null); [ -n "$p" ] && ! kill -0 "$p" 2>/dev/null && rm -rf "$D/s$i"
  done
  sleep 5
done
