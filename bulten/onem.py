"""Yapay Zekâ Raporu: başlıktan önem işaretleri. Birim toplum birimi olduğu için en çok toplumu ilgilendiren, alınmış
kamu kararları (yasa, yasak, yönerge, mahkeme kararı) öne çıkar. Desenler taranan on iki dilin hepsini kapsar
(İngilizce, Türkçe, Portekizce, İspanyolca, Fransızca, Almanca, İtalyanca, Japonca, Korece, Arapça, Çince, Vietnamca)."""
import re

DILLER = {"pt": "Portekizce", "es": "İspanyolca", "fr": "Fransızca", "de": "Almanca", "it": "İtalyanca", "ja": "Japonca",
          "ko": "Korece", "ar": "Arapça", "zh": "Çince", "vi": "Vietnamca", "tr": "Türkçe"}

# Latin harfli yabancı dillerin sözcük kökleri `\b` ile, Japonca, Korece ve Arapça ise sözcük sınırı olmadan aranır
_TOPLUM = re.compile(
    r"\b(escola|alun[oa]|crian[çc]|adolescent|educa[çc]|professor|fam[ií]lia|trabalhador|empreg|idos[oa]|sa[úu]de|privacidad|"
    r"escuela|ni[ñn][oa]|menores|docente|estudiant|educaci[óo]n|trabajador|empleo|mayores|salud|mujer|aula|"
    r"[ée]cole|[ée]l[èe]ve|enfant|mineur|enseignant|famille|salari[ée]|sant[ée]\b|emploi|vie priv[ée]e|"
    r"schul|kinder|jugend|sch[üu]ler|lehrer|bildung|besch[äa]ftigt|arbeitnehmer|pflege|gesundheit|datenschutz|"
    r"scuol|minori|bambin|student|docent|famigli|lavorator|lavoro|anzian|salute|human rights|fundamental rights|"
    r"civil rights)|学校|教育|子ども|子供|児童|生徒|学生|労働|高齢|学習|학교|교육|아동|어린이|청소년|학생|노동|노인|수업|"
    r"儿童|未成年人|劳动|老年|隐私|肖像|明星|trẻ em|học sinh|trường học|giáo dục|lao động|gia đình|an ninh dữ liệu|dữ liệu cá nhân|المدارس|التعليم|الأطفال|الطلاب|الأسرة|العمال|القصر", re.I)
_YZ = re.compile(
    r"\b(IA|KI|(?i:intelig[êe]ncia artificial|inteligencia artificial|intelligence artificielle|künstliche\w* intelligenz|"
    r"intelligenza artificiale))\b|AI|人工知能|人工智能|trí tuệ nhân tạo|인공지능|الذكاء الاصطناعي")
# Karar veren ya da kural koyan kamu: kurum, yasa türü sözcüğü ya da ülke
_KAMU = re.compile(
    r"\b(government|ministry|minister|parliament|senate|congress|commission|court|judge|lawmakers?|regulators?|governor|assembly|"
    r"council|laws?|bill|legislation|guidelines?|regulations?|decree|(?:executive|court) order|act\b|"
    r"school (?:district|board)s?|state|city|EU|UK|U\.S\.|"
    r"new york|california|texas|florida|illinois|colorado|china|india|vietnam|philippines?|indonesia|malaysia|singapore|japan|"
    r"south korea|korea|australia|new zealand|canada|brazil|mexico|chile|peru|argentina|colombia|kenya|nigeria|ghana|"
    r"south africa|egypt|france|germany|italy|spain|ireland|denmark|norway|sweden|finland|netherlands|poland|greece|britain|"
    r"turkey|türkiye|russia|ukraine|"
    r"MEC|CNE|minist[ée]rio|governo|senado|c[âa]mara|lei|diretriz(?:es)?|regras|normas?|decreto|"
    r"gobierno|congreso|ley|directrices|reglamento|"
    r"minist[èe]re|gouvernement|assembl[ée]e|s[ée]nat|loi|d[ée]cret|"
    r"\w*ministerium|bundes\w*|regierung|landtag|\w*gesetz\w*|kultusminister\w*|"
    r"ministero|garante|legge|linee guida|"
    r"MEB|YÖK|KVKK|TBMM|bakan\w*|meclis\w*|mahkeme\w*|yasa(?!k)\w*|kanun\w*|yönerge\w*|yönetmeli\w*|genelge\w*|resm[iî] gazete\w*|"
    r"birliği|hükümet\w*)\b|政府|文科省|文部科学省|厚労省|省が|国会|法案|法律|指針|ガイドライン|条例|网信办|教育部|法院|条例|规定|办法|quốc hội|chính phủ|luật|nghị định|정부|교육부|교육청|국회|"
    r"가이드라인|법안|وزارة|حكومة|قانون|البرلمان|مجلس", re.I)
