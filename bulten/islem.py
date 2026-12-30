"""Sayfadan gelen değişiklikler. Sayfa, değişiklikleri GitHub'da bir kayıt (issue) olarak açar; burada denetlenip işlenir.

Kayıt metni dışarıdan gelen veridir: yalnız depo sahibinin ve ortaklarının kaydı alınır, yalnız aşağıdaki işlemler uygulanır."""
import json
import re
from datetime import date

from . import adaylar, baglanti, rapor, secim
from .sayfa import ISLENEN

YETKILI = {"OWNER", "MEMBER", "COLLABORATOR"}
BASLIK = "Rapor güncellemesi"
EN_COK = 60


def coz(metin: str) -> dict:
    """Kayıt metnindeki JSON paketi: {"paket": "...", "islemler": [...]}."""
    m = re.search(r"```json\s*(.+?)\s*```", metin or "", re.S)
    if not m or len(m[1]) > 60_000:
        raise ValueError("Kayıtta değişiklik bulunamadı.")
    try:
        v = json.loads(m[1])
    except (ValueError, RecursionError) as e:
        raise ValueError("Kayıt okunamadı.") from e
    if (not isinstance(v, dict) or not re.fullmatch(r"[a-z0-9]{6,20}", str(v.get("paket", ""))) or not isinstance(v.get("islemler"), list)
            or not all(isinstance(i, dict) for i in v["islemler"])):
        raise ValueError("Kayıt okunamadı.")
    if len(v["islemler"]) > EN_COK:
        raise ValueError(f"Bir kayıtta en çok {EN_COK} değişiklik işlenir.")
    return v


def _haber_bul(donem: str, kimlik: str, aday) -> dict:
    for b in baglanti.yukle(*rapor.aralik(donem), donem):
        if rapor.kimlik(b["link"]) == kimlik:
            from .sayfa import baglantilar
            h = next(x for x in baglantilar(donem, {}) if x["id"] == kimlik)
            return {**h, "aciklama": h["metin"]}
    h = next((h for h in aday(donem) if h["cevrildi"] and kimlik in map(rapor.kimlik, h["linkler"])), None)
    if h is None:
        raise KeyError(kimlik)
    return h


def _eski_donem(d: str) -> str:
    """15 günlük dönemden kalan değişiklik: ayın ilk yarısı önceki ayın 15'inde başlayan dönemdedir."""
    e = re.fullmatch(r"(\d{4}-(?:0[1-9]|1[0-2]))-([12])", d)
    return rapor.donem_bul(date.fromisoformat(f"{e[1]}-{'01' if e[2] == '1' else '15'}")) if e else d


def _haberin_donemi(donem: str, kimlik: str, aday) -> str:
    """Haber başka bir dönemdeyse (dönem sınırı değişmeden önce seçilmişse) o dönem."""
    for d in dict.fromkeys([donem, *rapor.donemler(date.today())]):
        try:
            _haber_bul(d, kimlik, aday)
            return d
        except KeyError:
            pass
    raise KeyError(kimlik)


def _uygula(i: dict, aday) -> str:
    m = lambda a, n=300: str(i.get(a) or "")[:n]
    ad, donem = m("i"), _eski_donem(m("d"))
    if donem not in rapor.donemler(date.today()):
        raise ValueError("Dönem bulunamadı.")
    if ad == "ekle":
        donem = _haberin_donemi(donem, m("h"), aday)
        h = _haber_bul(donem, m("h"), aday)
        if not h["baslik"] or not h["tarih"]:
            raise ValueError("Başlığı ya da tarihi eksik haber rapora eklenemez.")
        yeni = rapor.ekle(donem, h["baslik"], h["link"], h["kaynak"], adaylar._gun(h["tarih"]).isoformat(), m("b"),
                          asil_baslik=h.get("asil_baslik", ""), metin=h.get("aciklama", ""))
        return "" if yeni else "Bu haber zaten raporda."
    if ad == "cikar":
        rapor.cikar(donem, m("h"))
    elif ad == "tasi":
        rapor.tasi(donem, m("h"), -1 if i.get("y") == -1 else 1)
    elif ad == "bolum":
        rapor.guncelle(donem, m("h"), bolum=m("b"))
    elif ad == "not":
        rapor.guncelle(donem, m("h"), notu=m("n", 1000))
    elif ad == "yaz":
        rapor.yaz(donem, m("h"), m("a"), m("n", 5000), ek=i.get("ek") is True)
    elif ad == "baglanti":
        s = baglanti.ekle(m("u", 8000), m("e", 60), donem, bolum=m("b"))
        L = [f"{s['vardi']} bağlantı daha önce eklenmiş." if s["vardi"] else "",
             f"Tarihine göre başka döneme yazılan haber var: {', '.join(s['baska_donem'])}." if s["baska_donem"] else "",
             f"{s['eksik']} haberin başlığı ya da tarihi okunamadı." if s["eksik"] else "",
             "Geçerli bir bağlantı bulunamadı." if not s["eklendi"] and not s["vardi"] else ""]
        return " ".join(filter(None, L))
    elif ad in ("haber_sil", "haber_geri"):
        secim.sil(donem, m("h"), geri=ad == "haber_geri")
    elif ad in ("tamamla", "baglanti_sil"):
        link = next((b["link"] for b in baglanti.yukle(*rapor.aralik(donem), donem) if rapor.kimlik(b["link"]) == m("h")), None)
        if link is None:
            raise KeyError(m("h"))
        if ad == "baglanti_sil":
            baglanti.sil(link)
        else:
            baglanti.tamamla(link, baslik=m("baslik") or None, tarih=m("tarih") or None)
    else:
        raise ValueError("Bilinmeyen değişiklik.")
    return ""


def isle(metin: str, aday) -> str:
    """Kaydı işler, sonucu tek cümlelik iletiyle döndürür. Aynı paket ikinci kez işlenmez."""
    v = coz(metin)
    islenen = json.loads(ISLENEN.read_text(encoding="utf-8")) if ISLENEN.exists() else {}
    if v["paket"] in islenen:
        return "Bu değişiklikler daha önce işlenmiş."
    iletiler, tamam = [], 0
    for i in v["islemler"]:
        try:
            ileti = _uygula(i, aday)
            tamam += 1
        except KeyError:
            ileti = "Haber bulunamadı."
        except (ValueError, OSError, rapor.SecimDosyasiBozuk) as e:
            ileti = str(e)
        iletiler.append(ileti)
    sonuc = " ".join([f"{tamam} değişiklik işlendi.", *dict.fromkeys(filter(None, iletiler))])
    islenen[v["paket"]] = sonuc
    ISLENEN.write_text(json.dumps(dict(list(islenen.items())[-200:]), ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    return sonuc
