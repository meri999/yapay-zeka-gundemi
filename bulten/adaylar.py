"""Rapor adayları: haberleri olaylara toplar, önem sırasına dizer ve rapor bölümlerine dağıtır."""
import math
import re
from datetime import date

import pandas as pd

from . import aciklama, ceviri, dunya, kaynak, onem, rapor, secim, yayin
from .ortak import olaylar, tr_lower

ONE_CIKAN = 10  # 02 ve 04 için gösterilen aday (raporda 4'er haber var)
TEMA_BASINA = 3  # 04'te aynı İngilizce aramadan en çok bu kadar haber
DIL_BASINA = 2  # 02 ve 04'te aynı yabancı dilden en çok bu kadar haber
KAPAK = 4
RAPOR_ONERI = 4  # 02'de kurum raporlarına ayrılan yer (kullanıcının 23 Aralık 2026 kararı)
KARAR_PUANI = 5  # toplumu ilgilendiren, alınmış kamu kararı
KAYNAK_TAVANI = 4  # kaynak sayısı ikinci planda: 16 kaynaktan sonrası puan getirmez
KURULUS_PUANI = 4  # 16 kaynakta çıkmış olmaya denk


_KONU_ADI = re.compile(r"(?:(?:generat[iı]ve|art[iı]f[iı]c[iı]al|[iı]ntell[iı]gence|a[iı])[\s()&-]*)+")


# "ı" büyük-küçük harf ayrımı kapalıyken "i" ile eşleşir: harfler ayrımlı aranır. ö, ü ve ç başka dillerde de var, alınmaz.
_TURKCE = re.compile(r"[ğışĞİŞ]|\b(?i:yapay|zek[aâ]|ve|ile|için|bir|yeni|göre|oldu)\b")


def _gun(t) -> date:
    t = pd.Timestamp(t)
    return (t.tz_convert("Europe/Istanbul") if t.tzinfo else t).date()


def _yalin(baslik: str) -> str:
    return re.sub(r"[\W_]+", " ", re.sub(r"^(full report: |the )+", "", tr_lower(baslik))).strip()


def _yayinlar(bas: date, bit: date) -> list[dict]:
    """Aralıktaki yapay zekâ konulu think-tank ve kuruluş yayınları. Yalnız konu adından oluşan başlık alınmaz. Aynı kurumun
    başlığı aynı olan ya da yalnız alt başlığı eksik kayıtları tek yayındır; kurumun kendi bağlantısı Google'ınkinden önce gelir."""
    out = []
    for r in sorted(yayin.yukle(), key=lambda r: "news.google." in r["link"]):
        ad = _yalin(r["baslik"])
        if not bas <= _gun(r["tarih"]) <= bit or _KONU_ADI.fullmatch(tr_lower(r["baslik"])):
            continue
        es = next((h for h in out if h["kaynak"] == r["kurum"] and (ad == h["yalin"] or min(len(ad), len(h["yalin"])) >= 20
                                                                 and (ad.startswith(h["yalin"]) or h["yalin"].startswith(ad)))), None)
        if es:
            es["linkler"].append(r["link"])
            es["esler"].append(r["baslik"])
        else:
            out.append({"baslik": r["baslik"], "link": r["link"], "kaynak": r["kurum"], "tarih": pd.Timestamp(r["tarih"]), "yalin": ad, "esler": [],
                        "linkler": [r["link"]], "kaynaklar": [r["kurum"]], "anahtar": "", "yayin": True})
    return out


_DURAK = set("artif intel about after with will that this from their could more what when have your says into than "
             "they over been amid does were".split())


def _govdeler(baslik: str) -> set:
    b = re.sub(r"(?<=\d)[.,](?=\d)", "", baslik.lower())  # 8,400 tek sözcüktür
    return {w[:5] for w in re.findall(r"[^\W_]{4,}", b)} - _DURAK


