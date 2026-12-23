"""Yapay Zekâ Raporu: başlıkların Türkçesi. `data/ceviri.json`: {özgün başlık: Türkçe başlık}.

Çeviriyi ajan yazar, program üretmez; çevrilmemiş başlık sayfada görünmez, sayısı bildirilir.
Bekleyenleri önem sırasıyla listelemek için: python -m bulten.ceviri 2026-12-2 [bölüm başına sayı]"""
import json
import sys

from .config import VERI

YOL = VERI / "ceviri.json"


def yukle(yol=None) -> dict[str, str]:
    yol = yol or YOL
    return json.loads(yol.read_text(encoding="utf-8")) if yol.exists() else {}


def ekle(yeni: dict[str, str], yol=None) -> int:
    """Çevirileri dosyaya katar; boş çeviri alınmaz. Dosyadaki toplam çeviri sayısını döndürür."""
    yol = yol or YOL
    veri = yukle(yol) | {a.strip(): t.strip() for a, t in yeni.items() if a.strip() and t.strip()}
    gecici = yol.with_suffix(".tmp")
    gecici.write_text(json.dumps(dict(sorted(veri.items())), ensure_ascii=False, indent=1), encoding="utf-8")
    gecici.replace(yol)
    return len(veri)


if __name__ == "__main__":
    from . import adaylar, baglanti, depo, rapor, secim
    depo.ac()
    sayi = {}
    L = adaylar.adaylar(sys.argv[1])
    for h in secim.secilen(L) or L:  # seçim yapıldıysa yalnız seçilenler
        sayi[h["bolum"]] = sayi.get(h["bolum"], 0) + 1
        if not h["cevrildi"] and sayi[h["bolum"]] <= (int(sys.argv[2]) if len(sys.argv) > 2 else 15):
            print(h["bolum"], h["baslik"], sep="\t")
    ceviri = yukle()
    for b in baglanti.yukle(*rapor.aralik(sys.argv[1]), sys.argv[1]):  # asistanların eklediği bağlantılar
        if b["baslik"] and b["baslik"] not in ceviri and not adaylar._TURKCE.search(b["baslik"]):
            print("baglanti", b["baslik"], sep="\t")
