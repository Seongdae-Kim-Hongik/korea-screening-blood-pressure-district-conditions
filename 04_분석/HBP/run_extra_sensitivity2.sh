#!/bin/bash
S="${ST_ROOT:-$(cd "$(dirname "$0")/../.." && pwd)}"; X="$S/04_분석/HBP/results_std3_extra2"; cd "$S/01_스크립트"
export ST_GRAPH="$S/04_분석/HBP/graph_593.graph"
G=$1; L="$X/run_88x_${G}.log"
echo "[start $(date '+%F %T')] ./rslot.sh Rscript 88x_hbpx_extra2.R $G" > "$L"
./rslot.sh Rscript 88x_hbpx_extra2.R "$G" >> "$L" 2>&1; rc=$?
echo "[end $(date '+%F %T')] rc=$rc" >> "$L"; echo $rc > "$X/rc_88x_${G}.txt"
