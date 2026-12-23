"""Haberlerin Türkçe özeti. `data/aciklama.json`: {özgün başlık: özet}.

Özeti ajan, haberin metnini okuyup kendi cümleleriyle yazar; program metin üretmez, özeti olmayan haber yalnız başlığıyla görünür.
Ölçü, Kasım 2026 raporudur: 04'te 40-65, öteki bölümlerde 20-40 sözcük; kim ne yaptı, somut rakam ya da kapsam, tarih ya da çekince.
Bekleyenleri ve ölçüye uymayanları, haber metniyle listelemek için: python -m bulten.aciklama 2026-12-2 [bölüm başına sayı]
Bütün özetleri denetlemek için: python -m bulten.aciklama denetle <dönem>"""
import html
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import parse_qs, urlsplit

import feedparser
import requests

from . import ceviri
from .config import VERI

YOL = VERI / "aciklama.json"
METINLER = VERI.parent / ".onbellek" / "metin.json"  # haber metinleri yayımlanmaz, yalnız bu bilgisayarda durur
UA = {"User-Agent": "Mozilla/5.0 (compatible; yapay-zeka-gundemi/0.1)"}
OLCU = {"haberler": (40, 65)}
KISA = (20, 40)


def yukle() -> dict[str, str]:
    return ceviri.yukle(YOL)


def ekle(yeni: dict[str, str]) -> int:
    return ceviri.ekle(yeni, YOL)


def _sozcukler(s: str) -> set:
    return set(re.findall(r"\w{4,}", s.lower()))


def govde(sayfa: str, sinir: int = 1800) -> str:
    """Haber sayfasının ilk paragrafları; menü ve kısa satırlar atılır."""
    sayfa = re.sub(r"(?is)<(script|style|nav|footer|aside|form|noscript)\b.*?</\1>", " ", sayfa)
    out, n, gorulen = [], 0, set()
    for p in re.findall(r"(?is)<p\b[^>]*>(.*?)</p>", sayfa):
        t = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", p)).split())
        if len(t.split()) < 10 or t in gorulen or re.search(r"cookie|subscribe|newsletter|çerez|abone ol|all rights reserved", t, re.I):
            continue
        gorulen.add(t)
        out.append(t)
        n += len(t)
        if n >= sinir:
            break
    return "\n".join(out)[:sinir + 400]


def _bing(baslik: str, dil: str) -> list[tuple[str, str]]:
    """Başlığı tutan haberler: (gerçek adres, özet)."""
    r = requests.get("https://www.bing.com/news/search", headers=UA, timeout=15,
                     params={"q": baslik, "format": "rss", "setlang": dil, "cc": "TR" if dil == "tr" else "US"})
    r.raise_for_status()
    a, out = _sozcukler(baslik), []
    for e in feedparser.parse(r.content).entries[:8]:
        if len(a & _sozcukler(e.get("title", ""))) >= max(3, len(a) * 0.5):
            u = e.get("link", "")
            out.append((parse_qs(urlsplit(u).query).get("url", [u])[0], re.sub(r"<[^>]+>", "", e.get("summary", "")).strip()))
    return out


def kaynak_metni(baslik: str, dil: str = "en", link: str = "") -> str:
    """Haberin okunabilen metni; sayfa açılmazsa arama özeti, o da yoksa boş."""
    try:
        aday = _bing(baslik, dil)
    except requests.RequestException:
        aday = []
    adresler = ([link] if link and "news.google.com" not in link else []) + [u for u, _ in aday]
    for u in adresler[:3]:
        try:
            r = requests.get(u, headers=UA, timeout=12)
            r.raise_for_status()
            t = govde(r.content.decode(r.encoding if r.encoding and r.encoding.lower() != "iso-8859-1" else "utf-8", "replace"))
        except (requests.RequestException, LookupError):
            continue
        if len(t.split()) >= 60 and _sozcukler(baslik) & _sozcukler(t):
            return t
    return next((o for _, o in aday if o), "")


