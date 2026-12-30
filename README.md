# Dünyadan: Yapay Zekâ Gündemi

Aylık yapay zekâ bülteninin haber seçme ve taslak sayfası: https://meri999.github.io/yapay-zeka-gundemi/

- **Haber seç:** haber bağlantısı ekleme alanı, ardından rapor bölümlerine göre ve önem sırasıyla taranan haberler.
- **Rapor:** seçilen haberler Word raporunun düzeninde; Word taslağı buradan iner. Metin düzeltmeleri indirilen Word dosyasında yapılır.

## Değişiklik kaydetme
"Bağlantıyı ekle" bağlantıyı hemen GitHub'a gönderir: sayfaya bir GitHub anahtarı (yalnız bu depo, yalnız Issues: Read and write) kaydedildiyse doğrudan, kaydedilmediyse açılan sekmede **Create** ile. "Rapora ekle", "Sil", "Önemli başlıklara taşı" ve "Çıkar" düğmeleri değişiklikleri önce tarayıcıda biriktirir. Alttaki **GitHub'a gönder** düğmesi anahtar varsa kaydı doğrudan oluşturur, yoksa hazır doldurulmuş bir kayıt açar ve **Create** düğmesine basılır; kayıt birkaç dakikada işlenir ve sayfa kendini yeniler. Yalnız depo sahibinin ve depoya ortak (collaborator) eklenen hesapların kayıtları işlenir. Sayfa, kayıtlar ve "Ekleyen" adları herkese açıktır.

## Nasıl çalışır
`.github/workflows/yayin.yml` her gün 07.15'te haberleri tarar, açık kayıtları işler, veriyi `data/` klasörüne yazar ve sayfayı yayımlar.

| Dosya | Görevi |
|---|---|
| `bulten/dunya.py`, `yayin.py` | Haber ve yayın taraması |
| `bulten/onem.py`, `adaylar.py`, `kaynak.py` | Önem sırası, bölümler, kaynak önceliği |
| `bulten/baglanti.py`, `rapor.py`, `islem.py` | Eklenen bağlantılar, seçimler, gelen kayıtların işlenmesi |
| `bulten/ceviri.py`, `aciklama.py` | Türkçe başlıklar ve kısa açıklamalar |
| `bulten/sayfa.py`, `word.py`, `site/` | Sayfa ve Word taslağı |

Yerelde: `pip install -r requirements.txt`, `python -m bulten.calistir`, `python -m http.server -d _site`. Testler: `python -m unittest discover -s tests`.
