# Dünyadan: Yapay Zekâ Gündemi: çalışma notları

Depo ve sayfa **herkese açıktır**: kişisel bilgi, kurum içi not ve başka uygulamaların verisi buraya konmaz. Kullanıcıyla Türkçe konuş; kullanıcı istemeden commit ve push yapma. Göndermeden önce `git pull --rebase` (otomatik iş her gün veri ekler).

## Kararlar
- Dönem ayın 15'inde başlar, sonraki ayın 14'ünde biter; dosya adı başladığı aydır (`2026-12`), sayfada ve Word'de ay adı değil "15 Aralık-15 Ocak" yazar (kullanıcının 30 Aralık 2026 kararı). 15'indeki haber yalnız yeni dönemdedir. Eski 15 günlük adları (`2026-12-1`, `2026-12-2`) `islem.py` ve `sayfa.js` çevirir. Sayfadaki ilk dönem Kasım 2026'dır (15 Kasım-14 Aralık); 1-14 Aralık'ın seçimi oradadır. İki sayfa: "Haber seç" ve "Rapor"; Word yalnız "Rapor"dan iner.
- 02 "Önemli başlıklar" (eski adı "Dönemin başlıkları") önerileri "Haber seç"te liste, Word'de kare kutudur. 04'te haber sayısı sınırı yoktur. "Rapor"da her haberin yanında "Bölüm" menüsü vardır (kullanıcının 1 Ocak 2027 kararı): haber raporda kalır, seçilen bölüme geçer. "Çıkar" haberi rapordan kaldırır. "Haber seç"te menü yoktur.
- Sayfa yalnız seçim içindir, tasarım Word'dedir (kullanıcının 1 Ocak 2027 kararı): kapak, dönem özeti, gösterge ve "Neden önemli?" kutuları, "aday" etiketi sayfada gösterilmez. "Rapor" haber sayılı düz listedir; açıklama başlığa tıklanınca açılır.
- 05'in alt başlıkları: Düzenleme ve hukuk, Toplum ve gündelik hayat, Eğitim, Şirketler, Bilimde yapay zekâ. Konu etiketi "Eğitim" olan haber Eğitim'e önerilir.
- "Dönemin modelleri" bölümü yoktur; model duyuruları 05'te Şirketler altındadır ve 02 ile 04'e önerilmez.
- Her haber: konu etiketi ve başlık, kısa Türkçe açıklama, altta tarih, kaynak adı ve bağlantı. Aynı olayı veren yayınlardan en kurumsal ve en tanınanı gösterilir (`kaynak.py`).
- Sıra tarih değil önemdir. Toplumu ilgilendiren alınmış kamu kararları en öndedir; Türkiye aynı ölçüte girer; uluslararası kuruluş haberleri az kaynakla da öne alınır.
- Sayfaya nitelikli az haber çıkar: dönem başına en çok 120 (02 ve 04'te 20'şer, 05'in her alt başlığında 16; 15 günlük sınırların iki katı). Program adayları daraltır, ajan metne bakarak seçer; seçim `data/secim.json`dadır (`secim.py`). Seçim yapılmamış dönemde her bölümün önem sırasındaki ilk haberleri görünür. Elenen haber silinmez.
- Seçim her pazartesi ve perşembe 09.00'da bulut göreviyle yapılır (kullanıcının 31 Aralık 2026 kararı); tarama her gündür. Her seçimde dönem başına en çok 12 yeni haber eklenir, en çok 5 seçili haber değiştirilir ya da çıkarılır; değişiklik ancak yenisi belirgin biçimde daha önemli ya da daha güncelse yahut eskisi dönem dışı ya da yanlışsa yapılır. Rapora eklenen haber seçimden çıkarılmaz, silinen haber yeniden seçilmez. Biten dönem, ayın 15-18'ine denk gelen pazartesi ya da perşembe çalışmasında tamamlanır.
- Seçim ölçütü: toplumu doğrudan ilgilendirme (çocuk, aile, eğitim, çalışma, sağlık, haklar); somut karar, veri ya da olay; ülke ya da dünya ölçeği; kurumsal ya da tanınmış kaynak. Türkiye haberleri aynı ölçütle ama ayrıca aranarak değerlendirilir. Tanıtım, görüş yazısı, yerel etkinlik, borsa yorumu, tekrar ve dönem dışı (eski) olay alınmaz.
- Tarama İngilizce ve Türkçedir; başlıklar sayfada Türkçedir. Çevrilmemiş haber gösterilmez.
- Özetin ölçüsü Kasım 2026 raporudur (`2026-12-17_kasim-2026_yapay-zeka-gundemi_v3`): 04'te 40-65, öteki bölümlerde 20-40 sözcük; kim ne yaptı, somut rakam ya da kapsam, tarih ya da çekince. Özet, haberin metni okunarak yazılır.
- Açıklama, haber metni ve dönem özetini ajan yazar; "Neden önemli?"yi ajan boş bırakır; kullanıcı Word'de yazar.
- Önemli kurum raporları (OECD, ILO, UNICEF, Eurofound, Dünya Bankası gibi; toplumu ilgilendiren) 02 "Önemli başlıklar"a önerilir; seçimde nitelikli rapor varsa her on yerin en az üçü raporlara ayrılır (kullanıcının 23 Aralık 2026 kararı).
- Kurum yayınları (`bulten/yayin.py`, 23 Aralık 2026): kurumun kendi sayfası taranır. Robotlara kapalı sitenin engeli aşılmaz; Crossref ve AB Yayın Ofisi gibi resmî açık kayıtlar kullanılır.
- "Rapor"da metin düzenlenmez (kullanıcının 23 Aralık 2026 kararı): haber yalnız "Bölüm" menüsü ve "Çıkar" ile değişir. Düzeltme, Word indirildikten sonra bilgisayarda yapılır.
- Sayfayı teknik bilgisi olmayan biri kullanır (kullanıcının 30 Aralık 2026 kararı): sayfadaki bütün düğmeler (bağlantı ekleme, "Rapora ekle", "Sil", "Çıkar", "Bölüm" menüsü, geri alma) normal adresi açan herkese açıktır, değişiklik `sunucu/worker.js` (Cloudflare Worker) üzerinden kendiliğinden gider; GitHub, kod ya da onay görünmez. Sunucu yalnız sayfada bulunan işlemleri kabul eder; metin yazan "yaz" ve "not" kod ister. İstek dakikada kişi başına 20, toplam 80 ile sınırlıdır. GitHub anahtarı ve kod yalnız Cloudflare'de gizli değişkendir; depoya, kayda ve sayfaya yazılmaz. Kurulum ve yenileme `sunucu/kur.cmd`.
- "Haber seç"te taranan her haberin yanında "Rapora ekle" ve "Sil" durur (kullanıcının 30 Aralık 2026 kararı). Silinen haber herkes için listeden kalkar, kimliği `data/silinen.json`a yazılır, verisi silinmez; sayfanın altındaki "Silinen haberler"den geri alınır. Rapordaki haber önce "Rapor"dan çıkarılır.
- Sayfaya açıklama cümlesi eklenmez; yalnız enstitü paleti kullanılır, gölge yoktur.

## Düzenli iş
1. `git pull --rebase`
2. `python -m bulten.denetim <dönem>`: çok kaynakta geçip sayfada olmayan kurum ve raporlar. Hepsi çevrilir ya da neden alınmadığı kullanıcıya bildirilir; eksiği kullanıcı bulmamalıdır.
3. `python -m bulten.secim <dönem>` adayları listeler (bölüm başına ilk 120 ve çok kaynaklı Türkçe haberler). Ölçüte göre seç, metnini aç; olayın dönem içinde olduğunu doğrula. `secim.kaydet(dönem, [{"bolum", "baslik": özgün başlık, "kaynak", "link"}], adaylar.adaylar(dönem))` ile yaz; daha kurumsal kaynak açıldıysa `kaynak` ve `link` de verilir. Sıra, sayfadaki sıradır.
4. `python -m bulten.ceviri <dönem> 10` seçilenlerin bekleyen başlıkları, `python -m bulten.aciklama <dönem> 10` bekleyen açıklamaları (haberin metniyle) listeler. Türkçelerini `ceviri.ekle({...})` ve `aciklama.ekle({...})` ile yaz. Özet haberle örtüşmüyorsa açıklama yazma; metni kopyalama, kendi cümlelerinle yaz.
5. `python -m bulten.aciklama denetle <dönem>`: uzunluk, Türkçe ve rakam denetimi. "Kaynak metninde geçmeyen rakam" uyarısı aynı olayın başka haberiyle doğrulanır, doğrulanamazsa rakam çıkarılır.
6. Rapora eklenen her "aday" haberin asıl kaynağını aç: `python -m bulten.rapor dogrula <dönem> <id> <adres> <yayın> <tarih>`, ardından `metin` ve dönem için `ozet`. Açılmayan kaynak doğrulanmış sayılmaz; rakam uydurulmaz.

`islem.py` dışarıdan gelen kaydı işler: metni komuta, dosya yoluna ya da HTML'e katma; `sayfa.js` metni yalnız `textContent` ile yazar.
