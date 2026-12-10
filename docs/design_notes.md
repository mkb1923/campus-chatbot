# Tasarım notları (rapor ve sunum için)

Bu dosya, final raporunu (4–6 sayfa) ve 5 dakikalık videoyu hazırlarken kullanman için. Hoca "her parçayı açıklayabilmelisin" dediği için her kararın **neden** alındığını da yazdım.

## 1. Gereksinimler nasıl karşılandı

| Konu listesindeki gereksinim | Nerede |
|---|---|
| String metotları veya regex ile kalıp eşleştirme | `src/matcher.py` (regex + anahtar kelime puanı), `src/text_utils.py` (string metotları) |
| Cevaplar JSON'da | `data/intents.json`, yükleme ve kontrol: `src/knowledge.py` |
| Konuşma logu | `src/conversation_log.py`, `logs/conversation_log.jsonl` |
| Fallback cevaplar | `intents.json` içindeki `fallback`, ardışık 2 anlaşılmayan mesajdan sonra konu listesi (`bot.py`) |
| İsteğe bağlı ek: Türkçe desteği | `src/language.py`, `src/text_utils.py`, her cevabın `tr`/`en` sürümü |

## 2. Bir mesaj nasıl cevaplanıyor (akış)

```
kullanıcı mesajı
   │
   ├─ language.detect_language()   → "tr" mi "en" mi?
   ├─ text_utils.normalize()       → "KÜTÜPHANE kaçta?" → "kutuphane kacta"
   ├─ matcher.find_best_intent()   → her konuya puan ver, en yükseği seç
   │      puan < min_score ise → fallback
   ├─ bot.reply()                  → o dildeki cevaplardan birini seç, {topics} gibi yerleri doldur
   └─ ConversationLogger.log()     → JSON Lines dosyasına bir satır yaz
```

## 3. Önemli kararlar ve nedenleri

1. **Bilgi koddan ayrı, JSON'da.** Yeni bir soru eklemek için kod değiştirmek gerekmiyor, sadece JSON'a bir konu ekleniyor. `knowledge.py` dosyayı açılışta kontrol ediyor (eksik dil, bozuk regex, tekrar eden tag). Böylece hata sohbetin ortasında değil, program başlarken ve açık bir mesajla çıkıyor.
2. **Puanlama: regex = 3 puan, her anahtar kelime = 1 puan.** Regex bütün bir soruyu tarif eder ("kütüphane … kaçta"), tek kelime ise sadece konuyu gösterir. Örneğin "merhaba, kütüphane kaçta açılıyor?" mesajında selamlaşma 3, kütüphane 3+1 = 4 puan alır, bu yüzden doğru cevap verilir. Eşit puanda JSON'da önce yazılan konu kazanır.
3. **Normalleştirme (Türkçe I/İ ve harf katlama).** Python'un `lower()` fonksiyonu "I" harfini "ı" değil "i" yapar. Bu yüzden önce I/İ elle çevriliyor, sonra ç→c, ş→s gibi harfler sadeleştiriliyor. Aynı işlem JSON'daki kalıplara da uygulandığı için "kutuphane" ile "kütüphane" eşleşiyor. Klavyesinde Türkçe karakter olmayan kullanıcılar da anlaşılıyor.
4. **Türkçe ekler.** "kütüphanede" ve "kütüphanenin" kelimeleri "kütüphane" anahtar kelimesiyle eşleşmeli. Çözüm olarak 4 harf ve üzerindeki anahtar kelimeler kelimenin **başında** aranıyor. Kısa kelimeler tam eşleşme istiyor, yoksa "ac" kelimesi "acil" ile de eşleşirdi.
5. **Dil tahmini kurallı.** Önce Türkçeye özgü harflere bakılıyor, sonra iki dilin sık kelimeleri sayılıyor. Sonuç belirsizse önceki dil korunuyor, böylece "ok" gibi bir mesaj dili değiştirmiyor.
6. **Log formatı JSON Lines.** Dosyanın tamamını okumadan satır eklenebiliyor, bozuk bir satır diğer satırları etkilemiyor. `--stats` seçeneği en çok sorulan konuları ve **bot'un anlamadığı soruları** gösteriyor. Bu liste, `intents.json` dosyasını geliştirmek için kullanılabilir.
7. **Gizlilik.** Bot kişisel bilgi istemiyor. Kullanıcı yine de e-posta adresi ya da uzun bir numara (öğrenci no, telefon) yazarsa, log'a yazılmadan önce `[e-mail]` / `[number]` ile değiştiriliyor. Kampüs bilgileri tamamen uydurma ve şifre de saklanmıyor.
8. **Testlerde tekrarlanabilirlik.** `Chatbot` sınıfı dışarıdan bir `random.Random(seed)` nesnesi alıyor. Bu sayede testlerde rastgele seçilen cevap her çalıştırmada aynı oluyor.
9. **Hiç dış kütüphane yok.** Kurulum gerektirmiyor ve hocanın "temiz ortamda çalışsın" şartını kolayca sağlıyor.

