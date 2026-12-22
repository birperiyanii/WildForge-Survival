# Emekler ve lisans notları

v1.0.0.3.6'daki *Fantezi* görünümü ve yeni nesnelerin ikonları, oyunun sahibinin gönderdiği şu paketlerden
üretildi (`tools/make_v1036_fantasy.py`). Ham paket dosyaları depoda yok; yalnız oyunun kullandığı kareler var.

| Paket | Yapımcı | Not |
|---|---|---|
| Raven Fantasy Icons | (pakette ad yok) | Satın alma notu var, ayrı lisans metni gelmedi |
| 16x16 Icon Pack | Omar Ibrahem | Ham dosyalar yeniden dağıtılamaz; anılmak rica ediliyor |
| Icons Essential | Crusenho | CC BY 4.0: yapımcının adı anılmalı |
| RPG UI pack (Demo) | Franuka | Yapımcıya bağlantı verilmeli; paket olduğu gibi dağıtılamaz |
| Pixel UI pack 3 | (pakette ad yok) | Lisans metni gelmedi |
| Pixel-RPG Animated HUD | Snoblin | Ayrıntı README.pdf içinde |
| Cozy UI Sounds | Spaceyyy | Anılmak rica ediliyor; ham sesler yeniden dağıtılamaz |
| Effect and FX Pixel, Spell effects of wings and skill | (pakette ad yok) | Lisans metni gelmedi |
| 72 Character Free | (pakette ad yok) | Lisans metni gelmedi |
| Fruits & Vegetables | (pakette ad yok) | Lisans metni gelmedi |

Kullanılmayan: Cute Fantasy Icons Free (yalnız ticari olmayan kullanıma izin veriyor), Cryos Mini Items,
Spells effect of separation and decoration 4. Ayrıntı: docs/VARLIK_PAKETLERI.md.

## v1.0.0.3.7

- Arayüz ikonlarının hepsi (`ui_ic_*`): **Icons Essential**, Crusenho (https://crusenho.itch.io), CC BY 4.0.
  Pakette karşılığı olmayanlar aynı tarzda çizildi (`tools/make_v1037_icons.py`). Paket ikonları
  `assets/source/icons_essential/` altında (lisans izin veriyor), 4 kat büyütüldü.
- Eşya ikonlarının hepsi (`icon_*`): **16x16 Icon Pack**, Omar Ibrahem (https://omar-ibrahem.itch.io).
  Karşılığı olanlar paketten ya da malzeme rengine boyanarak; olmayanlar aynı tarzda çizildi
  (`tools/make_v1037_items.py`). Ham paket depoda yok.
- Arayüz temaları (7 tema × Klasik/Gündüz/Gece) oyun için çizildi (`tools/make_v1037_themes.py`).
