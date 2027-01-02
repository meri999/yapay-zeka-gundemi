import unittest
from unittest import mock

import pandas as pd

from bulten import adaylar



def haber(baslik, zaman, link, kaynak="AA", konu="Yapay zekâ"):
    t = pd.Timestamp(zaman, tz="UTC")
    return {"source": kaynak, "title": baslik, "link": link, "published": t, "topics": konu,
            "day": t.tz_convert("Europe/Istanbul").date()}


class HepsiCevrili(dict):
    """Her başlığın çevirisi kendisi."""
    def __contains__(self, k):
        return True

    def __getitem__(self, k):
        return k


class Adaylar(unittest.TestCase):
    def setUp(self):
        for p in (mock.patch.object(adaylar.ceviri, "yukle", return_value=HepsiCevrili()),
                  mock.patch.object(adaylar.secim, "yukle", return_value={})):  # gerçek seçim testi etkilemesin
            p.start()
            self.addCleanup(p.stop)

    def test_benzerler_birlesir(self):
        s = self.dunya([], turkce=pd.DataFrame([
            haber("Tidal yapay zekâ üretimi 29 milyon şarkıyı silecek", "2026-12-02 10:00", "https://a/1"),
            haber("Tidal yapay zekâ üretimi 29 milyon şarkıyı siliyor", "2026-12-02 12:00", "https://a/2", "NTV")]))
        self.assertEqual(len(s), 1)
        self.assertEqual(set(s[0]["linkler"]), {"https://a/1", "https://a/2"})

    def dunya(self, satirlar, yayin=(), turkce=None):
        L = [{**haber(b, z, f"https://d/{i}", k), "anahtar": a, "dil": "pt" if b.startswith("MEC") else "en"}
             for i, (b, z, k, a) in enumerate(satirlar)]
        if turkce is not None:
            L += [{**r, "anahtar": "", "dil": "tr"} for r in turkce.to_dict("records") if r["link"] not in {x["link"] for x in L}]
        df = pd.DataFrame(L, columns=["source", "title", "link", "published", "topics", "day", "anahtar", "dil"])
        kayit = [{"baslik": b, "link": f"https://y/{i}", "kurum": k, "tarih": "2026-12-03T00:00:00+00:00"} for i, (b, k) in enumerate(yayin)]
        with mock.patch.object(adaylar.dunya, "yukle", return_value=df), mock.patch.object(adaylar.yayin, "yukle", return_value=kayit):
            return adaylar.adaylar("2026-11")

    def test_turkce_haberler_ayni_listede_etiketli(self):
        t = pd.DataFrame([haber("Tidal yapay zekâ üretimi şarkıları siliyor", "2026-12-05", "https://t/1"),
                          haber("AI tutors arrive in schools", "2026-12-05", "https://t/2"),
                          haber("Aynı bağlantı yapay zekâ", "2026-12-05", "https://d/0")])
        s = self.dunya([("Parents reject AI bedtime stories", "2026-12-14", "A", "cocuk")], turkce=t)
        self.assertEqual({h["baslik"].split()[0]: bool(h.get("turkce")) for h in s}, {"Parents": False, "Tidal": True, "AI": False})

    def test_toplumsal_karar_her_dilde_taninir(self):
        for t in ("New York bans AI chatbot toys for five years", "MEC homologa regras para uso de IA na educação",
                  "El Gobierno aprueba una ley que prohíbe la inteligencia artificial a menores",
                  "Le Sénat adopte une loi sur l'IA à l'école", "Bundestag beschließt KI-Gesetz für Schulen",
                  "Il Senato approva la legge sull'intelligenza artificiale a scuola", "生成AIの学校利用、文科省が指針を策定",
                  "교육부, 학교 AI 가이드라인 배포", "教育部发布中小学人工智能使用规定", "Quốc hội thông qua Luật An ninh dữ liệu",
                  "وزارة التعليم تحظر الذكاء الاصطناعي في المدارس",
                  "MEB okullarda yapay zekâ kullanımı için yönerge yayımladı"):
            self.assertEqual(adaylar._karar({"baslik": t}), 2, t)
        for t in ("Macron calls for ban on AI that harms children", "Macron propone restringir la inteligencia artificial a menores",
                  "EU siết quảng cáo thông qua người có ảnh hưởng, bảo vệ trẻ em trên mạng",
                  "Google blocks AI search for students", "Martinsville City Public Schools Adopts First AI Policy",
                  "Dự thảo Luật Trí tuệ nhân tạo: đề xuất cấm học sinh", "Google blocks AI tools in school districts that reject AI",
                  "Tidal, yapay zeka müziklerini yasakladı: 29 milyon şarkı silinecek", "AI tutors arrive in schools"):
            self.assertLess(adaylar._karar({"baslik": t}), 2, t)

    def test_toplumsal_karar_cok_kaynakli_sirket_haberini_gecer(self):
        s = self.dunya([("Nvidia shares jump on AI demand", "2026-12-14", f"K{i}", "isgucu") for i in range(40)]
                       + [("Brazil approves rules for AI in schools", "2026-12-10", "Agência Brasil", "kural")])
        self.assertEqual([h["baslik"][:3] for h in s[:2]], ["Bra", "Nvi"])
        self.assertTrue(s[0]["kapak"])

    def test_turkiye_karari_one_yerel_etkinlik_geriye(self):
        t = pd.DataFrame([haber("MEB okullarda yapay zekâ kullanımı için yönerge yayımladı", "2026-12-05", "https://t/1")]
                         + [haber("Didim'de gençlere yapay zekâ eğitimi", "2026-12-05", f"https://t/e{i}", f"K{i}") for i in range(17)])
        s = self.dunya([("Survey of students finds AI tutors popular", "2026-12-14", k, "egitim") for k in "ABC"], turkce=t)
        self.assertEqual([h["baslik"][:3] for h in s], ["MEB", "Sur", "Did"])

    def test_kapakta_dort_haber_kurum_doldurmaz(self):
        s = self.dunya([(u, f"2026-12-{4 + 2 * i:02d}", "G1", "kural")
                        for i, u in enumerate(["Brazil approves AI rules for rural schools", "Peru bans AI surveillance of teenagers"])]
                       + [(f"EU adopts {a} rules for {c} AI", f"2026-12-{4 + 2 * i:02d}", "A", "kural")
                          for i, (a, c) in enumerate([("safety", "children's toy"), ("consent", "hospital patient"), ("monitoring", "warehouse worker")])]
                       + [("Kenya bans facial AI on children", "2026-12-09", "B", "cocuk")])
        kapak = [h for h in s if h.get("kapak")]
        self.assertEqual(len(kapak), 4)
        self.assertEqual(sum("EU" in h["baslik"] for h in kapak), 2)
        self.assertEqual(kapak, s[:4])

    def test_baslik_turkce_kaynak_ozgun(self):
        ceviri = {"New York bans AI chatbot toys": "New York yapay zekâlı oyuncakları yasakladı", "MEC proíbe IA nas escolas": "Brezilya okullarda yapay zekâyı sınırladı"}
        with mock.patch.object(adaylar.ceviri, "yukle", return_value=ceviri):
            s = self.dunya([("New York bans AI chatbot toys", "2026-12-04", "Reuters", "kural"),
                            ("New York bans AI chatbot toys now", "2026-12-05", "AP", "kural"),
                            ("MEC proíbe IA nas escolas", "2026-12-05", "G1", "kural"), ("MEC homologa parecer sobre IA", "2026-12-09", "G1", "kural"),
                            ("Kenya limits exam chatbots", "2026-12-12", "C", "kural")])
        h = {x["baslik"]: x for x in s}
        ny = h["New York yapay zekâlı oyuncakları yasakladı"]  # kümenin en yeni başlığı değil, çevirisi olan üyesi gösterilir
        self.assertEqual((ny["asil_baslik"], ny["kaynak"], ny["link"], ny["cevrildi"]),
                         ("New York bans AI chatbot toys", "Reuters", "https://d/0", True))
        self.assertFalse(h["Kenya limits exam chatbots"]["cevrildi"])
        self.assertFalse(any("Brezilya" in x or "homologa" in x for x in h))  # yalnız İngilizce ve Türkçe kaynak alınır

    def test_konu_etiketi(self):
        for b, k in (("MEC proíbe IA nas escolas", "Eğitim"), ("New York bans AI chatbot toys", "Çocuk ve güvenlik"),
                     ("SAP weighs cutting 10000 jobs", "İşgücü"), ("Tidal yapay zekâ müziklerini yasakladı", "Kültür ve telif"),
                     ("AB yeni yasayı kabul etti", "Düzenleme")):
            self.assertEqual(adaylar.onem.konu(b, "kisa_hukuk"), k)

    def test_yayinlar_haber_listesinde_etiketli_yer_alir(self):
        s = self.dunya([("Parents reject AI bedtime stories", "2026-12-14", k, "cocuk") for k in "ABC"],
                       yayin=[("Giving workers more power to bargain over AI", "Roosevelt Institute"),
                              ("Artificial Intelligence", "Deloitte"), ("Transforming the contact center with AI", "Deloitte"),
                              ("Transforming the contact center with AI", "Deloitte")])
        self.assertEqual([(h["baslik"].split()[0], bool(h.get("yayin"))) for h in s],
                         [("Parents", False), ("Giving", True), ("Transforming", True)])

    def test_dunya_ekonomik_forumu_raporu_kurum_sayilir(self):
        h = lambda b, k, **x: {"baslik": b, "kaynak": k, "kaynaklar": [k], "linkler": [""], "tarih": "", **x}
        self.assertTrue(adaylar._kurulus(h("AI to create millions of jobs, WEF says", "Bloomberg.com")))
        self.assertTrue(adaylar._kurulus(h("The Future of Jobs Report 2027", "World Economic Forum")))
        self.assertFalse(adaylar._kurulus(h("Your employees are ready for AI", "World Economic Forum")))
        self.assertTrue(adaylar.yayin._uygun("The Future of Jobs Report 2027"))
        self.assertEqual(adaylar._onem(h("The Future of Jobs Report 2027", "Dünya Ekonomik Forumu", yayin=True))[0], adaylar.KURULUS_PUANI + 2)

    def test_deloitte_ilani_one_gecmez_yayin_rapor_sayilir(self):
        h = lambda b, k: {"baslik": b, "kaynak": k, "kaynaklar": [k], "linkler": [""], "tarih": "", "yayin": True}
        self.assertFalse(adaylar._kurulus(h("Data Platform Architect - AI & Data", "Deloitte")))
        self.assertTrue(adaylar._kurulus(h("Deloitte study: CFOs adopt AI", "Deloitte")))
        yayin = h("Why give away an AI model", "AEI")
        self.assertEqual(adaylar._onem(yayin)[0], adaylar.KURULUS_PUANI + 1)

    def test_haber_yoksa_yayinlar_yine_gorunur(self):
        self.assertEqual(len(self.dunya([], yayin=[("AI and jobs", "IMF")])), 1)

    def test_kaynak_en_taninan_yayin_ve_aciklama(self):
        with mock.patch.object(adaylar.aciklama, "yukle", return_value={"New York bans AI chatbot toys for kids": "Kısa açıklama."}):
            s = self.dunya([("New York bans AI chatbot toys for kids", "2026-12-05", "Vietnam.vn", "kural"),
                            ("New York bans AI chatbot toys for five years", "2026-12-04", "Reuters", "kural"),
                            ("New York bans AI chatbot toys for young kids", "2026-12-06", "Yahoo Finance", "kural")])
        self.assertEqual([(h["kaynak"], h["link"], h["aciklama"]) for h in s], [("Reuters", "https://d/1", "Kısa açıklama.")])

    def test_kaynak_sirasi(self):
        ad = ["UNESCO", "Reuters", "TechCrunch", "Bilinmeyen Gazete", "Yahoo Finance"]
        self.assertEqual([adaylar.kaynak.sira(a) for a in ad], [0, 1, 2, 3, 4])

    def test_ayni_olay_farkli_basliklarla_birlesir(self):
        s = self.dunya([
            ("Suspected AI attacks hit state unemployment systems as Texas portal remains offline", "2026-12-11", "KVII", "isgucu"),
            ("Suspected AI-assisted cyberattack disrupts unemployment systems across at least 17 states", "2026-12-10", "TheGrio", "isgucu"),
            ("UL computer science students pitch AI solutions to local tech companies", "2026-12-10", "WTVG", "egitim"),
        ])
        self.assertEqual(len(s), 2)
        self.assertEqual(s[0]["kaynak"], "KVII")
        self.assertEqual(len(s[0]["linkler"]), 2)

    def test_rapor_bolumlerine_gore_siralanir(self):
        s = self.dunya([("OpenAI releases new model for coding", "2026-12-14", "A", "modeller"),
                        ("Researchers prove old theorem with chatbot", "2026-12-13", "A", "bilim"),
                        ("Ministry limits classroom chatbots", "2026-12-02", "A", "egitim"),
                        ("Chipmaker shares slump after weak guidance", "2026-12-03", "A", "isgucu")])
        self.assertEqual([(h["bolum"], h["baslik"].split()[0]) for h in s],
                         [("haberler", "Ministry"), ("haberler", "Researchers"), ("haberler", "Chipmaker"), ("kisa_calisma", "OpenAI")])

    def test_bolum_icinde_tarih_degil_onem_belirler(self):
        s = self.dunya([("Parents worry over chatbot toys", "2026-12-14", "A", "cocuk"),
                        ("UNICEF report warns chatbots harm children", "2026-12-02", "B", "cocuk"),
                        ("School district blocks AI homework assistant", "2026-12-03", "C", "egitim"),
                        ("School district blocks AI homework assistant", "2026-12-03", "D", "egitim"),
                        ("School district blocks AI homework assistant", "2026-12-03", "E", "egitim")])
        self.assertEqual([h["baslik"].split()[0] for h in s ], ["UNICEF", "School", "Parents"])

    def test_ayni_rakamli_olay_birlesir(self):
        s = self.dunya([("Shock report finds AI-generated child sex abuse images soar 8,400% in two years", "2026-12-05", "A", "cocuk"),
                        ("Reports of AI-related child sexual abuse material surge more than 8,400% in two years", "2026-12-05", "B", "cocuk")])
        self.assertEqual(len(s), 1)

    def test_basligi_yapay_zekadan_soz_etmeyen_haber_geriye_duser(self):
        s = self.dunya([("October jobs numbers beat forecasts", "2026-12-14", "A", "isgucu"),
                        ("October jobs numbers beat forecasts", "2026-12-14", "B", "isgucu"),
                        ("AI tutors replace homework clubs", "2026-12-02", "C", "egitim")])
        self.assertTrue(s[0]["baslik"].startswith("AI tutors"))

    def test_kurum_haberi_az_kaynakla_da_one_gecer(self):
        s = self.dunya([("Parents reject AI bedtime stories", "2026-12-14", f"K{i}", "cocuk") for i in range(8)]
                       + [("ILO urges decent work rules for AI era workers", "2026-12-02", "X", "isgucu"),
                          ("Who profits when chatbots tutor kids", "2026-12-14", "Y", "egitim")])
        self.assertEqual([h["baslik"].split()[0] for h in s], ["ILO", "Parents", "Who"])

    def test_kurumun_kendi_yayini_one_gecer(self):
        s = self.dunya([("Teachers want AI training", "2026-12-14", k, "egitim") for k in ("A", "B", "C")]
                       + [("Guidance on chatbots for students", "2026-12-02", "UNESCO", "egitim")])
        self.assertTrue(s[0]["baslik"].startswith("Guidance"))

    def test_yorum_yazisi_ve_benzer_adli_kaynak_kurum_sayilmaz(self):
        h = lambda b, k: {"baslik": b, "kaynaklar": [k]}
        for b, k in (("What the EU AI Act requires of companies in 2026", "Lexology"), ("EU AI Act Compliance Checklist", "X"),
                     ("5 EU AI Copyright Rules Creators Must Know", "Medium"), ("Claude deletes lecture notes", "EU Startups Daily")):
            self.assertFalse(adaylar._kurulus(h(b, k)), b)
        for b, k in (("EU urges member states to teach AI skills", "X"), ("Guidance on chatbots", "UNESCO"),
                     ("Working time and AI", "International Labour Organization")):
            self.assertTrue(adaylar._kurulus(h(b, k)), b)

    # Öne çıkanların genel on yerini dolduran, birbirine benzemeyen toplumsal kararlar
    KAPAK_DOLDUR = [(f"{u} bans {k} AI for children", "2026-12-06", k_, "kural") for u, k in zip(
        "Kenya Peru Chile Ghana Norway Japan Canada Mexico Ireland Denmark".split(),
        "facial grading dating betting tutoring voice emotion surveillance diary homework".split()) for k_ in "PRST"]

    def test_toplum_bolumunun_yarisi_kurum_haberi(self):
        kelime = "alpha bravo carbon delta fjord gamma hotel india".split()
        s = self.dunya(self.KAPAK_DOLDUR + [(f"UNESCO {k}{k} classroom AI {k[::-1]}{k}", "2026-12-05", "A", "") for k in kelime]
                       + [(f"Parents {k[::-1]}{k[::-1]} chatbot {k}{k[::-1]}", "2026-12-05", "B", "") for k in kelime])
        L = [h["baslik"].startswith("UNESCO") for h in s if h["bolum"] == "haberler" and " bans " not in h["baslik"]]
        self.assertEqual((len(L), sum(L)), (adaylar.ONE_CIKAN, adaylar.ONE_CIKAN // 2))

    def test_haber_derlemesi_geriye_duser(self):
        s = self.dunya([("Today News Headlines for School Assembly: AI chatbot pulled", "2026-12-05", f"K{i}", "cocuk") for i in range(6)]
                       + [("AI tutors replace homework clubs", "2026-12-02", "C", "egitim")])
        self.assertTrue(s[0]["baslik"].startswith("AI tutors"))

    def test_ayni_raporun_iki_kaydi_tek_satirdir(self):
        s = self.dunya([], yayin=[("Full Report: Women and AI in European workplaces", "OECD"), ("Women and AI in European workplaces", "OECD")])
        self.assertEqual((len(s), len(s[0]["linkler"])), (1, 2))

    def test_onemli_kurum_raporu_one_cikanlara_onerilir(self):
        s = self.dunya([], yayin=[("The employment impact of AI", "OECD"), ("Powering AI", "IMF"), ("AI and workers survey report", "Deloitte")])
        one = {h["kaynak"] for h in s if h["bolum"] == "haberler"}
        self.assertEqual(("OECD" in one, "IMF" in one), (True, False))

    def test_dort_baslik_model_ve_yayin_almaz(self):
        s = self.dunya([("OpenAI releases new model for coding", "2026-12-14", k, "modeller") for k in "ABCDEF"]
                       + [("AI chipmaker shares slump after weak guidance", "2026-12-03", "A", "isgucu")],
                       yayin=[("Giving workers more power to bargain over AI", "Roosevelt Institute")])
        self.assertEqual([h["baslik"].split()[1] for h in s if h.get("kapak")], ["chipmaker"])

    def test_ayni_olay_one_cikanlarda_bir_kez(self):
        s = self.dunya([("New York bans AI chatbot toys for five years", "2026-12-05", "A", "kural"),
                        ("New York Governor Signs AI Chatbot Toy Bill into Law", "2026-12-12", "B", "kural"),
                        ("Kenya limits exam chatbots", "2026-12-12", "C", "kural")])
        self.assertEqual([(h["baslik"][:3], h["bolum"][:4]) for h in s], [("New", "habe"), ("Ken", "habe"), ("New", "kisa")])

    def test_toplum_bolumunu_tek_tema_doldurmaz(self):
        s = self.dunya(self.KAPAK_DOLDUR + [(b, "2026-12-14", k, "isgucu") for b in ("Workers strike over automation plans", "Layoffs hit banking giants again",
                         "Unemployment climbs among coders", "Employees resist monitoring software") for k in "ABC"]
                       + [("Ministry limits classroom chatbots", "2026-12-02", "D", "egitim")])
        L = [h["anahtar"] for h in s if h["bolum"] == "haberler"]
        self.assertEqual((L.count("isgucu"), L.count("egitim")), (adaylar.TEMA_BASINA, 1))

    def test_cok_kaynakli_olay_one_gecer(self):
        s = self.dunya([("Parents reject AI bedtime stories", "2026-12-02", f"K{i}", "cocuk") for i in range(9)]
                       + [("Small town debates chatbot toys", "2026-12-14", f"M{i}", "cocuk") for i in range(6)])
        self.assertEqual(s[0]["baslik"], "Parents reject AI bedtime stories")

    def test_bos_tablo(self):
        self.assertEqual(self.dunya([]), [])


if __name__ == "__main__":
    unittest.main()