def _birlestir(liste: list[dict]) -> list[dict]:
    """Aynı olayı farklı sözcüklerle veren İngilizce haberleri birleştirir: en çok 4 gün arayla ve en az 3 ortak
    sözcükle. Çok kaynaklı olay temsilci kalır."""
    out = []
    for h in liste:
        g = _govdeler(h["baslik"])
        for x, xg in out:
            ortak = len(g & xg)
            if ortak >= 3 and ortak / min(len(g), len(xg)) >= 0.4 and abs((_gun(h["tarih"]) - _gun(x["tarih"])).days) <= 4:
                x["linkler"] = x["linkler"] + h["linkler"]
                x["kaynaklar"] = list(dict.fromkeys(x["kaynaklar"] + h["kaynaklar"]))
                break
        else:
            out.append((dict(h), g))
    return [x for x, _ in out]


# Toplumu ilgilendiren haber: başlıkta aile, eğitim, çalışma, sağlık, mahremiyet, kültür gibi bir konu geçer
_TOPLUM = re.compile(
    r"\b(child|kid|teen|youth|young|parent|famil|mother|father|bab(y|ies)|school|student|teacher|classroom|universit|"
    r"college|educat|homework|worker|layoff|jobs?\b|unemploy|labou?r|employee|wage|union|patient|health|therap|suicid|lonel|"
    r"elder|older|senior|aging|ageing|dementia|disab|women|girls|gender|privacy|deepfake|abuse|scam|toys?\b|companion|"
    r"relationship|dating|marriage|relig|church|faith|artist|music|author|copyright|culture|museum|journalis|misinformation|"
    r"disinformation|social media|communit|poverty|inequal|housing|citizen|consumer|public trust|gen z|"
    r"çocuk|genç|aile|anne|baba|okul|öğrenci|öğretmen|üniversite|eğitim|işçi|çalışan|istihdam|işsiz|işten|meslek|hasta|sağlık|"
    r"psikolo|yalnız|yaşlı|engelli|kadın|mahremiyet|istismar|dolandır|evlilik|din|sanatçı|müzi|şarkı|telif|kültür|gazeteci|toplum)", re.I)
# Önem: kamu kurumu ya da uluslararası kuruluş kararı, yeni veri ya da rapor
_KURUM = re.compile(
    r"\b(government|ministry|minister|parliament|senate|congress|commission|court|lawmakers?|regulators?|governor|president|"
    r"bakan|meclis|tbmm|komisyon|mahkeme|cumhurbaşkan)", re.I)
# Uluslararası kuruluş, AB kurumu ve bağımsız düzenleyici: az kaynakta çıksa da öne alınır (kullanıcının 22 Aralık 2026 kararı).
# Kısaltmalar büyük harfle aranır: "Who is..." WHO değildir.
_KURULUS = re.compile(
    r"\b(EU|UN|WEF|UNESCO|UNICEF|ILO|OECD|WHO|IMF|WTO|WIPO|BIS|ECB|BoE|G7|G20|FTC|NIST|ICO|CNIL|AEPD|NCMEC|BM|AB(?! \d)|OSCE|"
    r"(?i:european (union|commission|parliament|council|central bank)|council of europe|united nations|world bank|"
    r"world health organi[sz]ation|international labou?r organi[sz]ation|bank of england|federal reserve|ofcom|childlight|"
    r"digital fairness act|world economic forum|dünya ekonomik forumu|member states|eu countries|"
    r"avrupa (birliği|komisyonu|parlamentosu|konseyi)|birleşmiş milletler|dünya bankası|dünya sağlık örgütü))\b")
# Kurumun adını anan ama haber olmayan yorum ve rehber yazıları
_YORUM = re.compile(r"\bby .*(esq|\| )|podcast|webinar|what .* requires?|what .* means|key (lessons|takeaways|compliance)|checklist|"
                    r"toolkit|compliance|\bguide\b|must know|need to know|in-depth|explained|comparison|^(who|how|why)\b|lessons from", re.I)
_ARASTIRMA = re.compile(r"\b(study|survey|report|index|poll|outlook)\b", re.I)
_VERI = re.compile(r"\b(report|study|survey|data|index|statistics|poll|finds|percent|rapor|araştırma|anket|veri|endeks|yüzde)\b|%", re.I)


