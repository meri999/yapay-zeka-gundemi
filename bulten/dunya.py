"""Dünya basınından ve kurum duyurularından yapay zekâ haberleri: python -m bulten.dunya [gün_sayısı] [son]

Tarama İngilizcedir (kullanıcının 22 Aralık 2026 kararı); Türkçe kural araması Türkiye haberleri içindir.

Kayıtlar depoda `data/haber/YYYY-AA.jsonl` olarak durur (`depo.py`)."""
import re
import sqlite3
import sys
import time
import urllib.parse
from contextlib import closing
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import feedparser
import pandas as pd
import requests

from .config import ONBELLEK

DB = ONBELLEK / "dunya.db"
KONU = "Yapay zekâ"
UA = {"User-Agent": "yapay-zeka-gundemi/0.1"}
SUTUNLAR = ["source", "title", "link", "published", "day", "topics", "anahtar", "dil"]

_YZ = '("artificial intelligence" OR AI OR chatbot)'
# Google Haberler sürümü: hl, gl, ceid
BOLGE = {"en": ("en-US", "US", "US:en"), "tr": ("tr", "TR", "TR:tr")}
# (anahtar, sorgu); anahtar rapor bölümü önerisinde de kullanılır
_INGILIZCE = [
    ("egitim", f'{_YZ} (school OR students OR "education ministry" OR classroom)'),
    ("cocuk", f'{_YZ} (children OR "child safety" OR teenagers OR "online safety")'),
    ("isgucu", f'{_YZ} (jobs OR workers OR "labor market" OR unemployment)'),
    ("duzenleme", f'{_YZ} (regulation OR law OR copyright OR regulator OR "AI Act")'),
    ("bilim", f"{_YZ} (scientists OR research OR study OR proof)"),
    ("modeller", '"new model" (OpenAI OR Anthropic OR Google OR Microsoft OR Alibaba OR Meta OR Mistral OR DeepSeek)'),
    ("kural", f'{_YZ} (government OR ministry OR parliament OR regulator) (bans OR approves OR guidelines OR "new rules" OR law) '
              '(schools OR children OR families OR workers OR patients OR privacy OR "human rights" OR "fundamental rights")'),
    ("kural", f'{_YZ} (law OR rules OR ban OR guidelines OR council) '
              "(China OR Vietnam OR India OR Philippines OR Indonesia OR Malaysia OR Singapore)"),
    ("kural", f'{_YZ} (law OR ban OR guidelines OR ministry) (school OR children OR workers OR privacy) '
              "(Brazil OR Mexico OR Argentina OR Chile OR France OR Germany OR Italy OR Spain)"),
    ("kural", f'{_YZ} (law OR ban OR guidelines OR ministry) (school OR children OR workers OR privacy) '
              '(Japan OR "South Korea" OR Australia OR Canada OR "South Africa" OR Kenya OR Nigeria OR UAE)'),
    ("kural", f'{_YZ} (UNESCO OR UNICEF OR Ofcom OR OECD OR "Council of Europe" OR "World Health Organization")'),
    ("kural", '(ILO OR "International Labour Organization") (AI OR "artificial intelligence") (jobs OR workers OR work)'),
    ("kural", '"AI Act" (consultation OR guidelines OR template OR obligations OR "fundamental rights")'),
]
_TURKCE = '"yapay zeka" (yasa OR yasak OR yönerge OR yönetmelik OR genelge OR bakanlık) (okul OR çocuk OR aile OR çalışan OR yaşlı OR sağlık OR mahremiyet)'
# Dili İngilizce olmayan ülkelerin kendi yayınları İngilizce sayfalarından taranır, atıf o sayfaya verilir
_INGILIZCE_BASKI = [
    "en.yna.co.kr koreaherald.com koreatimes.co.kr koreajoongangdaily.joins.com www3.nhk.or.jp english.kyodonews.net asahi.com/ajw mainichi.jp/english",
    "english.news.cn chinadaily.com.cn globaltimes.cn caixinglobal.com focustaiwan.tw e.vnexpress.net en.vietnamplus.vn en.antaranews.com",
    "dw.com/en france24.com/en rfi.fr/en lemonde.fr/en english.elpais.com ansa.it/english swissinfo.ch/eng notesfrompoland.com",
    "agenciabrasil.ebc.com.br/en mercopress.com batimes.com.ar riotimesonline.com mexiconewsdaily.com arabnews.com wam.ae/en aljazeera.com",
]
_INGILIZCE += [("kural", f'{_YZ} ({" OR ".join("site:" + s for s in grup.split())}) '
                "(law OR rules OR ban OR ministry OR school OR children OR workers OR privacy)") for grup in _INGILIZCE_BASKI]
