# Dünyadan: Yapay Zekâ Gündemi: çalışma notları

Depo ve sayfa **herkese açıktır**: kişisel bilgi, kurum içi not ve başka uygulamaların verisi buraya konmaz. Kullanıcıyla Türkçe konuş; kullanıcı istemeden commit ve push yapma. Göndermeden önce `git pull --rebase` (otomatik iş her gün veri ekler).

## Kararlar
- Dönemler 1-15 ve 16-ay sonu; sayfadaki ilk dönem 1-15 Aralık 2026 (Kasım 23 Aralık 2026'da kaldırıldı, verisi `data/` içinde durur). İki sayfa: "Haber seç" ve "Rapor"; Word yalnız "Rapor"dan iner.
- 02 "Önemli başlıklar" (eski adı "Dönemin başlıkları") önerileri "Haber seç"te liste, "Rapor"da ve Word'de kare kutudur; sayfadaki kutuda başlıktan çekilmiş büyük rakam yer almaz. 04'te haber sayısı sınırı yoktur. "Rapor"da 04 ve 05'teki her haberin yanında "Önemli başlıklara taşı" düğmesi vardır; haber 02'ye geçer. "Haber seç"te bu düğme yoktur.
- 05'in alt başlıkları: Düzenleme ve hukuk, Toplum ve gündelik hayat, Eğitim, Şirketler, Bilimde yapay zekâ. Konu etiketi "Eğitim" olan haber Eğitim'e önerilir.
- "Dönemin modelleri" bölümü yoktur; model duyuruları 05'te Şirketler altındadır ve 02 ile 04'e önerilmez.
- Her haber: konu etiketi ve başlık, kısa Türkçe açıklama, altta tarih, kaynak adı ve bağlantı. Aynı olayı veren yayınlardan en kurumsal ve en tanınanı gösterilir (`kaynak.py`).
- Sıra tarih değil önemdir. Toplumu ilgilendiren alınmış kamu kararları en öndedir; Türkiye aynı ölçüte girer; uluslararası kuruluş haberleri az kaynakla da öne alınır.
- Sayfaya nitelikli az haber çıkar: dönem başına en çok 60 (02 ve 04'te 10'ar, 05'in her alt başlığında 8). Program adayları daraltır, ajan metne bakarak seçer; seçim `data/secim.json`dadır (`secim.py`). Seçim yapılmamış dönemde her bölümün önem sırasındaki ilk haberleri görünür. Elenen haber silinmez.
- Seçim ölçütü: toplumu doğrudan ilgilendirme (çocuk, aile, eğitim, çalışma, sağlık, haklar); somut karar, veri ya da olay; ülke ya da dünya ölçeği; kurumsal ya da tanınmış kaynak. Türkiye haberleri aynı ölçütle ama ayrıca aranarak değerlendirilir. Tanıtım, görüş yazısı, yerel etkinlik, borsa yorumu, tekrar ve dönem dışı (eski) olay alınmaz.
- Tarama İngilizce ve Türkçedir; başlıklar sayfada Türkçedir. Çevrilmemiş haber gösterilmez.
- Özetin ölçüsü Kasım 2026 raporudur (`2026-12-17_kasim-2026_yapay-zeka-gundemi_v3`): 04'te 40-65, öteki bölümlerde 20-40 sözcük; kim ne yaptı, somut rakam ya da kapsam, tarih ya da çekince. Özet, haberin metni okunarak yazılır.
- Açıklama, haber metni ve dönem özetini ajan yazar; "Neden önemli?"yi ajan boş bırakır; kullanıcı Word'de yazar.
- Önemli kurum raporları (OECD, ILO, UNICEF, Eurofound, Dünya Bankası gibi; toplumu ilgilendiren) 02 "Önemli başlıklar"a önerilir; seçimde nitelikli rapor varsa on yerin en az üçü raporlara ayrılır (kullanıcının 23 Aralık 2026 kararı).
- Kurum yayınları (`bulten/yayin.py`, 23 Aralık 2026): kurumun kendi sayfası taranır. Robotlara kapalı sitenin engeli aşılmaz; Crossref ve AB Yayın Ofisi gibi resmî açık kayıtlar kullanılır.
- "Rapor"da metin düzenlenmez (kullanıcının 23 Aralık 2026 kararı): haber yalnız "Önemli başlıklara taşı" ve "Çıkar" ile değişir. Düzeltme, Word indirildikten sonra bilgisayarda yapılır.
- Sayfaya açıklama cümlesi eklenmez; yalnız enstitü paleti kullanılır, gölge yoktur.

## Düzenli iş
1. `git pull --rebase`
2. `python -m bulten.denetim <dönem>`: çok kaynakta geçip sayfada olmayan kurum ve raporlar. Hepsi çevrilir ya da neden alınmadığı kullanıcıya bildirilir; eksiği kullanıcı bulmamalıdır.
3. `python -m bulten.secim <dönem>` adayları listeler (bölüm başına ilk 60 ve çok kaynaklı Türkçe haberler). Ölçüte göre seç, metnini aç; olayın dönem içinde olduğunu doğrula. `secim.kaydet(dönem, [{"bolum", "baslik": özgün başlık, "kaynak", "link"}], adaylar.adaylar(dönem))` ile yaz; daha kurumsal kaynak açıldıysa `kaynak` ve `link` de verilir. Sıra, sayfadaki sıradır.
4. `python -m bulten.ceviri <dönem> 10` seçilenlerin bekleyen başlıkları, `python -m bulten.aciklama <dönem> 10` bekleyen açıklamaları (haberin metniyle) listeler. Türkçelerini `ceviri.ekle({...})` ve `aciklama.ekle({...})` ile yaz. Özet haberle örtüşmüyorsa açıklama yazma; metni kopyalama, kendi cümlelerinle yaz.
5. `python -m bulten.aciklama denetle <dönem>`: uzunluk, Türkçe ve rakam denetimi. "Kaynak metninde geçmeyen rakam" uyarısı aynı olayın başka haberiyle doğrulanır, doğrulanamazsa rakam çıkarılır.
6. Rapora eklenen her "aday" haberin asıl kaynağını aç: `python -m bulten.rapor dogrula <dönem> <id> <adres> <yayın> <tarih>`, ardından `metin` ve dönem için `ozet`. Açılmayan kaynak doğrulanmış sayılmaz; rakam uydurulmaz.

`islem.py` dışarıdan gelen kaydı işler: metni komuta, dosya yoluna ya da HTML'e katma; `sayfa.js` metni yalnız `textContent` ile yazar.
