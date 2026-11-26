#!/usr/bin/env python3
#  Exit code 0 = pass, 1 = fail (items printed)
import sys, os, re, glob, subprocess, json
import pandas as pd
from pypdf import PdfReader
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VER = os.environ.get("ST_VER", "").strip(); SUF = f"_{VER}" if VER else ""   # Version branch
TAG = sys.argv[1]; OUTD = os.path.join(ROOT, "04_분석", TAG); RES = os.path.join(OUTD, "results" + SUF)
pdfs = sorted(glob.glob(os.path.join(OUTD, f"{sys.argv[2] if len(sys.argv)>2 else '*'}_{TAG}_core{SUF}.pdf")))
assert pdfs, "core PDF missing"; PDF = pdfs[-1]
txt = subprocess.run([os.environ.get("ST_PDFTOTEXT", "pdftotext"), "-layout", PDF, "-"], capture_output=True, text=True).stdout
if not txt.strip(): txt = "\n".join(p.extract_text() or "" for p in PdfReader(PDF).pages)
npages = len(PdfReader(PDF).pages)
fails = []
# Forbidden terms (other diseases, leftovers from other analyses, not-computed markers)
FORB = r"dysentery|typhoid fever|Incheon Bay|Jinju|Sacheon|NB000|\[not computed\]|age-standardized|notified|Shigell|Typhoid|Salmonell|Norovir|EHEC|nan \(|NaN|None\)|\{.*?\}"
if TAG == "NBKID": FORB += r"|care users|298-category|8 ten-year groups|1000000000000|older-adult share dropped"
hits = [(m.group(0), txt[max(0, m.start()-25):m.end()+25].replace("\n", " ")) for m in re.finditer(FORB, txt)]
# Place names are legitimate in map labels; the pattern above only catches the specific forbidden phrases
if hits: fails.append(f"{len(hits)} forbidden terms: " + "; ".join(f"{h[0]}«{h[1]}»" for h in hits[:8]))
# Numbers checked against the result files
rd = lambda f: pd.read_csv(os.path.join(RES, f), encoding="utf-8-sig")
T = re.sub(r"\s+", " ", txt)
MAIN = rd("S3_main_IRR.csv"); META_KO = dict(zip(MAIN['cov'], MAIN.label_ko)); CMP = pd.read_csv(os.path.join(OUTD, f"HM_setcompare_{TAG}{SUF}.csv"), encoding="utf-8-sig")
BEST = dict(l.split("=", 1) for l in open(os.path.join(OUTD, f"HM_best_{TAG}{SUF}.txt"), encoding="utf-8").read().splitlines() if "=" in l)
for r in MAIN[MAIN.role == "hypothesis"].itertuples():
    s = f"{r.IRR:.3f} ({r.lo:.3f}-{r.hi:.3f})"
    if s not in T: fails.append(f"principal-model IRR missing: {r.cov} {s}")
    if r.cred and f"{META_KO[r.cov]} {r.IRR:.3f}" not in T: fails.append(f"credible variable missing from the summary: {r.cov}")
w = CMP[CMP.set == BEST["best_set"]].WAIC.iloc[0]
if f"{w:,.1f}" not in T: fails.append(f"best-set WAIC missing: {w:,.1f}")
if BEST["best_set"] not in T: fails.append("best-set name missing")
WF = rd("S4_window_fit.csv")
for r in WF.itertuples():
    if f"n={r.n_obs:,}" not in T: fails.append(f"window n missing: {r.window} {r.n_obs}")
MF = rd("S3_main_fit.csv").iloc[0]
if f"{int(MF.n_hotspot)} hotspots" not in T: fails.append("hotspot count missing")
NEG = rd("S3_negcontrol.csv")
for r in NEG.itertuples():
    if f"{r.IRR:.3f} ({r.lo:.3f}-{r.hi:.3f})" not in T: fails.append(f"negative-control values missing: {r.cov}")
MV = rd("S7_multiverse_summary.csv")
if f"{int(MV.n_specs_total.iloc[0])} multiverse specifications" not in T: fails.append("multiverse specification count missing")
# Summary length (docx paragraphs; PDF extraction mixes in line-break spaces)
from docx import Document
ny = 0
for para in Document(PDF[:-4] + ".docx").paragraphs:
    t = para.text.strip()
    if t.startswith("Summary: "):
        ny += 1; y = t[len("Summary: "):].strip()
        if len(y) > 480: fails.append(f"summary longer than 480 characters ({len(y)}): {y[:40]}")
if ny < 8: fails.append(f"too few summary paragraphs: {ny}")
# No asterisks in tables
if re.search(r"\d\*", T): fails.append("asterisk after a number found")
print(f"[83] {os.path.basename(PDF)} - {npages} pages - {len(hits)} forbidden - {len(fails)} number checks failed")
for f in fails: print("  ✗", f)
sys.exit(1 if fails else 0)
