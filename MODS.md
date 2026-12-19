# WildForge içerik modları

Mod oyuncusu katalog URL'sini oyun içindeki **Mod Yöneticisi** ekranına bir kez ekler, sonra mod kartındaki **İndir** ve **Aç** düğmelerine dokunur. Etkin modlar yeni dünyalara eklenir; kayıt, kullandığı mod tanımlarını içinde saklar.

## Üç canlı deneme modu

Mod Yöneticisi'ndeki **Örnekleri kur** düğmesi internet gerektirmeden üç küçük örnek ekler: **Toplayıcı Paketi** (Güneş Meyvesi), **Çakmaktaşı Paketi** (taştan Çakmaktaşı üretip meşale yapma) ve **Yol Azığı Paketi** (çalışma tezgâhı yemeği). Her birini ayrı ayrı **Aç/Kapat** yapabilirsin. Açık modlar yeni dünyaya uygulanır; açık dünyayı etkilemez. Denemek için modları açıp yeni dünya oluştur; kapatıp başka bir yeni dünya başlatınca o modun tarif ve eşyaları yüklenmez.

## Mod paketi

`.wfmod`, ZIP biçiminde bir dosyadır. Yalnızca `manifest.json` ve manifestte listelenen PNG görselleri içerebilir. Mod paketi en fazla 8 MB, tek bir görsel 512 KB olabilir. Görsel yolları `..` içeremez; her görsel SHA-256 özetiyle doğrulanır.

```json
{
  "id": "forest_extras",
  "name": "Orman Ekleri",
  "version": "1.0.0",
  "game_api": 1,
  "description": "Yeni kaynak ve tarif",
  "items": [
    {"id": "moon_berry", "name": "Ay Meyvesi", "cat": "food", "stack": 20,
     "value": 4, "food": 8, "desc": "Parlayan bir orman meyvesi.", "icon": "items/moon_berry.png"}
  ],
  "recipes": [
    {"id": "moon_rope", "out": "rope", "n": 2,
     "needs": {"fiber": 2, "wood": 1}, "station": null, "time": 1.0}
  ],
  "assets": [
    {"path": "items/moon_berry.png", "sha256": "<64 küçük harfli hex karakter>"}
  ]
}
```

Arşivde görsel `assets/items/moon_berry.png` yolunda, manifest ise kökte `manifest.json` olmalıdır. Katalog JSON biçimi `{"schema":1,"mods":[...]}`; mod kartının paketi indirebilmesi için mod tanımına `"package_url":"https://.../forest_extras.wfmod"` eklenir. Katalog ve paket HTTPS üzerinden sunulmalıdır.

Bu sürüm veri içerik modlarıdır: yeni basit eşya tanımları, tarifler ve ikonlar ekler. Python kodu veya çalıştırılabilir eklenti yüklemez. Yeni yapı mekaniği, canlı türü ve oyun kuralı kancaları bu API'de henüz yoktur.
