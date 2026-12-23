import json
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from bulten import yayin


class KurumSayfalari(unittest.TestCase):
    def test_who(self):
        veri = {"value": [{"Title": "Ethics and artificial intelligence", "PublicationDateAndTime": "2026-11-25T10:00:00Z", "ItemDefaultUrl": "/978"}]}
        with patch.object(yayin, "_metin", return_value=json.dumps(veri)):
            (_, baslik, link, z), = yayin._who()
        self.assertEqual((link, z[:3]), ("https://www.who.int/publications/i/item/978", (2026, 11, 25)))

    def test_brookings_gorus_yazisi_almaz(self):
        kayit = lambda ad, tur: {"title": {"rendered": ad}, "link": "https://b/" + tur, "date_gmt": "2026-12-01T10:00:00", "class_list": ["article-type-" + tur]}
        with patch.object(yayin, "_metin", return_value=json.dumps([kayit("AI &amp; work", "research"), kayit("AI needs", "commentary")])):
            self.assertEqual([k[1] for k in yayin._brookings()], ["AI & work"])

    def test_ada_aciklama_basliga_eklenir(self):
        kart = '<a class="c-card__title" href="https://a/x">Beyond</a><p class="c-card__excerpt">Rules for AI</p><p class="c-card__extra-meta">2 November 2026</p>'
        with patch.object(yayin, "_metin", return_value=kart):
            (_, baslik, _, z), = yayin._ada()
        self.assertEqual((baslik, z[:3]), ("Beyond: Rules for AI", (2026, 11, 2)))

    def test_mckinsey_yalniz_toplum_bolumleri(self):
        oge = lambda yol: f"<item><title>AI at work</title><link>https://www.mckinsey.com/{yol}/x</link><pubDate>Thu, 10 Dec 2026</pubDate></item>"
        with patch.object(yayin, "_metin", return_value="<rss version='2.0'><channel>" + oge("mgi") + oge("industries/industrials") + "</channel></rss>"):
            (_, _, link, z), = yayin._mckinsey()
        self.assertEqual((link, z[:3]), ("https://www.mckinsey.com/mgi/x", (2026, 12, 10)))

    def test_haritada_eski_sayfa_acilmaz_tarih_sayfadan_okunur(self):
        yeni, eski = [(datetime.now(timezone.utc) - timedelta(days=g)).isoformat() for g in (1, 90)]
        harita = "".join(f"<url><loc>https://127.0.0.1/policy/{a}</loc><lastmod>{t}</lastmod></url>" for a, t in (("yeni", yeni), ("eski", eski)))
        sayfa = '<title>Rapor | Stanford HAI</title><div class="a">Date</div><div class="b">December 16, 2026</div>'
        with patch.object(yayin, "_metin", side_effect=[harita, sayfa]):
            (_, baslik, link, z), = yayin._haritadan("Stanford HAI", "h", "https://hai.stanford.edu", ("/policy/",), yayin._hai_tarih)
        self.assertEqual((baslik, link, z[:3]), ("Rapor", "https://hai.stanford.edu/policy/yeni", (2026, 12, 16)))

    def test_crossref_eski_yayin_yeni_tarih_almaz(self):
        kayit = lambda ad, gun: {"title": [ad], "DOI": "10/" + ad, "created": {"date-time": "2026-12-18T01:00:00Z"}, "published": {"date-parts": [gun]}}
        veri = {"message": {"items": [kayit("a", [2026, 12, 14]), kayit("b", [2026, 12]), kayit("c", [2019])]}}
        with patch.object(yayin, "_metin", return_value=json.dumps(veri)), patch.object(yayin.time, "sleep"):
            L = yayin._crossref("OECD", "10")
        self.assertEqual([k[3] and k[3][:3] for k in L], [(2026, 12, 14), (2026, 12, 18), None])

    def test_eurofound(self):
        veri = {"results": {"bindings": [{"w": {"value": "http://p/cellar/abc"}, "t": {"value": "AI at work : trends"}, "d": {"value": "2026-12-16"}}]}}
        with patch.object(yayin, "_metin", return_value=json.dumps(veri)):
            (_, baslik, link, _), = yayin._eurofound()
        self.assertEqual((baslik, link), ("AI at work: trends", "https://op.europa.eu/en/publication-detail/-/publication/abc"))

    def test_unicef_tarihi_ve_konu_suzgeci(self):
        self.assertEqual(yayin._unicef_tarih('<div class="field_publication_pub_date"><time datetime="2026-11-27T12:00:00Z">')[:3], (2026, 11, 27))
        self.assertTrue(yayin._uygun("Research unlocked", "Ada Lovelace Institute"))
        self.assertFalse(yayin._uygun("Research unlocked", "UNICEF"))


if __name__ == "__main__":
    unittest.main()