## 4. Test

`python -m unittest discover -s tests -t .` komutu 194 testi çalıştırıyor (45 web testi Flask yoksa atlanır). Testler şunları kontrol ediyor:
- 30'dan fazla örnek soruyla (Türkçe, Türkçe karaktersiz, İngilizce, konu dışı) doğru konunun seçilmesi. Tablo `tests/test_matcher.py` içinde `CASES` listesinde, rapora doğrudan konabilir.
- Bozuk JSON dosyalarının açık bir hata mesajı vermesi (eksik dil, bozuk regex, tekrarlı tag, geçersiz JSON).
- Fallback davranışı, iki kez üst üste anlaşılmayan mesajdan sonra konu listesinin gösterilmesi ve sayacın sıfırlanması.
- Log'un her satırının geçerli JSON olması, kişisel verilerin gizlenmesi ve istatistiklerin doğruluğu.

## 4b. İkinci tur geliştirmeler (rapordan sonra eklendi)

- **Yazım hatası toleransı** (`matcher.py`): bilinmeyen 5+ harfli kelime, bilgi tabanındaki kelimelere 1–2 düzenleme uzaklıktaysa düzeltilir (Damerau-Levenshtein). Mesaj hem yazıldığı gibi hem düzeltilmiş haliyle puanlanır, iyi olan seçilir.
- **Güven seviyesi ve belirsizlik**: iki konu aynı puanı alırsa bot "1) … 2) …" diye sorar (`bot.py`).
- **Bağlam**: `followups` alanı sayesinde "peki hafta sonu?" son konudan cevaplanır. Yeni bir konuya ait mesaj her zaman takip sorusundan önce gelir.
- **Durumsuz web sunucusu**: `Chatbot.get_state/set_state` ile sohbet durumu imzalı çerezde tutulur, sunucuda oturum belleği yok.
- **Doğrulama** (`validate.py`): her konunun `examples` alanındaki örnek sorular o konuya gidiyor mu diye kontrol edilir; gitmiyorsa konu "ulaşılamaz" sayılır.
- **Log**: boyut sınırı + döndürme, daha fazla kişisel veri maskeleme, bozuk satırlara dayanıklı okuma, `--clear-log`.
- Rapor (`reports/final_report.pdf`) ilk sürümü anlatır; yukarıdaki eklemeler raporda yoktur.

## 5. Sınırlamalar (raporda dürüstçe yazılmalı)

- Bot yazım hatalarını tolere etmiyor ("kütüpane" anlaşılmaz). Çözüm önerisi: `difflib.get_close_matches` ile benzer kelime eşleştirme.
- Bağlam tutmuyor. "Peki hafta sonu?" gibi takip soruları anlaşılmıyor.
- Dil tahmini kısa mesajlarda yanılabiliyor.
- Kalıplar elle yazıldığı için yeni soru biçimleri eklendikçe JSON büyüyor. scikit-learn ile bir niyet sınıflandırıcı (konu listesindeki isteğe bağlı ek) bu sorunu azaltabilir.
- Kampüs bilgileri uydurma. Gerçek kullanım için bilgilerin üniversiteden alınması gerekir.

## 6. Commit planı (kendi GitHub hesabından, parça parça)

Hoca tek seferde yüklemeyi istemiyor. Her adımda kodu oku, çalıştır, anla, sonra commit et:

1. `README.md` (ilk sürüm), `.gitignore`, `requirements.txt`: "Initial project setup"
2. `src/text_utils.py` + `tests/test_text_and_language.py` (sadece text_utils testleri): "Add text normalisation"
3. `data/intents.json` (birkaç konuyla) + `src/knowledge.py` + `tests/test_knowledge.py`: "Load and validate the knowledge base"
4. `src/matcher.py` + `tests/test_matcher.py`: "Add regex and keyword matching"
5. `src/bot.py` + `main.py`: "Add chatbot class and terminal chat loop"
6. `src/conversation_log.py` + log testleri: "Add conversation log and statistics"
7. `src/language.py` + İngilizce cevaplar: "Add Turkish/English support"
8. `intents.json` içine kalan konular: "Add more campus topics"
9. `notebooks/project.ipynb`, `docs/`, README'nin tamamı, rapor ve video linki

