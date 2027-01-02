"""Asistanların eklediği haber bağlantıları (data/baglanti.json).

Bağlantıyı yapıştırmak yeter: başlık, kaynak ve tarih haber sayfasından okunur, haber tarihine göre kendi
döneminin taramasına düşer. Sayfa açılmazsa bağlantı yine saklanır, eksik alan sayfada elle tamamlanır."""
import html
import ipaddress
import json
import re
import socket
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import date, datetime, timedelta
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urljoin, urlsplit, urlunsplit
from zoneinfo import ZoneInfo

import requests

from . import kaynak
from .config import ONBELLEK
from .rapor import BOLUMLER, ESKI_BOLUMLER, ILK_DONEM, aralik, donem_adi, donem_bul

DB = ONBELLEK / "baglanti.db"
UA = {"User-Agent": "Mozilla/5.0 (compatible; yapay-zeka-gundemi/0.1)", "Accept-Language": "tr,en;q=0.8"}
EN_COK = 20  # tek seferde eklenebilecek bağlantı
_BOYUT = 3_000_000
_IZLEME = re.compile(r"^(utm_\w+|fbclid|gclid|igshid|mc_[ce]id|ref_src|s_cid)$", re.I)
_BAGLANTI = re.compile(r"https?://[^\s<>\"']+|(?<![\w@/.-])(?:www\.|(?:[a-z0-9-]+\.)+[a-z]{2,}/)[^\s<>\"']+", re.I)
_SEMA = """CREATE TABLE IF NOT EXISTS baglanti(
    link TEXT PRIMARY KEY, baslik TEXT, kaynak TEXT, tarih TEXT, donem TEXT, ekleyen TEXT, eklendi TEXT, bolum TEXT DEFAULT '')"""


class Acilmadi(Exception):
    """Haber sayfası okunamadı."""


def baglantilar(metin: str) -> list[str]:
    """Metindeki bağlantılar, izleme ekleri atılmış ve tekrarsız. "www.a.org/x" gibi yazılana https:// eklenir."""
    out = []
    for u in _BAGLANTI.findall(metin or ""):
        u = u if re.match("https?://", u, re.I) else "https://" + u
        try:
            p = urlsplit(u.rstrip(".,;:!?)]}"))
            if not p.hostname:
                continue
        except ValueError:
            continue
        sorgu = urlencode([(k, v) for k, v in parse_qsl(p.query, keep_blank_values=True) if not _IZLEME.match(k)])
        out.append(urlunsplit((p.scheme, p.netloc.lower(), p.path, sorgu, "")))
    return list(dict.fromkeys(out))


def _disa_acik(url: str) -> None:
    """Yalnız internetteki adresler açılır; yerel ağ adresleri reddedilir."""
    p = urlsplit(url)
    if p.scheme not in ("http", "https") or not p.hostname:
        raise Acilmadi("geçersiz adres")
    try:
        adresler = {a[4][0] for a in socket.getaddrinfo(p.hostname, None)}
    except (OSError, UnicodeError) as e:
        raise Acilmadi("adres bulunamadı") from e
    if not all(ipaddress.ip_address(a.split("%")[0]).is_global for a in adresler):
        raise Acilmadi("yerel adres")


def getir(url: str) -> str:
    """Haber sayfasının HTML'i. Her yönlendirme yeniden denetlenir."""
    try:
        for _ in range(6):
            _disa_acik(url)
            with requests.get(url, headers=UA, timeout=10, stream=True, allow_redirects=False) as r:
                if r.is_redirect:
                    url = urljoin(url, r.headers["location"])
                    continue
                r.raise_for_status()
                if "html" not in r.headers.get("content-type", "html"):
                    raise Acilmadi("web sayfası değil")
                ham = b""
                for parca in r.iter_content(65536):
                    ham += parca
                    if len(ham) >= _BOYUT:
                        break
                m = re.search(rb"charset=[\"']?([\w-]+)", ham[:4096])
                kod = m.group(1).decode() if m else r.encoding if "charset" in r.headers.get("content-type", "") else "utf-8"
                try:
                    return ham.decode(kod, "replace")
                except LookupError:
                    return ham.decode("utf-8", "replace")
    except (requests.RequestException, ValueError) as e:
        raise Acilmadi(type(e).__name__) from e
    raise Acilmadi("çok fazla yönlendirme")


