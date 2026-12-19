# İlerleme

## v1.0.0.3.3 — APK doğrulaması bekleniyor
- Taban: `v1.0.0.3.1`; çalışma dalı `fix/world-generation-v1.0.0.3`.
- Düzeltildi: misafirin kendi katmanındaki chunk akışı ve yeniden bağlantı sırasında `config` sabitleri eksikti.
- Mod yöneticisi: HTTPS JSON kataloglarından yalnızca güvenli tarif verisi yüklenir. Modlar yeni dünyalara seçilir; kayıtlı dünyalar manifest kopyalarını taşır ve birbirinden/vanilla dünyalardan yalıtılır.
- Modlu çok oyunculu, istemcilerde mod eşitliği el sıkışması olmadığından kapalı.
- Sürüm tanımı 1.0.0.3.3 olarak güncellendi; APK sayısal sürüm kodu 10000303.
- Mod deneme testleri 9/9; çok oyunculu testler 24/24 geçti. Tam regresyon yerel ortamda ağ ve test bağımlılığı kısıtlarına takıldı; ilgili test kümeleri ayrıca başarıyla tekrarlandı.
- APK derlemesi, CI tam regresyonu ve emülatörde açılış kontrolü tamamlanmayı bekliyor. Gerçek cihaz testi ayrıca bekliyor.

## v1.0.0 — durum denetimi (kod ve testlerle doğrulandı; belgeye değil koda bakıldı)

Kategoriler: **Tamam** · **Kısmen** · **Uygulanmadı** · **Hatalı** · **Test edilmedi** (gerçek cihaz gerektirenler).
Bütün "Tamam" maddeler birim testleri ve 3 ekran boyutunda dokunuş testiyle denendi; hiçbiri gerçek telefonda denenmedi.

| Sistem | Durum | Not |
|---|---|---|
| Sonsuz dünya, chunk akışı, seed, güvenli başlangıç | Tamam | |
| 12 ana + 12 özel yüzey biyomu, doğal geçişler | Tamam | |
| Yeraltı: 5 katman (Yüzey Altı → Özel Derinlik) | Tamam | |
| Mağara türleri: taş, kristal, buz, **mantar (v1.0.0)**, göl, lav, antik, derin karanlık | Tamam | Eski kayıtlarda keşfedilmiş mağaralar eski haliyle kalır (mağara revizyonu 2) |
| Gizli odalar, terk edilmiş sandıklar, **terk edilmiş maden koridorları (v1.0.0)** | Tamam | |
| Yeraltı tehlikeleri: çökme, gaz, lav, **su baskını (v1.0.0)**, karanlık | Tamam | Zehirli bölge = gaz cebi |
| Yeraltı bossları (Kraliçe Örümcek, Taş Golem) ve diğer bosslar | Tamam | 2 oyuncuda can + hasar + saldırı hızı birlikte ölçeklenir |
| 14 maden kaynağı, damarlar, derinlik/biyom dağılımı, tükenme | Tamam | |
| Raylar, maden arabası, asansör | Tamam | |
| Basit vinç | Kısmen | Dikey taşıma asansörle yapılır; ayrı vinç nesnesi yok |
| Tarım, hayvancılık, balıkçılık, yemek, mevsimler, hava | Tamam | |
| **Genetik ve kalıtım (v1.0.0)**: hayvan ve bitki özellikleri | Tamam | |
| Ekosistem: popülasyon, avcı-av, göç, üreme, aşırı avlanma | Tamam | |
| **Orman yangını ve toparlanma (v1.0.0)** | Tamam | |
| Kirlilik | Uygulanmadı | Bilinçli olarak eklenmedi; ileride bölgesel bir değer olarak eklenebilir |
| NPC'ler, 11 meslek + 2 özel biyom mesleği, köyler, ticaret, görevler | Tamam | |
| Evcil hayvanlar, binekler, komutlar, çanta; **aksesuarlar (v1.0.0)** | Tamam | Kalıcı evcil hayvan ölümü eklenmedi (önceki karar korundu) |
| Beş mod + Özelleştirilmiş Dünya, ölüm kuralları, mod güvenliği | Tamam | |
| Yaratıcı Mod | Tamam | |
| Keşif günlüğü, koleksiyon, müze, arkeoloji, başarımlar | Tamam | |
| Harita: oyuncu, **ikinci oyuncu ve ortak işaretler (v1.0.0)** | Tamam | |
| Kayıt: sürüm geçişi, yedek, bozuk kayıt algılama | Tamam | |
| Çok oyunculu: 2 oyuncu sınırı, Host onayı, çıkarma, izinler, sohbet, hızlı mesaj, ifade | Tamam | |
| **Yardımlaşma (v1.0.0)**: eşya verme, iyileştirme, ayağa kaldırma, birlikte katman geçişi | Tamam | Host düşerse kendi yeniden doğma noktasında kalkar |
| Kişisel / ortak ilerleme ayrımı | Kısmen | Misafirin istatistikleri ayrı; görevler ve başarımlar dünya sahibinde (ortak) |
| Misafirin NPC ile konuşma/ticareti | Uygulanmadı | Diyalog ve ticaret yalnız Host'ta |
| LAN bağlantısı | Test edilmedi | Test ortamında iki süreç arasında çalışıyor; iki telefonda denenmedi |
| İnternet bağlantısı | Kısmen | Aracı sunucu kodu hazır (SERVER_SETUP.md); herkese açık sunucu yok |
| Bluetooth | Test edilmedi | Gerçek cihazda hiç denenmedi |
| 60 FPS | Test edilmedi | Gerçek cihazda ölçülmedi |
| Android APK | Tamam | Emülatörde açılış testi; gerçek cihaz testi bekliyor |


