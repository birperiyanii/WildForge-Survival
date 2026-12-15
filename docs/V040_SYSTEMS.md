# v0.4.0 Sistemleri: Ekosistem, Evcilleştirme, NPC'ler ve Köyler

Bu belge v0.4.0'da eklenen dört sistemin kurallarını, veri modelini ve kayıt yapısını anlatır.
Kod: `game/ecosystem.py`, `game/pets.py`, `game/npcs.py`, `game/villages.py`, `game/village_life.py`,
`game/items_v040.py`, arayüz `ui/panels4.py`, görseller `tools/make_v040.py`.

## 1. Merkezî canlı veri modeli

Her canlı iki kayıtla tanımlanır:
- `entities.SPECS`: ad, AI tipi, can, hız, algılama/kaçma mesafesi, saldırı, savunma (zırh/zayıflık), ganimet.
- `ecosystem.ECO`: davranış kategorisi (pasif/nötr/agresif), beslenme, aktif olduğu zaman, sürü, saklanma,
  yavru koruma, üreme besini, büyüme süresi, evcilleştirme sınıfı ve yöntemleri, komutlar, yardımcı yetenekler,
  taşıma kapasitesi, binek değerleri, nadir varyantlar (olasılıkları burada).

Eksik ECO alanları AI tipinden türetilir (`eco(kind)`); yeni bir tür için AI yeniden yazılmaz.
Her birey: benzersiz `uid`, `variant`, `age` (yavru/yetişkin) ve `grow`, açlık/susuzluk/enerji, `home` (bölge merkezi),
evcilleştirme ilerlemesi (`tame`), güven (`trust`) ve evcil verisi (`pet`).

### Türler

