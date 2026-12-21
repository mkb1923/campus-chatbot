# Campus Chatbot V8 · Üsküdar
21 Aralık 2026 · Yerel deneme sürümü

**14 saha sorusu iki V8 modunda da geçti.** Ayrı 50 alan içi soruda hibrit motor 34 doğru konu buldu. 5 soruya yanlış konudan kaynak gösterdi. Bu nedenle sonuçlar %90 niyet ve %85 yanıt hedeflerini karşılamıyor. Öğrencinin programına özgü kararlar için resmî duyuruya başvurulmalı.

## Windows kurulumu ve V7’den geçiş

1. Eski Campus konsollarını Ctrl+C ile kapat. V7 klasörünü, özellikle instance dizinini ve veritabanı yan dosyalarını yedekle. ZIP’i yeni bir klasöre tümüyle çıkar. V7 kodunu veya .venv klasörünü üzerine kopyalama.
2. Önceki verileri kullanacaksan ilk çalıştırmadan önce kapalı V7 kurulumunun instance klasörünün bir kopyasını V8 köküne yerleştir. Asıl veritabanını iki sürüm arasında paylaşma. Varsayılan dosya instance/uskudar.db. Eski model dosyalarına ihtiyaç yok. Geri dönüş için V8’i durdurup korunmuş V7 klasörünü ve eski yedeği kullan.
3. 64 bit Python 3.11–3.13 ile Kurulum.cmd çalıştır. İlk kurulum internet gerektirir. Temel paketlerden sonra requirements-semantic.txt ve install_model.py çalışır. İki dosyalık model yaklaşık 130 MiB. Ağırlıklar arşivlerde yok. Kurulum engellenirse uyarı görünür. İnternet bağlantısı sağlandığında Kurulum.cmd tekrar çalıştırılabilir.
4. Baslat.cmd aç. Konsoldaki adresi kullan. 5055 doluysa 5056–5059 denenir. Başlatıcı kendi bağlandığı portta /api/diagnostics yanıtını doğrular. Eski sekmeyi kapat ve yeni konuşma aç. Üstte Üsküdar V8, altta MiniLM + BM25 veya model uyarısı görünmeli. Tanı yanıtında application=Campus V8, knowledge=uskudar-8, ready=true ve tam kurulumda model_ready=true beklenir.
5. Model hazır olduktan sonra sohbet çevrimdışı çalışır. Kaynak sitelerini açmak internet gerektirir. Komut satırından kurulum için README.md dosyasına bak.

Linux üzerinde Python 3.12 ve Chromium 158 kullanıldı. 5055 doluyken başlatıcı 5056 üzerinden V8 tanısını aldı. Windows üzerinde CMD dosyaları çalıştırılmadı. Örnek V7 veritabanında 96 dil kaydı 102’ye çıktı. İkinci açılışta sayı sabit kaldı ve elle değiştirilmiş iki Wi-Fi başlığı korundu. Özel kurulumların tamamı denenmedi.

## V7 incelemesi

Temiz V7 üzerinde gerçek formda 10/14 başarılıydı. “fnal”, “fnal ne zmn”, “fnaller ne zmn” tekrar denemede çalıştı. Kısaltma tablosunda fnal ve zmn zaten vardı. Kullanıcının bilgisayarındaki işlem, tarayıcı önbelleği ve veritabanı incelenemedi. Bu üç farkın nedeni kesinleşmedi.

“erasms nasl yaprm”, “erasms nasıl yaparm” ve “bu arada finaller ne zaman” tanınmayan sözcük nedeniyle tüm ayrıştırma sonucunu kaybetti. “dersten kalsam nolur” için ayrıca özel bir bilgi kaydı yoktu. Eşik düşürmek kaynak eksikliğini çözmüyordu. Standart uskudar.db profilinde komut satırı ve web aynı yanıt motoruna gidiyordu. Farklı dosya adı eski genel profili seçebiliyordu. Temiz kurulumda eski dizin veya hatalı yönlendirme kanıtı çıkmadı. V7 normal kurulumda anlamsal modeli hazırlamıyordu.

