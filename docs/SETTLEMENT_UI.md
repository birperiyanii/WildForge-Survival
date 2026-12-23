# Yerleşim Arayüzü — 1.0.0.3.7 (PDF v1.2.3)

Kod: `ui/v1037.py`. Bütün pencereler `ui/sidepanel.py` ortak düzenini kullanır (sol sekmeler, sağ içerik,
sağ üstte arama ve kırmızı Kapat; satırlar `search_text` ile süzülür). Yazı ve düğme renkleri seçili arayüz
temasına uyar (`ui/theme.py`, `ui/uicolors.py`).

## Nereden açılır
| Giriş | Açılan |
|---|---|
| Duraklat > **Topluluk** (`ui/pause.py`, `open_community`) | `CommunityPanel`, Yerleşimler sekmesi |
| Yerleşim Sancağı eldeyken kullan (`CoreMixin.use_selected`) | `FoundPanel` |
| Dünyada yerleşim yapısına / sancağa dokun (`_interact_object`) | `SettlementPanel` (yapı seçili) |
| Topluluk > Yerleşimler > **Yönet** | `SettlementPanel` |
Bağlantı `ui_request(screen, kind, arg)` üzerinden kurulur (`settlement`, `found_settlement`, `community`).

## FoundPanel — "Yeni Yerleşim Kur"
Tek sekme: Arazi Değerlendirmesi. Uygunluk puanı (renkli "Kurulabilir / Uygun değil"), her madde için yeşil/kırmızı
nokta ve açıklama, ad kutusu (seed'den önerilen ad), **Yerleşimi Kur**. Kurulunca pencere kapanır ve yeni
yerleşimin İnşa sekmesi açılır.

## SettlementPanel — "<ad> · <kademe>" (9 sekme)
| Sekme | İçerik ve düğmeler |
|---|---|
| Genel | Mimari, kuruluş günü; nüfus/konut, mutluluk, yiyecek günü, depo, güvenlik ve muhafız, üretim yapısı ve kasa; meslek dağılımı; günün olayı; tehdit uyarısı; itibar seviyesi, kategorileri ve son 4 kaydı; sonraki kademe koşulları ve hepsi sağlanınca **Kademe Atla** |
| Yerleşim Haritası | Vektör harita (`MapView`): sınır halkası (sarı), yapılar kategori renginde, merkez ve oyuncu (mavi) |
| İnşa | Kategori düğmeleri (Konutlar, Üretim, Ortak Alanlar, Savunma); her yapıda görsel, ayak izi, kapasite/çalışan/depo/savunma, açıklama, maliyet, kilit nedeni ve **Yerleştir** |
| Yapılar | Kurulan yapılar: görsel, seviye, renk, hasar, sonraki geliştirme maliyeti; **Geliştir**, **Renk**, **Onar**, **Yık** |
| Halk | Yerleşikler: meslek sprite'ı, ad, meslek, dostluk, kişilik, ev, aile/arkadaş, ihtiyaçlar |
| Depo | Doluluk; depodaki mallar (kendi yerleşiminde **Al (5)**); envanterden **Bağışla (5)** |
| Talepler | Açık/biten talepler, ilerleme metni, ödül, yadigâr konumu; **Tamamla** |
| Olaylar | Son 30 günlük kaydı |
| Yetkiler | Misafir yetkileri: inşa, yıkım, depo, yönetim, NPC; **Açık / Kapalı** |

## Yerleştirme çubuğu — `PlaceBar`
Yerleştirme başlayınca ve açık pencere yokken ekranın alt-ortasında (`sync`, yüksekliğin %20'si) görünür:
yapı adı + "Uygun" ya da nedeni, **Döndür**, **Onayla**, **İptal**. Zemini `ui_panel_dark`. Dünyada ayak izi
yeşil/kırmızı karolarla ve saydam yapı görüntüsüyle (`WorldView._settle_ghost`) gösterilir.

## Topluluk > Yerleşimler sekmesi
Her yerleşim için ad, kademe, tür (Senin yerleşimin / Köy / Terk edilmiş), nüfus/konut, güvenlik, yiyecek günü,
itibar ve varsa tehdit uyarısı; **Yönet**.

## Kullanılan görseller
- Düğme ikonları (`ui_ic_*`): house, info, map, build, person, chest, quest, journal, lock, check, close, trophy,
  palette, hammer, trash, hand, flag, rotate. Tema klasöründe yoksa `assets/themes/_icons37`, o da yoksa
  `assets/sprites` kullanılır (`ui_path`).
- Yapı görselleri köy dokularından (`bld_sprite`), eşya ikonları `Sprites.icon`, NPC görseli `npc_<meslek>_down_0`.
- Haritalar dosya kullanmaz; Kivy çizimidir. Harita zemin rengi temaya bağlı değil (sabit koyu yeşil).

## Doğrulama
`tools/uitest.py` (WF_ONLY=v1037) her sekmeye ve düğmeye tek dokunuş yapar: Topluluk'un 9 sekmesi, Yerleşim'in
9 sekmesi, Yerleştir, Döndür, İptal, Onayla geçti (bkz. SETTLEMENT_TEST_REPORT.md). Ekran görüntüleri
`tools/shots_v1037.py` ile alınır.

## Henüz yok / sonraki sürümde
- Misafir için yerleşim penceresi (Topluluk düğmesi misafirde gizli): çok oyunculu eşitlemeyle 1.0.0.4.5'e planlı.
- Yerleşim haritasında yapıya dokunarak seçme yok (not metni Yapılar sekmesine yönlendirir).
