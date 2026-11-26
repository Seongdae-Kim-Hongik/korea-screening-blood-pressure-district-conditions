#!/bin/bash
S="${ST_ROOT:-$(cd "$(dirname "$0")/../.." && pwd)}"; R="$S/04_분석/HBP/results_std3"; cd "$S/01_스크립트"
export ST_VER=std3 ST_THREADS=1 ST_GRAPH="$S/04_분석/HBP/graph_593.graph" TAG=HBP NCO=HTNTC,UNDXHC
for I in 0 4; do
  rm -f "$R/S43_part_KH_typeIII.csv"
  KH_INIT=$I ./rslot.sh Rscript 88k_struct_kh_hbp.R kh > ../04_분석/HBP/run_std3_88k_kh3_init$I.log 2>&1
  cp "$R/S43_part_KH_typeIII.csv" "$R/S43_part_KH_typeIII_init$I.csv.bak"
done
echo "KH3 INIT DONE"
