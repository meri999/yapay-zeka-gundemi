"""Yapay Zekâ Raporu taslağının Word dosyası. Tasarım, Kasım 2026 bülteninin (v3) düzenidir.

Seçilen haberler yerlerine yazılır; yazılacak metinler köşeli ayraçla gösterilir, düzeltme Word'de sürer."""
import io
import re

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

from . import config
from .rapor import AYLAR, BOLUMLER, GOSTERGELER, donem_adi

BORDO, KIRMIZI, METIN, GRI, ZEMIN, ACIK = (getattr(config, a).lstrip("#") for a in
                                           ("BORDO", "KIRMIZI", "METIN", "GRI", "ZEMIN", "ACIK_GRI"))
BASLIK_F, GOVDE_F = "Arial", "Times New Roman"
SOL = WD_ALIGN_PARAGRAPH.LEFT


def _temiz(s: str) -> str:
    return " ".join(re.sub(r"[\x00-\x1f\ufffe\uffff\ud800-\udfff]", " ", s or "").split())


def _oge(ad: str, **ozellik):
    e = OxmlElement(f"w:{ad}")
    for k, v in ozellik.items():
        e.set(qn(f"w:{k}"), str(v))
    return e


def _yaz(p, metin, font=GOVDE_F, punto=12.0, kalin=False, egik=False, renk=METIN):
    r = p.add_run(metin)
    r.font.name, r.font.size, r.bold, r.italic = font, Pt(punto), kalin, egik
    r._element.rPr.rFonts.set(qn("w:eastAsia"), font)
    r.font.color.rgb = RGBColor.from_string(renk)
    return r


def _bos(p, metin, punto=12.0):
    """Word'de yazılacak yer."""
    _yaz(p, f"[{metin}]", GOVDE_F, punto, egik=True, renk=GRI)


def _p(kap, once=0, sonra=0, satir=1.2, bagli=False):
    p = kap.add_paragraph()
    f = p.paragraph_format
    f.space_before, f.space_after, f.line_spacing, f.keep_with_next, p.alignment = Pt(once), Pt(sonra), satir, bagli, SOL
    return p


def _golge(ozellikler, renk):
    ozellikler.append(_oge("shd", val="clear", color="auto", fill=renk))


def _cizgi(p, yon, renk, kalinlik, bosluk):
    b = OxmlElement("w:pBdr")
    b.append(_oge(yon, val="single", sz=kalinlik, space=bosluk, color=renk))
    p._element.get_or_add_pPr().append(b)


def _kutu(p, renk=BORDO):
    """Pembe zeminli, sol çizgili paragraf."""
    _cizgi(p, "left", renk, 24, 8)
    _golge(p._element.get_or_add_pPr(), ZEMIN)
    p.paragraph_format.left_indent, p.paragraph_format.right_indent = Cm(0.25), Cm(0.1)


def _tablo(doc, satir, sutun, dikey=True, renk="FFFFFF", kalinlik=48):
    t = doc.add_table(rows=satir, cols=sutun)
    b = OxmlElement("w:tblBorders")
    for k in ("top", "left", "bottom", "right", "insideH", "insideV"):
        b.append(_oge(k, val="nil") if not dikey and k in ("left", "right", "insideV")
                 else _oge(k, val="single", sz=kalinlik, color=renk))
    t._element.tblPr.append(b)
    for r in t.rows:
        r._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
    return t


def _hucre(h, dikey, yatay, zemin=None):
    o = h._element.get_or_add_tcPr()
    if zemin:
        _golge(o, zemin)
    m = OxmlElement("w:tcMar")
    for k, v in (("top", dikey), ("start", yatay), ("bottom", dikey), ("end", yatay)):
        m.append(_oge(k, w=v, type="dxa"))
    o.append(m)
    return h.paragraphs[0]


def _baglanti(p, url, metin, punto=9.0):
    rid = p.part.relate_to(url, "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
                           is_external=True)
    h = OxmlElement("w:hyperlink")
    h.set(qn("r:id"), rid)
    r = _yaz(p, metin, BASLIK_F, punto, renk=BORDO)
    r.underline = True
    h.append(r._element)
    p._element.append(h)


def _tarih(s: str) -> str:
    m = re.fullmatch(r"(\d{4})-(\d\d)-(\d\d)", s or "")
    return f"{int(m[3])} {AYLAR[int(m[2]) - 1]} {m[1]}" if m else "[tarih]"


def _etiket(p, metin, renk=BORDO):
    """Pembe zeminli küçük etiket (konu, ülke, durum)."""
    r = _yaz(p, f" {metin} ", BASLIK_F, 8.5, True, renk=renk)
    _golge(r._element.get_or_add_rPr(), ZEMIN)
    _yaz(p, "  ", BASLIK_F, 8.5)


def _durum(p, m):
    if m["durum"] != "doğrulandı":
        _etiket(p, "DOĞRULANACAK", KIRMIZI)