_AD = {"NHKニュース": "NHK World"}
_TURKCE_GENEL = ['"yapay zeka"', '"yapay zeka" (okul OR öğrenci OR çocuk OR aile OR gençler)', '"yapay zeka" (iş OR çalışan OR meslek OR istihdam)',
                 '"yapay zeka" (rapor OR araştırma OR anket OR bakanlık OR TBMM)', '"yapay zeka" (telif OR mahremiyet OR sağlık OR kültür)']
SORGULAR = [(a, s, "en") for a, s in _INGILIZCE] + [("kural", _TURKCE, "tr")] + [("", s, "tr") for s in _TURKCE_GENEL]

# Duyuru akışı açık olan kurumlar (UNESCO, ILO, UNICEF, Ofcom ve OECD'ninki açılmıyor; onlar aramada adıyla geçer)
KURUMLAR = [
    ("Avrupa Komisyonu", "https://ec.europa.eu/commission/presscorner/api/rss?language=en"),
    ("Avrupa Parlamentosu", "https://www.europarl.europa.eu/rss/doc/press-releases/en.xml"),
    ("Avrupa Veri Koruma Kurulu", "https://www.edpb.europa.eu/feed/news_en"),
    ("BM Haber", "https://news.un.org/feed/subscribe/en/news/all/rss.xml"),
    ("İngiltere hükümeti", "https://www.gov.uk/search/news-and-communications.atom?keywords=artificial+intelligence"),
]
_YZ_BASLIK = re.compile(r"\b(AI|IA|(?i:artificial intelligence|intelig[êe]ncia artificial|generative|chatbots?|algorithm\w*|deepfakes?))\b")

_SEMA = """CREATE TABLE IF NOT EXISTS haber(
    link TEXT PRIMARY KEY, source TEXT, title TEXT, published TEXT, anahtar TEXT, alindi TEXT,
    dil TEXT DEFAULT 'en')"""


def _cek(sorgu: str, gun: date, dil: str, bit: date) -> list:
    """`gun` dâhil, `bit` hariç aralığın kayıtları."""
    hl, gl, ceid = BOLGE[dil]
    params = {"q": f"{sorgu} after:{gun.isoformat()} before:{bit.isoformat()}",
              "hl": hl, "gl": gl, "ceid": ceid}
    r = requests.get("https://news.google.com/rss/search?" + urllib.parse.urlencode(params), headers=UA, timeout=30)
    r.raise_for_status()
    return feedparser.parse(r.content).entries


def _akis(url: str) -> list:
    r = requests.get(url, headers=UA, timeout=30)
    r.raise_for_status()
    return feedparser.parse(r.content).entries


def _hazirla(con):
    con.execute(_SEMA)
    if "dil" not in {r[1] for r in con.execute("PRAGMA table_info(haber)")}:  # 22 Aralık 2026 öncesi dosya
        con.execute("ALTER TABLE haber ADD COLUMN dil TEXT DEFAULT 'en'")


