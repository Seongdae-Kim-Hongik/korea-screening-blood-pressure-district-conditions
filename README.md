# Local deprivation, obesity and sports facilities explain little of the district pattern of elevated blood pressure at Korean health screening

Analysis code for a manuscript on the district geography of the elevated blood pressure criterion of the metabolic syndrome at the Korean national general health screening.

Archived version: Zenodo, https://doi.org/10.5281/zenodo.24559505 (v1.0.1).

This code is released under the MIT licence.

## Contents

This repository contains code only. The processed district-year data (analytic panel, expected counts, result tables and boundary file) are not included; they are available from the author on reasonable request. All source statistics are public (see Data sources).

| Path | What it is |
|---|---|
| `01_스크립트/` | Analysis scripts (below) |
| `panel_correction/` | `correct_covariate_pool_hbp.py`: corrections applied to the covariate pool before modeling (village sports facility rows that were shifted, transposed or duplicated in the published 2019-2023 tables; public assistance rates from official welfare statistics) |
| `04_분석/HBP/` | Covariate pool and model settings (`make_pool_sets_hbp.py`, `sets_HBP_*.json`, `config_HBP_std3.json`), data checks (`gate_sqlite_crosscheck_hbp.py`, `gate_zero_year_audit_hbp.py`), the model chain (`run_std3_chain.sh`) and the district adjacency graph (`graph_593.graph`). Sensitivity versions: queen contiguity graph `s577`, without the share aged 80 or older `s2`, unstandardised expected counts `sc`, population-based expected counts `sp`, 2013-2017 `aux`, 2013-2024 including 2018 `full` |
| `04_분석/HBP/MS/build/` | Scripts that read the result tables and write every number, table and figure in the manuscript and supplementary material |

Each script has a header comment describing its inputs and outputs. Comments, docstrings and messages are in English.

## Korean identifiers

Some strings in the code are Korean on purpose: they are identifiers of the public source data, and translating them would break the code. They are

- column and file names of the public source tables and of the district database built from them (KOSIS, National Health Insurance Service, Community Health Survey, e-local indicators, sports facility register), and SQL queries that name these columns;
- category values inside those tables (sex, age bands, total rows, item names such as the metabolic risk factor labels), boundary flags and district alias kinds that are matched against them;
- district and province names used as dictionary keys (for example, Korean-to-English name tables for maps and tables);
- regular expressions that match those names;
- the Korean labels of source variables in the variable dictionary (`label_ko` fields);
- the folder names `01_스크립트`, `02_패널`, `04_분석`, `00_원천` and `02_민감도`.

Every line that holds such an identifier is listed, with the exact strings and the reason, in `korean_identifiers.json` (file, line, strings, reason). Any Korean text outside that list is treated as an error by the release check.

## Data sources

All inputs are public, aggregated statistics. No individual-level data are included.

- Examinees meeting the elevated blood pressure criterion of the metabolic syndrome (systolic >=130 or diastolic >=85 mmHg, or antihypertensive treatment) and examinees, by district and sex and nationally by sex and age: National Health Insurance Service screening statistics, KOSIS tables DT_35007_N138 and DT_35007_N139, 2013-2024.
- Distribution of measured systolic and diastolic blood pressure by province and age: KOSIS DT_35007_N060 to DT_35007_N063 (judgement check).
- Screening targets and attendees: KOSIS DT_35007_N001 and DT_35007_N001_1.
- Population by sex and 5-year age group: Ministry of the Interior and Safety, resident registration statistics.
- District covariates: Community Health Survey (walking, moderate-or-higher physical activity, obesity, high-risk drinking, current smoking), public sports facility register, health-resource statistics (internal medicine specialists), public assistance statistics and KOSIS local indicators (fixed adjustments and negative controls).

## Pipeline

Set `ST_DATA_ROOT` and `ST_GPT_DATASET` to the local copies of the public source files and the read-only district database, then run from the repository root.

| Step | Script | Output |
|---|---|---|
| 1 | `99G_hbp_judgement_gate.py` | Comparison of the published criterion with the measured blood pressure distribution, by year, sex and province |
| 2 | `99H_build_E_hbp.py` (uses `38_build_Estd_all.py`, `40_region_crosswalk.py`, `50_build_master_panel.py`) | District counts (code-based linkage; Sejong from province-level rows) and expected counts by indirect standardisation in 2 sexes x 15 age groups |
| 3 | `04_분석/HBP/make_pool_sets_hbp.py` | Covariate pool and model settings (fixed and hashed before fitting); comparison outcomes |
| 3b | `panel_correction/correct_covariate_pool_hbp.py` | Corrected covariate pool (village sports facilities, public assistance), written to `02_패널/EXT_canonical_pool_HBP_261118.csv`, the name read by `sets_HBP_std3.json` |
| 4 | `80_build_disease_panel_v.py HBP` (`ST_VER=std3`) | Analytic panel |
| 5 | `04_분석/HBP/run_std3_chain.sh` (gates, then `81_fit_inla_hbp.R HBP`, `81R_hbp_refit_binom.R`; `run_std3_tail.sh`, `run_kh3_init.sh`, `run_extra_sensitivity.sh`, `run_extra_sensitivity2.sh` for the remaining steps; `run_extra_sensitivity2.sh compare` runs `88x_hbpx_compare.py`, which compares the additional analyses with the same-run principal refit and adds Benjamini-Hochberg q values to the Gi* classes, after `numbers_hbp.py` has written `MS/build/gi_hbp.csv`) | Principal model, 200-subset multiverse, period models, sensitivity versions; repeat fit and five likelihoods |
| 6 | `85_window_maps.R`, `86_yearly_maps_ehsa_hbp.py`, `87_window_grid.py` | Maps and yearly smoothed ratios |
| 7 | `88g_sens_prep.py HBP std3 HTNTC,UNDXHC`, `88g_sens_suite_hbp.R` (`GROUP=1..6`), `88h_ppc_varpart.R`, `88k_struct_kh_hbp.R` (nb, struct, kh, review) with `kh_constraints_hbp.R`, `89g_sens_combine.py` | Alternative specifications, comparison outcomes, Knorr-Held models, decomposition |
| 8 | `04_분석/HBP/MS/build/` | Manuscript numbers, tables, figures and supplementary material |

The boundary file is found at `data/boundary/final.shp` by default; set `ST_SHP` to use another path.

Other optional environment variables: `ST_ROOT` (analysis root; default is the repository root), `ST_ROOT_ORIG` (root of a second analysis tree built from the uncorrected covariate pool, used only by the panel-correction comparison scripts), `ST_WORK` (working folder of `panel_correction/`), and `ST_GATE_DIR` (folder with the data and panel gate scripts called by `run_std3_chain.sh`; default `$S/gatecode`). The gate scripts in `gatecode/` read two district code tables (`sigungu_key.csv`, 229 district codes; `sigungu_alias.csv`, name aliases) placed in the same folder; they are built from the public administrative district codes and are not included because the repository holds code only. R jobs are wrapped in `rslot.sh` and run with one INLA thread.

## Software

R 4.6.0 with R-INLA 25.10.19, spdep and sf; Python 3.9 with pandas, geopandas, numpy, scipy, matplotlib and python-docx. Other R-INLA versions can shift WAIC and DIC values slightly (numerical optimization), without changing the rate ratios at the reported precision; repeat fits with the same version can also differ in the first decimal of the WAIC.

## Licence

MIT (see `LICENSE`).
