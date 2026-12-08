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

`python -m unittest discover -s tests -t .` komutu 45 testi çalıştırıyor. Testler şunları kontrol ediyor:
- 30'dan fazla örnek soruyla (Türkçe, Türkçe karaktersiz, İngilizce, konu dışı) doğru konunun seçilmesi. Tablo `tests/test_matcher.py` içinde `CASES` listesinde, rapora doğrudan konabilir.
- Bozuk JSON dosyalarının açık bir hata mesajı vermesi (eksik dil, bozuk regex, tekrarlı tag, geçersiz JSON).
- Fallback davranışı, iki kez üst üste anlaşılmayan mesajdan sonra konu listesinin gösterilmesi ve sayacın sıfırlanması.
- Log'un her satırının geçerli JSON olması, kişisel verilerin gizlenmesi ve istatistiklerin doğruluğu.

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
