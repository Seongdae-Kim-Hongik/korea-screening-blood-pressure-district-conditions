#!/bin/bash
S="${ST_ROOT:-$(cd "$(dirname "$0")/../.." && pwd)}"; X="$S/04_분석/HBP/results_std3_extra"; cd "$S/01_스크립트"
export ST_VER=std3 ST_THREADS=1 ST_GRAPH="$S/04_분석/HBP/graph_593.graph" TAG=HBP NCO=HTNTC,UNDXHC FOCAL=ext__public_sport_fac_per100k
G=$1; L="$X/run_88k_${G}.log"
echo "[start $(date '+%F %T')] ./rslot.sh Rscript 88k_struct_kh_hbp_hbpx.R $G" > "$L"
./rslot.sh Rscript 88k_struct_kh_hbp_hbpx.R "$G" >> "$L" 2>&1; rc=$?
echo "[end $(date '+%F %T')] rc=$rc" >> "$L"
