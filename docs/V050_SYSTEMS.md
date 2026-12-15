# v0.5.0 Sistemleri — Tarım, Balıkçılık, Mevsimler, Keşif ve Yaşam

Bu belge v0.5.0 ile eklenen sistemlerin kurallarını, veri yapılarını ve mevcut sistemlerle bağlantılarını anlatır.
Bütün yeni sistemler `Game` sınıfına mixin olarak bağlanır; aynı işi yapan ikinci bir sistem yoktur.
Eşyalar merkezî `ITEMS`, tarifler `RECIPES` ve istasyonlar `STATIONS` içindedir.

| Modül | Mixin | Konu |
|---|---|---|
| `game/seasons.py` | `SeasonMixin` | Mevsimler, iklim, hava olayları, dünya etkinlikleri |
| `game/farming.py` | `FarmMixin` | Toprak, tarla, ekim, sulama, gübre, hastalık, hasat, çiftlik ürünleri |
| `game/fishing.py` | `FishingMixin` | Olta, yem, su ortamları, balık türleri, yakalama, balık koleksiyonu |
| `game/archaeology.py` | `ExploreMixin` | Kazı alanları, tarihî eserler, müze sergileri, kamp, ev konforu |
| `game/progress.py` | `ProgressMixin` | İstatistikler, başarımlar, keşif ödülleri, kozmetik kilitleri |
| `game/transport.py` | `TransportMixin` | Sal ve ahşap tekne, karakter görünümü |
| `game/items_v050.py` | — | Bütün yeni eşyalar, tarifler, istasyonlar, fiyatlar, NPC ticaret listeleri |
| `ui/panels5.py` | — | Karakter paneli |

## 1. Mevsimler ve hava

- Bir mevsim **5 oyun günü** sürer. Sıra: İlkbahar → Yaz → Sonbahar → Kış (20 günde bir yıl).
  Mevsim kayıtta ayrıca tutulmaz, gün sayısından hesaplanır (`season_of_day`).
- **İklim sınıfları:** her biyomun bir iklimi vardır: ılıman, soğuk, sıcak, tropik. Yeraltı mevsimden etkilenmez.
- **Etkiler:**
  - Ortam sıcaklığına mevsim katkısı (`TEMP_OFFSET`), sağlık sistemindeki vücut sıcaklığına bağlıdır.
  - Arazi rengi (`TINT`): ılıman sonbaharda turuncuya döner. Ilıman kışta hafif kar örtüsü vardır.
  - Ilıman sonbaharda yaprak düşer. Ilıman kışta yağmur kar olarak yağar.
  - Bitki büyümesi ve hangi bitkinin ekilebileceği.
  - Balık türleri.
  - Hayvan davranışı: `season_pref` kancası mevcut sistem üzerinden.
- **Hava olayları** (`WEATHER`): fırtına, kar, sis, sıcak dalga, soğuk dalga, kuraklık, kum fırtınası, kül yağmuru,
  spor bulutu.
  - Gün + biyom + seed'den belirlenimci seçilir. Her biri yalnızca uygun iklim ve mevsimde çıkar.
  - Etkileri: yağmur miktarı (`rain_override`), susama (`thirst_factor`), sıcaklık, görüş (sis kaplaması).
- **Dünya etkinlikleri** (`EVENTS`): çiçeklenme, hasat şenliği, kış şenliği, göç dönemi, balık mevsimi, nadir canlı
  görünümü, meteor yağmuru, kristal çiçeklenmesi.
  - Belirli bir günde başlar ve HUD etiketinde görünür.
  - Etkinlik çarpanları `event_mult(kind)` ile ilgili sistemlerde kullanılır: hasat, nadir balık, nadir canlı.
  - Meteor etkinliğinde akşamüstü oyuncunun yakınına bir **meteor taşı** düşer ve haritada işaretlenir. Kazmayla
    kırılınca meteor parçası verir.
  - Katılım istatistiğe sayılır.
- **HUD:**
  - Saat panelinin ilk satırı: gün, saat, mevsim.
  - İkinci satırı: biyom, gece, hava olayı.
  - Etkinlik, durum etiketleri arasında görünür.
