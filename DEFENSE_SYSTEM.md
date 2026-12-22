# Savunma Sistemi (v1.1.0)

## Kalkanlar (`arms.py`)
Mevcut: Tahta, Bronz, Çelik, Kristal. Yeni: Deri Destekli, Bakır, Demir, Gümüş, Altın, Obsidyen, Rünlü, Alev, Buz,
Fırtına (element), Çöl, Sarmaşık (bölge). Benzersiz: Taşkalp. Her kalkanda savunma, dayanıklılık, ağırlık, blok
kapasitesi (`guard`), hasar azaltma (`block`) ve özel yetenek (kalkan darbesi, yansıtma, hafif blok, topraklama,
karanlığa karşı, mana, dikenler, rün gücü, yakma, yavaşlatma, çarpma).

## Aktif savunma (`fight.py`)
| Hareket | Kural |
|---|---|
| Bloklama | Kalkanla basılı tut. Azaltılan hasar blok kapasitesinden düşer; kapasite biterse kalkan savunması kırılır, 0.8 sn sersemlersin, 2 sn blok yok. Kapasite blok yokken 22/sn dolar |
| Zamanlamalı blok / Kusursuz savunma | Blok tuşuna bastıktan sonraki 0.22 sn içinde gelen saldırı hiç hasar vermez, saldırgan sersemler, 1.2 sn karşı saldırı penceresi açılır |
| Savuşturma | Silah ya da kalkanla 0.18 sn pencere, 1.2 sn bekleme, 10 enerji |
| Geri itme | Kalkan darbesi: önündekileri iter, sersemletir (3 sn bekleme, 14 enerji) |
| Kaçınma | Mevcut kaçınma (18 enerji) korunur |
| Kısa mesafeli sıyrılma | 52 px, 0.14 sn dokunulmazlık, 9 enerji |
| Yuvarlanma | 128 px, 0.42 sn dokunulmazlık, 24 enerji |
| Karşı saldırı | Kusursuz savunma/savuşturma sonrası kesin kritik, x1.3 |
Gelen hasar sırası: dokunulmazlık → çevresel → kusursuz savunma/savuşturma → büyü kalkanı → blok → direnç/savunma →
durum çarpanları → gelen etki → zırh özel özellikleri (dikenler, ikinci nefes).

## Planlanan / doğrulanmadı
Dokunmatik zamanlama penceresinin gerçek cihazda ayarı (0.22 sn) test aşamasında doğrulanacak.
