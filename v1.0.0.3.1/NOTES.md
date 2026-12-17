# v1.0.0.3.1 (çalışma notu)

## Bu turda yapılanlar
- Çok oyunculu (host/misafir) uzak mesafe oynanışı için ağ tarafı iyileştirmesi:
  - Kayıtlı misafir yeniden bağlandığında konumu korunur (uzak mesafe/host derinlikte olsa bile zorla hosta ışınlanmaz).
  - Host katman değiştirdiğinde misafir zorla aynı katmana çekilmez (farklı kat bağımsızlığı için zorlayıcı senkron kaldırıldı).
  - Misafir görüş/stream yarıçapı genişletildi (`VIEW_W/H: 30x20 -> 48x32`) ve chunk senkronu misafir merkezli kalmaya devam ediyor.

## Kalan mimari sınır
- Motor tek aktif `depth/layer` ile çalıştığı için host ve misafir **tam bağımsız farklı katlarda** eşzamanlı tam simülasyon/world-sync alamaz (protokol + oyun durumu refaktörü gerekir). Bu turda zorla katman senkronu kaldırıldı; aynı katmanda uzak oynanış iyileştirildi.

## Dokunulan dosya
- `game/net/session.py`

## Ayarlar menüleri (odak #1)
- `ui/frontend.py` OptionsPanel yeniden düzenlendi: Genel, Görüntü, Ses, Kontroller, Erişilebilirlik, Dil, Beta, Modlar sekmeleri.
- Genel: öğretici modu + temel genel ayarlar.
- Video: kalite/parlaklık/FOV/UI-yazı boyutu.
- Ses: genel + müzik + SFX + çevresel + blok + düşman mob + dost canlı + oyuncu + hava durumu kanalları.
- Kontroller: dokunmatik (tuş boyutu/sol el/D-pad/yerleşim), Klavye+Fare modu seçimi, Gamepad (beta) aç/kapat.
- Erişilebilirlik: açıklamalı alt yazı, tüm sesler için alt yazı, görsel efekt aç/kapat, hava durumunu gizle.
- Dil: TR varsayılan + EN (hazırlık) altyapısı.
- Beta: deneysel özellik anahtarları (kalıcı ayar).
- Modlar: `user_data_dir/mods` tarama, `mod.json` okuma, mod aç/kapat listesi.
- `main.py`: yeni varsayılan ayarlar, ses kanalı hesaplama, altyazı kuyruğu (`push_subtitle`) ve oyun içi altyazı etiketi eklendi. Klavye+Fare modunda dokunmatik kontroller gizleme/D-pad gizleme kancası eklendi.

## Oynanış / kurallar (bu tur)
- `game/config.py`: 1 gün = 24 dk (`DAY_LENGTH=1440`), açlık/susuzluk 2 oyun gününe yayıldı, idle/deep-sleep sabitleri eklendi.
- `game/game_state.py`: hareketsizlikte daha yavaş açlık/susuzluk, hareketsizken otomatik açlık/susuzluk ölümü engeli, 24 dk hareketsizlikte derin uyku, 3 ücretsiz derin uyku hakkı, bedroll ile 7 koruma şarjı, save/load alanları.
- Acımasız modda ölüm -> hayalet seyirci modu (temel).
- `game/modes.py`: dünya özelleştirme/hile kural anahtarları eklendi (fire_spread, tnt_explosions, mob_loot, natural_regen, sleep_skip_night, immediate_respawn, friendly_fire, keep_inventory, corpse_loot).
- `immediate_respawn` ve `natural_regen` oyun mantığına bağlandı (diğer anahtarlar altyapı olarak hazır).
