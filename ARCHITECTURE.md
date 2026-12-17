# Mimari — v0.4.0

> **v1.1.0: Game sınıfına CombatExtMixin (game/combat_ext.py: hasar türleri, dirençler, durum etkileri, yeni silah/zırh/kalkan verisi), MagicMixin (game/magic.py: mana, büyüler), CombatAdvMixin (game/combat_adv.py: aktif savunma, rünler, uzmanlık, düşman/boss davranışları) eklendi. Oyuncu başı alanlar actors.PER_PLAYER'da; kayıtta combat dump "ext", "magic", "adv". Arayüz: ui/spellui.py (büyü çubuğu, Büyü Kitabı), ui/combatui.py (Savaş penceresi).**

```
main.py              Kivy App, ekranlar (menü/oyun), ana döngü, giriş, kayıt çağrıları
game/                Kivy'den bağımsız oyun mantığı (testlenebilir)
  config.py          Tüm denge sabitleri
  items.py           Merkezi eşya verisi (kimlik ≠ görünen ad)
  recipes.py         Merkezi tarifler (station alanı v0.0.3 istasyonları için hazır)
  inventory.py       Yuva tabanlı envanter (oyuncu + sandık ortak)
  world.py           Deterministik karo/nesne üretimi, çarpışma, yapılar, kayıt farkları
  entities.py        Oyuncu, canlılar ve yapay zekâ
  game_state.py      Kurallar: hareket, etkileşim, hayatta kalma, üretim, yerleştirme, ölüm
  biomes.py          v0.1.0 biyom kaydı (12 ana + 12 özel), iklimden sınıflandırma, dünya ayarları
  health.py          v0.0.5 sağlık: enerji, beslenme, sıcaklık, ıslaklık, yağmur, hastalık/yara, tedavi
  save.py            Atomik kayıt (.tmp → fsync → replace, .bak yedeği), sürüm geçişi
ui/                  Kivy katmanı
  sprites.py         Tüm grafikler açılışta Fbo ile kodla çizilip dokuya dönüştürülür
  renderer.py        Dünya çizimi: tek arazi dokusu + havuzlanmış sprite'lar + ışık maskesi
  hud.py             Joystick, butonlar, durum çubukları, eşya yuvası
  panels.py          Envanter, üretim, sandık/raf, kamp ateşi, duraklatma, ölüm pencereleri
  build.py           İnşa çubuğu (parça seçimi, döndür, yerleştir, kaldırma modu)
tests/test_core.py   110 mantık testi (Kivy gerektirmez)
tools/make_sounds.py Ses efektlerini standart kütüphaneyle sentezler → assets/sounds/*.wav
```

## Akış
`GameScreen.tick` (60 Hz): giriş → `Game.update(dt, mx, my)` → `WorldView.render()` → HUD. Panel açıkken oyun duraklar. 90 sn'de bir ve uygulama arka plana alınınca otomatik kayıt.

## Koordinatlar
Dünya pikseli, y yukarı (Kivy ile aynı). Karo = 32 px. Kamera: `Scale(zoom)` + `Translate(-cam)`; zoom ekran yüksekliğinde ~13 karo görünecek şekilde hesaplanır.

## Performans kararları
- Arazi chunk başına 64×64 dokuya bir kez çizilir (karo başına 4 piksel, varyasyonlu) → ekranda ~6 çizim.
- Nesneler yalnızca görünen karolarda, sabit bir `SpritePool` ile çizilir (her kare yeni grafik nesnesi üretilmez).
- Gece karanlığı 64×36 düşük çözünürlüklü maske dokusu, iki karede bir yenilenir, doğrusal filtreyle yumuşar.
- Oyuncudan 1100 px uzaktaki canlılar güncellenmez.
- Parçacık sayısı 80 ile sınırlı; yazı dokuları önbellekte.