_KARAR = re.compile(
    r"\b(bans?|banned|prohibit(?:s|ed)|outlaw(?:s|ed)|restricts?|restricted|pass(?:es|ed)|approve[sd]|adopt(?:s|ed)|enact(?:s|ed)|"
    r"sign(?:s|ed)|mandate[sd]|block(?:s|ed)|fine[sd]|rule[sd] (?:that|against)|(?:takes?|came|comes?|enters?) (?:effect|into (?:force|effect))|"
    r"strengthens|finali[sz]e[sd]|establishe[sd]|(?:issue|publishe?|release|set|unveil)s?d? .*(?:guidelines?|rules|guidance|directive|framework|standards)|"
    r"(?:guidelines?|rules) (?:issued|published|released)|creat(?:es|ed|ion) .*(?:council|agency|regulator)|opens consultation|"
    r"aprova\w*|homologa\w*|pro[íi]be\w*|sanciona\w*|estabelece\w*|regulamenta\w*|define regras|cria regras|entra em vigor|"
    r"aprueba\w*|aprob[óo]\w*|proh[íi]be\w*|promulga\w*|establece\w*|entra en vigor|"
    r"interdit|adopte\w*|promulgu\w*|encadre|entre en vigueur|"
    r"verbietet|beschlie(?:ß|ss)t|beschlossen|verabschiedet|tritt in kraft|erl[äa]sst|"
    r"vieta|approva\w*|entra in vigore|"
    r"yasakla\w*|yasak getir\w*|yasaklıyor|kabul edildi|kabul etti|yürürlüğe|yayımladı|yayımlandı|yayınladı|yayınlandı|onayla\w*|"
    r"yasalaş\w*|karar verdi|zorunlu (?:hale|oldu)\w*|düzenleme getir\w*)(?!\w)|发布|出台|印发|通过|thông qua (?:\d+ )?(?:luật|nghị quyết)|ban hành|có hiệu lực|cấm|禁止|可決|成立|施行|策定|義務化|금지|통과|의결|시행|제정|배포|"
    r"의무화|يحظر|تحظر|يقر|تقر|تعتمد|يعتمد|أقر", re.I)
_SIRKET = re.compile(r"^(?:google|openai|anthropic|microsoft|meta|nvidia|apple|amazon|tidal|spotify|signal|united|tiktok|youtube|x)\b", re.I)
# Tek bir okul bölgesinin ya da ilçenin kararı ülke ölçeğinde bir düzenleme değildir
_YEREL_KARAR = re.compile(r"\b(?:city|public|county|high|area) schools?\b|school (?:district|board|committee)|\btownship\b", re.I)
# Henüz alınmamış karar: çağrı, öneri, tartışma
_ONERI = re.compile(
    r"\b(calls?|call(?:ed|ing)|urge[sd]?|propos\w*|could|may|might|would|should|consider\w*|weigh\w*|plans?|planning|wants?|seeks?|"
    r"debate\w*|draft|push(?:es)?|demand\w*|defende|pede|quer|plantea\w*|pide|quiere|veut|souhaite|favorable|demande|"
    r"fordert\w*|will|soll|chiede|vuole|proposta|öner\w*|çağrı\w*|istedi|isteniyor|tartış\w*|hazırlan\w*|taslak\w*|gündemde)\b|"
    r"\?|建议|征求意见|dự thảo|đề xuất|提言|求める|検討|촉구|추진|제안|검토|يدعو|تدعو|مشروع", re.I)
