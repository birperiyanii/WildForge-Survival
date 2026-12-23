# Kervan Sistemi — 1.0.0.3.7 (PDF v1.2.4)

Kod: `game/v1037/trade.py` (`update_trade`, `_trade_second`, `_caravan_depart`, `caravan_pos`, `_caravan_step`,
`_caravan_hazard`, `_caravan_lose`, `_caravan_arrive`). Çizim: `ui/renderer.py` (`_draw_caravans`).

## Kervan türleri (`CARAVANS`)
| Tür | Ad | Kapasite | Hız | Koruyucu | Varsayılan araç |
|---|---|---|---|---|---|
| small | Küçük Ticaret Kervanı | 60 | 1,0 | 1 | Yük Hayvanı |
| large | Büyük Ticaret Kervanı | 180 | 0,8 | 3 | Kervan Arabası |
| regional | Bölgesel Ürün Kervanı | 100 | 0,9 | 2 | At Arabası |
| rare | Nadir Eşya Kervanı | 30 | 1,2 | 3 | At Arabası |
| mission | Özel Görev Kervanı | 40 | 1,1 | 2 | Yük Hayvanı |

Arayüzden rota kurarken tür araca göre seçilir: Kervan Arabası → Büyük, At Arabası → Bölgesel, diğerleri → Küçük.
`rare` ve `mission` türleri katalogda var ama arayüzden seçilemiyor (yalnız `route_set(caravan=…)` ile).

## Döngü
1. **Yola çıkış** (`_caravan_depart`, saniyede bir denetlenir): rota açıksa, yolda kervan yoksa ve sıradaki
   gün geldiyse. Yük kapasitesi = min(kervan kapasitesi, araç kapasitesi × (Büyük ise 2)). Mal listesindeki her
   eşyadan kaynak depoda olan kadarı ağırlığa göre yüklenir ve depodan düşülür. Mal listesi boşsa kaynağın
   en bol 3 malından 10'un üstündeki fazlası gider. Yük yoksa bir gün sonra tekrar denenir.
2. **Yolculuk:** toplam süre `route_days × 1440` oyun saniyesidir (1 gün = 1440 sn). Kervan oyuncuya ~900 piksel
   yakınsa her karede, uzaktaysa saniyede bir adım atar (hafif simülasyon). Konum `caravan_pos` ile güzergâh
   noktaları üzerinde hesaplanır.
3. **Eşlik:** oyuncu kervana 12 karodan yakın durdukça `escort` süresi artar; 30 sn'yi geçerse eşlik sayılır.
4. **Tehlike** (yolun %45'i geçilince bir kez): güvenlik zarı tutarsa "güvenli". Tutmazsa biri:
   - **slow:** 120 sn yarı hızla gider.
   - **reroute:** süre ×1,25 (alternatif güzergâh, gecikme).
   - **guards:** yaratık saldırısı; oyuncu yakındaysa ve oyun Barışçıl değilse kervanın yanında 2 kurt doğar.
     Koruyucu sayısı 2'den azsa ve eşlik yoksa yükün %15'i kaybolur.
   - **damage:** yükün %25'i (eşlik varsa %10) zarar görür.
5. **Varış** (`_caravan_arrive`): mallar hedef depoya girer; ödeme = Σ(hedef fiyatı × adet × 0,5), en çok hedef
   kasası + 40. Para hedef kasadan kaynak kasaya geçer. Sefer sayısı artar, ticari itibar +2 (eşlikte +3 daha),
   iki yerleşime +2 Ticaret itibarı. Eşlik ettiysen 5–9 Sikke. Anlaşmalar ilerler, meslek deneyimi verilir.
   Aynı teslimat kimliği (`tx`) iki kez işlenmez (`seen_tx`, son 200).

## Güvenlik hesabı (`route_quality`)
`0,75 − tehlike × 0,08 + yol oranı × 0,15` + geliştirmeler + koruyucu × 0,05; eşlikte +0,25.
Fırtınada tekne/sal −0,25; Barışçıl +0,2; Kıyamet −0,15. Sonuç 0,05–0,98 arası.

## Mevsim ve hava
Kışın karlı orman, karlı dağ, tundra ya da kayalık dağdan geçen rotalar ×0,7 hızla; yağmur ve fırtınada yolu
az güzergâhlar ×0,8 hızla gider. Nedenler Ticaret Ağı satırında yazar.

## Dünyada görünüm
Oyuncunun yakınındaki (900×600 piksel) kervanlar çizilir: tüccar NPC'si, yük hayvanı (çöl, kızıl kanyon,
savanda deve; diğerlerinde at), arabalı yöntemlerde araba (maden arabası görseli) ve en çok 2 muhafız.
Ticaret Ağı haritasında yoldaki kervan turuncu nokta olarak görünür.

## Kayıt
Yoldaki kervan rotanın `prog` alanında (`t`, `total`, `load`, `slow`, `escort`, `event`, `tx`) kayda yazılır;
yüklenince kaldığı yerden devam eder.

## Henüz yok / sonraki sürümde
- Kervan koruyucuları ve tüccar ayrı NPC değil; yalnız çizimdir, savaşmazlar.
- Araçların dayanıklılığı (`VEHICLES[...]["dur"]`) ve arazi türü (`terrain`) tanımlı ama kullanılmıyor.
- Kervanların çok oyunculu eşitlenmesi: 1.0.0.4.5'e planlı.
