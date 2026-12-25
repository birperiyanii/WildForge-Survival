# Çok Oyunculu Kurulum (en fazla 6 oyuncu)

Çok oyunculu ayrı bir mod değildir; Sonsuz, Barışçıl, Yaratıcı (ve kullanıcının istediği Özelleştirilmiş Dünya)
dünyalarında açılabilir. Acımasız ve Kıyamet dünyaları çok oyunculu açılamaz (menüde ve oyun mantığında engelli).

| Yöntem | Ne gerekir | Durum |
|---|---|---|
| Yerel Wi-Fi / LAN | İki cihaz aynı ağda (ya da biri hotspot açar) | Test ortamında çalışıyor; gerçek cihaz testi bekliyor |
| İnternet | Bir aracı sunucu (SERVER_SETUP.md) | Kod hazır; herkese açık sunucu yok |
| Bu telefon, bilgisayar ya da online sunucu | docs/SUNUCU_REHBERI.md | Test ortamında çalışıyor; gerçek cihaz testi bekliyor |
| Bluetooth (Beta) | Android, eşleştirilmiş iki cihaz | Gerçek cihazda denenmedi |

## Adımlar
1. Host: dünyayı açar > Duraklat > Çok Oyunculu > yöntemi seçer > lobi açılır (davet kodu görünür).
2. Misafir: Ana menü > Çok Oyunculu > Dünyaya Katıl > LAN listesi / davet kodu / Bluetooth cihazı.
3. Host katılım isteğini onaylar. Yedinci oyuncu "Dünya dolu" ile reddedilir. Şifreli dünyada doğru şifre onayın
   yerine geçer.
4. Host isterse misafiri çıkarabilir, inşa/sandık/üretim izinlerini açıp kapatabilir.

## Birlikte oynarken (v1.0.0)
- Haritada öteki oyuncuların konumu görünür; "Ortak İşaret Bırak" işaretleri bütün oyuncularda görünür.
- Sohbet penceresi: yazılı sohbet, hızlı mesajlar, ifadeler; **Seçili Eşyayı Ver** ve **Arkadaşını İyileştir**
  (sargı/ilaç/şifa iksiri; düşmüş misafiri olduğu yerde ayağa kaldırır). İkisi de 4 karo içinde çalışır.
- Mağara geçidi: oyunculardan biri kullanınca diğeri 6 karo içindeyse ikisi birlikte geçer.
- Bosslar oyuncu sayısına göre can, hasar ve saldırı hızıyla birlikte ölçeklenir.
- Misafirin envanteri, sağlığı ve kişisel istatistikleri Host'un dünya kaydında ayrı saklanır.
