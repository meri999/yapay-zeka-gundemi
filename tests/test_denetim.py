import unittest

from bulten import denetim


class Denetim(unittest.TestCase):
    L = [(f"{x} Future of Jobs Report 2027", f"K{i}", f"l{i}") for i, x in enumerate(["WEF", "The", "Read the", "New", "Latest"])]

    def test_cok_kaynakta_gecip_gorunmeyen_rapor_bildirilir(self):
        E = denetim.eksikler(self.L, set(), [])
        self.assertEqual((E[0][0], E[0][1], len(E)), ("Future of Jobs", 5, 1))

    def test_gorunen_ya_da_az_kaynakli_rapor_bildirilmez(self):
        self.assertEqual(denetim.eksikler(self.L, {"l1", "l2", "l3"}, []), [])
        self.assertEqual(len(denetim.eksikler(self.L, {"l3"}, [])), 1)  # tek gevşek eşleşme yetmez
        self.assertEqual(denetim.eksikler(self.L, set(), ["The Future of Jobs Report 2027"]), [])
        self.assertEqual(denetim.eksikler(self.L[:4], set(), []), [])

    def test_haberleri_gizli_kalan_kurum_bildirilir(self):
        L = [(f"WEF says jobs {i}", f"K{i}", f"l{i}") for i in range(5)]
        self.assertEqual(denetim.kurum_eksikleri(L, ["OECD raises forecast"])[0][:2], ("Dünya Ekonomik Forumu", 5))
        self.assertEqual(denetim.kurum_eksikleri(L, ["WEF: jobs report"]), [])
        cok = [(f"WEF says jobs {i}", f"K{i}", f"l{i}") for i in range(25)]
        self.assertEqual(len(denetim.kurum_eksikleri(cok, ["WEF: jobs report"])), 1)  # 25 kaynağa tek haber yetmez
