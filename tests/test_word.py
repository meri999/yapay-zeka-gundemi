import io
import unittest

from docx import Document

from bulten import rapor as yr
from bulten import word


def madde(n, bolum, **kw):
    return {"id": str(n), "baslik": f"Haber {n}", "link": f"https://a/{n}?x=1&y=2", "kaynak": "Reuters",
            "tarih": "2026-11-05", "bolum": bolum, "not": "", "durum": "aday", "asil_kaynak": "", **kw}


def metin(ham):
    d = Document(io.BytesIO(ham))
    adresler = {r.target_ref for r in d.part.rels.values() if r.is_external}
    return "\n".join("".join(t.text or "" for t in p.iter() if t.tag.endswith("}t"))
                     for p in d.element.body.iter() if p.tag.endswith("}p")), adresler


class Word(unittest.TestCase):
    def test_bolumler_sirayla_ve_secimler(self):
        L = [madde(i, b) for i, b in enumerate(yr.BOLUMLER)]
        t, adres = metin(word.docx_uret("2026-11-1", L))
        self.assertIn("1-15 Kasım 2026", t)
        yerler = [t.index(x) for x in ("01  Bu dönem", "02  Önemli başlıklar", "03  Dünya", "04  Dönemin h", "05  Kısa")]
        self.assertEqual(yerler, sorted(yerler))
        self.assertNotIn("Dönemin modelleri", t)
        for m in L:
            self.assertEqual(t.count(m["baslik"]), 1)
            self.assertIn(m["link"], adres)
        self.assertIn("DOĞRULANACAK", t)

    def test_ornek_raporun_yapisi(self):
        t, _ = metin(word.docx_uret("2026-11-1", [madde(1, "basliklar"), madde(2, "haberler"), madde(3, "kisa_toplum")]))
        for x in ("Önemli başlıklar, göstergeler ve haberler", "03  Dünyadan göstergeler",
                  "Dönemin toplum açısından önemli gelişmeleri.", "Dönemin öteki gelişmeleri, konulara göre.",
                  "[ETİKET]", "[Rakam]", "[KONU]", "[Ülke]", "[ÜLKE]", "Neden önemli?", "Kaynak: Reuters"):
            self.assertIn(x, t)
        self.assertEqual(t.count("[Gösterge]"), 5)

    def test_sayfada_yazilanlar_wordde(self):
        t, _ = metin(word.docx_uret("2026-11-1", [madde(1, "haberler", neden="Çünkü önemli")], "", [{"deger": "%12", "ad": "Kullanım"}, {}, {}, {}, {}]))
        for x in ("Çünkü önemli", "%12", "Kullanım"):
            self.assertIn(x, t)
        self.assertEqual((t.count("[Değer]"), t.count("[Gösterge]"), t.count("[Yazılacak]")), (4, 4, 0))

    def test_dogrulanan_asil_kaynagi_verir(self):
        t, adres = metin(word.docx_uret("2026-11-1", [
            madde(1, "haberler", durum="doğrulandı", asil_kaynak="https://asil/1", **{"not": "Kısa tut"})]))
        self.assertNotIn("DOĞRULANACAK", t)
        self.assertEqual(adres, {"https://asil/1"})
        self.assertIn("Kısa tut", t)

    def test_bos_taslak_ve_bozuk_karakter(self):
        metin(word.docx_uret("2026-11-1", []))
        t, _ = metin(word.docx_uret("2026-11-1", [madde(1, "kisa_sirketler", baslik="A\x00\x0b <b> & B", tarih="")]))
        self.assertIn("A <b> & B", t)


if __name__ == "__main__":
    unittest.main()
