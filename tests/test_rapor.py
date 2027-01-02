import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

from bulten import rapor as yr

DONEM = "2026-12"


class YzRaporTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.k = Path(tmp.name) / "rapor"

    def ekle(self, n, bolum="haberler", **kw):
        v = dict(baslik=f"Haber {n}", link=f"https://a/{n}", kaynak="Reuters", tarih="2026-12-05", bolum=bolum)
        return yr.ekle(DONEM, **{**v, **kw}, klasor=self.k)

    def maddeler(self):
        return yr.yukle(DONEM, self.k)["maddeler"]

    def test_ayni_anda_eklenen_secimler_kaybolmaz(self):
        with ThreadPoolExecutor(12) as h:
            self.assertEqual(sum(h.map(self.ekle, range(24))), 24)
        self.assertEqual(len(self.maddeler()), 24)

    def test_eksik_alanli_dosya_bozuk_sayilir(self):
        self.ekle(1)
        yol = self.k / f"{DONEM}.json"
        yol.write_text(yol.read_text(encoding="utf-8").replace('"durum"', '"x"'), encoding="utf-8")
        with self.assertRaises(yr.SecimDosyasiBozuk):
            self.maddeler()

    def test_aralik(self):
        self.assertEqual(yr.aralik("2026-11"), (date(2026, 11, 15), date(2026, 12, 14)))
        self.assertEqual(yr.aralik("2026-12"), (date(2026, 12, 15), date(2027, 1, 14)))
        for d in ("2026", "2026-12-1", "2026-13"):
            with self.assertRaises(ValueError):
                yr.aralik(d)

    def test_donemler_araliktan_baslar(self):
        self.assertEqual(yr.donemler(date(2026, 12, 22)), ["2026-12", "2026-11"])
        self.assertEqual(yr.donemler(date(2026, 12, 14)), ["2026-11"])
        self.assertEqual(yr.donemler(date(2027, 1, 14)), ["2026-12", "2026-11"])

    def test_model_duyurusu_sirket_haberi_sayilmaz(self):
        for b in ("Anthropic launches Fable 5.2 and Mythos 5.2 ahead of IPO", "OpenAI releases GPT-6.2 to all users"):
            self.assertTrue(yr.model_haberi(b, "isgucu"))

    def test_donem_adi(self):
        self.assertEqual(yr.donem_adi("2026-11"), "15 Kasım-15 Aralık")
        self.assertEqual(yr.donem_adi("2026-12"), "15 Aralık-15 Ocak")

    def test_ekle_ve_yukle(self):
        self.assertTrue(self.ekle(1, notu="önemli"))
        m = self.maddeler()[0]
        self.assertEqual((m["baslik"], m["link"], m["kaynak"], m["tarih"], m["bolum"], m["not"], m["durum"]),
                         ("Haber 1", "https://a/1", "Reuters", "2026-12-05", "haberler", "önemli", "aday"))

    def test_ayni_link_iki_kez(self):
        self.assertTrue(self.ekle(1))
        self.assertFalse(self.ekle(1, bolum="kisa_kultur"))
        self.assertEqual(len(self.maddeler()), 1)

    def test_gecersiz_girdi(self):
        for kw in ({"link": "javascript:alert(1)"}, {"link": "https://"}, {"baslik": "  "}, {"bolum": "yok"}):
            with self.assertRaises(ValueError):
                self.ekle(1, **kw)
        with self.assertRaises(ValueError):
            yr.yukle("../x", self.k)
        self.assertEqual(list(self.k.glob("*.json")), [])  # seçim yazılmadı

    def test_bozuk_dosya_korunur(self):
        self.k.mkdir()
        for icerik in ("{bozuk", "[]", '{"donem": "2026-12"}'):
            (self.k / f"{DONEM}.json").write_text(icerik, encoding="utf-8")
            with self.assertRaises(yr.SecimDosyasiBozuk):
                self.ekle(1)
            self.assertEqual((self.k / f"{DONEM}.json").read_text(encoding="utf-8"), icerik)

    def test_tasi_bolum_icinde(self):
        self.ekle(1); self.ekle(2, bolum="kisa_calisma"); self.ekle(3)
        ids = {m["baslik"]: m["id"] for m in self.maddeler()}
        yr.tasi(DONEM, ids["Haber 3"], -1, self.k)
        sira = lambda b: [m["baslik"] for m in self.maddeler() if m["bolum"] == b]
        self.assertEqual(sira("haberler"), ["Haber 3", "Haber 1"])
        self.assertEqual(sira("kisa_calisma"), ["Haber 2"])
        yr.tasi(DONEM, ids["Haber 3"], -1, self.k)
        self.assertEqual(sira("haberler"), ["Haber 3", "Haber 1"])

    def test_kaldirilan_bolumun_haberi_kaybolmaz(self):
        self.ekle(1, bolum="kisa_calisma")
        yol = next(Path(self.k).glob("*.json"))
        yol.write_text(yol.read_text(encoding="utf-8").replace("kisa_calisma", "kisa_toplum"), encoding="utf-8")
        self.assertEqual([m["bolum"] for m in yr.yukle(yol.stem, self.k)["maddeler"]], ["kisa_kultur"])
        self.ekle(2, bolum="kisa_duzenleme")  # eski sayfada bekleyen seçim
        yr.guncelle(DONEM, self.maddeler()[0]["id"], bolum="kisa_sirketler", klasor=self.k)
        self.assertTrue(all(m["bolum"] in yr.BOLUMLER for m in self.maddeler()))
        self.assertEqual(yr.yeni_bolum("basliklar", "x"), "haberler")

    def test_guncelle_ve_cikar(self):
        self.ekle(1); self.ekle(2)
        a, b = self.maddeler()
        yr.guncelle(DONEM, a["id"], bolum="kisa_egitim", notu="n", klasor=self.k)
        yr.cikar(DONEM, b["id"], self.k)
        self.assertEqual([(m["bolum"], m["not"]) for m in self.maddeler()], [("kisa_egitim", "n")])

    def test_dogrula(self):
        self.ekle(1)
        yr.dogrula(DONEM, self.maddeler()[0]["id"], "https://asil/1", klasor=self.k)
        m = self.maddeler()[0]
        self.assertEqual((m["durum"], m["asil_kaynak"]), ("doğrulandı", "https://asil/1"))
        with self.assertRaises(KeyError):
            yr.dogrula(DONEM, "yok", "https://asil/1", klasor=self.k)

    def test_bolum_oner(self):
        for baslik, beklenen in [
            ("Brazil's education ministry limits AI by age", "kisa_egitim"),
            ("Okullarda yapay zekâ yasası kabul edildi", "kisa_egitim"),
            ("Yapay zekâ modellerinin eğitiminde telif davası", "kisa_kultur"),
            ("Meta, yapay zekâ eğitimi için 20 milyon kitap taradı", "kisa_kultur"),
            ("Gençlere yapay zekâ eğitimi", "kisa_egitim"),
            ("University researchers discover new protein with AI", "kisa_bilim"),
            ("11 EU countries urge copyright rules", "kisa_kultur"),
            ("Anthropic halka arzda 81 milyar dolar topladı", "kisa_calisma"),
            ("OpenAI yeni modelini tanıttı", "kisa_calisma"),
            ("Scientists use AI to design proteins", "kisa_bilim"),
            ("Kaliforniya, 16 yaş altına yapay zekâlı oyuncakları yasaklıyor", "kisa_egitim"),
            ("Hemşireler yapay zekâya karşı greve gitti", "kisa_calisma"),
            ("BİK'ten gazete ve haber sitelerine yapay zekâ kuralı", "kisa_kultur"),
            ("Çin yapay zekâ yasa taslağını görüşüyor", "kisa_hukuk"),
            ("Google'ın iki modelinin kopyaları çalındı", "kisa_hukuk"),
            ("Yapay zekâ karbon salımını artırabilir", "kisa_bilim"),
            ("Bambaşka bir şey", "kisa_kultur"),
        ]:
            self.assertEqual(yr.bolum_oner(baslik), beklenen, baslik)


class Atif(unittest.TestCase):
    def test_dogrulanan_haber_acilan_yayina_atif_verir(self):
        with tempfile.TemporaryDirectory() as k:
            yr.ekle("2026-11", "x", "https://a/1", "Milliyet ve 3 kaynak daha", "2026-11-30", "haberler", klasor=Path(k), asil_baslik="X")
            id_ = yr.yukle("2026-11", Path(k))["maddeler"][0]["id"]
            yr.dogrula("2026-11", id_, "https://b/1", "Engadget", "2026-11-24", klasor=Path(k))
            m = yr.yukle("2026-11", Path(k))["maddeler"][0]
        self.assertEqual((m["kaynak"], m["tarih"], m["asil_kaynak"], m["asil_baslik"], m["durum"]),
                         ("Engadget", "2026-11-24", "https://b/1", "", "doğrulandı"))


if __name__ == "__main__":
    unittest.main()
