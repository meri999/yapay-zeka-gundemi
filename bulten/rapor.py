"""Aylık "Dünyadan: Yapay Zekâ Gündemi" raporu için haber seçimi (data/rapor/YYYY-AA.json).

Sayfa yalnız "aday" ekler. Asıl kaynak açılıp kontrol edilince durum şu komutla değişir:
    python -m bulten.rapor dogrula <donem> <id> <asıl kaynak adresi> <yayının adı> <YYYY-AA-GG>
    python -m bulten.rapor metin <donem> <id> "<haber metni>"
    python -m bulten.rapor ozet <donem> "<dönem özeti>"
"""
import functools
import hashlib
import inspect
import json
import os
import re
import sqlite3
import sys
from contextlib import closing
from datetime import date, datetime
from pathlib import Path
from urllib.parse import urlsplit

from . import onem
from .config import VERI
from .ortak import tr_lower

KLASOR = VERI / "rapor"

ILK_DONEM = "2026-11"  # sayfadaki ilk dönem: 15 Kasım-14 Aralık 2026
AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]

GOSTERGELER = "Dünyadan göstergeler"  # 02, haber seçimiyle dolmaz
_KISA = "Kısa Kısa Gelişmeler"
BOLUMLER = {
    "haberler": {"no": "03", "ad": "Dönemin öne çıkan haberleri", "alt": "", "hedef": 8},
    "kisa_egitim": {"no": "04", "ad": _KISA, "alt": "Çocuk, aile ve eğitim", "hedef": None},
    "kisa_calisma": {"no": "04", "ad": _KISA, "alt": "Çalışma hayatı ve ekonomi", "hedef": None},
    "kisa_kultur": {"no": "04", "ad": _KISA, "alt": "Kültür, medya ve bilgi", "hedef": None},
    "kisa_hukuk": {"no": "04", "ad": _KISA, "alt": "Hukuk ve güvenlik", "hedef": None},
    "kisa_bilim": {"no": "04", "ad": _KISA, "alt": "Bilim, sağlık ve çevre", "hedef": None},
}
ESKI_BOLUMLER = {"basliklar", "modeller", "kisa_duzenleme", "kisa_toplum", "kisa_sirketler"}  # 2 Ocak 2027'de kalktı (yeni_bolum)

# 04'ün alt başlığı "haber kimin hayatına dokunuyor?" sorusuyla bulunur: yasa ve şirket haberi önce konusuna gider,
# genel nitelikte olan hukuk ve güvenlik haberi "Hukuk ve güvenlik"te kalır. İlk eşleşen kazanır; "konu:" onem.konu etiketidir.
_KATEGORI = [(b, set(filter(None, k.split("|"))), re.compile(r"(?<!\w)(?:" + d + ")")) for b, k, d in [
    ("kisa_bilim", "", r"scientist|protein|physic|mathemat|theorem|bilim insan|matemati|fizik|teorem|discover|keşfe|nobel|conjecture|sanısı|biyoloji|biolog"),
    ("kisa_egitim", "Eğitim|Çocuk ve güvenlik", r"parent|famil|youth|young people|teenage|aile|ebeveyn|gençler|genç kız|veliler|meb\b|milli eğitim|akademide"),
    ("kisa_calisma", "İşgücü", r"strike\b|unions?\b|nurses|grev|sendika|hemşire|meslek|iş gücü|işgücü|"
                     r"iş kay|işini kaybed|işveren|ihracatı"),
    ("kisa_kultur", "Kültür ve telif", r"copyright|telif|newspaper|news (?:site|outlet|publisher)|journalis|misinformation|disinformation|fake citation|films?\b|movie|"
                    r"hollywood|books?\b|gazete|haber site|basın|medya|içerik lisans|yanlış bilgi|dezenformasyon|uydurma (?:kaynak|atıf)|"
                    r"sinema|kitap|kitab|yazarlar|new york times|wikipedia|vikipedi"),
    ("kisa_bilim", "Sağlık", r"researchers|climate|carbon|emission|energy|electricity|water use|doctor|cancer|disease|iklim|karbon|enerji|elektrik|"
                   r"kanser|hastalık|doktor|hekim|tıp|tıbb"),
    ("kisa_hukuk", "Mahremiyet", r"regulat|laws?\b|lawmaker|legislat|ai act|court|lawsuit|sues?\b|bans?\b|senate|hack|cyber|breach|stolen|fraud|scam|"
                   r"deepfake|security|safety|police|military|yasa|düzenleme|yönetmelik|mahkeme|dava|kanun|komisyon|siber|saldırı|sızdır|"
                   r"çalındı|dolandır|güvenlik|güvenli|polis|askeri|askerî|savunma|şifre|meclis|kongre|tasarı|bildirge|insan hakları|human rights|parliament|congress"),
]]

