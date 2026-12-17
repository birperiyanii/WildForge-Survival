# Silah Sistemi (v1.1.0)

> Durum işaretleri: **Uygulandı** = kodda var ve birim/dokunuş testiyle doğrulandı. **Planlanan** = yapılmadı.
> Gerçek telefonda test edilmedi (cihaz yok); emülatör ve masaüstü testleri yapıldı.


## Yakın dövüş türleri

| Tür | Hasar çarpanı | Bekleme (sn) | Erişim | Kritik | Kritik çarpanı | Ağırlık | El | Özel yetenek |
|---|---|---|---|---|---|---|---|---|
| Kılıç | ×1.00 | 0.45 | +14 | %8 | ×1.8 | 3.0 kg | tek | Karşılık |
| Savaş Baltası | ×1.45 | 0.78 | +12 | %6 | ×2.0 | 4.5 kg | tek | Zırh Parçalama |
| Hançer | ×0.60 | 0.24 | +4 | %22 | ×2.0 | 1.0 kg | tek | Sırttan Bıçak |
| Mızrak | ×0.95 | 0.62 | +36 | %8 | ×1.8 | 2.8 kg | tek | Hamle |
| Savaş Çekici | ×1.80 | 0.98 | +12 | %4 | ×1.7 | 6.0 kg | iki | Sersemletme |
| Ağır Kılıç | ×1.55 | 0.85 | +18 | %6 | ×2.0 | 6.0 kg | iki | Geniş Savuruş |
| Çift Hançer | ×0.50 | 0.16 | +4 | %20 | ×1.9 | 1.6 kg | iki | Seri Saldırı |
| Çift Elli Balta | ×1.75 | 0.95 | +14 | %7 | ×2.1 | 7.0 kg | iki | Zırh Parçalama |
| Uzun Mızrak | ×1.05 | 0.70 | +52 | %8 | ×1.8 | 4.0 kg | iki | Hamle |
| Hafif Çekiç | ×1.15 | 0.55 | +10 | %6 | ×1.8 | 2.5 kg | tek | Sersemletme |

Malzemeler: Bronz, Çelik, Gümüş, Kristal, Yıldız (her tür × malzeme ayrı eşya). Kristal Pala ve Rünlü Kılıç ayrı; 4 biyom silahı: Çöl Palası, Ayaz Mızrağı, Orman Palası, Magma Gürzü.

## Uzak dövüş

- **Kısa Yay**: hasar 6, menzil 210, bekleme 0.50 sn, mühimmat: ok
- **Uzun Yay**: hasar 11, menzil 330, bekleme 0.95 sn, mühimmat: ok
- **Hafif Arbalet**: hasar 12, menzil 280, bekleme 1.05 sn, mühimmat: cıvata
- **Ağır Arbalet**: hasar 24, menzil 360, bekleme 1.90 sn, mühimmat: cıvata
- **Mekanik Fırlatıcı**: hasar 7, menzil 260, bekleme 0.32 sn, mühimmat: cıvata
- Eski: Ahşap Yay, Kompozit Yay, Çelik Arbalet, Kristal Asa, Yıldız Asası (korundu).
- **Fırlatma Bıçağı** (fırlatılır, yığın; isabette %60 yerden geri alınır): hasar 7, menzil 220
- **Fırlatma Baltası** (fırlatılır, yığın; isabette %60 yerden geri alınır): hasar 13, menzil 180

## Mühimmat (sınırlı, üretilir)

| Mühimmat | Grup | Hasar | Menzil | Tür | Etki | Zırh delme |
|---|---|---|---|---|---|---|
| Ok | ok | ×1.00 | ×1.00 | silahınki | — | %0 |
| Delici Ok | ok | ×1.00 | ×1.10 | Delici | — | %60 |
| Ağır Ok | ok | ×1.45 | ×0.80 | Ezici | Sersemleme | %20 |
| Ateş Oku | ok | ×1.10 | ×1.00 | Ateş | Yanma | %0 |
| Buz Oku | ok | ×1.05 | ×1.00 | Buz | Yavaşlama | %0 |
| Zehirli Ok | ok | ×0.90 | ×1.00 | Doğa | Zehirlenme | %0 |
| Yıldırım Oku | ok | ×1.05 | ×1.00 | Yıldırım | Elektrik Çarpması | %0 |
| Kristal Ok | ok | ×1.35 | ×1.15 | Kristal | — | %40 |
| Rünlü Ok | ok | ×1.50 | ×1.20 | Işık | Körlük | %30 |
| Cıvata | cıvata | ×1.00 | ×1.00 | silahınki | — | %0 |
| Delici Cıvata | cıvata | ×1.00 | ×1.10 | Delici | — | %70 |
| Ateş Cıvatası | cıvata | ×1.10 | ×1.00 | Ateş | Yanma | %0 |
| Buz Cıvatası | cıvata | ×1.05 | ×1.00 | Buz | Donma | %0 |

Mobilde yay/arbalet elindeyken **Kullan** mühimmat türünü değiştirir.

## Saldırı biçimleri
- Normal saldırı (Vur/Topla), **Güçlü saldırı** (Güçlü düğmesi: 20 dayanıklılık, 3 sn bekleme, silahın özel yeteneği), **şarjlı atış** (yay), **seri saldırı** (çift hançer), **kritik / karşı saldırı** (kusursuz savunmadan sonra 1.2 sn: ×1.5 ve kesin kritik), **hedef seçimi** (Hedef düğmesi), saldırı yönü (kilitli hedefe döner), menzil ve bekleme süresi.

| Özel yetenek | Etki |
|---|---|
| Geniş Savuruş | Öndeki yaydaki bütün düşmanlara ×1.6 hasar. |
| Seri Saldırı | 4 hızlı vuruş (×0.6), kanama. |
| Zırh Parçalama | ×1.8 hasar; hedefin zırhı 8 sn yarıya iner. |
| Hamle | İleri atılıp ×1.7 hasar; uzun erişim. |
| Sersemletme | ×1.5 hasar, kesin sersemletme. |
| Karşılık | Karşı saldırı penceresinde ×2.2, değilse ×1.6 ve kısa geri itme. |
| Sırttan Bıçak | Seni fark etmemiş hedefe ×2.5, diğerlerine ×1.5. |
| Şarjlı Atış | ×2 hasar, %30 daha uzun menzil, hedeften geçer. |
| Delici Atış | Cıvata 3 hedeften geçer, zırhı yok sayar. |
| Enerji Yelpazesi | Üç enerji topu yelpaze biçiminde. |
| Element Patlaması | ×1.6 hasar, silahın etkisi kesin uygulanır. |

## Kullanım gereksinimleri
Ağır kılıç ve çift elli balta: Ağır Silahlar 2; çift hançer: Hafif Silahlar 2; uzun mızrak: Yakın Dövüş 2; ağır arbalet ve mekanik fırlatıcı: Uzak Dövüş 3; Yıldız silahlar: 4. Karşılanmazsa -%25 hasar (silah yine kullanılır).

## Kalite ve geliştirme
Kalite: Sıradan, Yaygın, Nadir, Destansı, Efsanevi, **Benzersiz** (yalnız boss). Kalite yükseltme Savaş penceresinde (Kristal Masa yakınında; malzeme + arıtılmış kristal + antik sikke). Seviye geliştirmede oyuncu sunulan niteliklerden birini seçer (v0.3.0, korundu). Rünler: RUNE ve DEFENSE belgeleri.