# Yerel etkinlik duyurusu; yurt içinden de yurt dışından da gelse rapor haberi değildir
_YEREL = re.compile(
    r"\b(belediye\w*|kaymakam\w*|il müdür\w*|ilçe\w*|atölye\w*|seminer\w*|söyleşi\w*|çalıştay\w*|konferans\w*|kurs\w*|fuar\w*|"
    r"workshop|open day|training (?:for|programme|program))\b|['’][dt][ea]\w* .*(?:eğitimi|semineri|zirvesi)", re.I)
_RAKAM = re.compile(
    r"%\s?\d+(?:[.,]\d+)*|\d+(?:[.,]\d+)*\s?%|yüzde \d+(?:[.,]\d+)*|"
    r"[$€£]?\d+(?:[.,]\d+)*\s(?:million|billion|trillion|milyon|milyar|trilyon|milh[õo]es|bilh[õo]es|millones|Millionen|Milliarden|milioni|miliardi)\b", re.I)


def toplum(b: str) -> bool:
    return bool(_TOPLUM.search(b))


def yapay_zeka(b: str) -> bool:
    return bool(_YZ.search(b))


def karar(b: str) -> int:
    """2: kamunun aldığı karar, 1: öneri, yerel ya da kamu dışı karar, 0: karar haberi değil."""
    if not _KARAR.search(b):
        return 0
    return 2 if _KAMU.search(b) and not _ONERI.search(b) and not _SIRKET.search(b) and not _YEREL_KARAR.search(b) else 1


def yerel(b: str) -> bool:
    return bool(_YEREL.search(b)) and karar(b) < 2


def rakam(b: str) -> str:
    """Başlıkta geçen yüzde ya da büyük sayı, başlıktaki yazımıyla."""
    m = _RAKAM.search(b)
    return m.group(0) if m else ""


_KONULAR = [(ad, re.compile(d, re.I)) for ad, d in (
    ("Eğitim", r"\b(school|student|teacher|classroom|educat|universit|homework|exam\b|okul|öğrenci|öğretmen|eğitim|üniversite|sınav|"
               r"escola|educa[çc]|escuela|estudiant|[ée]cole|[ée]l[èe]ve|schul|sch[üu]ler|scuol)|学校|教育|학교|교육|المدارس|التعليم|học sinh|giáo dục"),
    ("Çocuk ve güvenlik", r"\b(child|kid|teen|minors?\b|toys?\b|çocuk|istismar|oyuncak|crian[çc]|ni[ñn][oa]|menores|enfant|kinder|bambin)|"
                          r"儿童|未成年|子ども|아동|الأطفال|trẻ em"),
    ("İşgücü", r"\b(jobs?\b|worker|employ|layoff|labou?r|workforce|wage|işçi|istihdam|çalışan|işten|işsiz|trabalh|trabaj|empleo|"
               r"salari[ée]|besch[äa]ftigt|lavorator)|노동|労働|劳动|lao động"),
    ("Sağlık", r"\b(health|patient|hospital|medical|drug|sağlık|hasta|sa[úu]de|salud|sant[ée]\b|gesundheit)"),
    ("Kültür ve telif", r"\b(copyright|music|song|artist|author|publisher|telif|müzi|şarkı|sanat|direitos autorais|urheber)"),
    ("Mahremiyet", r"\b(privacy|personal data|mahremiyet|kişisel veri|privacidad|datenschutz)|隐私|dữ liệu"),
)]
_BOLUM_KONUSU = {"kisa_duzenleme": "Düzenleme", "kisa_sirketler": "Piyasa", "kisa_bilim": "Bilim", "modeller": "Model"}


def konu(b: str, bolum: str = "") -> str:
    """Rapordaki kısa konu etiketi (Eğitim, İşgücü, Düzenleme gibi)."""
    for ad, desen in _KONULAR:
        if desen.search(b):
            return ad
    return _BOLUM_KONUSU.get(bolum) or ("Düzenleme" if karar(b) else "Toplum")
