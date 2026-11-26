#  r1(11/26): ③ 줄번호 lnNumType 제거(E179·E189·E249, Elsevier 자동 부여) ④ tblPr 자식 스키마 순서·tblLayout 중복 제거(E118·E124·E296) ⑤ 표 수준 top/bottom = nil(셀 수준 3선만, E110) ⑥ 표 셀 좌우 여백 40 twips(E128). 본문 글자는 바꾸지 않음(전후 텍스트 동일 assert, E118).
import re, sys, zipfile, shutil
from lxml import etree
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"; q = lambda t: f"{{{W}}}{t}"
ORDER = ["tblStyle", "tblpPr", "tblOverlap", "bidiVisual", "tblStyleRowBandSize", "tblStyleColBandSize", "tblW", "jc", "tblCellSpacing", "tblInd", "tblBorders", "shd", "tblLayout", "tblCellMar", "tblLook", "tblCaption", "tblDescription"]
def text_of(root): return "".join(t.text or "" for t in root.iter(q("t")))
def fix_document(b):
    root = etree.fromstring(b); before = text_of(root)
    for ln in list(root.iter(q("lnNumType"))): ln.getparent().remove(ln)
    for tblPr in root.iter(q("tblPr")):
        seen = {}
        for ch in list(tblPr):
            tag = etree.QName(ch).localname
            if tag in seen: tblPr.remove(ch); continue   # 중복(tblLayout 2회 등) 제거, 첫 것 유지
            seen[tag] = ch
        b_ = seen.get("tblBorders")
        if b_ is not None:
            for edge in ("top", "bottom"):
                e = b_.find(q(edge))
                if e is not None:
                    for a in list(e.attrib): del e.attrib[a]
                    e.set(q("val"), "nil")
        if "tblCellMar" not in seen:
            m = etree.SubElement(tblPr, q("tblCellMar"))
            for side in ("left", "right"):
                x = etree.SubElement(m, q(side)); x.set(q("w"), "40"); x.set(q("type"), "dxa")
            seen["tblCellMar"] = m
        kids = sorted(list(tblPr), key=lambda c: ORDER.index(etree.QName(c).localname) if etree.QName(c).localname in ORDER else 99)
        for c in list(tblPr): tblPr.remove(c)
        for c in kids: tblPr.append(c)
    out = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
    assert text_of(etree.fromstring(out)) == before, "본문 글자 변화"
    return out
def fix(path):
    tmp = path + ".tmp"; zin = zipfile.ZipFile(path); zout = zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED)
    for it in zin.infolist():
        b = zin.read(it.filename)
        if it.filename == "word/document.xml":
            b = fix_document(b)
            s = b.decode("utf-8"); s = re.sub(r'(<w:[a-zA-Z]+ w:val="nil")(?: w:sz="[^"]*"| w:space="[^"]*"| w:color="[^"]*")+', r"\1", s); b = s.encode("utf-8")
        if it.filename == "word/styles.xml":
            s = b.decode("utf-8")
            s = re.sub(r'w:color w:val="(1F4D78|4F81BD|365F91|243F60|2E74B5|1F3763|2F5496)"', 'w:color w:val="000000"', s)
            s = re.sub(r'\s+w:theme(Color|Shade|Tint)="[^"]*"', "", s)
            s = re.sub(r'"(1F4D78|4F81BD|365F91|243F60|2E74B5|1F3763|2F5496)"', '"000000"', s)
            def heading(m):
                st = m.group(0)
                if "<w:rFonts" in st: st = re.sub(r"<w:rFonts[^>]*/>", '<w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>', st)
                else: st = st.replace("<w:rPr>", '<w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>', 1)
                return st
            s = re.sub(r'<w:style [^>]*w:styleId="(Heading[1-9]|Title|Heading1Char|Heading2Char|Heading3Char)".*?</w:style>', heading, s, flags=re.S)
            b = s.encode("utf-8")
        zout.writestr(it, b)
    zout.close(); zin.close(); shutil.move(tmp, path)
    z = zipfile.ZipFile(path); d = z.read("word/document.xml").decode(); st = z.read("word/styles.xml").decode()
    print(path.split("/")[-1], "nil+sz", len(re.findall(r'w:val="nil"[^/]*w:sz', d)), "themecolor", len(re.findall("1F4D78|4F81BD", st)), "lnNum", d.count("lnNumType"),
          "tblLayout", d.count("<w:tblLayout"), "tables", d.count("<w:tbl>"), "cellMar", d.count("<w:tblCellMar"))
if __name__ == "__main__":
    for p in sys.argv[1:]: fix(p)
