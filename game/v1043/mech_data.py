"""1.0.0.4.3 mekanizma verisi: devre parçaları, otomasyon, ulaşım parçaları, su altyapısı ve maden araçları (saf veri)."""

M, C, W, F, A = "mechanic", "carpenter", "workbench", "furnace", "anvil"
# kimlik: (ad, açıklama, tarif, istasyon, adet, özellikler)
#   özellikler: block (yolu kapatır), floor (zemin parçası), dir (yönlü), kind: in / gate / out / move / water / home
DEV = {
    # ---- giriş
    "lever43": ("Kol", "Dokun: aç ya da kapat. Bağlı parçalara güç verir.", {"wood": 1, "stone": 1, "solder": 1}, M, 1, {"g": "in"}),
    "button43": ("Düğme", "Dokun: 2 saniye güç verir.", {"stone": 2, "solder": 1}, M, 1, {"g": "in"}),
    "beam_sensor": ("Işın Sensörü", "Baktığı yöne 8 kare ışın yollar; önünden biri geçerse güç verir.",
                    {"ruby": 1, "iron_ingot": 1, "solder": 1}, M, 1, {"g": "in", "dir": 1, "block": 1}),
    "wall_mirror": ("Duvar Aynası", "Işın Sensörü'nün ışınını yana çevirir. Dokun: yönünü değiştir.",
                    {"silver_ingot": 1, "glass": 1}, M, 2, {"g": "in", "dir": 1, "block": 1}),
    "day_sensor": ("Gece Sensörü", "Gece olunca güç verir. Dokun: gündüze çevir.", {"glass": 1, "iron_ingot": 1, "solder": 1}, M, 1, {"g": "in"}),
    "battery43": ("Pil", "Bağlı parçalara sürekli güç verir.", {"uranium": 1, "copper_ingot": 1, "solder": 1}, M, 2, {"g": "in"}),
    # ---- mantık
    "gate_and": ("VE Kapısı", "Bağlı girişlerin hepsi açıksa güç verir.", {"stone": 1, "copper_ingot": 1, "solder": 1}, M, 1, {"g": "gate"}),
    "gate_or": ("VEYA Kapısı", "Bağlı girişlerden biri açıksa güç verir.", {"stone": 1, "copper_ingot": 1, "solder": 1}, M, 1, {"g": "gate"}),
    "gate_not": ("DEĞİL Kapısı", "Girişi kapalıyken güç verir.", {"stone": 1, "copper_ingot": 1, "solder": 1}, M, 1, {"g": "gate"}),
    "latch43": ("Bellek", "Her tetiklemede açılır ya da kapanır, öyle kalır.", {"stone": 1, "gold_ingot": 1, "solder": 1}, M, 1, {"g": "gate"}),
    "timer43": ("Zamanlayıcı", "Seçtiğin aralıkla güç verir. Dokun: süreyi değiştir.", {"gear": 2, "copper_ingot": 1, "solder": 1}, M, 1, {"g": "gate"}),
    "delay43": ("Geciktirici", "Gücü seçtiğin süre kadar geç iletir. Dokun: süreyi değiştir.", {"gear": 1, "spring": 1, "solder": 1}, M, 1, {"g": "gate"}),
    # ---- çıkış ve savunma
    "arrow_launcher": ("Ok Fırlatıcı", "Elinde okla dokun: doldur. Güç gelince ya da önünde düşman görünce ok atar.",
                       {"wood": 4, "iron_ingot": 2, "spring": 1, "gear": 1}, M, 1, {"g": "out", "dir": 1, "block": 1}),
    "electric_fence": ("Elektrikli Çit", "Pil ya da Kol ile güç bağla: dokunan düşmanı çarpar.", {"iron_ingot": 1, "copper_ingot": 1, "wood": 1}, M, 2,
                       {"g": "out", "block": 1}),
    "poison_trap": ("Zehir Tuzağı", "Üstüne basan düşmanı zehirler.", {"uranium": 1, "iron_ingot": 1, "wood": 1}, M, 2, {"g": "out"}),
    "ember_mine": ("Köz Mayını", "Düşman basınca ya da güç gelince patlar, yapıları kırmaz.", {"ruby": 1, "gunpowder": 2, "stone": 1}, M, 2, {"g": "out"}),
    "silver_bell": ("Gümüş Çan", "Gece düşmanları 9 kare çevresinden uzak tutar. Güç gelince çalar.", {"silver_ingot": 3, "wood": 2, "rope": 1}, M, 1,
                    {"g": "out", "block": 1}),
    # ---- otomasyon
    "conveyor43": ("Yürüyen Bant", "Üstündeki eşyayı, canlıyı ve seni taşır; ucundaki sandığa eşya koyar. Güç bağlarsan yalnız güç varken döner.",
                   {"iron_ingot": 1, "rope": 1, "gear": 1}, M, 4, {"g": "move", "dir": 1, "floor": 1}),
    "mover_arm": ("Taşıyıcı Kol", "Arkasındaki sandık ya da istasyondan alır, önündeki sandığa ya da banda koyar.",
                  {"iron_ingot": 2, "gear": 2, "spring": 1}, M, 1, {"g": "move", "dir": 1, "block": 1}),
    "harvester43": ("Hasat Makinesi", "3 kare çevresindeki olgun ekinleri biçer, yeniden eker. Ürünü yanındaki sandığa koyar.",
                    {"iron_ingot": 4, "gear": 3, "wood": 4}, M, 1, {"g": "move", "block": 1}),
    # ---- ulaşım
    "launch_pad": ("Sıçrama Pedi", "Üstüne basınca baktığı yöne 6 kare fırlatır. Suyun ve duvarın üstünden geçirir.",
                   {"spring": 2, "iron_ingot": 1, "wood": 2}, M, 1, {"g": "move", "dir": 1}),
    "rail_boost": ("Hızlandırıcı", "Rayın üstüne koy: arabayı 5 kare boyunca 2 kat hızlandırır.", {"copper_ingot": 1, "ruby": 1, "iron_ingot": 1}, M, 2,
                   {"g": "move", "rail": 1}),
    "rail_switch": ("Ray Makası", "Kavşağa koy: araba gösterdiği yöne sapar. Dokun ya da güç ver: yönü değişir.", {"iron_ingot": 1, "gear": 1}, M, 1,
                    {"g": "move", "rail": 1, "dir": 1}),
    # ---- su altyapısı
    "water_pump": ("Su Pompası", "Suyun yanına koy. Borularla su yollar.", {"iron_ingot": 3, "gear": 2, "wood": 2}, M, 1, {"g": "water", "block": 1}),
    "water_pipe": ("Su Borusu", "Pompadan Musluk ve Sulayıcıya su taşır.", {"copper_ingot": 1}, M, 4, {"g": "water", "floor": 1}),
    "water_tap": ("Musluk", "Borudan su gelince içersin, kase ve sulama kabı doldurursun.", {"copper_ingot": 2, "iron_ingot": 1}, M, 1, {"g": "water", "block": 1}),
    "sprinkler43": ("Otomatik Sulayıcı", "2 kare çevresindeki tarlaları sular. Boruyla susuz kalmaz; borusuzsa kaseyle doldur.",
                    {"sapphire": 1, "copper_ingot": 2, "gear": 1}, M, 1, {"g": "water"}),
    # ---- ev
    "ruby_stove": ("Yakut Soba", "Yakıtsız ısıtır: 7x7 kare, kapalı oda.", {"ruby": 2, "iron_ingot": 3, "stone": 4}, M, 1, {"g": "home", "block": 1}),
    "cooler43": ("Serinletici", "Sıcakta serinletir: 7x7 kare, kapalı oda.", {"sapphire": 2, "iron_ingot": 2, "gear": 1}, M, 1, {"g": "home", "block": 1}),
    "icebox43": ("Buzluk", "16 yuva. İçindeki yiyecek bozulmaz.", {"sapphire": 2, "iron_ingot": 2, "wood": 4}, M, 1, {"g": "home", "block": 1, "slots": 16}),
    "safe43": ("Kasa", "16 yuva. Yalnız kuran açar ve söker, patlama kırmaz.", {"obsidian": 6, "iron_ingot": 3, "gear": 1}, M, 1,
               {"g": "home", "block": 1, "slots": 16}),
    "blast_door": ("Patlamaz Kapı", "Yaklaşınca açılır, patlama kırmaz. Güç bağlarsan yalnız güçle açılır.", {"obsidian": 6, "iron_ingot": 2, "gear": 1}, M, 1,
                   {"g": "home", "block": 1}),
    "star_lantern": ("Yıldız Feneri", "Hiç sönmez, çok geniş alanı aydınlatır.", {"starstone": 1, "gold_ingot": 1, "glass": 2}, M, 1, {"g": "home", "block": 1, "light": 260}),
    "water_filter43": ("Su Süzgeci", "Kirli suyu ateşsiz temizler.", {"coal": 4, "sand": 2, "wood": 3}, W, 1, {"g": "home", "block": 1, "station": 1}),
}
ITEM43 = {
    "solder": ("Lehim", "Devre parçalarını birleştirir.", {"silver_ingot": 1}, F, 4, {"cat": "resource", "stack": 50, "material": True}),
    "link_tool": ("Bağlantı Aleti", "Bir parçaya, sonra ötekine Kullan: ikisini bağlar. Aynı ikisine yeniden Kullan: bağı çözer. 12 kareye kadar.",
                  {"iron_ingot": 1, "copper_ingot": 1, "solder": 1}, M, 1, {"cat": "tool", "stack": 1, "use": "link43", "hold": True}),
    "tin_can43": ("Boş Konserve", "Mutfak Tezgâhı'nda pişmiş yemekle doldurulur.", {"silver_ingot": 1}, A, 2, {"cat": "resource", "stack": 20, "material": True}),
    "canned43": ("Konserve Yemek", "Hiç bozulmaz.", {"tin_can43": 1, "any_meal43": 1}, "kitchen_bench", 1, {"cat": "food", "stack": 10, "food": 40, "water": 4, "nutr": 30}),
    "firework43": ("Havai Fişek", "Kullan: gökyüzünde renk renk patlar.", {"gunpowder": 1, "cloth": 1}, "alchemy", 2, {"cat": "resource", "stack": 20, "use": "mech43"}),
    "wish_stone": ("Dilek Taşı", "Çantanda dururken ölürsen eşyaların düşmez. Bir kez çalışır.", {"starstone": 2, "gold_ingot": 1}, "jewelry", 1,
                   {"cat": "resource", "stack": 1}),
    "bug_spray": ("Böcek İlacı", "Tarlaya Kullan: çevredeki 9 tarla 3 gün zararlıdan ve hastalıktan korunur.", {"uranium": 1, "healing_herb": 1, "glass": 1}, "alchemy", 4,
                  {"cat": "resource", "stack": 20, "use": "mech43"}),
}
TIMES = (1, 2, 3, 5, 10, 20, 30, 60)
DIRV = {"right": (1, 0), "left": (-1, 0), "up": (0, 1), "down": (0, -1)}
NEXT = {"right": "down", "down": "left", "left": "up", "up": "right"}
INPUTS = {k for k, v in DEV.items() if v[5]["g"] == "in"} | {"pressure_plate"}
GATES = {k for k, v in DEV.items() if v[5]["g"] == "gate"}
OLD_OUT = {"mech_door", "lamp", "bear_trap", "spike_trap", "tnt", "wood_door"}
OUTS = {"arrow_launcher", "electric_fence", "ember_mine", "silver_bell", "conveyor43", "mover_arm", "harvester43", "rail_boost", "rail_switch",
        "launch_pad", "sprinkler43", "blast_door", "star_lantern", "poison_trap", "water_pump", "cooler43", "ruby_stove"} | OLD_OUT