## 7. 5 dakikalık video için akış önerisi

1. (0:30) Problem: öğrenciler aynı soruları tekrar tekrar soruyor, bunun için kurallı bir kampüs asistanı.
2. (1:30) Canlı demo: Türkçe soru, Türkçe karaktersiz soru, İngilizce soru, anlaşılmayan iki mesaj ve ardından gelen konu listesi.
3. (1:30) Kod: `intents.json` dosyasındaki bir konu, `matcher.py` dosyasındaki puanlama, `text_utils.normalize`.
4. (0:45) `python main.py --stats` çıktısı ve testlerin çalıştırılması.
5. (0:45) Sınırlamalar ve geliştirme fikirleri.

## 5. V2 platform (üçüncü tur)

- **Katmanlar.** `db.py` (SQLite bağlantısı, `PRAGMA user_version` ile şema sürümü ve migrasyon), `kbstore.py` / `auth.py` / `analytics.py` (iş mantığı), `webapp.py` / `admin.py` + şablonlar (sunum). Çekirdek (CLI) hâlâ yalnızca standart kütüphane kullanır; JSON dosyası CLI için geçerli ve içe/dışa aktarma biçimidir.
- **Bilgi tabanı SQLite'ta.** İlk web açılışında `data/intents.json` boş veritabanına aktarılır. Değişiklikler tek bir işlem (`BEGIN IMMEDIATE`) içinde yapılır, ardından tüm bilgi tabanı doğrulanır (ulaşılamayan örnek, çakışma, yavaş regex); hata varsa işlem geri alınır (`publish`). `preview` değişikliği uygular ama her zaman geri alır. `kb_version` sayacı bellekteki önbelleği yeniler, böylece yönetici değişikliği hemen sohbete yansır.
- **Gizlilik.** Sohbetler yalnızca tarayıcıda (localStorage). Sunucu mesaj metni, IP veya oturum kimliği saklamaz; yalnızca anonim olay (konu, dil, süre, güven) kaydeder. Geri bildirim, imzalı bir belirteçle yalnızca ilgili olaya bağlanır. Cevapsız soruların metni ancak işletmeci `CAMPUS_BOT_STORE_UNANSWERED=1` derse, maskelenerek saklanır. Bu davranış testle doğrulanır (mesaj metni veritabanı dosyasında aranır).
- **Konuşma durumu.** Son konu/bekleyen soru bilgisi imzalı `state` belirtecinde istemciye gidip gelir; her sohbetin kendi belirteci vardır, böylece sohbetler birbirinin bağlamını görmez. Eski tek-çerezli yol, eski testler için korunmuştur.
- **Yönetici güvenliği.** scrypt (stdlib), parola en az 12 karakter, varsayılan hesap yok (`--create-admin`), oturum belirteci veritabanında yalnızca SHA-256 özetiyle, CSRF belirteci, IP başına giriş sınırı, hesap kilidi, boşta/mutlak oturum süresi, denetim kaydı, `Referrer-Policy: same-origin` (tarayıcıların `Origin` başlığını doğru göndermesi için; `no-referrer` ile Chromium `Origin: null` gönderip giriş formunu engelliyordu, tarayıcı testinde bulundu).
- **Motor.** Güven puanı eşleşme skoru, ikinci adayın yakınlığı, mesajın ne kadarının açıklandığı ve yazım düzeltmesine göre kalibre edilir; birden çok soru içeren mesajlar bölünüp ayrı cevaplanır; sohbet/teşekkür gibi küçük konuşmalar ve "ChatGPT misin?" gibi sorulara dürüst yanıt eklendi. Bölünen parçanın cevaplanması için o parçada en az bir kalıp (pattern) eşleşmesi gerekir, bu bilinen bir sınırlamadır.

## 6. V3 (dördüncü tur)

