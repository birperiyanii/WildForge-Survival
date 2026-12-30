"""v1.0.0.3.5 "Kendi Modunu Yap" rehberi (kullanıcı: oyuncuların kendi modlarını nasıl yapacağı yazmıyor).

Mod Yöneticisi'nde ayrı bir sekmede ve docs/MODS.md'de aynı metin gösterilir. Metin game/mods.py'deki
doğrulama kurallarıyla aynıdır (alan adları, sınırlar); kurallar değişirse burası da güncellenmelidir."""

SECTIONS = (
    ("Mod nedir?",
     "Mod, oyuna yeni eşya, tarif, doku, canlı, NPC ya da davranış ekleyen küçük bir paket. Modlar yalnızca "
     "veri (JSON) ve görsel taşır; kod çalıştıramaz. Her mod her dünyada kapalı gelir, istediğin dünyada "
     "Modlar sekmesinden açılır. En kolay yol soldaki Yapay Zekâ ile Yap bölümüdür.", None),
    ("1. Mod dosyası (manifest.json)",
     "Her modun bir kimliği (küçük harf, rakam, nokta, alt çizgi, tire; en çok 48 karakter), adı, sürümü "
     "(ör. 1.0.0), türü ve açıklaması olur. game_api her zaman 1'dir.",
     '{\n  "id": "orman_tarifleri",\n  "name": "Orman Tarifleri",\n  "version": "1.0.0",\n'
     '  "game_api": 1,\n  "kind": "content",\n  "description": "Lif ve odundan ip tarifi."\n}'),
    ("2. Mod türleri (kind)",
     "content: yeni eşya ve tarif (Kaynak paketi) · texture: oyun içi dokuları değiştirir · ui: arayüz "
     "dokularını (ui_ ile başlayanlar) değiştirir · creature: var olan bir canlıyı temel alan yeni canlı · "
     "boss: yeni boss · npc: köylere yeni NPC · behavior: canlıların saldırganlık, çıkma ve kaçma çarpanları.",
     None),
    ("3. Eşya ve tarif ekleme",
     "items en çok 64 eşya: id, name, cat (resource, material, food, other), stack (1-99), value, desc, icon. "
     "Yiyecekte food, water, nutr, harm (-100..100). recipes en çok 64 tarif: id, out, n (1-99), needs "
     "(en çok 16 malzeme, 1-99 adet), station (yoksa null) ve time (0,1-120 sn). Malzeme ve ürün, oyundaki ya "
     "da bu moddaki bir eşyanın Türkçe adı ya da kimliği olmalı. Silah, alet, zırh ya da takı için base alanına "
     "oyundaki benzerinin adını yaz; damage, defense, durability, power ve speed onun kaç katı olacağıdır.",
     '"items": [{"id": "orman_ipi", "name": "Orman İpi", "cat": "material",\n'
     '            "stack": 50, "icon": "img/orman_ipi.png"}],\n'
     '"recipes": [{"id": "ip", "out": "orman_ipi", "n": 2,\n'
     '              "needs": {"fiber": 3, "wood": 1}, "station": null, "time": 1.0}]'),
    ("4. Görseller",
     "En kolayı eşyanın içine çizmek: pixels 16 satır ve her satır 16 harf, palette harflerin rengidir, nokta "
     "boşluktur. İstersen look (oyundaki bir eşya) ve color ile onun başka renkte çizimini de kullanabilirsin. "
     "PNG kullanacaksan paket yapman gerekir: her PNG assets listesinde yolu ve SHA-256 özetiyle yazılır (en çok 64 görsel). Yol göreli olmalı, "
     "\"..\" içeremez ve .png ile bitmeli. Doku paketi için textures listesinde sprite (oyundaki doku adı, ör. "
     "tree, icon_wood) ve path verilir. SHA-256'yı bilgisayarda: Windows'ta certutil -hashfile dosya.png SHA256, "
     "macOS/Linux'ta shasum -a 256 dosya.png.",
     '"assets": [{"path": "img/orman_ipi.png", "sha256": "<64 haneli özet>"}],\n'
     '"textures": [{"sprite": "tree", "path": "img/agac.png"}]'),
    ("5. Canlı, boss, NPC ve davranış",
     "creatures (en çok 16): id, name, base (var olan canlı, ör. wolf), biomes (ör. [\"green_forest\"]), "
     "weight 0,05-5, hp 0,25-10, speed 0,25-3, damage 0-10, isteğe bağlı size, color, drops ve boss. npcs (en çok 32): name, prof "
     "(var olan meslek), line (söz). behavior: aggro, spawn, flee 0,25-3 ve passive (true/false). rules: oynanış "
     "ayarının adı ve seçeneği. Kaynak paketi (content) bunların hepsini tek dosyada taşıyabilir.",
     '"creatures": [{"id": "gri_kurt", "name": "Gri Kurt", "base": "wolf",\n'
     '               "biomes": ["snowy_forest"], "hp": 1.5}]'),
    ("6. Paketleme ve yayınlama",
     "manifest.json'u ve görselleri assets klasörüne koyarak (ör. assets/img/orman_ipi.png) tek bir .zip yap; "
     "zipte bunlardan başka dosya olmamalı. Uzantısını .wfmod olarak değiştir (paket en çok 8 MB, her görsel en çok "
     "512 KB). "
     "Dosyayı HTTPS ile erişilen bir yere koy (ör. GitHub). Sonra bir katalog dosyası yaz: schema 1 ve mods "
     "listesinde modun bilgileri ile package_url (.wfmod adresi). Katalog en çok 512 KB olmalı.",
     '{\n  "schema": 1,\n  "mods": [{"id": "orman_tarifleri", "name": "Orman Tarifleri",\n'
     '            "version": "1.0.0", "game_api": 1, "kind": "content",\n'
     '            "package_url": "https://.../orman_tarifleri.wfmod"}]\n}'),
    ("7. Oyunda deneme",
     "Yüklü Modlar'da Dosyadan Yükle ile .json ya da .wfmod dosyanı seç; yazıyı kopyaladıysan Panodan Yapıştır'a "
     "bas. Katalog adresin varsa Kaynaklar'a ekleyip Katalog'dan da indirebilirsin. Sonra yeni dünyada Oynanış "
     "Ayarları > Modlar'dan aç ve dene. Hata olursa oyun nedenini Türkçe yazar (ör. \"Tarif malzemesi geçersiz\"). "
     "Örnek modları kur düğmesi hazır üç modu kurar; onları inceleyerek başlayabilirsin. Modlu dünyalar şimdilik "
     "çok oyunculuya açılamaz.", None),
)


def markdown():
    out = ["# Kendi Modunu Yap", ""]
    for head, text, code in SECTIONS:
        out += ["## " + head, "", text, ""]
        if code:
            out += ["```json", code, "```", ""]
    return "\n".join(out)