def _kaynak(p, m, punto=9.0):
    _yaz(p, f"{_tarih(m['tarih'])}  ·  {_temiz(m['kaynak'])}  ·  ", BASLIK_F, punto, renk=GRI)
    _baglanti(p, m["asil_kaynak"] or m["link"], "Kaynak", punto)


def _not(kap, m):
    if m["not"]:
        _yaz(_p(kap, once=3), f"Not: {_temiz(m['not'])}", GOVDE_F, 10.5, egik=True, renk=GRI)


def _sayfa_no(p):
    for tur in ("begin", None, "end"):
        r = _yaz(p, "", BASLIK_F, 8.5, renk=GRI)
        if tur:
            r._element.append(_oge("fldChar", fldCharType=tur))
        else:
            e = OxmlElement("w:instrText")
            e.text = "PAGE"
            r._element.append(e)


def _metin(p, metin: str, yer: str, boy: float):
    """Yazılmış metin; yoksa köşeli ayraçlı yer tutucu."""
    if metin:
        _yaz(p, _temiz(metin), GOVDE_F, boy)
    else:
        _bos(p, yer, boy)


def docx_uret(donem: str, maddeler: list[dict], ozet: str = "") -> bytes:
    ad = donem_adi(donem)
    doc = Document()
    s = doc.sections[0]
    s.page_width, s.page_height = Cm(21), Cm(29.7)
    s.left_margin = s.right_margin = Cm(2)
    s.top_margin = s.bottom_margin = Cm(1.6)
    en = s.page_width - s.left_margin - s.right_margin
    n = doc.styles["Normal"]
    n.font.name, n.font.size, n.paragraph_format.space_after = GOVDE_F, Pt(12), Pt(0)
    alt = s.footer.paragraphs[0]
    alt.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    _yaz(alt, f"Enstitü Sosyal · Dünyadan: Yapay Zekâ Gündemi · {ad} · ", BASLIK_F, 9, renk=GRI)
    _sayfa_no(alt)

    def sec(b):
        return [m for m in maddeler if m["bolum"] == b]

    def bolum(no, baslik, alt_baslik=""):
        p = _p(doc, once=22, sonra=2 if alt_baslik else 8, bagli=True)
        _yaz(p, f"{no}  ", BASLIK_F, 15, True, renk=KIRMIZI)
        _yaz(p, baslik, BASLIK_F, 15, True, renk=BORDO)
        _cizgi(p, "bottom", BORDO, 8, 4)
        if alt_baslik:
            _yaz(_p(doc, 4, 8, bagli=True), alt_baslik, GOVDE_F, 11, egik=True, renk=GRI)

    kapak = _tablo(doc, 1, 1, renk=BORDO, kalinlik=4).cell(0, 0)
    _yaz(_hucre(kapak, 300, 340, BORDO), "ENSTİTÜ SOSYAL · 15 GÜNLÜK BÜLTEN", BASLIK_F, 9, True, renk=ZEMIN)
    _yaz(_p(kapak, 8, 2), "Dünyadan: Yapay Zekâ Gündemi", BASLIK_F, 26, True, renk="FFFFFF")
    _yaz(_p(kapak), f"{ad}  ·  Dönemin başlıkları, göstergeleri ve haberleri", BASLIK_F, 11.5, renk=ZEMIN)

    bolum("01", "Bu dönem ne oldu?")
    for par in [x for x in ozet.split("\n") if x.strip()] or [""]:
        p = _p(doc, satir=1.35)
        _kutu(p)
        _metin(p, par, "Dönemin özeti yazılacak", 12.5)

    bolum("02", BOLUMLER["basliklar"]["ad"])
    L = sec("basliklar")
    if L:
        t = _tablo(doc, (len(L) + 1) // 2, 2)
        for i, m in enumerate(L):
            h = t.cell(i // 2, i % 2)
            h.width = int(en / 2)
            p = _hucre(h, 160, 200, ZEMIN)
            _yaz(p, "[ETİKET]  ", BASLIK_F, 8.5, True, renk=KIRMIZI)
            _durum(p, m)
            _yaz(_p(h, 2, satir=1.0), "[Rakam]", BASLIK_F, 22, True, renk=BORDO)
            _yaz(_p(h, 0, 4, 1.0), "[rakamın açıklaması]", BASLIK_F, 8.5, renk=GRI)
            _yaz(_p(h, 0, 3, 1.1), _temiz(m["baslik"]), BASLIK_F, 12.5, True)
            _metin(_p(h), m.get("metin"), "Metin yazılacak", 11)
            _not(h, m)
            _kaynak(_p(h, 5, satir=1.0), m, 8.5)
    else:
        _bos(_p(doc), "Haber seçilmedi")

    bolum("03", GOSTERGELER)
    t = _tablo(doc, 1, 5, kalinlik=36)
    for h in t.rows[0].cells:
        h.width = int(en / 5)
        _yaz(_hucre(h, 120, 110, ZEMIN), "[Değer]", BASLIK_F, 14, True, renk=BORDO)
        _bos(_p(h, 3, 4, 1.05), "Gösterge", 10)
        _yaz(_p(h, satir=1.0), "[dönem · önceki değer]", BASLIK_F, 8.5, renk=GRI)
        _yaz(_p(h, satir=1.0), "[kaynak]", BASLIK_F, 8.5, True, renk=GRI)

    bolum("04", BOLUMLER["haberler"]["ad"], "Dönemin toplum açısından en önemli dört gelişmesi.")
    L = sec("haberler")
    for i, m in enumerate(L):
        p = _p(doc, 14 if i else 4, 3, bagli=True)
        _etiket(p, "[KONU]")
        _yaz(p, f"[Ülke]  ·  {_tarih(m['tarih'])}  ", BASLIK_F, 9, renk=GRI)
        _durum(p, m)
        _yaz(_p(doc, 0, 6, 1.1, True), _temiz(m["baslik"]), BASLIK_F, 15, True, renk=BORDO)
        _metin(_p(doc, 0, 8, 1.35, True), m.get("metin"), "Haber metni yazılacak", 12)
        p = _p(doc, satir=1.3, bagli=True)
        _kutu(p, KIRMIZI)
        _yaz(p, "Neden önemli?  ", BASLIK_F, 10.5, True, renk=BORDO)
        _bos(p, "Yazılacak")
        _not(doc, m)
        p = _p(doc, 5, satir=1.05)
        asil = f'"{_temiz(m["asil_baslik"])}", ' if m.get("asil_baslik") else ""
        _yaz(p, f"Kaynak: {_temiz(m['kaynak'])}, {asil}{_tarih(m['tarih'])}. ", BASLIK_F, 9, renk=GRI)
        _baglanti(p, m["asil_kaynak"] or m["link"], "Bağlantı")
    if not L:
        _bos(_p(doc), "Haber seçilmedi")

    bolum("05", BOLUMLER["kisa_toplum"]["ad"], "Dönemin öteki gelişmeleri, konulara göre.")
    kisa = [(x["alt"], sec(b)) for b, x in BOLUMLER.items() if x["alt"] and sec(b)]
    for i, (baslik, L) in enumerate(kisa):
        if i:
            _yaz(_p(doc, satir=1.0), " ", GOVDE_F, 6)
        t = _tablo(doc, 1 + len(L), 1, dikey=False, renk=ACIK, kalinlik=6)
        p = _hucre(t.cell(0, 0), 90, 180, BORDO)
        p.paragraph_format.keep_with_next = True
        _yaz(p, baslik, BASLIK_F, 12, True, renk="FFFFFF")
        for j, m in enumerate(L, 1):
            h = t.cell(j, 0)
            p = _hucre(h, 80, 180)
            _etiket(p, "[ÜLKE]")
            _durum(p, m)
            _yaz(p, _temiz(m["baslik"]), BASLIK_F, 11.5, True)
            _metin(_p(h, 3), m.get("metin"), "Metin yazılacak", 11.5)
            _not(h, m)
            _kaynak(_p(h, 4, satir=1.0), m)
    if not kisa:
        _bos(_p(doc), "Haber seçilmedi")

    bolum("06", BOLUMLER["modeller"]["ad"], "Bu dönemde duyurulan başlıca yapay zekâ modelleri.")
    L = sec("modeller")
    if L:
        t = _tablo(doc, 1 + len(L), 3, dikey=False, renk=ACIK, kalinlik=6)
        enler = [int(en * o) for o in (0.17, 0.41, 0.42)]
        for j, b in enumerate(("Tarih", "Model (şirket)", "Öne çıkan")):
            t.cell(0, j).width = enler[j]
            _yaz(_hucre(t.cell(0, j), 70, 110, BORDO), b, BASLIK_F, 10, True, renk="FFFFFF")
        for i, m in enumerate(L, 1):
            h = [t.cell(i, j) for j in range(3)]
            pp = [_hucre(x, 70, 110, None if i % 2 else ZEMIN) for x in h]
            for x, e in zip(h, enler):
                x.width = e
            _yaz(pp[0], _tarih(m["tarih"]), BASLIK_F, 10)
            _durum(pp[1], m)
            _yaz(pp[1], _temiz(m["baslik"]), BASLIK_F, 10, True)
            _metin(pp[2], m.get("metin"), "Yazılacak", 11)
            _not(h[2], m)
            _yaz(pp[2], " ", GOVDE_F, 11)
            _baglanti(pp[2], m["asil_kaynak"] or m["link"], "Kaynak")
    else:
        _bos(_p(doc), "Model seçilmedi")

    ham = io.BytesIO()
    doc.save(ham)
    return ham.getvalue()
