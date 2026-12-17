# Büyü Sistemi (v1.1.0)

> Durum işaretleri: **Uygulandı** = kodda var ve birim/dokunuş testiyle doğrulandı. **Planlanan** = yapılmadı.
> Gerçek telefonda test edilmedi (cihaz yok); emülatör ve masaüstü testleri yapıldı.


## Mana
Temel 60 mana, saniyede 2.5 yenilenir. Ekipman (Büyücü zırhı, Mana rünü), tam büyücü seti ve element ustalığı artırır. Mana iksirleri: Mana İksiri, Büyük Mana İksiri, Büyü Gücü İksiri (mana iksirleri 15 sn arayla).

## Öğrenme
Başta hiç büyü bilinmez. Yollar: element **büyü kitapları** (Simya masasında üretim, Şifacı satar, görev ödülü), **Eski Büyü Parşömeni** (Harabe/Antik Mezar kazıları, Tüccar, görev ödülü, Kristal Masada **büyü araştırması**), **Kadim Büyü Cildi** (bossların ilk ganimeti, ileri büyü). Öğrenilen büyü kalıcıdır, kayıtta saklanır.

## Gelişim
Her büyü kullanıldıkça seviye atlar (en çok 5; gereken kullanım: 6, 16, 30, 50). Her seviyede **sunulan iki geliştirmeden biri** seçilir (diğeri gider): Hasar +%20, Mana maliyeti -%15, Menzil +%25, Etki alanı +%20, Etki süresi +%30, Bekleme süresi -%15, Ek etki (+%20 etki ihtimali / ek sıçrama), Kalkan gücü +%30, İyileştirme +%25. Element ustalığı (o elementin büyü seviyeleri toplamı) hasar/kalkan/iyileştirmeyi artırır.

## Kombinasyonlar (çarpan en çok ×1.5)
- Su + Yıldırım: ıslak hedefe ×1.5
- Su + Buz: ıslak hedef kesin donar, süre ×1.5
- Doğa + Ateş: köklü/zehirli hedef ×1.4
- Ateş ↔ Buz: yanma ve donma birbirini söndürür
- Işık → lanetli hedef ×1.4 ve lanet kalkar; Karanlık → kutsanmış hedefe ×0.7
- Kristal: üzerinde element etkisi olan hedefe ×1.25

## Kullanım
HUD büyü çubuğu: mana göstergesi + 4 hızlı yuva (tek dokunuş) + Büyü Kitabı. Klavye: Z V N T (yuvalar), G (kitap).

## Büyüler

