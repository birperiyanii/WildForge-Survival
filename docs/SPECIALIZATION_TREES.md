# Uzmanlık Ağaçları — 1.0.0.3.7 (PDF v1.2.5)

Kod: `game/v1037/guilds.py` (`TREES`, `tree_nodes`, `tree_unlock`, `tree_toggle`, `spec_eff`).
Arayüz: Topluluk > **Uzmanlık Ağacı**.

## Yapı
Her meslek grubunun 6 düğümlük bir ağacı vardır (toplam 36 düğüm). Düğüm: kimlik, ad, gereken grup rütbesi,
açıklama ve etki (`(etki adı, değer)`). Düğüm anahtarı `grup.kimlik` (ör. `craft.metal`). Açılan düğümler
`prof["nodes"]` listesinde kayda yazılır.

| Grup | Düğümler (gereken rütbe) |
|---|---|
| Zanaat | Metal İşleme (Çırak) · Alaşım Üretimi (Kalfa) · Silah Geliştirme (Kalfa) · Zırh Geliştirme (Uzman) · Dayanıklılık Artırma (Uzman) · Nadir Malzeme İşleme (Usta) |
| Büyü | İksir Hazırlama (Çırak) · Zehir ve Panzehir (Kalfa) · Şifa Karışımları (Kalfa) · Büyü Kontrolü (Uzman) · Mana Verimliliği (Uzman) · Kadim Büyü Araştırması (Üstat) |
| Keşif | Harita Çıkarma (Çırak) · Gizli Alan Bulma (Kalfa) · Tehlike Tespiti (Kalfa) · Kadim Yapı Keşfi (Uzman) · Nadir Kaynak Bulma (Uzman) · Uzak Bölgelerde Hayatta Kalma (Usta) |
| Ticaret | Pazarlık (Çırak) · Ürün Değerlendirme (Kalfa) · Kervan Yönetimi (Kalfa) · Ticaret Rotası Optimizasyonu (Uzman) · Nadir Ürün Ticareti (Usta) · Bölgesel Pazar Uzmanlığı (Üstat) |
| Doğa | Ürün Verimi (Çırak) · Ürün Kalitesi (Kalfa) · Nadir Balık (Kalfa) · İz Takibi (Uzman) · Bitki Bilgisi (Uzman) · Hayvan Yetiştirme (Usta) |
| Savaş | Kılıç Ustalığı (Çırak) · Savunma Duruşu (Kalfa) · Keskin Nişan (Kalfa) · Canavar Bilgisi (Uzman) · İz Sürme (Uzman) · Koruyucu (Usta) |

Örnek etki açıklamaları: "Eritme süresi %15 kısa" (`smelt_time` 0,85), "Mana harcaması %15 az" (`mana_cost` 0,85),
"Alışta %4 indirim" (`buy_disc` 0,04), "Yerleşim savunmasına +15" (`settle_def` 15).

## Açma koşulları
- `tree_nodes(grp)`: her düğüm için `open` (açık mı) ve `can` (grup rütbesi yetiyor ve henüz açık değil).
- `tree_unlock(key)`: rütbe yetmezse "<rütbe> rütbesi gerekli". Bir puan/para bedeli yok; rütbe yeten bütün
  düğümler açılabilir. Sıra zorunlu değildir (aynı rütbedeki iki düğüm ayrı ayrı açılır).
- Yaratıcı modda `tree_toggle` ile her düğüm açılıp kapatılabilir (test amaçlı).

## Etkilerin hesaplanması
`spec_eff(name, default)` açık düğümlerin ve etkin sinerjilerin aynı adlı etkilerini birleştirir: 1'den büyük
çarpanlar çarpılır, diğerleri toplanır; hiç yoksa `default` döner.

## Gerçek durum
**`spec_eff` oyunun hiçbir yerinden çağrılmıyor** (kod araması: yalnız tanımı var). Bu yüzden 1.0.0.3.8'de açılan
uzmanlık düğümleri ve sinerjiler oyunda bir değişiklik yapmaz; eritme süresi, mana, fiyat, hasat, hasar ve
yerleşim savunması hesapları bu değerleri okumaz. Arayüzdeki "her biri oyunda gerçek bir etki verir" notu şu an
doğru değildir. Ayrıca açıklaması olup karşılığı olmayan etkiler var (ör. `rare_recipes`, `hidden`, `tracks`,
`rare_deals`, `ancient_magic`): bunlar için oyunda tarif, harita işareti ya da anlaşma kodu yoktur.

## Arayüz
Üstte 6 grup düğmesi (seçili yeşil). Not satırında grubun rütbesi. Her düğüm: renkli nokta (açık yeşil, açılabilir
altın, kilitli gri), ad, gereken rütbe, açıklama; açılabilirse yeşil, değilse ahşap **Aç** düğmesi. Yaratıcı
modda **Aç / Kapat**.

## Henüz yok / sonraki sürümde (1.0.0.4.5)
- Düğüm ve sinerji etkilerinin ilgili sistemlere bağlanması (eritme, iksir, mana, pazar, kervan, hasat, balık,
  savaş, yerleşim savunması) — "meslekler oyuna tam bağlı" hedefinin parçası.
- Ağaçta düğümler arası önkoşul (dallanma) yok; yalnız rütbe eşiği var.
- PDF v1.1.0 savaş/büyü ustalık ağaçlarıyla birleştirme: şimdilik yalnız deneyim aktarılıyor (PROFESSION_SYSTEM.md).