| Tür | Kategori | Beslenme | Aktif | Sürü | Evcilleştirme | Yöntem | Nadir varyantlar | Biyomlar |
|---|---|---|---|---|---|---|---|---|
| Tavşan | Pasif | Otçul | gündüz | — | Evcilleştirilebilir | besleme, yavruyken yetiştirme | Benekli Tavşan (%8.0), Ak Tavşan (%3.0) | Yeşil Orman, Çayır, Sık Orman, Sonbahar Ormanı, Kayalık Dağlar, Mantar Ormanı |
| Geyik | Pasif | Otçul | gündüz | evet | Güven kazanılabilir | besleme, güven kazanma | Ak Geyik (%2.5), Kızıl Geyik (%6.0) | Yeşil Orman, Çayır, Sık Orman, Sonbahar Ormanı, Karlı Orman, Mantar Ormanı |
| Tilki | Pasif | Hepçil | gece | — | Evcilleştirilebilir | besleme, yavruyken yetiştirme | Gümüş Tilki (%3.0) | Yeşil Orman, Çayır, Sık Orman, Sonbahar Ormanı, Kayalık Dağlar |
| Kurt | Agresif | Etçil | her zaman | evet | Evcilleştirilebilir | yavruyken yetiştirme | Kara Kurt (%4.0), Ak Kurt (%2.0) | Yeşil Orman, Çayır, Sık Orman, Sonbahar Ormanı, Karlı Orman, Karlı Dağlar, Kayalık Dağlar |
| Yaban Domuzu | Nötr | Hepçil | gündüz | evet | Evcilleştirilebilir | besleme, yavruyken yetiştirme | Ak Domuz (%3.0) | Sık Orman, Sonbahar Ormanı |
| Sincap | Pasif | Otçul | gündüz | — | Evcilleştirilemez | — | Kara Sincap (%5.0) | Sonbahar Ormanı |
| Kelebek | Pasif | Böcekçil | gündüz | — | Evcilleştirilemez | — | Işıltılı Kelebek (%4.0) | Çayır, Tropikal Orman |
| Arı | Pasif | Böcekçil | gündüz | — | Evcilleştirilemez | — | — | Çayır |
| Çöl Tilkisi | Pasif | Hepçil | gece | — | Evcilleştirilemez | — | — | Çöl |
| Yılan | Agresif | Etçil | her zaman | — | Evcilleştirilemez | — | — | Çöl, Bataklık, Tropikal Orman |
| Akrep | Agresif | Etçil | gece | — | Evcilleştirilemez | — | — | Çöl |
| Kertenkele | Pasif | Böcekçil | gündüz | — | Evcilleştirilemez | — | — | Çöl |
| Çöl Tavşanı | Pasif | Otçul | gündüz | — | Evcilleştirilemez | — | — | Çöl |
| Kar Tavşanı | Pasif | Otçul | gündüz | — | Evcilleştirilemez | — | Boz Kar Tavşanı (%5.0) | Karlı Orman, Karlı Dağlar |
| Kar Tilkisi | Pasif | Hepçil | her zaman | — | Evcilleştirilemez | — | — | Karlı Orman, Karlı Dağlar |
| Dağ Keçisi | Nötr | Otçul | gündüz | evet | Evcilleştirilebilir | besleme, yavruyken yetiştirme | — | Karlı Dağlar, Kayalık Dağlar |
| Kartal | Pasif | Etçil | gündüz | — | Evcilleştirilebilir | ritüel | — | Karlı Dağlar, Kayalık Dağlar, Volkanik Bölge |
| Ayı | Nötr | Hepçil | gündüz | — | Güven kazanılabilir | besleme, güven kazanma | Tarçın Ayı (%4.0) | Karlı Dağlar, Kayalık Dağlar |
| Kurbağa | Pasif | Böcekçil | gündüz | — | Evcilleştirilemez | — | — | Bataklık, Tropikal Orman, Mantar Ormanı |
| Timsah | Agresif | Etçil | her zaman | — | Evcilleştirilemez | — | — | Bataklık, Tropikal Orman |
| Sivrisinek | Pasif | Böcekçil | gündüz | — | Evcilleştirilemez | — | — | Bataklık |
| Balıkçıl | Pasif | Etçil | gündüz | — | Evcilleştirilemez | — | — | Bataklık |
| Bataklık Balığı | Pasif | Böcekçil | gündüz | — | Evcilleştirilemez | — | — | Bataklık |
| Maymun | Pasif | Otçul | gündüz | evet | Güven kazanılabilir | besleme, güven kazanma | — | Tropikal Orman |
| Papağan | Pasif | Otçul | gündüz | — | Evcilleştirilebilir | besleme | Altın Papağan (%3.0) | Tropikal Orman |
| Tukan | Pasif | Otçul | gündüz | — | Evcilleştirilemez | — | — | Tropikal Orman |
| Jaguar | Agresif | Etçil | gece | — | Evcilleştirilemez | — | Kara Panter (%5.0) | Tropikal Orman |
| Kor Kertenkelesi | Nötr | Böcekçil | her zaman | — | Evcilleştirilemez | — | — | Volkanik Bölge |
| Işıl Böcek | Pasif | Böcekçil | gündüz | — | Evcilleştirilemez | — | — | Mantar Ormanı, Kristal Mağaraları |
| Mağara Yarasası | Pasif | Böcekçil | gece | — | Evcilleştirilemez | — | — | Yüzey Altı, Sığ Madenler, Derin Mağaralar, Antik Yeraltı, Özel Derinlik Bölgesi, Kristal Mağaraları, Donmuş Mağaralar |
| Mağara Böceği | Pasif | Otçul | her zaman | — | Evcilleştirilemez | — | — | Yüzey Altı, Sığ Madenler |
| Mağara Faresi | Pasif | Hepçil | her zaman | — | Evcilleştirilemez | — | — | Yüzey Altı, Sığ Madenler, Antik Yeraltı |
| Kör Semender | Pasif | Böcekçil | her zaman | — | Evcilleştirilemez | — | — | Sığ Madenler, Derin Mağaralar |
| Mağara Örümceği | Agresif | Etçil | her zaman | — | Evcilleştirilemez | — | — | Yüzey Altı, Sığ Madenler, Derin Mağaralar, Antik Yeraltı, Özel Derinlik Bölgesi |
| Derinlik Gezgini | Agresif | Etçil | her zaman | — | Evcilleştirilemez | — | — | Derin Mağaralar, Antik Yeraltı, Özel Derinlik Bölgesi, Donmuş Mağaralar |
| Kristal Sürüngen | Nötr | Böcekçil | her zaman | — | Evcilleştirilemez | — | Prizma Sürüngen (%3.0) | Kristal Mağaraları |
| Buz Böceği | Nötr | Böcekçil | her zaman | — | Evcilleştirilemez | — | — | Donmuş Mağaralar |
| Baykuş | Pasif | Etçil | gece | — | Evcilleştirilemez | — | — | Sık Orman, Sonbahar Ormanı, Karlı Orman |
| Yaban Atı | Pasif | Otçul | gündüz | evet | Evcilleştirilebilir | güven kazanma, özel eşya, yavruyken yetiştirme | Doru At (%35.0), Kır At (%20.0), Rüzgâr Atı (%2.0) | Yeşil Orman, Çayır |
| Deve | Pasif | Otçul | gündüz | evet | Evcilleştirilebilir | güven kazanma, özel eşya | Ak Deve (%3.0) | Çöl |
| Kirpi | Pasif | Böcekçil | gece | — | Evcilleştirilebilir | besleme | — | Yeşil Orman, Sık Orman, Sonbahar Ormanı |
| Spor Kurbağası | Pasif | Mantarcıl | gündüz | — | Evcilleştirilemez | — | Parlak Spor Kurbağası (%6.0) | Mantar Ormanı |
| Lav Yengeci | Nötr | Leşçil | her zaman | — | Evcilleştirilemez | — | — | Volkanik Bölge |
| Karga | Pasif | Leşçil | gündüz | evet | Evcilleştirilebilir | besleme | Ak Karga (%2.0) | Yeşil Orman, Çayır, Sonbahar Ormanı, Karlı Orman |
| Akbaba | Pasif | Leşçil | gündüz | — | Evcilleştirilemez | — | — | Çöl, Kayalık Dağlar |
| Ötücü Kuş | Pasif | Böcekçil | gündüz | — | Evcilleştirilemez | — | Mavi Ötücü (%15.0), Kızıl Ötücü (%12.0) | Yeşil Orman, Çayır, Sık Orman |
| Kurmalı Böcek | Nötr | Beslenmez (mekanik) | her zaman | — | Evcilleştirilebilir | onarım | — | Antik Yeraltı |