class _Ayikla(HTMLParser):
    def __init__(self):
        super().__init__()
        self.meta, self.title, self.zaman, self.ld, self._ic = {}, "", "", [], None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "meta":
            ad = (a.get("property") or a.get("name") or a.get("itemprop") or "").lower()
            if ad and a.get("content"):
                self.meta.setdefault(ad, a["content"])
        elif tag == "title" and not self.title:
            self._ic = "title"
        elif tag == "script" and "ld+json" in (a.get("type") or ""):
            self._ic = "ld"
            self.ld.append("")
        elif tag == "time" and not self.zaman:
            self.zaman = a.get("datetime") or ""

    def handle_endtag(self, tag):
        self._ic = None

    def handle_data(self, data):
        if self._ic == "title":
            self.title += data
        elif self._ic == "ld":
            self.ld[-1] += data


def _ld_tarih(x) -> str:
    if isinstance(x, dict):
        if isinstance(x.get("datePublished"), str):
            return x["datePublished"]
        x = list(x.values())
    if isinstance(x, list):
        return next((t for t in map(_ld_tarih, x) if t), "")
    return ""


def _gun(s: str) -> str:
    """Tarih metnini İstanbul gününe çevirir; okunamazsa boş döner."""
    s = (s or "").strip()
    try:
        t = datetime.fromisoformat(s)
        return (t.astimezone(ZoneInfo("Europe/Istanbul")) if t.tzinfo else t).date().isoformat()
    except (ValueError, OverflowError):  # 0001-01-01 ya da 9999-12-31 gibi boş tarih değerleri
        try:
            return date.fromisoformat(s[:10]).isoformat()
        except ValueError:
            return ""


def _adres_tarihi(url: str) -> str:
    """Haber adresindeki /2026/11/16/ biçimli tarih; sayfadaki tarih güncelleme günü olabildiği için önceliklidir."""
    m = re.search(r"/(20\d{2})[/-](\d{1,2})[/-](\d{1,2})(?=[/-]|$)", urlsplit(url).path)
    return _gun("{}-{:0>2}-{:0>2}".format(*m.groups())) if m else ""


def coz(sayfa: str, url: str) -> dict:
    """HTML'den başlık, kaynak ve yayın tarihi."""
    p = _Ayikla()
    p.feed(sayfa)
    ld = ""
    for s in p.ld:
        try:
            ld = ld or _ld_tarih(json.loads(s))
        except (ValueError, RecursionError):
            pass
    adaylar = [p.meta.get(k, "") for k in ("article:published_time", "datepublished", "date", "pubdate", "dc.date")]
    baslik = p.meta.get("og:title") or p.title
    return {"baslik": " ".join(html.unescape(baslik).split()),
            "kaynak": " ".join((p.meta.get("og:site_name") or kaynak.alandan(urlsplit(url).hostname)).split()),
            "tarih": next((g for g in map(_gun, [_adres_tarihi(url), adaylar[0], ld, *adaylar[1:], p.zaman]) if g), "")}


def _oku(url: str) -> dict:
    try:
        b = coz(getir(url), url)
    except Acilmadi:
        b = coz("", url)
    # İlk sayıdan eski ya da gelecekteki tarih sayfada açılmayan bir döneme düşer: elle tamamlansın
    if b["tarih"] and not aralik(ILK_DONEM)[0].isoformat() <= b["tarih"] <= (date.today() + timedelta(days=1)).isoformat():
        b["tarih"] = ""
    return b


