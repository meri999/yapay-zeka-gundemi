"""Yapay Zekâ Gündemi'nin Word taslağı: düz metin. Tasarımı bülten hazırlanırken verilir, burada kutu ve renk yoktur.

Haber başlıkları Word'ün Başlık 3 stilindedir; altında künye, metin ve kaynak durur. Yazılacak yerler köşeli ayraçla gösterilir."""
import io
import re

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

from .rapor import AYLAR, BOLUMLER, GOSTERGELER, donem_adi

YAZI = "Times New Roman"
ARA = "  ·  "


def _temiz(s: str) -> str:
    return " ".join(re.sub(r"[\x00-\x1f\ufffe\uffff\ud800-\udfff]", " ", s or "").split())


def _tarih(s: str) -> str:
    m = re.fullmatch(r"(\d{4})-(\d\d)-(\d\d)", s or "")
    return f"{int(m[3])} {AYLAR[int(m[2]) - 1]} {m[1]}" if m else "[tarih]"


def _bicimle(doc):
    s = doc.sections[0]
    s.page_width, s.page_height = Cm(21), Cm(29.7)
    s.left_margin = s.right_margin = s.top_margin = s.bottom_margin = Cm(2.5)
    for ad, boy, once in (("Normal", 12, 0), ("Heading 1", 15, 18), ("Heading 2", 13, 12), ("Heading 3", 12, 10)):
        st = doc.styles[ad]
        st.font.name, st.font.size, st.font.color.rgb = YAZI, Pt(boy), RGBColor(0, 0, 0)
        f = st.element.get_or_add_rPr().get_or_add_rFonts()
        for k in [k for k in f.attrib if "Theme" in k]:
            del f.attrib[k]
        for k in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
            f.set(qn(k), YAZI)
        st.paragraph_format.space_before, st.paragraph_format.space_after = Pt(once), Pt(4)


def _kaynak(doc, on, m, ad):
    p = doc.add_paragraph(on)
    h = OxmlElement("w:hyperlink")
    h.set(qn("r:id"), p.part.relate_to(m["asil_kaynak"] or m["link"],
                                       "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink", is_external=True))
    r = p.add_run(ad)
    r.underline = True
    h.append(r._element)
    p._element.append(h)


def _haber(doc, m, kunye, yer):
    doc.add_heading(_temiz(m["baslik"]), 3)
    doc.add_paragraph(ARA.join([*kunye, *([] if m["durum"] == "doğrulandı" else ["DOĞRULANACAK"])]))
    doc.add_paragraph(_temiz(m.get("metin")) or f"[{yer}]")


def _not(doc, m):
    if m["not"]:
        doc.add_paragraph(f"Not: {_temiz(m['not'])}")


def _kisa_kaynak(doc, m):
    _not(doc, m)
    _kaynak(doc, f"{_tarih(m['tarih'])}{ARA}{_temiz(m['kaynak'])}{ARA}", m, "Kaynak")


def docx_uret(donem: str, maddeler: list[dict], ozet: str = "", gostergeler: list[dict] = ()) -> bytes:
    doc = Document()
    _bicimle(doc)

    def sec(b):
        return [m for m in maddeler if m["bolum"] == b]

    def bos(L):
        if not L:
            doc.add_paragraph("[Haber seçilmedi]")

    doc.add_paragraph("ENSTİTÜ SOSYAL · AYLIK BÜLTEN")
    doc.add_paragraph().add_run("Dünyadan: Yapay Zekâ Gündemi").bold = True
    doc.add_paragraph(f"{donem_adi(donem)}{ARA}Önemli başlıklar, göstergeler ve haberler")

    doc.add_heading("01  Bu dönem ne oldu?", 1)
    for par in [x for x in ozet.split("\n") if x.strip()] or ["[Dönemin özeti yazılacak]"]:
        doc.add_paragraph(_temiz(par))

    doc.add_heading(f"02  {BOLUMLER['basliklar']['ad']}", 1)
    L = sec("basliklar")
    for m in L:
        _haber(doc, m, ["[ETİKET]", "[Rakam]", "[rakamın açıklaması]"], "Metin yazılacak")
        _kisa_kaynak(doc, m)
    bos(L)

    doc.add_heading(f"03  {GOSTERGELER}", 1)
    t = doc.add_table(rows=5, cols=4, style="Table Grid")
    for satir, g in zip(t.rows, [*gostergeler, {}, {}, {}, {}, {}]):
        for h, ad, yer in zip(satir.cells, ("deger", "ad", "donem", "kaynak"), ("Değer", "Gösterge", "dönem · önceki değer", "kaynak")):
            h.text = _temiz(g.get(ad)) or f"[{yer}]"

    doc.add_heading(f"04  {BOLUMLER['haberler']['ad']}", 1)
    doc.add_paragraph("Dönemin toplum açısından önemli gelişmeleri.")
    L = sec("haberler")
    for m in L:
        _haber(doc, m, ["[KONU]", "[Ülke]", _tarih(m["tarih"])], "Haber metni yazılacak")
        doc.add_paragraph(f"Neden önemli? {_temiz(m.get('neden')) or '[Yazılacak]'}")
        _not(doc, m)
        asil = f'"{_temiz(m["asil_baslik"])}", ' if m.get("asil_baslik") else ""
        _kaynak(doc, f"Kaynak: {_temiz(m['kaynak'])}, {asil}{_tarih(m['tarih'])}. ", m, "Bağlantı")
    bos(L)

    doc.add_heading(f"05  {BOLUMLER['kisa_egitim']['ad']}", 1)
    doc.add_paragraph("Dönemin öteki gelişmeleri, konulara göre.")
    kisa = [(x["alt"], sec(b)) for b, x in BOLUMLER.items() if x["alt"] and sec(b)]
    for baslik, L in kisa:
        doc.add_heading(baslik, 2)
        for m in L:
            _haber(doc, m, ["[ÜLKE]"], "Metin yazılacak")
            _kisa_kaynak(doc, m)
    bos(kisa)

    ham = io.BytesIO()
    doc.save(ham)
    return ham.getvalue()