## v0.0.2 eklemeleri
- Envanter yuvası: `[id, miktar]` veya dayanıklı eşyada `[id, 1, dayanıklılık]`. `add_slot` / `transfer_slot_to` dayanıklılığı korur.
- `World.drops`: yerdeki eşyalar (`spawn_drop`, `update_drops`); toplama/mıknatıs `Game._pickup_drops`.
- `World.regrow`: `[zaman, nesne id, eylem]` kuyruğu, oyun süresi (`play_time`) ile; saniyede bir işlenir. Eylemler: `respawn` (seed'den yeniden üret), `tree` (kütük→ağaç), `bush` (meyve).
- Ses: oyun mantığı yalnızca `game.sounds` listesine olay adı ekler; çalma işi arayüzde (`SoundLoader`).
- Yeni nesneler (çakıl, büyük kaya) gürültü eşiklerinin önceden boş olan aralıklarına eklendi: v0.0.1 dünyalarındaki mevcut nesneler değişmez.

## v0.0.3 eklemeleri
- `items.py`: belgelenmiş alan şeması, 8 kategori, `CATEGORY_ORDER`, `is_consumable`.
- `recipes.py`: `STATIONS` sözlüğü (yeni istasyon = bir satır + yerleştirilebilir nesne), tariflerde `station` ve `time`.
- `Game.craft_status / craft / cancel_craft / update_crafting`, `Game.craft_queue` (kayıtta saklanır).
- `Inventory.split`, `Inventory.sort(start)`; 3000 rastgele işlemlik "eşya korunumu" testi.
- Çalışma tezgâhı dünyada bir yapı nesnesidir (`workbench`), etkileşim `Game.open_craft` bayrağı ile arayüze bildirilir.

## v0.0.4 eklemeleri
- Dünya katmanları: `floors`, `tile_obj`, `roofs` (`World.layer_of(kind)`), aynı karoda üç katman.
- `ROTATABLE` yapılarda `rot` alanı; `World.wall_mask` komşu birleşimleri; çizimde yatay/dikey duvar dokuları üst üste binerek köşe ve T birleşimleri oluşturur.
- `STORAGE = {"chest": 12, "shelf": 4}`: depolama genelleştirildi.
- `World.enclosed` (taşma dolgusu) + `roof_coverage` → `Game.shelter`. v0.0.5 sıcaklık/yağmur sistemi bunu kullanacak.
- `World.lamps` ve `light_sources()` artık (x, y, yarıçap) döndürür.
- İnşa API'si (`Game.build_*`) arayüzden bağımsızdır ve testlidir. `BUILD_PIECES` listesi yeni yapı türleri için genişletilir.
- Performans: büyük yapı testi (600+ parça) ile oyun güncellemesi < 10 ms/kare (mantık). Çizimde yalnızca görünen karolar dolaşılır.

## v0.0.5 eklemeleri
- `game/health.py`: `Health` sınıfı tüm sağlık durumunu tutar. `CONDITIONS` veri tablosu (süre, can kaybı, iyileşme/enerji/hız/açlık/susuzluk/vuruş çarpanları, tedavi eşyaları). Yeni hastalık = tabloya bir satır.
- Türetilmiş durumlar (`derived()`: üşüme, hipotermi, sıcak, ıslak, yorgun, yetersiz beslenme) kaydedilmez, değerlerden hesaplanır.
- Tüm etkiler tek bir `effects` sözlüğünde birleşir; oyun kuralları (`hız`, `vuruş aralığı`, `açlık/susuzluk hızı`, `iyileşme`) yalnızca bu sözlüğü okur.
- Hasar kaynağı: `Player.damage_log` → `Game._process_damage` → yüzen yazı + `Health.on_damage` (yara tetikleyicileri). Ölüm sebebi en son doğrudan hasardır.
- Yağmur `weather_rain(seed, gün, saat)` ile deterministik; v0.1.0 bölgesel iklimine genişletilebilir.
- Zehirli mantar, nesne üretiminde ayrı bir hash ile belirlenir (`World._variant`): eski dünyalardaki nesne konumları değişmez.
- Hesap maliyeti: sıcaklık/durumlar kare başına birkaç çarpma; barınak/su yakınlığı saniyede bir.

## v0.1.0 — Sonsuz dünya teknik kararları

### Chunk boyutu ve yükleme mesafesi
- **Chunk = 16×16 karo = 512×512 px.** Kamera ~13 karo yükseklik, ~23 karo genişlik gösterir; ekran en fazla 3×2 chunk'a dokunur. 16 karo, chunk başına ~256 karo + ortalama ~30 doğal nesne demektir: masaüstünde ~5 ms üretim, böylece bir chunk'ı tek karede üretmek mümkün; daha büyük chunk (32) telefonda tek karede 80+ ms sürerdi. Daha küçük (8) chunk sözlük ve doku sayısını 4 katına çıkarırdı. 16 aynı zamanda `>> 4` / `& 15` ile negatif koordinatlarda da doğru çalışan hızlı adreslemeye izin verir.
- **Yükleme yarıçapı 2** (5×5 = 80×80 karo, oyuncunun her yönünde ≥ 32 karo): 150 px/sn yürüyüşte bir chunk sınırı ~3.4 sn'de geçilir; dış halkada ~5 chunk eksilir ve kuyruk 0.1 sn'de bir chunk hızıyla 0.5 sn'de dolar.
- **Tutma yarıçapı 3** (7×7 = 49 chunk üst sınırı): sınırda gidip gelince yükle/boşalt titremesi olmaz (histerezis).
- Oyuncunun chunk'ı ve 8 komşusu her karede **eşzamanlı** garanti edilir (çarpışma asla eksik araziye düşmez); dış halka 0.1 sn'de en fazla 1 chunk (ana döngü bloke olmaz). Arazi dokuları çizimde kare başına en fazla 2 chunk üretilir; hazır değilse düz renk gösterilir.

### Seed ve deterministik üretim
- `parse_seed`: boş → rastgele, sayı → aynen, metin → `crc32`.
- Her alt sistem ayrı seed türevi kullanır: `derive_seed(seed, "elev" | "continent" | "river" | "moist" | "temperature" | "rare" | "objects")`. Tek bir paylaşılan rastgele üreteç yok: aynı karo her zaman, hangi sırayla yüklenirse yüklensin aynı sonucu verir.
- Nesne üretimi `hash2(s_obj, tx, ty)` ile; nesne kimliği `g:tx:ty`. Varyasyonlar (zehirli mantar) ayrı hash.
- `World.gen_version`: 1 = v0.0.x sonlu dünya, 2 = v0.1.0. Kayıtta saklanır; eski kayıtlar asla yeni algoritmayla üretilmez.

### Arazi üretimi
Değer gürültüsü fBm. `elev = 0.55·yerel(34, 4 oktav) + 0.65·kıta(240, 3 oktav) − 0.10`. Eşikler: <0.30 derin su, <0.335 sığ su, <0.36 sahil, >0.64 kayalık, >0.74 dağ. Nehir: `|nehir(95) − 0.5| < 0.008 + max(0, 0.62 − elev)·0.06` (alçakta genişler). İç göl: yerel < 0.29. Orman: nem(26) > 0.53. Gürültü yalnızca gerektiğinde hesaplanır (suda nem hesaplanmaz).

### Biyom altyapısı
`biomes.py`: her biyomun iklim merkezi (sıcaklık, nem, yükseklik) ve nadirlik ağırlığı. `classify()` ağırlıklı en yakın merkezi seçer → geçişler iklim gürültüsü kadar yumuşaktır (keskin sınır yok). Sıcaklık 320 karo ölçeğinde → bölgesel iklim; her dünyada her biyom bulunmak zorunda değil. Özel biyomlar `rare > 0.62` bölgelerinde aday (Balanced ≈ %7). `realized()` uygulanmamış biyomu Yeşil Orman'a çevirir. Yeni biyom: `enabled=True` + `_classify_v2` ve `gen_object_kind` içinde biyoma özel kurallar.

### Chunk kayıt ve yükleme
Değişmemiş alanlar kaydedilmez; seed'den yeniden üretilir. Kayda yalnızca oyuncu değişiklikleri girer: `removed` (kaldırılan doğal nesne), `modified` (durumu değişen doğal nesne — bellekten hiç atılmaz), `placed` (tüm yapılar, içerikleri ve durumları), `drops`, `regrow` (mutlak oyun süresiyle), `tile_over` (arazi değişiklikleri), `explored` (keşfedilen chunk listesi). Chunk yüklenirken `removed`/mevcut kimlikler atlanır; böylece kesilen ağaç geri gelmez, toplanan kaynak yeniden oluşmaz.

### Bellek yönetimi
En fazla 49 chunk karo dizisi (49×256 bayt) ve bunların doğal nesneleri bellekte. Boşaltmada değişmemiş doğal nesneler silinir. Arazi dokuları 80'i aşınca 4 chunk'tan uzaktakiler bırakılır. Canlılar 1800 px dışında kaldırılır ve oyuncu çevresinde yeniden doğar. 6 yönde 5000 px'lik keşif testi (340 chunk) sonunda chunk ≤ 49, doğal nesne sayısı sınırlı, en kötü kare ~11–15 ms (masaüstü, mantık).

### Önceki kayıtların uyumluluğu
Geçiş v5→v6: `worldgen_version` yoksa 1 kabul edilir → aynı 160×160 dünya, aynı nesne kimlikleri, aynı başlangıç noktası (testli). Dünya kenarı engeli korunur.

## Kayıt formatı (save_version 6)
`seed`, `time`, `day`, `player`, `inventory`, `hotbar_index`, `animals`, `craft_queue`, `world{modified, removed, placed, next_id, drops, regrow}`.
Geçiş v2→v3: boş `craft_queue` eklenir.
v4: `spawn_bed`; yapılar `rot`, `state` (kapı açık/kapalı), `data.items` (depolama), `data.fuel` alanlarıyla saklanır. Çatılar `placed` içindedir. Geçiş v3→v4: `spawn_bed=None`, duvar/kapıya `rot=0`.
v5: `health{stamina, nutrition, body_temp, wet, contamination, cold_exposure, conditions}`. Geçiş v4→v5: boş `health` (varsayılan değerler).
v6: `worldgen_version`, `world_info{id, created, settings}`, `world{gen_version, spawn_tile, explored, tile_over, ...}`. Geçiş v5→v6: `worldgen_version=1`.
Geçiş v1→v2 (`save.migrate`): `drops`/`regrow` eklenir, araçlara tam dayanıklılık verilir, toplanmış kaynaklar için yenilenme kuyruğu yeniden kurulur.
Doğal nesneler seed'den yeniden üretilir; yalnızca değişen/kaldırılan doğal nesneler ve yerleştirilen yapılar saklanır.
Bu, v0.1.0 chunk kalıcılığının temelidir.

## v0.0.2 eklemeleri
- Envanter yuvası: `[id, miktar]` veya dayanıklı eşyada `[id, 1, dayanıklılık]`. `add_slot` / `transfer_slot_to` dayanıklılığı korur.
- `World.drops`: yerdeki eşyalar (`spawn_drop`, `update_drops`); toplama/mıknatıs `Game._pickup_drops`.
- `World.regrow`: `[zaman, nesne id, eylem]` kuyruğu, oyun süresi (`play_time`) ile; saniyede bir işlenir. Eylemler: `respawn` (seed'den yeniden üret), `tree` (kütük→ağaç), `bush` (meyve).
- Ses: oyun mantığı yalnızca `game.sounds` listesine olay adı ekler; çalma işi arayüzde (`SoundLoader`).
- Yeni nesneler (çakıl, büyük kaya) gürültü eşiklerinin önceden boş olan aralıklarına eklendi: v0.0.1 dünyalarındaki mevcut nesneler değişmez.

## v0.0.3 eklemeleri
- `items.py`: belgelenmiş alan şeması, 8 kategori, `CATEGORY_ORDER`, `is_consumable`.
- `recipes.py`: `STATIONS` sözlüğü (yeni istasyon = bir satır + yerleştirilebilir nesne), tariflerde `station` ve `time`.
- `Game.craft_status / craft / cancel_craft / update_crafting`, `Game.craft_queue` (kayıtta saklanır).
- `Inventory.split`, `Inventory.sort(start)`; 3000 rastgele işlemlik "eşya korunumu" testi.
- Çalışma tezgâhı dünyada bir yapı nesnesidir (`workbench`), etkileşim `Game.open_craft` bayrağı ile arayüze bildirilir.

## v0.0.4 eklemeleri
- Dünya katmanları: `floors`, `tile_obj`, `roofs` (`World.layer_of(kind)`), aynı karoda üç katman.
- `ROTATABLE` yapılarda `rot` alanı; `World.wall_mask` komşu birleşimleri; çizimde yatay/dikey duvar dokuları üst üste binerek köşe ve T birleşimleri oluşturur.
- `STORAGE = {"chest": 12, "shelf": 4}`: depolama genelleştirildi.
- `World.enclosed` (taşma dolgusu) + `roof_coverage` → `Game.shelter`. v0.0.5 sıcaklık/yağmur sistemi bunu kullanacak.
- `World.lamps` ve `light_sources()` artık (x, y, yarıçap) döndürür.
- İnşa API'si (`Game.build_*`) arayüzden bağımsızdır ve testlidir. `BUILD_PIECES` listesi yeni yapı türleri için genişletilir.
- Performans: büyük yapı testi (600+ parça) ile oyun güncellemesi < 10 ms/kare (mantık). Çizimde yalnızca görünen karolar dolaşılır.

## v0.0.5 eklemeleri
- `game/health.py`: `Health` sınıfı tüm sağlık durumunu tutar. `CONDITIONS` veri tablosu (süre, can kaybı, iyileşme/enerji/hız/açlık/susuzluk/vuruş çarpanları, tedavi eşyaları). Yeni hastalık = tabloya bir satır.
- Türetilmiş durumlar (`derived()`: üşüme, hipotermi, sıcak, ıslak, yorgun, yetersiz beslenme) kaydedilmez, değerlerden hesaplanır.
- Tüm etkiler tek bir `effects` sözlüğünde birleşir; oyun kuralları (`hız`, `vuruş aralığı`, `açlık/susuzluk hızı`, `iyileşme`) yalnızca bu sözlüğü okur.
- Hasar kaynağı: `Player.damage_log` → `Game._process_damage` → yüzen yazı + `Health.on_damage` (yara tetikleyicileri). Ölüm sebebi en son doğrudan hasardır.
- Yağmur `weather_rain(seed, gün, saat)` ile deterministik; v0.1.0 bölgesel iklimine genişletilebilir.
- Zehirli mantar, nesne üretiminde ayrı bir hash ile belirlenir (`World._variant`): eski dünyalardaki nesne konumları değişmez.
- Hesap maliyeti: sıcaklık/durumlar kare başına birkaç çarpma; barınak/su yakınlığı saniyede bir.

## v0.1.0 — Sonsuz dünya teknik kararları

### Chunk boyutu ve yükleme mesafesi
- **Chunk = 16×16 karo = 512×512 px.** Kamera ~13 karo yükseklik, ~23 karo genişlik gösterir; ekran en fazla 3×2 chunk'a dokunur. 16 karo, chunk başına ~256 karo + ortalama ~30 doğal nesne demektir: masaüstünde ~5 ms üretim, böylece bir chunk'ı tek karede üretmek mümkün; daha büyük chunk (32) telefonda tek karede 80+ ms sürerdi. Daha küçük (8) chunk sözlük ve doku sayısını 4 katına çıkarırdı. 16 aynı zamanda `>> 4` / `& 15` ile negatif koordinatlarda da doğru çalışan hızlı adreslemeye izin verir.
- **Yükleme yarıçapı 2** (5×5 = 80×80 karo, oyuncunun her yönünde ≥ 32 karo): 150 px/sn yürüyüşte bir chunk sınırı ~3.4 sn'de geçilir; dış halkada ~5 chunk eksilir ve kuyruk 0.1 sn'de bir chunk hızıyla 0.5 sn'de dolar.
- **Tutma yarıçapı 3** (7×7 = 49 chunk üst sınırı): sınırda gidip gelince yükle/boşalt titremesi olmaz (histerezis).
- Oyuncunun chunk'ı ve 8 komşusu her karede **eşzamanlı** garanti edilir (çarpışma asla eksik araziye düşmez); dış halka 0.1 sn'de en fazla 1 chunk (ana döngü bloke olmaz). Arazi dokuları çizimde kare başına en fazla 2 chunk üretilir; hazır değilse düz renk gösterilir.

### Seed ve deterministik üretim
- `parse_seed`: boş → rastgele, sayı → aynen, metin → `crc32`.
- Her alt sistem ayrı seed türevi kullanır: `derive_seed(seed, "elev" | "continent" | "river" | "moist" | "temperature" | "rare" | "objects")`. Tek bir paylaşılan rastgele üreteç yok: aynı karo her zaman, hangi sırayla yüklenirse yüklensin aynı sonucu verir.
- Nesne üretimi `hash2(s_obj, tx, ty)` ile; nesne kimliği `g:tx:ty`. Varyasyonlar (zehirli mantar) ayrı hash.
- `World.gen_version`: 1 = v0.0.x sonlu dünya, 2 = v0.1.0. Kayıtta saklanır; eski kayıtlar asla yeni algoritmayla üretilmez.

### Arazi üretimi
Değer gürültüsü fBm. `elev = 0.55·yerel(34, 4 oktav) + 0.65·kıta(240, 3 oktav) − 0.10`. Eşikler: <0.30 derin su, <0.335 sığ su, <0.36 sahil, >0.64 kayalık, >0.74 dağ. Nehir: `|nehir(95) − 0.5| < 0.008 + max(0, 0.62 − elev)·0.06` (alçakta genişler). İç göl: yerel < 0.29. Orman: nem(26) > 0.53. Gürültü yalnızca gerektiğinde hesaplanır (suda nem hesaplanmaz).

### Biyom altyapısı
`biomes.py`: her biyomun iklim merkezi (sıcaklık, nem, yükseklik) ve nadirlik ağırlığı. `classify()` ağırlıklı en yakın merkezi seçer → geçişler iklim gürültüsü kadar yumuşaktır (keskin sınır yok). Sıcaklık 320 karo ölçeğinde → bölgesel iklim; her dünyada her biyom bulunmak zorunda değil. Özel biyomlar `rare > 0.62` bölgelerinde aday (Balanced ≈ %7). `realized()` uygulanmamış biyomu Yeşil Orman'a çevirir. Yeni biyom: `enabled=True` + `_classify_v2` ve `gen_object_kind` içinde biyoma özel kurallar.

### Chunk kayıt ve yükleme
Değişmemiş alanlar kaydedilmez; seed'den yeniden üretilir. Kayda yalnızca oyuncu değişiklikleri girer: `removed` (kaldırılan doğal nesne), `modified` (durumu değişen doğal nesne — bellekten hiç atılmaz), `placed` (tüm yapılar, içerikleri ve durumları), `drops`, `regrow` (mutlak oyun süresiyle), `tile_over` (arazi değişiklikleri), `explored` (keşfedilen chunk listesi). Chunk yüklenirken `removed`/mevcut kimlikler atlanır; böylece kesilen ağaç geri gelmez, toplanan kaynak yeniden oluşmaz.

### Bellek yönetimi
En fazla 49 chunk karo dizisi (49×256 bayt) ve bunların doğal nesneleri bellekte. Boşaltmada değişmemiş doğal nesneler silinir. Arazi dokuları 80'i aşınca 4 chunk'tan uzaktakiler bırakılır. Canlılar 1800 px dışında kaldırılır ve oyuncu çevresinde yeniden doğar. 6 yönde 5000 px'lik keşif testi (340 chunk) sonunda chunk ≤ 49, doğal nesne sayısı sınırlı, en kötü kare ~11–15 ms (masaüstü, mantık).

### Önceki kayıtların uyumluluğu
Geçiş v5→v6: `worldgen_version` yoksa 1 kabul edilir → aynı 160×160 dünya, aynı nesne kimlikleri, aynı başlangıç noktası (testli). Dünya kenarı engeli korunur.

## Kayıt formatı (save_version 6)
`seed`, `time`, `day`, `player`, `inventory`, `hotbar_index`, `animals`, `craft_queue`, `world{modified, removed, placed, next_id, drops, regrow}`.
Geçiş v2→v3: boş `craft_queue` eklenir.
v4: `spawn_bed`; yapılar `rot`, `state` (kapı açık/kapalı), `data.items` (depolama), `data.fuel` alanlarıyla saklanır. Çatılar `placed` içindedir. Geçiş v3→v4: `spawn_bed=None`, duvar/kapıya `rot=0`.
v5: `health{stamina, nutrition, body_temp, wet, contamination, cold_exposure, conditions}`. Geçiş v4→v5: boş `health` (varsayılan değerler).
v6: `worldgen_version`, `world_info{id, created, settings}`, `world{gen_version, spawn_tile, explored, tile_over, ...}`. Geçiş v5→v6: `worldgen_version=1`.
Geçiş v1→v2 (`save.migrate`): `drops`/`regrow` eklenir, araçlara tam dayanıklılık verilir, toplanmış kaynaklar için yenilenme kuyruğu yeniden kurulur.
Doğal nesneler seed'den yeniden üretilir; yalnızca değişen/kaldırılan doğal nesneler ve yerleştirilen yapılar saklanır.
Bu, v0.1.0 chunk kalıcılığının temelidir.

## v0.1.0'a devredilecek teknik bilgiler
- `World.gen_tile(tx, ty)` ve `gen_object_kind(tx, ty, tile)` yalnızca seed ve koordinata bağlıdır → chunk bazında çağrılabilir.
- Alt seed'ler `derive_seed(seed, "elev"/"moist"/"objects")` ile ayrılmıştır.
- Doğal nesne kimliği `g:tx:ty` → chunk yeniden yüklendiğinde değişiklik eşleştirmesi doğrudan yapılır.
- Değişmesi gerekenler: `tiles` bytearray → chunk sözlüğü; `build_terrain` → chunk başına doku; dünya kenarı gölü kaldırılacak.

## Biyom sistemi (v0.1.1)
- `game/biomes.py`: tüm biyom kayıtları, karo kimlikleri (TILE_INFO), BIOME_REV, classify/realized/flora_pick.
- `game/nature.py`: biyom nesneleri (ağaç, toplanabilir, kaya, çalı, kaktüs, dekor) veri tablosu.
- `World.chunk_rev`: chunk -> ilk üretildiği biyom revizyonu (kayıtta `chunk_rev`). rev 0 = v0.1.0 dünyası.
- Biyom seçimi 4×4 karo hücrelerinde önbelleklenir; karo başına hash ile ±2 karo kaydırma doğal sınır verir.
- Canlılar: `entities.SPECS[tür]["ai"]` = prey / hunter / predator / defensive / ambient.

## Yeraltı (v0.2.0)
- `game/underground.py`: `CaveLayer(World)` — her katman ayrı bir World alt sınıfı; aynı (tx, ty) koordinatları. Mağara karoları: iki sırt gürültüsü (tünel) + oda gürültüsü; derinlikle genişler. Gizli odalar 48×48 hücre başına; çukurlar 24×24 hücre başına.
- `game/ores.py`: 14 kaynak verisi (derinlik ağırlıkları, yüzey biyomu çarpanları, özel bölge ağırlıkları, dayanıklılık, düşürme, yenilenme).
- Damarlar: 10×10 hücre başına bir merkez; cevher türü hücre başına önbelleklenir.
- `game/underground_play.py`: Game karışımı — `change_depth`, madencilik, duvar kazma, gaz/çökme/buz, ışık, maden arabası, harita işaretleri.
- Kayıt: `underground` = {depth, layers{d: world.to_save()}, unlocked, map_markers}. Yüklenmemiş katmanların kayıtları da korunur.
- `World.dirty_chunks`: set_tile sonrası çizim dokusu yenilenir.

## Üretim, ekipman ve savaş (v0.3.0)
- `game/equipment.py`: merkezi veri modeli (istasyonlar, malzemeler, silah/zırh/aksesuar, iksirler, mekanik, nadirlik, nitelikler). Tarifler ve eşyalar buradan üretilip kayıt edilir.
- Eşya yuvası biçimi: `[id, n]`, `[id, 1, dayanıklılık]` ya da `[id, 1, dayanıklılık, meta]`. `meta` alanları: `r` (nadirlik), `lvl` (seviye), `tr` (nitelikler), `md` (azami dayanıklılık).
- `game/combat.py` (CombatMixin):
  - kuşanma, savunma/direnç, hasar indirimi `100/(100+4·savunma)`, kritik vuruş ×1.8, zayıflık çarpanları;
  - kaçınma, kalkanla savunma, mermiler, iksirler, geliştirme ve tamir.
  - Zaman adımı ikiye ayrıldı: oyuncuya özgü `combat_player_tick` ve dünya geneli `combat_world_tick` (çok oyunculu için).
- `game/bosses.py` (BossMixin): fazlar, uyarı alanlı saldırılar, sunak ve adak, yeniden doğma, ödüller. Boss gücü `BOSS_BALANCE` ile oyuncu sayısına göre merkezi olarak ölçeklenir.

## Arayüz (v0.3.1)
- `ui/theme.py`: yazı tipleri (Fira Sans varsayılan, Bitter başlık), `IconButton` (yuvarlak / büyük / kare / 9 dilimli düz), `Plate`, `WoodSlider`.
- `ui/frontend.py`: ana menü, Giriş (yeni dünya + kayıtlı dünyalar), Oyun Hakkında, yükleme ekranı (kare kare çalışan üreteç), ortak ayarlar penceresi (`OptionsPanel`).
- `ui/hud2.py`: ikonlu durum satırları, yuvarlak mini harita (45×45 doku, 0.35 sn'de bir), D-pad yön çubuğu, tuş yerleşimi düzenleyici.
  - Yerleşim, ekran yüksekliğine göre kesirli tutulur ve `settings.json` içinde `layout` olarak saklanır. Dar ekranda İnşa ve Çanta düğmeleri hızlı erişim çubuğunun üstüne çıkar.
- `tools/make_ui.py`: bütün arayüz görsellerini, logoyu, uygulama ikonunu ve açılış görselini üretir.
- `main.py` / `CrashGuard`: Kivy `ExceptionManager` üzerinden beklenmeyen hataları yakalar, `crash.log`a yazar ve oyun devam eder.
- Ayarlar: `volume`, `sound_on`, `sfx_combat`, `quality` (low/medium/high), `brightness`, `fov`, `show_coords`, `show_fps`, `left_handed`, `button_scale`, `layout`.

## Çok oyunculu (v0.3.1 Beta)
- `game/actors.py`: oyuncuya özgü durumun aktör olarak değiştirilmesi (`acting`), misafir zaman adımı, misafir kaydı.
- `game/net/protocol.py`, `transport.py`, `session.py`, `client_game.py`. Ayrıntılar `docs/NETWORK_ARCHITECTURE.md` ve `docs/WORLD_SYNC.md` belgelerinde.
- `AnimalManager.update` en yakın oyuncuya göre çalışır. `World.ensure_chunks`, `extra_centers` ile iki oyuncunun çevresini de yükler.
- `ui/multiplayer.py`: menü bölümleri, lobi, LAN taraması, sohbet, Host paneli, Bluetooth bölümü (v0.5.1).
- `ui/pause.py` (v0.5.1): `RefPanel` — referans görsele birebir pencere tabanı (öğeler görsel pikseliyle
  verilir, pencere tek ölçekle sığar, yazılar kutuya sığmazsa küçülür); `PButton`, `PSlider`, `Box`, `Icon`;
  Duraklat menüsü.
- `ui/healthui.py` (v0.5.1): Sağlık Durumu. Harita `ui/panels2.py`, Günlük `ui/journal.py` da `RefPanel` kullanır.
- `game/net/bt.py` (v0.5.1): Android Bluetooth RFCOMM taşıma katmanı (pyjnius); soket benzeri sarmalayıcı ile
  mevcut `Conn` protokolü aynen kullanılır.

## Ekosistem, evcil hayvanlar, NPC'ler ve köyler (v0.4.0)
- `game/ecosystem.py`: `ECO` veri tablosu + `EcoMixin` (AnimalManager'a karışır). Ortak AI'lar sakin durumda
  `_calm()` çağırır; ihtiyaç/hedef seçimi burada. Uzaktaki canlılar LOD ile seyrek güncellenir.
- `game/pets.py`: `PetMixin` (Game). Evcil hayvanlar `animals.animals` içinde (`a.pet` dolu) ya da başka katmandaysa
  `pet_store` listesinde. `AnimalManager.update` evcil hayvanlar için `Game.pet_step` çağırır; uzaklaşınca silinmezler.
- `game/villages.py`: dünya tarafı. `village_at(world, vx, vy)` seed'den köy, `layout()` planı üretir ve önbelleğe alır.
  `World.load_chunk` yol karolarını (DIRT_FLOOR) ve `v:` nesnelerini ekler; `refresh_village` seviye değişince yüklü
  chunk'ları günceller. `world.vlevels` köy seviyelerini tutar (kayıttan, chunk üretiminden önce yüklenir).
- `game/village_life.py`: `VillageMixin` (Game) — keşif, NPC rutini, savunma, diyalog, görevler, ticaret, katkılar.
  Etkin NPC listesi 0,5 sn'de bir taranır.
- `game/npcs.py`: meslek/diyalog/görev/fiyat verisi ve hafif `NPC` sınıfı (kalıcı veri `npc.d`).
- Arayüz: oyun mantığı `g.ui_request` ile pencere ister (`talk`, `trade`, `pet`, `village`); `GameScreen.tick` açar.
- Biyom revizyonu 7: köyler yalnızca rev 7 chunk'larında kurulur. Kayıt sürümü 7.
- Ayrıntı: `docs/V040_SYSTEMS.md`.

## Tarım, mevsimler ve yaşam (v0.5.0)
- Yeni mixin'ler `Game` sınıfına eklenir:
  - `SeasonMixin` (`seasons.py`)
  - `FarmMixin` (`farming.py`)
  - `FishingMixin` (`fishing.py`)
  - `ExploreMixin` (`archaeology.py`)
  - `ProgressMixin` (`progress.py`)
  - `TransportMixin` (`transport.py`)
- Eski `start_fishing` / `_update_fishing` `Game` sınıfından kaldırıldı. Sınıf yöntemi mixin'i ezdiği için balıkçılık
  artık yalnızca `FishingMixin`'de.
- Eşya, tarif, istasyon, fiyat ve meslek listeleri `items_v050.register()` ile merkezî tablolara eklenir.
- Grup malzemeleri (`ITEMS[id]["group"]`) `Inventory.count/remove` içinde çözülür.
- Tarla ve halı **zemin katmanı** nesneleridir (`OBJ_SPECS[...]["floor"]`). Renderer onları zemin geçişinde çizer;
  ürün evresi ayrı bir çizilebilir olarak (y sırasıyla) eklenir.
- Kazı alanı `gen_object_kind` içinde `site_at` ile (rev ≥ 8) üretilen bir `g:` nesnesidir. Kazıldığında chunk
  değişikliği olarak saklanır.
- Mevsim rengi arazi chunk dokularının çizim rengidir (yeniden doku üretilmez). Hava olayları mevcut biyom efekt
  hedeflerini (sis/kum/kül/spor/kar) büyütür.
- Karakter `_draw_body` ile katman katman çizilir (`pc_*` gri doku × renk). Uzak oyuncu eski dokuyla çizilir.
- Yağmur sesi `App.rain_loop(level)` ile döngüde çalar; pencere açıkken, menüde ve `on_pause` sırasında durur.
- Kayıt: `data["v050"]` (seasons, progress, transport.look, comfort_best, meteor_day). `SAVE_VERSION 8` ile eski
  kayıtlara geçiş var.
- Çok oyunculu: `boat` alanı `PER_PLAYER` listesine eklendi (her oyuncunun kendi teknesi).

## Modlar ve Yaratıcı Mod (v0.6.0)
- `game/modes.py`: mod kuralları (`rules_for`), mod bilgileri, ayar kategorileri (`options_for_mode`), başlangıç biyomu
  havuzu, paylaşım kodu (`share_code` / `parse_share_code`), mod değişim kuralları, kayıt doğrulama (`validate_save`).
- `game/world.py`: ayarların üretime etkisi (nadir biyom, yapı, özel alan, zengin kaynak), Kıyamet bölgeleri
  (`zone_at`), `biome_over` (yaratıcı biyom değişikliği, kayda yazılır).
- `game/creative.py` — `CreativeMixin` (Game'e eklenir): otomatik kategoriler (`entries`), araçlar (`creative_apply`),
  geri alınabilir kayıtlar (karo: eski/yeni değer; nesne: tam kopya; canlı/NPC), zaman/hava/uçuş, kayıt
  (`creative_state`). `ui/creative.py`: menü, araç çubuğu, onay penceresi.
- `game/worlds.py`: Acımasız koşu arşivi (`brutal_runs.json`, son 30).

## v1.0.0 modülleri
- `game/genetics.py`: özellikler, kalıtım, tohum soyları (Kivy'siz, testli).
- `game/petgear.py` — `PetGearMixin`: aksesuar eşyaları/tarifleri, tak/çıkar, etkiler.
- `game/coop.py` — `CoopMixin`: eşya verme, iyileştirme, ortak işaretler. Misafir istekleri `coop` / `mark` RPC'leri.
- `game/woods.py`: odun türleri, ağaç → odun eşlemesi, "wood" grubu; `Inventory.remove` grupta önce tam eşleşeni harcar.
- `game/wildfire.py` — `WildfireMixin`: yangın, yayılma, söndürme, toparlanma (yüzey dünyasında `fires`).
- `game/underground.py`: `CAVE_REV = 2`, `new_gen()`, `mine_at()`, mantar mağaraları; eski chunk'lar `cave_old`'da.

## APK paketleme
- `buildozer.spec`, `source.include_exts`: py, png, jpg, kv, atlas, json, wav, bin, ttf, otf, txt. APK iş akışı, oyunun kullandığı her uzantının bu listede olduğunu denetler.
- Mimariler arm64-v8a ve x86_64 (emülatör testi için).
- İş akışının `smoke` adımı APK'yı Android emülatöründe açar ve temel ekranları dener (`tools/smoke_android.sh`).
