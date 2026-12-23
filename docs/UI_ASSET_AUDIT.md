# Arayüz Görsel Varlık Denetimi — 1.0.0.3.8 çalışma kopyası (PDF v1.0.1 §6, §16)

Tarih: 2026-12-23, dal `v1.0.0.3.8`. Denetim kodla yapıldı: `ui/*.py` içindeki pencere sınıfları, kullandıkları
`ui_*` dokuları ve `ui_ic_*` ikonları tarandı ve diskteki dosyalarla karşılaştırıldı. "Dokunuş testi" sütunu
`tools/uitest.py`'nin o pencereyi adıyla denetleyip denetlemediğini gösterir; tam dokunuş testi bu turda koşulmadı,
yalnız `WF_ONLY=v1037` bölümü koşuldu (141/141 geçti).

## Varlık özeti
| Varlık | Yer | Sayı | Durum |
|---|---|---|---|
| Arayüz dokuları (düğme, panel, slot, giriş…) | `assets/sprites/ui_*.png` (ikon dışı) | 52 | Hepsi var; 21 `t37_*` tema klasörünün her birinde de var |
| Arayüz ikonları (özgün) | `assets/sprites/ui_ic_*.png` | 150 | Hepsi var |
| Arayüz ikonları (Icons Essential) | `assets/themes/_icons37/` | 149 | `ui_ic_dropper` yok (aşağıda) |
| Peritick teması | `assets/themes/fantezi/` | 118 dosya (59 `ui_ic_*`) | Eksik ikonlar `_icons37`'den gelir (aşağıda) |
| Eşya ikonları | `assets/sprites/icon_*.png` | 889 eşyadan 888'i | `any_berry` ikonsuz: tarif joker eşyası, envantere girmez |
| HUD gösterge simgeleri | `assets/hud37/` | 10 | Var |
| Yaratıcı küp ikonları | `assets/sprites/cube_*.png` | 25 | Hepsi var |
| Yerleşim yapı görselleri | `bld_sprite` (45 yapı × 12 tarz × 3 seviye) | — | Çözülen bütün adlar var |
| Kervan, yol, araç, yeni NPC görselleri | `camel_*`, `horse_*`, `minecart`, `road_*`, `icon_<araç>`, `npc_<meslek>_*` | — | Hepsi var |

## Tespit edilen eksikler ve yer tutucular
| Önem | Konu | Ayrıntı |
|---|---|---|
| Düşük | Yapı simgesi yok | `B[...]["emb"]` değerleri `banner` (Toplantı Alanı), `book` (Uzman Konutu, Kütüphane, Okul), `hammer` (Atölyeli Ev) için `icon_*.png` yok ve bunlar eşya değil; `Sprites.icon` yedek olarak **taş ikonu** çizer (`ui/renderer.py` `_draw_settle`) |
| Düşük | Damlalık ikonu yeni tarzda değil | `ui_ic_dropper` (1.0.0.3.8 Renkler) `_icons37`'de yok; 7 temada özgün çizim görünür |
| Bilgi | Peritick'te karışık ikon | Peritick `fantezi` klasörünü kullanır; orada olmayan 91 ikon `ui_path` sırası gereği `_icons37` (Icons Essential) sürümüyle gelir, özgün `assets/sprites` sürümüyle değil. İstenen bu mu, kullanıcıya sorulmalı |
| Bilgi | Kullanılmayan tema klasörleri | `bit8, cizgi, gece, gercekci, gunduz, kiyamet, minimalist, pastel, retro, vahsi` (1.0.0.3 arayüz temaları) kodda hiçbir yoldan seçilmiyor (`theme_dir` yalnız `t37_*` ve `fantezi` verir) |
| Bilgi | Kodla çizilen, dosyasız alanlar | Topluluk/Yerleşim haritaları (`MapView`, sabit koyu yeşil, temaya uymaz), renk seçici alanları, bar stilleri (`v1037_bars.py`), HUD halkaları. Bunlar yer tutucu değil, tasarım gereği koddan çizilir |
| Bilgi | İkonsuz düğmeler | Uzmanlık Ağacı grup düğmeleri ve İnşa kategori düğmeleri (`_btn("", …)`) yalnız yazılı |
`ui_bar_frame` yalnız Fantezi/Peritick klasöründe olan isteğe bağlı bir çerçevedir (`_theme_file`), eksik değildir.
Kodda geçen öteki `"ui_…"` dizeleri (`ui_scale`, `ui_theme37`, `ui_mode37`, `ui_sounds`) görsel değil ayar adıdır.

