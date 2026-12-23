import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

from bulten import baglanti as yb

SAYFA = """<html><head><title>Yedek - Site</title>
<meta property="og:title" content="Brezilya &amp; okulda yapay zek&acirc;">
<meta content="Agência Brasil" property="og:site_name">
<meta property="article:published_time" content="2026-11-10T22:30:00Z"></head></html>"""


class Coz(unittest.TestCase):
    def test_meta(self):
        self.assertEqual(yb.coz(SAYFA, "https://x.org/a"),
                         {"baslik": "Brezilya & okulda yapay zekâ", "kaynak": "Agência Brasil", "tarih": "2026-11-11"})

    def test_json_ld_ve_yedekler(self):
        h = ('<title>Baslik</title><script type="application/ld+json">{"@graph":[{"@type":"NewsArticle",'
             '"datePublished":"2026-11-04"}]}</script>')
        self.assertEqual(yb.coz(h, "https://www.ilo.org/a"), {"baslik": "Baslik", "kaynak": "ilo.org", "tarih": "2026-11-04"})

    def test_adresteki_tarih_once_gelir(self):
        self.assertEqual(yb.coz(SAYFA, "https://x.org/2026/11/16/haber/")["tarih"], "2026-11-16")
        self.assertEqual(yb.coz("", "https://x.org/2026/13/45/haber/")["tarih"], "")

    def test_bos_sayfa(self):
        self.assertEqual(yb.coz("", "https://x.org/a"), {"baslik": "", "kaynak": "x.org", "tarih": ""})


