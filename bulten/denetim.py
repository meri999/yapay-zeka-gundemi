"""Eksik denetimi: çok kaynakta geçen ama sayfada görünmeyen konular ve çeviri bekleyen önemli haberler.

python -m bulten.denetim 2026-12 [bölüm başına sayı]"""
import re
import sys

from . import adaylar, depo, dunya, rapor, sayfa

KAYNAK = 5  # en az bu kadar ayrı kaynak
_AD = re.compile(r"\b[A-Z][\w’'&-]*(?:\s+(?:of|the|for|on|and|in)(?=\s+[A-Z0-9])|\s+[A-Z0-9][\w’'&-]*)+")
_BELGE = re.compile(r"\b(report|survey|index|outlook|study)\b", re.I)

_KURUMLAR = {"Dünya Ekonomik Forumu": r"\bWEF\b|World Economic Forum|Dünya Ekonomik Forumu", "OECD": r"\bOECD\b", "ILO": r"\bILO\b|International Labou?r Organi[sz]ation",
             "UNESCO": r"\bU(?:NESCO|nesco)\b", "UNICEF": r"\bU(?:NICEF|nicef)\b", "IMF": r"\bIMF\b", "Dünya Bankası": r"World Bank|Dünya Bankası",
             "Dünya Sağlık Örgütü": r"\bWHO\b|World Health Organi[sz]ation", "Avrupa Merkez Bankası": r"\bECB\b", "Stanford": r"\bStanford\b",
             "Pew": r"\bPew\b", "McKinsey": r"\bMcKinsey\b", "Gartner": r"\bGartner\b", "Microsoft raporu": r"\bMicrosoft (?:report|study|survey)\b"}


def kurum_eksikleri(kayitlar: list[tuple[str, str, str]], gorunen_basliklar: list[str]) -> list[tuple[str, int, str]]:
    """En az `KAYNAK` kaynakta adı geçen ama sayfada hiç ya da kaynak sayısının onda birinden az haberi olan kurumlar."""
    out = []
    for ad, d in _KURUMLAR.items():
        L = [(b, k) for b, k, _ in kayitlar if re.search(d, b)]
        n = len({k for _, k in L})
        if n >= KAYNAK and sum(bool(re.search(d, b)) for b in gorunen_basliklar) * 10 < n:
            out.append((ad, n, next((b for b, _ in L if _BELGE.search(b)), L[0][0])))
    return out


def _oklar(baslik: str) -> set[str]:
    """Başlıktaki özel adlardan üç sözcüklük parçalar: "Future of Jobs"."""
    out = set()
    for m in _AD.finditer(baslik):
        w = m[0].split()
        out |= {" ".join(w[i:i + 3]) for i in range(len(w) - 2)}
    return out


def eksikler(kayitlar: list[tuple[str, str, str]], gorunen: set[str], gorunen_basliklar: list[str]) -> list[tuple[str, int, str]]:
    """`kayitlar`: (başlık, kaynak, bağlantı). Bir rapor ya da araştırmanın adı en az `KAYNAK` kaynakta geçiyor ve
    haberlerinin yarısından azı görünüyorsa döner: (ad, kaynak sayısı, örnek başlık)."""
    ad = {}
    for b, k, l in kayitlar:
        for o in _oklar(b):
            ad.setdefault(o, []).append((b, k, l))
    out, kullanilan = [], set()
    for o, L in sorted(ad.items(), key=lambda x: (-len({k for _, k, _ in x[1]}), x[0])):
        n = len({k for _, k, _ in L})
        if n < KAYNAK or not any(_BELGE.search(b) for b, _, _ in L) or sum(l in gorunen for _, _, l in L) * 2 >= len(L):
            continue
        if any(o in b for b in gorunen_basliklar) or {l for _, _, l in L} <= kullanilan:
            continue
        kullanilan |= {l for _, _, l in L}
        out.append((o, n, next(b for b, _, _ in L if _BELGE.search(b))))
    return out


if __name__ == "__main__":
    donem, sinir = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 10
    depo.ac()
    liste = adaylar.adaylar(donem)
    v = sayfa.donem_verisi(donem, liste)
    gosterilen = {h["link"] for h in v["haberler"] + v["silinenler"]}  # kullanıcının sildiği haber eksik sayılmaz
    acik = [h for h in liste if h["link"] in gosterilen]
    df = dunya.yukle(*rapor.aralik(donem), dunya.DB)
    kayitlar, basliklar = [(r.title, r.source, r.link) for r in df.itertuples()], [h["asil_baslik"] or h["baslik"] for h in acik]
    E = kurum_eksikleri(kayitlar, basliklar) + eksikler(kayitlar, {l for h in acik for l in h["linkler"]}, basliklar)
    print(f"Çok kaynakta geçip sayfada olmayan kurum ya da rapor: {len(E)}")
    for o, n, b in E:
        print(f"  {n} kaynak\t{o}\t{b}")
    sayi, bekleyen = {}, []
    for h in liste:
        sayi[h["bolum"]] = sayi.get(h["bolum"], 0) + 1
        if not h["cevrildi"] and sayi[h["bolum"]] <= sinir:
            bekleyen.append(h)
    print(f"Çeviri bekleyen önemli haber: {len(bekleyen)}")
    for h in bekleyen:
        print(f"  {h['bolum']}\t{h['kaynak']}\t{h['baslik']}")
