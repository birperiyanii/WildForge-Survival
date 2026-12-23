# 1.0.0.3.9 — Karo yükseklik, arazi hafızası, fizik ve yerel kurallar

Kullanıcı onayı: 2026-12-23 13:21 (yükseklik, kazma, doğal arazi, yerel kurallar), 13:26–13:28 (daraltılmış fizik),
13:33 (yıldırım elementi 1 Ametist). Plan: /mnt/project-files/wildforge/v1.0.0.3.9/PLAN.md.

## Modüller (diğer sürümlerin dosyalarına dokunmamak için hepsi game/v1039/ altında)
- `terrain.py` — her yüzey karosunun yüksekliği (-4..+4). Doğal arazi tohumdan; komşu fark en çok 1. Eski kayıtta
  gezilmiş chunk'lar düz. Oyuncu değişiklikleri chunk chunk kayıtta (`terrain39`), değişiklik günlüğü 1500 satır.
- `ground.py` — Kürek ile kaz (0 → -2), Kazma ile taş katman (-2 → -4) ve alttaki mağaraya delme; Toprak, Kum, Kil,
  Çakıl ya da Taş ile yükseltme; kökler (balta), sert ve sıkışık damarlar; 1 seviye rampa, 2+ duvar, düşme hasarı;
  Merdiven, Halat, Destek Kirişi; düz olmayan yere yapı konmaz; çökme ve kayma; yağmur suyu, kanal akışı, gölet
  boşaltma ve kalıntılar; çok yürünen çimenin patikaya dönmesi. Çok oyunculu: Host değişiklikleri sırayla yollar,
  misafirin düşmesini ve duvara tırmanmasını Host denetler.
- `physics.py` — sudaki eşya akıntıyla sürüklenir; ağaç ve ahşap yapılar yalnız lav, yanan ağaç ya da yanan yapıya
  2 karo içinde tutuşur (kamp ateşi yakmaz, "yangın yayılır" kuralı kapalıysa hiç); Meşale ile ahşap duvar/çite iki
  dokunuş; buz 2 karo içindeki ısıyla erir; kanal suyu yangını söndürür. Basınç plakasına bırakılan taş kapıları açık
  tutmaz (kullanıcı 2026-12-23 16:16: "Hayır, tutmasın").
- `zones.py` — manyetik bölge (pusula ve harita yönü şaşar, demir/çelik zırh yavaşlatır), yoğun sis (görüş, geç fark
  edilme; ışık ya da Görüş İksiri açar), yeraltı hava akımı (gizli duvar yönü), Mana Kaynağı (%30 güç, %30 ucuz) ve
  Büyüsüz bölge (yarı güç). Girişte mesaj ve Günlük kaydı.
- `__init__.py` — Kristal İşleme Masası'nda yıldırım elementi: 2 Altın Külçe yerine 1 Ametist.

## Paylaşılan dosyalarda küçük dokunuşlar
- `ui/panels2.py` (Harita): yön oku ve yön yazısı `compass_facing()` ile (manyetik bölge).
- `tools/uitest.py`: v1039 adımları (kazma, doldurma, meşale, bölge mesajı, yıldırım = Ametist).

## Yeni dosyalar
- Sesler: `assets/sounds/dig_soil|dig_sand|dig_clay|dig_stone.wav` (`tools/make_v1039_sounds.py`).
- İkonlar (onaylı 16x16 tarz): Toprak, Çakıl, Kök, Destek Kirişi, Merdiven (`tools/make_v1039_icons.py`).
- Klasik dünya çizimleri: Merdiven, Destek Kirişi, Halat kazığı (`tools/make_v1039_world.py`).

## 1.0.0.3.8'in son hâline taşınırken
- Doku paketleri (`tools/make_style_packs.py`) yeni dünya çizimleri ve ikonlar için yeniden üretilmeli
  (`tests/test_v1002_appearance.py` her paketin her çizimi içermesini ister; 1.0.0.3.8'in `mine_entrance.png`'si de
  bugün eksik).
- Yamaç, gölge, katman renkleri, sis görünümü ve haritada kazılmış/yükseltilmiş alan izi 1.0.0.3.8 görselleri bitince.
