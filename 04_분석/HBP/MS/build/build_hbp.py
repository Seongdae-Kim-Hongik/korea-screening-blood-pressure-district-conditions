#   Keywords 1-7, highlights 3-5 lines <=85 characters (separate file), single-anonymised, bracketed numbers (order of appearance), Elsevier reference style, CRediT, declarations before the references.
import os, re, json, subprocess
from docx.shared import Pt
from docx.oxml.ns import qn
from manuscript_engine import ManuscriptEngine
import content_hbp as C
HERE = os.path.dirname(os.path.abspath(__file__)); MS = os.path.dirname(HERE); OUT = os.path.join(MS, "out"); os.makedirs(OUT, exist_ok=True)
N = C.N; REFS = json.load(open(os.path.join(HERE, "refs_hbp.json"), encoding="utf-8")); th = C.th
_zf = os.path.join(OUT, "zenodo_doi.txt"); ZENODO = open(_zf).read().strip() if os.path.exists(_zf) else "[ZENODO DOI]"
REPO = C.REPO; GITHUB = f"https://github.com/Seongdae-Kim-Hongik/{REPO}"
TITLE = C.TITLE; ORCID = "0000-0002-1525-0091"
ADDRESS = "Department of Biohealth Convergence Open Sharing System, Hongik University, 94 Wausan-ro, Mapo-gu, Seoul 04066, Republic of Korea"
EMAIL = os.environ.get("AUTHOR_EMAIL", "")
FUNDING = "This research did not receive any specific grant from funding agencies in the public, commercial, or not-for-profit sectors."
COI = "The author declares no known competing financial interests or personal relationships that could have appeared to influence the work reported in this paper."
ETHICS = "The Institutional Review Board of Hongik University approved the study (7002340-202511-HR-012; continuing review 7002340-202611-HR-040) and waived informed consent because only published aggregate statistics were used."
AI_STATEMENT = "During the preparation of this work the author used Claude (Anthropic) and ChatGPT (OpenAI) only for translation and English-language editing. After using these tools, the author reviewed and edited the content as needed and takes full responsibility for the content of the published article."
CONTRIB = "Seongdae Kim: Conceptualization, Data curation, Formal analysis, Methodology, Software, Visualization, Writing \u2013 original draft, Writing \u2013 review & editing."
def data_statement(): return ("All source data are public aggregate statistics cited in the Methods. The derived district-year panel is available from the author on reasonable request. "
                              f"The analysis code, which rebuilds this panel from the public tables and refits all models, is openly available on Zenodo (https://doi.org/{ZENODO}) and GitHub ({GITHUB}) under the MIT License.")
SRCS = ("content_hbp.py", "content_intro_methods.py")
def cites(t): return re.sub(r"\s*\[(@[^\]]+)\]", lambda m: " {{" + ",".join(k.strip().lstrip("@") for k in m.group(1).split(";")) + "}}", t)
def all_keys():
    src = "".join(open(os.path.join(HERE, f), encoding="utf-8").read() for f in SRCS)
    src = re.sub(r"(?m)^\s*#.*$", "", src)
    return sorted({k.strip().lstrip("@") for g in re.findall(r"\[(@[^\]]+)\]", src) for k in g.split(";")})
KEYS = all_keys(); _miss = [k for k in KEYS if k not in REFS]; assert not _miss, _miss
def _ini(a):   # "Grundy SM" -> "S.M. Grundy", "Smith SC Jr" -> "S.C. Smith Jr"
    p = a.split(); suf = ""
    if p and p[-1] in ("Jr", "Sr", "II", "III"): suf = " " + p.pop()
    if len(p) >= 2 and p[-1].isupper() and len(p[-1]) <= 4: ini = ".".join(p[-1]) + "."; return f"{ini} {' '.join(p[:-1])}{suf}"
    return a
def ref(k):   # Elsevier numbered style: A.B. Author, ..., Title, J. Abbrev. Vol (Year) pages. https://doi.org/...; more than 6 authors = 6 et al.
    r = REFS[k]
    if r["type"] == "web":
        return f"{r['authors']}, {r['title']}. {r['url']}, {r['year']} (accessed {r['accessed']})."
    au = [_ini(a) for a in r["authors"]]; a = ", ".join(au[:6]) + (", et al." if len(au) > 6 else "")
    s = f"{a}, {r['title'].rstrip('.')}, {r['journal']}. {r.get('vol','')} ({r['year']})"
    if r.get("pages"):
        pg = str(r["pages"]); m = re.fullmatch(r"(\d+)-(\d+)", pg)
        if m and len(m.group(2)) < len(m.group(1)): pg = f"{m.group(1)}-{m.group(1)[:len(m.group(1))-len(m.group(2))]}{m.group(2)}"   # 1640-5 -> 1640-1645
        s += " " + pg.replace("-", "\u2013")
    return s + "." + (f" https://doi.org/{r['doi']}." if r.get("doi") else "")

