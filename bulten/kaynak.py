"""Kaynak önceliği: aynı olayı veren yayınlardan en kurumsal ve en tanınanı gösterilir ve ona atıf verilir."""
import re

_SIRA = [re.compile(r"(?:" + d + r")$", re.I) for d in (
    # Kurumun kendisi
    r"unesco|unicef|oecd|ilo|international labour organization|who|world health organization.*|united nations|un news|european (commission|parliament|union).*|"
    r"(www\.)?coe\.int|council of europe|avrupa komisyonu|imf.*|world bank.*|dünya bankası|nist|ftc|ofcom|europol|.*\.gov(\.\w+)?|gov\.uk|"
    r".* (bakanlığı|başkanlığı|kurumu)|tbmm|tüik|tübitak|resm[iî] gazete|pew research center|world economic forum|nature|science",
    # Ajanslar, kamu yayıncıları ve başlıca gazeteler
    r"reuters.*|ap news|associated press|the associated press|afp|bbc.*|anadolu ajansı|aa (güncel|ekonomi|\w+)|trt haber|trt world|"
    r"(the )?new york times|the guardian|financial times|wsj|the wall street journal|the washington post|bloomberg(\.com| law.*)?|the economist|"
    r"npr|pbs.*|cnn(\.com)?|yonhap.*|kyodo.*|nhk.*|xinhua.*|dw(\.com)?|france ?24|le monde.*|al jazeera.*|agência brasil|euronews(\.com)?|cbc.*|"
    r"abc news.*|scientific american|mit technology review|associated press.*|bbc türkçe",
    # Tanınan ulusal yayınlar ile konu yayınları
    r"cnbc|cnbc-e|cbs news|nbc news|axios|politico.*|the hill|forbes.*|fortune|time( magazine)?|newsweek|the verge|techcrunch|wired|ars technica|"
    r"engadget|cnet|zdnet|the register|the independent|the times|the telegraph|sky news|los angeles times|usa today|business insider|"
    r"south china morning post|the straits times|cna|the korea (herald|times)|korea joongang daily|the japan times|the times of india|the hindu|"
    r"the indian express|hindustan times|the globe and mail|the australian|smh.*|the boston globe|the conversation|education week|chalkbeat|"
    r"times higher education|inside higher ed|tech policy press|iapp|openai|anthropic|microsoft.*|blog\.google|google|nvidia.*|"
    r"hürriyet.*|milliyet|habertürk|ntv.*|cnn türk|cumhuriyet|sabah|dünya( gazetesi)?|bloomberght|ekonomim|yeni şafak|karar|t24|sözcü.*|"
    r"dha.*|iha.*|independent türkçe|gazete oksijen|webrazzi|the decoder|phys\.org|eurekalert!",
)]
# Başka yayınların haberini aktaran siteler ve sosyal medya
_AKTARAN = re.compile(r"(?:.*yahoo.*|msn.*|aol.*|newsbreak.*|vietnam\.vn|biggo.*|instagram|facebook|linkedin|medium|digg|tradingview|newswav|"
                      r"oecd ai policy observatory|reddit|x\.com|youtube|haberler|son dakika|benzinga|beincrypto|crypto.*|coin.*|.*token.*)$", re.I)


def sira(ad: str) -> int:
    """0 en öncelikli; tanınmayan yayın 3, aktaran site 4."""
    ad = (ad or "").strip()
    return next((i for i, d in enumerate(_SIRA) if d.match(ad)), 4 if _AKTARAN.match(ad) else 3)
