# Bilinen Sorunlar ve Sınırlamalar

## v1.1.0
- Gerçek telefonda test edilmedi; dokunmatik zamanlamalı blok (0.25 sn) gerçek cihazda ayar isteyebilir.
- Yeni silahlar elde mevcut silah tipinin çizimiyle görünür (ikonları kendine özgü).
- Ayrı büyü ağacı ekranı yok (ustalık büyü seviyelerinden hesaplanır).
- Düşmanların kaçınması yalnız mermilere karşı; yakın dövüşte kaçınma yok.

## v1.0.0
- **Doğrulanmadı:** iki telefonda LAN, internet (aracı sunucu) ve Bluetooth; 60 FPS ölçümü. Bkz. TEST_REPORT.md.
- Kirlilik sistemi yok (PDF'te var; bilinçli olarak eklenmedi).
- Misafir NPC'lerle konuşup ticaret yapamaz (yalnız dünya sahibi).
- Görevler ve başarımlar dünya sahibinde ortaktır; misafirin yalnızca istatistikleri kişisel.
- (Düzeldi v1.1.1) Ayrı "Vinç" nesnesi eklendi: eşyaları katmanlar arasında taşır.
- Dünya sahibi düşerse arkadaşı onu ayağa kaldıramaz (kendi yeniden doğma noktasında kalkar).

## v0.6.0
- **Doğrulanmadı:** gerçek cihazda denenmedi; dokunuş testi test ortamında, APK açılış testi emülatörde.
- PDF beş mod istiyor; kullanıcının önceden istediği Özelleştirilmiş Dünya altıncı seçenek olarak duruyor.
- Kayıtlı dünyada mod değiştirme artık kısıtlı (Acımasız ve Kıyamet kilitli, Yaratıcı'dan çıkış yok).
- Yaratıcı yükselt/alçalt gerçek yükseklik değil, karo türü basamağıdır (derin su → su → kum → çimen → kayalık → dağ).
- "Bulutlu" hava hafif sis olarak çizilir; ayrı bulut görseli yok.
- Yaratıcı NPC'ler yakında köy olmalıdır (en yakın köye bağlanır); köy yoksa yerleştirilmez.
- Geri al/yinele oturum içindedir; oyundan çıkınca geçmiş sıfırlanır (düzenlemeler kalır).

## v0.1.0
- **Doğrulanmadı:** Oyun hiçbir sürümde gerçek Kivy penceresinde/Android'de açılmadı (geliştirme ortamında Kivy kurulamadı). Tüm mantık testli; arayüz yalnızca sahte Kivy ile çalıştırıldı.
- 60 FPS iddia edilmiyor: chunk üretimi masaüstünde ~5 ms; telefonda 20–30 ms olabilir (0.1 sn'de bir chunk ile sınırlı ama kısa takılmalar mümkün). Gerekirse üretim satır satır bölünebilir.
- Nehirler gerçek akış simülasyonu değil; gürültü tabanlı, alçakta genişleyen kanallar. Nadiren göle bağlanmadan bitebilir.
- Biyomlar yalnızca altyapı: Yeşil Orman dışındakiler henüz farklı görünmez/davranmaz.
- Canlılar kalıcı değil (uzaklaşınca kaldırılır, yakında yeniden doğar). Evcil/kalıcı canlılar ileride kayıt alanına eklenecek.
- Eski (gen 1) dünyalarda başlangıçta "acil gölet" kazılmış nadir seed'ler farklı açılabilir.

## v0.0.5
- **Doğrulanmadı:** Yeni HUD (5 çubuk + durum satırı), sağlık paneli ve yağmur efekti gerçek ekranda denenmedi; küçük ekranlarda çubuk paneli kalabalık olabilir.
- Denge değerleri yalnızca simülasyonla ayarlandı; gerçek oynanışla ince ayar gerekebilir (özellikle gece sıcaklığı ve mide riski).
- ~~Yağmur sesi yok.~~ v0.5.0'da eklendi.
- Ölünce tüm hastalık ve yaralar sıfırlanır (bilinçli tasarım; tartışmaya açık).
- v0.0.4'teki "ısınma yalnızca ek iyileşme" sınırlaması **giderildi** (vücut sıcaklığına bağlandı).

## v0.0.4
- **Doğrulanmadı:** İnşa çubuğu ve dünyaya dokunarak hedef seçme gerçek dokunmatik ekranda denenmedi.
- Duvarlar her yönde karonun tamamını engeller (ince duvar çarpışması yok).
- Yatak tek karo; çift karolu yatak ileride.
- Uyurken üretim kuyruğu ilerlemez.
- Kamp ateşinde ısınma şimdilik yalnızca ek iyileşme verir (sıcaklık sistemi v0.0.5).
- v0.0.1'deki "yapılar kaldırılamaz/döndürülemez" sınırlaması **giderildi**.

## v0.0.3
- **Doğrulanmadı:** Yeni üretim penceresi (sekme, kuyruk, iptal) gerçek ekranda denenmedi.
- Tarif değişikliği: Duvar, kapı, sandık ve mızrak artık çalışma tezgâhı istiyor; eski kayıtlarda envanterdeki eşyalar etkilenmez.
- Sürükle-bırak yok; taşıma "seç ve dokun" ile yapılıyor.

## v0.0.2
- **Doğrulanmadı:** Sesler ve yerdeki eşya animasyonu gerçek cihazda denenmedi.
- Yerde 1000'den fazla eşya yığını birikirse en eskisi silinir (pratikte yakındaki aynı eşyalar birleştiği için ulaşılması zor).
- Kırık araç tamir edilemez (tamir/yeniden kullanım sonraki sürümlere).
- v0.0.1'deki "envanter doluyken et kaybolur" ve "Bırak eşyayı siler" sorunları **düzeltildi**.
- v0.0.1'deki "kaynaklar yenilenmez" ve "dayanıklılık yok" sınırlamaları **giderildi**.

## v0.0.1
- **Doğrulanmadı:** Kivy arayüzü gerçek ekranda/Android'de henüz çalıştırılmadı. İlk açılışta arayüz hatası çıkabilir; FPS ölçümü yapılmadı.
- Envanter doluyken avlanan hayvanın eti kaybolur (yere düşen eşya sistemi v0.0.2'de).
- "Bırak" eşyayı siler; eşyaların yere düşmesi v0.0.2'de.
- Toplanan çalı, ot ve mantarlar yeniden büyümez (yenilenme v0.0.2'de). Dünya büyük olduğu için uzun süre yeterli.
- Araçların dayanıklılığı yok (v0.0.2).
- Ses efekti yok (v0.0.2).
- Yapılar kaldırılamaz/döndürülemez (v0.0.4).
- Yeni dünya üretimi telefonda birkaç saniye sürebilir (yükleme ekranı yalnızca yazı).

## 0.0.6 Beta
- [Düzeltildi] Envanter/Üretim paneli çökmesi (GameScreen.sprites eksikti).
- [Düzeltildi] StatBars joystick üstünde.
- [Düzeltildi] SettingsPanel isim çakışması.
- [Açık] Bulut testinde FPS 9–20 (yazılım render); karanlık maskesi Python döngüsü — optimize edilecek.

## v0.2.0
- [Bilinen sınır] Asansör yok (yalnızca genişletilebilir altyapı); katmanlar çukur/ip ile bağlı.
- [Bilinen sınır] Canlılar engellerin etrafından yol bulmaz (önceki sürümlerden), dar mağaralarda takılabilirler.
- [Açık] Bulut testinde (yazılım render) yeraltında FPS 10-20; katman geçişindeki ilk karede kısa takılma (chunk üretimi).

## v0.5.1

### Bilinen (açık)
- Bluetooth (Beta) yalnızca kod ve masaüstü statik kontrolle doğrulandı; **iki gerçek Android telefonda
  denenmedi**. Bağlantı kurulamazsa Wi-Fi (hotspot) yöntemi kullanılmalı.
- Referans görsellere uyarlanan pencereler test ortamında (Linux, 3 ekran boyutu) ekran görüntüsüyle
  doğrulandı; gerçek telefonda denenmedi.
- Günlüğün Başarımlar dışındaki sekmeleri yeni çerçeveye taşındı, iç kartları v0.5.1'in önceki tasarımıyla kaldı.
- Hızlı İşaretler'deki "Tehlike" mağara çukurlarını gösterir (ayrı bir tehlike işareti türü henüz yok).

### Düzeltildi
- Günlük Görevler sekmesindeki yazı hatası (TypeError) ve gezegen biyom kartlarındaki KeyError.
- Duraklat menüsünde uzun bölge adı ve saat yazısının kutusundan taşması.
- Sol üst göstergelerin ekranda fazla yer kaplaması (varsayılan %35 küçüldü).

## v0.5.0

### Bilinen (açık)
- Çok oyunculu (Beta):
  - Misafirin karakter görünümü ağ üzerinden gönderilmiyor; diğer oyuncular eski varsayılan görünümle çizilir.
  - Misafirin sal/tekne ve olta kullanımı Host'ta çalışacak biçimde ayrı tutuluyor, ama iki cihazla denenmedi.
  - İstatistik ve başarımlar yalnızca Host'a sayılıyor.
- Mevsim arazinin rengini bütünüyle değiştirir (su dahil); kar örtüsü yalnızca hafif bir beyaz katman, karolar
  gerçekten karla değişmez.
- Hava olayı biyoma göre gün başında belirlenir. Biyom değiştirince o biyomun hava olayı geçerli olur.
- Kazı alanları yalnızca v0.5.0'dan sonra keşfedilen bölgelerde çıkar (eski bölgeler bilinçli olarak değişmez).
- Sal ve tekne karo karo ilerler; araç nesnesi oyuncunun bulunduğu karoya taşınır. Kıyıda inerken bazen bir kez
  daha dokunmak gerekebilir.
- Telefonda gerçek cihaz testi yapılmadı (emülatör açılışı ve 3 ekran boyutunda dokunuş testi yapıldı).

### Düzeltildi
- Kamp seti seçiliyken yerleştirme önizlemesi çöküyordu (dokunuş testinde yakalandı, düzeltildi).
- Yağmur sesi yoktu (v0.0.5'ten beri açık): eklendi.
- Dokunuş testinde köy ihtiyacı adımı gün dönümünde ihtiyaç listesi yenilenince kalabiliyordu (test düzeltildi).

## v0.4.1

### Düzeltildi
- Android'de her dokunuş iki kez geliyordu (envanter tuşları çalışmıyordu).
- Tuş düzenleyicide gizle/göster çalışmıyordu.

## v0.4.0

### Bilinen (açık)
- Canlılar, evcil hayvanlar ve NPC'ler engellerin etrafından yol bulmaz. Takılan evcil hayvan yana kayar ya da
  oyuncunun yanına yetişir; takılan NPC kısa süre sonra hedefine atlar (oyuncu görmüyorsa). Bu bazen fark edilebilir.
- Köy yapıları seed'den üretilir; köy içinde oyuncunun kurduğu bir yapı, sonradan açılacak bir yapının yerine denk
  gelirse o yapı görünmez.
- NPC'ler yalnızca köy yakınındayken (≈47 karo) yaşar; uzaktayken zaman durur (bilinçli performans kararı).
- Evcil hayvan kalıcı ölümü kararlaştırılmadı; evcil hayvanlar yalnızca bayılır.
- ~~Tohum Kesesi tarım sistemi gelene kadar yalnızca ticaret malı.~~ v0.5.0'da tarım geldi.
- ~~Mevsim sistemi yok.~~ v0.5.0'da mevsimler geldi.
- Çok oyunculu (Beta): misafir NPC ile konuşamaz, ticaret yapamaz, evcilleştiremez; evcil hayvanlar Host'a aittir.
- Telefonda gerçek cihaz testi yapılmadı (emülatör ve masaüstü testleri yapıldı).

## v0.3.1 Beta

### Düzeltildi
- **[Kritik]** 0.0.6 Beta'dan v0.3.0'a kadar bütün APK'lar telefonda "Loading" ekranında kapanıyordu: `tiles.bin` APK'ya girmiyordu (`source.include_exts`). Düzeltildi ve emülatörde açılış testiyle doğrulandı.
- Kivy'nin yerleşik `SettingsPanel` sınıfıyla ad çakışması, ayarlar penceresinin açılmasını engelliyordu (yeni pencere `OptionsPanel`).
- Ayarlar (ses, büyük düğme, sol el) yalnızca pencere kapanınca uygulanıyordu; artık anında uygulanıyor.
- Herhangi bir tuştaki beklenmeyen hata oyunu kapatıyordu; artık yakalanıp kaydediliyor ve oyun devam ediyor.

### Bilinen (açık)
- Bluetooth çok oyunculu yok.
- Herkese açık bir internet aracı sunucusu yok.
- (Düzeldi v1.1.1, Beta) Host devri: misafir tam dünyayı devralır. Gerçek iki cihazda denenmedi.
- Misafir katmanı tek başına değiştiremiyor ve maden arabasına binemiyor (Beta sınırı).
- Ağ trafiği şifreli değil.
- Boss savaşının ortasında kaydedip yüklenince boss sunağına çekiliyor (v0.3.0'dan beri).
- Telefonda gerçek cihaz testi yapılmadı.
