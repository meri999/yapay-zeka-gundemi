"""Think-tank ve uluslararası kuruluşların yapay zekâ konulu yayınları (data/yayin.json).

ILO'nun yayın sayfası ayrıştırılır; IMF, Dünya Bankası, Deloitte ve Dünya Ekonomik Forumu'nun açık beslemesi olmadığı için Google Haberler'de `site:` aranır."""
import html
import json
import re
import time
from datetime import datetime, timedelta, timezone
from urllib.parse import urljoin

import feedparser
import requests

from .config import VERI
from .dunya import _YZ_BASLIK

YOL = VERI / "yayin.json"
UA = {"User-Agent": "Mozilla/5.0 (compatible; yapay-zeka-gundemi/0.1)"}

THINKTANKLER = [
    # toplum, aile, demografi, yaşlanma, gençlik, eğitim, istihdam ve emek odaklı kurumlar
    ("Pew Research Center", "https://www.pewresearch.org/feed/"),
    ("Resolution Foundation", "https://www.resolutionfoundation.org/feed/"),
    ("Population Reference Bureau", "https://www.prb.org/feed/"),
    ("Guttmacher Institute", "https://www.guttmacher.org/rss.xml"),
    ("Our World in Data", "https://ourworldindata.org/atom.xml"),
    ("ILC UK (yaşlanma)", "https://ilcuk.org.uk/feed/"),
    ("Annie E. Casey Foundation", "https://www.aecf.org/rss"),
    ("Young Foundation", "https://youngfoundation.org/feed/"),
    ("Nuffield Foundation", "https://www.nuffieldfoundation.org/feed"),
    ("Learning and Work Institute", "https://learningandwork.org.uk/feed/"),
    ("Washington Center for Equitable Growth", "https://equitablegrowth.org/feed/"),
    ("Roosevelt Institute", "https://rooseveltinstitute.org/feed/"),
    ("W.E. Upjohn Institute", "https://www.upjohn.org/rss.xml"),
    ("New Economics Foundation", "https://neweconomics.org/rss"),
    ("Centre for Social Justice", "https://www.centreforsocialjustice.org.uk/feed"),
    ("CEPR (VoxEU)", "https://cepr.org/rss/vox-content"),
    ("AEI", "https://www.aei.org/feed/"),
    ("Aspen Institute", "https://www.aspeninstitute.org/feed/"),
]

KURULUSLAR = [("IMF", "imf.org"), ("Dünya Bankası", "worldbank.org"), ("Deloitte", "deloitte.com"), ("Dünya Ekonomik Forumu", "weforum.org"),
              ("OECD", "oecd.org"), ("UNESCO", "unesco.org"), ("UNICEF", "unicef.org"), ("Dünya Sağlık Örgütü", "who.int"),
              ("Eurofound", "eurofound.europa.eu"), ("Stanford HAI", "hai.stanford.edu"), ("Brookings", "brookings.edu"),
              ("RAND", "rand.org"), ("McKinsey", "mckinsey.com"), ("Ada Lovelace Institute", "adalovelaceinstitute.org")]
# Sitelerinde rapor dışında çok içerik var: başlığı rapor ya da araştırma olanlar alınır
YALNIZ_RAPOR = {ad for ad, _ in KURULUSLAR[3:]}
BOLUM_SAYFASI = re.compile(r"^(\d+\.|conclusion|annex|preface|contributors|endnotes|introduction|executive summary)|launch|workshop|\bevent\b", re.I)
RAPOR = re.compile(r"\b(report|study|survey|index|outlook|findings|evidence)\b", re.I)
# Adında yapay zekâ geçmese de konusu olan ana raporlar
ANA_RAPOR = re.compile(r"future of jobs report", re.I)
TARAMA_GUN = 35
DELOITTE_DAHIL = re.compile(r"survey|report|trends|outlook|study|index|research|human capital|workforce|gen z|millennial|"
                            r"impact|future of|insights|AI|generative|artificial|talent|skills|ageing|aging|trade|tariff", re.I)
DELOITTE_DISLA = re.compile(r"job|career|\||original advantage|similar|hiring|apply|engineer|developer|consultant|specialist|associate|analyst|partner,|editor|walk in|manager|director|intern\b", re.I)
GURULTU = re.compile(
    r"article iv|end-of-mission|staff visit|staff[- ]level|staff completes|staff concludes|staff reaches|executive board|"
    r"statement by|press release;|careers|^authors?\b|all authors|untitled|^imf blogs|open knowledge|^pfm blog|"
    r"^-|world bank group$|^search|^home$|elibrary|open data|libguides|database|b-ready|technical assistance|"
    r"selected issues|country opinion survey|current (us)?\$|current international|\bppp\b|dashboard|data catalog|"
    r"check out this job|job title|application process|official rules|\| (delhi|mumbai|bengaluru|hyderabad|pune|gurgaon|"
    r"kolkata|chennai)|^(senior |lead |principal |staff )?(manager|consultant|analyst|engineer|specialist|developer|"
    r"architect|director|associate|intern|auditor)|(senior|lead|principal) (consultant|manager|analyst|engineer|"
    r"specialist|developer|architect)|press briefing|roundtable|transcript|^podcast|^video|webinar|"
    r"services$|solutions$|^industries|^about deloitte|contact us|^deloitte (global|us|uk)$|% of gdp|\(% of|^event|^population$|\(\w+ 20\d\d\) - |^\w+$|"
    r"data explorer|^topics?\b|^about\b|^contact|^news\b|^publications?$|^research$|^data$|^\W*$", re.I)
