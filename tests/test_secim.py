import tempfile
import unittest
from pathlib import Path

from bulten import secim


def aday(baslik, bolum="kisa_egitim", cevrildi=True, turkce=False, kaynak=1, uyeler=()):
    return {"baslik": "T " + baslik, "asil_baslik": baslik, "basliklar": [baslik, *uyeler], "bolum": bolum, "cevrildi": cevrildi, "turkce": turkce,
            "link": f"https://x/{baslik}", "linkler": [f"https://x/{baslik}"], "kaynak": "A", "kaynaklar": ["A"] * kaynak, "tarih": "2026-12-03"}


class Secim(unittest.TestCase):
    def test_secim_varsa_yalniz_secilenler_secim_sirasiyla(self):
        L = [aday(x) for x in "abc"]
        secim.isaretle(L, [{"bolum": "basliklar", "baslik": "c"}, {"bolum": "kisa_egitim", "baslik": "a"}])
        self.assertEqual([(h["asil_baslik"], h["bolum"]) for h in secim.gorunen(L)], [("c", "basliklar"), ("a", "kisa_egitim")])

    def test_secim_yoksa_bolum_basina_sinirli(self):
        L = [aday(str(i)) for i in range(30)] + [aday(f"h{i}", "haberler") for i in range(30)]
        G = secim.gorunen(L)
        self.assertEqual((len(G), G[0]["asil_baslik"]), (36, "0"))

    def test_cevrilmemis_secilen_gorunmez(self):
        L = [aday("a", cevrildi=False), aday("b")]
        secim.isaretle(L, [{"bolum": "haberler", "baslik": "a"}, {"bolum": "haberler", "baslik": "b"}])
        self.assertEqual([h["asil_baslik"] for h in secim.gorunen(L)], ["b"])

    def test_olayin_baska_basligiyla_bulunur_ve_kurumsal_kaynak_yazilir(self):
        L = [aday("a", uyeler=["eski"])]
        secim.isaretle(L, [{"bolum": "haberler", "baslik": "eski", "link": "https://oecd.org/1", "kaynak": "OECD"}])
        self.assertEqual((L[0]["kaynak"], L[0]["link"], L[0]["linkler"]), ("OECD", "https://oecd.org/1", ["https://x/a", "https://oecd.org/1"]))

    def test_havuz_turkce_habere_ayrica_yer_verir(self):
        L = [aday(str(i)) for i in range(130)] + [aday("tr1", turkce=True, kaynak=3), aday("tr2", turkce=True)]
        H = [h["asil_baslik"] for h in secim.havuz(L)]
        self.assertEqual((len(H), "tr1" in H, "tr2" in H), (121, True, False))

    def test_kaydet_denetler_ve_oteki_donemi_korur(self):
        L = [aday(str(i)) for i in range(20)]
        with tempfile.TemporaryDirectory() as k:
            yol = Path(k) / "secim.json"
            secim.kaydet("2026-12", [{"bolum": "haberler", "baslik": "1"}], L, yol)
            secim.kaydet("2027-01", [{"bolum": "haberler", "baslik": "2"}], L, yol)
            once = yol.read_text(encoding="utf-8")
            for bozuk in ([], [{"bolum": "yok", "baslik": "1"}], [{"bolum": "haberler", "baslik": "yok"}], [{"bolum": "haberler", "baslik": "1"}] * 2,
                          [{"bolum": "kisa_egitim", "baslik": str(i)} for i in range(17)], [{"bolum": "haberler", "baslik": "1", "link": "javascript:x"}]):
                with self.assertRaises(ValueError):
                    secim.kaydet("2026-12", bozuk, L, yol)
            self.assertEqual(yol.read_text(encoding="utf-8"), once)
            self.assertEqual(sorted(secim.yukle(yol)), ["2026-12", "2027-01"])
            secim.kaydet("2026-12", [{"bolum": "kisa_toplum", "baslik": "3"}], L, yol)  # kalkan alt başlığın adıyla gelen seçim
            self.assertEqual(secim.yukle(yol)["2026-12"][0]["bolum"], "kisa_kultur")