| Evcil tür | Komutlar | Yardımcı yetenekler | Çanta |
|---|---|---|---|
| Tavşan | Takip et, Bekle, Gel, Eve dön | arkadaşlık | — |
| Tilki | Takip et, Bekle, Gel, Uzak dur, Saldır, Eve dön, Noktaya git | İz sürme, Avcılık desteği | — |
| Kurt | Takip et, Bekle, Gel, Uzak dur, Koru, Saldır, Savun, Eve dön, Noktaya git | Savunma, Avcılık desteği, İz sürme | — |
| Yaban Domuzu | Takip et, Bekle, Gel, Eve dön | Toprağı eşeleme (mantar/palamut) | — |
| Dağ Keçisi | Takip et, Bekle, Gel, Eve dön, Noktaya git | Eşya taşıma | 6 |
| Kartal | Takip et, Bekle, Eve dön | Gözcülük, Uçarak eve taşıma | — |
| Papağan | Takip et, Bekle, Gel, Eve dön | Kaynak bulma | — |
| Yaban Atı | Takip et, Bekle, Gel, Eve dön, Noktaya git | Binek, Eşya taşıma, Suda taşıma | 9 |
| Deve | Takip et, Bekle, Gel, Eve dön, Noktaya git | Binek, Eşya taşıma | 12 |
| Kirpi | Takip et, Bekle, Gel, Eve dön | arkadaşlık | — |
| Karga | Takip et, Bekle, Gel, Eve dön | Kaynak bulma | — |
| Kurmalı Böcek | Takip et, Bekle, Gel, Koru, Savun, Eve dön, Noktaya git | Eşya taşıma, Cevher bulma, Savunma | 4 |