_PROT = re.compile(r"\d{7}-\d{6}-HR-\d{3}|\d{4}-\d{4}-\d{4}-\d{3}[\dX]|https?://\S+|10\.\d{4,}/\S+")
def dashes(text):
    keep = []; t = _PROT.sub(lambda m: (keep.append(m.group(0)), f"\x00{len(keep)-1}\x00")[1], text)
    t = re.sub(r"(?<=[\d%])-(?=\d)", "\u2013", t); t = re.sub(r"(?<=\bS\d)-(?=S\d)|(?<=\bS\d\d)-(?=S\d)", "\u2013", t); t = re.sub(r"\b(I|II|III|IV)-(I|II|III|IV)\b", "\\1\u2013\\2", t); t = re.sub(r"(\d+th)-(\d+th)", "\\1\u2013\\2", t); t = re.sub(r"\(([A-Z])-([A-Z])\)", "(\\1\u2013\\2)", t)
    return re.sub(r"\x00(\d+)\x00", lambda m: keep[int(m.group(1))], t)
class TX(ManuscriptEngine):
    raw = False; table_bold = True
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        from docx.enum.text import WD_LINE_SPACING
        self.doc.styles["Normal"].paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
        for sct in self.doc.sections:
            for e in sct._sectPr.findall(qn("w:lnNumType")): sct._sectPr.remove(e)
    def _emit(self, p, text, sz=12, bold=False, italic=False):
        if not self.raw: text = re.sub(r"(^|[\s(])-(?=\d)", "\\1\u2212", dashes(text))
        r = super()._emit(p, text, sz, bold, italic)
        for run in p.runs:
            if run.text.startswith("[") and re.fullmatch(r"\[[\d, \-]+\]", run.text): run.text = run.text.replace("-", "\u2013")
        return r
    HEAD_EXTRA = {}
    def head(self, text, level=1):
        c = self.counting; self.counting = False; ex = self.HEAD_EXTRA.get(text, 0)
        if level == 1: p = self.para(text, sz=14, bold=True, double=False, before=16 + ex, after=4)
        elif level == 2: p = self.para(text, sz=12, bold=True, double=False, before=12 + ex, after=2)
        else: p = self.para(text, sz=12, italic=True, double=False, before=6, after=0)
        self.counting = c; return p
    def decl_head(self, text):
        c = self.counting; self.counting = False; p = self.para(text, sz=12, bold=True, double=False, before=24, after=6); self.counting = c; return p
    def landscape_section(self):
        s = super().landscape_section()
        for e in s._sectPr.findall(qn("w:lnNumType")): s._sectPr.remove(e)
        return s
    def new_page(self, orient="portrait"):
        s = super().new_page(orient)
        for e in s._sectPr.findall(qn("w:lnNumType")): s._sectPr.remove(e)
        return s

COVLAB = [("Physical activity", [("walking_rate", "Walking rate, % of adults"), ("moderate_pa_rate", "Moderate-to-vigorous physical activity, % of adults"), ("public_sport_fac", "Public sports facilities per 100,000 residents"), ("village_sport_fac", "Village sports facilities per 100,000 residents")]),
          ("Blood pressure risk behaviors", [("obesity_rate", "Obesity (self-reported), % of adults"), ("high_risk_drinking", "High-risk drinking, % of adults"), ("smoking_rate", "Current smoking, % of adults")]),
          ("Deprivation and care reach", [("screening_uptake", "Screening uptake, % of invited"), ("im_specialists", "Internal medicine specialists per 100,000 residents"), ("basic_livelihood_rate", "Public assistance recipients per 100 residents")]),
          ("Fixed adjustments", [("urban_population_share", "Urban population share, % of residents"), ("physicians_per_1000", "Physicians per 1,000 residents"), ("sex_ratio", "Sex ratio, men per 100 women"), ("fiscal_independence", "Fiscal autonomy, %"), ("pop80_share", "Aged 80 years or older, % of residents")])]
