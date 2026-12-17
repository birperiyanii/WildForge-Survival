# Çok Oyunculu Sistem (Beta) — v0.3.1

**Durum: Beta.** En fazla 2 oyuncu (Host + 1 misafir).

| Özellik | Durum |
|---|---|
| LAN (aynı Wi-Fi), otomatik bulma | Çalışıyor. Aynı makinede iki örnekle test edildi; iki telefonla **denenmedi** |
| IP + port ile elle bağlanma | Çalışıyor (aynı test) |
| İnternet (aracı sunucu + oda kodu) | Çalışıyor (yerel aracı sunucuyla test edildi). **Herkese açık sunucu yok**, kendin çalıştırmalısın |
| Bluetooth | **Yok.** Kapalı; oyunda nedeni yazıyor |
| Host devri (Host kapanınca misafirin devam etmesi) | **Beta (v1.1.1).** Host 45 sn'de bir tam kayıt gönderir; misafir bütün dünyayı devralır, eski Host kayıtlı misafir olur |
| Ağ şifrelemesi | **Beta (v1.1.1).** DH (RFC 3526 grup 14) + BLAKE2b; dinlemeye ve değiştirmeye karşı. Kimlik doğrulama yok (MITM) |

## Oyun modları
- Destekleyen modlar: **Sonsuz Hayatta Kalma, Barışçıl Keşif, Yaratıcı.**
- Kapalı olanlar: **Acımasız** (ölüm kalıcı ve dünya siliniyor; iki oyunculu adil uygulanamıyor) ve **Kıyamet** (tek oyuncu dengesiyle tasarlandı). Bağlanmak isteyen oyuncuya bu neden yazılıyor.
- Mod kuralları değişmiyor. Sonsuz'da ölen misafir, Host'un yanında yeniden doğuyor. Barışçıl'da düşmanlar saldırmıyor. Yaratıcı'da Yaratıcı araçlarını kimin kullanacağına Host izin veriyor.

## Ekranlar
Ana menü > **Çok Oyunculu**: Dünya Oluştur ve Davet Et · Mevcut Dünyaya Katıl · LAN Dünyalarını Tara · İnternet Üzerinden Katıl · Bluetooth · Bağlantı Geçmişi · Kayıtlı Arkadaş/Cihaz · Bağlantı Durumu · Multiplayer Ayarları · Bağlantı Sorunlarını Giderme.

**Lobi ekranında** şunlar görünüyor: dünya adı, Host, mod, seed, oyuncular (n/2), bağlantı yöntemi, durum, hazır durumları, dünyanın yüklenip yüklenmediği, yerel adresler ve oda kodu. Host buradan katılma isteklerini kabul ya da reddediyor, yeni bağlantı kabulünü açıp kapatıyor, onay biçimini seçiyor (her istek sorulur / otomatik), izinleri belirliyor ve iki oyuncu da hazır olunca oyunu başlatıyor.

**Oyun içinde:**
- Diğer oyuncu adı ve can çubuğuyla çiziliyor; mini haritada mavi nokta olarak görünüyor.
- Sol üstte bağlantı göstergesi var: ad, mesafe (m) ve gecikme (renkli). Bağlantı koparsa "bağlantı koptu" ya da "yeniden bağlanıyor" yazıyor.
- Sohbet düğmesi: metin, 8 hazır mesaj ve emoji kısayolları; geçmiş de tutuluyor.
- Duraklat menüsü:
  - Host için: "Çok Oyunculu (Host)" penceresi (izinler, oyuncuyu çıkarma, yeni bağlantılar, internetten açma).
  - Tek oyunculu oyunda: "Arkadaşını Davet Et (Wi-Fi)" (lobisiz, oyun içinden).
  - Misafir için: "Dünyadan Ayrıl".

## İzinler (Host belirler)
İnşa yapma, yapı/blok kırma, kaynak toplama, sandık kullanma, üretim, Yaratıcı araçları. Yaratıcı yetkisi yalnızca Yaratıcı modda açılabiliyor. Bütün izinleri **Host** uyguluyor; misafir tarafındaki kontroller yalnızca bilgi amaçlı.

## Görev, NPC, çiftçilik, balıkçılık
Bu sistemler oyunda henüz yok, bu yüzden senkronize edilecek bir şeyleri de yok. Eklendiklerinde aynı Host yetkili yapıya (aktör) bağlanacaklar.

## v0.4.0 ile değişenler (Beta)
- Durum mesajındaki canlı satırlarına varyant, yavru bilgisi, evcil hayvan adı ve saklanma eklendi (sona eklenen alanlar;
  eski istemci yok sayar). Yakındaki NPC'ler (`np`) misafire çizim için gönderiliyor.
- NPC ile konuşma, ticaret, görev ve evcilleştirme şimdilik yalnızca Host'ta. Misafir bunları denediğinde bilgi mesajı
  görür. Evcil hayvanlar Host'a aittir.