_YZ = re.compile(
    r"\b(ai|a\.i|genai|artificial intelligence|chatbots?|chatgpt|gpt|openai|anthropic|claude|gemini|copilot|grok|deepseek|qwen|"
    r"nvidia|llms?|algorithm\w*|deepfakes?|robots?|humanoid|chip\w*|automat\w*|yapay zek\w*|robot\w*|algoritma\w*)\b", re.I)


_DERLEME = re.compile(r"news headlines|headlines for|week ahead|morning (brief|bid)|things to know|günün (haber|başlık)", re.I)


def _toplum(h: dict) -> bool:
    return bool(_TOPLUM.search(h["baslik"])) or onem.toplum(h["baslik"])


def _karar(h: dict) -> int:
    return onem.karar(h["baslik"])


def _etiket(h: dict) -> str:
    return "Yayın" if h.get("yayin") else ""


def _toplumdan(h: dict) -> bool:
    return _toplum(h) and not h["sirket"]


# Raporu "Önemli başlıklar"a önerilen kurumlar; danışmanlık şirketleri burada değildir
_RAPOR_KURUMU = {"OECD", "ILO", "UNICEF", "UNESCO", "Dünya Sağlık Örgütü", "Eurofound", "IMF", "Dünya Bankası", "Dünya Ekonomik Forumu",
                 "Pew Research Center", "Stanford HAI", "Ada Lovelace Institute", "Brookings", "RAND"}
_RAPOR_KONUSU = re.compile(r"employment|workplace|workforce|skills|learning|young people|digital divide|ethics|human rights", re.I)


def _onemli_rapor(h: dict) -> bool:
    """Tanınmış kurumun toplumu ilgilendiren raporu."""
    return bool(h.get("yayin")) and h["kaynak"] in _RAPOR_KURUMU and (_toplum(h) or bool(_RAPOR_KONUSU.search(h["baslik"])))


def _kurulus(h: dict) -> bool:
    """Haberin konusu ya da yayımlayanı uluslararası kuruluş ya da düzenleyici mi, yoksa kendisi bir yayın mı?
    Deloitte kayıtlarının çoğu tanıtım sayfası, Dünya Ekonomik Forumu kayıtlarının çoğu görüş yazısıdır: yalnız araştırma ve rapor olanlar sayılır."""
    if h.get("yayin") and (h["kaynak"] != "Deloitte" or _ARASTIRMA.search(h["baslik"])):
        return True
    return (not _YORUM.search(h["baslik"]) and bool(_KURULUS.search(h["baslik"]))) or any(
        _KURULUS.fullmatch(k) and (k != "World Economic Forum" or _ARASTIRMA.search(h["baslik"])) for k in h["kaynaklar"])


def _onem(h: dict) -> tuple:
    """Toplumu ilgilendiren alınmış kamu kararı `KARAR_PUANI`, öneri ya da toplum dışı karar 2 + uluslararası kuruluş ya da
    düzenleyici `KURULUS_PUANI` + kaynak sayısı (her katlanışta 1, en çok `KAYNAK_TAVANI`) + kamu kurumu 1 + veri ya da rapor 1
    + toplum konusu 1. Yapay zekâdan söz etmeyen başlık ve yerel etkinlik 3, günün derlemesi 4, yorum ya da rehber 2 puan yitirir."""
    b = h["baslik"]
    k, t = _karar(h), _toplum(h)
    yorum = bool(_YORUM.search(b)) and not h.get("yayin")
    karar = 0 if yorum else KARAR_PUANI if k == 2 and t else 2 if k == 2 or k and t else 0
    return (min(math.log2(max(len(h["kaynaklar"]), 1)), KAYNAK_TAVANI) + karar - 2 * yorum + bool(_KURUM.search(b))
            + KURULUS_PUANI * _kurulus(h) + bool(_VERI.search(b) or h.get("yayin"))
            + t - 3 * (not (h.get("yayin") or _YZ.search(b) or onem.yapay_zeka(b))) - 3 * onem.yerel(b) - 4 * bool(_DERLEME.search(b)), len(h["linkler"]), h["tarih"])


