# Kendi Modunu Yap

## Mod nedir?

Mod, oyuna yeni eşya, tarif, doku, canlı, NPC ya da davranış ekleyen küçük bir paket. Modlar yalnızca veri (JSON) ve PNG görsel taşır; kod çalıştıramaz. Açık modlar yeni oluşturulan dünyalara uygulanır; kayıtlı dünya kurulduğu andaki mod verisini saklar.

## 1. Mod dosyası (manifest.json)

Her modun bir kimliği (küçük harf, rakam, nokta, alt çizgi, tire; en çok 48 karakter), adı, sürümü (ör. 1.0.0), türü ve açıklaması olur. game_api her zaman 1'dir.

```json
{
  "id": "orman_tarifleri",
  "name": "Orman Tarifleri",
  "version": "1.0.0",
  "game_api": 1,
  "kind": "content",
  "description": "Lif ve odundan ip tarifi."
}
```

## 2. Mod türleri (kind)

content: yeni eşya ve tarif (Kaynak paketi) · texture: oyun içi dokuları değiştirir · ui: arayüz dokularını (ui_ ile başlayanlar) değiştirir · creature: var olan bir canlıyı temel alan yeni canlı · boss: yeni boss · npc: köylere yeni NPC · behavior: canlıların saldırganlık, çıkma ve kaçma çarpanları.

## 3. Eşya ve tarif ekleme

items en çok 64 eşya: id, name, cat (resource, material, food, other), stack (1-99), value, desc, icon. Yiyecekte food, water, nutr, harm (-100..100). recipes en çok 64 tarif: id, out, n (1-99), needs (en çok 16 malzeme, 1-99 adet), station (yoksa null) ve time (0,1-120 sn). Malzeme ve ürün, oyundaki ya da bu moddaki eşya kimlikleri olmalı.

```json
"items": [{"id": "orman_ipi", "name": "Orman İpi", "cat": "material",
            "stack": 50, "icon": "img/orman_ipi.png"}],
"recipes": [{"id": "ip", "out": "orman_ipi", "n": 2,
              "needs": {"fiber": 3, "wood": 1}, "station": null, "time": 1.0}]
```

## 4. Görseller (PNG)

Her PNG assets listesinde yolu ve SHA-256 özetiyle yazılır (en çok 64 görsel). Yol göreli olmalı, ".." içeremez ve .png ile bitmeli. Doku paketi için textures listesinde sprite (oyundaki doku adı, ör. tree, icon_wood) ve path verilir. SHA-256'yı bilgisayarda: Windows'ta certutil -hashfile dosya.png SHA256, macOS/Linux'ta shasum -a 256 dosya.png.

```json
"assets": [{"path": "img/orman_ipi.png", "sha256": "<64 haneli özet>"}],
"textures": [{"sprite": "tree", "path": "img/agac.png"}]
```

## 5. Canlı, boss, NPC ve davranış

creatures (en çok 16): id, name, base (var olan canlı, ör. wolf), biomes (ör. ["green_forest"]), weight 0,05-5, hp 0,25-10, speed 0,25-3, damage 0-10, isteğe bağlı sprite. npcs (en çok 32): name, prof (var olan meslek), line (söz). behavior: aggro, spawn, flee 0,25-3 ve passive (true/false).

```json
"creatures": [{"id": "gri_kurt", "name": "Gri Kurt", "base": "wolf",
               "biomes": ["snowy_forest"], "hp": 1.5}]
```

## 6. Paketleme ve yayınlama

manifest.json'u ve görselleri assets klasörüne koyarak (ör. assets/img/orman_ipi.png) tek bir .zip yap; zipte bunlardan başka dosya olmamalı. Uzantısını .wfmod olarak değiştir (paket en çok 8 MB, her görsel en çok 512 KB). Dosyayı HTTPS ile erişilen bir yere koy (ör. GitHub). Sonra bir katalog dosyası yaz: schema 1 ve mods listesinde modun bilgileri ile package_url (.wfmod adresi). Katalog en çok 512 KB olmalı.

```json
{
  "schema": 1,
  "mods": [{"id": "orman_tarifleri", "name": "Orman Tarifleri",
            "version": "1.0.0", "game_api": 1, "kind": "content",
            "package_url": "https://.../orman_tarifleri.wfmod"}]
}
```

## 7. Oyunda deneme

Modlar > Kaynaklar'a katalog adresini ekle, Katalog'da Kaynakları yenile'ye bas, modu indir ve Yüklü Modlar'da Aç'a bas. Yeni bir dünya oluşturup dene. Hata olursa oyun nedenini Türkçe yazar (ör. "Tarif malzemesi geçersiz"). Örnek modları kur düğmesi hazır üç modu kurar; onları inceleyerek başlayabilirsin. Modlu dünyalar şimdilik çok oyunculuya açılamaz.
