# Ticaret Rotaları ve Yollar — 1.0.0.3.7 (PDF v1.2.4)

Kod: `game/v1037/trade.py` (`TradeMixin`: `trade_links`, `route_capacity`, `plan_path`, `route_create`,
`route_set`, `route_delete`, `route_quality`, `route_days`, `route_upgrade`, `_trade_ancient_roll`).
Arayüz: Topluluk > **Ticaret Ağı** (`ui/v1037.py`, `CommunityPanel._t_net`).

## Ağ
- Düğümler (`trade_nodes`): terk edilmemiş bütün yerleşimler — oyuncu yerleşimleri ve keşfedilen köyler.
- Bir rota iki yerleşim arasındadır; aynı çift için ikinci rota kurulamaz.
- Uzaklık sınırı: `MAX_ROUTE` = 320 karo; kurulurken en çok 320 × 1,5 = 480 karo kabul edilir
  (`trade_links` komşu listesinde Bölgesel Ticaret Merkezi olan yerleşim için 1,5 kat).
- Rota kapasitesi (`route_capacity`): `1 + kademe/2` (+1 Ticaret Meydanı, +2 Bölgesel Ticaret Merkezi, +1 köyse).
  Dolu yerleşim için "daha fazla rotaya bağlanamaz (ticaret merkezi yapısı gerekir)".

## Güzergâh bulma (`plan_path`)
Düz hat ve orta noktası sağa/sola %25 ve %45 kaydırılmış dört alternatif (toplam 5) denenir. Her birinde
yaklaşık 6 karoda bir örnek alınır; su, yol, biyom ve biyom tehlikesi sayılır. Maliyet = uzunluk × (1 + su oranı × 4);
en ucuzu seçilir. Rapor (`rep`): uzunluk, su oranı, yol oranı, ortalama tehlike, geçilen biyomlar.
- Su oranı > %25 ve araç sal/tekne değilse uyarı notu yazılır; > %50 ise "Uygun kara yolu yok" ile reddedilir.
- Henüz yüklenmemiş chunk'larda zemin `gen_tile` ile seed'den okunur (chunk yüklemeye gerek yok).

## Rota kurma (`route_create`)
Girdiler: başlangıç, hedef, mallar (isteğe bağlı), taşıma yöntemi, kervan türü. El arabası, yük arabası, at arabası
ve kervan arabası için araç envanterde olmalı (harcanmaz; Yaratıcı'da aranmaz). Kayıt alanları: `path`, `len`,
`rep`, `status` (open/paused), `goods`, `method`, `caravan`, `up` (geliştirmeler), `trips`, `lost`, `prog`
(yoldaki kervan), `note`, `owner`. Kurulunca ticaret günlüğüne yazılır ve meslek deneyimi verir
(`guild_xp_event("trade_route")`: Kervan Yöneticisi 15, Lojistik Uzmanı 8).

## Düzenleme ve silme
- `route_set`: Durdur/Aç, mal listesi (yalnız ticarete uygun eşyalar), yöntem, kervan türü.
- `route_delete`: rota kalkar; yoldaki kervanın yükü kaynak yerleşimin deposuna döner.

## Yollar (`ROADS`, 10 tür)
Her yol bir zemin parçasıdır (`OBJ_SPECS`: engel değil, `floor`), inşa menüsünde (`BUILD_PIECES`) yer alır ve
istasyonsuz tarifle 4'er adet üretilir.

| Yol | Malzeme | Yürüme hızı |
|---|---|---|
| Toprak Yol | 1 lif | +%15 |
| Taş Döşeli Yol | 3 taş | +%35 |
| Orman Patikası | 1 odun, 1 lif | +%10 |
| Dağ Geçidi | 4 taş, 1 ip | +%25 |
| Çöl Yolu | 2 taş, 2 kum | +%20 |
| Köprü | 4 odun, 2 ip | +%30 |
| Ahşap Geçit | 3 odun | +%25 |
| Bataklık Yolu | 2 odun, 1 kil | +%15 |
| Yeraltı Geçidi | 5 taş, 1 meşale | +%30 |
| Kristal Yol | 3 taş, 1 kristal parçası | +%40 |

Oyuncu yol üstünde yürürken `move_bonus` hızı artırır (`game/v1037/__init__.py`). Güzergâhtaki yol oranı rotayı
hızlandırır (×(1 + yol × 0,4)) ve güvenli kılar (+yol × 0,15).

## Güzergâh geliştirmeleri (`UPGRADES`, rota başına en çok 6)
Yol Genişletme, Zemin İyileştirme, Köprü İnşası, Tehlikeli Alanları Güvenli Hâle Getirme, Dinlenme Noktası,
Kervan Konaklama Alanı, Gözetleme Noktası, Depolama Alanı, Yol İşaretleri. Her biri malzeme ister ve hız ve/veya
güvenlik ekler (ör. Güvenli Hâle Getirme +0,15 güvenlik, Zemin İyileştirme +0,12 hız). Arayüzdeki **Geliştir**
sıradaki yapılmamış geliştirmeyi dener. Geliştirmeler dünyaya nesne olarak konmaz; yalnız rota değeridir.

## Hız ve süre
`route_quality` → (hız çarpanı, güvenlik 0,05–0,98, nedenler). Hız: yol oranı, geliştirmeler, aracın ve kervanın
hızı; kışın karlı/dağlık biyomlardan geçiyorsa ×0,7; yağmur/fırtınada az yollu güzergâhta ×0,8. Süre
`route_days` = uzunluk / (120 × hız) gün, en az 0,25 gün. Güvenlik ayrıntısı: CARAVAN_SYSTEM.md.

## Kadim ticaret yolu kalıntısı
Rota kurulurken seed'e bağlı %35 olasılıkla güzergâhın ortasına yakın, yüklü bir chunk'ta eski bir sandık
(`old_chest`, 2–5 antik sikke + 1 eser) konur, haritaya "Eski Kervan" işareti ve günlüğe kayıt düşer.

## Henüz yok / sonraki sürümde
- Kadim ticaret yolu içeriğinin geri kalanı (kayıp rotalar, hikâye, özel tüccarlar): 1.0.0.4.5'e planlı.
- Rotanın dünyaya gerçek yol olarak döşenmesi yok; oyuncu yolları kendisi yerleştirir.
- Rota verilerinin çok oyunculu eşitlenmesi: 1.0.0.4.5'e planlı.