- **Yağmur sesi:**
  - Döngülü olarak çalar ve şiddeti yağmura göre ayarlanır.
  - Çatı altında boğuk duyulur.
  - Pencere açıkken, menüde ve uygulama arka plandayken susar.

## 2. Tarım

- **Tarla:**
  - **Çapa** ile çimen/toprak karosu sürülür. Tarla bir zemin nesnesidir (`farmland`, katman: zemin), chunk ile kaydedilir.
  - Toprağın verimi alt karodan gelir (`SOIL`): çimen, toprak, kum, kar, kül, miselyum.
- **Bitkiler:** 18 tür (`CROPS`). Her birinin şunları vardır:
  - mevsimleri ve iklimleri
  - büyüme süresi (gün)
  - ürünü
  - tekrar ürün verip vermediği
  - Özel bitkiler: **Işıl Mantar** (miselyum toprağı) ve **Kor Biberi** (kül toprağı).
  - Uygunluk `crop_fit` ile hesaplanır. Uygun olmayan bitki ekilemez ve nedeni mesajla bildirilir.
- **Büyüme:**
  - 4 evre: filiz, genç, gelişmiş, olgun. Yalnızca uygun mevsimde büyür.
  - Sulanmış bitki tam hızda büyür; kuru bitki çok yavaş büyür.
  - Yağmur bitkileri sular.
  - Gübre hızlandırır ve hasadı artırır.
  - Uzun süre susuz kalan bitki hastalanabilir; budama makası iyileştirir.
  - Güncelleme 2 saniyede birdir; chunk yüklü olmasa da zaman damgasıyla doğru ilerler.
- **Sulama:**
  - Sulama kabının 12 dolumu vardır (dayanıklılık = su). Suyun yanında Kullan ile dolar.
  - Tarlaya bakarken bir Kullan ile yan yana 3 tarla sulanır.
  - Su kâsesi de kullanılabilir.
- **Hasat:**
  - Olgun ürüne bakınca eylem tuşu **Hasat** olur.
  - **Orak** fazladan ürün verir.
  - Tekrar ürün veren bitkiler (çilek, domates vb.) evreye geri döner. Diğerleri tarlayı boşaltır ve tohum geri verir.
- **Çiftlik hayvanları:**
  - Tavuk, İnek ve Koyun çayır ve ormanlarda doğal olarak bulunur; Dağ Keçisi ve Yaban Domuzu da var.
  - Besleyerek ya da yavruyken yetiştirerek evcilleştirilir (v0.4.0 evcilleştirme sistemi).
  - Evcil ve tok hayvandan bekleme süresiyle ürün alınır:
    - Tavuk: yumurta, tüy.
    - İnek: süt (boş kâse gerekir), gübre.
    - Koyun: yün.
  - Hayvan önündeyken eylem tuşu **Ürün Topla** olur. Evcil Hayvanlar penceresinde de bir düğme vardır.
  - Aç hayvandan ürün alınmaz.
  - Ağıl, yemlik ve suluk v0.4.0'daki gibi çalışır.

## 3. Balıkçılık

- **Olta** (ya da daha sağlam **Usta Oltası**) suya bakarken Kullan ile atılır.
- Çantada yem varsa otomatik kullanılır:
  - **Solucan Yemi:** balık daha çabuk vurur.
  - **Balık Yemi:** nadir balık olasılığını artırır.
- **Akış:**
  1. Bekleme, sonra **vurma** anı (1,4 sn).
  2. Vurma anında eylem tuşu **Çek!** olur.
  3. Zamanında Kullan ya da eylem tuşu ile yakalama denenir. Erken çekilirse balık kaçar.
  4. Yakalama şansı nadirliğe ve oltaya bağlıdır.
- **Su ortamları** (`water_env`): tatlı su, bataklık, soğuk su, tropik su, deniz (derin su), mağara.
  - **17 tür** vardır. Her türün ortamı, nadirliği, boy aralığı, mevsimi, gece/gündüz ve özel biyom koşulu vardır
    (Hayalet Koi, Kristal Balık, Buz Balığı...).
