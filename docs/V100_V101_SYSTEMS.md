# v1.0.0.3.5 — PDF v1.0.0 Final ve v1.0.1 sistemleri

Bu belge v1.0.0.3.5'te eklenenleri listeler; v1.0.0.3.6 denetimi (PDF v0.0.1–v0.6.0) bunlardan ayrı tutulur.

## PDF v1.0.0 Final
- **Özel mağaralar** (game/special_caves.py): Doğal Taş, Kristal, Buz, Mantar, Yeraltı Gölü, Lav, Antik Kalıntı,
  Derin Karanlık; nadir Dev Jeot Odası, Yıldız Mağarası, Batık Tapınak, Fosil Galerisi. Her türün zemini, ışığı,
  ganimeti, canlıları ve tehlikesi var. Eski kayıtlarda keşfedilmiş bölgeler eski kurallarla kalır.
- **Mağara tehlikeleri**: önce uyarı, sonra kısa süre, sonra hafif etki (sıcak, soğuk, spor, karanlık, keskin
  kristal, tuzak). HUD durum satırında süreleriyle görünür.
- **Işığa tepki veren yeraltı canlıları** (game/cave_fauna.py): 14 yeni tür; ışıktan kaçan, kamaşan, ışığa
  gelen, ışık avcısı davranışları.
- **Vinç** (game/crane.py): üretilir, yerleştirilir, katmanlar arası ve yükseklik taşıması, sepet, aşınma ve iple onarım.
- **Kirlilik** (game/pollution.py): hava/su/toprak; eritme, madencilik, yangın, TNT, ağaç kesme kirletir; fidan ve
  yosun/kamış/kömür filtreleri temizler. Etkileri: bitki büyümesi, hayvan doğması, balık, su mikrobu, öksürük.
- **Harita**: boss alanları ve terk edilmiş kamplar (tek seferlik ganimet).
- **Yeni görev türleri** (game/quests_v100.py): kazı, koleksiyon, köy projesi, etkinlik; köylerin etkinlik ticareti.
- **Biyom müziği** (game/biome_music.py): 24 parça, biyoma/katmana/köye/geceye göre geçiş.
- **Çok oyunculu**: misafire görev listesi ve hava durumu eşitlemesi, misafir köylüyle selamlaşır.
- **Başarımlar ve istatistikler**: 9 başarım, 8 istatistik.

## PDF v1.0.1 (arayüz yenileme)
- Ana menü: Devam Et (son dünyaya döner), Başarımlar, İstatistikler, Çıkış (iOS'ta gizli).
- Başarımlar / İstatistikler / Dünyalar penceresi (tüm dünyalar toplu).
- Dünya yedekleri: 10 dakikada bir otomatik yedek, son 5 tutulur, Dünyayı Düzenle > Yedekler'den geri yükleme.
- HUD: durum ikonları (koşullar, güçlendirmeler, mağara tehlikesi, kirlilik), görev takibi, hedef bilgisi.
- Çanta: kategori filtresi ve eşya ayrıntı kartı (takılı eşyayla karşılaştırma).
- Ayarlar > Performans: Pil Dostu / Dengeli / En İyi Görüntü, FPS sınırı, yükleme mesafesi, FPS göstergesi.
- Düğme durumları: devre dışı görünüm, masaüstünde fare üstüne gelince vurgu, basınca kısa parlama.

## Platformlar
docs/PLATFORMS_v1035.md
