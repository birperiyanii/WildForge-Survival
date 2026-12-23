# Pazar Ekonomisi — 1.0.0.3.7 (PDF v1.2.4)

Kod: `game/v1037/trade.py` (`market_offer`, `market_buy`, `sell_price_to`, `market_sell`, `trade_discount`,
`contract_*`, `trade_price_mod`), fiyat tabanı `game/v1037/settlement.py` (`settle_price`).
Ticaret yerleşim ekonomisinin üstündedir: mallar yerleşim depolarından alınır, depolarına teslim edilir.

## Para
Para birimi Sikke (`coin`) eşyasıdır. Her yerleşimin ayrı bir kasası (`rec["coins"]`) vardır; para üretimden
(tüccar, kütüphaneci, mücevherci), kervan ödemelerinden, Özel Kervan olayından ve oyuncunun alışverişinden gelir.

## Alış (`market_buy`)
- Satılanlar (`market_offer`): yerleşim deposundaki ticarete uygun mallar + o yerleşimdeki tüccarların stoğu.
- Birim fiyat = `settle_price` × (1 − yerleşim itibarı indirimi − ticari itibar indirimi), en az 1.
- Para oyuncudan yerleşim kasasına geçer. Ticari itibar +0,2 × adet; toplam 20 Sikke'yi geçen alışta +1 yerleşim
  itibarı.
- Alışveriş yalnız o yerleşimin sınırındayken yapılır (`settle_here`); uzaktan fiyatlar görünür.

## Satış (`market_sell`)
- Oyuncunun aldığı fiyat = `settle_price × SELL_SPREAD` (0,55). Alış–satış arasında yaklaşık %45 makas vardır;
  aynı malı alıp satarak para üretilemez.
- **Kasa sınırı:** yerleşim yalnız kasasındaki para + 30 Sikke kadar mal alabilir; fazlası "kasasında yeterli
  Sikke yok (en çok N)" ile reddedilir. Böylece sınırsız para çıkmaz.
- Satılan mal depoya girer (o malın fiyatı düşer). Ticari itibar +0,15 × adet; Tüccar mesleğine deneyim.

## Ticarete uygun olmayan eşyalar (`tradeable`)
Görev eşyaları (`quest_item`), gizli eşyalar, Sikke ve Aile Yadigârı (`heirloom`) satılamaz, taşınamaz.

## Arz ve talep
Fiyat stok arttıkça düşer, talep (nüfus; yiyecekte nüfus × 3) arttıkça yükselir; mevsim, bölge ve olay
çarpanları uygulanır; sonuç temel değerin **×0,5–×2,2** aralığına kırpılır (SETTLEMENT_ECONOMY.md).
Rotası olmayan ya da rotaları durdurulmuş yerleşimde deposunda olmayan mal ×1,2 pahalıdır. Kervanlar malı
taşıdıkça kaynaktaki stok azalır, hedefteki artar; fiyatlar bu yüzden kendiliğinden yakınlaşır.

## Ticari itibar (`TRADE_REP`)
| Seviye | Eşik | Alışta ek indirim | Aynı anda anlaşma |
|---|---|---|---|
| Bilinmeyen | 0 | %0 | 3 |
| Güvenilir Tüccar | 25 | %2 | 4 |
| Tanınmış Tüccar | 70 | %4 | 5 |
| Usta Tüccar | 150 | %6 | 6 |
| Ticaret Efendisi | 300 | %8 | 7 |
Kaynaklar: alış/satış, kervan varışı (+2, eşlikte +5), anlaşma ödülü. Anlaşma iptali −5, süresi dolan anlaşma −4.

## Anlaşmalar (`CONTRACTS`, 8 tür)
Her yerleşim günde seed'e bağlı 3 öneri sunar (Ticaret Loncası varsa 4). Mal havuzu: odun, taş, demir külçe,
kumaş, deri, ekmek, ip, kömür, pişmiş et, çiğ balık; miktar 5–25; süre 2–5 gün.

| Tür | Nasıl işler |
|---|---|
| Tek Seferlik Ürün Satışı, Belirli Miktarda Ürün Sağlama, Özel Ürün Siparişi | Malı envanterden teslim et, ödemeyi al (sağlama/sipariş %10 fazla öder) |
| Düzenli Teslimat | Aynı teslimat 3 kez, 3 günde bir; her teslimde süre uzar |
| Tek Seferlik Ürün Alımı | Kabulde hemen: yerleşim deposundan mal, oyuncudan Sikke |
| Kaynak Takası | Malı ver, karşılığında başka bir maldan yarısı kadar al |
| Kervan Koruma Anlaşması | O yerleşime dokunan ilk kervan varışında ödeme (30 + kademe × 6) |
| Ticaret Ortaklığı | Süresiz; o yerleşime dokunan her kervan varışında yük adedinin %10'u kadar Sikke |

Teslim edilen mal yerleşim deposuna girer; ödül ticari itibar ve yerleşim Ticaret itibarı olarak yazılır.

## Henüz yok / sonraki sürümde
- Oyuncunun kendi ticaret işletmesi (dükkân, kendi kervan şirketi; `trade["own"]` ayrılmış ama boş): 1.0.0.4.5'e
  planlı.
- Gezgin tüccarlarla özel pazarlık ve indirimli anlaşmalar: 1.0.0.4.5'e planlı.
- Uzmanlık ağacındaki ticaret etkileri (Pazarlık %4, Ürün Değerlendirme %6…) fiyatlara bağlı değil
  (bkz. SPECIALIZATION_TREES.md): 1.0.0.4.5'e planlı.
- Pazar ve anlaşmaların çok oyunculu eşitlenmesi: 1.0.0.4.5'e planlı.