## 2. Davranışlar

- **Kategori verisi davranışı belirler, birey koşulları değiştirir:** aç yırtıcı daha uzaktan saldırır, tok yırtıcı
  hem avlanmaz hem daha geç saldırır, uyuyan canlı geç fark eder, yavrular saldırmaz, beslenmiş canlı sakinleşir.
- **Günlük davranışlar:** otlama/yiyecek arama, su kaynağına gidip içme, dinlenme (enerji), uyku (gündüz canlıları gece,
  gece canlıları gündüz), sürüyle hareket ve sürünün birlikte kaçması, çalı/ot arasına saklanma, bölge sınırına dönme,
  yavru koruma (saldırarak ya da araya girip kaçırarak), lav ve tehlikeden uzak durma.
- **Besin zinciri:** otçullar bitki ve otlak karolarından, etçiller küçük avlardan beslenir; avlanan canlı geride
  **leş** bırakır. Leşçiller (karga, akbaba, lav yengeci) leşe gider. Oyuncu da leşten et alabilir.
- **Popülasyon:** dünya 48×48 karoluk bölgelere ayrılır. Oyuncunun avladığı her canlı bölgenin av baskısını artırır;
  baskı arttıkça o bölgede av hayvanı doğma olasılığı düşer (en az %15). Her oyun günü baskı azalır; komşu bölgeler
  sağlıklıysa daha hızlı toparlanır (göçle yenilenme).
- **Üreme ve yavrular:** tok, yetişkin iki birey yakınsa ve bölge aşırı avlanmamışsa yavru doğabilir. Yavru küçük
  görünür, %40 canla doğar, annesini izler ve ECO'daki sürede büyür. Genetik/kalıtım yoktur.
- **Göç kancaları:** besin bulamayan ve av baskısı yüksek bölgedeki canlılar daha sağlıklı komşu bölgeye yönelir.
  `season_pref()` mevsim sistemi gelince kullanılacak şekilde hazırdır (şimdilik etkisiz). Biyoma özgü canlılar
  başka biyomda kendiliğinden doğmaz.
- **Performans:** ihtiyaçlar 0,5 sn'de bir; oyuncudan 640 px uzaktaki canlılar seyrek (birikmiş zamanla) güncellenir;
  sürü merkezi 1,5 sn'de bir hesaplanır; görünmeyen leşler 2 dakikada kaybolur.

## 3. Evcilleştirme ve evcil hayvanlar

- **Sınıflar:** tam evcil / güven kazanılır / evcilleştirilemez (tablo yukarıda).
- **Yöntemler:** besleme (sevdiği yiyecek elindeyken önüne gelip **Kullan**), yavruyken yetiştirme (kurt yalnızca
  yavruyken), güven + özel eşya (at ve deve: önce güven, sonra **Eyer**), ritüel (kartal: şafakta/gece
  **Bağ Tılsımı**; görev ödülü), onarım (kurmalı böcek: 2 Dişli + 1 Yay). Zorla evcilleştirme yoktur; saldırgan
  durumdaki canlı beslenemez.
- **Güven sınıfı:** geyik, ayı, maymun güvendiğinde kaçmaz/saldırmaz, sevilebilir; maymun günde bir meyve getirebilir.
  Ona vurulursa güven kaybolur.
- **Evcil hayvan verisi:** ad, tür, sağlık, sadakat, tokluk, su, enerji, durum, komut, ev noktası, çanta, gelişim.
- **Bakım:** besleme ve sevme sadakati artırır; uzun süre aç/susuz kalmak sadakati yavaşça düşürür. Sadakat 25'in
  altındaysa komutları bazen dinlemez ve savaşmaz. Ceza bundan ibarettir; hayvan aç kalınca ölmez.