def ekle(metin: str, ekleyen: str, donem: str, yol: Path | None = None, bolum: str = "") -> dict:
    """Metindeki bağlantıları ekler. Tarihi bulunamayan haber, sayfada açık olan `donem`e yazılır.
    `bolum`: ekleyenin seçtiği rapor bölümü; boşsa bölüm başlığa göre önerilir."""
    yol = yol or DB
    aralik(donem)
    bolum = "haberler" if bolum == "basliklar" else "" if bolum in ESKI_BOLUMLER else bolum
    if bolum and bolum not in BOLUMLER:
        raise ValueError(f"Bilinmeyen bölüm: {bolum}")
    tumu = baglantilar(metin)
    sonuc = {"eklendi": 0, "vardi": 0, "eksik": 0, "fazla": 0, "baska_donem": [],
             "gecersiz": [] if tumu or not (metin or "").strip() else [metin.strip()[:80]]}
    if not tumu:
        return sonuc
    with closing(sqlite3.connect(yol)) as con, con:
        con.execute(_SEMA)
        if "bolum" not in {r[1] for r in con.execute("PRAGMA table_info(baglanti)")}:
            con.execute("ALTER TABLE baglanti ADD COLUMN bolum TEXT DEFAULT ''")
        var = {r[0] for r in con.execute("SELECT link FROM baglanti")}
    yeni = [u for u in tumu if u not in var]
    sonuc["fazla"], yeni = len(yeni[EN_COK:]), yeni[:EN_COK]
    with ThreadPoolExecutor(5) as havuz:  # sayfalar aynı anda okunur
        bilgiler = list(havuz.map(_oku, yeni))
    bas, bit = aralik(donem)
    with closing(sqlite3.connect(yol)) as con, con:
        for u, b in zip(yeni, bilgiler):
            n = con.execute("INSERT OR IGNORE INTO baglanti VALUES(?,?,?,?,?,?,?,?)",
                            (u, b["baslik"], b["kaynak"], b["tarih"], donem, " ".join((ekleyen or "").split()),
                             datetime.now().isoformat(timespec="seconds"), bolum)).rowcount
            sonuc["eklendi"] += n
            if n and not (b["baslik"] and b["tarih"]):
                sonuc["eksik"] += 1
            if n and b["tarih"] and not bas <= (g := date.fromisoformat(b["tarih"])) <= bit:
                sonuc["baska_donem"].append(donem_adi(donem_bul(g)))
    sonuc["vardi"] = len(tumu) - sonuc["fazla"] - sonuc["eklendi"]
    sonuc["baska_donem"] = sorted(set(sonuc["baska_donem"]))
    return sonuc


def yukle(bas: date, bit: date, donem: str, yol: Path | None = None) -> list[dict]:
    """Dönemin bağlantıları, en son eklenen önce."""
    yol = yol or DB
    if not Path(yol).exists():
        return []
    with closing(sqlite3.connect(yol)) as con:
        con.row_factory = sqlite3.Row
        return [dict(r) for r in con.execute(
            "SELECT * FROM baglanti WHERE (tarih<>'' AND tarih BETWEEN ? AND ?) OR (tarih='' AND donem=?) "
            "ORDER BY eklendi DESC, rowid DESC", (bas.isoformat(), bit.isoformat(), donem))]


def tamamla(link: str, baslik: str | None = None, tarih: str | None = None, yol: Path | None = None) -> None:
    """Sayfadan okunamayan başlığı ya da tarihi elle doldurur."""
    with closing(sqlite3.connect(yol or DB)) as con, con:
        if baslik and baslik.strip():
            con.execute("UPDATE baglanti SET baslik=? WHERE link=?", (" ".join(baslik.split()), link))
        if tarih:
            con.execute("UPDATE baglanti SET tarih=? WHERE link=?", (date.fromisoformat(tarih).isoformat(), link))


def sil(link: str, yol: Path | None = None) -> None:
    with closing(sqlite3.connect(yol or DB)) as con, con:
        con.execute("DELETE FROM baglanti WHERE link=?", (link,))
