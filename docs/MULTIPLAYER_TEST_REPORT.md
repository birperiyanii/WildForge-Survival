# Çok Oyunculu Test Raporu — v0.3.1 Beta

## Ne test edildi, nasıl
`tests/test_multiplayer.py`: 22 test. Bunlar **aynı bilgisayarda iki ayrı oyun örneği** (Host ve misafir) arasında gerçek TCP soketleriyle (127.0.0.1) çalışıyor. Her şey 3 kez arka arkaya çalıştırıldı ve hepsi geçti. Ayrıca CI'da (GitHub Actions) her gönderimde çalışıyor.

| Alan | Test |
|---|---|
| Protokol | çerçeve, sıkıştırma, bozuk başlık/boyut/JSON reddi, şema (tip, yön, NaN) |
| Bağlantı | aynı dünyaya katılma (seed, karolar, oyuncular birbirini görüyor), sürüm uyumsuzluğu reddi, Acımasız modda red, Host onayı, 3. oyuncunun reddi ("dolu"), lobi + hazır + başlat |
| Senkronizasyon | hareket ve ışınlanma düzeltmesi, kaynak toplama (iki tarafta yok oluyor, eşya misafire gidiyor), envanter korunumu (sahte elmas reddi), sandıktan ikinci kez alma reddi, üretim, inşa (iki yönde görünürlük), izinler, savaş (hasar Host'ta), düşmanın en yakın oyuncuya saldırması, ortak boss (ölçek, ölüm, kayıt), sohbet, katman değişimi (misafir Host'u izliyor, tek başına geçemiyor), çöp veri ve sahte istekler |
| Kurtarma | bağlantı kopması → misafir durumu korunuyor → aynı belirteçle onaysız yeniden bağlanma ve aynı envanter; Host kaydında misafir durumu; Host kapanınca misafire bildirim |
| İnternet yolu | yerel bir aracı sunucuyla Host + misafir eşleşmesi, yanlış oda kodunun reddi |

## Ölçümler (masaüstü, yaklaşık)
- Yeni dünyaya katılma verisi: ~4 KB (dünya büyüdükçe artıyor).
- Oyun sırasında: Host → misafir ~5 KB/sn, misafir → Host ~1.3 KB/sn. Hayvan, boss ve yapı yoğunluğuyla artıyor.
- Host'un ek işlem yükü: dünya farkı hazırlama ~1–2 ms (0.4 sn'de bir), durum paketi < 0.1 ms.

## Ne test EDİLMEDİ
- **İki gerçek Android cihaz arasında bağlantı (LAN, IP, internet).** Geliştirme ortamında telefon yok. Spesifikasyonun istediği gerçek cihaz testleri yapılmadı.
- Wi-Fi ↔ mobil veri geçişi, uygulamanın arka plana alınması, ekran kilidi (yalnızca kod yolu hazır).
- Bluetooth (özellik yok).
- Uzun süreli (saatlerce) iki oyunculu oturum.
- Herkese açık bir internet aracı sunucusu (yok).

## Kabul kriterleri
| Kriter | Durum |
|---|---|
| İki oyuncu aynı dünyada | Evet (aynı makinede iki örnek) |
| LAN çalışıyor | Kod ve yerel test: evet. İki telefon: denenmedi |
| İnternet | Aracı sunucuyla çalışıyor ama yayında sunucu yok. Altyapı tanımlandı ve test edildi |
| Bluetooth | Hayır |
| Hareket, dünya, envanter, boss senkronu | Evet (test edildi) |
| Yaratıcı izinleri | Evet (Host uyguluyor) |
| Kayıt ve yeniden bağlanma | Evet |
| Eşya çoğaltma | Test edilen yollarda yok |
| Gerçek cihaz testi | **Hayır** |