- **Ölüm kuralı:** evcil hayvan ölmez; canı biterse 90 sn **bayılır**, sonra az canla toparlanır (sargıyla hemen).
  Kalıcı ölüm kararı ileriye bırakıldı (`config.PET_PERMADEATH = False`, uygulanmıyor).
- **Komutlar:** takip et, bekle, gel, uzak dur, koru, saldır, savun, eve dön, noktaya git (son harita işaretine).
  Her tür yalnızca kendine uygun komutları alır.
- **Yardımcılar:** eşya taşıma (çanta), düşmana karşı savunma, avcılık desteği (av yere düşer), iz sürme, kaynak/cevher
  bulma (haritaya işaret koyar), gözcülük (kartal haritada çevreyi açar), uçarak eve taşıma (kartal, günde bir),
  binek (at hızlı ve sığ sudan geçer; deve dayanıklı), suda taşıma (at).
- **Binek:** Bin/İn, hız çarpanı, bineğin enerjisi (koşarken hızlı azalır, dururken dolar), oyuncu ve binek konumu
  birlikte. Eylem tuşuna boşta basmak iner.
- **Ağıl altyapısı:** Ahşap Çit (birleşen), Yemlik (yiyecek koy), Suluk (su dolu kase), Hayvan Yatağı (ev noktası,
  hızlı dinlenme). Yakındaki evcil hayvanlar bunları kendiliğinden kullanır. Evcil hayvanlar aynı türden bir eşle
  (üreme besiniyle) yavrulayabilir (en fazla 10 evcil hayvan).
- **Katmanlar:** takip eden evcil hayvanlar oyuncuyla yeraltına iner; bekleyenler bulundukları katmanda kalır.

## 4. NPC'ler

- **Veri:** benzersiz kimlik, ad, cinsiyet, yaş grubu, meslek, kişilik, kısa hikâye, ev, aile (aynı evdeki eş),
  arkadaşlar, ilişki (dostluk ve güven), geçmiş (görev/ticaret/hediye sayıları), stok, kese, görev, can.
- **Meslekler:** Çiftçi, Avcı, Balıkçı, Demirci, Marangoz, Madenci, Tüccar, Şifacı, Aşçı, Zanaatkâr, Bekçi; özel
  topluluklar için Kül Rehberi (Kül Gezginleri) ve Işık Bilgesi (Işık Halkı). Meslek ticareti, günlük işi ve görevleri
  belirler.
- **Rutin:** 06–07 meydanda sabah sohbeti, 07–12 iş, 12–13 yemek, 13–18 iş, 18–21 arkadaş/eşle sohbet, 21–22 eve dönüş,
  22–06 uyku. Bekçiler gece gündüz kuleler arasında devriye gezer. Saldırı anında köylüler eve kaçar.
- **Diyalog:** önceden yazılmış, bağlama duyarlı satırlar: tanışma, saat, ilişki düzeyi (yabancı/tanıdık/dost/yakın
  dost), köy olayları (saldırı, savunmaya yardım, seviye atlama), teşekkür, bölgedeki av baskısı, evcil hayvanın,
  köyün ihtiyacı, gece uyarısı. Seçenekler: Nasılsın (günde bir dostluk), Kendinden bahset, Neler oluyor, İş var mı,
  Hediye ver, Ticaret, Köy.