| Element | Büyü | Tür | Hasar/Değer | Mana | Bekleme | Etki | Kademe |
|---|---|---|---|---|---|---|---|
| Ateş | Ateş Topu | bolt | 14 | 12 | 1.0 | Yanma | 1 |
| Ateş | Alev Dalgası | cone | 12 | 18 | 3.0 | Yanma | 1 |
| Ateş | Ateş Çemberi | ring | 16 | 22 | 5.0 | Yanma | 2 |
| Ateş | Alevli Silah | buff | — | 20 | 20.0 | — | 2 |
| Ateş | Ateş Kalkanı | ward | 30 | 24 | 18.0 | — | 3 |
| Ateş | Alev Patlaması | area | 30 | 34 | 8.0 | Yanma | 3 |
| Buz | Buz Oku | bolt | 11 | 10 | 0.9 | Yavaşlama | 1 |
| Buz | Buz Mızrağı | bolt | 24 | 20 | 2.6 | Yavaşlama | 2 |
| Buz | Donma Dalgası | cone | 10 | 20 | 4.0 | Donma | 2 |
| Buz | Buz Kalkanı | ward | 35 | 20 | 16.0 | — | 1 |
| Buz | Dondurucu Alan | zone | 4 | 30 | 10.0 | Yavaşlama | 3 |
| Buz | Buz Zırhı | buff | — | 26 | 25.0 | — | 3 |
| Yıldırım | Elektrik Oku | bolt | 10 | 9 | 0.7 | Elektrik Çarpması | 1 |
| Yıldırım | Yıldırım Darbesi | area | 26 | 28 | 6.0 | Sersemleme | 2 |
| Yıldırım | Zincirleme Yıldırım | chain | 16 | 26 | 4.0 | Elektrik Çarpması | 3 |
| Yıldırım | Elektrik Alanı | zone | 6 | 28 | 10.0 | Elektrik Çarpması | 2 |
| Yıldırım | Yıldırım Kalkanı | ward | 25 | 22 | 16.0 | — | 1 |
| Yıldırım | Hızlandırılmış Elektrik Saldırısı | buff | — | 24 | 22.0 | — | 3 |
| Su | Su Darbesi | cone | 8 | 12 | 2.0 | Islak | 1 |
| Su | Su Oku | bolt | 11 | 9 | 0.8 | Islak | 1 |
| Su | Su Dalgası | cone | 18 | 28 | 6.0 | Islak | 3 |
| Su | Su Kalkanı | ward | 30 | 20 | 16.0 | — | 2 |
| Su | İyileştirici Su | heal | 28 | 24 | 10.0 | — | 2 |
| Su | Basınçlı Su | bolt | 26 | 24 | 3.0 | Islak | 3 |
| Doğa | Kök Bağlama | area | 4 | 16 | 6.0 | Köklerle Bağlanma | 1 |
| Doğa | Sarmaşık Saldırısı | cone | 12 | 14 | 2.0 | Zehirlenme | 1 |
| Doğa | Doğal İyileştirme | heal | 10 | 18 | 12.0 | — | 2 |
| Doğa | Bitki Kalkanı | ward | 40 | 20 | 16.0 | — | 2 |
| Doğa | Dikenli Alan | zone | 5 | 26 | 10.0 | Kanama | 3 |
| Doğa | Doğanın Gücü | buff | — | 20 | 20.0 | — | 3 |
| Işık | Işık Oku | bolt | 12 | 10 | 0.9 | — | 1 |
| Işık | Işık Patlaması | ring | 12 | 20 | 6.0 | Körlük | 2 |
| Işık | Koruyucu Işık Kalkanı | ward | 35 | 24 | 18.0 | — | 2 |
| Işık | Arındırma | cleanse | — | 18 | 12.0 | — | 1 |
| Işık | İyileştirme | heal | 35 | 30 | 14.0 | — | 2 |
| Işık | Kutsal Darbe | bolt | 18 | 20 | 2.5 | — | 3 |
| Karanlık | Gölge Oku | bolt | 13 | 11 | 1.0 | Zayıflama | 1 |
| Karanlık | Karanlık Dalga | cone | 14 | 20 | 4.0 | Lanetlenme | 2 |
| Karanlık | Gölge Alanı | zone | 5 | 28 | 10.0 | Enerji Emilimi | 3 |
| Karanlık | Enerji Emme | drain | 12 | 16 | 3.0 | — | 2 |
| Karanlık | Karanlık Kalkan | ward | 30 | 22 | 16.0 | — | 1 |
| Karanlık | Karanlık Bağlama | area | 8 | 24 | 8.0 | Köklerle Bağlanma | 3 |
| Kristal | Kristal Mermi | bolt | 13 | 11 | 0.9 | — | 1 |
| Kristal | Kristal Dikenler | area | 20 | 22 | 5.0 | Kanama | 2 |
| Kristal | Kristal Kalkan | ward | 45 | 24 | 18.0 | — | 2 |
| Kristal | Kristal Zırh | buff | — | 28 | 25.0 | — | 3 |
| Kristal | Enerji Yansıtma | buff | — | 26 | 20.0 | — | 3 |
| Kristal | Kristal Patlaması | ring | 24 | 32 | 8.0 | — | 3 |
