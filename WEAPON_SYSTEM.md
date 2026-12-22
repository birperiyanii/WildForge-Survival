# Silah Sistemi (v1.1.0)

Kod: `game/v110/arms.py` (veri), `game/v110/fight.py` (saldırı kuralları). Mevcut v0.3.0 silahları korunur; hepsine
yeni alanlar eklenir (ağırlık, kritik çarpanı, seri saldırı, özel saldırı, sınıf).

## Uygulandı
| Alan | Açıklama |
|---|---|
| Hasar, saldırı hızı, erişim/menzil, kritik ihtimali, kritik çarpanı | Her silahta; kalite, seviye nitelikleri, rünler, element ve uzmanlıkla değişir |
| Dayanıklılık, ağırlık | Ağırlık saldırı enerjisini ve (sınır aşılırsa) hareketi etkiler |
| Kullanım gereksinimi | `req` = karakter seviyesi (v1.0.0.3.4 yetenek seviyesi). Karşılanmazsa %60 hasar, %20 yavaş |
| Özel saldırı | 14 özel saldırı (Kılıç Fırtınası, Kalkan Kırma, Sırttan Bıçak, Delici Hamle, Yer Sarsma, Yarma, Hançer Yağmuru, Sendeletme, Ok Yağmuru, Delici Atış, Gizem Patlaması, Üçlü Atış, Dönen Atış, Element Akını); bekleme süresi ve enerji/mana |
| Geliştirilebilir özellikler | `gear.py`: seviye, malzeme, element, yuva, özel özellik, kalite |

### Yakın dövüş (yeni türler × 5 malzeme: bronz, çelik, gümüş, kristal, yıldız)
Ağır Kılıç, Çift Hançer (vuruş başına 2 darbe), El Baltası, Çift Elli Balta, Uzun Mızrak, Hafif Çekiç. Mevcut: Kılıç,
Savaş Baltası, Hançer, Mızrak, Savaş Çekici. Bölge silahları: Çöl Palası, Ayaz Kargısı, Orman Palası, Volkan Gürzü,
Bataklık Zıpkını. Kristal: Prizma Kılıcı (+ kristal malzemeli bütün türler). Rünlü: Rünlü Kılıç, Rünlü Mızrak.
Davranışlar: hançer hızlı/kısa, ağır kılıç yavaş/güçlü, mızrak uzun erişim, çekiç zırh deler ve geri iter, balta
kalkan kırar (`sunder`).

### Uzak dövüş
Kısa Yay, Uzun Yay, (Kompozit Yay mevcut), Hafif Arbalet, Ağır Arbalet, Mekanik Fırlatıcı, Fırlatma Bıçağı, Fırlatma
Baltası (yerden %65 geri alınır), Rün Değneği ve Element Yayı (büyülü menzilli).
Mühimmat (sınırlı, üretilir): Ok, Delici Ok, Ağır Ok, Ateş/Buz/Zehirli/Fırtına/Diken Oku, Kristal Ok, Rünlü Ok,
Obsidyen Ok (volkanik), Ayaz Oku (karlı), Cıvata, Delici Cıvata, Buz Cıvatası, Ateş Cıvatası. Patlayıcı mühimmat yok.
Seçili mühimmat `set_ammo`; yoksa ailedeki ilk mevcut olan kullanılır.

### Kullanım mekanikleri
Normal saldırı · seri saldırı (0.9 sn pencere, silaha özgü çarpan dizisi) · güçlü saldırı (basılı tut ≥0.35 sn) ·
şarjlı saldırı (≥1.0 sn, alan vuruşu; yayda çekme süresine göre şarj) · kritik · karşı saldırı (kusursuz savunma
sonrası kesin kritik) · özel yetenek · hedef seçimi (`target_cycle`, kilitlenen hedefe dönülür) · saldırı yönü ·
menzil kontrolü · saldırı bekleme süresi.

## Planlanan / doğrulanmadı
- Silah başına ayrı saldırı animasyonları: kod `attack_anim` ve özel saldırı adlarını gösterir; tür başına yeni
  animasyon karesi çizilmedi.
- Kivy arayüzünde gerçek cihaz testi (v1.0.0.3.5 test aşaması).
