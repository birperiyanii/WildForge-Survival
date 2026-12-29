"""Merkezi eşya verisi. Kimlikler (anahtarlar) görünen adlardan bağımsızdır;
ileride dil desteği için yalnızca "name"/"desc" alanları çevrilir.

Alanlar (hepsi zorunlu değil):
  name, desc, cat (kategori), stack (azami istif; 1 = istiflenmez),
  material (üretim malzemesi mi), durability (azami dayanıklılık),
  hold (elde tutulur mu), place (yerleştirilince oluşan yapı türü),
  food / water / harm (tüketim etkileri), tool / power / damage / reach,
  returns (tüketince geri kalan eşya), use (özel kullanım davranışı)
Görsel temsil: ui/sprites.py içindeki ikon fonksiyonu eşya kimliğiyle eşleşir."""

ITEMS = {
    # Kaynaklar
    "wood":     {"name": "Odun", "cat": "resource", "stack": 50, "material": True,
                 "desc": "Ağaç kesilerek elde edilir."},
    "stone":    {"name": "Taş", "cat": "resource", "stack": 50, "material": True,
                 "desc": "Kayalar kırılarak ya da çakıllardan elde edilir."},
    "fiber":    {"name": "Bitki Lifi", "cat": "resource", "stack": 50, "material": True,
                 "desc": "Çalı ve uzun otlardan toplanır."},
    "flower":   {"name": "Kır Çiçeği", "cat": "resource", "stack": 30, "material": True,
                 "desc": "Çayırlarda açar. Bitkisel ilaçlarda kullanılır."},
    "moss":     {"name": "Yosun", "cat": "resource", "stack": 30, "material": True,
                 "desc": "Sık ormanın nemli zemininden toplanır. Yaraları sarmaya yarar."},
    "sand":     {"name": "Kum", "cat": "resource", "stack": 50, "material": True,
                 "desc": "Çöl kumtaşlarından. İleride cam ve harç yapımında kullanılacak."},
    "clay":     {"name": "Kil", "cat": "resource", "stack": 50, "material": True,
                 "desc": "Bataklık ve dağ yataklarından. İleride çömlek ve tuğla için."},
    "copper_ore": {"name": "Bakır Cevheri", "cat": "resource", "stack": 50, "material": True,
                   "desc": "Kayalık dağların yüzeyindeki cevherli kayalardan. Eritme v0.3.0 ile gelecek."},
    "poison_herb": {"name": "Zehirli Ot", "cat": "resource", "stack": 20, "material": True,
                    "desc": "Tropikal ormanda yetişir. Panzehir yapımında kullanılır; çıplak elle dokunma!"},
    "obsidian": {"name": "Obsidyen", "cat": "resource", "stack": 30, "material": True,
                 "desc": "Volkanik camsı taş. Çok keskin; ileride özel aletlerde kullanılacak."},
    "crystal_shard": {"name": "Kristal Parçası", "cat": "resource", "stack": 30, "material": True,
                      "desc": "Volkanik bölgedeki parlayan kristallerden. Nadir ve değerli."},
    "ash":      {"name": "Kül", "cat": "resource", "stack": 50, "material": True,
                 "desc": "Volkanik kül. İleride gübre ve sabun yapımında."},
    # --- v0.2.0 maden kaynakları (eritme ve işleme v0.3.0'da)
    "tin_ore":  {"name": "Kalay Cevheri", "cat": "resource", "stack": 50, "material": True, "ore": True,
                 "desc": "Yüzey altı ve sığ madenlerde. Bronz için gerekecek."},
    "iron_ore": {"name": "Demir Cevheri", "cat": "resource", "stack": 50, "material": True, "ore": True,
                 "desc": "Sığ madenlerde ve derin mağaralarda yaygın."},
    "coal":     {"name": "Kömür", "cat": "resource", "stack": 50, "material": True, "ore": True, "fuel": 90,
                 "desc": "Kamp ateşinde odundan uzun yanar. Ormanlık ve bataklık bölgelerin altında bol."},
    "silver_ore": {"name": "Gümüş Cevheri", "cat": "resource", "stack": 50, "material": True, "ore": True,
                   "desc": "Nadir. Karlı bölgelerin altında ve donmuş mağaralarda daha sık."},
    "gold_ore": {"name": "Altın Cevheri", "cat": "resource", "stack": 50, "material": True, "ore": True,
                 "desc": "Nadir. Çöllerin altında daha sık bulunur."},
    "diamond":  {"name": "Elmas", "cat": "resource", "stack": 20, "material": True, "ore": True, "gem": True,
                 "desc": "Destansı. Antik yeraltı ve özel derinliklerde."},
    "emerald":  {"name": "Zümrüt", "cat": "resource", "stack": 20, "material": True, "ore": True, "gem": True,
                 "desc": "Destansı. Tropikal ve sık ormanların derinliklerinde."},
    "ruby":     {"name": "Yakut", "cat": "resource", "stack": 20, "material": True, "ore": True, "gem": True,
                 "desc": "Destansı. Volkanik bölgelerin altında daha sık."},
    "sapphire": {"name": "Safir", "cat": "resource", "stack": 20, "material": True, "ore": True, "gem": True,
                 "desc": "Destansı. Karlı dağların altında ve donmuş mağaralarda."},
    "amethyst": {"name": "Ametist", "cat": "resource", "stack": 30, "material": True, "ore": True, "gem": True,
                 "desc": "Nadir. Derin mağaralar ve kristal mağaralarında."},
    "crystal_ore": {"name": "Kristal Cevheri", "cat": "resource", "stack": 20, "material": True, "ore": True,
                    "desc": "Efsanevi. Yalnızca kristal ve donmuş mağaralarda."},
    "starstone": {"name": "Yıldız Taşı", "cat": "resource", "stack": 10, "material": True, "ore": True, "gem": True,
                  "desc": "Efsanevi ve çok nadir. Özel derinlik bölgelerinde."},
    "ancient_coin": {"name": "Antik Sikke", "cat": "resource", "stack": 50, "artifact": True,
                     "desc": "Unutulmuş bir uygarlığın parası. Koleksiyona değer."},
    "relic":    {"name": "Antik Eser", "cat": "resource", "stack": 5, "artifact": True,
                 "desc": "Arkeolojik bir buluntu. Keşif günlüğüne kaydedilir."},
    # Üretim malzemeleri
    "rope":     {"name": "Halat", "cat": "material", "stack": 30, "material": True,
                 "desc": "Liflerin örülmesiyle yapılır. Gelişmiş üretimlerde kullanılır."},
    # Yiyecekler
    "berry":    {"name": "Orman Meyvesi", "cat": "food", "stack": 20,
                 "food": 10, "water": 4, "nutr": 6, "desc": "Biraz doyurur, biraz da susuzluk giderir."},
    "mushroom": {"name": "Mantar", "cat": "food", "stack": 20,
                 "food": 14, "nutr": 8, "desc": "Kahverengi şapkalı yenilebilir mantar."},
    "toxic_mushroom": {"name": "Zehirli Mantar", "cat": "food", "stack": 20, "food": 4, "poison": True,
                       "desc": "Kırmızı benekli şapka: yenirse zehirler!"},
    "acorn":    {"name": "Meşe Palamudu", "cat": "food", "stack": 30, "food": 5, "nutr": 4,
                 "desc": "Meşe ve yaprak yığınlarından. Az ama güvenli besin."},
    "cactus_flesh": {"name": "Kaktüs Özü", "cat": "food", "stack": 20, "food": 6, "water": 14, "nutr": 3,
                     "desc": "Çölde hayat kurtarır: hem besler hem susuzluğu giderir."},
    "winter_berry": {"name": "Kış Meyvesi", "cat": "food", "stack": 20, "food": 9, "water": 3, "nutr": 7,
                     "desc": "Karlı ormandaki çalılarda kışın da olgunlaşır."},
    "coconut":  {"name": "Hindistan Cevizi", "cat": "food", "stack": 10, "food": 10, "water": 18, "nutr": 6,
                 "desc": "Palmiyelerden düşer. Sütü güvenle içilebilir."},
    "banana":   {"name": "Muz", "cat": "food", "stack": 20, "food": 16, "water": 2, "nutr": 10,
                 "desc": "Muz ağaçlarından. Hızlı enerji."},
    "tropical_fruit": {"name": "Tropikal Meyve", "cat": "food", "stack": 20, "food": 12, "water": 8, "nutr": 9,
                       "desc": "Sulu ve tatlı bir orman meyvesi."},
    "glow_mushroom": {"name": "Parlayan Mantar", "cat": "food", "stack": 20, "food": 8, "nutr": 6, "stamina": 45,
                      "desc": "Mantar Ormanı'nın özel mantarı: yorgunluğu hemen giderir."},
    "purple_mushroom": {"name": "Mor Mantar", "cat": "food", "stack": 20, "food": 5, "poison": True,
                        "desc": "Güzel ama zehirli! Yenirse zehirler."},
    "raw_meat": {"name": "Çiğ Et", "cat": "food", "stack": 10,
                 "food": 8, "harm": 4, "nutr": 5, "contam": 25,
                 "desc": "Çiğ yemek mideyi bozar. Kamp ateşinde pişir."},
    "cooked_meat": {"name": "Pişmiş Et", "cat": "food", "stack": 10,
                    "food": 38, "nutr": 25, "desc": "Çok doyurucu ve besleyici."},
    # İçecekler
    "bowl_water": {"name": "Kase Su", "cat": "drink", "stack": 5, "water": 30, "contam": 20,
                   "returns": "wooden_bowl", "desc": "Kaynatılmamış göl suyu. Kamp ateşinde kaynatılabilir."},
    "boiled_water": {"name": "Kaynamış Su", "cat": "drink", "stack": 5, "water": 35,
                     "returns": "wooden_bowl", "desc": "Güvenli içme suyu."},
    # Tedavi
    "bandage":  {"name": "Basit Bandaj", "cat": "medical", "stack": 10, "treat": True,
                 "desc": "Kesikleri sarar (kanamayı durdurur), ezilmeyi hızlandırır."},
    "herbal_remedy": {"name": "Bitkisel İyileştirici", "cat": "medical", "stack": 5, "treat": True, "heal": 10,
                      "desc": "Soğuk algınlığı ve mide rahatsızlığına iyi gelir. +10 can."},
    "medicine": {"name": "Temel İlaç", "cat": "medical", "stack": 5, "treat": True, "heal": 15,
                 "desc": "Enfekte yara ve enfeksiyonu tedavi eder. +15 can."},
    "antidote": {"name": "Panzehir", "cat": "medical", "stack": 5, "treat": True,
                 "desc": "Zehirlenmeyi hemen durdurur."},
    # Araçlar ve silahlar
    "axe":      {"name": "Basit Balta", "cat": "tool", "stack": 1, "tool": "axe", "hold": True,
                 "power": 3, "damage": 3, "durability": 60, "desc": "Ağaçları hızlı keser."},
    "pickaxe":  {"name": "Basit Kazma", "cat": "tool", "stack": 1, "tool": "pickaxe", "hold": True,
                 "power": 3, "damage": 2, "durability": 120, "desc": "Kayaları ve maden damarlarını kırmak için gerekli."},
    "club":     {"name": "Ahşap Sopa", "cat": "weapon", "stack": 1, "hold": True,
                 "damage": 4, "durability": 50, "desc": "Basit bir savunma aracı."},
    "spear":    {"name": "Ahşap Mızrak", "cat": "weapon", "stack": 1, "hold": True,
                 "damage": 6, "reach": 14, "durability": 40, "desc": "Uzun menzilli av aracı."},
    # Diğer
    "wooden_bowl": {"name": "Ahşap Kase", "cat": "other", "stack": 5, "use": "fill_water",
                    "desc": "Suya yakınken Kullan: kaseyi suyla doldurur."},
    # Yapılar (yerleştirilebilir)
    "torch":    {"name": "Meşale", "cat": "tool", "stack": 1, "tool": "light", "hold": True, "light": 175,
                 "power": 1, "damage": 1, "durability": 240, "burn": True,
                 "desc": "Elde tutulunca karanlıkta çevreni aydınlatır. Karanlıkta yandıkça biter."},
    "miner_lantern": {"name": "Madenci Feneri", "cat": "tool", "stack": 1, "tool": "light", "hold": True,
                      "light": 230, "power": 1, "damage": 1, "durability": 900, "burn": True,
                      "desc": "Gizli tariften. Meşaleden güçlü ve uzun ömürlü."},
    "recipe_scroll": {"name": "Eski Tarif Parşömeni", "cat": "other", "stack": 5, "scroll": True,
                      "desc": "Kullan: unutulmuş bir tarifi öğrenirsin."},
    "rail":     {"name": "Ray", "cat": "placeable", "stack": 50, "place": "rail",
                 "desc": "Maden arabası için ray. Yan yana koyunca birleşir, köşe yapar."},
    "minecart": {"name": "Maden Arabası", "cat": "placeable", "stack": 2, "place": "minecart",
                 "desc": "Rayın üstüne koy, Vur/Topla ile bin/in. Joystick ile yön seç."},
    "elevator": {"name": "Asansör", "cat": "placeable", "stack": 4, "place": "elevator",
                 "desc": "Keşfettiğin katmanlar arasında taşır. Gittiğin katmana da bir asansör kurulur."},
    "rail_stop": {"name": "Ray Durağı", "cat": "placeable", "stack": 10, "place": "rail_stop",
                  "desc": "Rayın üstüne koy: araba burada durur."},
    "campfire": {"name": "Kamp Ateşi", "cat": "placeable", "stack": 5,
                 "place": "campfire", "desc": "Işık verir, et pişirir. Odunla yakılır."},
    "workbench": {"name": "Çalışma Tezgâhı", "cat": "placeable", "stack": 2,
                  "place": "workbench", "desc": "Yanındayken gelişmiş tarifler açılır."},
    "wood_roof": {"name": "Ahşap Çatı", "cat": "placeable", "stack": 30,
                  "place": "wood_roof", "desc": "Barınağın üstünü kapatır. İçerideyken saydamlaşır."},
    "bed":      {"name": "Yatak", "cat": "placeable", "stack": 1, "place": "bed",
                 "desc": "Yeniden doğma noktası. Gece uyuyarak sabaha geçebilirsin."},
    "table":    {"name": "Masa", "cat": "placeable", "stack": 5, "place": "table",
                 "desc": "Yanında yenen yemekler %25 daha doyurucu olur."},
    "chair":    {"name": "Sandalye", "cat": "placeable", "stack": 5, "place": "chair",
                 "desc": "Otur: daha hızlı toparlanırsın."},
    "shelf":    {"name": "Raf", "cat": "placeable", "stack": 5, "place": "shelf",
                 "desc": "4 yuvalık küçük depolama."},
    "tnt":      {"name": "TNT", "cat": "placeable", "stack": 10, "place": "tnt",
                 "desc": "Yerleştir, dokunup fitili ateşle; 3 sn sonra patlar. Dünya kuralı kapalıysa çevreyi kırmaz."},
    "lamp":     {"name": "Fener Direği", "cat": "placeable", "stack": 5, "place": "lamp",
                 "desc": "Yakıt gerektirmeyen sabit ışık kaynağı."},
    "wood_floor": {"name": "Ahşap Zemin", "cat": "placeable", "stack": 30,
                   "place": "wood_floor", "desc": "Barınak zemini."},
    "wood_wall": {"name": "Ahşap Duvar", "cat": "placeable", "stack": 30,
                  "place": "wood_wall", "desc": "Geçişi engeller."},
    "wood_door": {"name": "Basit Kapı", "cat": "placeable", "stack": 10,
                  "place": "wood_door", "desc": "Açılıp kapanabilir."},
    "chest":    {"name": "Sandık", "cat": "placeable", "stack": 5,
                 "place": "chest", "desc": "24 yuvalık depolama."},
}

CATEGORY_NAMES = {
    "resource": "Kaynak", "material": "Üretim Malzemesi", "food": "Yiyecek",
    "drink": "İçecek", "medical": "Tedavi", "tool": "Araç", "weapon": "Silah",
    "placeable": "Yapı Malzemesi", "other": "Diğer",
}
CATEGORY_ORDER = ["tool", "weapon", "medical", "food", "drink", "resource", "material", "placeable", "other"]


def item(item_id):
    return ITEMS[item_id]


def name(item_id):
    return ITEMS[item_id]["name"]


def tool_base(it):
    """1.0.0.4.3: maden küreği/çapası/orağı → temel alet adı (shovel, hoe, sickle); öteki eşyalar aynen."""
    return ITEMS.get(it, {}).get("base", it)


def stack_size(item_id):
    return ITEMS[item_id].get("stack", 1)


def max_durability(item_id):
    return ITEMS[item_id].get("durability")


def is_consumable(item_id):
    return ITEMS[item_id]["cat"] in ("food", "drink", "medical", "potion")
