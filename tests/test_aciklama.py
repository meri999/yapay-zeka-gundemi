import unittest

from bulten import aciklama

IYI = ("Platform 9 Aralık'tan itibaren tamamen yapay zekâyla üretilmiş yaklaşık 29 milyon parçayı kaldıracak. "
       "Son 90 günde yüklenen parçaların %43'ü yapay zekâ üretimi olarak işaretlenmişti.")


class Aciklama(unittest.TestCase):
    def test_ornek_rapordaki_ozet_gecer(self):
        self.assertEqual(aciklama.denetle(IYI, "kisa_toplum", "From 9 December 29 million tracks; 43% of uploads in 90 days"), [])

    def test_kisa_ozet_ve_turkce_hatalari_bildirilir(self):
        s = " ".join(aciklama.denetle("Yapay zeka kullanımı 43% arttı — rapor söz konusu artışı göstermektedir", "haberler"))
        for x in ("40-65", "şapkalı", "yüzde işareti", "uzun çizgi", "çeviri kokan", "resmî yazı", "noktayla"):
            self.assertIn(x, s)

    def test_kaynakta_olmayan_rakam_bildirilir(self):
        self.assertIn("29", " ".join(aciklama.denetle(IYI, "kisa_toplum", "9 December, 43%, 90 days")))

    def test_govde_menu_ve_kisa_satiri_atar(self):
        uzun = "This is a sufficiently long paragraph about the new law on artificial intelligence."
        self.assertEqual(aciklama.govde(f"<nav><p>{uzun} x</p></nav><p>Kısa</p><p>{uzun}</p><p>{uzun}</p>"), uzun)
