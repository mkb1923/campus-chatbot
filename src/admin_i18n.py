"""Turkish texts of the administration panel.

Templates call ``_('English text')``; with the cookie ``cb_alang=tr`` the text is looked up here. A text without an
entry is shown in English (tests/test_v3_admin.py checks that every literal in the templates has an entry).
Texts built from variable data (database error details) are not translated.
"""
# ruff: noqa: E501  (data file: long sentences)

TR = {
 'Menu': 'Menü',
 'Quick actions': 'Hızlı işlemler','A backup contains password hashes and usage statistics. Store it like a secret.': 'Yedek, parola özetlerini ve kullanım '
                                                                                    'istatistiklerini içerir. Gizli bilgi gibi '
                                                                                    'saklayın.',
 'A consistent copy of the whole database (knowledge base, history, users, modules, tickets, analytics).': 'Tüm veritabanının '
                                                                                                           'tutarlı bir kopyası '
                                                                                                           '(bilgi tabanı, '
                                                                                                           'geçmiş, '
                                                                                                           'kullanıcılar, '
                                                                                                           'modüller, talepler, '
                                                                                                           'analiz).',
 'Academic calendar': 'Akademik takvim',
 'Account': 'Hesap',
 'Accuracy': 'Doğruluk',
 'Action': 'İşlem',
 'Actions': 'İşlemler',
 'Add': 'Ekle',
 'Add a category': 'Kategori ekle',
 'Add a user': 'Kullanıcı ekle',
 'Add follow-up': 'Takip sorusu ekle',
 'Added': 'Eklenen',
 'Added since then': 'O zamandan beri eklenenler',
 'Admin': 'Yönetici',
 'Administration': 'Yönetim',
 'All': 'Tümü',
 'All actions': 'Tüm işlemler',
 'All analytics data was deleted.': 'Tüm analiz verileri silindi.',
 'All categories': 'Tüm kategoriler',
 'Analytics': 'Analiz',
 'Announcements': 'Duyurular',
 'Anonymous counts only: no message text, IP address or user identity is stored. Range': 'Yalnızca anonim sayımlar: mesaj metni, '
                                                                                         'IP adresi veya kullanıcı kimliği '
                                                                                         'saklanmaz. Aralık',
 'Answer (EN)': 'Yanıt (EN)',
 'Answer (TR)': 'Yanıt (TR)',
 'Answer EN': 'Yanıt EN',
 'Answer TR (separate variants with a line of ---)': 'Yanıt TR (varyantları --- satırıyla ayırın)',
 'Answers': 'Yanıtlar',
 'Answers are shown as plain text to users. Do not invent real university facts; mark demo data as demo.': 'Yanıtlar '
                                                                                                           'kullanıcılara düz '
                                                                                                           'metin olarak '
                                                                                                           'gösterilir. Gerçek '
                                                                                                           'üniversite bilgisi '
                                                                                                           'uydurmayın; demo '
                                                                                                           'veriyi demo olarak '
                                                                                                           'işaretleyin.',
 'Any status': 'Tüm durumlar',
 'Apply': 'Uygula',
 'Ask': 'Sor',
 'Ask the chatbot as if this change were live': 'Sohbet botuna bu değişiklik yayındaymış gibi sorun',
 'Asks the live knowledge base a single question (no conversation context, nothing is recorded).': 'Canlı bilgi tabanına tek bir '
                                                                                                   'soru sorar (sohbet bağlamı '
                                                                                                   'yok, hiçbir şey '
                                                                                                   'kaydedilmez).',
 'Audit log': 'Denetim günlüğü',
 'Avg score': 'Ort. puan',
 'Backup and restore': 'Yedekleme ve geri yükleme',
 'Backup file': 'Yedek dosyası',
 'Basics': 'Temel bilgiler',
 'Benchmark': 'Karşılaştırma testi',
 'Bot name': 'Bot adı',
 'By intent': 'Niyete göre',
 'By language': 'Dile göre',
 'By question type (typo, ambiguity, …)': 'Soru türüne göre (yazım hatası, belirsizlik, …)',
 'Campus services': 'Kampüs hizmetleri',
 'CampusBot admin': 'CampusBot yönetimi',
 'Cancel': 'İptal',
 'Categories': 'Kategoriler',
 'Category': 'Kategori',
 'Change': 'Değişiklik',
 'Change password': 'Parolayı değiştir',
 'Changed since then': 'O zamandan beri değişenler',
 'Chatbot': 'Sohbet botu',
 'Chatbot quality': 'Sohbet botu kalitesi',
 'Check &amp; import': 'Kontrol et ve içe aktar',
 'Check only': 'Yalnızca kontrol et',
 'Chip label (EN)': 'Düğme etiketi (EN)',
 'Chip label (TR)': 'Düğme etiketi (TR)',
 'Compare': 'Karşılaştır',
 'Confidence distribution': 'Güven dağılımı',
 'Correct': 'Doğru',
 'Count': 'Sayı',
 'Current password': 'Mevcut parola',
 'Current version': 'Geçerli sürüm',
 'Daily volume': 'Günlük hacim',
 'Dashboard': 'Panel',
 'Date': 'Tarih',
 'Default language': 'Varsayılan dil',
 'Delete': 'Sil',
 'Delete all': 'Hepsini sil',
 'Delete all analytics data?': 'Tüm analiz verileri silinsin mi?',
 'Delete analytics data': 'Analiz verilerini sil',
 'Delete intent': 'Niyeti sil',
 'Delete this category? Its intents keep working but lose the category.': 'Bu kategori silinsin mi? Niyetleri çalışmaya devam '
                                                                          'eder ama kategorisiz kalır.',
 'Delete this intent permanently?': 'Bu niyet kalıcı olarak silinsin mi?',
 'Delete this record?': 'Bu kayıt silinsin mi?',
 'Detail': 'Ayrıntı',
 'Disable': 'Devre dışı bırak',
 'Disabled': 'Pasif',
 'Download JSON': 'JSON indir',
 'Download a backup': 'Yedek indir',
 'Download backup': 'Yedeği indir',
 'Download the whole knowledge base as JSON (same format as': 'Tüm bilgi tabanını JSON olarak indirin (şu dosyayla aynı biçim:',
 'Each example must resolve to this intent; this is checked before publishing.': 'Her örnek bu niyete çözülmelidir; yayınlamadan '
                                                                                 'önce kontrol edilir.',
 'Edit': 'Düzenle',
 'Edit intent': 'Niyeti düzenle',
 'Enable': 'Etkinleştir',
 'Enabled': 'Etkin',
 'Enabled (disabled intents are ignored by the chatbot)': 'Etkin (pasif niyetler sohbet botu tarafından yok sayılır)',
 'Entity': 'Nesne',
 'Errors': 'Hatalar',
 'Events': 'Etkinlikler',
 'Every published change stores a full snapshot. Compare a snapshot with the current knowledge base or roll back to it.': 'Yayınlanan '
                                                                                                                          'her '
                                                                                                                          'değişiklik '
                                                                                                                          'tam '
                                                                                                                          'bir '
                                                                                                                          'kopya '
                                                                                                                          'saklar. '
                                                                                                                          'Bir '
                                                                                                                          'kopyayı '
                                                                                                                          'mevcut '
                                                                                                                          'bilgi '
                                                                                                                          'tabanıyla '
                                                                                                                          'karşılaştırın '
                                                                                                                          'veya '
                                                                                                                          'ona '
                                                                                                                          'geri '
                                                                                                                          'dönün.',
 'Example questions': 'Örnek sorular',
 'Examples': 'Örnekler',
 'Examples (EN)': 'Örnekler (EN)',
 'Examples (TR)': 'Örnekler (TR)',
 'Existing': 'Mevcut',
 'Existing users': 'Mevcut kullanıcılar',
 'Expected': 'Beklenen',
 'Export': 'Dışa aktar',
 'FAQ directory': 'SSS dizini',
 'Failed examples': 'Başarısız örnekler',
 'Fallback answers': 'Yedek yanıtlar',
 'Fallbacks before showing the topic list': 'Konu listesini göstermeden önceki yedek yanıt sayısı',
 'Feedback': 'Geri bildirim',
 'File contains': 'Dosyada',
 'Filter': 'Filtrele',
 'Follow-up': 'Takip sorusu',
 'Follow-ups': 'Takip soruları',
 'From': 'Başlangıç',
 'Go to sign in': 'Girişe git',
 'Got': 'Alınan',
 'History': 'Geçmiş',
 'I confirm the rollback': 'Geri almayı onaylıyorum',
 'I confirm: replace the current database': 'Onaylıyorum: mevcut veritabanı değiştirilsin',
 'I understand the whole knowledge base will be replaced': 'Tüm bilgi tabanının değiştirileceğini anlıyorum',
 'I understand this removes the intent and its examples and follow-ups': 'Bunun niyeti, örneklerini ve takip sorularını '
                                                                         'sileceğini anlıyorum',
 'Icon': 'Simge',
 'Identical to the current knowledge base': 'Mevcut bilgi tabanıyla aynı',
 'Import': 'İçe aktar',
 'Import / export': 'İçe / dışa aktarma',
 'Imported and published.': 'İçe aktarıldı ve yayınlandı.',
 'Importing': 'İçe aktarma',
 'Insight': 'Analiz',
 'Intent': 'Niyet',
 'Intents': 'Niyetler',
 'It is validated first and nothing changes if there are errors. Export a copy first if unsure.': 'Önce doğrulanır, hata varsa '
                                                                                                  'hiçbir şey değişmez. Emin '
                                                                                                  'değilseniz önce bir kopya '
                                                                                                  'dışa aktarın.',
 'JSON file': 'JSON dosyası',
 'Keywords (one per line; each hit is worth 1 point)': 'Anahtar kelimeler (satır başına bir tane; her isabet 1 puan)',
 'Knowledge base': 'Bilgi tabanı',
 'Knowledge base health': 'Bilgi tabanı durumu',
 'Knowledge base history': 'Bilgi tabanı geçmişi',
 'Knowledge is fictional demo data (shows a notice to users)': 'Bilgiler kurgusal demo veridir (kullanıcılara uyarı gösterir)',
 'Language': 'Dil',
 'Last 7 days': 'Son 7 gün',
 'Last run': 'Son çalıştırma',
 'Last sign-in (UTC)': 'Son giriş (UTC)',
 'Live usage, last 30 days': 'Canlı kullanım, son 30 gün',
 'Low-confidence answers': 'Düşük güvenli yanıtlar',
 'Matching': 'Eşleştirme',
 'Minimum match score': 'En düşük eşleşme puanı',
 'Most asked topics': 'En çok sorulan konular',
 'Most “not helpful” topics:': 'En çok “yararlı değil” denen konular:',
 'New intent': 'Yeni niyet',
 'New password': 'Yeni parola',
 'New password (at least 12 characters)': 'Yeni parola (en az 12 karakter)',
 'Next': 'Sonraki',
 'No administrator exists yet. Create one on the server with': 'Henüz yönetici yok. Sunucuda şu komutla oluşturun:',
 'No benchmark has been run yet. Press the button: the numbers on this page come only from real runs.': 'Henüz test '
                                                                                                        'çalıştırılmadı. Düğmeye '
                                                                                                        'basın: bu sayfadaki '
                                                                                                        'sayılar yalnızca gerçek '
                                                                                                        'çalıştırmalardan gelir.',
 'No categories.': 'Kategori yok.',
 'No category': 'Kategorisiz',
 'No data in this range': 'Bu aralıkta veri yok',
 'No errors or warnings.': 'Hata veya uyarı yok.',
 'No events.': 'Kayıt yok.',
 'No failures.': 'Başarısız örnek yok.',
 'No intents match.': 'Eşleşen niyet yok.',
 'No permission': 'Yetki yok',
 'No questions recorded yet.': 'Henüz kayıtlı soru yok.',
 'No records.': 'Kayıt yok.',
 'No snapshots yet.': 'Henüz kopya yok.',
 'No tickets.': 'Talep yok.',
 'None found': 'Bulunamadı',
 'None.': 'Yok.',
 'Not saved. Fix these first:': 'Kaydedilmedi. Önce şunları düzeltin:',
 'Nothing to preview: fix the problems above.': 'Önizlenecek bir şey yok: yukarıdaki sorunları düzeltin.',
 'Nothing yet.': 'Henüz yok.',
 'Open chatbot': 'Sohbet botunu aç',
 'Other parts changed': 'Değişen diğer bölümler',
 'Page': 'Sayfa',
 'Pages': 'Sayfalar',
 'Password': 'Parola',
 'Password (at least 12 characters)': 'Parola (en az 12 karakter)',
 'Password changed. Other sessions were signed out.': 'Parola değiştirildi. Diğer oturumlar kapatıldı.',
 'Patterns (regex, one per line)': 'Kalıplar (regex, satır başına bir tane)',
 'Patterns (regular expressions, one per line; each hit is worth 3 points)': 'Kalıplar (düzenli ifadeler, satır başına bir tane; '
                                                                             'her isabet 3 puan)',
 'Permanently delete all recorded events and feedback': 'Kaydedilen tüm olayları ve geri bildirimleri kalıcı olarak sil',
 'Popular topics': 'Popüler konular',
 'Preview': 'Önizleme',
 'Preview (not saved)': 'Önizleme (kaydedilmedi)',
 'Preview chatbot answers': 'Sohbet botu yanıtlarını önizle',
 'Previous': 'Önceki',
 'Previous topic category': 'Önceki konu kategorisi',
 'Published': 'Yayında',
 'Question': 'Soru',
 'Question:': 'Soru:',
 'Questions asked in the chat appear here once users start using it. Nothing is simulated.': 'Sohbette sorulan sorular kullanım '
                                                                                             'başladığında burada görünür. '
                                                                                             'Hiçbir şey simüle edilmez.',
 'Questions by language': 'Dile göre sorular',
 'Questions per day': 'Günlük soru sayısı',
 'Recent admin activity': 'Son yönetici etkinliği',
 'Removed': 'Silinen',
 'Removed since then': 'O zamandan beri silinenler',
 'Repeat new password': 'Yeni parolayı tekrarlayın',
 'Replace the current knowledge base with this snapshot?': 'Mevcut bilgi tabanı bu kopyayla değiştirilsin mi?',
 'Replace the whole database with this file?': 'Tüm veritabanı bu dosyayla değiştirilsin mi?',
 'Reply shown to the student': 'Öğrenciye gösterilen yanıt',
 'Request refused': 'İstek reddedildi',
 'Reset password': 'Parolayı sıfırla',
 'Restore': 'Geri yükle',
 'Restore from a backup': 'Yedekten geri yükle',
 'Role': 'Rol',
 'Roles': 'Roller',
 'Roll back to this snapshot': 'Bu kopyaya geri dön',
 'Rollback failed': 'Geri alma başarısız',
 'Run benchmark now': 'Testi şimdi çalıştır',
 'Sample content is labelled as demo data. Replace it with real information before using this site.': 'Örnek içerik demo veri '
                                                                                                      'olarak etiketlenmiştir. '
                                                                                                      'Siteyi kullanmadan önce '
                                                                                                      'gerçek bilgilerle '
                                                                                                      'değiştirin.',
 'Save': 'Kaydet',
 'Saved and published.': 'Kaydedildi ve yayınlandı.',
 'Saved and published. The chatbot now uses this version.': 'Kaydedildi ve yayınlandı. Sohbet botu artık bu sürümü kullanıyor.',
 'Saved.': 'Kaydedildi.',
 'Search': 'Ara',
 'Search tag, title, keyword, example, answer…': 'Etiket, başlık, anahtar kelime, örnek, yanıt ara…',
 'Settings': 'Ayarlar',
 'Several variants: separate them with a line containing only': 'Birden çok varyant: yalnızca şunu içeren bir satırla ayırın:',
 'Sign in': 'Giriş yap',
 'Sign in required': 'Giriş gerekli',
 'Sign out': 'Çıkış yap',
 'Skip to content': 'İçeriğe geç',
 'Slug': 'Kısa ad',
 'Snapshot': 'Kopya',
 'Status': 'Durum',
 'Suggestions:': 'Öneriler:',
 'Support tickets': 'Destek talepleri',
 'System': 'Sistem',
 'TR (variants separated by ---)': 'TR (varyantlar --- ile ayrılır)',
 'Tag': 'Etiket',
 'Tag (unique id, lowercase)': 'Etiket (benzersiz kimlik, küçük harf)',
 'Test before publishing': 'Yayınlamadan önce test et',
 'Test question': 'Test sorusu',
 'The benchmark was run now on the live knowledge base.': 'Karşılaştırma testi şimdi canlı bilgi tabanında çalıştırıldı.',
 'The bot picks one at random.': 'Bot rastgele birini seçer.',
 'The file is checked first (SQLite format, integrity, schema version, an active super administrator). A safety copy of the current database is written to the backups folder before anything is replaced. Everybody must sign in again afterwards.': 'Dosya '
                                                                                                                                                                                                                                                      'önce '
                                                                                                                                                                                                                                                      'denetlenir '
                                                                                                                                                                                                                                                      '(SQLite '
                                                                                                                                                                                                                                                      'biçimi, '
                                                                                                                                                                                                                                                      'bütünlük, '
                                                                                                                                                                                                                                                      'şema '
                                                                                                                                                                                                                                                      'sürümü, '
                                                                                                                                                                                                                                                      'etkin '
                                                                                                                                                                                                                                                      'bir '
                                                                                                                                                                                                                                                      'süper '
                                                                                                                                                                                                                                                      'yönetici). '
                                                                                                                                                                                                                                                      'Herhangi '
                                                                                                                                                                                                                                                      'bir '
                                                                                                                                                                                                                                                      'şey '
                                                                                                                                                                                                                                                      'değiştirilmeden '
                                                                                                                                                                                                                                                      'önce '
                                                                                                                                                                                                                                                      'mevcut '
                                                                                                                                                                                                                                                      'veritabanının '
                                                                                                                                                                                                                                                      'güvenlik '
                                                                                                                                                                                                                                                      'kopyası '
                                                                                                                                                                                                                                                      'backups '
                                                                                                                                                                                                                                                      'klasörüne '
                                                                                                                                                                                                                                                      'yazılır. '
                                                                                                                                                                                                                                                      'Sonrasında '
                                                                                                                                                                                                                                                      'herkesin '
                                                                                                                                                                                                                                                      'yeniden '
                                                                                                                                                                                                                                                      'giriş '
                                                                                                                                                                                                                                                      'yapması '
                                                                                                                                                                                                                                                      'gerekir.',
 'The knowledge base was rolled back. The rollback is a new version; nothing was deleted from the history.': 'Bilgi tabanı geri '
                                                                                                             'alındı. Geri alma '
                                                                                                             'yeni bir sürümdür; '
                                                                                                             'geçmişten hiçbir '
                                                                                                             'şey silinmedi.',
 'The security token of the form is missing or wrong. Reload the page and try again.': 'Formun güvenlik belirteci eksik veya '
                                                                                       'yanlış. Sayfayı yenileyip tekrar '
                                                                                       'deneyin.',
 'Ticket not saved': 'Talep kaydedilmedi',
 'Time (UTC)': 'Zaman (UTC)',
 'Title': 'Başlık',
 'Title (EN)': 'Başlık (EN)',
 'Title (TR)': 'Başlık (TR)',
 'To': 'Bitiş',
 'Topic': 'Konu',
 'Topic list hint (EN)': 'Konu listesi ipucu (EN)',
 'Topic list hint (TR)': 'Konu listesi ipucu (TR)',
 'Total': 'Toplam',
 'Turkish vs English': 'Türkçe ve İngilizce',
 'Type': 'Tür',
 'Typo tolerance': 'Yazım hatası toleransı',
 'Unanswered questions by previous topic': 'Önceki konuya göre yanıtsız sorular',
 'Unanswered texts (redacted)': 'Yanıtsız metinler (maskelenmiş)',
 'Updated': 'Güncellendi',
 'User name': 'Kullanıcı adı',
 'Users and roles': 'Kullanıcılar ve roller',
 'Valid': 'Geçerli',
 'Validate &amp; preview': 'Doğrula ve önizle',
 'Validate &amp; publish': 'Doğrula ve yayınla',
 'Version': 'Sürüm',
 'Weak spots in the knowledge base': 'Bilgi tabanındaki zayıf noktalar',
 'Your role is not allowed to open this page or do this action.': 'Rolünüzün bu sayfayı açma veya bu işlemi yapma yetkisi yok.',
 'Your session is missing or has expired. Please sign in again.': 'Oturumunuz yok veya süresi doldu. Lütfen yeniden giriş yapın.',
 'academic': 'Akademik',
 'active': 'etkin',
 'administrators': 'yönetici',
 'and': 've',
 'answer_en': 'Yanıt (EN)',
 'answer_tr': 'Yanıt (TR)',
 'avg response time': 'ort. yanıt süresi',
 'body_en': 'Metin (EN)',
 'body_tr': 'Metin (TR)',
 'categories': 'kategori',
 'choose a backup file and tick the confirmation box': 'bir yedek dosyası seçin ve onay kutusunu işaretleyin',
 'clarifying questions': 'açıklayıcı sorular',
 'closed': 'kapatıldı',
 'confirm': 'onayla',
 'contact': 'iletişim',
 'current': 'geçerli',
 'development set': 'geliştirme kümesi',
 'disabled': 'pasif',
 'enabled': 'etkin',
 'ends_on': 'Bitiş tarihi',
 'everything: users, backup and restore, audit log': 'her şey: kullanıcılar, yedekleme ve geri yükleme, denetim günlüğü',
 'examples': 'örnek',
 'facilities': 'Tesisler',
 'fallback': 'yedek yanıt',
 'fallback rate': 'yedek yanıt oranı',
 'follow-ups': 'takip sorusu',
 'held-out set': 'ayrılmış (held-out) küme',
 'helpful': 'yararlı',
 'in_progress': 'işlemde',
 'intents': 'niyet',
 'it': 'Bilgi işlem',
 'knowledge base, campus modules, tickets, quality dashboard': 'bilgi tabanı, kampüs modülleri, talepler, kalite paneli',
 'knowledge version': 'bilgi sürümü',
 'library': 'Kütüphane',
 'match rate': 'eşleşme oranı',
 'no': 'hayır',
 'not helpful': 'yararlı değil',
 'note_en': 'Not (EN)',
 'note_tr': 'Not (TR)',
 'of': '/',
 'open': 'açık',
 'open analytics': 'analizi aç',
 'other': 'Diğer',
 'patterns / keywords': 'kalıp / anahtar kelime',
 'pinned': 'Sabitle',
 'place': 'Yer',
 'published': 'Yayında',
 'question_en': 'Soru (EN)',
 'question_tr': 'Soru (TR)',
 'questions': 'soru',
 'read only: analytics and quality dashboard': 'salt okunur: analiz ve kalite paneli',
 'replaces the entire knowledge base': 'tüm bilgi tabanını değiştirir',
 'resolved': 'çözüldü',
 'schema': 'şema',
 'spelling corrected': 'yazım düzeltildi',
 'starts_on': 'Başlangıç tarihi',
 'suggestion': 'Öneri',
 'synonym groups': 'eş anlamlı grup',
 'the backup has no active administrator, you would be locked out': 'yedekte etkin yönetici yok, kendinizi dışarıda bırakırdınız',
 'the current password is wrong': 'mevcut parola yanlış',
 'the database failed the integrity check': 'veritabanı bütünlük denetiminden geçemedi',
 'the file cannot be opened': 'dosya açılamıyor',
 'the file is not a SQLite database': 'dosya bir SQLite veritabanı değil',
 'the knowledge base': 'bilgi tabanı',
 'the knowledge base changed since this run': 'bilgi tabanı bu çalıştırmadan sonra değişti',
 'the last super administrator cannot be demoted': 'son süper yönetici düşürülemez',
 'the last super administrator cannot be disabled': 'son süper yönetici devre dışı bırakılamaz',
 'the new passwords do not match': 'yeni parolalar eşleşmiyor',
 'this user name already exists': 'bu kullanıcı adı zaten var',
 'tick the box to confirm that the whole knowledge base is replaced': 'tüm bilgi tabanının değiştirileceğini onaylamak için '
                                                                      'kutuyu işaretleyin',
 'tick the confirmation box to delete a category': 'kategoriyi silmek için onay kutusunu işaretleyin',
 'title_en': 'Başlık (EN)',
 'title_tr': 'Başlık (TR)',
 'topic': 'Konu',
 'unknown administrator': 'bilinmeyen yönetici',
 'unknown role': 'bilinmeyen rol',
 'usable by the CLI': 'komut satırı tarafından kullanılabilir',
 'wrong answers with high confidence': 'yüksek güvenle verilen yanlış yanıtlar',
 'yes': 'evet',
 '— none —': '— yok —',
 '← All intents': '← Tüm niyetler',
 '← Back to the chatbot': '← Sohbet botuna dön'}


def translate(text, lang):
    """The text in the panel language (English texts are the keys)."""
    return TR.get(text, text) if lang == "tr" else text
