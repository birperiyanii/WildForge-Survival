# WildForge Survival v1.0.0.3.5 — Platformlar

Oyun tek bir kod tabanıyla (Python + Kivy) Android, Windows, macOS ve iOS'ta çalışır. Web sürümü şimdilik
ertelendi: Kivy tarayıcıda çalışmaz, arayüzün tarayıcı için yeniden yazılması gerekir.

| Platform | Paket | Nasıl derlenir | Senden gereken |
|---|---|---|---|
| Android | .apk | Actions > APK derlemesi (mevcut) | Yok |
| Windows | .zip içinde WildForgeSurvival.exe | Actions > "Masaüstü Derle" > Run workflow | Yok. İmzasız olduğu için ilk açılışta "Windows kişisel bilgisayarınızı korudu" uyarısı çıkar: "Ek bilgi" > "Yine de çalıştır". |
| macOS | .zip / .dmg içinde WildForge Survival.app (Apple Silicon ve Intel ayrı) | Aynı iş akışı | Yok. İlk açılışta sağ tık > Aç. Uyarısız dağıtım için Apple Developer Program (yılda 99 USD) ve imza sırları. |
| iOS | Simülatör .app, imzasız .xcarchive ve .ipa | Actions > "iOS Derle" > Run workflow | Telefona kurmak için imza: ücretsiz Apple kimliğiyle Mac'te Xcode ya da Sideloadly (7 günde bir yeniden kurulum) veya Apple Developer Program. |

## Kontroller
- Masaüstü: WASD / ok tuşları hareket, 1-9 hızlı erişim, 0 çanta, fare tekerleği hızlı erişimde gezinir, Esc
  pencereyi kapatır / duraklatır. Tuşlar Ayarlar > Kontroller'den değiştirilebilir. Fare tıklaması dokunmatik
  düğmelerin hepsinde çalışır; düğmeler fare üstüne gelince vurgulanır.
- Oyun kumandası (v1.0.0.3.4) masaüstünde de çalışır.
- iOS: Android ile aynı dokunmatik arayüz; ekran çentiği için güvenli alan payı kullanılır. Ana menüde Çıkış düğmesi
  iOS'ta gizlenir (Apple kuralı).

## Çok oyunculu
- Windows, macOS, iOS ve Android aynı ağ protokolünü kullanır; aynı oyun sürümündeki cihazlar Wi-Fi (yerel ağ)
  ve aracı sunucu üzerinden birlikte oynayabilir. Sürüm kontrolü bağlantıda yapılır (1.0.0.3.5 ↔ 1.0.0.3.5).
- Bluetooth yalnızca Android'de vardır; diğer platformlarda o seçenek görünür ama "bu cihazda yok" der.
- iOS'ta yerel ağ izni ilk Wi-Fi oyununda sorulur (Info.plist NSLocalNetworkUsageDescription).
- iOS'ta aynı ağdaki oyunları otomatik bulma (yayın paketi) Apple'ın ayrıca onayladığı bir izin ister
  (multicast entitlement). Bu izin olmadan iPhone'da "IP ile Katıl" ve aracı sunucu çalışır, otomatik liste boş kalabilir.

## Kayıtlar
Her platform kendi kullanıcı klasörüne kaydeder (Windows: %APPDATA%, macOS: ~/Library/Application Support,
iOS: uygulama belgeleri). Dünya yedekleri aynı klasörde `backups/` altındadır.

## Doğrulama (bu sürümde yapılan)
- PyInstaller paketi Linux'ta derlendi ve açıldı (ana menü ekran görüntüsü alındı); aynı .spec Windows ve macOS
  runner'larında kullanılır.
- iOS uygulama klasörü (packaging/ios/stage_app.py) hazırlandı ve giriş noktası denetlendi. iOS derlemesi bir Mac
  runner'da yapılır; bu ortamda Mac olmadığı için yalnızca GitHub Actions'ta denenebilir.
- İki iş akışı da yalnızca elle başlatılır (workflow_dispatch); push ya da etiketle kendiliğinden çalışmaz.
