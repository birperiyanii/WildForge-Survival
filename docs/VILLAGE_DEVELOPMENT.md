# Yerleşim Kurma ve Gelişim — 1.0.0.3.7 (PDF v1.2.3)

Bu belge yerleşimin nasıl kurulduğunu ve kademe kademe nasıl büyüdüğünü, kodda gerçekten olanı anlatır.
Kod: `game/v1037/settlement.py` (`SettlementMixin`), arayüz: `ui/v1037.py` (`FoundPanel`, `SettlementPanel`).
1.0.0.3.8'de bu bölümde davranış değişmedi; yalnız Aile Yadigârı eşyası baştan kayıtlı hâle geldi.

## İki tür yerleşim
| Tür | Kimlik | Nereden gelir |
|---|---|---|
| Oyuncu yerleşimi (`kind: "player"`) | `S1`, `S2`… | Yerleşim Sancağı ile kurulur (`found_settlement`) |
| Köy (`kind: "village"`) | köyün `vid`'i (ör. `3:-2`) | Seed ile oluşan köy keşfedilince otomatik bağlanır (`settle_link_village`) |

Köyler eski köy sistemiyle (`game/village_life.py`) yaşamaya devam eder; bu modül üstüne kademe, depo, itibar,
talep ve tehdit ekler. Bağlanan köy kademesi `vstates[vid]["level"] + 1` (en çok 5) ile başlar, deposuna 24 buğday,
12 havuç, 8 ekmek konur.

## Kurma
1. **Yerleşim Sancağı** üret: Çalışma Tezgâhı, 12 odun + 2 kumaş + 2 ip (`register()`).
2. Sancağı eldeyken kullan → `FoundPanel` açılır (Arazi Değerlendirmesi).
3. `settle_site(tx, ty)` 0–100 puan verir. Bakılanlar (25×25 karoluk alan, 2'şer adımla):

| Madde | Etki |
|---|---|
| Su kaynağı | varsa +15, yoksa −15 |
| Düz, yürünebilir arazi | oran > 0,7 ise +10; < 0,45 ise −20 |
| Orman (6+ ağaç) | +8 |
| Taş (4+ kaya) | +6 |
| Biyom tehlikesi | 2'nin üstündeki her puan −10 |
| Komşu yerleşim | `MIN_SPACING` = 46 karodan yakınsa kurulamaz |
| Mimari | biyomun tarzı (`STYLE_ARCH`) yalnız bilgi olarak yazılır |

Kurulabilmesi için puan ≥ 25, düzlük ≥ 0,35 ve komşu yok olmalı. Yeraltında kurulamaz.
4. Ad yazılır (boşsa `_settle_name` seed'den ad üretir), **Yerleşimi Kur** ile sancak (`s_center`) dikilir,
   ilk yerleşimci (çiftçi) gelir, haritaya işaret ve günlüğe kayıt düşer. Yaratıcı modda sancak harcanmaz.

## Gelişim kademeleri
`TIERS`: 1 Kamp · 2 Küçük Yerleşim · 3 Köy · 4 Gelişmiş Köy · 5 Kasaba · 6 Büyük Yerleşim.
Yerleşim sınırı kademeyle büyür (`RADIUS`: 9, 11, 13, 15, 18, 22 karo).

| Kademe | Konut | Yerleşik | Üretim yapısı | Gerekli yapılar | Güvenlik | Depo | İtibar |
|---|---|---|---|---|---|---|---|
| 2 | 4 | 2 | 0 | Depo | 0 | 20 | — |
| 3 | 8 | 5 | 2 | Kuyu, Pazar | 15 | 60 | — |
| 4 | 14 | 9 | 4 | Şifa Merkezi, Yemekhane | 35 | 150 | Tanıdık |
| 5 | 22 | 14 | 6 | Han, Kütüphane, Okul | 55 | 300 | Dost |
| 6 | 32 | 20 | 8 | Müze, Toplantı Alanı, Savunma Kulesi, Giriş Kapısı | 75 | 500 | Güvenilir |

Ek koşul: en az 2 günlük yiyecek (yerleşik yoksa aranmaz). Koşullar `settle_tier_check` ile listelenir;
`settle_try_tier` hepsi sağlanınca kademeyi bir artırır. Bu hem her günlük simülasyonun sonunda kendiliğinden
çalışır hem de Genel sekmesindeki **Kademe Atla** düğmesiyle denenir. Kademe atlayınca: +15 inşa itibarı, mesaj,
günlük kaydı, zafer sesi, köy planının yeniden kurulması, sancağın görünümü (3. kademede yanına kuyu çizilir).

## Günlük simülasyon
- `update_settlements` 0,5 sn'de bir çalışır; yüzeyde değilsen durur.
- Gün değişince `_settle_catch_up` geçen günleri **en çok 7 gün** telafi eder (`_settle_daily`).
- Her gün sırasıyla: üretim, tüketim, mutluluk, göç (yalnız oyuncu yerleşimi), NPC stok/görev yenileme, olay,
  talep, tehdit zarı, kademe denemesi. Ayrıntı: SETTLEMENT_ECONOMY.md, NPC_SOCIETY.md, SETTLEMENT_SECURITY.md.
- Terk edilmiş köy (`abandoned`) simüle edilmez, inşa yapılamaz.

## Oyun modları
- **Yaratıcı:** yapılar, geliştirme ve onarım ücretsiz; kademe ve itibar kilitleri aranmaz.
- **Kıyamet** (`rules.apocalypse`): üretim ×0,8, tehdit olasılığı ×1,6, tehdit gücü ×1,4.
- **Barışçıl** (`rules.hostile = False`): yaratık saldırısı çıkmaz, tehdit olasılığı ×0,4.

## Kayıt
`v1037.settlements` → `{"list": {...}, "next", "last_day"}`. Yapılar dünyaya `s_bld` / `s_block` / `s_center`
nesnesi olarak yazılır. Yüklemede eksik alanlar (`buildings`, `store`, `rep`, `requests`, `log`, `perm`)
varsayılanla tamamlanır; oyuncu yerleşimlerinin köy planı yeniden kurulur.

## Henüz yok / sonraki sürümde
- İtibarın daha geniş etkileri (NPC tavrı, özel teklifler): 1.0.0.4.5'e planlı. Şu an itibar yalnız indirim,
  yapı kilidi ve kademe koşulunda kullanılır.
- Yerleşim verilerinin çok oyunculu eşitlenmesi: 1.0.0.4.5'e planlı (bkz. SETTLEMENT_SECURITY.md).
