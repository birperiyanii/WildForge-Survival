# Lojistik: Taşıma Araçları, Yük ve Ticaret Merkezleri — 1.0.0.3.7 (PDF v1.2.4)

Kod: `game/v1037/trade.py` (`VEHICLES`, `VEHICLE_ITEMS`, `weight`, `category`, `_caravan_depart`, ticaret
merkezi yapıları `_b("big_market" …)`, `HUB_SVCS`, `route_capacity`).

## Taşıma yöntemleri (`VEHICLES`, 8)
| Kimlik | Ad | Kapasite | Hız | Nasıl elde edilir |
|---|---|---|---|---|
| pack | Sırtta Taşıma | 20 | 1,0 | her zaman |
| pack_animal | Yük Hayvanı | 60 | 1,2 | her zaman (varsayılan) |
| hand_cart | El Arabası | 40 | 0,9 | Çalışma Tezgâhı: 10 odun, 1 demir külçe |
| cargo_cart | Yük Arabası | 80 | 0,8 | 18 odun, 2 demir külçe, 2 ip |
| horse_cart | At Arabası | 120 | 1,4 | 20 odun, 3 demir külçe, 4 ip, 2 deri |
| caravan_wagon | Kervan Arabası | 200 | 1,0 | 30 odun, 4 demir külçe, 4 kumaş, 4 ip |
| raft | Sal | 50 | 1,1 | eşya istemez |
| boat | Ahşap Tekne | 100 | 1,6 | eşya istemez |

Arabalar envanterde bulunmalı (rota kurarken harcanmaz). Sal ve tekne su oranı yüksek güzergâhlarda kara yolu
uyarısını kaldırır; fırtınada güvenliği düşer. Yükte kullanılan kapasite: min(kervan kapasitesi, araç
kapasitesi; Büyük kervanda araç kapasitesinin 2 katı). Not: tablo `VEHICLES` içindeki `dur` (dayanıklılık) ve
`terrain` (arazi) alanları şu an hiçbir hesapta kullanılmıyor.

Bu araçlar 1.0.0.3.7'nin binilebilir araçlarından (balon, kızak, kano, kazıcı, biçer — `game/v1037/vehicles37.py`)
ayrıdır; onlar ticaret rotasında kullanılmaz.

## Yük ve ağırlık
`weight(item)`: külçe, cevher, taş, taş tuğla, tuğla 2; silah ve zırh 3; diğerleri 1. Yükleme sırasında her mal
`kalan kapasite / ağırlık` kadar alınır. Mal listesi boşsa kaynağın en bol 3 ticari malından 10'un üstündeki fazla
otomatik gider.

## Mal kategorileri (`category`)
Pazar satırlarında gösterilir: Madenler ve cevherler, İşlenmiş metaller, Kereste ve taş, Balık ve deniz ürünleri,
Yemekler ve tarım ürünleri, İksirler, Silahlar, Zırhlar, Arkeolojik eserler, Mücevherler, Hayvansal ürünler,
Ham kaynaklar.

## Teslimat takibi
- Ticaret Ağı'nda her rota satırı: durum (Açık / Durduruldu), "Yolda %N" ya da "Kervan hazırlanıyor", mallar,
  yöntem, süre (gün), güvenlik yüzdesi, sefer sayısı, yavaşlatma nedenleri.
- Ticaret günlüğü (`trade["history"]`, son 40; arayüzde son 6): yola çıkış, gecikme, saldırı, kayıp, varış ve
  ödeme, anlaşma teslimi, kalıntı bulunması.
- Teslimat kimliği (`tx` = rota:gün:sefer) ikinci kez işlenmez; kayıt-yükleme sonrası çift teslim olmaz.
- Rota silinirse yoldaki yük kaynağa döner.

## Ticaret merkezleri (yerleşim yapısı olarak, `HUB_SVCS`)
| Yapı | Kademe | Etki (kodda) |
|---|---|---|
| Büyük Pazar | 4 | Tüccar mesleği iş yeri; `big_market` hizmeti (şu an ek hesapta kullanılmıyor) |
| Ticaret Meydanı | 3 | Rota kapasitesi +1 |
| Tüccar Hanı | 3 | Gezgin tüccar 2 yerine 4 gün kalır |
| Kervan Konaklama Alanı | 3 | `caravan_stop` hizmeti (şu an ek hesapta kullanılmıyor) |
| Depolama Merkezi | 4 | Depo +800 |
| Ticaret Loncası | 5 | Günlük anlaşma önerisi +1 |
| Bölgesel Ticaret Merkezi | 5 | Rota kapasitesi +2; komşu arama mesafesi ×1,5 |
Bu yapılar İnşa > Ortak Alanlar'da diğer yapılarla aynı yolla kurulur (SETTLEMENT_BUILDINGS.md).

## Performans
Uzaktaki kervanlar saniyede bir, yakındakiler her karede adım atar; tüccar ve anlaşma güncellemesi günde birdir.
Güzergâh örneklemesi yalnız rota kurulurken ve Ticaret Ağı açıkken (önizleme) yapılır.

## Henüz yok / sonraki sürümde
- Büyük Pazar ve Kervan Konaklama Alanı açıklamalarındaki etkiler (daha çok tüccar, kervan güvenliği) koda
  bağlı değil.
- Oyuncunun kendi lojistik/ticaret işletmesi: 1.0.0.4.5'e planlı.
- Çok oyunculu eşitleme: 1.0.0.4.5'e planlı.
