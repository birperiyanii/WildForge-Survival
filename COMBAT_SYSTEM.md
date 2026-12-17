# Savaş Sistemi (v1.1.0)

> Durum işaretleri: **Uygulandı** = kodda var ve birim/dokunuş testiyle doğrulandı. **Planlanan** = yapılmadı.
> Gerçek telefonda test edilmedi (cihaz yok); emülatör ve masaüstü testleri yapıldı.


## Hasar türleri
Fiziksel, Kesici, Delici, Ezici, Ateş, Buz, Yıldırım, Su, Doğa, Işık, Karanlık, Kristal. Eski kesici/delici/ezici fiziksel gruptadır; eski asa "enerji" hasarı kristal sayılır.

## Dirençler
Fiziksel direnç, Ateş direnci, Buz direnci, Yıldırım direnci, Su direnci, Doğa direnci, Işık direnci, Karanlık direnci, Kristal direnci. Kaynaklar: zırh malzemesi, rünler, set bonusları, iksirler, büyü kalkanları, Savunma uzmanlığı, durum etkileri (Kutsanma +, Lanet -). Eski soğuk/sıcak/zehir dirençleri buz/ateş/doğaya yarım katkı verir. **Sınır: -%50 … +%75**.

Hasar: fiziksel → zırh savunması (100/(100+4·savunma)) ve fiziksel direnç; element → yalnız o elementin direnci. Düşmanlarda: eski zayıflık tablosu × element direnci × ek zayıflık; zırh delme (çift elli balta, delici ok, zırh parçalama).

## Durum etkileri
| Etki | Süre | Tür | Not |
|---|---|---|---|
| Yanma | 4.0 sn | dot | 3.0/sn; söndürür: Donma, Yavaşlama; tedavi:  |
| Donma | 1.6 sn | cc | söndürür: Yanma |
| Yavaşlama | 3.0 sn | cc |  |
| Zehirlenme | 6.0 sn | dot | 1.6/sn; en çok 3 yığın; tedavi: Panzehir, Güçlü Panzehir |
| Sersemleme | 1.0 sn | cc |  |
| Elektrik Çarpması | 2.0 sn | dot | 2.5/sn |
| Köklerle Bağlanma | 2.5 sn | cc |  |
| Körlük | 3.0 sn | debuff |  |
| Zayıflama | 6.0 sn | debuff |  |
| Kanama | 5.0 sn | dot | 1.2/sn; en çok 3 yığın; tedavi: Basit Bandaj |
| Lanetlenme | 10.0 sn | debuff | söndürür: Kutsanma |
| Kutsanma | 12.0 sn | buff | söndürür: Lanetlenme, Körlük, Zayıflama |
| İyileştirme | 6.0 sn | buff | söndürür: Kanama |
| Enerji Emilimi | 4.0 sn | dot | 1.0/sn |
| Islak | 6.0 sn | debuff | söndürür: Yanma |

Kurallar: aynı etki üst üste binmez (süre yenilenir, en yüksek güç); direnç süreyi kısaltır; %75 direnç kontrol etkilerini (donma, sersemleme, bağlanma) engeller; bosslar kontrol etkilerinden %60 daha çabuk kurtulur.

## Düşmanlar
- Element profilleri (direnç, zayıflık, saldırı türü, etki): ember_lizard, lava_crab, ice_beetle, crystal_crawler, cave_lurker, cave_spider, snake, scorpion, clockwork_beetle, wolf, jaguar, bear, boar, crocodile, stone_golem, spider_queen, ember_wyrm.
- Büyü/menzilli saldırı: ember_lizard (Kor Tükürüğü), ice_beetle (Buz Tükürüğü), cave_lurker (Gölge Oku), crystal_crawler (Kristal Kıymığı), lava_crab (Lav Fışkırtma).
- Kaçınma (mermilerden): wolf %20, jaguar %30, cave_spider %20, snake %15.
- Karşı saldırı: bear, boar, crocodile, cave_lurker. Körlükte ıska, zayıflamada az hasar.

## Bosslar

- **stone_golem — Taş Kabuk**: Her aşama değişiminde 5 sn: ezici ve su dışındaki hasar %80 azalır.
- **spider_queen — Kaçış Sıçraması**: Üst üste 3 vuruş alınca geri sıçrar ve ağ bırakır.
- **ember_wyrm — Alev Zırhı**: Yakın saldıranı yakar; buz veya su vuruşu zırhı 6 sn söndürür.

Aşamalı saldırı düzenleri ve zayıflıklar korunur (v0.3.0).

## Uzmanlaşma (9 dal, 10 seviye)

- **Yakın Dövüş**: Her seviye: yakın dövüş hasarı +%2
- **Ağır Silahlar**: Her seviye: ağır silah (≥4 kg) hasarı +%3, güçlü saldırı daha az yorar
- **Hafif Silahlar**: Her seviye: hafif silah (≤2 kg) saldırı hızı +%3
- **Uzak Dövüş**: Her seviye: yay/arbalet/fırlatma hasarı +%3
- **Savunma**: Her seviye: fiziksel direnç +%1.5
- **Kalkan Kullanımı**: Her seviye: blok +%2, kusursuz savunma penceresi +0.01 sn
- **Element Büyüleri**: Her seviye: saldırı büyüleri +%3
- **Destek Büyüleri**: Her seviye: iyileştirme ve kalkan büyüleri +%3
- **Büyülü Silah**: Her seviye: element/rünlü silah hasarı +%3, etki ihtimali +%2

Deneyim savaşta yapılanlardan gelir; oyuncu tek tarza zorlanmaz.

## Savaş iksirleri
Hız İksiri, Ateş Direnci İksiri, Buz Direnci İksiri, Yıldırım Direnci İksiri, Karanlık Direnci İksiri, Arınma İksiri, Dayanıklılık İksiri; ayrıca Güç, Demir Deri, Enerji Toniği, Güçlü Panzehir, Şifa (önceki). En çok 3 iksir etkisi; aynı gruptan ikisi birlikte etki etmez.

## Arayüz ve kontroller
HUD: Vur/Topla, Kullan, Savun, Kaçın, **Güçlü**, **Hedef**, büyü çubuğu (mana + 4 yuva + Büyü Kitabı); hepsi Tuş yerleşiminde taşınır/gizlenir. Çanta > **Savaş** penceresi: Durum (silah, karşılaştırma, kalkan, dirençler, set, yük, etkiler), Uzmanlık, Rünler ve Kalite. Durum etkileri sol üstte süreleriyle. Klavye: E (Güçlü), Tab (Hedef).

## Çok oyunculu
Misafirin büyü, güçlü saldırı, hedef, geliştirme seçimi, hızlı yuva, rün ve kalite istekleri Host'ta doğrulanıp uygulanır; mana, büyüler, durum etkileri, kalkan, bekleme süreleri, uzmanlık ve hedef misafire gönderilir. Hasar ve ganimet tek yerde (Host) hesaplanır; aynı vuruş/ödül iki kez sayılmaz. Acımasız/Kıyamet çok oyunculu kısıtları değişmedi.

