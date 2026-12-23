# Yerleşim Ekonomisi — 1.0.0.3.7 (PDF v1.2.3)

Kod: `game/v1037/settlement.py` (`settle_stats`, `_settle_daily`, `settle_deposit`, `settle_withdraw`,
`settle_price`). Ticaret katmanı bu ekonominin üstüne kuruludur (bkz. MARKET_ECONOMY.md); ikinci, bağımsız bir
ekonomi yoktur.

## Ortak depo
- Her yerleşimin deposu (`rec["store"]`) oyuncu envanterinden ayrıdır.
- Kapasite: temel 120 + Depo yapısı 400 (Depolama Merkezi 800), yapı seviyesi çarpanıyla (Ahşap 1,0 · Taş 1,35 ·
  Gelişmiş 1,7). Sikke depo kapasitesine sayılmaz; yerleşimin parası ayrı tutulur (`rec["coins"]`, "Kasa").
- **Bağış** (`settle_deposit`, Depo sekmesinde "Bağışla (5)"): eşya depoya geçer, değerinin %15'i kadar
  (en çok 12) Tedarik itibarı verir. Depo doluysa reddedilir.
- **Alma** (`settle_withdraw`, "Al (5)"): yalnız oyuncunun kendi yerleşiminde. Tek oyunculuda dünya sahibi her
  şeyi yapabilir; misafir için Yetkiler > "Yerleşim yönetimi" açık olmalı. Köy depolarından alınamaz.

## Günlük üretim
Her NPC mesleğine göre `OUTPUT` tablosundan üretir. Girdisi (`in`) depoda yoksa varsa yedek çıktıyı (`alt`)
üretir, o da yoksa hiçbir şey. Çarpanlar:

| Durum | Etki |
|---|---|
| Kıyamet modu | tüm üretim ×0,8 |
| Çiftçi, kış / sonbahar | ×0,3 / ×1,3; Bahçe ve Park varsa ayrıca ×1,3 |
| Marangoz, yakında az ağaç (kurulumdaki kaynak taraması) | ×0,6 |
| Madenci, yakında cevher | ×1,4 |
| Balıkçı, yakında su yok | ×0,3 |
| Okul var | herkes ×1,1 |

Köyler ayrıca kendi tarlalarından yerleşik başına günde yaklaşık 1,2 buğday, 0,5 havuç, 0,15 ekmek üretir
(kışın ×0,6). Üretilen Sikke kasaya, diğerleri kapasite dolana dek depoya gider.

## Tüketim ve kıtlık
- Günlük ihtiyaç: yerleşik başına 2 besin (Yemekhane varsa 1,5).
- Depodaki yiyecekler en yüksek besin değerlisinden başlayarak yenir (`FOOD_VALUE`: ör. sebze çorbası 5,
  pişmiş et 4, ekmek 4, buğday 1).
- Yetmezse o gün kıtlık sayılır: mutluluk −12, `short_days` artar; 3 gün üst üste kıtlık ve düşük mutluluk göçe
  (ayrılmaya) yol açar. "Yiyecek … gün" değeri = depodaki besin / günlük ihtiyaç.

## Fiyat (arz / talep)
`settle_price(rec, item)` birim fiyatı Sikke olarak verir:
- Temel değer: `game.npcs.PRICE`, yoksa eşyanın `price` ya da `value` alanı, yoksa 2.
- Talep: `4 + nüfus × (yiyecekse 3, değilse 1)`; çarpan `1,5 − 0,7 × min(2, stok / talep)`.
- Mevsim: kışın kumaş, deri, post, sıcaklık iksiri, kömür ve odun ×1,3; sonbaharda yiyecek ×0,85.
- Bölge: çöl ve kızıl kanyonda su ×1,6; kazıklı evli (bataklık) yerleşimde balık ×0,7.
- Pazar Festivali olayı ×0,92; ticaret rotası olmayan yerleşimde deposunda olmayan mal ×1,2 (`trade_price_mod`).
- Sonuç her zaman temel değerin **×0,5 ile ×2,2** arasında tutulur ve en az 1 Sikke'dir.

## Olayların ekonomiye etkisi
Hasat Kutlaması +6 buğday; Tüccar Ziyareti depoya 2 nadir mal; Özel Kervan kasaya +20 Sikke; Kaynak Sıkıntısı
yiyeceği %30 azaltır; Ortak Çalışma o gün yapı geliştirmesini %30 ucuzlatır. Kıtlık tehdidi yiyeceği %20–50
azaltır. Ayrıntı: SETTLEMENT_SECURITY.md.

## İtibar ve indirim
`REP_LEVELS`: Yabancı (0), Tanıdık (30), Dost (80), Güvenilir (160), Kahraman (300). Puanlar kategorilere
(`REP_CATS`: İnşa, Tedarik, Koruma, Ticaret, Görevler, Zarar) ayrı yazılır, son 30 kayıt tutulur.
İndirim (`REP_DISCOUNT`): %0 / 3 / 6 / 10 / 15 — Pazar'da alış fiyatına uygulanır. Kazanç kaynakları: kurma (+10),
inşa (4 + 2 × yapı kademesi), geliştirme (+6), onarım (+3), bağış, talepler (8 + ödül/4), kademe atlama (+15),
tehdit sırasında yerleşimde bulunmak (+12), kervan teslimatı (+2), büyük alışveriş (+1). NPC ayrılınca −5.

## Henüz yok / sonraki sürümde
- İtibarın fiyat dışı etkileri ve oyuncunun kendi ticari işletmesi (`trade["own"]` alanı kayıtta var ama
  kullanılmıyor): 1.0.0.4.5'e planlı.
- Depo malının yerleşim içinde yapılar arasında taşınması (lojistik) yok; depo tek havuzdur.