def _sec(liste: list[dict], n: int, uygun, kurum: int, dil: int, secilen: list[dict], tema: int | None = None) -> list[dict]:
    """Önem sırasındaki listeden en çok `n` haber seçer. Kuruluşlar, tek yabancı dil ve tek arama yerleri dolduramaz;
    Türkçe haberlere sınır yoktur. `secilen`, daha önce seçilenlerdir; aynı olay yeniden seçilmez."""
    out, say = [], {}
    for h in liste:
        if len(out) == n:
            break
        sinir = {"kurum": kurum} if _kurulus(h) else {}
        if h.get("dil", "en") not in ("en", "tr"):
            sinir[h["dil"]] = dil
        elif tema and h["anahtar"] not in ("", "kural"):
            sinir[h["anahtar"]] = tema
        if h.get("secildi") or not uygun(h) or any(say.get(a, 0) >= s for a, s in sinir.items()):
            continue
        if any(_ayni_olay(h, x) for x in secilen + out):
            continue
        for a in sinir:
            say[a] = say.get(a, 0) + 1
        h["secildi"] = True
        out.append(h)
    return out


# Olayı ayırt etmeyen sözcükler ve pek çok haberde geçen şirket adları
_GENEL = set("the and for with from into over its new use uses using that this after says para uma como las los del por con les des "
             "une dans pour und der die das für mit per che della para nas nos una que uso bir ve ile için yeni yapay zekâ zeka "
             "artif intel intelig inteligencia artificial künst".split())
_SIRKET = {"Google", "OpenAI", "Anthropic", "Microsoft", "Meta", "Nvidia", "Apple", "Amazon", "Gemini", "ChatGPT", "Claude",
           "Artificial", "Intelligence", "Yapay", "Zeka", "Zekâ"}


def _kokler(baslik: str) -> set:
    return {w.removesuffix("s")[:5] for w in re.findall(r"[^\W\d_]{3,}", baslik.lower()) if w not in _GENEL} - _GENEL


def _ayni_olay(a: dict, b: dict) -> bool:
    """Öne çıkanlarda aynı olay iki kez yer almasın: aynı dilde 3 ortak sözcük, farklı dillerde ortak özel ad."""
    if a.get("dil", "en") == b.get("dil", "en"):
        return len(_kokler(a["baslik"]) & _kokler(b["baslik"])) >= 3
    ad = lambda h: set(re.findall(r"\b[A-ZÇĞİÖŞÜ][^\W\d_]{3,}", h["baslik"])) - _SIRKET
    return bool(ad(a) & ad(b))


