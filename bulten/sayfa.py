"""Yayımlanacak site: `site/` dosyaları, dönem verileri (veri/*.json) ve Word taslakları (word/*.docx)."""
import hashlib
import json
import re
import shutil
from datetime import date, datetime, timezone
from pathlib import Path

from . import aciklama, adaylar, baglanti, ceviri, onem, rapor, word
from .config import DEPO, KOK, VERI

BOLUM_BASINA = 150  # tarayıcıya gönderilen en çok haber; önem sırasıyla
ISLENEN = VERI / "islenen.json"  # işlenen değişiklik paketleri: {paket: ileti}


def _haber(h: dict, raporda: dict) -> dict:
    baslik = re.sub(r"\b([Yy]apay [Zz])ek[aâ]", r"\1ekâ", h["baslik"])  # TDK yazımı
    return {"id": rapor.kimlik(h["link"]), "baslik": baslik, "link": h["link"], "kaynak": h["kaynak"],
            "tarih": adaylar._gun(h["tarih"]).isoformat() if h["tarih"] else "", "bolum": h["bolum"],
            "konu": onem.konu(baslik, "modeller" if h.get("model") else h["bolum"]), "yayin": bool(h.get("yayin")),
            "metin": h.get("aciklama", ""), "asil_baslik": h.get("asil_baslik", ""),
            "madde": next((raporda[k] for k in map(rapor.kimlik, h["linkler"]) if k in raporda), "")}


def baglantilar(donem: str, raporda: dict) -> list[dict]:
    """Asistanların eklediği haberler."""
    ceviriler, aciklamalar = ceviri.yukle(), aciklama.yukle()
    out = []
    for b in baglanti.yukle(*rapor.aralik(donem), donem):
        asil = b["baslik"] if b["baslik"] in ceviriler else ""
        h = {**b, "baslik": ceviriler.get(b["baslik"], b["baslik"]), "asil_baslik": asil, "linkler": [b["link"]],
             "bolum": b["bolum"] if b["bolum"] in rapor.BOLUMLER else rapor.bolum_oner(b["baslik"], ""), "aciklama": aciklamalar.get(b["baslik"], "")}
        out.append({**_haber(h, raporda), "ekleyen": b["ekleyen"] or "",
                    "bekliyor": bool(b["baslik"]) and not asil and not adaylar._TURKCE.search(b["baslik"])})
    return out


def donem_verisi(donem: str, haberler: list[dict]) -> dict:
    veri = rapor.yukle(donem)
    maddeler = [{**m, "kaynak": re.sub(r" ve \d+ kaynak daha$", "", m["kaynak"]), "konu": onem.konu(m["baslik"], "modeller" if m["bolum"] == "kisa_sirketler" and rapor.model_haberi(m["baslik"]) else m["bolum"])} for m in veri["maddeler"]]
    raporda = {rapor.kimlik(m["link"]): m["id"] for m in maddeler}
    say, liste = {}, []
    for h in haberler:
        if h["cevrildi"] and say.get(h["bolum"], 0) < BOLUM_BASINA:
            say[h["bolum"]] = say.get(h["bolum"], 0) + 1
            liste.append(_haber(h, raporda))
    return {"donem": donem, "ad": rapor.donem_adi(donem), "ozet": veri.get("ozet", ""), "gostergeler": veri.get("gostergeler") or [{} for _ in range(5)], "maddeler": maddeler,
            "baglantilar": baglantilar(donem, raporda), "haberler": liste, "ceviri_bekleyen": sum(not h["cevrildi"] for h in haberler)}


def uret(cikti: Path, bugun: date | None = None, aday=None) -> None:
    """`aday`: dönemin haberlerini veren işlev; aynı çalışmada iki kez hesaplanmasın diye dışarıdan verilebilir."""
    aday = aday or adaylar.adaylar
    if cikti.exists():
        shutil.rmtree(cikti)
    shutil.copytree(KOK / "site", cikti)
    surum = hashlib.sha1((KOK / "site" / "sayfa.js").read_bytes() + (KOK / "site" / "stil.css").read_bytes()).hexdigest()[:10]
    html = (cikti / "index.html").read_text(encoding="utf-8")
    for ad in ("sayfa.js", "stil.css"):  # tarayıcının sakladığı eski kod yeni veriyle çalışmasın
        html = html.replace(f'"{ad}"', f'"{ad}?{surum}"')
    (cikti / "index.html").write_text(html, encoding="utf-8")
    (cikti / "veri").mkdir()
    (cikti / "word").mkdir()
    donemler = rapor.donemler(bugun or date.today())
    yaz = lambda ad, v: (cikti / "veri" / ad).write_text(json.dumps(v, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    for d in donemler:
        v = donem_verisi(d, aday(d))
        yaz(f"{d}.json", v)
        (cikti / "word" / f"{d}_yapay-zeka-gundemi_taslak.docx").write_bytes(word.docx_uret(d, v["maddeler"], v["ozet"], v["gostergeler"]))
    yaz("index.json", {"depo": DEPO, "surum": surum, "uretildi": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                       "donemler": [{"id": d, "ad": rapor.donem_adi(d)} for d in donemler], "bolumler": rapor.BOLUMLER,
                       "islenen": json.loads(ISLENEN.read_text(encoding="utf-8")) if ISLENEN.exists() else {}})
