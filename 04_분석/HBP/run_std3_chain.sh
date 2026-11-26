#!/bin/bash
#  r1 반영: B016 bare wait 없음(모든 백그라운드는 PID로 wait) · B017/B017b 단계마다 rc를 rc_list_<날짜>.log에 기록 ·
#           B009b 시작 전 81 사본에 ST_MV_RANGE 블록 grep 확인 · B029 공유 81 대신 81_fit_inla_hbp.R · B123 ⑤ 데이터 게이트를 81 전에 실행 ·
#           B038b 부록 변형(sens3)은 주모형 S3 생성 뒤에 시작.
set -u
S="${ST_ROOT:-$(cd "$(dirname "$0")/../.." && pwd)}"; cd "$S" || exit 1; RS="$S/01_스크립트/rslot.sh"
T=HBP; L="$S/04_분석/$T"; GR="$L/graph_593.graph"; D=$(date +%y%m%d); NW=3; NMV=200
F81=81_fit_inla_hbp.R; GATE="${ST_GATE_DIR:-$S/gatecode}"; RC="$L/rc_list_${D}.log"
rc(){ local name=$1; shift; "$@"; local r=$?; echo "$(date '+%F %T')|$name|rc=$r" >> "$RC"; return $r; }
waitpid(){ local name=$1 pid=$2; wait "$pid"; local r=$?; echo "$(date '+%F %T')|$name|pid=$pid|rc=$r" >> "$RC"; return $r; }
lw(){ while [ "$(sysctl -n vm.loadavg | awk '{print int($2)}')" -gt 12 ]; do sleep 60; done; }   # 1분 load ≤12

# 0) 시작 전 점검
[ "$(grep -c ST_MV_RANGE 01_스크립트/$F81)" -ge 1 ] || { echo "ST_MV_RANGE 블록 없음"; exit 1; }
# 1) 패널
rc panel_std3 env ST_VER=std3 python3 01_스크립트/80_build_disease_panel_v.py $T > "$L/run_80.log" 2>&1 || exit 1
# 2) 데이터 게이트(모형 전, S02 ②)
COLS=$(python3 -c "import json;c=json.load(open('$L/config_${T}_std3.json'));print(','.join(['population','E','cases','offset']+[v+'_raw' for v in c['forced']+c['candidates']+c['negative_controls']]))")
python3 "$GATE/data_gate.py" "$L/panel_${T}_std3.csv" --region fbd_region > "$L/data_gate_${T}_std3_${D}.txt" 2>&1; echo "$(date '+%F %T')|data_gate|rc=$? (rc=1은 경고, 판정은 보고서)" >> "$RC"
rc panel_gate python3 "$GATE/panel_gate.py" "$L/panel_${T}_std3.csv" --name-col fbd_region --cols "$COLS" --positive population,E,offset --years 2019-2024 > "$L/panel_gate_${T}_std3_${D}.txt" 2>&1 || exit 1
# 3) 주모형 S1–S6(+S7 사양표)
export ST_VER=std3 ST_THREADS=1 ST_GRAPH="$GR"
lw; rc 81a bash -c "cd 01_스크립트 && ST_MV_STOP=1 $RS Rscript $F81 $T" > "$L/run_std3_81a.log" 2>&1 || exit 1
# 4) 부록 변형(주모형 S3 뒤에 시작, B038b)
( for V in s577 s2 sc sp aux full; do lw; rc "panel_$V" env ST_VER=$V python3 01_스크립트/80_build_disease_panel_v.py $T && \
    rc "81_$V" bash -c "cd 01_스크립트 && ST_VER=$V ST_THREADS=1 ST_MV_N=2 ST_GRAPH=$([ $V = s577 ] || echo "$GR") $RS Rscript $F81 $T"; done ) > "$L/run_sens3.log" 2>&1 & P_SENS=$!
lw; ( cd 01_스크립트 && $RS Rscript 81R_hbp_refit_binom.R $T ) > "$L/run_std3_81R.log" 2>&1 & P_81R=$!
# 5) S7 워커(PID별 wait)
STEP=$(( (NMV + NW - 1) / NW )); PIDS=()
for k in $(seq 0 $((NW-1))); do a=$(( k*STEP+1 )); b=$(( (k+1)*STEP )); [ $b -gt $NMV ] && b=$NMV; lw
  ( cd 01_스크립트 && ST_MV_RANGE=$a-$b $RS Rscript $F81 $T ) > "$L/run_std3_81_mv_$a-$b.log" 2>&1 & PIDS+=("$!:mv_$a-$b"); sleep 20; done
for x in "${PIDS[@]}"; do waitpid "${x#*:}" "${x%%:*}" || exit 1; done
lw; rc 81b bash -c "cd 01_스크립트 && $RS Rscript $F81 $T" > "$L/run_std3_81b.log" 2>&1 || exit 1
waitpid 81R $P_81R; waitpid sens3 $P_SENS || exit 1
# 6) 보고서·그림
rc 82L python3 01_스크립트/82L_core_report_nwin.py $T $D > "$L/run_std3_82.log" 2>&1
rc 83 python3 01_스크립트/83_check_report.py $T $D >> "$L/run_std3_82.log" 2>&1
rc 87 python3 01_스크립트/87_window_grid.py $T std3
rc 85 bash -c "cd 01_스크립트 && TAG=$T ST_VER=std3 $RS Rscript 85_window_maps.R $T std3"
rc 86 python3 01_스크립트/86_yearly_maps_ehsa_hbp.py $T std3
# 7) 민감도 묶음(PID별 wait)
rc 88g_prep python3 01_스크립트/88g_sens_prep.py $T std3 HTNTC,UNDXHC || exit 1
cd 01_스크립트; export TAG=$T NCO=HTNTC,UNDXHC; PIDS=()
for G in 1 2 3 4 5 6; do lw; GROUP=$G $RS Rscript 88g_sens_suite_hbp.R > "$L/run_std3_88g_$G.log" 2>&1 & PIDS+=("$!:88g_$G"); sleep 5; done
lw; $RS Rscript 88h_ppc_varpart.R > "$L/run_std3_88h.log" 2>&1 & PIDS+=("$!:88h")
for G in nb struct kh review conf; do lw; $RS Rscript 88k_struct_kh_hbp.R $G > "$L/run_std3_88k_$G.log" 2>&1 & PIDS+=("$!:88k_$G"); sleep 5; done
for x in "${PIDS[@]}"; do waitpid "${x#*:}" "${x%%:*}"; done
cd "$S"; rc 89g env TAG=$T ST_VER=std3 python3 01_스크립트/89g_sens_combine.py $T std3 > "$L/run_std3_89g.log" 2>&1
echo "rc 목록: $RC"; grep -v "rc=0" "$RC" || echo "모든 단계 rc=0"
