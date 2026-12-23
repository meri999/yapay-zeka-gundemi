"""Think-tank ve uluslararası kuruluşların yapay zekâ konulu yayınları (data/yayin.json).

ILO, UNICEF Innocenti, Dünya Sağlık Örgütü, Brookings, Stanford HAI, McKinsey, Ada Lovelace ve RAND kendi sitelerinden taranır. KURULUSLAR
listesindekiler Google Haberler'de `site:` ile aranır. IMF, OECD, Dünya Ekonomik Forumu ve Eurofound siteleri robotlara kapalıdır; engel aşılmaz, kurumların makineler
için açtığı resmî kayıtlar kullanılır: OECD, IMF ve Dünya Bankası için Crossref (DOI kaydı), Eurofound için AB Yayın Ofisi."""
import html
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor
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
    ("RAND", "https://www.rand.org/pubs/new.xml"),
]

KURULUSLAR = [("IMF", "imf.org"), ("Dünya Bankası", "worldbank.org"), ("Deloitte", "deloitte.com"), ("Dünya Ekonomik Forumu", "weforum.org"),
              ("OECD", "oecd.org"), ("UNESCO", "unesco.org")]
# Bütün yayınları yapay zekâ üzerinedir; başlıkta "AI" geçmesi aranmaz
YZ_KURUMU = {"Stanford HAI", "Ada Lovelace Institute"}
# McKinsey'nin toplumla ilgili bölümleri; şirket ve sektör danışmanlığı yazıları alınmaz
MCKINSEY = re.compile(r"/(mgi|people-and-organizational-performance|people-and-organization|public-sector|social-sector|education|healthcare|quantumblack)/")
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
    r"preparedness index \(|check out this job|job title|application process|official rules|\| (delhi|mumbai|bengaluru|hyderabad|pune|gurgaon|"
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


def _uygun(baslik: str, kurum: str = "") -> bool:
    return bool(kurum in YZ_KURUMU or _YZ_BASLIK.search(baslik) or ANA_RAPOR.search(baslik)) and not DISLA.search(baslik) and not GURULTU.search(baslik)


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


def _metin(url: str, sure: int = 25, **params) -> str:
    r = requests.get(url, headers=UA, timeout=sure, params=params or None)
    r.raise_for_status()
    return r.content.decode("utf-8", "replace")


