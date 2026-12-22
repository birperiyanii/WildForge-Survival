# Savaş Sistemi (v1.1.0)

## Hasar ve direnç (`game/v110/elements.py`)
Türler: Fiziksel, Kesici, Delici, Ezici, Ateş, Buz, Yıldırım, Su, Doğa, Işık, Karanlık, Kristal (eski "enerji" =
kristal). Dirençler: fiziksel, ateş, buz, yıldırım, su, doğa, ışık, karanlık, kristal.
- Direnç -%50 (zayıflık) ile +%75 arasıdır; ekipman+rün+set+iksir toplamı en çok %60 (`RES_GEAR_CAP`).
- Fiziksel parça önce düz zırhtan (zırh delme düşer), sonra yüzde dirençten geçer; element parçası yalnızca dirençten.
- Eski çevresel dirençler sayılır: sıcak direnci ateşe, soğuk direnci buza %50 katkı.

Giden vuruş sırası (`hit_target`): düşman kaçınma/blok → körlük ıskası → parçalar → kritik → element tepkileri →
direnç → durum etkileri → can emme/mana → teslim. Gelen hasar sırası `DEFENSE_SYSTEM.md` içinde.

## Durum etkileri (`status.py`)
Yanma, Donma, Yavaşlama, Zehir Etkisi, Sersemleme, Elektrik Çarpması, Köklenme, Körlük, Zayıflama, Kanama,
Lanetlenme, Kutsanma, İyileşme, Enerji Emilimi (+ Islaklık, tepkiler için). Her etkinin süresi, gücü, birikme kuralı
(yenile / en çok 3 kat / kontrol), temizlenme yolu ve direnci vardır. Kontrol etkilerinden sonra kısa bağışıklık;
bosslarda %60 kısa. Bir varlıkta en çok 8 etki. Karşıt etkiler birbirini siler (ıslaklık yanmayı söndürür vb.).

## Element tepkileri (`combos.py`)
Islaklık+buz → Donma · ıslaklık+yıldırım → İletim (x1.5, 2 ıslak hedefe yayılır) · köklenme+ateş → Tutuşma ·
yanma/donma + buz/ateş → Isı Şoku (alan) · yanma+su → Buhar (körlük bulutu) · lanet+ışık → Arınma Patlaması ·
kutsanma+karanlık → Karşıt Enerji · element etkisi+kristal → Rezonans · donma+ezici → Parçalama.
Sınırlar: hedef başına 2.5 sn bekleme, toplam çarpan en çok x2, yayılım 2 hedef, tepki zinciri yok.

## Düşmanlar ve bosslar (`enemies.py`)
Bütün saldırgan türlere profil (direnç, etiket, blok/kaçınma şansı, karşı saldırı, element yakın saldırı, bağışıklık).
Yeni türler: Kor İfriti (ateş büyüsü, kaçar), Ayaz Ruhu (buz büyüsü), Fırtına Kertenkelesi (kıvılcım, karşı saldırı),
Diken Sürüngeni (blok, zehir), Gölge Avcısı (kaçınma + karşı saldırı, gece), Kristal Nöbetçi (blok, kristal atış),
Bataklık Hayaleti (su büyüsü, emme). Büyücüler uyarı süresiyle (0.55 sn) büyü yapar, yakına gelince uzaklaşır.
Bosslar: Taş Golem (Taş Kabuk → yalnızca ezici; Çekirdek Açık), Kraliçe Örümcek (Ağ Kozası → yalnızca ateş;
Çılgınlık zehir alanı), Kor Yılanı (Kor Zırhı yakın vuranı yakar; Erime → su direnci kırar), yeni Element Muhafızı
(ateş → buz → fırtına → gölge aşamaları; her aşamada kendi elementine bağışık, karşıtına zayıf). Aşama geçişinde
1.5 sn dokunulmazlık ve etkilerin silinmesi.

## Uzmanlaşma (`mastery.py`)
9 dal: Yakın Dövüş, Ağır Silahlar, Hafif Silahlar, Uzak Dövüş, Savunma, Kalkan, Element Büyüleri, Destek Büyüleri,
Büyülü Silah. Kullanımla deneyim, seviye başına küçük katkı (en çok 10 seviye) ve 3 kademe × 2 seçenek yetenek.
Puanlar v1.0.0.3.4 yetenek puanlarıyla ortak; bir kademede tek seçim.

## Çok oyunculu (`netsync.py`)
Bütün işlemler Host'ta doğrulanır (RPC `v_*`); hasar/ödül tek yerde hesaplanır, tekrar istekler sıra numarasıyla
elenir. Misafire mana, durum etkileri, büyü beklemeleri, blok kapasitesi ve (değişince) büyü kitabı gider.
Brutal Survival/Apocalypse çok oyunculu kısıtları değiştirilmedi.

## Performans
Mermi sözlükleri havuzda yeniden kullanılır (`_pool110`), aynı anda en çok 48 büyü nesnesi ve 8 alan; alan
sorguları tek geçişte kare mesafe ile; durum etkileri yalnızca etkisi olan varlıklarda işlenir; kuşanılan ekipman
toplamları önbelleklidir. 60 FPS ölçümü yapılmadı (cihaz testi v1.0.0.3.5 test aşamasında).
