# Yerleşim Yapıları — 1.0.0.3.7 (PDF v1.2.3 ve v1.2.4)

Kod: `game/v1037/settlement.py` (`B` kataloğu, `_b()`, `bld_sprite`, `settle_place_*`, `settle_upgrade`,
`settle_repair`, `settle_demolish`, `settle_set_color`); ticaret merkezleri `game/v1037/trade.py`.
Çizim: `ui/renderer.py` (`_draw_settle`, `_settle_ghost`). Arayüz: Yerleşim penceresi > **İnşa** ve **Yapılar**.

Katalogda **45 yapı** var: 38'i PDF v1.2.3'ten, 7 ticaret merkezi PDF v1.2.4'ten.

## Kategoriler
| Kategori (`CATS`) | Sayı | Yapılar |
|---|---|---|
| Konutlar | 8 | Küçük Ev (2), Orta Ev (3), Büyük Ev (5), Aile Evi (4), Uzman Konutu (2), Atölyeli Ev (2), Misafirhane (0: kodda yalnız göç olasılığını +%15 artırır), Konaklama Hanı (2) |
| Üretim | 11 | Demirci, Marangoz, Terzi, Deri İşleme, Simya, Fırın, Değirmen, Balıkçı, Madenci, Mücevher, Taş İşleme |
| Ortak Alanlar | 11 + 7 | Pazar Meydanı, Depo, Kütüphane, Han, Yemekhane, Şifa Merkezi, Toplantı Alanı, Okul, Müze, Bahçe ve Park, Çeşme ve Su Kuyusu; ticaret: Büyük Pazar, Ticaret Meydanı, Tüccar Hanı, Kervan Konaklama Alanı, Depolama Merkezi, Ticaret Loncası, Bölgesel Ticaret Merkezi |
| Savunma | 8 | Ahşap Çit (1), Taş Duvar (2), Savunma Kulesi (14), Gözetleme Noktası (6), Giriş Kapısı (6), Koruma Noktası (8), Savunma Kapısı (12), Acil Durum Sığınağı (4) |

Parantez içi: konutta kapasite, savunmada güvenlik puanı. Her yapı kaydında `foot` (ayak izi), `cost`,
`tier` (en düşük kademe), `rep` (gereken itibar), `cap`, `job` (çalışan meslek), `store`, `defense`, `svc`
(hizmet) alanları var. Hizmetler başka sistemleri açar: ör. `water` yangını azaltır, `watch` saldırıyı bir gün
önce haber verir, `library` lonca eğitimini %20 ucuzlatır, `trade_square` rota kapasitesini artırır.

## Kilitler
`settle_can_build`: terk edilmiş yerleşimde yapılamaz; kademe yetmezse "… kademesi gerekli"; itibar yetmezse
(Uzman Konutu Dost, Müze Güvenilir) "İtibar … olmalı"; misafir için inşa yetkisi; malzeme. Yaratıcı modda kademe,
itibar ve maliyet aranmaz.

## Yerleştirme (önizlemeli)
1. İnşa sekmesinde kategori seçilir, yapının satırında **Yerleştir** (`settle_place_start`). Pencere kapanır.
2. Oyuncunun yaklaşık 3 karo önü hedeftir (`settle_place_target`). Ayak izi yeşil (uygun) ya da kırmızı
   (uygun değil) çizilir ve yapının saydam görüntüsü gösterilir.
3. Alttaki çubuk (`PlaceBar`): **Döndür** (ayak izini 90° çevirir), **Onayla**, **İptal**. Yanlışlıkla kurma olmaz.
4. Uygunluk (`_settle_place_ok`): sınır içinde (köyde +3 karo), yürünebilir zemin (bataklık tarzında çamur ve
   bataklık da), başka yapı yok, oyuncu ayak izinin üstünde değil.
5. Onayda malzeme harcanır, ayak izindeki nesneler kaldırılır, `s_bld` (görünen) + `s_block` (ayak izi)
   nesneleri konur, itibar ve olay kaydı yazılır, `quest_event("build", …)` gönderilir, açık inşa talepleri denetlenir.

## Yapı yönetimi (Yapılar sekmesi)
| Düğme | İşlev |
|---|---|
| Geliştir | Ahşap → Taş (20 taş + 4 taş tuğla) → Gelişmiş (30 taş + 2 demir külçe + 10 tuğla). Kapasite, depo ve savunma çarpanı 1,0 / 1,35 / 1,7. Hasarı sıfırlar. |
| Renk | Doğal, Kırmızı, Mavi, Yeşil, Altın, Beyaz arasında döner; dünyada yapı o tonla çizilir. |
| Onar | Hasar/10 odun ve hasar/15 taş; +3 itibar. |
| Yık | Yapı kalkar, maliyetin yarısı geri verilir (envanterde yer varsa). |

Hasar %70'i geçen yapı konut ve üretim sayımına girmez; savunması hasarla azalır. %25'ten fazla hasarlı yapı
dünyada koyulaşarak çizilir. Yapıya dünyada dokunmak (`CoreMixin._interact_object`) o yapı seçili olarak
Yerleşim penceresini açar.

## Biyoma özgü görünüm
Yerleşimin tarzı biyomdan gelir (`style_of_biome`, 12 tarz: ahşap, çiftlik, ağaç, sonbahar, vaha, kulübe, dağ,
kazıklı, taş, tropik, kül, ışıltı). `bld_sprite` yapının tabanına (ev, ahır, tezgâh, kule, kuyu, çit, pano, bahçe,
sığınak) ve tarza göre köy görsellerini seçer (`vh_<tarz>`, `vh_<tarz>_2`, `v_barn_wood/stone`,
`v_stall_*`, `v_tower_*`…). Taş tarzlarında ve 2. seviyeden sonra taş görseller kullanılır; 3. seviyede yanına
sancak çizilir. Yapının üstünde işlevini gösteren küçük bir eşya ikonu (`emb`) durur.

## Bilinen eksikler
- `emb` olarak kullanılan `banner` (Toplantı Alanı), `book` (Uzman Konutu, Kütüphane, Okul) ve `hammer`
  (Atölyeli Ev) için ikon dosyası yok; `Sprites.icon` bu durumda taş ikonunu çizer (bkz. UI_ASSET_AUDIT.md).
- Bazı hizmet bayrakları açıklamadaki etkiyi henüz vermiyor: Konaklama Hanı (`lodge`), Atölyeli Ev (`workhome`),
  Müze (`museum`; yalnız 6. kademe koşulu), Büyük Pazar (`big_market`), Kervan Konaklama Alanı (`caravan_stop`).
  Misafirhane (`guest`) yalnız göç olasılığına etki eder.
- Yapıların kendi özel görseli yok; mevcut köy görselleri yeniden kullanılıyor.
