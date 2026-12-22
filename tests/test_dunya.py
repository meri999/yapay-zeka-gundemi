import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest import mock

from bulten import dunya


def kayit(baslik, link, zaman, kaynak="Reuters"):
    return {"title": f"{baslik} - {kaynak}", "link": link, "source": {"title": kaynak}, "published_parsed": zaman}


class YzDunyaTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.yol = Path(self.tmp.name) / "yz.db"

    def test_ayni_baglanti_bir_kez(self):
        k = [kayit("X happened", "https://a/1", (2026, 12, 5, 10, 0, 0, 0, 0, 0))]
        self.assertEqual(dunya.kaydet(k, "bilim", date(2026, 12, 5), self.yol), 1)
        self.assertEqual(dunya.kaydet(k, "bilim", date(2026, 12, 5), self.yol), 0)

    def test_kaynak_eki_basliktan_atilir(self):
        dunya.kaydet([kayit("X happened", "https://a/1", (2026, 12, 5, 10, 0, 0, 0, 0, 0))], "bilim",
                        date(2026, 12, 5), self.yol)
        r = dunya.yukle(date(2026, 12, 1), date(2026, 12, 31), self.yol).iloc[0]
        self.assertEqual((r["title"], r["source"], r["topics"], r["anahtar"]),
                         ("X happened", "Reuters", "Yapay zekâ", "bilim"))

    def test_dosya_yoksa_bos(self):
        df = dunya.yukle(date(2026, 12, 1), date(2026, 12, 31), self.yol)
        self.assertTrue(df.empty)
        self.assertTrue({"source", "title", "link", "published", "day", "topics", "anahtar"} <= set(df.columns))
        self.assertFalse(self.yol.exists())

    def test_aralik(self):
        dunya.kaydet([
            kayit("Kasım", "https://a/1", (2026, 11, 30, 20, 0, 0, 0, 0, 0)),
            kayit("İlk gün", "https://a/2", (2026, 11, 30, 21, 30, 0, 0, 0, 0)),  # İstanbul'da 1 Aralık 00:30
            kayit("Son gün", "https://a/3", (2026, 12, 31, 20, 0, 0, 0, 0, 0)),
            kayit("Ocak", "https://a/4", (2026, 12, 31, 21, 30, 0, 0, 0, 0)),
        ], "bilim", date(2026, 12, 1), self.yol)
        df = dunya.yukle(date(2026, 12, 1), date(2026, 12, 31), self.yol)
        self.assertEqual(set(df["title"]), {"İlk gün", "Son gün"})


    def test_topla_gecmis_araligi_tarar(self):
        gunler = []
        with mock.patch.object(dunya, "_cek", side_effect=lambda s, g, *a: gunler.append(g) or []), \
                mock.patch.object(dunya.time, "sleep"):
            dunya.topla(5, self.yol, son=3)
        beklenen = [date.today() - timedelta(days=i) for i in (5, 4, 3)]
        self.assertEqual(sorted(set(gunler)), beklenen)

    def test_dil_saklanir_eski_dosya_acilir(self):
        import sqlite3
        from contextlib import closing
        with closing(sqlite3.connect(self.yol)) as con, con:
            con.execute("CREATE TABLE haber(link TEXT PRIMARY KEY, source TEXT, title TEXT, published TEXT, anahtar TEXT, alindi TEXT)")
            con.execute("INSERT INTO haber VALUES('https://a/0','Reuters','Old','2026-12-05T10:00:00+00:00','bilim','')")
        self.assertEqual(dunya.yukle(date(2026, 12, 1), date(2026, 12, 31), self.yol)["dil"].tolist(), ["en"])
        dunya.kaydet([kayit("MEC aprova diretrizes", "https://a/1", (2026, 12, 5, 10, 0, 0, 0, 0, 0), "G1")], "kural",
                        date(2026, 12, 5), self.yol, "pt")
        df = dunya.yukle(date(2026, 12, 1), date(2026, 12, 31), self.yol).set_index("link")
        self.assertEqual((df.loc["https://a/0", "dil"], df.loc["https://a/1", "dil"]), ("en", "pt"))

    def test_tarama_yalniz_ingilizce_ve_turkce(self):
        self.assertEqual({d for _, _, d in dunya.SORGULAR}, {"en", "tr"})

    def test_reddedilen_arama_yeniden_denenir(self):
        import requests
        say = []
        def cek(*a):
            say.append(a)
            if len(say) == 1:
                raise requests.RequestException("429")
            return []
        with mock.patch.object(dunya, "_cek", side_effect=cek), mock.patch.object(dunya.time, "sleep"):
            dunya.topla(0, self.yol, sorgular=[("kural", "x", "en")])
        self.assertEqual(len(say), 2)

    def test_genis_pencere_araligi_bosluksuz_tarar(self):
        P = []
        with mock.patch.object(dunya, "_cek", side_effect=lambda s, g, d, bit: P.append((g, bit)) or []), \
                mock.patch.object(dunya.time, "sleep"):
            dunya.topla(6, self.yol, sorgular=[("kural", "x", "en")], adim=3)
        b = date.today()
        self.assertEqual(P, [(b - timedelta(days=6), b - timedelta(days=3)), (b - timedelta(days=3), b), (b, b + timedelta(days=1))])

    def test_kurum_duyurusundan_yalniz_yapay_zeka(self):
        z = (2026, 12, 5, 10, 0, 0, 0, 0, 0)
        akis = [{"title": "Commission adopts guidelines on AI in schools", "link": "https://k/1", "published_parsed": z},
                {"title": "Commission raises fisheries quota", "link": "https://k/2", "published_parsed": z}]
        with mock.patch.object(dunya, "KURUMLAR", [("Avrupa Komisyonu", "https://k"), ("Bozuk", "https://b")]), \
                mock.patch.object(dunya, "_akis", side_effect=[akis, dunya.requests.RequestException("403")]):
            self.assertEqual(dunya.kurum_topla(self.yol), 1)
        r = dunya.yukle(date(2026, 12, 1), date(2026, 12, 31), self.yol).iloc[0]
        self.assertEqual((r["source"], r["anahtar"]), ("Avrupa Komisyonu", "kural"))


if __name__ == "__main__":
    unittest.main()