def short(lab): return re.sub(r", (% of (adults|residents|invited)|men per 100 women|%)$", "", lab)   # Table 2 labels (no units; same leading string as Table 1)
def table1():
    import pandas as pd
    T = N["T1"]; cols = ["2019-2021", "2022-2024", "2019-2024"]
    S22 = pd.read_csv(os.path.join(MS, "..", "results_std3_extra", "S22_table1_rates.csv"), encoding="utf-8-sig").set_index("period")
    assert all(abs(S22.loc[c, "crude_rate_per_100"] - 100 * T[c]["rate"]) < 0.01 for c in cols), "S22 harmonisation = Table 1 harmonisation"
    rows = [["__H__", "Elevated blood pressure criterion"], ["  District-years, n"] + [th(T[c]["n"]) for c in cols], ["  Examinee records, million"] + [f"{T[c]['exam']/1e6:.1f}" for c in cols],
            ["  Meeting the criterion, million"] + [f"{T[c]['cases']/1e6:.1f}" for c in cols], ["  Meeting the criterion, % of records"] + [f"{100*T[c]['rate']:.1f}" for c in cols], ["  Age-standardized, %<sup>a</sup>"] + [f"{S22.loc[c, 'age_sex_standardised_rate_per_100']:.1f}" for c in cols],
            ["  District ratio, median<sup>b</sup>"] + [f"{T[c]['sir_med']:.2f}" for c in cols], ["  District ratio, 10th-90th percentile<sup>b</sup>"] + [f"{T[c]['sir_p10']:.2f}-{T[c]['sir_p90']:.2f}" for c in cols]]
    for g, vs in COVLAB:
        rows.append(["__H__", f"{g}, mean (SD)"])
        for v, lab in vs:
            mx = max(abs(T[c]["cov"][v][0]) for c in cols); dp = 0 if mx >= 100 else (2 if mx < 5 else 1)
            rows.append([f"  {lab}"] + [f"{T[c]['cov'][v][0]:,.{dp}f} ({T[c]['cov'][v][1]:,.{dp}f})" for c in cols])
    foot = (f"N = {N['n_districts']} districts; {th(N['n_rows'])} district-years in 2019-2024. <sup>a</sup>National rate directly standardized for sex and 15 age groups to all examinees in 2019-2024. <sup>b</sup>Observed over expected examinees meeting the criterion (sex- and age-standardized), summed over the period. "
            "Means and SDs over district-years; survey rates are age-standardized Community Health Survey rates. Abbreviations: n, number; SD, standard deviation.")
    return ("Table 1. Elevated blood pressure at screening and district characteristics by period, Korea", ["Characteristic"] + cols, rows, foot)
def table2():
    rows = []; f = lambda x: f"{x[0]:.3f} ({x[1]:.3f}-{x[2]:.3f})" if x else "–"
    for g, vs in COVLAB:
        rows.append(["__H__", g])
        for v, lab in vs:
            mv = N["mv"].get(v)
            rows.append([f"  {short(lab)}", f(N["main"][v]), f"{100*mv[0]:.0f}" if mv else "–"])
    foot = (f"Rate ratios per 1 standard deviation with 95% credible intervals from the principal model ({th(N['n_rows'])} district-years). "
            "Credibility uses unrounded limits, so an upper limit shown as 1.000 can be credible. –, fixed adjustment included in every model. "
            "<sup>a</sup>Share of the 200 covariate-subset models containing the characteristic in which the CrI excluded 1. "
            f"None of the 3 credible associations stayed credible in every sensitivity analysis (Fig. 2; Supplementary Table {C.S('§all15§')}). Abbreviations: CrI, credible interval; RR, rate ratio; SD, standard deviation.")
    return ("Table 2. District characteristics and elevated blood pressure at screening, principal model, Korea, 2019-2024",
            ["Characteristic", "RR (95% CrI)", "Subsets credible, %<sup>a</sup>"], rows, foot)