- Donmuş suda balık tutulmaz.
- Aşırı avlanan bölgede balık azalır (ekosistemin `hunted` bölge verisi).
- **Koleksiyon:** günlükte her tür için yakalama sayısı ve en büyük boy tutulur.

## 4. Yemek

- **İstasyonlar:**
  - Kamp Ateşi: közleme, ızgara.
  - Basit Ocak: çorba, güveç.
  - Mutfak Ocağı: sote, omlet, reçel.
  - Fırın: ekmek, turta, börek.
  - Kor Izgarası: volkanik tarifler.
- İstasyona dokununca o istasyonun tarifleri açılır.
- **Grup malzemeleri:** "Herhangi bir balık" ve "herhangi bir meyve" (`ITEMS[...]["group"]`). Envanter sayımı ve
  harcaması grubu tanır.
- **20 yemek.** Daha doyurucudurlar; bazılarının süreli etkisi vardır. Etkiler iksirlerle aynı `buffs` sistemini kullanır:
  - soğuğa dayanıklılık
  - sıcağa dayanıklılık
  - zehre direnç
  - enerji yenilenmesi
  - güç
  - karanlıkta görüş
- **Bölgesel yemekler** (7): Orman Meyveli Turta, Kaktüslü Dürüm, Dağ Kulübesi Çorbası, Bataklık Balık Güveci,
  Tropikal Meyve Salatası, Kor Şiş, Işıl Mantar Kızartması. Tadılınca günlüğe yazılır ve bir başarıma sayılır.
- Aşçı, çiftçi ve balıkçı NPC'ler yeni ürünleri alıp satar.

## 5. Keşif günlüğü, arkeoloji ve müze

- **Günlük sekmeleri** (iki sıra): Olaylar, Görevler, Bölgeler, Canlılar, Koleksiyon, **Bitkiler**, **Balıklar**,
  **Eserler**, **Başarımlar**, **İstatistik**. Kayıtlar otomatik eklenir.
- **Keşif ödülleri:** her kitapta (balık, bitki, eser, canlı, mineral) belirli sayıya ulaşınca eşya ödülü verilir.
- **Kazı alanları:**
  - Biyoma göre 7 tür: Eski Yerleşim, Antik Mezar, Terk Edilmiş Maden, Harabe, Kül Altı Kalıntı, Işık Tapınağı,
    Buzul Kalıntısı.
  - Yalnızca yeni (rev 8) bölgelerde, 40×40 karoluk hücrede en fazla bir tane çıkar; önceden keşfedilmiş
    bölgeler değişmez.
  - **Kürek** ya da **Arkeolog Fırçası** ile 3 katman kazılır. Fırça nadir eser olasılığını artırır.
  - Son katman bir eser garanti eder.
- **20 tarihî eser.** Her birinin adı, nadirliği, kategorisi ve kısa hikâyesi vardır.
- **Müze sergileri:** Cam Vitrin, Sergi Rafı, Akvaryum (yalnızca balık) ve Kaide. Eşya seçiliyken sergiye bakıp
  Kullan ile konur; eylem tuşu (**Al**) ile geri alınır. Sergilenen farklı eşya sayısı istatistiğe ve başarıma sayılır.

## 6. Kamp ve ev konforu

- **Kamp Seti:** Kullan ile çadır, kamp ateşi ve bayrak tek seferde kurulur.
  - Haritada kamp işareti çıkar.
  - Çadırda uyunur, çadır doğma noktası olur.
  - Bayrağa dokununca kamp toplanır ve set geri gelir.
- **Ev konforu (0–10):** kapalı ve çatılı bir barınakta şunlara bakılarak hesaplanır:
  - yatak
  - ışık
  - mutfak
  - depo
  - oturma yeri
  - dekor (halı, saksı çiçek, tablo)
  - müze sergisi
  - büyüklük
- **Hafif avantajlar:**
  - Barınakta ek ısınma.
  - Uykuda daha fazla iyileşme.
  - Mutfak istasyonlarının yanında ısınma.

## 7. Ulaşım