## Ekranlar ve kullandıkları görseller
Kısaltma: dokular `ui_` öneksiz yazıldı; "ikon" sütunu dosyadaki `ui_ic_*` sayısı ve örnekleri.

### Menü ve sistem
| Ekran (sınıf, dosya) | Dokular | İkonlar | Dokunuş testi |
|---|---|---|---|
| Ana menü, Yeni/Kayıtlı Dünya, Hakkında, Yükleniyor, Ayarlar (`MenuScreen`, `EnterScreen`, `AboutScreen`, `LoadingScreen`, `OptionsPanel` — `frontend.py`) | enter_desc, enter_frame, enter_input, input, mode_card(_sel), panel, panel_wood, world_card | 22: back, book, chart, gear2, globe, keyboard, layout, palette, play, sound, sun, trash… + mod ikonları | Ayarlar adıyla; menü ekranları ekran adıyla |
| Oynanış Ayarları, Dünyayı Düzenle, Market (`WorldOptionsPanel`, `WorldEditPanel`, `MarketPanel` — `panels6.py`) | input, panel_dark, panel_wood | 6: back, gears, play, reload, save, skull | Oynanış Ayarları |
| Çok Oyunculu, Sohbet, Host, Devralma (`multiplayer.py`) | panel_dark, panel_wood | 12: bluetooth, globe, hand, info, quality, search… | Ad geçmiyor |
| Modlar (`ModManagerPanel`, `mod_manager.py`) | panel_dark | 5: book, hammer, reload, store, web | Ad geçmiyor |
| Başarımlar/İstatistikler, Yedekler (`RecordsPanel`, `BackupPanel` — `records.py`) | (ortak yan panel) | 5: globe, reload, save, stats, trophy | Başarımlar |
| Duraklat, Asansör, Vinç (`PauseMenu`, `ElevatorPanel`, `CranePanel` — `pause.py`) | pause_banner, pause_frame, pause_inset, pbtn_amber/blue/green/red/wood, plank_tile | 11: book, chat, clock, coords, dog, door, handshake, heart, house, play2 | Duraklat, Vinç |
| Ortak yan panel (`SidePanel`, `sidepanel.py`) | input, panel_dark, panel_wood | close, search | Dolaylı |

### Oyun içi HUD
| Parça (dosya) | Dokular | İkonlar |
|---|---|---|
| Çubuk, slotlar, düğmeler (`hud.py`) | btn, btn_red, btn_wood, panel, panel_dark, round, slot, slot_sel | — |
| Mini harita, joystick, düzen düzenleyici (`hud2.py`) | joy_base, minimap_ring, round | — |
| Durum satırı, zırh barı, savaş HUD'u (`hud_v1035.py`, `hud_v1036.py`, `combat_hud.py`) | — | quest |
| İnşa çubuğu (`build.py`) | enter_input, pause_frame | — |
| Yerleştirme çubuğu (`PlaceBar`, `v1037.py`) | panel_dark | rotate, check, close |