FIGCAP = {
 1: "Elevated blood pressure at health screening across Korean districts. (A) Standardized ratio summed over 2019-2024; solid outlines, Getis-Ord Gi* hot spots; dashed outlines, cold spots (<i>P</i> < 0.05, exploratory, uncorrected). (B) National share of examinees meeting the criterion; the shaded band marks 2018 (partial table, excluded). (C) Median obesity, public assistance, public sports facilities, and population density by hot-spot, other, and cold-spot districts, relative to the highest group. Map lines delineate study areas and do not necessarily depict accepted national boundaries.",
 2: "Rate ratios per 1 standard deviation of 4 district characteristics across model specifications: principal model, Knorr-Held types II-IV (type I in Supplementary Table " + C.S("§struct§") + "), province-by-year effects, Spatial+, and the principal model refitted to treated and to newly suspected hypertension (comparison outcomes). Numbers give the rate ratio; horizontal lines show 95% credible intervals; filled markers, credible (interval excludes 1); open markers, interval includes 1; dotted vertical line, rate ratio = 1.",
}
def _fit(header, rows, avail, tiers=(10, 9.5, 9, 8.5, 8), pad=0.65, first_min=0.44, oneline=True):
    import tablefit as TF
    data = [r for r in rows if r and r[0] not in ("__H__", "__SP__")]; ncol = len(header)
    sp = lambda c: [t for t in re.split(r" +", c) if t]
    for fs in tiers:
        need = []; pref = []
        for j in range(ncol):
            cells = [(TF._plain(header[j]), True)] + [(TF._plain(r[j]).strip(), False) for r in data if j < len(r)]
            n = max(TF._w(t, fs, b) for c, b in cells for t in sp(c) for t in [t]) * 1.08 + pad + (0.33 if j == 0 else 0)
            p = max(max(TF._w(x, fs, b) for x in c.split("\n")) for c, b in cells) * 1.02 + pad + (0.33 if j == 0 else 0)
            if j > 0 and oneline: n = max(n, max(TF._w(c, fs, b) for c, b in cells[1:]) * 1.03 + pad)   # Data cells on one line (long-text tables use oneline=False)
            need.append(n); pref.append(max(p, n))
        need[0] = max(need[0], first_min * avail)
        if sum(need) <= avail:
            extra = avail - sum(need); g0 = min(extra, max(0, pref[0] - need[0])); need[0] += g0; extra -= g0
            want = [0] + [max(0, p - n) for n, p in zip(need[1:], pref[1:])]; tw = sum(want)
            ws = [n + (extra * w / tw if tw > 0 else extra / ncol) for n, w in zip(need, want)]
            k = (avail - 0.02) / sum(ws); ws = [w * k for w in ws]
            return fs, ws
    raise ValueError("Table does not fit the width even at 8 pt - use a landscape page or split the columns")
def put_table(J, t, fs=10, first_min=0.44, oneline=True):
    from docx.enum.text import WD_LINE_SPACING
    c = J.counting; J.counting = False
    sec = J.doc.sections[-1]; avail = (sec.page_width - sec.left_margin - sec.right_margin) / 360000
    f, ws = _fit(t[1], t[2], avail, tiers=tuple(x for x in (10, 9.5, 9, 8.5, 8) if x <= fs), first_min=first_min, oneline=oneline)
    J.table(t[0], t[1], t[2], ws, "", fs=f, title_bold=True)
    tp = [p for p in J.doc.paragraphs if p.text == re.sub(r"</?(?:i|b|sup)>", "", dashes(t[0]))][-1]
    tp.paragraph_format.space_before = Pt(18); tp.paragraph_format.space_after = Pt(4); tp.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
    for r in tp.runs: r.font.size = Pt(11)
    tb = J.doc.tables[-1]
    for row in tb.rows:
        if row.cells[0].text.strip() == "__SP__":
            for cc in row.cells:
                cc.text = ""
                for rr in cc.paragraphs[0].runs: rr.font.size = Pt(2)
                cc.paragraphs[0].paragraph_format.line_spacing = Pt(2)
            trPr = row._tr.get_or_add_trPr(); h = OxmlElement("w:trHeight"); h.set(qn("w:val"), "170"); h.set(qn("w:hRule"), "exact"); trPr.append(h)
    if not oneline:
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        for row in list(tb.rows)[1:]:
            for cc in row.cells:
                for pp in cc.paragraphs: pp.alignment = WD_ALIGN_PARAGRAPH.LEFT
    if t[3]: J.para(t[3], sz=10, double=False, before=4)
    J.counting = c
    return f
from docx.oxml import OxmlElement

