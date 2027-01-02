"""Dönemin seçilmiş haberleri. `data/secim.json`: {dönem: [{"bolum", "baslik" (özgün), isteğe bağlı "link", "kaynak", "tarih"}]}.

Program adayları daraltır, ajan niteliğe göre seçer; sayfada yalnız seçilenler görünür. Seçim yapılmamış dönemde her
bölümün önem sırasındaki ilk haberleri gösterilir. `link`, `kaynak` ve `tarih` daha kurumsal bir kaynak bulunduğunda yazılır.
Seçilecek adaylar: python -m bulten.secim 2026-12"""
import json
import re
import sys

from .config import VERI

YOL = VERI / "secim.json"
SILINEN = VERI / "silinen.json"  # sayfada "Sil" denen haberler: {dönem: [kimlik]}; haberin kendisi veride kalır
SINIR = {"basliklar": 20, "haberler": 20}  # sayfadaki en çok haber
KISA_SINIR = 16  # 05'in her alt başlığında
HAVUZ, HAVUZ_TURKCE = 120, 30  # ajanın okuyacağı aday: bölüm başına ilk 120 ve ardından gelen, birden çok kaynaklı 30 Türkçe haber


def sinir(bolum: str) -> int:
    return SINIR.get(bolum, KISA_SINIR)


def yukle(yol=None) -> dict[str, list[dict]]:
    yol = yol or YOL
    return json.loads(yol.read_text(encoding="utf-8")) if yol.exists() else {}


def isaretle(liste: list[dict], secim: list[dict]) -> None:
    """Seçilen adaya sırasını (`secim`), bölümünü ve varsa daha kurumsal kaynağını yazar. Başlık, olayın herhangi bir
    haberinin başlığı olabilir: temsilci haber değişse de seçim kaybolmaz."""
    yer = {}
    for h in liste:
        for b in h["basliklar"]:
            yer.setdefault(b, h)
    for i, s in enumerate(secim):
        h = yer.get(s["baslik"])
        if h is None or "secim" in h:
            continue
        h |= {"secim": i, "bolum": s["bolum"], **{a: s[a] for a in ("link", "kaynak", "tarih") if s.get(a)}}
        if h["link"] not in h["linkler"]:
            h["linkler"] = h["linkler"] + [h["link"]]


def secilen(liste: list[dict]) -> list[dict]:
    return sorted((h for h in liste if "secim" in h), key=lambda h: h["secim"])


def silinen(donem: str) -> set[str]:
    return set(json.loads(SILINEN.read_text(encoding="utf-8")).get(donem, [])) if SILINEN.exists() else set()


def sil(donem: str, kimlik: str, geri: bool = False) -> None:
    """Haberi sayfadaki listeden kaldırır; `geri` listeye döndürür."""
    if not re.fullmatch(r"[0-9a-f]{10}", kimlik):
        raise ValueError("Haber bulunamadı.")
    veri = json.loads(SILINEN.read_text(encoding="utf-8")) if SILINEN.exists() else {}
    veri[donem] = sorted(silinen(donem) - {kimlik} if geri else silinen(donem) | {kimlik})
    SILINEN.write_text(json.dumps(veri, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")


def gorunen(liste: list[dict], gizli=lambda h: False) -> list[dict]:
    """Sayfadaki haberler: seçim varsa seçilenler, yoksa her bölümün ilk haberleri. Çevrilmemiş ve silinmiş (`gizli`) haber görünmez."""
    out, say = [], {}
    for h in secilen(liste) or liste:
        if h["cevrildi"] and not gizli(h) and say.get(h["bolum"], 0) < sinir(h["bolum"]):
            say[h["bolum"]] = say.get(h["bolum"], 0) + 1
            out.append(h)
    return out


def havuz(liste: list[dict]) -> list[dict]:
    """Ajanın okuyacağı adaylar. Türkçe haberler az kaynakla çıktığı için ayrıca yer alır."""
    out, say, tr = [], {}, {}
    for h in liste:
        b = h["bolum"]
        if "secim" in h or say.get(b, 0) < HAVUZ:
            say[b] = say.get(b, 0) + ("secim" not in h)
            out.append(h)
        elif h.get("turkce") and len(h["kaynaklar"]) > 1 and tr.get(b, 0) < HAVUZ_TURKCE:
            tr[b] = tr.get(b, 0) + 1
            out.append(h)
    return out


def kaydet(donem: str, secim: list[dict], liste: list[dict], yol=None) -> int:
    """Dönemin seçimini denetleyip yazar; hata varsa hiçbir şey yazmaz. `liste`: dönemin adayları."""
    from . import rapor
    rapor.aralik(donem)
    bilinen, hata, say = {b: i for i, h in enumerate(liste) for b in h["basliklar"]}, [], {}
    gorulen = set()
    secim = [{**s, "bolum": rapor.bolum_oner(s.get("baslik", ""))} if s.get("bolum") in rapor.ESKI_BOLUMLER else s for s in secim]  # kalkan alt başlık adı
    for s in secim:
        b = s.get("baslik", "")
        if s.get("bolum") not in rapor.BOLUMLER:
            hata.append(f"bilinmeyen bölüm: {s.get('bolum')}")
        elif b not in bilinen:
            hata.append(f"adaylarda yok: {b[:80]}")
        elif bilinen[b] in gorulen:
            hata.append(f"aynı olay iki kez: {b[:80]}")
        if s.get("link") and not re.match(r"https?://\S+$", s["link"]) or s.get("tarih") and not re.fullmatch(r"\d{4}-\d\d-\d\d", s["tarih"]):
            hata.append(f"adres ya da tarih bozuk: {b[:80]}")
        gorulen.add(bilinen.get(b))
        say[s.get("bolum")] = say.get(s.get("bolum"), 0) + 1
    hata += [f"{b}: {n} haber; en çok {sinir(b)}" for b, n in say.items() if b in rapor.BOLUMLER and n > sinir(b)]
    if hata or not secim:
        raise ValueError("; ".join(hata) or "seçim boş")
    yol = yol or YOL
    veri = yukle(yol) | {donem: [{a: s[a] for a in ("bolum", "baslik", "link", "kaynak", "tarih") if s.get(a)} for s in secim]}
    gecici = yol.with_suffix(".tmp")
    gecici.write_text(json.dumps(dict(sorted(veri.items())), ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    gecici.replace(yol)
    return len(secim)


if __name__ == "__main__":
    from . import adaylar, depo
    depo.ac()
    L = havuz(adaylar.adaylar(sys.argv[1]))
    for h in L:
        print(h["bolum"], "seçili" if "secim" in h else "-", str(h["tarih"])[:10], f"{h['kaynak']} x{len(h['kaynaklar'])}",
              h["asil_baslik"] or h["baslik"], sep="\t")
    print(f"Aday: {len(L)}")