## Motor ve bilgi sınırları

Girdi kontrollerinin ardından Türkçe normalizasyon, konuşma dili açılımı, sözcük bağlamıyla sınırlı Damerau-Levenshtein düzeltmesi ve ek kalıpları uygulanır. İmzalı oturum durumu bölüm, fakülte, düzey, dönem ve yıl gibi tanınabilen bilgileri taşır. Açık yeni konu önceki konudan önceliklidir. BM25, karakter üçlüleri, bağlam ve çok dilli benzerlik adayları sıralar. Güçlü kurallar önceliklidir. Düşük güven veya yakın puanlar açıklama isteğine yol açabilir. Puanlar sezgiseldir, olasılık olarak kalibre edilmiş değildir.

[MiniLM modeli](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2) Apache-2.0 lisanslıdır. [ONNX dönüşümü](https://huggingface.co/Xenova/paraphrase-multilingual-MiniLM-L12-v2) için sürüm ve SHA-256 değerleri src/embeddings.py içinde sabit. CPU üzerinde 153 metin 16’lık gruplarla 384 boyuta çevrilir. Önbellek instance/model altında metin ve model sürümüne bağlıdır. Başlangıçta gerçek çıkarım denenir. Hata halinde sözcük araması sürer. Katalog sabittir. Yönetici düzenlemeleri yanıt aşamasında veritabanından okunur, yeni konu ve eş anlamlıların dizine girmesi katalog güncellemesi gerektirir.

51 konu, 102 Türkçe ve İngilizce özet, 35 farklı URL bulunuyor. [Ön lisans ve lisans yönetmeliğinin](https://uskudar.edu.tr/assets/uploads/sayfa/17/file/onlisans-ve-lisans-egitim-ogretim-ve-sinav-yonetmeligi.pdf) 31 ve 42. maddeleriyle bütünleme, başarısız ders ve sınamalı statü için üç konu eklendi. Bu üç konu ilgili metinle karşılaştırıldı. Tüm eski kayıtların güncelliği yeniden denetlenmedi. Program, giriş yılı ve sonraki düzenlemeler sonucu değiştirebilir. MDBF güz sınavları tüm üniversiteye genellenemez. Bilgisayar Mühendisliği staj süresi doğrulanmadı. Kaynak süresi geçtiğinde ilgili yanıt durur. Ayrıntılar docs/sources.md içinde.

## Karşılaştırma

Saha soruları geliştirme örneğidir. Ayrı 62 soru uygulama değişikliğinden önce 9a8b3ec kaydında sabitlendi. Bunlar proje kapsamında yazılmış sentetik sorulardır. Dışarıdan alınmış öğrenci örneklemi değiller. Ek konuşma ve çift niyet kontrolleri motor dondurulduktan sonra hazırlandı. Değerlendirme sonuçlarına göre motor değiştirilmedi.

| Ölçüm | V7 | V8 sözcük | V8 hibrit |
|---|---:|---:|---:|
| Tarayıcı saha soruları | 10/14 | 14/14 | 14/14 |
| Doğru birincil niyet | 5/50 | 31/50 | 34/50 |
| Doğru konu, katalog metni ve URL | 5/50 | 31/50 | 34/50 |
| Daha katı yanıt kapsamı | 4/50 | 24/50 | 27/50 |
| Yazım hatalı alt kümede doğru konu | 0/12 | 10/12 | 10/12 |
| Alan içi soruyu konu dışı sayma | 45/50 | 5/50 | 5/50 |
| Alan dışı soruya kaynaklı yanıt | 0/12 | 0/12 | 0/12 |
| Ek diyalog ve çift niyet adımları | 9/11 | 11/11 | 11/11 |
| Dönen bağlantı ve metnin kendi kaydıyla uyumu | 18/18 | 50/50 | 55/55 |
| CPU p50 / p95, ms | 1,30 / 2,48 | 3,95 / 7,68 | 9,27 / 13,69 |

Katı kapsam, doğru kaydı bulan yanıtlardan soruyu tam çözmeyenleri çıkaran editoryal tahmindir. Soru dosyasındaki 1 ve 34 yalnızca MDBF’yi kapsar. 28’de gün sayısı, 29’da burs çeşitleri, 37’de onayın zorunluluğu, 38’de teslim tarihi, 49’da güncel programa özel kredi doğrulanmadı. Bu nedenle hibrit için 27/50 (%54) sayıldı. Bağlantı uyumu yanlış konu seçimlerini de içerebilir. Hibrit motorun alan içinde kaynak sunduğu 39 yanıtın 34’ü beklenen konuya aitti. Tüm cevaplar için bağımsız olgusal doğruluk oranı ölçülmedi.

Hibrit motor sözcük aramasına göre üç ek doğru yanıt ve iki ek yanlış konulu yanıt verdi. Tek başına anlamsal karar verilen üç sorudan yalnızca biri doğruydu. CPU süreleri başlangıç ve tarayıcı hariç 62 sıralı Flask test istemcisi isteğinin tek tur ölçümüdür. Donanım ve eşzamanlı yüke göre değişir.

## Hibrit motorun kaçırdığı 16 soru

| Soru | Beklenen konu | Gerçek sonuç |
|---|---|---|
| brs imkanlari nelr | scholarships | Konu dışı |
| wfi baglantisi | wifi | Konu dışı |
| Finale girmedim büte katılabilir miyim | resit | finals |
| yurt dışında değişim öğrencisi olmanın şartları neler | exchange_programs | transfer |
| lisans diploması için gerekli toplam kredi kaç | graduation_credits | Açıklama istedi |
| üniversitenin bana verdiği eposta hesabına nasıl giriyorum | student_email | contact |
| dönem dönem aldığım notların dökümünü istiyorum | transcript | obs |
| Aynı anda iki bölüm bitirebilir miyim | double_major | Konu dışı |
| bir dönemliğine eğitime ara vermek istiyorum | freeze | Konu dışı |
| haftalık ders çizelgeme nasıl ulaşırım | courses | Açıklama istedi |
| yan dal programına nasıl başvuruluyor | minor | Bilgi yok |
| How can I sign up for my classes | registration | Açıklama istedi |
| How many lectures am I allowed to miss | attendance | Konu dışı |
| Which papers do I need before an internship | forms | internships |
| How can I get a copy of my academic record | transcript | Açıklama istedi |
| Is any financial support available to students | scholarships | Açıklama istedi |

## Testleri yineleme

301 unittest kontrolü geçti. Gerçek Chromium’da iki V8 modunda da 25/25 mesaj kontrolü geçti. Bunlar 14 saha sorusu, 6 staj ve konu değişimi adımı, ayrı oturumda belirsiz süre, kimlik, ilgisiz istek, talimat enjeksiyonu ve İngilizce sorudan oluşur. Boş isteğe HTTP 400 döndü. Sayfa hatası görülmedi. Sonuçlar docs/browser-*.json ve docs/eval-*.json içinde. Yeniden çalıştırma tarihinde süreli kaynaklar değişebilir.

```sh
python -m unittest discover
python -m pip install playwright
python -m playwright install chromium
EXPECT_MODEL=1 python -m tests.browser_v8
CAMPUS_LEXICAL_ONLY=1 EXPECT_MODEL=0 python -m tests.browser_v8
python evaluate_v8.py
CAMPUS_LEXICAL_ONLY=1 python evaluate_v8.py
python evaluate_v8.py ../V7
```

Komutlar POSIX kabuğu içindir. Son satırda açılmış V7 kod klasörünü belirt. Git bundle özgün ZIP’in anlık görüntüsünden başlayan yerel geçmişi içerir. v7 dalı başlangıç sürümüdür. v8/hybrid dalı V8’i içerir.
