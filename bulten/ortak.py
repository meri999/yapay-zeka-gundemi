"""Başlık karşılaştırma: aynı olayı anlatan haberler tek olaydır."""
import re

import pandas as pd


def tr_lower(s: str) -> str:
    return (s or "").replace("İ", "i").replace("I", "ı").lower()


_DURAK = set("için gibi daha çok kadar sonra önce ancak ama olan oldu olarak nasıl neden dakika son flaş".split())


def _kelimeler(t: str) -> set:
    return {w for w in re.findall(r"\w{4,}", tr_lower(t)) if w not in _DURAK}


def olaylar(d: pd.DataFrame) -> list[dict]:
    """Benzer başlıkları kümeler; olayın başlığı en yeni haberinkidir."""
    kumeler = []
    indeks: dict = {}  # kelime -> o kelimeyi içeren kümelerin sırası; ortak kelimesi olmayan küme zaten eşleşemez
    for r in d.sort_values("published", ascending=False).itertuples():
        k = _kelimeler(r.title)
        if not k:
            continue
        for i in sorted({i for w in k for i in indeks.get(w, ())}):  # küme sırası korunur: ilk uyan küme alınır
            c = kumeler[i]
            ortak = len(k & c["k"])
            if ortak >= 3 and ortak / min(len(k), len(c["k"])) >= 0.6 or ortak / len(k | c["k"]) >= 0.45:
                c["uye"].append(r)  # anahtar büyütülmez: zincirleme birleşme olmasın
                break
        else:
            kumeler.append({"k": k, "uye": [r]})
            for w in k:
                indeks.setdefault(w, []).append(len(kumeler) - 1)
    return [{"baslik": c["uye"][0].title, "link": c["uye"][0].link, "tarih": c["uye"][0].published,
             "linkler": [x.link for x in c["uye"]], "kaynaklar": list(dict.fromkeys(x.source for x in c["uye"]))} for c in kumeler]