class Kayit(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.yol = Path(tmp.name) / "b.db"
        p = mock.patch.object(yb, "ILK_DONEM", "2026-11-1")  # örnek sayfa Kasım tarihli
        p.start()
        self.addCleanup(p.stop)

    def ekle(self, metin, donem="2026-11-1", getir=None, ekleyen="Asistan"):
        with mock.patch.object(yb, "getir", getir or (lambda u: SAYFA)):
            return yb.ekle(metin, ekleyen, donem, self.yol)

    def test_baglanti_yapistirmak_yeter(self):
        s = self.ekle("https://x.org/a")
        self.assertEqual((s["eklendi"], s["vardi"], s["eksik"], s["gecersiz"]), (1, 0, 0, []))
        h = yb.yukle(date(2026, 11, 1), date(2026, 11, 15), "2026-11-1", self.yol)[0]
        self.assertEqual((h["baslik"], h["kaynak"], h["tarih"], h["ekleyen"]),
                         ("Brezilya & okulda yapay zekâ", "Agência Brasil", "2026-11-11", "Asistan"))

    def test_ilk_donemden_eski_haber_acik_doneme_tarihsiz_yazilir(self):
        with mock.patch.object(yb, "ILK_DONEM", "2026-12-1"):
            s = self.ekle("https://x.org/a", donem="2026-12-2")
        self.assertEqual((s["eklendi"], s["eksik"], s["baska_donem"]), (1, 1, []))
        self.assertEqual(len(yb.yukle(date(2026, 12, 16), date(2026, 12, 31), "2026-12-2", self.yol)), 1)

    def test_metin_icindeki_birden_cok_baglanti(self):
        s = self.ekle("bakınız: https://x.org/a, https://x.org/b\nhttps://x.org/c.")
        self.assertEqual(s["eklendi"], 3)
        L = yb.yukle(date(2026, 11, 1), date(2026, 11, 15), "2026-11-1", self.yol)
        self.assertEqual({h["link"] for h in L}, {"https://x.org/a", "https://x.org/b", "https://x.org/c"})

    def test_sinir_disi_tarih_oteki_baglantiyi_dusurmez(self):
        for i, t in enumerate(("0001-01-01T00:00:00+03:00", "9999-12-31T23:59:59-05:00")):
            s = self.ekle(f"https://x.org/k{i} https://x.org/iyi{i}",
                          getir=lambda u: SAYFA.replace("2026-11-10T22:30:00Z", t) if "/k" in u else SAYFA)
            self.assertEqual((s["eklendi"], s["eksik"]), (2, 1))

    def test_https_yazilmamis_baglanti_da_eklenir(self):
        self.assertEqual(yb.baglantilar("www.a.org/haber1 b.org/x HTTPS://c.org/2 ali@d.org/z ve/veya 12.11 saat."),
                         ["https://www.a.org/haber1", "https://b.org/x", "https://c.org/2"])

    def test_yirmiden_fazla_baglanti_ikinci_seferde_tamamlanir(self):
        metin = " ".join(f"https://x.org/{i}" for i in range(23))
        self.assertEqual([(s["eklendi"], s["vardi"], s["fazla"]) for s in (self.ekle(metin), self.ekle(metin))],
                         [(20, 0, 3), (3, 20, 0)])

    def test_kategori_saklanir_eski_dosyaya_sutun_eklenir(self):
        import sqlite3
        con = sqlite3.connect(self.yol)
        con.execute("CREATE TABLE baglanti(link TEXT PRIMARY KEY, baslik TEXT, kaynak TEXT, tarih TEXT, donem TEXT, ekleyen TEXT, eklendi TEXT)")
        con.execute("INSERT INTO baglanti VALUES('https://e.org','Eski','e','2026-11-02','2026-11-1','','2026-11-02')")
        con.commit(); con.close()
        oku = lambda: {h["link"]: h.get("bolum") or "" for h in yb.yukle(date(2026, 11, 1), date(2026, 11, 15), "2026-11-1", self.yol)}
        self.assertEqual(oku(), {"https://e.org": ""})
        with mock.patch.object(yb, "getir", lambda u: SAYFA):
            yb.ekle("https://x.org/a", "", "2026-11-1", self.yol, bolum="kisa_sirketler")
            with self.assertRaises(ValueError):
                yb.ekle("https://x.org/b", "", "2026-11-1", self.yol, bolum="yok")
        self.assertEqual(oku(), {"https://e.org": "", "https://x.org/a": "kisa_sirketler"})

    def test_ayni_haber_izleme_ekleriyle_bir_kez(self):
        self.ekle("https://x.org/a?id=5&utm_source=wa#ust")
        s = self.ekle("https://x.org/a?id=5&fbclid=zz")
        self.assertEqual((s["eklendi"], s["vardi"]), (0, 1))

    def test_haber_kendi_tarihinin_donemine_duser(self):
        s = self.ekle("https://x.org/a", donem="2026-12-2")
        self.assertEqual(s["baska_donem"], ["1-15 Kasım 2026"])
        self.assertEqual(yb.yukle(date(2026, 12, 16), date(2026, 12, 31), "2026-12-2", self.yol), [])

    def test_akla_yatkin_olmayan_tarih_haberi_kaybetmez(self):
        for i, t in enumerate(("2020-11-10", "2031-01-01")):
            s = self.ekle(f"https://x.org/{i}", getir=lambda u: SAYFA.replace("2026-11-10", t))
            self.assertEqual((s["eksik"], s["baska_donem"]), (1, []))
        self.assertEqual(len(yb.yukle(date(2026, 11, 1), date(2026, 11, 15), "2026-11-1", self.yol)), 2)

    def test_acilmayan_sayfa_kaybolmaz(self):
        def hata(u):
            raise yb.Acilmadi("403")
        s = self.ekle("https://x.org/a", getir=hata)
        self.assertEqual((s["eklendi"], s["eksik"]), (1, 1))
        h = yb.yukle(date(2026, 11, 1), date(2026, 11, 15), "2026-11-1", self.yol)[0]
        self.assertEqual((h["baslik"], h["tarih"]), ("", ""))
        yb.tamamla(h["link"], baslik="Elle", tarih="2026-11-03", yol=self.yol)
        h = yb.yukle(date(2026, 11, 1), date(2026, 11, 15), "2026-11-1", self.yol)[0]
        self.assertEqual((h["baslik"], h["tarih"]), ("Elle", "2026-11-03"))

    def test_acilmayan_sayfada_adresteki_tarih(self):
        self.ekle("https://x.org/2026/11/12/a", getir=mock.Mock(side_effect=yb.Acilmadi("403")))
        h = yb.yukle(date(2026, 11, 1), date(2026, 11, 15), "2026-11-1", self.yol)[0]
        self.assertEqual(h["tarih"], "2026-11-12")

    def test_baglanti_yoksa(self):
        s = self.ekle("merhaba javascript:alert(1)")
        self.assertEqual(s["eklendi"], 0)
        self.assertFalse(self.yol.exists())

    def test_yerel_adres_acilmaz(self):
        for u in ("http://127.0.0.1/a", "http://localhost:8501/", "http://192.168.1.1/", "http://169.254.169.254/x"):
            with self.assertRaises(yb.Acilmadi):
                yb.getir(u)

    def test_sil(self):
        self.ekle("https://x.org/a")
        yb.sil("https://x.org/a", self.yol)
        self.assertEqual(yb.yukle(date(2026, 11, 1), date(2026, 11, 15), "2026-11-1", self.yol), [])


if __name__ == "__main__":
    unittest.main()