# Haberin türü (model duyurusu, piyasa haberi, öteki): öne çıkan haber önerisinde kullanılır, bölüm adı değildir. İlk eşleşen kazanır
_ONERI = [(b, d and re.compile(r"(?<!\w)(?:" + d + ")")) for b, d in [
    ("modeller", r"yeni (?:yapay zek[aâ] )?model|new (?:ai )?model|modelini (?:tanıt|duyur|yayım)|"
                 r"(?:launch|release|unveil)\w* (?:\S+ ){0,3}model|"
                 r"(?:launch|release|unveil|introduc)\w* (?:\S+ ){0,2}(?:gpt|gemini|claude|fable|opus|sonnet|qwen|llama|grok|"
                 r"deepseek|mistral)\S*"),
    ("bilim", r"scientist|researchers|protein|physic|mathemat|theorem|bilim insan|matemati|fizik|teorem|"
                   r"discover|keşfe|nobel"),
    ("egitim", None),  # konu etiketi "Eğitim" olan haber (onem.konu)
    ("duzenleme", r"regulat|laws?\b|lawmaker|legislat|copyright|ai act|court|lawsuit|sues?\b|bans?\b|senate|"
                       r"yasa|düzenleme|yönetmelik|telif|mahkeme|dava|kanun|komisyon"),
    ("piyasa", r"halka arz|ipo\b|shares|stocks?\b|revenue|valuation|earnings|investors?|funding|acqui|ceo\b|"
                       r"hisse|gelir|yatırım|değerleme|borsa|nasdaq|milyar dolar"),
]]
_MODEL_EGITIMI = re.compile(
    r"model\w* eğit|eğitim\w* veri|ön eğitim|önceden eğit|"
    r"^(?=.*yapay zek[aâ]\w* eğitim)(?=.*(?:telif|kitap|kitab|eser|durdurul|arama geçmiş|sohbet geçmiş|epic games|anthropic|\bmeta\b))"
    r"(?!.*(?:okul|öğrenci|öğretmen|üniversite))")  # yapay zekânın eğitilmesi, okul eğitimi değil
_ANAHTAR = {"egitim": "kisa_egitim", "cocuk": "kisa_egitim", "isgucu": "kisa_calisma", "kural": "kisa_hukuk", "duzenleme": "kisa_hukuk",
            "bilim": "kisa_bilim", "modeller": "kisa_calisma"}


class SecimDosyasiBozuk(Exception):
    """Seçim dosyası okunamadı; üstüne yazılmaz."""


