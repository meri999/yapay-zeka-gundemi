"""Haberlerin kısa Türkçe açıklaması. `data/aciklama.json`: {özgün başlık: açıklama}.

Açıklamayı ajan, haberin özetini okuyup kendi cümleleriyle yazar; program metin üretmez, açıklaması olmayan haber yalnız başlığıyla görünür.
Bekleyenleri, bulunabilen özetleriyle listelemek için: python -m bulten.aciklama 2026-12-2 [bölüm başına sayı]"""
import re
import sys
from concurrent.futures import ThreadPoolExecutor

import feedparser
import requests

from . import ceviri
from .config import VERI

YOL = VERI / "aciklama.json"
UA = {"User-Agent": "Mozilla/5.0 (compatible; yapay-zeka-gundemi/0.1)"}


def yukle() -> dict[str, str]:
    return ceviri.yukle(YOL)


def ekle(yeni: dict[str, str]) -> int:
    return ceviri.ekle(yeni, YOL)


def _sozcukler(s: str) -> set:
    return set(re.findall(r"\w{4,}", s.lower()))


def ozet_bul(baslik: str, dil: str = "en") -> str:
    """Başlığı tutan haberin yayındaki özeti; bulunamazsa boş."""
    try:
        r = requests.get("https://www.bing.com/news/search", headers=UA, timeout=15,
                         params={"q": baslik, "format": "rss", "setlang": dil, "cc": "TR" if dil == "tr" else "US"})
        r.raise_for_status()
    except requests.RequestException:
        return ""
    a = _sozcukler(baslik)
    for e in feedparser.parse(r.content).entries[:6]:
        if len(a & _sozcukler(e.get("title", ""))) >= max(3, len(a) * 0.5):
            return re.sub(r"<[^>]+>", "", e.get("summary", "")).strip()
    return ""


if __name__ == "__main__":
    from . import adaylar, depo
    depo.ac()
    kac, sayi, bekleyen = int(sys.argv[2]) if len(sys.argv) > 2 else 10, {}, []
    for h in adaylar.adaylar(sys.argv[1]):
        if not h["cevrildi"]:
            continue
        sayi[h["bolum"]] = sayi.get(h["bolum"], 0) + 1
        if not h["aciklama"] and sayi[h["bolum"]] <= kac:
            bekleyen.append(h)
    with ThreadPoolExecutor(4) as havuz:
        ozetler = havuz.map(lambda h: ozet_bul(h["asil_baslik"] or h["baslik"], "en" if h["asil_baslik"] else "tr"), bekleyen)
        for h, o in zip(bekleyen, ozetler):
            print(h["bolum"], h["asil_baslik"] or h["baslik"], o or "-", sep="\t")