def _bolumle(liste: list[dict]) -> list[dict]:
    """Haberleri rapor sırasıyla bölümlere dağıtır; her bölümün içi önem sırasıdır. Bir haber tek bölümde görünür.
    02 dönemin en önemlileri (ilk dördü kapaktır), 04 toplum açısından en önemli gelişmeler, gerisi 05."""
    L = []
    for h in liste:
        # Kural aramasından gelen ama karar anlatmayan başlık düzenleme sayılmaz
        anahtar = "" if h["anahtar"] == "kural" and not _karar(h) else h["anahtar"]
        L.append({**h, "bolum": rapor.bolum_oner(h["baslik"], anahtar), "model": rapor.model_haberi(h["baslik"], anahtar),
                  "sirket": rapor.sirket_haberi(h["baslik"], anahtar)})
    L.sort(key=_onem, reverse=True)
    haber = lambda h: not h["model"] and not h.get("yayin")
    kapak = _sec(L, KAPAK, haber, KAPAK // 2, 1, [])
    for h in kapak:
        h["kapak"] = True
    kapak += _sec(L, RAPOR_ONERI, _onemli_rapor, RAPOR_ONERI, DIL_BASINA, kapak)
    kalan = ONE_CIKAN - len(kapak)
    kapak += _sec(L, kalan, haber, (kalan + 1) // 2, DIL_BASINA, kapak)
    toplum = _sec(L, ONE_CIKAN, _toplumdan, ONE_CIKAN // 2, DIL_BASINA, kapak, TEMA_BASINA)
    for bolum, secilen in (("basliklar", kapak), ("haberler", toplum)):
        for h in secilen:
            h["bolum"] = bolum
    sira = list(rapor.BOLUMLER)
    return sorted(L, key=lambda h: (sira.index(h["bolum"]), not h.get("kapak")))


def _olaylar(df: pd.DataFrame) -> list[dict]:
    """Tablodaki haberler; benzer başlıklar tek olaydır (`linkler` hepsini taşır)."""
    ek = {s: dict(zip(df["link"], df[s])) for s in ("anahtar", "dil") if s in df.columns}
    return [{**h, "anahtar": ek.get("anahtar", {}).get(h["link"], ""), "dil": ek.get("dil", {}).get(h["link"], "en")} for h in olaylar(df)]


def _cevir(h: dict, ceviri: dict, uye: dict) -> None:
    """Başlığı Türkçesiyle değiştirir; özgün başlık `asil_baslik`tadır. Kümede çevirisi olan ilk haber gösterilir:
    olaya yeni bir haber eklenince çeviri kaybolmaz."""
    h["cevrildi"], h["asil_baslik"] = bool(h.get("turkce")), ""
    if h["cevrildi"]:
        return
    if h["baslik"] not in ceviri:
        r = next((uye[l] for l in h["linkler"] if l in uye and uye[l].title in ceviri), None)
        if r is None:
            return
        h |= {"baslik": r.title, "link": r.link, "tarih": r.published,
              "kaynaklar": [r.source] + [k for k in h["kaynaklar"] if k != r.source]}
    h |= {"asil_baslik": h["baslik"], "baslik": ceviri[h["baslik"]], "cevrildi": True}


def _kaynak_sec(h: dict, uye: dict) -> None:
    """Olayı veren yayınlardan en kurumsal ve en tanınanını seçer; bağlantı ve tarih de onundur. Başlığının yarısı
    tutmayan üye alınmaz: gevşek kümede başka bir habere atıf verilmesin."""
    ilk = uye.get(h["link"])
    if ilk is None:
        return
    k = _kokler(ilk.title)

    def ayni(r):
        x = _kokler(r.title)
        return len(k & x) >= 3 and len(k & x) / min(len(k), len(x)) >= 0.5

    uygun = [ilk] + [r for r in (uye.get(l) for l in h["linkler"] if l != h["link"]) if r is not None and ayni(r)]
    r = min(uygun, key=lambda r: kaynak.sira(r.source))  # eşitlikte ilk haber kalır
    h |= {"link": r.link, "tarih": r.published, "kaynak": r.source}


def adaylar(donem: str) -> list[dict]:
    """Dönemin adayları tek listede: dünya basını, Türkçe haberler ve yayınlar; rapor bölümlerine göre, önem sırasıyla.
    Aynı olayın İngilizce ve Türkçe haberi eşleştirilmez, ayrı satırda durur."""
    bas, bit = rapor.aralik(donem)
    ceviriler, aciklamalar = ceviri.yukle(), aciklama.yukle()
    df = dunya.yukle(bas, bit, dunya.DB)
    uye = {r.link: r for r in df.itertuples()}
    yabanci = _birlestir(sorted(_olaylar(df[df["dil"] == "en"]), key=lambda h: len(h["kaynaklar"]), reverse=True))
    yerli = [{**h, "anahtar": "", "dil": "tr", "turkce": True} if _TURKCE.search(h["baslik"]) else {**h, "dil": "en"}
             for h in _olaylar(df[df["dil"] == "tr"])]
    tekil = {}
    for h in yabanci + yerli + _yayinlar(bas, bit):
        tekil.setdefault(h["link"], h)
    liste = _bolumle(list(tekil.values()))
    for h in liste:
        adlar = [h["baslik"], *h.get("esler", [])]
        if h.get("yayin"):
            h["baslik"] = next((b for b in adlar if b in ceviriler), h["baslik"])
        _cevir(h, ceviriler, uye)
        h["kaynak"] = h["kaynaklar"][0]
        basliklar = [h["asil_baslik"] or h["baslik"], *adlar, *(uye[l].title for l in h["linkler"] if l in uye)]
        h["basliklar"] = basliklar
        h["aciklama"] = next((aciklamalar[b] for b in basliklar if b in aciklamalar), "")
        _kaynak_sec(h, uye)
    secim.isaretle(liste, secim.yukle().get(donem, []))
    return liste