def _duz(s: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", "", s)).split())


def _zaman(s: str, bicim: str):
    try:
        return time.strptime(s, bicim)
    except ValueError:
        return None


def _who() -> list[tuple]:
    veri = json.loads(_metin("https://www.who.int/api/news/publications", **{
        "$top": 20, "$orderby": "PublicationDateAndTime desc", "$select": "Title,PublicationDateAndTime,ItemDefaultUrl",
        "$filter": "contains(Title,'artificial intelligence') or contains(Title,'AI ')"}))
    return [("Dünya Sağlık Örgütü", _duz(x.get("Title") or ""), "https://www.who.int/publications/i/item" + x["ItemDefaultUrl"],
             _zaman((x.get("PublicationDateAndTime") or "")[:19], "%Y-%m-%dT%H:%M:%S")) for x in veri.get("value", []) if x.get("ItemDefaultUrl")]


def _brookings() -> list[tuple]:
    """Yalnız araştırma ve raporlar; görüş yazıları (commentary) alınmaz."""
    bas, out = (datetime.now(timezone.utc) - timedelta(days=TARAMA_GUN)).strftime("%Y-%m-%dT00:00:00"), []
    for sayfa in (1, 2, 3):
        L = json.loads(_metin("https://www.brookings.edu/wp-json/wp/v2/article", per_page=100, page=sayfa, after=bas, _fields="date_gmt,title,link,class_list"))
        out += [("Brookings", _duz(x["title"]["rendered"]), x["link"], _zaman(x["date_gmt"], "%Y-%m-%dT%H:%M:%S"))
                for x in L if "article-type-research" in x.get("class_list", [])]
        if len(L) < 100:
            break
    return out


def _mckinsey() -> list[tuple]:
    out = []
    for e in feedparser.parse(_metin("https://www.mckinsey.com/insights/rss")).entries:
        if MCKINSEY.search(e.get("link") or "") and not re.search(r"conversation with|podcast|interview", e.get("title") or "", re.I):
            out.append(("McKinsey", _duz(e["title"]), e["link"], e.get("published_parsed") or _zaman(e.get("published") or "", "%a, %d %b %Y")))
    return out


def _birlestir(ad: str, aciklama: str) -> str:
    return ad if not aciklama else f"{ad} {aciklama}" if ad.endswith(("?", "!")) else f"{ad}: {aciklama}"


def _ada() -> list[tuple]:
    """Başlıkları kısa ve imalıdır; konusu anlaşılsın diye kartın açıklaması başlığa eklenir."""
    out = []
    for blk in _metin("https://www.adalovelaceinstitute.org/our-work/library/").split('class="c-card__title"')[1:]:
        ad = re.search(r'href="([^"]+)">(.*?)</a>', blk, re.S)
        aciklama = re.search(r'c-card__excerpt">(.*?)</p>', blk, re.S)
        gun = re.search(r'c-card__extra-meta">\s*(\d{1,2} \w+ \d{4})', blk)
        if ad and gun:
            out.append(("Ada Lovelace Institute", _birlestir(_duz(ad[2]), _duz(aciklama[1]) if aciklama else ""), ad[1], _zaman(gun[1], "%d %B %Y")))
    return out


def _haritadan(kurum: str, harita: str, kok: str, yollar: tuple, tarih_bul) -> list[tuple]:
    """Site haritasında son günlerde değişen sayfalar açılır; yayın tarihi sayfanın kendisinden okunur (değişme tarihi yayın tarihi değildir)."""
    bas = (datetime.now(timezone.utc) - timedelta(days=TARAMA_GUN)).strftime("%Y-%m-%d")
    aday = []
    for u in re.findall(r"<url>(.*?)</url>", _metin(harita), re.S):
        adres, son = re.search(r"<loc>https?://[^/]+(/[^<]+)</loc>", u), re.search(r"<lastmod>([^<]+)", u)
        if adres and son and son[1][:10] >= bas and adres[1].startswith(yollar):
            aday.append((son[1], adres[1]))
    out = []
    for _, adres in sorted(aday, reverse=True)[:25]:
        try:
            sayfa = _metin(kok + adres)
        except requests.RequestException as e:
            print(f"[!] {kurum} {adres}: {e}", flush=True)
            continue
        ad = re.search(r"<title>(.*?)</title>", sayfa, re.S)
        if ad:
            out.append((kurum, _duz(ad[1]).split(" | ")[0], kok + adres, tarih_bul(sayfa)))
    return out


def _hai_tarih(sayfa: str):
    m = re.search(r">\s*Date\s*</div>\s*<div[^>]*>\s*(\w+ \d{1,2}, \d{4})", sayfa)
    return _zaman(m[1], "%B %d, %Y") if m else None


def _unicef_tarih(sayfa: str):
    m = re.search(r'field_publication_pub_date.{0,80}?datetime="(\d{4}-\d\d-\d\d)', sayfa, re.S) or re.search(r'published_time" content="(\d{4}-\d\d-\d\d)', sayfa)
    return _zaman(m[1], "%Y-%m-%d") if m else None


def _crossref(kurum: str, onek: str) -> list[tuple]:
    """Kurumun DOI kayıtları. Yayın günü yazılmamışsa ve ay aynıysa kayıt günü kullanılır."""
    time.sleep(3)  # Crossref art arda isteği reddeder
    bas, out = (datetime.now(timezone.utc) - timedelta(days=TARAMA_GUN)).strftime("%Y-%m-%d"), []
    veri = json.loads(_metin(f"https://api.crossref.org/prefixes/{onek}/works", 60, **{"query.title": "artificial intelligence AI", "rows": 40,
                             "filter": f"from-created-date:{bas}", "select": "title,DOI,created,published"}))
    for x in veri["message"]["items"]:
        kayit, yayim = x["created"]["date-time"][:10], (x.get("published") or {}).get("date-parts", [[]])[0]
        gun = "-".join(f"{int(n):02d}" for n in yayim if n)
        if x.get("title") and gun:
            out.append((kurum, _duz(x["title"][0]), "https://doi.org/" + x["DOI"], _zaman(gun if len(yayim) == 3 else kayit if kayit.startswith(gun) else "", "%Y-%m-%d")))
    return out


def _crossref_hepsi() -> list[tuple]:
    """Art arda sorulur; biri yanıt vermezse bir kez yeniden denenir, ötekiler etkilenmez."""
    out = []
    for kurum, onek in (("OECD", "10.1787"), ("IMF", "10.5089"), ("Dünya Bankası", "10.1596")):
        for deneme in (1, 2):
            try:
                out += _crossref(kurum, onek)
                break
            except requests.RequestException as e:
                print(f"[!] Crossref {kurum}, {deneme}. deneme: {e}", flush=True)
    return out


def _eurofound() -> list[tuple]:
    bas = (datetime.now(timezone.utc) - timedelta(days=TARAMA_GUN)).strftime("%Y-%m-%d")
    kaynak = "http://publications.europa.eu/resource/authority/"
    sorgu = f"""PREFIX cdm: <http://publications.europa.eu/ontology/cdm#>
SELECT DISTINCT ?w ?t ?d WHERE {{ ?w cdm:work_date_document ?d ; cdm:work_created_by_agent <{kaynak}corporate-body/EUROFOUND> .
?e cdm:expression_belongs_to_work ?w ; cdm:expression_uses_language <{kaynak}language/ENG> ; cdm:expression_title ?t .
FILTER(?d >= "{bas}"^^<http://www.w3.org/2001/XMLSchema#date>) }} ORDER BY DESC(?d) LIMIT 100"""
    veri = json.loads(_metin("https://publications.europa.eu/webapi/rdf/sparql", query=sorgu, format="application/sparql-results+json"))
    return [("Eurofound", _duz(b["t"]["value"]).replace(" : ", ": "), "https://op.europa.eu/en/publication-detail/-/publication/" + b["w"]["value"].rsplit("/", 1)[1],
             _zaman(b["d"]["value"][:10], "%Y-%m-%d")) for b in veri["results"]["bindings"]]


SITELER = [("ILO", _ilo), ("Eurofound", _eurofound), ("Crossref", _crossref_hepsi),
           ("Dünya Sağlık Örgütü", _who), ("Brookings", _brookings), ("McKinsey", _mckinsey), ("Ada Lovelace Institute", _ada),
           ("Stanford HAI", lambda: _haritadan("Stanford HAI", "https://hai.stanford.edu/sitemap.xml", "https://hai.stanford.edu", ("/policy/", "/ai-index/"), _hai_tarih)),
           ("UNICEF", lambda: _haritadan("UNICEF", "https://www.unicef.org/innocenti/sitemap.xml", "https://www.unicef.org", ("/innocenti/reports/",), _unicef_tarih))]


def topla(yol=None) -> int:
    veri = yukle(yol)
    var, simdi, n = {v["link"] for v in veri} | {(v["kurum"], v["baslik"]) for v in veri}, datetime.now(timezone.utc), 0
    isler = [(k, lambda k=k, u=u: _besleme(k, u)) for k, u in THINKTANKLER] + SITELER
    google = [(k, lambda k=k, a=a: _google(k, a)) for k, a in KURULUSLAR]
    with ThreadPoolExecutor(6) as havuz:  # ayrı siteler birlikte, Google sorguları sırayla
        bekleyen = [(ad, havuz.submit(al).result) for ad, al in isler]
    for ad, al in bekleyen + google:
        try:
            kayitlar = al()
        except requests.RequestException as e:
            print(f"[!] {ad}: {e}", flush=True)
            continue
        if not kayitlar:
            print(f"[!] {ad}: sayfadan hiç yayın okunamadı", flush=True)
        for kurum, baslik, link, z in kayitlar:
            baslik = " ".join((baslik or "").split())
            if not (baslik and link and z) or link in var or (kurum, baslik) in var or not _uygun(baslik, kurum):
                continue  # tarihsiz kayıt "güncel" sayılmaz
            t = datetime(*z[:6], tzinfo=timezone.utc)
            if simdi - timedelta(days=TARAMA_GUN) <= t <= simdi:
                veri.append({"kurum": kurum, "baslik": baslik, "link": link, "tarih": t.isoformat()})
                var |= {link, (kurum, baslik)}
                n += 1
    (yol or YOL).write_text(json.dumps(sorted(veri, key=lambda v: v["tarih"]), ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Yeni yayın: {n}")
    return n