## v0.6.0 — tamamlandı (Beta, dal: v051-bu-oturum)
- Beş mod ayrı kurallarla; dünya oluşturma ayarları gerçekten üretimi etkiler; seed paylaşım kodu; başlangıç
  biyomu tek/çok/rastgele; mod veri güvenliği; Acımasız koşu arşivi ve Yeni Koşu; Kıyamet bölgeleri.
- Yaratıcı Mod: envanter, 14 araç, geri al/yinele, zaman, hava, canlı/NPC yönetimi, hazır yapılar, uçuş.
- 396 birim testi geçiyor (31'i v0.6.0). Dokunuş testine dünya ekranı, kategori sekmeleri, Yaratıcı menü/araç
  çubuğu ve Yeni Koşu eklendi. Gerçek cihazda denenmedi.

## v0.5.1 — tamamlandı (Beta, ayrı dal: v051-bu-oturum)
- 13 görsellik düzenleme listesi: envanter, Duraklat, Sağlık, Harita, Günlük/Başarımlar referanslara birebir;
  sikke marketi; dünya özelleştirme, yeniden adlandırma ve kapak; klavye/fare modu; FPS/chunk ayarları;
  göstergeler küçültüldü ve taşınabilir; güvenli alan.
- Bluetooth (Beta) eklendi; gerçek cihazda denenmedi.
- 340 birim testi geçiyor. Dokunuş testi 3 ekran boyutunda; APK emülatörde açılış testinden geçti mi bilgisi
  sürüm notunda.
- Kalan: v0.6.0 → v1.1.0 PDF'leri, herkese açık aracı sunucu, Host devri, misafirin katman/maden arabası,
  özel biyomlar, envanterde sürükle-bırak.

## v0.1.0 — Sonsuz dünya ve prosedürel üretim
Kod tamamlandı, **110 mantık testinin tamamı geçiyor** (v0.0.1–v0.0.5 testleri dahil). Çizim kodu sahte Kivy ile 300 karelik uzun bir yürüyüşte hatasız çalıştı. Gerçek ekran ve Android ölçümü yapılmadı.

| # | Kontrol | Durum |
|---|---|---|
| 1 | Yeni dünya oluşturma | ✅ |
| 2 | Rastgele seed | ✅ |
| 3 | Kullanıcı seed'i (sayı ve kelime) | ✅ |
| 4 | Aynı seed → aynı dünya | ✅ (arazi, biyom, nesneler, başlangıç) |
| 5 | Farklı seed → farklı dünya | ✅ |
| 6 | Her yönde yeni chunk | ✅ |
| 7 | Chunk sınırında boşluk/çarpışma hatası | ✅ yok (sınır karoları ve sınırdan yürüyüş testli) |
| 8 | Yeniden yüklemede değişiklikler | ✅ |
| 9 | Yapılar kaybolmuyor | ✅ |
| 10 | Sandık içerikleri | ✅ |
| 11 | Toplanan kaynak yanlışlıkla geri gelmiyor | ✅ |
| 12 | Güvenli başlangıç | ✅ 6 seed'de (kaynak çeşitliliği, su, dağ yok, kurt uzak) |
| 13 | Biyom/arazi geçişleri tutarlı | ✅ (tek karoluk gürültü < %6, biyomlar iklimden) |
| 14 | Kamera takibi | Test edilmedi (görsel) |
| 15 | Hareket takılması | ✅ mantıkta en kötü kare ~11–15 ms (masaüstü); telefonda ölçülmedi |
| 16 | Kayıt/yükleme | ✅ (yüklü olmayan chunk'lardaki değişiklikler dahil) |
| 17 | Önceki özellikler | ✅ tüm eski testler geçiyor; eski kayıt dünyası birebir aynı |
| 18 | Uzun keşifte bellek | ✅ 340 chunk keşfi sonrası ≤ 49 chunk bellekte |
| 19 | Android yatay ekran / dokunmatik | Test edilmedi (cihaz yok) |
| 20 | Oyun açılıyor ve oynanabiliyor mu | Test edilmedi (Kivy yok) — **ilk iş bilgisayarda `python main.py` ile doğrulanmalı** |


## v0.0.5 — Gelişmiş hayatta kalma ve sağlık
Kod tamamlandı, 97 mantık testinin tamamı geçiyor. Yeni göstergeler ve sağlık paneli gerçek ekranda henüz denenmedi.

| # | Kontrol | Durum |
|---|---|---|
| 1 | Sağlık sistemi | ✅ |
| 2 | Açlık/susuzluk dengesi | ✅ (5 dk gündüz oynanışı: can > 90, durum yok) |
| 3 | Yiyecek etkileri | ✅ (besin, zehir, çiğ et riski, masa bonusu) |
| 4 | Vücut sıcaklığı çevreye göre | ✅ (gece, ateş, barınak, yağmur, ıslaklık) |
| 5 | Ateş ve barınak sıcaklığı | ✅ |
| 6 | Hastalık koşulları | ✅ (soğuk algınlığı, mide, zehir, enfeksiyon) |
| 7 | Hastalık etkileri | ✅ |
| 8 | Yaralanmalar | ✅ (kesik, ezilme, travma, enfekte yara) |
| 9 | Tedavi eşyaları | ✅ (yanlış tedavi harcanmaz) |
| 10 | Dinlenme | ✅ (sandalye, barınaklı/barınaksız uyku) |
| 11 | Durum bildirimleri | ✅ mantık; HUD/panel ekranda görülmedi |
| 12 | Kayıt/yükleme | ✅ |
| 13 | Önceki sürümler | ✅ |
| 14 | Android performansı | Ölçülmedi (cihaz yok) |


## v0.0.4 — İnşa ve barınak sistemi
Kod tamamlandı, 78 mantık testinin tamamı geçiyor. İnşa arayüzü gerçek dokunmatik ekranda henüz denenmedi.

| # | Kontrol | Durum |
|---|---|---|
| 1 | İnşa modu aç/kapa | ✅ mantık; buton cihazda denenmedi |
| 2 | Yapı seçimi | ✅ |
| 3 | Önizleme doğruluğu | ✅ (uygunluk + sebep); görsel stub ile |
| 4 | Izgara hizalama | ✅ |
| 5 | Çakışma kontrolü | ✅ (yapı, kaynak, oyuncu, canlı, su) |
| 6 | Malzeme düşümü | ✅ |
| 7 | Duvar çarpışması | ✅ (kurt barınağa giremiyor) |
| 8 | Kapı aç/kapa | ✅ |
| 9 | Çatı/zemin görünümü | Çizim kodu stub ile çalıştı; ekranda görülmedi |
| 10 | Kaldırma | ✅ |
| 11 | Doğru iade (tek sefer) | ✅ |
| 12 | Mobilyalar | ✅ yatak, masa, sandalye, raf, fener |
| 13 | Yatak ve kamp ateşi | ✅ uyku, doğma noktası, yakıt/pişir/söndür, ısınma |
| 14 | Sandık içeriği | ✅ (kaldırınca yere dökülür) |
| 15 | Kayıt/yükleme | ✅ (yön, kapı durumu, çatı, yatak) |
| 16 | Önceki sürümler | ✅ |
| 17 | Android dokunmatik | Test edilmedi (cihaz yok) |


## v0.0.3 — Gelişmiş envanter ve üretim
Kod tamamlandı, 59 mantık testinin tamamı geçiyor. Arayüz gerçek cihazda henüz denenmedi.

| # | Kontrol | Durum |
|---|---|---|
| 1 | Eşya ekleme | ✅ |
| 2 | İstifleme | ✅ |
| 3 | İstif sınırı | ✅ (rastgele işlem testi dahil) |
| 4 | Yuvalar arası taşıma | ✅ |
| 5 | Bırakma | ✅ |
| 6 | Hızlı erişim çubuğu | ✅ mantık; dokunmatik test edilmedi |
| 7 | Eşya kullanım işlevleri | ✅ (yiyecek, içecek, kase, araç, yapı) |
| 8 | Malzeme kontrolü | ✅ |
| 9 | Eksik malzemeyle üretim engeli | ✅ |
| 10 | Doğru tüketim | ✅ |
| 11 | Doğru ürün miktarı | ✅ |
| 12 | Sandık aktarımı | ✅ (dayanıklılık korunuyor) |
| 13 | Kayıt sonrası eşya verisi | ✅ (kuyruk dahil) |
| 14 | v0.0.1–v0.0.2 sistemleri | ✅ tüm eski testler geçiyor |
| 15 | Android dokunmatik arayüz | Test edilmedi (cihaz yok) |


## v0.0.2 — Kaynak toplama ve dünya etkileşimleri
Kod tamamlandı, 46 mantık testinin tamamı geçiyor. Arayüz/ses gerçek cihazda henüz denenmedi.

| # | Kontrol | Durum |
|---|---|---|
| 1 | Ağaç kesme | ✅ |
| 2 | Taş kırma (kazma şartı, büyük kaya) | ✅ |
| 3 | Bitki/çalı toplama | ✅ |
| 4 | Araç–kaynak uyumu | ✅ |
| 5 | Araç dayanıklılığı ve kırılma | ✅ |
| 6 | Doğru miktarlar | ✅ |
| 7 | Yerdeki eşyalar görünüyor mu | ✅ mantık + çizim kodu (stub); ekranda görülmedi |
| 8 | Envanter doluyken kayıp yok | ✅ |
| 9 | Kaynak yenilenmesi | ✅ |
| 10 | Dünya durumları kaydediliyor | ✅ |
| 11 | Yükleme sonrası dünya doğru | ✅ |
| 12 | v0.0.1 özellikleri | ✅ (eski testler güncellenip geçiyor, v1 kayıt geçişi testli) |
| 13 | Android performansı | Ölçülmedi (cihaz yok). Mantık: 30 dk simülasyon 1.2 sn |


## v0.0.1 — İlk oynanabilir sürüm
Kod tamamlandı. Oyun mantığı 30 otomatik testle doğrulandı. Kivy arayüzü geliştirme ortamında Kivy bulunmadığından **gerçek ekranda çalıştırılamadı**; yalnızca çizim kodu sahte Kivy modülleriyle hatasız çalıştırıldı.

| # | Kontrol | Durum |
|---|---|---|
| 1 | Oyun açılıyor mu? | Test edilmedi (Kivy yok) |
| 2 | Karakter hareket ediyor mu? | ✅ mantık testi |
| 3 | Kamera takibi | Test edilmedi (görsel) |
| 4 | Çarpışma | ✅ |
| 5 | Kaynak toplama | ✅ |
| 6 | Envanter miktarları | ✅ |
| 7 | Üretim tarifleri | ✅ |
| 8 | Yapı yerleştirme | ✅ |
| 9 | Canlı davranışları | ✅ (kaçma, avlanma, saldırı) |
| 10 | Canlı–oyuncu etkileşimi | ✅ (av, kurt saldırısı) |
| 11 | Açlık/susuzluk | ✅ |
| 12 | Gece-gündüz | ✅ mantık; görsel test edilmedi |
| 13 | Kamp ateşi ve sandık | ✅ |
| 14 | Kayıt/yükleme | ✅ (yedekten kurtarma dahil) |
| 15 | Ölüm ve yeniden doğma | ✅ |
| 16 | Dokunmatik kontroller | Test edilmedi (cihaz yok) |
| 17 | Uzun süre çalışma | ✅ 30 dk oyun süresi simülasyonu, çökme/sızıntı yok (çizim hariç) |

Testleri çalıştırma: `python -m unittest -v` (proje klasöründe).

## 0.0.6 Beta — tamamlandı
Görsel kimlik, 5 mod, dünya yuvaları, harita, günlük, ayarlar. Eksikler CHANGELOG'da. Sıradaki: v0.1.1 biyomlar.

## v0.1.1 — tamamlandı
Biyom veri sistemi + Çayır, Sık Orman, Sonbahar Ormanı. Sıradaki: v0.1.2 (Çöl, Karlı Orman, Karlı Dağlar).

## v0.1.2 — tamamlandı
Çöl, Karlı Orman, Karlı Dağlar.

## v0.1.3 — tamamlandı
Bataklık, Kayalık Dağlar, Tropikal Orman. Sıradaki: v0.1.4 (özel biyomlar).

## v0.1.4 — tamamlandı
Özel biyom altyapısı + Volkanik Bölge, Mantar Ormanı. Sıradaki: v0.2.0 (yeraltı).

## v0.2.0 — tamamlandı
Yeraltı (5 katman), mağaralar, 14 maden, tehlikeler, hazineler, raylar, katmanlı harita. Sıradaki: v0.3.0.

## v0.3.0 — tamamlandı
Üretim istasyonları, alaşımlar, silah/zırh/aksesuar, nadirlik, geliştirme/tamir, simya, mekanik, savaş, düşman yapay zekâsı, 3 boss. 32 test.

## v0.5.0 — tamamlandı (gerçek cihaz testi bekliyor)
PDF'teki 36 maddelik kontrol listesi:

| # | Kontrol | Durum |
|---|---|---|
| 1–6 | Tarla, ekim, büyüme, sulama/gübre, hasat/yeniden ekim, mevsim/biyom koşulları | ✅ birim + dokunuş testi |
| 7–9 | Hayvan ürünleri, ihtiyaçlar, ağıl | ✅ birim + dokunuş testi (yumurta) |
| 10–13 | Olta/yem, ortama göre türler, yakalama, koleksiyon | ✅ birim + dokunuş testi |
| 14–16 | Tarifler, yemek etkileri, bölgesel yemekler | ✅ birim + dokunuş testi (ocak > çorba) |
| 17–20 | Mevsim döngüsü, biyoma göre değişim, hava olayları, etkinlikler | ✅ birim testi; görsel ekran görüntüsünde |
| 21–25 | Günlük, keşif ödülleri, kazı, eserler, müze | ✅ birim + dokunuş testi |
| 26–30 | Kamp, konfor, kara bineği, sal/tekne, karakter kaydı | ✅ birim + dokunuş testi |
| 31–33 | Başarım/istatistik, kayıt, chunk boşaltmada veri kaybı yok | ✅ birim testi |
| 34 | Önceki sistemler | ✅ eski bütün test paketleri (340 test) geçiyor |
| 35 | Android performansı | Emülatörde açılış testi; masaüstünde 60 tarlalı karede mantık < 8 ms. **Telefonda ölçülmedi** |
| 36 | Oyun açılıyor ve oynanabiliyor | Emülatör açılış testi + 3 ekran boyutunda dokunuş testi. **Gerçek telefonda denenmedi** |

## v0.4.1 — tamamlandı
Kopya dokunuş süzgeci (envanter tuşları), çantada ekipman yuvaları, arayüz/yazı boyutu, gizle/göster düzeltmesi.

## v0.4.0 — tamamlandı
- Ekosistem (merkezî veri modeli, 9 yeni tür, günlük davranışlar, besin zinciri, popülasyon, üreme, varyantlar,
  göç kancaları), evcilleştirme (3 sınıf, 6 yöntem), evcil hayvanlar (yönetim penceresi, 9 komut, yardımcı yetenekler,
  binek, ağıl), NPC'ler (13 meslek, rutin, diyalog, ilişki, görevler, ticaret), köyler (12 tarz, savunma, gelişim,
  2 özel topluluk), harita, kayıt, sesler ve görseller.
- 37 yeni birim testi ve dokunuş testine v0.4.0 adımları eklendi. Emülatör açılış testi APK iş akışında.
- Yapılmayanlar (kapsam dışı ya da sonraya): tarım sistemi (tohum kesesi şimdilik ticaret malı), mevsimler (göç kancası
  hazır), evcil hayvanların yol bulma algoritması, misafirin NPC/evcil hayvan etkileşimi (Beta).

## v0.3.2 Beta — tamamlandı (Beta)
Telefon geri bildirimi düzeltmeleri (tuşlar, joystick, envanter, harita, yapı yıkma, hayvan mizacı, enerji).

## v0.3.1 Beta — tamamlandı (Beta)
- Telefonda açılmama hatası bulundu (`tiles.bin` APK'ya girmiyordu) ve düzeltildi. Emülatörde açılış testi eklendi.
- Arayüz yenilemesi tamamlandı: logo, açılış, ana menü, Giriş, yükleme ekranı, tema, HUD, mini harita, koordinatlar, tuş düzenleyici, ayarlar.
- Çok Oyunculu Beta: LAN ve IP ile bağlantı **çalışıyor** (aynı makinedeki iki örnekle test edildi). İnternet bağlantısı aracı sunucu ile **çalışıyor**, ama herkese açık bir sunucu yok. Bluetooth **yapılmadı**.
- Henüz yapılmayanlar: iki gerçek cihazda test, Bluetooth, Host devri, misafirin tek başına katman değiştirmesi, misafirin maden arabası kullanması.
