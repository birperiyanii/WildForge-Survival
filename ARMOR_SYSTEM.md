# Zırh ve Ekipman Sistemi (v1.1.0)

Yuvalar (v1.0.0.3.4 düzeni korunur): Miğfer, Göğüslük, Eldiven, Pantolon, Bot, Kalkan, 2 Yüzük, Kolye, Bileklik,
Tılsım, Pelerin, Kemer, Broş, Aksesuar, Uyku Tulumu, Kese.

## Malzemeler
Deri, Bakır, Demir, Bronz, Çelik, Gümüş, Altın, Elmas, Zümrüt, Yakut, Safir, Ametist, Obsidyen, Kristal, Yıldıztaşı,
Fırtına, Gelgit ve bölge kaynakları (Çöl Göçebesi, Kutup, Orman, Kor Pulu). Yeni 17 set × 5 parça.

## Zırh sınıfları
| Sınıf | Etki |
|---|---|
| Hafif | savunma x0.75, parça başına +%1.2 hareket, +%4 enerji yenilenmesi |
| Orta | dengeli |
| Ağır | savunma x1.35, parça başına +%2.5 fiziksel direnç, +%6 sersemleme direnci, -%1.5 hareket |
| Büyücü | savunma x0.6, parça başına +6 mana, +%3 büyü gücü, +%2.5 büyü verimliliği |
| Element | bir elemente güçlü direnç |
| Kristal | savunma x1.1, kristal direnci ve büyüsü |
| Rünlü | parça başına +1 rün yuvası |
| Bölge | bölge koşullarına direnç |
Mevcut setler: deri = hafif, bronz = orta, çelik = ağır, kristal = kristal, yıldız = rünlü.
Ağırlık: kuşanılan zırh + kalkan + eldeki silah; sınır 22 (Ağır Silahlar yeteneğiyle +8). Fazlası hareketi yavaşlatır.

## Set bonusları (3 ve 5 parça)
Tam Ateş (Yakut), Buz (Safir), Fırtına, Gelgit, Zümrüt, Kristal (kristal+elmas), Hafif, Ağır, Büyücü, Rünlü, Kor Pulu
(yanmaya bağışıklık). Ekipman ekranı her setin parça sayısını, etkin kademeyi ve eksik yuvaları gösterir.

## Kalite ve geliştirme (`gear.py`)
Sıradan, İyi, Nadir, Destansı, Efsanevi, Benzersiz. Geliştirme: seviye (nitelik seçimi), malzeme yükseltmesi,
element kazandırma, kristal yerleştirme (+1 yuva), özel özellik açma (seviye 3 + Nadir), kalite yükseltme (yeni
nitelik hakkı, oyuncu seçer), dayanıklılık (nitelik ve rün), tamir. Benzersizler kalite yükseltilemez.

## Rünler (`runes.py`)
Güç, Savunma, Ateş, Buz, Yıldırım, Su, Doğa, Işık, Karanlık, Kristal, Mana, Dayanıklılık × 3 kademe. Yuva sayısı
kaliteye bağlı (1-3, kristal yerleştirme +1, en çok 4). Aynı rün bir eşyaya bir kez; silaha tek element rünü;
kuşanılan bütün eşyalarda aynı katkının toplamı sınırlı. Birleştirme 3 → 1 üst kademe. Sökme rünü geri verir
(1 arıtılmış kristal).

## Simya (`potions.py`)
Yeni: Mana, Büyük Mana, Büyük Sağlık, Mana Toniği, Dayanıklılık, Savunma (blok kapasitesi), Hız, Ateş/Buz/Yıldırım/
Karanlık/Prizma Koruma, Arındırıcı, Büyü Gücü. Denge: en çok 3 süreli etki, gruptan tek etki, sağlık ve mana için
ayrı bekleme, zehirlilik (40 sn içinde 4. iksir mide bulantısı: 10 sn iksir yok ve yavaşlama).