ESKI_YIL = re.compile(r"\b(19\d\d|20[01]\d|202[0-5])\b")
DISLA = re.compile((r"\b(war|wars|military|defen[cs]e|nato|ukrain\w*|russia\w*|taiwan|nuclear|sanctions?|elections?|"
                          r"congress\w*|senate|white house|trump|biden|republican\w*|democrat\w*|supreme court|"
                          r"organi[sz]ed crime|crime|terror\w*|geopolit\w*|diplomac\w*|the fed|federal reserve|treasury|acknowledg\w*)\b|"
                          r"^(methodology|acknowledg\w*|appendix|topline|about this report|data explorer)"), re.I)


def yukle(yol=None) -> list[dict]:
    yol = yol or YOL
    return json.loads(yol.read_text(encoding="utf-8")) if yol.exists() else []


def _uygun(baslik: str) -> bool:
    return bool(_YZ_BASLIK.search(baslik) or ANA_RAPOR.search(baslik)) and not DISLA.search(baslik) and not GURULTU.search(baslik)


def _besleme(kurum: str, url: str) -> list[tuple]:
    r = requests.get(url, headers=UA, timeout=25)
    r.raise_for_status()
    return [(kurum, e.get("title"), e.get("link"), e.get("published_parsed") or e.get("updated_parsed"))
            for e in feedparser.parse(r.content).entries]


def _google(kurum: str, alan: str) -> list[tuple]:
    time.sleep(2)
    r = requests.get("https://news.google.com/rss/search", headers=UA, timeout=25, params={
        "q": f'site:{alan} ("artificial intelligence" OR AI) when:{TARAMA_GUN}d', "hl": "en", "gl": "US", "ceid": "US:en"})
    r.raise_for_status()
    out = []
    for e in feedparser.parse(r.content).entries:
        b = html.unescape((e.get("title") or "").strip()).removesuffix(" - " + (e.get("source") or {}).get("title", "")).strip()
        if kurum == "Deloitte" and (DELOITTE_DISLA.search(b) or not DELOITTE_DAHIL.search(b)):
            continue
        if kurum in YALNIZ_RAPOR and (not RAPOR.search(b) or BOLUM_SAYFASI.search(b)):
            continue
        if ESKI_YIL.search(b) and str(datetime.now().year) not in b:
            continue  # eski arşiv sayfası, yeni tarihle dizine girmiş
        out.append((kurum, b, e.get("link"), e.get("published_parsed")))
    return out


def _ilo() -> list[tuple]:
    r = requests.get("https://www.ilo.org/publications", headers=UA, timeout=25)
    r.raise_for_status()
    out = []
    for blk in r.content.decode("utf-8", "replace").split('class="ilo--card ')[1:]:
        link = re.search(r'class="ilo--card--link"\s+href="([^"]+)"', blk)
        baslik = re.search(r'ilo--card--title">(.*?)</p>', blk, re.S)
        zaman = re.search(r'datetime="(\d{9,})"', blk)
        if link and baslik and zaman and "/meetings-and-events/" not in link[1]:
            out.append(("ILO", html.unescape(baslik[1]).strip(), urljoin("https://www.ilo.org", link[1]), time.gmtime(int(zaman[1]))))
    return out


def topla(yol=None) -> int:
    veri = yukle(yol)
    var, simdi, n = {v["link"] for v in veri}, datetime.now(timezone.utc), 0
    isler = [(k, lambda k=k, u=u: _besleme(k, u)) for k, u in THINKTANKLER] + [("ILO", _ilo)]
    isler += [(k, lambda k=k, a=a: _google(k, a)) for k, a in KURULUSLAR]
    for ad, al in isler:
        try:
            kayitlar = al()
        except requests.RequestException as e:
            print(f"[!] {ad}: {e}", flush=True)
            continue
        for kurum, baslik, link, z in kayitlar:
            if not (baslik and link and z) or link in var or not _uygun(baslik):
                continue  # tarihsiz kayıt "güncel" sayılmaz
            t = datetime(*z[:6], tzinfo=timezone.utc)
            if simdi - timedelta(days=TARAMA_GUN) <= t <= simdi:
                veri.append({"kurum": kurum, "baslik": " ".join(baslik.split()), "link": link, "tarih": t.isoformat()})
                var.add(link)
                n += 1
    (yol or YOL).write_text(json.dumps(sorted(veri, key=lambda v: v["tarih"]), ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Yeni yayın: {n}")
    return n