def aralik(donem: str) -> tuple[date, date]:
    """Dönemin ilk ve son günü: "2026-12" 15 Aralık-14 Ocak. Ayın 15'i yalnız yeni dönemdedir, haber iki bültene girmez."""
    if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", donem):
        raise ValueError(f"Geçersiz dönem: {donem}")
    yil, ay = map(int, donem.split("-"))
    return date(yil, ay, 15), date(yil + ay // 12, ay % 12 + 1, 14)


def donem_adi(donem: str) -> str:
    """Sayfada ve Word'de yazan ad: "15 Aralık-15 Ocak" (kullanıcının 30 Aralık 2026 kararı)."""
    bas, bit = aralik(donem)
    return f"15 {AYLAR[bas.month - 1]}-15 {AYLAR[bit.month - 1]}"


def donem_bul(gun: date) -> str:
    """Günün düştüğü dönem: 10 Ocak 2027 "2026-12"dedir."""
    s = gun.year * 12 + gun.month - 1 - (gun.day < 15)
    return f"{s // 12}-{s % 12 + 1:02d}"


def donemler(bugun: date, n: int = 1000) -> list[str]:
    """İçinde bulunulan dönemden ilk sayıya kadar geriye dönemler."""
    yil, ay = map(int, donem_bul(bugun).split("-"))
    sira = yil * 12 + ay - 1
    L = [f"{s // 12}-{s % 12 + 1:02d}" for s in range(sira, sira - n, -1)]
    return [d for d in L if d >= ILK_DONEM]


def _tur(baslik: str, anahtar: str) -> str:
    t = tr_lower(baslik)
    egitim = onem.konu(baslik) == "Eğitim" and not _MODEL_EGITIMI.search(t)
    for metin in (t, t.replace("ı", "i")):  # İngilizce başlıkta noktasız ı sorunu
        for bolum, desen in _ONERI:
            if desen.search(metin) if desen else egitim:
                return bolum
    return "modeller" if anahtar == "modeller" else ""


def model_haberi(baslik: str, anahtar: str = "") -> bool:
    """Model duyurusu mu? Raporda ayrı bölümü yoktur (kullanıcının 22 Aralık 2026 kararı); "Çalışma hayatı ve ekonomi"ye önerilir."""
    return _tur(baslik, anahtar) == "modeller"


def sirket_haberi(baslik: str, anahtar: str = "") -> bool:
    """Model duyurusu ya da borsa ve yatırım haberi: toplum açısından öne çıkanlara önerilmez."""
    return _tur(baslik, anahtar) in ("modeller", "piyasa")


def bolum_oner(baslik: str, anahtar: str = "") -> str:
    """Başlığa göre 04'ün alt başlığını önerir; eşleşme yoksa taramanın sorgu anahtarına bakar."""
    if model_haberi(baslik, anahtar):
        return "kisa_calisma"
    t, konu = tr_lower(baslik), onem.konu(baslik)
    if konu == "Eğitim" and _MODEL_EGITIMI.search(t):
        konu = None
    for bolum, konular, desen in _KATEGORI:
        if konu in konular or desen.search(t) or desen.search(t.replace("ı", "i")):  # İngilizce başlıkta noktasız ı sorunu
            return bolum
    return "kisa_calisma" if sirket_haberi(baslik, anahtar) else _ANAHTAR.get(anahtar, "kisa_kultur")


def yeni_bolum(bolum: str, baslik: str) -> str:
    """Kalkan bölüm adının bugünkü karşılığı; geçerli ad olduğu gibi döner."""
    if bolum == "basliklar":  # "Önemli başlıklar", "Dönemin haberleri" ile birleşti
        return "haberler"
    return bolum_oner(baslik) if bolum in ESKI_BOLUMLER else bolum


def kimlik(link: str) -> str:
    return hashlib.sha1(link.encode()).hexdigest()[:10]


def _yol(donem: str, klasor) -> Path:
    aralik(donem)  # biçimi denetler
    return Path(klasor or KLASOR) / f"{donem}.json"


def _adres(link: str) -> str:
    link = (link or "").strip()
    try:
        p = urlsplit(link)
    except ValueError:
        p = None
    if not p or p.scheme not in ("http", "https") or not p.netloc:
        raise ValueError("Bağlantı http:// ya da https:// ile başlamalı.")
    return link


_ALANLAR = {"baslik", "kaynak", "tarih", "not", "durum"}


def yukle(donem: str, klasor=None) -> dict:
    yol = _yol(donem, klasor)
    if not yol.exists():
        return {"donem": donem, "maddeler": []}
    try:
        veri = json.loads(yol.read_text(encoding="utf-8"))
        for m in veri["maddeler"]:
            m["bolum"] = yeni_bolum(m["bolum"], m["baslik"])  # kaldırılan bölümün haberi kaybolmaz
        if not all(m["id"] and m["link"] and m["bolum"] in BOLUMLER and _ALANLAR <= m.keys() for m in veri["maddeler"]):
            raise ValueError("eksik alan")
    except (ValueError, KeyError, TypeError) as e:
        raise SecimDosyasiBozuk(f"{yol.name} okunamadı") from e
    return veri


def _yaz(donem: str, veri: dict, klasor) -> None:
    yol = _yol(donem, klasor)
    yol.parent.mkdir(parents=True, exist_ok=True)
    gecici = yol.with_suffix(".tmp")
    gecici.write_text(json.dumps(veri, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(gecici, yol)


def _kilitli(f):
    """Oku-değiştir-yaz işlemlerini sıraya koyar: aynı anda çalışan iki kişi birbirinin seçimini silmez.
    Kilit SQLite'ındır; ayrı süreçlerde de geçerlidir."""
    imza = inspect.signature(f)

    @functools.wraps(f)
    def ic(*a, **kw):
        k = Path(imza.bind(*a, **kw).arguments.get("klasor") or KLASOR)
        k.mkdir(parents=True, exist_ok=True)
        try:
            with closing(sqlite3.connect(k / ".kilit", timeout=15, isolation_level=None)) as con:
                con.execute("BEGIN EXCLUSIVE")
                return f(*a, **kw)
        except sqlite3.Error as e:
            raise OSError("Seçim dosyası şu an kullanılıyor, yeniden deneyin.") from e
    return ic


def _bul(veri: dict, id: str) -> dict:
    for m in veri["maddeler"]:
        if m["id"] == id:
            return m
    raise KeyError(id)


@_kilitli
def ekle(donem, baslik, link, kaynak, tarih, bolum, notu="", klasor=None, asil_baslik="", metin="") -> bool:
    """Haberi aday olarak ekler. Aynı bağlantı zaten varsa False döner."""
    baslik, link = " ".join((baslik or "").split()), _adres(link)
    if not baslik:
        raise ValueError("Başlık boş olamaz.")
    bolum = yeni_bolum(bolum, baslik)  # eski sayfada yapılmış, henüz işlenmemiş seçim
    if bolum not in BOLUMLER:
        raise ValueError(f"Bilinmeyen bölüm: {bolum}")
    veri = yukle(donem, klasor)
    if any(m["link"] == link for m in veri["maddeler"]):
        return False
    veri["maddeler"].append({
        "id": kimlik(link), "baslik": baslik, "link": link,
        "kaynak": (kaynak or "").strip(), "tarih": str(tarih), "bolum": bolum, "not": (notu or "").strip(),
        "durum": "aday", "asil_kaynak": "", "asil_baslik": (asil_baslik or "").strip(), "eklendi": datetime.now().isoformat(timespec="seconds"),
        **({"metin": metin} if metin else {})})
    _yaz(donem, veri, klasor)
    return True


@_kilitli
def cikar(donem, id, klasor=None) -> None:
    veri = yukle(donem, klasor)
    veri["maddeler"].remove(_bul(veri, id))
    _yaz(donem, veri, klasor)


@_kilitli
def tasi(donem, id, yon: int, klasor=None) -> None:
    """Maddeyi kendi bölümü içinde bir sıra yukarı (-1) ya da aşağı (1) taşır; uçtaysa bir şey yapmaz."""
    veri = yukle(donem, klasor)
    L = veri["maddeler"]
    m = _bul(veri, id)
    ayni = [i for i, x in enumerate(L) if x["bolum"] == m["bolum"]]
    s = ayni.index(L.index(m))
    if 0 <= s + yon < len(ayni):
        i, j = ayni[s], ayni[s + yon]
        L[i], L[j] = L[j], L[i]
        _yaz(donem, veri, klasor)


@_kilitli
def guncelle(donem, id, bolum=None, notu=None, klasor=None) -> None:
    if bolum is not None and bolum not in BOLUMLER and bolum not in ESKI_BOLUMLER:
        raise ValueError(f"Bilinmeyen bölüm: {bolum}")
    veri = yukle(donem, klasor)
    m = _bul(veri, id)
    if bolum is not None:
        m["bolum"] = yeni_bolum(bolum, m["baslik"])
    if notu is not None:
        m["not"] = notu.strip()
    _yaz(donem, veri, klasor)


METIN_ALANLARI = ("baslik", "metin", "neden", "kaynak")
GOSTERGE_ALANLARI = ("deger", "ad", "donem", "kaynak")


@_kilitli
def yaz(donem, yer: str, alan: str, metin: str, ek=False, klasor=None) -> None:
    """Rapor sayfasında yazılan metin. `yer`: haberin kimliği, "ozet" ya da "g0".."g4" (03'ün göstergeleri).
    `ek`: uzun metnin sonraki parçası, var olanın sonuna eklenir."""
    veri = yukle(donem, klasor)
    if yer == "ozet":
        kap, alan = veri, "ozet"
    elif re.fullmatch(r"g[0-4]", yer):
        kap, alanlar = veri.setdefault("gostergeler", [{} for _ in range(5)])[int(yer[1])], GOSTERGE_ALANLARI
    else:
        kap, alanlar = _bul(veri, yer), METIN_ALANLARI
    if yer != "ozet":
        if alan not in alanlar:
            raise ValueError("Bilinmeyen alan.")
        metin = re.sub(r"\s", " ", metin)
    metin = kap.get(alan, "") + metin if ek else metin.lstrip()
    if alan == "baslik" and not metin.strip():
        raise ValueError("Başlık boş olamaz.")
    kap[alan] = metin
    _yaz(donem, veri, klasor)


@_kilitli
def dogrula(donem, id, asil_kaynak: str, kaynak: str = "", tarih: str = "", klasor=None) -> None:
    """Asıl kaynağı açılıp kontrol edilen maddeyi işaretler (sayfada düğmesi yoktur). Atıf açılan yayına verilir:
    `kaynak` ve `tarih` onun adı ve tarihidir."""
    veri = yukle(donem, klasor)
    m = _bul(veri, id)
    m["asil_kaynak"], m["durum"] = _adres(asil_kaynak), "doğrulandı"
    if kaynak:
        m["kaynak"], m["asil_baslik"] = kaynak.strip(), ""
    if tarih:
        m["tarih"] = date.fromisoformat(tarih).isoformat()
    _yaz(donem, veri, klasor)


@_kilitli
def metin_yaz(donem, id, metin: str, klasor=None) -> None:
    """Haberin kısa metni; kaynağı açıp okuyan ajan yazar."""
    veri = yukle(donem, klasor)
    _bul(veri, id)["metin"] = metin.strip()
    _yaz(donem, veri, klasor)


@_kilitli
def ozet_yaz(donem, metin: str, klasor=None) -> None:
    """01 "Bu dönem ne oldu?" özeti; paragraflar satır sonuyla ayrılır."""
    veri = yukle(donem, klasor)
    veri["ozet"] = metin.strip()
    _yaz(donem, veri, klasor)


if __name__ == "__main__":
    islem = {"dogrula": (dogrula, 7), "metin": (metin_yaz, 5), "ozet": (ozet_yaz, 4)}.get(sys.argv[1] if len(sys.argv) > 1 else "")
    if not islem or len(sys.argv) != islem[1]:
        sys.exit(__doc__)
    islem[0](*sys.argv[2:])
    print("Kaydedildi:", *sys.argv[1:3 if islem[1] == 4 else 4])