- **Görevler:** her NPC günde bir görev önerir; en fazla 3 etkin görev. Türler: kaynak getirme, üretip getirme,
  köye yapı kurma, tarla sulama, keşif (haritada işaretli nokta), yeraltı derinliği, avlanma, tehdit yenme, boss,
  canlı besleme, evcilleştirme/güven, nadir eşya. Her görevde başlangıç (NPC ile konuşma), hedef, ilerleme,
  tamamlanma (NPC'ye teslim) ve ödül (Sikke, eşya, dostluk, köy puanı) vardır.
- **Ticaret ve ekonomi:** para birimi **Sikke** (`coin`). Fiyatlar `npcs.PRICE` tablosunda. NPC alırken temel değerin
  %45'ini öder; aynı eşyayı sattıkça fiyat düşer. Her NPC'nin günlük kesesi ve stoğu sınırlıdır ve her gün yenilenir
  (birikmez). Alış fiyatı her zaman satış fiyatından yüksektir; sonsuz para açığı yoktur. Köy seviyesi ve dostluk
  %20'ye kadar indirim sağlar. Takas teklifleri günlük hakla sınırlıdır.

## 5. Köyler

- **Üretim:** dünya 96×96 karoluk hücrelere bölünür; her hücrede seed'e bağlı %42 olasılıkla köy olur. Köy merkezi
  karada olmalı ve çevresinin %80'i yürünebilir olmalı. Başlangıca ~40 karo uzaklıkta bir köy garanti edilir. Plan
  (meydan, ev halkası, atölyeler, depo, tarla, kuleler, çit, sancak, fenerler, yollar) yalnızca seed'den hesaplanır.
- **Biyoma özgü tarzlar:** Ahşap Köy (Yeşil Orman), Tarım Köyü (Çayır), Ağaç Evleri (Sık Orman), Sonbahar Köyü ve mantar
  pazarı (Sonbahar), Vaha Kasabası (Çöl), Karlı Kulübeler (Karlı Orman), Dağ Köyü (Karlı Dağlar), Kazıklı Köy
  (Bataklık), Taş Köy (Kayalık Dağlar), Ağaç Tepesi Yerleşimi (Tropikal), Kül Gezginleri Kampı (Volkanik), Işık Halkı
  Yerleşimi (Mantar Ormanı).
- **Savunma:** köyün 15 karo yakınına gelen saldırgan canlı köyü alarma geçirir; köylüler eve kaçar, bekçiler saldırır,
  kuleler (bekçi varken) ok atar. İçeri giren her saldırgan köy hasarını artırır. NPC'ler ölmez; yaralanır ve iyileşir.
- **Gelişim:** köy puanı (görevler, ihtiyaç bağışları, proje katkıları, köy içine yapı kurma — günde 8'e kadar, onarım,
  savunmaya yardım, tarla sulama). Seviye 2/3/4 için 60/160/320 puan **ve** o seviyenin yapı malzemesi projesi
  gerekir. Seviye atlayınca yeni yapılar görünür, evler iyileşir, yeni bir NPC yerleşir, stok ve indirimler artar.
- **Özel topluluklar:** Kül Gezginleri ve Işık Halkı (genişletilebilir yapı: `villages.STYLES` + `COMMUNITIES`).

## 6. Kayıt yapısı (SAVE_VERSION 7)

```
"villages": {"states": {vid: {level, points, donated, project, needs, damage, events, watered, npcs:[NPC verisi]}},
             "quests": {"active": [...], "done": n}}
"pets": [canlı verisi + "pet": {name, loyalty, cmd, spot, home, pack, ko, ...}, "layer"]
"eco": {"hunted": [[bx, by, baskı], ...], "rare": [görülen nadir türler]}
"animals": [..., {"v": varyant, "age", "grow", "tame", "trust", "keep", "n": [açlık, su, enerji]}]
```
Köy yapıları (`v:` kimlikli nesneler) kayda yazılmaz; seed ve köy seviyesinden yeniden üretilir. Bu nedenle chunk
yüklenip boşaltıldığında köy yapıları ve NPC'ler kaybolmaz ya da çoğalmaz. Eski kayıtlarda (rev ≤ 6) keşfedilmiş
chunk'lara köy eklenmez.

## 7. Çok oyunculu (Beta) ile ilişkisi

Bu sürümde köy, NPC ve evcil hayvan mantığı dünya sahibinde (Host) çalışır. Misafir NPC'leri, varyantları, yavruları
ve evcil hayvan adlarını görür; NPC ile konuşma, ticaret ve evcilleştirme Beta'da yalnızca Host tarafından yapılır.