- **Kara binekleri:** v0.4.0 binek sistemi (at, deve vb.) aynen korunur.
- **Sal ve Ahşap Tekne:**
  - Suya bakarken Kullan ile suya indirilir; önizleme yalnızca suda yeşil görünür.
  - Eylem tuşu (**Bin**) ile binilir. Joystick ile su üzerinde gidilir; kara karoları geçilmez.
  - Kıyıya bakıp eylem tuşu (**Karaya İn**) ile inilir; araç olduğu yerde kalır.
  - Sal yalnızca sığ suda gider ve yavaştır. Tekne derin suda da gider ve daha hızlıdır.
  - Kullanıldıkça yıpranır. Odun seçiliyken dokunulunca onarılır. Parçalanırsa oyuncu kıyıya yüzer.
- Gelişmiş gemi, motor, yakıt ve uçan araç yoktur (PDF'te kapsam dışı).

## 8. Karakter özelleştirmesi

- **Duraklat > Karakter**. Seçenekler:
  - saç biçimi (5) ve rengi (7)
  - ten (5) ve göz (4)
  - üst giysi (4) ve rengi (8)
  - alt rengi (8)
  - şapka (8) ve rengi
  - aksesuar (4)
  - zırhı göster/gizle
- **Çizim:**
  - Görseller gri tonlu katmanlardır (`pc_*`); seçilen renkle çarpılarak çizilir. Az doku, çok kombinasyon.
  - Önizleme dört yönü gösterir.
- **Kilitli görünümler:**
  - Başarımlarla açılır: Kâşif/Aşçı/Balıkçı/Denizci şapkası, atkı, monokl, pelerin, soylu giysi.
  - Üretilen kıyafetlerle açılır: hasır şapka, kâşif ceketi, yün atkı.
  - Kilitliler seçimde atlanır.
- Görünüm kayda yazılır.
- Çok oyunculuda diğer oyuncular şimdilik eski görünümle çizilir (görünüm ağa henüz gönderilmiyor; BUGS.md).

## 9. Başarımlar ve istatistikler

- **36 başarım**, kategorilere ayrılmış: Keşif, Tarım, Balıkçılık, Avcılık, Koleksiyon, Arkeoloji, Üretim, İnşa,
  Canlılar, Köy, Savaş, Hayatta kalma.
- **Ödüller:** eşya, tarif malzemesi, kozmetik ya da harita bilgisi (çevre haritaya işlenir).
- **26 istatistik:**
  - mesafe, oyun süresi
  - toplanan kaynak, üretilen eşya
  - ekim ve hasat, çiftlik ürünü
  - balık, eser, kazı
  - av, boss
  - görev, köy gelişimi
  - evcilleştirme
  - yemek
  - kamp, etkinlik
  - tekne mesafesi
  - yapı, mevsim, sergi, tarla, sulama
- Misafir oyuncunun eylemleri Host istatistiğine sayılmaz.

## 10. Kayıt

- `SAVE_VERSION = 8`. Eski kayıtlara `v050` alanı varsayılanla eklenir (geçiş: `game/save.py`).
- Kaydedilen veriler:
  - Mevsim/etkinlik günlüğü (`seasons`).
  - İstatistik, başarım, kozmetik ve keşif ödülleri (`progress`).
  - Karakter görünümü (`transport.look`).
  - En iyi konfor ve meteor günü.
  - Tarla, kazı alanı, sergi, kamp ve sal/tekne dünya nesneleridir; chunk değişikliği olarak kaydedilir.
- `BIOME_REV = 8`: kazı alanları yalnızca yeni bölgelerde. Eski bölgeler aynen kalır.

## 11. Test

- `tests/test_v050.py`: PDF'teki 36 maddelik listeye karşılık 35 mantık testi. Madde 34 tüm eski test paketleridir.
- `tools/uitest.py` v0.5.0 bölümü gerçek dokunuşla şunları dener:
  - Tarım: çapa, ekim, sulama, gübre, hasat.
  - Ürün toplama.
  - Olta: atma, vurma, çekme.
  - Sal: indirme, binme, sürme, inme.
  - Kazı.
  - Vitrin: koyma, alma.
  - Ocak ve tarif, yemek.
  - Kamp: kurma, toplama.
  - Beş yeni günlük sekmesi.
  - Karakter paneli.
  - Mevsim etiketi.
