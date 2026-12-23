# Tüccar NPC'leri — 1.0.0.3.7 (PDF v1.2.4)

Kod: `game/v1037/trade.py` (`MERCHANTS`, `REGIONAL_GOODS`, `_merchants_daily`, `merchants_at`,
`market_offer`). Arayüz: Topluluk > **Tüccarlar** ve **Pazar**.

## Tüccar türleri (`MERCHANTS`, 10)
| Tür | Ad | Sattığı mallar | Gezgin mi |
|---|---|---|---|
| general | Genel Tüccar | ip, meşale, bandaj, kumaş, ekmek | Hayır |
| traveling | Gezgin Tüccar | kumaş, deri, ametist, can iksiri, evcil hayvan ödülü | Evet |
| regional | Bölgesel Tüccar | bulunduğu biyomun ürünleri (`REGIONAL_GOODS`) | Hayır |
| rare | Nadir Eşya Tüccarı | yakut, zümrüt, safir, eser, kristal parçası | Evet |
| animal | Hayvan Tüccarı | eyer, ödül, yemlik, suluk | Hayır |
| ore | Maden Tüccarı | demir/bakır/gümüş cevheri, kömür, demir külçe | Hayır |
| alchemy | Simya Ürünleri Tüccarı | can iksiri, panzehir, bitkisel ilaç, dayanıklılık toniği | Hayır |
| arms | Silah ve Zırh Tüccarı | mızrak, tahta kalkan, ok, bronz ve çelik külçe | Hayır |
| antique | Koleksiyon ve Antika Tüccarı | antik sikke, eser, saksı | Evet |
| caravan_lead | Kervan Lideri | ip, kumaş, deri | Evet |

Listede olup `ITEMS`'ta bulunmayan eşya stoğa konmaz. Bölgesel ürünler: çöl (kaktüs özü, kum, hindistancevizi),
tropik orman, karlı orman, bataklık, volkanik, mantar ormanı, kayalık dağlar ve çayır için tanımlı; başka
biyomda Bölgesel Tüccar yalnız ip satar.

## Ortaya çıkma
`_merchants_daily` günde bir çalışır. Hedef tüccar sayısı `min(10, 2 + 2 × yerleşim sayısı)`; eksikse her gün
bir yenisi eklenir. Tür sırayla seçilir (ilk tüccar Genel, ikincisi Gezgin…), evi seed'e bağlı rastgele bir
yerleşimdir. Ad ve cinsiyet `game.npcs` ad listelerinden gelir. Her tüccarın kaydında: kimlik (`M1`…), ad, tür,
uzmanlık adı, ev, bulunduğu yer (`at`), stok, koşullar (`terms`: "Peşin ödeme · iade yok", Kervan Liderinde
"Teslimatta ödeme"), `until`, `wander`.

## Hareket
Gezgin tüccarlar (`wander`: gezgin, nadir, antika, kervan lideri) kalış süresi dolunca bulundukları yerleşimin
komşularından birine geçer. Aynı tüccar aynı anda tek yerdedir. Kalış 2 gün, hedefte Tüccar Hanı varsa 4 gün.
Hareket bir dünya yürüyüşü değildir; tüccar bir günden ötekine yerleşim değiştirir.

## Stok ve fiyat
Her gün stok yenilenir: her maldan 1–5 adet, fiyat = bulunduğu yerleşimin arz-talep fiyatı × 1,15
(`settle_price`). Stok Pazar sekmesinde yerleşim deposunun mallarıyla birlikte listelenir; alış, yerleşim
itibarı ve ticari itibar indirimiyle yapılır (bkz. MARKET_ECONOMY.md). Tüccardan alınan mal o tüccarın stoğundan
düşer; para yerleşimin kasasına girer.

## Tüccarlar sekmesi
Her tüccar: ad, uzmanlık, "(gezgin)" etiketi, şu an bulunduğu yerleşim, ilk 4 malı ve koşulları. Bu sekme bilgi
amaçlıdır; düğme yoktur. Tüccar yoksa "Tüccarlar yerleşimler keşfedildikçe ortaya çıkar."

## Görünüm
Tüccarlar dünyada ayrı NPC olarak yürümez. Kervanların yanında tüccar görseli (`npc_merchant_right_*`) çizilir;
yerleşimlerdeki mevcut tüccar mesleği (`merchant`, Pazar Meydanı) köy NPC'si olarak konuşma ve ticarete açıktır.

## Henüz yok / sonraki sürümde
- Gezgin tüccarlarla özel anlaşmalar ve pazarlık (uzmanlık düğümü `rare_deals` tanımlı, etkisi bağlı değil):
  1.0.0.4.5'e planlı.
- Tüccar itibarı ve geçmişi (`rep`, `hist` alanları kayıtta var, kullanılmıyor): 1.0.0.4.5'e planlı.
- Kadim ticaret tüccarları ve hikâyeleri: 1.0.0.4.5'e planlı.
