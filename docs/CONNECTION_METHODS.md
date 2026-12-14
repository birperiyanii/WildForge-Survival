# Bağlantı Yöntemleri

## 1. LAN (aynı Wi-Fi) — çalışıyor
- Host lobiyi açınca TCP 47810 dinleniyor ve UDP 47811'e duyuru yapılıyor. Misafir "LAN Dünyalarını Tara" ekranında dünyayı tek dokunuşla bulup katılıyor.
- Otomatik bulma çalışmazsa lobide yazan `IP:port` "Mevcut Dünyaya Katıl" ekranından elle girilebiliyor.
- **Engeller:**
  - Misafir ağları ve bazı okul/iş ağları cihazların birbirini görmesini engelliyor (istemci yalıtımı).
  - Bazı modemler UDP yayınını iletmiyor; bu durumda elle IP girmek gerekiyor.
- **İnternetsiz yakın oyun:** bir telefon hotspot açar, diğeri ona bağlanır; ardından LAN normal çalışır.

## 2. İnternet — aracı sunucu ile çalışıyor, ama hazır bir sunucu yok
- **Doğrudan bağlantı:** iki cihaz farklı ağlardaysa çoğu zaman mümkün değil.
  - Ev modemlerinin NAT'ı dışarıdan gelen bağlantıyı almıyor.
  - Mobil operatörlerin CGNAT'ı ise port yönlendirmeyi de imkânsız kılıyor.
  - Host modeminde TCP 47810'u yönlendirdiyse misafir Host'un genel IP'sine "Mevcut Dünyaya Katıl" ile doğrudan bağlanabilir. Mobil veride bu genellikle mümkün değil.
- **Seçilen mimari: aracı sunucu (relay).**
  - `tools/relay_server.py` herkese açık bir makinede çalışıyor (Python 3.8+, TCP 47812).
  - Host bir oda koduyla kaydoluyor, misafir aynı kodla katılıyor ve sunucu iki bağlantının baytlarını birbirine aktarıyor.
  - Oyun verisi yorumlanmıyor ve saklanmıyor; bütün doğrulama yine Host'ta.
  - Oda kodu tek başına güvenlik değil: Host'un onayı ve sürüm denetimi yine uygulanıyor.
- **Neden STUN/TURN ya da NAT delme değil:**
  - UDP delik açma CGNAT'ta güvenilir değil.
  - TURN zaten bir aracı sunucu gerektiriyor.
  - Basit bir TCP aracısı Kivy/Python ile en güvenilir ve bakımı en kolay çözüm.
- **Gereksinim ve maliyet:** küçük bir VPS yetiyor (1 vCPU, 512 MB, ~5 $/ay düzeyi). Oyun başına trafik ~5–20 KB/sn. Sunucuyu çalıştırmak ve güncel tutmak sahibinin sorumluluğunda. **Bu sürümde böyle bir sunucu yayında değil**; oyunda bu açıkça yazıyor.

## 3. Bluetooth — bu Beta'da yok
- Gerekenler:
  - Android Bluetooth Classic (RFCOMM) soketleri. BLE, oyun verisi hacmi için uygun değil.
  - Android 12+ izinleri (`BLUETOOTH_SCAN`, `BLUETOOTH_CONNECT`) ve eski sürümlerde konum izni.
  - Eşleşme ve keşif akışı; bunun pyjnius ile yazılması gerekiyor.
- Geliştirme ortamında Bluetooth donanımı ve iki telefon olmadığı için doğrulanamadı. Spesifikasyon test edilmemiş özelliği çalışıyor gibi göstermeyi yasakladığı için menüde "kapalı" yazıyor ve nedeni açıklanıyor.
- Yerine önerilen: hotspot + LAN.