def front(J, wc_line=None):
    J.para(f"<b>{TITLE}</b>", sz=16, double=False, after=2)
    J.para("Seongdae Kim<sup>a</sup>", sz=12, double=False, before=2); J.para(f"<sup>a</sup>{ADDRESS}", sz=9, double=False)
    J.para(f"<b>Corresponding author:</b> Seongdae Kim, PhD (address above). Email: {EMAIL}. <b>ORCID:</b> https://orcid.org/{ORCID}", sz=11, double=False, before=2)
    if wc_line: J.para(f"<b>Word count:</b> {wc_line}", sz=11, double=False, before=1)
    J.para(f"<b>Keywords:</b> {C.KEYWORDS}", sz=11, double=False, before=1)
    c_ = J.counting; J.counting = False; J.para("<b>Abstract</b>", sz=14, double=False, before=3, after=0); J.counting = c_
    J.para(" ".join(f"<b>{h}:</b> {t}" for h, t in C.ABSTRACT), align="justify")
DECL_ORDER = ("CRediT authorship contribution statement", "Declaration of competing interest", "Funding", "Ethical approval", "Data availability",
              "Declaration of generative AI and AI-assisted technologies in the manuscript preparation process", "Acknowledgments")
def build(wc_line=None):
    J = TX(cite="bracket"); front(J, wc_line); J.counting = True
    J.head("1. Introduction", 1)
    for p in C.INTRO: J.para(cites(p), indent=True, align="justify")
    J.head("2. Methods", 1)
    for i, x in enumerate(C.METHODS, 1):
        J.head(f"2.{i}. {x[0]}", 2)
        for p in x[1:]: J.para(cites(p), indent=True, align="justify")
    J.head("3. Results", 1)
    for i, x in enumerate(C.RESULTS, 1):
        J.head(f"3.{i}. {x[0]}", 2)
        for p in x[1:]: J.para(cites(p), indent=True, align="justify")
    J.head("4. Discussion", 1); k = 0
    for p in C.DISCUSSION:
        if p.startswith("### "): k += 1; J.head(f"4.{k}. {p[4:].strip()}", 2); continue
        J.para(cites(p), indent=True, align="justify")
    J.head("5. Conclusions", 1)
    for p in C.CONCLUSION: J.para(cites(p), indent=True, align="justify")
    J.head("Clinical perspectives", 1)
    for p in C.CLINICAL: J.para(p, align="justify")
    TXT = {"CRediT authorship contribution statement": CONTRIB, "Declaration of competing interest": COI, "Funding": FUNDING, "Ethical approval": ETHICS_DECL, "Data availability": data_statement(),
           "Declaration of generative AI and AI-assisted technologies in the manuscript preparation process": AI_STATEMENT, "Acknowledgments": "None."}
    for h in DECL_ORDER: J.decl_head(h); J.para(TXT[h], align="justify")
    assert sorted(set(J.cites)) == KEYS, (set(J.cites) ^ set(KEYS))
    J.head("References", 1); J.raw = True; rl = []
    for n, k in enumerate(J.cites, 1):
        s = dashes(f"[{n}] {ref(k)}"); rl.append(s)
        if " https://doi.org/" in s:
            a_, d_ = s.split(" https://doi.org/", 1); p = J.para(a_); p.add_run(" ").add_break();
            J._emit(p, "https://doi.org/" + d_, 12)
        else: J.para(s)
    J.raw = False
    J.head("Figure legends", 1)
    for k in sorted(FIGCAP):
        p = J.para(f"<b>Figure {k}.</b>", sz=11, double=False, before=14, align="justify"); J._emit(p, " " + FIGCAP[k], 10)
    J.counting = False
    J.page_break(); put_table(J, table1(), fs=9); J.page_break(); put_table(J, table2(), fs=9)
    return J, rl
ETHICS_DECL = "Reported in the Methods (section 2.4)."

def _sections(path):
    from docx import Document
    d = Document(path); s = "\n" + "\n".join(p.text for p in d.paragraphs) + "\n"
    i = s.find("\n1. Introduction\n"); j = s.find("\nClinical perspectives\n"); k = s.find("\nReferences\n"); f = s.find("\nFigure legends\n"); assert min(i, j, k, f) >= 0, (i, j, k, f)
    seen = set(); cells = []
    for t in d.tables:
        for r in t.rows:
            for c in r.cells:
                if c._tc in seen: continue
                seen.add(c._tc); cells.append(c.text)
    tcells_dup = " ".join(c.text for t in d.tables for r in t.rows for c in r.cells)
    return s, i, j, k, f, " ".join(cells), tcells_dup
