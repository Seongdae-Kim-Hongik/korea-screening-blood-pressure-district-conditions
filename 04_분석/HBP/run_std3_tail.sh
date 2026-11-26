#!/bin/bash
set -x
S="${ST_ROOT:-$(cd "$(dirname "$0")/../.." && pwd)}"; cd "$S"; RS="$S/01_스크립트/rslot.sh"; T=HBP; D=261126
export ST_VER=std3 ST_THREADS=1 ST_GRAPH="$S/04_분석/$T/graph_593.graph"
python3 01_스크립트/88g_sens_prep.py $T std3 HTNTC,UNDXHC || exit 1
cd 01_스크립트; export TAG=$T NCO=HTNTC,UNDXHC; L=../04_분석/$T
for G in 1 2 3 4 5 6; do GROUP=$G $RS Rscript 88g_sens_suite_hbp.R > $L/run_std3_88g_$G.log 2>&1 & sleep 3; done
$RS Rscript 88h_ppc_varpart.R > $L/run_std3_88h.log 2>&1 &
for G in nb review; do $RS Rscript 88k_struct_kh_hbp.R $G > $L/run_std3_88k_$G.log 2>&1 & sleep 3; done
cd ..
while pgrep -f "81_fit_inla.R HBP" >/dev/null; do sleep 30; done
grep -q "Error\|halted" 04_분석/$T/run_std3_81b.log && echo "81b ERROR"
python3 01_스크립트/82L_core_report_nwin.py $T $D > 04_분석/$T/run_std3_82.log 2>&1
python3 01_스크립트/83_check_report.py $T $D >> 04_분석/$T/run_std3_82.log 2>&1
echo "CHAIN done"
python3 01_스크립트/87_window_grid.py $T std3; (cd 01_스크립트 && TAG=$T ST_VER=std3 $RS Rscript 85_window_maps.R $T std3); python3 01_스크립트/86_yearly_maps_ehsa_hbp.py $T std3
wait
if grep -q 'KH_typeII FAILED' 04_분석/$T/run_std3_88k_kh_early.log; then (cd 01_스크립트 && KH_INIT=0 $RS Rscript 88k_struct_kh_hbp.R kh > ../04_분석/$T/run_std3_88k_kh_init0.log 2>&1); fi
TAG=$T ST_VER=std3 python3 01_스크립트/89g_sens_combine.py $T std3 > 04_분석/$T/run_std3_89g.log 2>&1
echo "ALL rc=$?"; grep -l "FAILED" 04_분석/$T/run_std3_88*.log; true
