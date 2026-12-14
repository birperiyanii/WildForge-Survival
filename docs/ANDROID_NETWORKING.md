# Android Ağ Notları

- **İzinler** (`buildozer.spec`): `INTERNET`, `ACCESS_NETWORK_STATE`, `ACCESS_WIFI_STATE`, `CHANGE_WIFI_MULTICAST_STATE`. Bunlar Android'in "normal" izinleri, yani yükleme sırasında veriliyor ve kullanıcıdan istenmiyor. Bluetooth izinleri istenmiyor çünkü Bluetooth yok.
- **LAN keşfi:** Android, Wi-Fi yayın/çoklu yayın paketlerini varsayılan olarak süzüyor. Tarama sırasında pyjnius ile `WifiManager.MulticastLock` alınıyor. Alınamazsa tarama yine açılıyor ama dünyalar görünmeyebilir; o durumda elle IP girilir.
- **Desteklenen Android:** en düşük API 24 (Android 7.0), hedef API 34. Mimariler arm64-v8a ve x86_64.
- **Arka plan:**
  - Uygulama arka plana alınınca Host dünyayı kaydediyor (`on_pause`).
  - Uzun süre arka planda kalan bir Host'u Android durdurabilir. Bu durumda misafir 12 sn içinde "bağlantı koptu" uyarısı alıyor ve 5 kez yeniden bağlanmayı deniyor.
  - Ekran kilidi de aynı şekilde davranıyor.
- **Ağ değişimi:** Wi-Fi ↔ mobil veri değişince IP değişiyor ve LAN oturumu kopuyor. Aracı sunucuyla bağlanan misafir yeniden bağlanmayı deniyor.
- **Gerçek cihaz testi:** yapılmadı. İzinler ve MulticastLock yalnızca kod düzeyinde hazır.
