# Yerleşim Halkı (NPC Toplumu) — 1.0.0.3.7 (PDF v1.2.3)

Kod: `game/v1037/settlement.py` (`_settle_arrive`, `_settle_leave`, `_settle_migration`, `NEW_PROFS`),
mevcut NPC altyapısı `game/npcs.py`, rutinler `game/village_life.py`. Arayüz: Yerleşim penceresi > **Halk**.

## Nasıl çalışır
Oyuncu yerleşimleri köy altyapısını kullanır: durum `self.vstates[sid]`'de, NPC'ler `self.npcs`'te durur.
`_settle_relayout` yerleşimin yapılarından bir köy planı (`lay`: evler, iş yerleri, meydan, kuleler) kurar;
böylece kayıt, rutin, konuşma ve ticaret köylerdeki gibi kendiliğinden çalışır. NPC'ler yalnız oyuncu yakınken
(`ACTIVE_DIST`) adım adım güncellenir; uzaktayken yalnız günlük sayımlarda yer alırlar.

## Yeni meslekler (7)
`register()` bunları `game.npcs.PROFS`'a ekler; her birinin satış, alış, takas, görev türü, sevdiği hediye,
hikâye cümlesi (`NEW_STORIES`), iş cümlesi (`NEW_WORK_LINES`) ve iş sesi (`WORK_SOUND`) var.

| Kimlik | Ad | Çalıştığı yapı | Günlük üretim (`OUTPUT`) |
|---|---|---|---|
| tailor | Terzi | Terzi Dükkânı | 4 lif → 1 kumaş |
| tanner | Derici | Deri İşleme Atölyesi | 2 post → 1 deri |
| alchemist | Simyacı | Simya Atölyesi | 1 mantar + 1 çiçek → 1 bitkisel ilaç |
| librarian | Kütüphaneci | Kütüphane | 2 Sikke |
| archaeologist | Arkeolog | (yapısı yok) | 1 antik sikke (oyuncu yerleşiminde üretmez, aşağıya bakın) |
| jeweler | Mücevherci | Mücevher Atölyesi | 1 ham ametist → 1 ametist (yoksa 3 Sikke) |
| mason | Taş Ustası | Taş İşleme Atölyesi | 4 taş → 2 taş tuğla |

Eski meslekler de üretir: çiftçi, avcı, balıkçı, demirci, marangoz, madenci, tüccar, şifacı, aşçı, zanaatkâr.
Oyuncu yerleşiminde yalnız yapı kataloğunda iş yeri olan meslekler (`JOB_OF`) üretir. Avcı, zanaatkâr ve
arkeologun iş yeri yapısı olmadığı için oyuncu yerleşiminde üretimleri sıfırdır; köy NPC'lerinde bu kısıt yoktur. Üretim için
yerleşimde o yapının kurulu olması ayrıca aranmaz.

## Göç ve yerleşme
`_settle_migration` her gün çalışır:
- **Ayrılma:** mutluluk < 30, 1'den fazla yerleşik ve (3+ gün yiyecek sıkıntısı ya da konut eksiği) varsa son
  gelen NPC ayrılır; itibar −5 (Zarar).
- **Gelme koşulları:** boş konut, mutluluk ≥ 40, yeterli yiyecek, 2. kademeden sonra güvenlik ≥ 5.
- **Olasılık:** %45, Aile Evi varsa +%20, Misafirhane varsa +%15.
- **Kim gelir:** önce boş iş yeri olan meslek (muhafız için 2, diğerleri için 1 kişi). Simyacı, kütüphaneci,
  arkeolog, mücevherci için Uzman Konutu yoksa gelme şansı düşer. Boş iş yoksa çiftçi (2 kat olasılık), avcı ya
  da zanaatkâr gelir.
- **Konut seçimi:** kapasitesi dolmamış ilk evin kapısı; ev yoksa meydanın yanı.
- Aynı evdeki karşı cinsten ilk iki kişi aile olur; diğerleriyle %40 olasılıkla arkadaşlık bağı kurulur.
- "Yeni Zanaatkâr" olayı boş konut varsa doğrudan bir zanaatkâr, terzi, taş ustası ya da marangoz getirir.

## Günlük rutin
Rutin `village_life._npc_target` ile köylerle aynıdır: 22–06 uyku (ev), 06–07 meydan, işyeri, 12–13 yemek
(aşçının yeri ya da meydan), 18–21 meydan (sosyal). Muhafızlar meydan, kuleler ve ev arasında devriye gezer.
Tehdit gecesinin akşamı (`time > 0.7`) yerleşimin `alert` değeri açılır: muhafız dışındaki herkes eve koşar.

Her gün oyuncu yerleşimindeki NPC'lerin stoku yenilenir (`restock`), canı 60'a çekilir, bayılanlar kalkar ve
%50 olasılıkla yeni bir köylü görevi (`make_quest`) verilir.

## İhtiyaçlar ve ilişkiler (Halk sekmesi)
Her satırda: ad, meslek, oyuncuyla dostluk kademesi (Yabancı / Tanıdık / Dost / Yakın dost), kişilik, ev
konumu, aile ve arkadaş sayısı, tokluk, dinlenme ve sosyal ihtiyaç değerleri (`n.d["needs"]`).

## Mutluluk
Günlük hesap (`_settle_daily`): yiyecek yetmezse −12, yeterse +3; su, bahçe, yemekhane, şifa, han ve toplantı
hizmetlerinin her biri +2; konut eksiği −6; tehdit varken −5; her gün sabit −4. 0–100 arası tutulur.

## Henüz yok / sonraki sürümde
- NPC'lerin oyuncu itibarına göre farklı davranması: 1.0.0.4.5'e planlı.
- Arkeolog için iş yeri yapısı yok; göç yalnız boş iş yeri olan meslekleri ya da çiftçi/avcı/zanaatkârı getirdiği
  için arkeolog oyuncu yerleşimine şu an gelmez.
- Çok oyunculuda yerleşim NPC verileri misafire ayrıca gönderilmez (köy NPC'leri gibi yakındakiler çizilir):
  yerleşim eşitlemesi 1.0.0.4.5'e planlı.