def kaydet(entries, anahtar: str, gun: date, yol: Path = DB, dil: str = "en", kurum: str = "") -> int:
    """Kayıtları ekler, yeni eklenenlerin sayısını döndürür. Aynı bağlantı bir kez tutulur."""
    simdi = datetime.now(timezone.utc).isoformat()
    n = 0
    with closing(sqlite3.connect(yol)) as con, con:
        _hazirla(con)
        for e in entries:
            baslik = (e.get("title") or "").strip()
            kaynak = kurum or (e.get("source") or {}).get("title") or "Google Haberler"
            baslik = baslik.removesuffix(f" - {kaynak}").strip()
            kaynak = _AD.get(kaynak, kaynak)
            link = e.get("link")
            if not baslik or not link:
                continue
            z = e.get("published_parsed")
            tarih = datetime(*z[:6], tzinfo=timezone.utc) if z else datetime(gun.year, gun.month, gun.day, 12,
                                                                              tzinfo=timezone.utc)
            n += con.execute("INSERT OR IGNORE INTO haber(link, source, title, published, anahtar, alindi, dil) VALUES(?,?,?,?,?,?,?)",
                             (link, kaynak, baslik, tarih.isoformat(), anahtar, simdi, dil)).rowcount
    return n


def topla(gun_sayisi: int, yol: Path = DB, son: int = 0, sorgular: list | None = None, adim: int = 1) -> int:
    """`gun_sayisi` gün öncesinden `son` gün öncesine kadar, `adim` günlük aralıklarla tarar. Reddedilen arama sonda bir kez
    yeniden denenir; yeniden çalıştırmak güvenlidir."""
    bugun = date.today()
    isler = [(bugun - timedelta(days=g), bugun - timedelta(days=max(g - adim, son - 1)), s)
             for g in range(gun_sayisi, son - 1, -adim) for s in (sorgular or SORGULAR)]
    toplam = 0
    for tur in range(2):
        kalan = []
        for gun, bit, (anahtar, sorgu, dil) in isler:
            try:
                entries = _cek(sorgu, gun, dil, bit)
                n = kaydet(entries, anahtar, gun, yol, dil)
                toplam += n
                print(f"{gun} {anahtar:10s} {dil} {len(entries):3d} kayıt, {n} yeni", flush=True)
            except (requests.RequestException, sqlite3.Error) as e:
                kalan.append((gun, bit, (anahtar, sorgu, dil)))
                print(f"[!] {gun} {anahtar} {dil}: {e}", flush=True)
                time.sleep(5)
            time.sleep(1.5)
        if not kalan:
            break
        isler = kalan
        if tur == 0:
            time.sleep(60)
    print(f"Toplam yeni haber: {toplam}, hata veren sorgu: {len(kalan) if isler else 0}")
    return toplam


def kurum_topla(yol: Path = DB) -> int:
    """Kurumların duyuru akışlarındaki yapay zekâ başlıkları. Akış yalnız son duyuruları verir, geçmişe gitmez."""
    n = 0
    for kurum, url in KURUMLAR:
        try:
            uygun = [e for e in _akis(url) if _YZ_BASLIK.search(e.get("title") or "")]
            n += kaydet(uygun, "kural", date.today(), yol, "en", kurum)
        except (requests.RequestException, sqlite3.Error) as e:
            print(f"[!] {kurum}: {e}", flush=True)
    print(f"Kurum duyurularından yeni kayıt: {n}")
    return n


def yukle(bas: date, bit: date, yol: Path = DB) -> pd.DataFrame:
    """`bas` ve `bit` dâhil aralıktaki haberler (gün İstanbul saatine göre). Dosya yoksa boş tablo."""
    if not Path(yol).exists():
        return pd.DataFrame(columns=SUTUNLAR)
    with closing(sqlite3.connect(yol)) as con:
        df = pd.read_sql_query("SELECT * FROM haber", con)
    df["dil"] = df["dil"].fillna("en") if "dil" in df.columns else "en"
    df["published"] = pd.to_datetime(df["published"], utc=True, format="ISO8601")
    df["day"] = df["published"].dt.tz_convert("Europe/Istanbul").dt.date
    df["topics"] = KONU
    return df[(df["day"] >= bas) & (df["day"] <= bit)][SUTUNLAR]


if __name__ == "__main__":
    topla(int(sys.argv[1]) if len(sys.argv) > 1 else 2, son=int(sys.argv[2]) if len(sys.argv) > 2 else 0)
    kurum_topla()
