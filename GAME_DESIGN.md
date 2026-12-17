# Oyun Tasarımı — v0.5.0

> **v1.1.0 savaş tasarımı: WEAPON_SYSTEM.md, COMBAT_SYSTEM.md, DEFENSE_SYSTEM.md, MAGIC_SYSTEM.md, ARMOR_SYSTEM.md.**

## Dünya (v0.1.0): sonsuz, seed tabanlı
Yeni dünyalar teorik olarak sonsuzdur. Ayarlar: Infinite · Natural · Regional · Balanced.
- Seed: boş bırakılırsa rastgele, sayı ya da kelime girilebilir (kelime deterministik olarak sayıya çevrilir). Seed duraklatma menüsünde görünür. Aynı seed + aynı üretim sürümü = aynı arazi, biyom, nehir/göl, kaynak ve başlangıç noktası.
- Arazi: kıta ölçeği (240 karo) + yerel (34 karo) yükseklik → okyanus/büyük göl, sığ kıyı, sahil, düzlük, orman, tepe (kayalık), geçilmez dağ zirvesi. Nehirler sırt gürültüsünün orta çizgisinde akar, alçak yerlerde genişler, dağlara çıkmaz, kıyıları kumludur. Yerel çukurlar iç göl olur.
- Kaynaklar araziye bağlıdır: ormanda ağaç/mantar yoğun, kayalıkta kaya/büyük kaya/çakıl, çayırda ot ve çalı, sahilde çakıl.
- Başlangıç: (0,0) çevresinde 9 karo içinde su, 12 karo içinde orman olan, 6 karo içinde dağ bulunmayan, çevresinin çoğu kara olan bir çimen/orman karosu. Çevresi 2 karo açık; kurtlar 650 px'ten yakına doğmaz.
- Biyomlar: 12 ana + 12 özel biyom kayıtlıdır (sıcaklık, nem, yükseklik merkezleri ve nadirlik ağırlığı). Özel biyomlar yalnızca "nadirlik" gürültüsünün yüksek olduğu bölgelerde aday olur (dünyanın ~%7'si). Bu sürümde yalnızca Yeşil Orman uygulanmıştır; diğer biyom bölgeleri Yeşil Orman'ın uygun alt bölgesi olarak üretilir.
- Canlılar oyuncu çevresinde (12–32 karo halkasında) doğar, 1800 px'ten uzaklaşanlar kaldırılır.
- Eski (v0.0.x) kayıtlar kendi 160×160 dünyalarında aynen açılır.

### Eski sonlu dünya (v0.0.x, gen 1)
160×160 karo (5120×5120 px). Değer gürültüsü (fBm) ile yükseklik + nem haritası:
derin su, sığ su (göletler), kum (kıyı), çayır, orman zemini, kayalık. Dünya kenarı doğal göl kıyısına dönüşür.
Doğal nesneler: ağaç, kaya, meyveli çalı, uzun ot, mantar. Başlangıç noktası çimen/orman karosunda, 9 karo içinde su ve 12 karo içinde orman olacak şekilde seçilir; çevresi açık tutulur, kurtlar 650 px'ten yakına doğmaz.

## Karakter
8 yönlü hareket (çapraz hız normalize), 4 yönlü animasyonlu sprite, kamera oyuncuyu ortalar.
Değerler: Sağlık 100, Açlık 100, Susuzluk 100.

## Hayatta kalma dengesi
| Değer | Hız |
|---|---|
| Açlık | ~16 dk'da 100 → 0 |
| Susuzluk | ~11 dk'da 100 → 0 |
| Açlık 0 | −0.8 can/sn |
| Susuzluk 0 | −1.1 can/sn |
| İyileşme | Açlık ve susuzluk > 55 iken +0.35 can/sn |
| Su içme | Suya yakınken Etkileşim: +25 susuzluk |

## Kaynaklar (v0.0.2)
| Nesne | Elle | Uygun araçla | Verim | Yenilenme |
|---|---|---|---|---|
| Ağaç (6 can) | 6 vuruş | Balta: 2 vuruş | 4 Odun + 1 Lif (yere düşer) → kütük | Kütük 10 dk sonra ağaç olur |
| Kütük (2) | 2 | Balta: 1 | 1 Odun | Sökülen kütük geri gelmez |
| Kaya (9) | **Kazma gerekli** | Kazma: 3 | 4 Taş (yere düşer) | Yenilenmez |
| Büyük kaya (16) | **Kazma gerekli** | Kazma: 6 | 8 Taş | Yenilenmez |
| Çakıl | Elle alınır | — | 1 Taş | 10 dk |
| Meyveli çalı | — | — | 3 Meyve, sonra 2 Lif | Meyve 4 dk (lifi de alınmışsa 6 dk) |
| Uzun ot | — | — | 2 Lif | 5 dk |
| Mantar | — | — | 1 Mantar | 7 dk |

- Yanlış araç: ağaçta elle aynı yavaşlıkta çalışır ve aşınmaz; kayada hiç işe yaramaz.
- Dayanıklılık: Balta 60, Kazma 60, Sopa 50, Mızrak 40. Her başarılı kullanımda 1 azalır. 0 olunca araç kırık sayılır (el gücü), envanterde kalır.
- Yenilenme yalnızca karo boşsa ve oyuncu/canlı üstünde değilse olur; aksi hâlde 30 sn sonra tekrar denenir. Yapı kurulan yerde kaynak çıkmaz.
- Yerdeki eşyalar: oyuncu 80 px'e girince kendine çeker, 22 px'te envantere alır. Envanter doluysa eşya yerde bekler ve kaybolmaz. Yakındaki aynı eşyalar tek yığında birleşir. Oyuncunun bıraktığı eşya 2.5 sn geri alınmaz. Avlanan hayvanın eti de yere düşer.
- Geri bildirim: vuruşta sarsılma, hasar aldıkça koyulaşan görünüm, talaş/taş parçacıkları, zıplayarak düşen eşyalar, 14 özgün sentez ses efekti.

## Yiyecekler
Meyve +10 açlık +4 susuzluk · Mantar +14 · Zehirli mantar +4 ve zehirlenme · Çiğ et +8, −4 can ve mide riski · Pişmiş et +38.

## Canlılar
| Tür | Can | Davranış | Ganimet |
|---|---|---|---|
| Tavşan | 4 | Dolaşır, oyuncu (115 px) ve tilkiden kaçar | 1 Çiğ Et |
| Geyik | 12 | Dolaşır, oyuncu (175 px) ve kurttan kaçar | 3 Çiğ Et |
| Tilki | 8 | Tavşan avlar, oyuncu çok yaklaşınca kaçar | 1 Çiğ Et |
| Kurt | 22 | Oyuncuya saldırır (gündüz 165, gece 290 px algı), 9 hasar/1.3 sn, geyik/tavşan avlar, canı azalınca kaçar | 2 Çiğ Et |
Nüfus: 16 tavşan, 9 geyik, 5 tilki, 4 kurt (+3 kurt gece). Eksilenler oyuncudan uzakta yeniden doğar.

## Eşya kategorileri (v0.0.3)
Kaynak (odun, taş, lif) · Üretim Malzemesi (halat) · Yiyecek · İçecek (kase su) · Araç (balta, kazma) · Silah (sopa, mızrak) · Yapı Malzemesi (yerleştirilebilirler) · Diğer (ahşap kase).
Her eşyanın kimliği, adı, açıklaması, kategorisi, istif sınırı ve gerekiyorsa dayanıklılık / elde tutma / yerleştirme / tüketim etkisi alanları `game/items.py` içinde tanımlıdır.

## Envanter
24 yuva (ilk 6'sı hızlı erişim). Seç → başka yuvaya dokun = taşı/birleştir/yer değiştir. **Böl**: yığının yarısını boş yuvaya ayırır. **Sırala**: hızlı erişim hariç kategori ve ada göre sıralar, yığınları birleştirir. Bırak: yere bırakır.

## Üretim
Malzemeler üretime başlarken düşülür, ürün süre dolunca eklenir (envanter doluysa yere düşer). Kuyrukta en fazla 5 iş; iptal edilen iş malzemeyi tamamen iade eder. Üretim penceresi açıkken dünya durur ama üretim devam eder.

| Ürün | Malzeme | İstasyon | Süre |
|---|---|---|---|
| Halat | 3 lif | El | 1 sn |
| Basit Balta | 3 odun, 2 taş, 2 lif | El | 2 sn |
| Basit Kazma | 3 odun, 3 taş, 2 lif | El | 2 sn |
| Ahşap Sopa | 4 odun | El | 1.5 sn |
| Kamp Ateşi | 5 odun, 4 taş | El | 2 sn |
| Çalışma Tezgâhı | 10 odun, 2 taş, 1 halat | El | 3 sn |
| Ahşap Zemin ×2 | 2 odun | El | 1 sn |
| Ahşap Mızrak | 3 odun, 1 taş, 1 halat | Tezgâh | 2.5 sn |
| Ahşap Duvar ×2 | 5 odun | Tezgâh | 1.5 sn |
| Basit Kapı | 5 odun, 1 halat | Tezgâh | 2 sn |
| Sandık | 8 odun, 1 halat | Tezgâh | 3 sn |
| Ahşap Kase | 2 odun | Tezgâh | 1.5 sn |

Tezgâh tarifleri için oyuncu 2.5 karo içinde bir çalışma tezgâhında olmalı. Tezgâha Etkileşim yapmak üretim penceresini açar. Ahşap kase suya yakınken Kullan ile doldurulur; Kase Su içilince (+30 susuzluk) kase geri kalır.

## İnşa modu (v0.0.4)
"İnşa" butonu (masaüstü: B) inşa çubuğunu açar; hızlı erişim çubuğunun yerini alır.
- Parça seçimi: Zemin, Duvar, Kapı, Çatı, Yatak, Masa, Sandalye, Raf, Sandık, Fener, Kamp Ateşi, Tezgâh.
- Hedef karo: varsayılan olarak oyuncunun önü; **dünyaya dokunarak** 4.5 karo içinde istenen karo seçilir.
- Önizleme: uygun → yeşil, uygun değil → kırmızı ve sebebi ("Burası uygun değil" / "Malzeme yetersiz").
- Maliyet: envanterde hazır parça varsa o kullanılır; yoksa tarifin parça başına malzemesi doğrudan düşülür (inşa sahada yapılır, tezgâh gerekmez).
- Engeller: su, başka yapı, ağaç/kaya gibi engelleyici kaynaklar, oyuncu ve canlıların üstü.
- Döndür (R): duvar, kapı ve yatak 0°/90°. Duvar ve kapılar komşularına göre otomatik birleşir (köşe, kenar, T); tek başına duran parçada seçilen yön kullanılır.
- Kaldırma modu: hedef yapı kırmızı çerçeveyle gösterilir, "Kaldır" ile onaylanır. Parçanın kendisi iade edilir (nesne silindiği için iki kez iade imkânsız). Sandık/raf içeriği yere dökülür. Doğal nesneler kaldırılamaz.
- Katmanlar: zemin, nesne (duvar/kapı/mobilya) ve çatı aynı karoda bir arada bulunabilir. Kaldırmada önce nesne, sonra çatı, sonra zemin seçilir.
- Zeminler komşusu olan kenarlarda çerçeve çizmez, kesintisiz birleşir. Çatı, oyuncu çatı altındayken 8 karo çevresinde saydamlaşır.

## Mobilyalar
| Parça | Malzeme (tezgâh) | İşlev |
|---|---|---|
| Ahşap Çatı ×2 | 4 odun, 2 lif | Barınak kontrolü için örtü |
| Yatak | 6 odun, 6 lif, 1 halat | Etkileşim = doğma noktası; gece ise uyu → 06:30'a geç (yakında kurt varsa uyunmaz; açlık/susuzluk %40 hızla düşer, +30 can) |
| Masa | 6 odun | 1.6 karo içinde yenen yemek %25 daha doyurucu |
| Sandalye | 4 odun | Otur: iyileşme ×3; hareket edince kalkılır |
| Raf | 5 odun, 1 halat | 4 yuvalık depolama |
| Fener Direği | 3 odun, 2 taş, 2 lif | Yakıtsız sabit ışık (170 px) |
| Sandık | 8 odun, 1 halat | 12 yuvalık depolama |

## Kamp ateşi ve barınak
Kamp ateşine Etkileşim menü açar: Odun Ekle (+90 sn, en fazla 600), Çiğ Et Pişir, Söndür. Yanan ateşin 3 karo yakınında "Isınıyor": +0.3 can/sn ek iyileşme (v0.0.5'te vücut sıcaklığına bağlanacak).
Barınak kontrolü (saniyede bir): oyuncunun alanı duvar/kapalı kapılarla çevriliyse (en fazla 150 karo, taşma dolgusu) "kapalı"; ayrıca alanın en az %60'ı çatılıysa "Barınakta". Açık kapı alanı açar. Su kenarı kapalı alan sayılmaz.

## Sağlık sistemi (v0.0.5)
Göstergeler: Sağlık, Açlık, Susuzluk, **Enerji**, **Vücut sıcaklığı**. Altında aktif durumlar listelenir; dokununca (masaüstü: H) Sağlık Durumu paneli açılır (değerler, her durumun sebebi, kalan süresi ve tedavisi). Hasar alınca oyuncunun üstünde kırmızı "−9 Kurt saldırısı" gibi kaynağı gösteren yazı çıkar.

### Enerji
Vuruş/toplama 2, kazma 3, saldırı 2.5 enerji harcar; yürürken azalır. Dururken 4/sn, yürürken 1.5/sn, otururken ×3 dolar; uyku tam doldurur. Enerji < 15: "Yorgun" (hız −%15, vuruş aralığı ×1.5).

### Beslenme
Her yiyeceğin besin değeri var: meyve 6, mantar 8, çiğ et 5, pişmiş et 25. Beslenme 30 dakikada 100'den 0'a iner. < 20: "Yetersiz Beslenme" (azami can 80, iyileşme yarıya iner, enerji en fazla 70).

### Su
Göl suyu ve kase su kaynatılmadan içilirse **mide riski** artar (göl +12, kase +20, çiğ et +25). Risk zamanla azalır (−0.08/sn); 60'a ulaşırsa Mide Rahatsızlığı başlar. Kamp ateşinde kase su **kaynatılır** → Kaynamış Su güvenlidir. (Su kaynağı kalitesi `contam` alanıyla tanımlı; kirli kaynaklar ileride bu alanla eklenir.)

### Vücut sıcaklığı
Ortam sıcaklığı: gündüz 22°C, gece 7°C; yağmurda (çatısızsa) −5; suya yakın −1; barınakta +6; yanan ateşin 3 karo yakınında +16; ıslaklık %100'de −6. Vücut ısısı ortama göre 33–39.5°C arasında yavaşça değişir.
- < 35.6 "Üşüyor": enerji yenilenmesi ×0.6, −0.1 can/sn · < 34.6 "Hipotermi": −0.6 can/sn, hız −%15
- > 38.3 "Aşırı Sıcak": susuzluk ×1.5
- 90 sn boyunca < 35.8 kalmak → Soğuk Algınlığı. Kuru bir gecede açıkta üşünmez; ıslak + gece üşütür.
- **Yağmur** seed'e bağlı, her gün en fazla bir yağış (~%45 gün). Çatısız alanda ıslanırsın; çatı altında ve ateş başında kurursun.

### Hastalıklar
| Hastalık | Sebep | Etki | Tedavi |
|---|---|---|---|
| Soğuk Algınlığı | 90 sn üşümek | İyileşme yok, enerji ×0.5; ısınınca 4 dk'da geçer | Bitkisel İyileştirici |
| Enfeksiyon | Enfekte yara 60 sn tedavisiz | −0.12 can/sn, iyileşme yok | Temel İlaç |
| Mide Rahatsızlığı | Mide riski 60 | Açlık/susuzluk ×1.6, −0.04 can/sn, 3 dk | Bitkisel İyileştirici |
| Zehirlenme | Zehirli mantar (kırmızı benekli; mantarların ~%25'i) | −0.45 can/sn, 45 sn | Panzehir |

### Yaralanmalar
| Yara | Sebep | Etki | Tedavi |
|---|---|---|---|
| Kesik | Her kurt ısırığı | Kanama −0.12 can/sn; 2 dk sarılmazsa Enfekte Yara | Bandaj (kanamayı durdurur) |
| Ezilme | Enerji < 30 iken kurt ısırığı; yorgunken büyük kaya kırmak | Hız −%20, 2 dk | Bandaj süreyi yarıya indirir |
| Hafif Travma | 5 sn içinde ≥ 15 hasar | Vuruş aralığı ×1.4, 90 sn | Dinlenmek (otururken ×3, uykuda ×1.5) |
| Enfekte Yara | Sarılmamış kesik | İyileşme yok, −0.05 can/sn | Temel İlaç |
Yanlış tedavi işe yaramaz ve eşya harcanmaz ("şu anki durumuna iyi gelmez").

### Tedavi eşyaları
| Eşya | Malzeme | İstasyon |
|---|---|---|
| Basit Bandaj | 4 lif | El |
| Bitkisel İyileştirici (+10 can) | 3 meyve, 1 mantar, 1 lif | El |
| Temel İlaç (+15 can) | 1 bitkisel iyileştirici, 2 mantar, 1 halat | Tezgâh |
| Panzehir | 4 meyve, 1 taş, 2 lif | Tezgâh |

### Dinlenme
Sandalye: iyileşme ve enerji ×3, travma 3 kat hızlı geçer. Yatak: kapalı + çatılı barınakta 06:30'a kadar uyunur; **barınaksız uyku 03:00'te soğuktan uyanmayla biter** (vücut 35.4°C, +10 can). Uykuda açlık/susuzluk %40 hızla devam eder, yaralar 1.5 kat hızlı iyileşir. Yakında kurt varsa uyunamaz.

## Gece-gündüz
Bir gün 12 dk. 06:00–17:00 aydınlık, 17:00–20:24 kararır, gece en karanlık %82. Kamp ateşi 230 px ışık yayar, oyuncunun etrafında küçük bir görüş halkası vardır. Gece kurt sayısı ve algı mesafesi artar.

## Ölüm
Infinite Survival: başlangıç noktasında 70 can ile doğ, 5 sn dokunulmazlık; envanter ve dünya korunur.

## Kontroller
Sol yarı: sanal joystick (dokunulan yerde belirir). Sağ: Vur/Topla (basılı tutulabilir), Kullan, Çanta, Üret, İnşa. Alt orta: 6 yuvalık hızlı erişim. Sağ üst: duraklat. Android geri tuşu = duraklat/pencereyi kapat.
Masaüstü: WASD, E/Space, F, 1–6, I, C, B (inşa), R (döndür), Enter (onay), Esc.

## Yeraltı ve madencilik (v0.2.0)
| Katman | Ad | Başlıca kaynaklar | Tehlikeler |
|---|---|---|---|
| 1 | Yüzey Altı | Bakır, Kalay, Kömür, Demir | Az; örümcek nadir |
| 2 | Sığ Madenler | Demir, Kömür, Gümüş, Altın | Gaz, çatlak zemin |
| 3 | Derin Mağaralar | Gümüş, Altın, Ametist, değerli taşlar, Obsidyen | Gaz, çökme, derin su, lav, derinlik gezgini |
| 4 | Antik Yeraltı | Altın, Elmas, değerli taşlar | Gizli odalar, güçlü canlılar |
| 5 | Özel Derinlik | Elmas, değerli taşlar, Yıldız Taşı | Kristal/Donmuş Mağaralar |
Yüzey biyomu altındaki dağılımı etkiler: çöl → altın, volkanik → yakut/obsidyen/elmas, karlı → gümüş/safir.

## Üretim, ekipman ve savaş (v0.3.0)
12 istasyon; alaşımlar; 8 silah türü; 5 zırh parçası, kalkan ve aksesuarlar; nadirlik; geliştirme (3 nitelikten biri) ve tamir; 9 iksir; tuzaklar ve mekanik kapı; 3 boss. Ayrıntılar CHANGELOG'da.

## Oyun modları ve dünya oluşturma (v0.6.0)
- **Sonsuz Hayatta Kalma:** ölünce yatak/başlangıçta yeniden doğulur, dünya korunur. **Acımasız:** kalıcı ölüm;
  açlık ×1,25, susuzluk ×1,2, düşman hasarı ×1,3, düşman canı ×1,2, sıcaklık/tehlike/boss ×1,2. Ölünce dünya
  silinir, koşu (gün, ölüm nedeni, seed) arşive yazılır; Oyun Bitti penceresinde en iyi koşu ve **Yeni Koşu**.
  **Barışçıl:** düşman yok, ihtiyaçlar yavaş. **Kıyamet:** güvenli / tehlikeli / ölümcül bölgeler (başlangıç
  55 karo güvenli), kurumuş ağaçlar, kül yığınları, ganimet sandıkları, terk edilmiş köyler (NPC yok, sandıklar).
  **Yaratıcı:** ölümsüzlük, sınırsız kaynak, düzenleme araçları. Kullanıcının istediği **Özelleştirilmiş Dünya**
  ayrıca seçilebilir kalır (beş temel modun yanına altıncı seçenek).
- **Seed:** elle yazılır, rastgele üretilir, **paylaşım kodu** (`WF-...`: seed + mod + ayarlar) kopyalanır ve
  yapıştırılınca uygulanır. Sayısal seed 0…2³¹−2'ye sıkıştırılır, en fazla 64 karakter.
- **Başlangıç biyomu:** tek, birden çok (rastgele biri seçilir) ya da rastgele; tehlike seviyesi 3'ün üstündeki
  biyomlar başlangıçta önerilmez. Kayıt seed, gerçek başlangıç biyomu ve karosu, üretim sürümü, mod ve ayarları tutar.
- **Ayar kategorileri:** Temel, Dünya Üretimi (nadir biyom, yapı, özel alan sıklığı, zengin kaynak), Dünya Kuralları
  (canlı, hava sıklığı, mevsim, gün döngüsü, zaman hızı, bosslar), Zorluk (sıcaklık, tehlike, boss zorluğu). Her mod
  yalnızca kendine uygun ayarları gösterir.
- **Mod değişimi:** Acımasız'a ya da Acımasız'dan, Kıyamet'e ya da Kıyamet'ten ve Yaratıcı'dan diğer modlara geçiş
  kapalıdır; Yaratıcı'ya geçiş uyarıyla açıktır.

## v1.0.0 eklemeleri
- **Genetik:** hayvanlarda boyut, hız, dayanıklılık, ürün verimi, soğuğa/sıcağa uyum (0,70–1,35). Yavru iki
  ebeveynin ortalamasını alır, küçük sapma olur, %4 nadir değişim; renk varyantı ebeveynlerden birinden geçer.
  Evcil hayvan penceresinde "Özellikler" satırında görünür. Bitkilerde her ürünün bir **tohum soyu** var (büyüme,
  miktar, boyut, hastalık/kuraklık/soğuk dayanımı); hasat edilen bitki soya geçer, zor koşulda yetişen bitki o
  dayanımı biraz artırır.
- **Evcil hayvan aksesuarları:** Tasma (sadakat yavaş düşer, 30'un altına inmez), Kayış (uzaklaşınca yanına gelir),
  Koşum (+2 çanta yuvası, binekte %8 hız), Heybe (binekler, +4 yuva), Fular (süs). Evcil Hayvanlar > Aksesuar.
- **Yeraltı:** Mantar Mağaraları (katman 2–4, mantar ormanı altında sık), terk edilmiş maden koridorları
  (katman 2–3: raylar, destekler, sonunda sandık), su baskını (gölün yanındaki duvar kazılınca uyarı, 3,5 sn
  sonra su yayılır). Eski kayıtlarda keşfedilmiş mağaralar değişmez.
- **Orman yangını:** fırtınada/kuraklıkta yıldırım ağacı tutuşturabilir, yangın komşu ağaçlara sıçrar (en çok 14),
  yağmur ve su kasesi söndürür; yanan ağaç kurur, 3–5 gün sonra yeniden yeşerir.
- **Odun türleri:** çam (karlı ormanlar), palmiye (vaha/sahil), tropik, bataklık, akçaağaç (sonbahar), huş; meşe ve
  kayın "Odun" verir. Odun bir grup malzemesidir: bütün türler Odun yerine geçer. Türe özel tarifler: Çam Meşalesi
  (5 meşale), Palmiye Salı (daha ucuz), Tropik Kano (daha az demir).
- **İki oyuncu:** haritada ikinci oyuncu, ortak işaretler, eşya verme, iyileştirme/ayağa kaldırma, birlikte
  katman geçişi, misafirin kişisel istatistikleri.

## Yaratıcı Mod (v0.6.0)
- Sol kenardaki Yaratıcı düğmesi menüyü açar: **Envanter** (Bloklar, İnşa, Mobilya ve Dekor, Araçlar, Silahlar,
  Zırhlar, Kaynaklar, Mineraller, Bitkiler, Tarım Ürünleri, Yiyecekler, İksirler, Su Araçları, Özel, Canlılar,
  Binekler, NPC'ler, Doğa Nesneleri, Hazır Yapılar; kategoriler eşya/canlı/meslek verisinden otomatik), arama,
  önizleme, 1 adet ya da yığın alma (önce hızlı erişime).
- **Araçlar:** Yerleştir, Sil, Alan Doldur, Alan Temizle (yarıçap 4+ onay ister), Yükselt, Alçalt, Düzleştir,
  Boya, Biyom Değiştir, Su Ekle, Su Kaldır, Bitki Yerleştir, Taşı, Kopyala. Yarıçap 0–6. Araç seçiliyken dünyaya
  dokunmak ya da Vur tuşu aracı uygular; üstteki çubukta yarıçap, Geri Al, Yinele, Bitir.
- **Geri al / yinele:** son 60 işlem (toplam 30.000 değişiklik sınırı).
- **Zaman:** Sabah, Öğlen, Akşam, Gece, Durdur, Normal. **Hava:** Açık, Bulutlu, Yağmur, Fırtına, Sis, Kar,
  Kum Fırtınası, Kül Yağmuru, Spor Bulutu, Doğal Akış.
- **Canlılar ve NPC'ler:** envanterden yerleştir; yakındakileri evcilleştir, yanına getir, kaldır; NPC mesleğini
  değiştir. NPC'ler en yakın köye bağlanır ve köy yapay zekâsını kullanır.
- **Uçuş:** engellerin ve suyun üstünden 2,2 kat hızla geçiş.

## Arayüz (v0.3.1)
- Ana menü: Giriş, Çok Oyunculu (Beta), Ayarlar, Oyun Hakkında. Giriş: dünya adı, seed, mod seçimi, kayıtlı dünyalar.
- HUD: sol üstte kalp/açlık/su/enerji satırları ve sıcaklık; sağ üstte Ekipman, Günlük ve Duraklat, gün/saat plakası, yuvarlak mini harita ve koordinatlar; altta D-pad, İnşa Et, hızlı erişim, Çanta; sağ altta Vur/Topla, Kullan, Üret, Savun ve Kaçın.
- Tuşların yeri ve boyutu oyuncu tarafından düzenlenebilir.

## Çok oyunculu (v0.3.1 Beta)
Mevcut beş moda eklenen bir bağlantı özelliği (oyun modu değil). İki oyuncu, Host yetkili. Sonsuz, Barışçıl ve Yaratıcı'da açık; Acımasız ve Kıyamet'te kapalı. Ayrıntılar `docs/MULTIPLAYER_SYSTEM.md` belgesinde.


## Canlı dünyası, evcil hayvanlar, NPC'ler ve köyler (v0.4.0)
- Her biyomun kendi canlıları var; canlılar beslenir, su içer, uyur, sürüyle gezer, saklanır, yavrularını korur.
  Yırtıcılar açken avlanır, av leş bırakır, leşçiller temizler. Aşırı avlanan bölge bir süre boşalır.
- Bazı canlılar evcilleşir (tilki, kurt yavrusu, tavşan, yaban domuzu, dağ keçisi, papağan, karga, kirpi, at, deve,
  kartal, kurmalı böcek), bazıları yalnızca güvenir (geyik, ayı, maymun). Evcil hayvanlar eşlik eder, savunur, taşır,
  arar; at ve deveye binilir.
- Köylerde meslek sahibi NPC'ler yaşar; konuşulur, ticaret yapılır (Sikke), görev alınır. Oyuncunun katkısıyla köy
  büyür. Kül Gezginleri ve Işık Halkı özel biyom topluluklarıdır.
- Kurallar ve sayılar: `docs/V040_SYSTEMS.md`.


## Tarım, balıkçılık, mevsimler ve yaşam (v0.5.0)
Kurallar, sayılar ve veri yapıları: `docs/V050_SYSTEMS.md`. Kısaca:
- **Mevsimler:** her biri 5 gün sürer. İklime göre sıcaklık ve arazi rengi değişir. Hava olayları ve dünya
  etkinlikleri gün ve biyomdan belirlenimci seçilir.
- **Tarım:** sürülmüş tarla (zemin nesnesi) gerekir. Bitkinin mevsimi ve iklimi uygun olmalı. Su ve gübre büyümeyi
  etkiler, hastalık budamayla iyileşir. Hasat eylem tuşuyla ya da orakla yapılır.
- **Hayvancılık:** v0.4.0 evcilleştirme sistemi üzerine kurulu. Evcil ve tok çiftlik hayvanı bekleme süresiyle ürün verir.
- **Balıkçılık:** ortam, mevsim, saat ve yem tabloyu belirler. Vurma anında zamanında çekmek gerekir.
- **Yemek:** istasyon tarifleri. Etkiler iksirlerle aynı `buffs` sistemini kullanır.
- **Keşif:** kazı alanları, eserler, müze sergileri. Günlük kitaplarında kilometre taşı ödülleri var.
- **Yaşam:** kamp seti, ev konforu (ısınma ve uyku bonusu), sal/tekne.
- **Karakter görünümü:** gri tonlu katmanlar renkle boyanır. Kilitli görünümler başarımlarla ya da kıyafet
  üretilerek açılır.
- **İlerleme:** 36 başarım ve 26 istatistik.