def counts(path):
    s, i, j, k, f, tc, tcd = _sections(path)
    wc = lambda x: len(re.findall(r"\S+", x)); ws = lambda x: len([t for t in re.split(r"[\s\-–—/]+", x) if t])
    body = wc(s[i:j]); rest_text = wc(s[j:k]); refs = wc(s[k:f]); legends = wc(s[f:])
    return dict(body=body, perspectives_decl=rest_text, refs=refs, legends=legends, tables_all_cells=wc(tcd), total_ex_tables=body + rest_text + refs + legends,
                total_incl_tables=body + rest_text + refs + legends + wc(tcd), strict_total=ws(s[i:]) + ws(tc))
def to_pdf(p): subprocess.run([os.environ.get("ST_SOFFICE", "soffice"), "--headless", "-env:UserInstallation=file://" + os.path.join(__import__("tempfile").gettempdir(), "lo_hbp"), "--convert-to", "pdf", "--outdir", os.path.dirname(p), p], check=True, capture_output=True)

if __name__ == "__main__":
    p = os.path.join(OUT, "Manuscript.docx")
    aw = sum(len(t.split()) for _, t in C.ABSTRACT) + len(C.ABSTRACT); assert aw <= 240, aw
    assert 1 <= len(C.KEYWORDS.split(";")) <= 7
    assert len(KEYS) <= 30, len(KEYS)
    assert 3 <= len(C.HIGHLIGHTS) <= 5 and all(len(h) <= 85 for h in C.HIGHLIGHTS), [len(h) for h in C.HIGHLIGHTS]
    J, rl = build(); J.doc_title = "Manuscript"; J.save(p); W0 = counts(p)   # Pass 1: word count (the title page is outside the count and is kept as is in pass 2)
    J, rl = build(f"{W0['total_incl_tables']:,} (text, references, legends, and tables; abstract {aw})"); J.doc_title = "Manuscript"; J.save(p); W = counts(p)
    assert W == W0, (W, W0)
    assert W["total_incl_tables"] <= 4900, W
    assert W["strict_total"] <= 5000, W
    to_pdf(p)
    from pypdf import PdfReader
    HEADS = {x for x in ["1. Introduction", "2. Methods", "3. Results", "4. Discussion", "5. Conclusions", "Clinical perspectives", "References", "Figure legends"]
             + [f"2.{i}. {x[0]}" for i, x in enumerate(C.METHODS, 1)] + [f"3.{i}. {x[0]}" for i, x in enumerate(C.RESULTS, 1)]
             + [f"4.{k}. {t[4:].strip()}" for k, t in enumerate([t for t in C.DISCUSSION if t.startswith("### ")], 1)]} | set(DECL_ORDER)
    for it in range(8):
        orph = [L[-1].strip() for pg in PdfReader(p[:-5] + ".pdf").pages for L in [[l for l in pg.extract_text().split("\n") if l.strip()]] if L and L[-1].strip() in HEADS]
        print("orphan heading", it, orph)
        if not orph: break
        for h in orph: TX.HEAD_EXTRA[h] = TX.HEAD_EXTRA.get(h, 0) + 30
        J, rl = build(f"{W['total_incl_tables']:,} (text, references, legends, and tables; abstract {aw})"); J.doc_title = "Manuscript"; J.save(p); assert counts(p) == W; to_pdf(p)
    assert not orph, orph
    open(os.path.join(OUT, "wordcount.txt"), "w").write("".join(f"{k}={v}\n" for k, v in W.items()) + f"abstract_words={aw}\nrefs_n={len(KEYS)}\ntables=2\nfigures=2\ntitle_words={len(TITLE.split())}\n")
    open(os.path.join(OUT, "references.txt"), "w").write("\n".join(rl))
    open(os.path.join(OUT, "portal_AI_statement.txt"), "w").write(AI_STATEMENT + "\n")
    from docx import Document; from docx.shared import Cm; h = Document(); sec = h.sections[0]; sec.page_width, sec.page_height = Cm(21), Cm(29.7); sec.left_margin = sec.right_margin = sec.top_margin = sec.bottom_margin = Cm(2.54)
    h.styles["Normal"].font.name = "Times New Roman"; h.styles["Normal"].font.size = Pt(12)
    for x in C.HIGHLIGHTS: h.add_paragraph(x, style="List Bullet")
    h.core_properties.author = "Seongdae Kim"; h.core_properties.title = "Highlights"; h.save(os.path.join(OUT, "Highlights.docx"))
    print(W, "| abstract", aw, "| refs", len(KEYS))