# Türkçe denetimi: (kural, desen)
_KURALLAR = [
    ("TDK: yapay zekâ şapkalı yazılır", r"\b[Yy]apay [Zz]eka(?!â)"), ("TDK: hâl şapkalı yazılır", r"\b[Hh]al(?:e|de|inde|ine|i)\b"),
    ("yüzde işareti öne yazılır", r"\d\s?%|\byüzde \d"), ("ondalık virgülle yazılır", r"%\d+\.\d{1,2}\b|\b\d+\.\d{1,2} (?:milyon|milyar|trilyon|puan)"),
    ("uzun çizgi kullanılmaz", r"—"), ("resmî yazı eki", r"\w+m[ae]kt[ae]d[ıi]r"),
    ("çeviri kokan kalıp", r"\b(?:neticesinde|gerçekleştirildi|gerçekleştirdi|bağlamında|söz konusu|tarafından yapıl\w+)\b"),
    ("abartılı dil", r"\b(?:çığır açan|devrim niteliğinde|şok|alarm veriyor|çarpıcı|dev adım)\b"),
    ("İngilizce kalmış sözcük", r"\b(?:the|and|with|report|launch|chatbot)\b"),
]


def denetle(metin: str, bolum: str, kaynak: str = "") -> list[str]:
    """Özetin ölçü, Türkçe ve rakam sorunları; `kaynak` verilirse rakamların orada geçtiğine bakılır."""
    n, (az, cok) = len(metin.split()), OLCU.get(bolum, KISA)
    out = [f"{n} sözcük; {az}-{cok} olmalı"] if not az <= n <= cok else []
    out += [ad for ad, d in _KURALLAR if re.search(d, metin)]
    cumleler = [c for c in re.split(r"(?<=[.!?])\s+(?=[A-ZÇĞİÖŞÜ\"“])", metin) if c]
    out += ["35 sözcüğü aşan cümle"] * any(len(c.split()) > 35 for c in cumleler)
    out += ["cümle noktayla bitmiyor"] * (not re.search(r"[.!?][\"”)]?$", metin))
    if kaynak:
        sade = lambda s: {re.sub(r"[.,]", "", x) for x in re.findall(r"\d+(?:[.,]\d+)*", s)}
        eksik = sade(metin) - sade(kaynak)
        out += [f"kaynak metninde geçmeyen rakam: {', '.join(sorted(eksik))}"] if eksik else []
    return out


def _metinler() -> dict:
    return json.loads(METINLER.read_text(encoding="utf-8")) if METINLER.exists() else {}


def metinleri_al(haberler: list[dict]) -> dict[str, str]:
    """Haberlerin metinleri; bir kez alınan metin saklanır."""
    M = _metinler()
    yeni = [h for h in haberler if not M.get(h["asil_baslik"] or h["baslik"])]
    with ThreadPoolExecutor(6) as havuz:
        for h, t in zip(yeni, havuz.map(lambda h: kaynak_metni(h["asil_baslik"] or h["baslik"], "en" if h["asil_baslik"] else "tr", h["link"]), yeni)):
            M[h["asil_baslik"] or h["baslik"]] = t
    METINLER.parent.mkdir(exist_ok=True)
    METINLER.write_text(json.dumps(M, ensure_ascii=False), encoding="utf-8")
    return M


if __name__ == "__main__":
    from . import adaylar, depo, secim
    depo.ac()
    if sys.argv[1] == "denetle":
        M, sorun = _metinler(), 0
        for h in secim.gorunen(adaylar.adaylar(sys.argv[2])):
            if h["cevrildi"] and h["aciklama"]:
                s = denetle(h["aciklama"], h["bolum"], M.get(h["asil_baslik"] or h["baslik"], ""))
                sorun += bool(s)
                if s:
                    print(h["bolum"], h["baslik"][:70], "; ".join(s), sep="\t")
        print(f"Sorunlu özet: {sorun}")
    else:
        kac, sayi, bekleyen = int(sys.argv[2]) if len(sys.argv) > 2 else 10, {}, []
        for h in secim.gorunen(adaylar.adaylar(sys.argv[1])):
            if not h["cevrildi"]:
                continue
            sayi[h["bolum"]] = sayi.get(h["bolum"], 0) + 1
            if sayi[h["bolum"]] <= kac and (not h["aciklama"] or denetle(h["aciklama"], h["bolum"])):
                bekleyen.append(h)
        M = metinleri_al(bekleyen)
        for h in bekleyen:
            b = h["asil_baslik"] or h["baslik"]
            print(f"### {h['bolum']} | {b} | {h['kaynak']}\n{M.get(b) or '-'}\n")