- **Motor.** Ünsüz yumuşaması (kitap/kitabı), stopword'lerin yazım düzeltmesinden korunması (ör. "bana" → "bank" hatası bulundu ve giderildi), eş anlamlı gruplar (yalnızca doğrudan skor `min_score` altındaysa ikinci aşama olarak; baştan uygulamak belirsizlik sorularını bozuyordu), olumsuzlama, sözlükte bilinmeyen kelime oranına dayalı alan dışı tespiti (ilk deneme olan "düşük güven eşiği" doğru kısa sorguları da düşürüyordu, vazgeçildi).
- **Ölçüm.** `data/benchmark.json` geliştirme kümesidir (ayarlarken bakıldı), `benchmark_heldout.json` önceden yazılıp ayar sırasında tek tek incelenmemiştir. Rakamlar README'de; 24 → 60 konu sırasında yeni konular için etiketler sonradan `accept` ile eklendi (açıkça belirtildi).
- **Şema v2.** `admin_users.role`, `kb_versions` (tam anlık görüntü, son 40), `announcements`, `campus_events`, `faq_items`, `tickets`. Mevcut yöneticiler `super_admin` olur. Geçiş testi v1 veritabanından yapılır.
- **Yetki.** `roles.py` tek karar noktasıdır; `admin_required("izin")` rolü her istekte veritabanından okur. Rol değişince oturumlar silinir. Son süper yönetici düşürülemez/devre dışı bırakılamaz. Reddedilen istekler denetim kaydına yazılır. Test: her rol için tüm rota matrisi (403 / izinli).
- **Test değişiklikleri (dürüstlük için):** (1) `test_schema_version_and_foreign_keys` artık `db.SCHEMA_VERSION` ile karşılaştırır (1 → 2), (2) bilgi tabanı sayısını sabit 24/25/32 bekleyen testler `SEED_COUNT` ile göreli yapıldı, (3) XSS testi artık listeyi `?q=` ile süzer (60+ niyet tek sayfaya sığmıyor). Hiçbir test gevşetilerek geçirilmedi.
- **Yedek/geri yükleme.** SQLite online backup API; geri yüklemeden önce dosya denetlenir ve mevcut veritabanının güvenlik kopyası alınır. Yükleme sınırı yalnızca bu rota için 64 MB, diğer isteklerde 1 MB.
- **Gizlilik.** Destek talepleri en az kişisel veri ile (isteğe bağlı serbest metin iletişim), numara rastgele 40 bit ve takip sırrıdır; kapanmış talepler silinebilir.

## 7. V4 (son sürüm)

