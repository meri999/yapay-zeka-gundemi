import json
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

import pandas as pd

from bulten import baglanti, depo, dunya, islem, rapor, sayfa, secim

D = rapor.donemler(date.today())[0]
GUN = rapor.aralik(D)[0].isoformat()
LINK, ESKI = "https://reuters.com/a", "https://x.org/b"
H = {"baslik": "Okullarda yeni kural", "link": LINK, "linkler": [ESKI, LINK], "kaynak": "Reuters", "tarih": pd.Timestamp(GUN, tz="UTC"),
     "bolum": "haberler", "cevrildi": True, "asil_baslik": "New rule", "aciklama": "Kısa."}


def govde(*islemler, paket="abc123"):
    return "Açıklama\n\n```json\n" + json.dumps({"paket": paket, "islemler": [{"d": D, **i} for i in islemler]}) + "\n```"


class Islem(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.k = Path(t.name)
        for nesne, ad, deger in ((rapor, "KLASOR", self.k / "rapor"), (baglanti, "DB", self.k / "b.db"), (dunya, "DB", self.k / "d.db"),
                                 (islem, "ISLENEN", self.k / "i.json"), (sayfa, "ISLENEN", self.k / "i.json"),
                                 (secim, "SILINEN", self.k / "s.json"), (depo, "ONBELLEK", self.k), (depo, "VERI", self.k), (baglanti, "getir", mock.Mock(side_effect=baglanti.Acilmadi("x")))):
            p = mock.patch.object(nesne, ad, deger)
            p.start()
            self.addCleanup(p.stop)

    def isle(self, *i, **kw):
        return islem.isle(govde(*i, **kw), lambda d: [H])

    def test_ekle_eski_baglantinin_kimligiyle_de_bulur(self):
        self.assertEqual(self.isle({"i": "ekle", "h": rapor.kimlik(ESKI), "b": "haberler"}), "1 değişiklik işlendi.")
        m, = rapor.yukle(D)["maddeler"]
        self.assertEqual((m["link"], m["kaynak"], m["metin"], m["tarih"], m["asil_baslik"]), (LINK, "Reuters", "Kısa.", GUN, "New rule"))

    def test_15_gunluk_donemden_kalan_degisiklik(self):
        self.assertEqual([islem._eski_donem(d) for d in ("2026-12-1", "2026-12-2", "2027-01-1", "2026-12", "x")],
                         ["2026-11", "2026-12", "2026-12", "2026-12", "x"])

    def test_baska_donemdeki_haber_kendi_donemine_eklenir(self):
        eski = rapor.donemler(date.today())[-1]
        s = islem.isle(govde({"i": "ekle", "h": rapor.kimlik(LINK), "b": "haberler"}), lambda d: [H] if d == eski else [])
        self.assertEqual((s, len(rapor.yukle(eski)["maddeler"])), ("1 değişiklik işlendi.", 1))

    def test_haber_sil_ve_geri_al(self):
        k, H2 = rapor.kimlik(ESKI), {**H, "link": "https://z.org/1", "linkler": ["https://z.org/1"]}
        gorunen = lambda: [[h["id"] for h in sayfa.donem_verisi(D, [H, H2])[a]] for a in ("haberler", "silinenler")]
        self.assertEqual(self.isle({"i": "haber_sil", "h": k}), "1 değişiklik işlendi.")
        self.assertEqual(gorunen(), [[rapor.kimlik("https://z.org/1")], [k]])
        self.assertIn("0 değişiklik", self.isle({"i": "haber_sil", "h": "../x"}, paket="p00002"))
        self.isle({"i": "haber_geri", "h": k}, paket="p00003")
        self.assertEqual(gorunen(), [[rapor.kimlik(LINK), rapor.kimlik("https://z.org/1")], []])

    def test_ayni_paket_iki_kez_islenmez(self):
        i = {"i": "ekle", "h": rapor.kimlik(LINK), "b": "haberler"}
        self.isle(i)
        self.assertIn("daha önce", self.isle({"i": "cikar", "h": rapor.kimlik(LINK)}))
        self.assertEqual(len(rapor.yukle(D)["maddeler"]), 1)

    def test_not_bolum_cikar(self):
        k = rapor.kimlik(LINK)
        self.isle({"i": "ekle", "h": k, "b": "haberler"}, {"i": "not", "h": k, "n": "<b>not</b>"}, {"i": "bolum", "h": k, "b": "kisa_toplum"})
        m, = rapor.yukle(D)["maddeler"]
        self.assertEqual((m["not"], m["bolum"]), ("<b>not</b>", "kisa_toplum"))
        self.isle({"i": "cikar", "h": k}, paket="def456")
        self.assertEqual(rapor.yukle(D)["maddeler"], [])

    def test_sayfada_yazilan_metinler(self):
        k = rapor.kimlik(LINK)
        s = self.isle({"i": "ekle", "h": k, "b": "haberler"}, {"i": "yaz", "h": k, "a": "baslik", "n": "Yeni <i>başlık</i>"},
                      {"i": "yaz", "h": k, "a": "metin", "n": "Bir "}, {"i": "yaz", "h": k, "a": "metin", "n": "iki\nüç", "ek": True},
                      {"i": "yaz", "h": k, "a": "neden", "n": "Çünkü"}, {"i": "yaz", "h": "ozet", "a": "ozet", "n": "P1\nP2"},
                      {"i": "yaz", "h": "g4", "a": "deger", "n": "%12"})
        self.assertEqual(s, "7 değişiklik işlendi.")
        v = rapor.yukle(D)
        m, = v["maddeler"]
        self.assertEqual((m["baslik"], m["metin"], m["neden"], v["ozet"], v["gostergeler"][4]),
                         ("Yeni <i>başlık</i>", "Bir iki üç", "Çünkü", "P1\nP2", {"deger": "%12"}))
        s = self.isle({"i": "yaz", "h": k, "a": "link", "n": "https://kotu"}, {"i": "yaz", "h": k, "a": "baslik", "n": " "},
                      {"i": "yaz", "h": "g5", "a": "deger", "n": "x"}, paket="def456")
        for parca in ("0 değişiklik", "Bilinmeyen alan.", "Başlık boş olamaz.", "Haber bulunamadı."):
            self.assertIn(parca, s)
        self.assertEqual(rapor.yukle(D)["maddeler"][0]["link"], LINK)

    def test_hatali_islem_otekileri_durdurmaz(self):
        s = self.isle({"i": "ekle", "h": "yok", "b": "haberler"}, {"i": "sil_hepsini"}, {"i": "ekle", "h": rapor.kimlik(LINK), "b": "../x"},
                      {"i": "ekle", "h": rapor.kimlik(LINK), "b": "haberler"}, {"i": "cikar", "h": ["liste"]}, {"i": "not", "d": "../../x", "h": "a"})
        self.assertTrue(s.startswith("1 değişiklik işlendi."), s)
        for parca in ("Haber bulunamadı.", "Bilinmeyen değişiklik.", "Bilinmeyen bölüm: ../x", "Dönem bulunamadı."):
            self.assertIn(parca, s)

    def test_bozuk_kayit(self):
        for m in (None, "", "```json\n{]\n```", '```json\n[1]\n```', '```json\n{"paket":"abc123","islemler":["x"]}\n```',
                  '```json\n{"paket":"../../a","islemler":[]}\n```', govde(*[{"i": "not"}] * 61)):
            with self.assertRaises(ValueError):
                islem.isle(m, lambda d: [])

    def test_baglanti_ekle_tamamla_rapora_ekle_ve_sil(self):
        self.isle({"i": "baglanti", "u": "https://y.org/z", "b": "kisa_sirketler", "e": "Deneme"})
        k = rapor.kimlik("https://y.org/z")
        self.assertIn("eksik", self.isle({"i": "ekle", "h": k, "b": "kisa_sirketler"}, paket="p00002"))
        self.isle({"i": "tamamla", "h": k, "baslik": "Elle yazılan yapay zekâ başlığı", "tarih": GUN}, {"i": "ekle", "h": k, "b": "kisa_sirketler"}, paket="p00003")
        self.assertEqual(rapor.yukle(D)["maddeler"][0]["baslik"], "Elle yazılan yapay zekâ başlığı")
        b, = sayfa.baglantilar(D, {k: k})
        self.assertEqual((b["ekleyen"], b["bolum"], b["madde"], b["bekliyor"]), ("Deneme", "kisa_sirketler", k, False))
        self.isle({"i": "baglanti_sil", "h": k}, paket="p00004")
        self.assertEqual(sayfa.baglantilar(D, {}), [])

    def test_acilmayan_sayfanin_kaynagi_yayin_adiyla_yazilir(self):
        self.isle({"i": "baglanti", "u": "https://www.reuters.com/world/ai-rule", "e": "A"}, {"i": "baglanti", "u": "https://y.org/z", "e": "A"})
        self.assertEqual({b["kaynak"] for b in sayfa.baglantilar(D, {})}, {"Reuters", "y.org"})

    def test_depo_gidis_donus(self):
        depo.ac()
        dunya.kaydet([{"title": "AI at school - Reuters", "link": "https://r/1", "source": {"title": "Reuters"},
                       "published_parsed": (2026, 12, 3, 9, 0, 0)}], "kural", date(2026, 12, 4), dunya.DB, "en")
        self.isle({"i": "baglanti", "u": "https://y.org/z", "e": "A"})
        depo.kaydet()
        ilk = [(self.k / a).read_text(encoding="utf-8") for a in ("haber/2026-12.jsonl", "baglanti.json")]
        depo.ac()
        depo.kaydet()
        self.assertEqual(ilk, [(self.k / a).read_text(encoding="utf-8") for a in ("haber/2026-12.jsonl", "baglanti.json")])
        self.assertIn("https://r/1", ilk[0])
        self.assertIn("https://y.org/z", ilk[1])

    def test_site_uretilir(self):
        depo.ac()
        self.isle({"i": "ekle", "h": rapor.kimlik(LINK), "b": "haberler"})
        sayfa.uret(self.k / "site", date.today(), lambda d: [H])
        surum = json.loads((self.k / "site/veri/index.json").read_text(encoding="utf-8"))["surum"]
        html = (self.k / "site/index.html").read_text(encoding="utf-8")
        self.assertIn(f'src="sayfa.js?{surum}"', html)
        self.assertIn(f'href="stil.css?{surum}"', html)
        v = json.loads((self.k / "site/veri" / f"{D}.json").read_text(encoding="utf-8"))
        self.assertEqual((v["haberler"][0]["madde"], v["haberler"][0]["metin"], len(v["maddeler"])), (rapor.kimlik(LINK), "Kısa.", 1))
        self.assertIn("abc123", json.loads((self.k / "site/veri/index.json").read_text(encoding="utf-8"))["islenen"])
        self.assertTrue((self.k / "site/word" / f"{D}_yapay-zeka-gundemi_taslak.docx").stat().st_size > 5000)


if __name__ == "__main__":
    unittest.main()
