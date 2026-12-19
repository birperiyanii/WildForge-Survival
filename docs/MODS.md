# Mod Yöneticisi — JSON Tarif Modları

v1.0.0.3.2 mod yöneticisi, HTTPS JSON kataloğundan veri okur. Modlar Python veya başka bir kod çalıştıramaz; dosya, görsel, eşya ya da oyun mekaniği ekleyemez. İlk sürüm mevcut eşyalar için yeni üretim tarifleri ekler.

## Katalog biçimi

Katalog adresi HTTPS olmalı ve en fazla 512 KB UTF-8 JSON döndürmelidir. Bir katalog şu biçimdedir:

```json
{
  "schema": 1,
  "mods": [
    {
      "id": "forest_recipes",
      "name": "Orman Tarifleri",
      "version": "1.0.0",
      "game_api": 1,
      "description": "Mevcut eşyalar için yeni tarifler.",
      "recipes": [
        {
          "id": "rope_from_vines",
          "out": "rope",
          "n": 2,
          "needs": {"fiber": 2, "wood": 1},
          "station": null,
          "time": 1.0
        }
      ]
    }
  ]
}
```

Her mod en fazla 64 tarif tanımlayabilir. Tarif kimlikleri mod kimliğiyle ad alanına alınır; örnekte kayıt kimliği `forest_recipes:rope_from_vines` olur. `out` ve `needs` değerleri oyundaki mevcut eşya kimlikleri olmalı. `station`, mevcut bir üretim istasyonu ya da `null` olabilir. Süre 0,1–120 saniye, ürün ve malzeme sayıları 1–99 aralığındadır. `game_api` değeri 1 olmalıdır.

## Kullanım ve kayıtlar

Ana Menü > Modlar bölümünden HTTPS katalog adresi eklenir, katalog yenilenir ve mod yüklenir. “Aç” seçeneği yalnızca daha sonra oluşturulacak dünyaları etkiler. Modlu her dünya, kullandığı doğrulanmış manifest kopyalarını kendi kayıt dosyasında saklar. Kurulu modun kaldırılması veya güncellenmesi kayıtlı dünyadaki tarifleri değiştirmez.

Modlu dünyalar bu sürümde LAN, Bluetooth veya internet çok oyunculusuna açılamaz. Mod yöneticisi yalnızca katalog JSON'u alır; dosya arşivi indirmez.