- **Tasarım.** `web/static/v4.css` en son yüklenir ve eski stillerin üzerine lacivert/altın kimliği koyar (eski dosyalar bozulmadı). Yönetici paneli tam genişlik, 6 KPI kartı (≥1360 px'te tek satır, altında 3, telefonda 2 sütun; artık yetim kart yok), hızlı işlemler, boş durum kartları, mobilde açılır menü. Ekran görüntüleri 1920/1440/1280/768/390 genişliklerinde, açık ve koyu temada Chromium ile alındı (`docs/screenshots/`, betikler `tests/browser/`). Çalışırken bulunan hatalar: koyu temada sistem teması kullanılırken `[data-theme=dark]` kuralları uygulanmıyordu (`theme.js` artık sistem temasını da özniteliğe yazıyor); sürekli giriş denemesi giriş sınırlayıcısına takıldı (beklenen davranış).
- **Yapılandırılmış cevaplar.** Cevap hâlâ düz metin; satır önekleri (`## başlık`, `- madde`, `1. adım`, `!! uyarı`, `?? Etiket | değer`, `[[Etiket|/yol]]`) `src/richtext.py` içinde bloklara ayrılır. Web istemcisi yalnızca metin düğümleri üretir (HTML yok), bağlantılar izin listesindeki sayfalarla sınırlıdır; CLI ve günlük `to_plain()` kullanır. 20 konunun TR/EN cevabı yapılandırıldı; **yalnızca önceki cevaplardaki bilgiler kullanıldı, bilgi uydurulmadı**. Kalan 40 konu düz metin olarak kaldı.
- **Test değişiklikleri (dürüstlük için):** cevaplar yapılandırıldığı için iki iddia metni güncellendi: `tests/test_cli.py` ("Kütüphane hafta içi" → "Kütüphane çalışma saatleri") ve `tests/test_webapp.py` ("health centre" → "Health centre"). Davranış değil, cevap metninin başlığı değişti. Başka test gevşetilmedi.
- **NLP.** `data/benchmark_final.json` (134 durum) **motor değişmeden önce** yazıldı; etiketler sonradan değiştirilmedi. Ayar öncesi 109/134 (%81,3). Başarısızlıklara baktıktan sonra genel düzeltmeler yapıldı (4 harfli kelimeler yer değiştirme/eksik harf dışında düzeltilmez, kibar açılış cümlesi gerçek soruyu gizlemez, bir konudan sonra "nasıl başvururum?" gibi kısa açıklama soruları o konuya bağlanır, "hours/saatler" gibi çok genel tek kelimelere netleştirme sorusu, birkaç eksik anahtar kelime). Sonuç: final 124/134 (%92,5), geliştirme 507/520 (%97,5), held-out 104/115 (%90,4); yüksek güvenle yanlış cevap her kümede 0. **Final küme artık temiz bir held-out değildir**, çünkü başarısızlıklarına bakılarak düzeltme yapıldı; README'de aynı şekilde belirtildi.
- **Ses.** Tarayıcının Web Speech API'si; sunucu tarafı yok. Metin yalnızca giriş kutusuna yazılır, kullanıcı gönderir. Gizlilik uyarısı ilk kullanımda onay ister. `Permissions-Policy: microphone=(self)`. Yalnızca sahte (mock) API ile Chromium'da denendi; gerçek mikrofon/tanıma kalitesi ve diğer tarayıcılar denenmedi.
- **Harita.** `/map`: SVG, tıklanabilir yapılar, arama, kategori süzgeci, "Sohbette sor" bağlantısı (`/?q=...`, istemci bunu bir kez sorar ve adresi temizler). Tamamen kurgusal; konumlar şematik.
- **Güvenlik denetimi (V4).** Doğrulanan/eklenen: destek talebi kodu sorguları için sınırlayıcı (30 / 10 dk), `/support` için `no-store`, `Cross-Origin-Opener-Policy`, HSTS (yalnızca `CAMPUS_BOT_SECURE_COOKIES=1`), isteğe bağlı `ProxyFix` (`CAMPUS_BOT_TRUST_PROXY=1`), `/healthz` veritabanını da denetler. Zaten güvenli bulunanlar: CSV formül zararsızlaştırma, parametreli SQL, CSRF, rol matrisi, geri yükleme doğrulaması. Regresyon testleri: `tests/test_security_v4.py`.
- **Dağıtım.** `wsgi.py` (gizli anahtar yoksa başlamaz), `gunicorn.conf.py`, `requirements-prod.txt`, `Dockerfile`, `docker-compose.yml`, `.dockerignore`, `docs/deployment.md`. Docker imajı bu ortamda **derlenmedi** (Docker istemcisi var, daemon yok); gunicorn doğrudan denendi. Birden çok işçi için `CAMPUS_BOT_SECRET` ortak olmak zorunda (aksi hâlde imzalı belirteçler işçiler arasında geçersiz olur).
- **Performans.** `tests/load_test.py` ile ölçüldü (README'de tablo). Sınırlayıcılar işçi başına bellekte tutulur.
- **Bilinen sınırlama:** eski bir veritabanı yeni cevapları otomatik almaz; yönetici panelinden içe aktarma gerekir.

## 8. V4.1 (son cila)

- **Ses.** Ses seçimi (TR ve EN ayrı), konuşma hızı (0,6x–1,5x) ve tercihlerin `localStorage`'a kaydı eklendi (`campusbot.voicePrefs`). Varsayılan ses: adında Natural/Neural/Online/Premium/Google geçenler öne, compact/eSpeak sona. Okunan metinden biçim işaretleri temizlenir; saat aralıkları, 7/24, yüzde ve eğik çizgiler kelimeye çevrilir. Dinle düğmesi durdurma/yeniden başlatma yapar. Mikrofon akışı değişmedi. Test: `tests/browser/voice_settings.js` (sahte Speech API ile).
- **Motor.** "kayıt", "card/kart", "belge/document", "ders/course", "registration" gibi tek kelimelik genel mesajlar artık tahmin yerine hangi konunun kastedildiğini sorar (yalnızca skor zayıfsa); `park` anahtar kelimesi eklendi. **Denenip geri alınan değişiklik:** zayıf tek anahtar kelimeli ve bilinmeyen kelimeli mesajlara "bilmiyorum" demek geliştirme kümesinde 508 → 502'ye düşürdü (doğru cevaplar kayboldu); bu yüzden geri alındı, "how to change a car tire" bilinen sınırlama olarak kaldı. Sonuç: geliştirme 508/520, held-out 104/115, final 128/134; yüksek güvenle yanlış 0. Üç küme de ayar sırasında kullanıldığı için bağımsız değerlendirme sayılmaz.
- **Güvenlik.** `pip-audit -r requirements-prod.txt`: bilinen açık yok (o günkü çözümlenen sürümlerle). Geri yükleme öncesi güvenlik kopyası artık yalnızca sahibine açık (0600, klasör 0700). Kod, JSON ve belgelerde gizli anahtar/kişisel veri taraması yapıldı: yalnızca `.example` demo adresleri bulundu.
- **Sürüm testleri:** 272 → 276 test (3 NLP, 1 yedek izni).