### Envanter, üretim ve eşya
| Ekran | Dokular | İkonlar | Dokunuş testi |
|---|---|---|---|
| Envanter, Kese, Sandık, Kamp ateşi, Ölüm (`panels.py`) | panel_dark, panel_wood, parch_inset, parchment, ribbon | 9: dash, eye, heart, house, infinity, medal, save, skull, sprout | Envanter |
| Ekipman, Demirhane (`panels3.py`) | (ortak) | — | Ad geçmiyor |
| Üretim (`CraftPanel`, `craftpanel.py` + `craftui.py`) | pause_frame, btn, btn_wood, input, panel_dark | 15: anvil, bed, food, heart, helmet, house, leaf, list, medal, pick, sword… | Evet |
| Eşya kartı (`ItemDetailPanel`, `itemcard.py`) | panel_dark, panel_wood | close | Evet |
| Ekipman Tezgâhı, Usta Asa (`gear_bench.py`, `staffui.py`) | (ortak) | 10: anvil, chart, check, eye, helmet, reload, shield, sword, trash | Evet |
| Araç penceresi (`VehiclePanel`, `v1037_vehicles.py`) | (BasePanel) | — | Bu turda geçti |

### Yaşam, keşif, topluluk
| Ekran | Dokular | İkonlar | Dokunuş testi |
|---|---|---|---|
| Harita, işaret düzenleme (`panels2.py`) | input, panel_wood, pause_banner, pause_frame, pause_inset | 15: bed, build, chest, compass, eraser, flag, globe2, needle, palette, pin, zoomin, zoomout… | Evet |
| Diyalog, Ticaret, Köy, Evcil Hayvanlar (`panels4.py`) | (BasePanel) | gear | Evet |
| Günlük (`JournalPanel`, `journal.py`) | panel_dark, pause_frame, pause_inset | 13: chart, fish, globe, info, leaf, paw, relic, scroll, skull, sword, trophy… | Evet |
| Sağlık (`HealthPanel`, `healthui.py`) | pause_frame, pause_inset | check, stomach | Evet |
| Karakter (`CharacterPanel`, `panels5.py`, 1.0.0.3.8) | btn_wood(_down), enter_desc, panel_wood, parch_inset, pause_inset, plate, slot | chest, eye, helmet, info, lock, person, sparkle | Evet; görüntü `shots_v1038/character_*.png` |
| Renkler (`RenklerPanel`, `colorpicker.py`, 1.0.0.3.8) | btn_wood(_down), panel_wood, parch_inset, parchment, slot | dropper | Evet; görüntü `shots_v1038/renkler_*.png` |
| Topluluk, Yerleşim, Yerleşim Kur (`v1037.py`) | panel_dark (+ ortak yan panel) | 31: book, build, chest, coin, flag, handshake, house, map, medal, quest, scroll, store, trophy… | Bu turda geçti (Yerleşim Kur adıyla denenmiyor) |
| Yetenekler, Uzmanlık, Büyü Kitabı, Gerçekliği Değiştir, Savaş Kontrolleri (`skills.py`, `mastery_panel.py`, `spellbook.py`, `reality.py`, `combat_controls.py`) | (ortak yan panel) | sparkle, check, book, reload, trash, clock, cloud, flag, lock, pin, sun, grid4, layout | Savaş Kontrolleri dışında evet |
| Yaratıcı (`CreativePanel`, araç çubuğu, `creative.py`) | panel_dark, panel_wood, parchment | grid4, search, sparkle + sekme ikonları; küp ikonları `cube_*` | Evet; görüntü `shots_v1038/creative_*.png` |

## Görsel doğrulama
- 1.0.0.3.8 ekran görüntüleri: `shots_v1038/` (17 dosya: menü, oyun, harita, mağara girişi, Yaratıcı ×5,
  Karakter ×4, Renkler ×3, hedef yazısı düzeni). Üretici `tools/shots_v1038.py`.
- 1.0.0.3.7: `tools/shots_v1037.py`, `tools/shots_v1037_ui.py` (tema ve pencere görüntüleri).
- Bu denetimde görüntüler yeniden üretilmedi ve tek tek göz ile incelenmedi; durum dosya varlığına göredir.

## Gerçek cihaz
Gerçek Android cihazda görsel doğrulama ve dokunuş testi bu turda **yapılmadı**.
