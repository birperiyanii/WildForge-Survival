"""v0.4.0 NPC'ler: meslekler, kişilik, kısa hikâye, günlük rutin verisi, bağlama duyarlı diyalog,
ilişki (dostluk/güven), ticaret (Sikke ekonomisi, sınırlı kese ve stok) ve görev şablonları.

NPC'ler serbest konuşan yapay zekâ değildir: önceden tanımlı, bağlama (saat, ilişki, köy olayları, görevler,
oyuncunun evcil hayvanları, bölgedeki av baskısı) göre seçilen satırlar kullanılır."""

import math


# ------------------------------------------------------------------------------------------ ekonomi
COIN = "coin"
# Sikke cinsinden temel değerler (yalnızca listedeki eşyalar alınıp satılır)
PRICE = {
    "wood": 1, "stone": 1, "fiber": 1, "flower": 2, "moss": 2, "sand": 1, "clay": 2, "rope": 4, "berry": 2,
    "mushroom": 3, "acorn": 1, "cactus_flesh": 3, "winter_berry": 3, "coconut": 4, "banana": 3,
    "tropical_fruit": 4, "glow_mushroom": 6, "raw_meat": 4, "cooked_meat": 8, "raw_fish": 3, "cooked_fish": 7,
    "bowl_water": 2, "boiled_water": 3, "wooden_bowl": 2, "bandage": 8, "herbal_remedy": 12, "medicine": 22,
    "antidote": 15, "health_potion": 30, "stamina_tonic": 20, "warmth_potion": 25, "cooling_potion": 25,
    "vision_potion": 28, "hide": 6, "leather": 12, "cloth": 8, "arrow": 2, "torch": 3, "axe": 12, "pickaxe": 14,
    "spear": 10, "wood_shield": 18, "copper_ore": 4, "tin_ore": 4, "iron_ore": 6, "coal": 3, "silver_ore": 12,
    "gold_ore": 18, "copper_ingot": 9, "tin_ingot": 9, "iron_ingot": 14, "bronze_ingot": 20, "steel_ingot": 30,
    "amethyst": 25, "ruby": 45, "emerald": 45, "sapphire": 45, "diamond": 70, "crystal_shard": 20,
    "obsidian": 10, "polished_obsidian": 18, "ash": 1, "ancient_coin": 15, "relic": 40, "poison_herb": 4,
    "saddle": 60, "pet_treat": 6, "fishing_rod": 10, "wood_fence": 3, "feeder": 10, "water_trough": 10,
    "pet_bed": 8, "chest": 10, "lamp": 18, "miner_lantern": 30, "gear": 16, "spring": 24, "seed_pouch": 3,
}
SELL_RATE = 0.45          # NPC oyuncudan alırken temel değerin oranı
SATURATE = 0.06           # aynı eşyayı satmaya devam ettikçe fiyat düşer (günlük yenilenir)

# ------------------------------------------------------------------------------------------ meslekler
# sells: [(eşya, günlük stok, en düşük köy seviyesi)] · buys: satın aldığı eşyalar
# barter: [(verilen, alınan, günlük hak)] · quests: görev kategorileri · likes: hediye olarak sevdikleri
PROFS = {
    "farmer": {"name": "Çiftçi", "sells": [("berry", 8, 1), ("flower", 6, 1), ("acorn", 8, 1), ("fiber", 12, 1),
                                          ("seed_pouch", 4, 2), ("winter_berry", 4, 3)],
               "buys": ["bowl_water", "wood", "raw_meat", "rope"], "barter": [({"wood": 6}, {"berry": 4}, 3)],
               "quests": ["farm", "gather", "creature"], "likes": ["flower", "berry", "bowl_water"]},
    "hunter": {"name": "Avcı", "sells": [("raw_meat", 6, 1), ("hide", 4, 1), ("arrow", 20, 1), ("pet_treat", 6, 1),
                                        ("leather", 3, 2), ("saddle", 1, 2)],
               "buys": ["raw_meat", "hide", "rope", "fiber"], "barter": [({"hide": 2}, {"pet_treat": 3}, 2)],
               "quests": ["hunt", "creature", "defeat"], "likes": ["cooked_meat", "leather", "arrow"]},
    "fisher": {"name": "Balıkçı", "sells": [("raw_fish", 8, 1), ("cooked_fish", 4, 1), ("fishing_rod", 2, 1),
                                           ("rope", 6, 1), ("clay", 6, 2)],
               "buys": ["raw_fish", "rope", "fiber", "wood"], "barter": [({"fiber": 5}, {"raw_fish": 2}, 3)],
               "quests": ["fish", "gather"], "likes": ["rope", "cooked_fish", "boiled_water"]},
    "smith": {"name": "Demirci", "sells": [("copper_ingot", 4, 1), ("iron_ingot", 4, 1), ("axe", 1, 1),
                                          ("pickaxe", 1, 1), ("bronze_ingot", 3, 2), ("steel_ingot", 2, 3),
                                          ("gear", 2, 3)],
              "buys": ["iron_ore", "copper_ore", "tin_ore", "coal", "silver_ore", "gold_ore"],
              "barter": [({"iron_ore": 3, "coal": 1}, {"iron_ingot": 1}, 3)],
              "quests": ["craft", "gather", "defeat"], "likes": ["coal", "iron_ore", "cooked_meat"]},
    "carpenter": {"name": "Marangoz", "sells": [("wood", 30, 1), ("rope", 6, 1), ("wood_fence", 12, 1),
                                               ("chest", 1, 1), ("feeder", 2, 2), ("pet_bed", 2, 2), ("lamp", 1, 3)],
                  "buys": ["wood", "fiber", "rope", "stone"], "barter": [({"fiber": 8}, {"rope": 2}, 3)],
                  "quests": ["build", "gather", "craft"], "likes": ["wood", "rope", "cooked_fish"]},
    "miner": {"name": "Madenci", "sells": [("coal", 10, 1), ("stone", 30, 1), ("iron_ore", 6, 1), ("copper_ore", 8, 1),
                                          ("tin_ore", 6, 2), ("miner_lantern", 1, 3)],
              "buys": ["amethyst", "crystal_shard", "silver_ore", "gold_ore", "torch"],
              "barter": [({"torch": 3}, {"coal": 3}, 3)],
              "quests": ["explore_depth", "special", "boss"], "likes": ["torch", "cooked_meat", "amethyst"]},
    "merchant": {"name": "Tüccar", "sells": [("rope", 6, 1), ("bandage", 4, 1), ("torch", 8, 1), ("pet_treat", 4, 1),
                                            ("cloth", 4, 2), ("saddle", 1, 2), ("amethyst", 1, 3), ("ruby", 1, 4),
                                            ("health_potion", 2, 3)],
                 "buys": ["*"], "barter": [({"ancient_coin": 2}, {"health_potion": 1}, 1)],
                 "quests": ["special", "explore", "gather"], "likes": ["ancient_coin", "relic", "amethyst"]},
    "healer": {"name": "Şifacı", "sells": [("bandage", 6, 1), ("herbal_remedy", 4, 1), ("antidote", 2, 1),
                                          ("medicine", 2, 2), ("health_potion", 2, 3)],
               "buys": ["flower", "moss", "poison_herb", "glow_mushroom"],
               "barter": [({"flower": 4, "moss": 2}, {"herbal_remedy": 1}, 3)],
               "quests": ["gather", "creature"], "likes": ["flower", "moss", "berry"]},
    "cook": {"name": "Aşçı", "sells": [("cooked_meat", 6, 1), ("cooked_fish", 4, 1), ("boiled_water", 6, 1),
                                      ("berry", 6, 1), ("pet_treat", 4, 2)],
             "buys": ["raw_meat", "raw_fish", "mushroom", "berry", "banana"],
             "barter": [({"raw_meat": 2}, {"cooked_meat": 1}, 4)],
             "quests": ["gather", "fish", "hunt"], "likes": ["mushroom", "raw_fish", "winter_berry"]},
    "crafter": {"name": "Zanaatkâr", "sells": [("cloth", 4, 1), ("rope", 6, 1), ("wooden_bowl", 4, 1),
                                              ("leather", 3, 2), ("torch", 6, 1)],
                "buys": ["fiber", "hide", "clay", "sand"], "barter": [({"hide": 2}, {"leather": 1}, 2)],
                "quests": ["craft", "gather"], "likes": ["cloth", "fiber", "crystal_shard"]},
    "guard": {"name": "Bekçi", "sells": [("arrow", 16, 1), ("spear", 1, 1), ("wood_shield", 1, 2),
                                        ("bandage", 3, 1)],
              "buys": ["raw_meat", "arrow", "hide"], "barter": [({"raw_meat": 3}, {"arrow": 6}, 2)],
              "quests": ["defeat", "boss", "explore"], "likes": ["cooked_meat", "arrow", "boiled_water"]},
    "ash_guide": {"name": "Kül Rehberi", "community": "ash",
                  "sells": [("obsidian", 6, 1), ("ash", 20, 1), ("cooling_potion", 2, 1), ("polished_obsidian", 3, 2),
                            ("crystal_shard", 2, 3)],
                  "buys": ["bowl_water", "boiled_water", "raw_meat", "cloth"],
                  "barter": [({"boiled_water": 2}, {"obsidian": 2}, 3)],
                  "quests": ["explore", "special", "gather"], "likes": ["boiled_water", "cloth", "ruby"]},
    "glow_sage": {"name": "Işık Bilgesi", "community": "glow",
                  "sells": [("glow_mushroom", 8, 1), ("mushroom", 8, 1), ("vision_potion", 2, 1),
                            ("stamina_tonic", 2, 2)],
                  "buys": ["glow_mushroom", "flower", "crystal_shard", "moss"],
                  "barter": [({"mushroom": 4}, {"glow_mushroom": 2}, 3)],
                  "quests": ["gather", "creature", "explore"], "likes": ["glow_mushroom", "crystal_shard", "moss"]},
}
PERSONALITIES = {
    "neşeli": "Hep güler yüzlüdür.", "huysuz": "Az konuşur, çabuk sinirlenir.", "utangaç": "Çekingen ama naziktir.",
    "bilge": "Az ve öz konuşur.", "meraklı": "Her şeyi sorar.", "çalışkan": "İşinden başka şey düşünmez."}
NAMES_M = ["Ahmet", "Mert", "Kemal", "Yusuf", "Emre", "Can", "Hasan", "Ali", "Selim", "Tarık", "Oğuz", "Burak",
           "Kaan", "Rıza", "Cem", "Orhan", "Doğan", "Ertan"]
NAMES_F = ["Ayşe", "Elif", "Zeynep", "Fatma", "Derya", "Selin", "Nur", "Ece", "Hale", "Sevgi", "Gül", "Yasemin",
           "Meltem", "Pınar", "Leyla", "Ebru", "Aslı", "Dilek"]
STORIES = {
    "farmer": ["Dedemden kalan tarlayı işliyorum; bu toprak üç kuşaktır bizi doyuruyor.",
               "Bir kuraklık yılında her şeyimi kaybettim; bu köy beni kucakladı."],
    "hunter": ["Gençken bir kurt sürüsünün içinden sağ çıktım. O günden beri ormanı dinlemeyi öğrendim.",
               "Avcılık babamın işiydi. Ben yalnızca ihtiyacım kadarını avlarım."],
    "fisher": ["Göl kıyısında doğdum; sudan uzak kalınca uykum kaçar.",
               "Bir zamanlar dev bir balık yakaladım; kimse inanmadı ama ağım hâlâ yırtık."],
    "smith": ["Örsümün sesi bu köyün kalp atışıdır derler.", "Ustamdan kalan çekiç hâlâ elimde; onu kırmadım."],
    "carpenter": ["Bu köyün evlerinin yarısını ben yaptım.", "Ağaçları keserken bir fidanı da dikerim; borçlu kalmayız."],
    "miner": ["Derinlerde mor ışıklı taşlar gördüm. Bir gün yine ineceğim.",
              "Bir göçükte üç gün mahsur kaldım. Artık hep fazladan meşale taşırım."],
    "merchant": ["Yolum çok köyden geçti; en sevdiğim burası.", "Kervanla geldim, burada kaldım. Ticaret kanımda var."],
    "healer": ["Annem bitkilerin dilini bana öğretti.", "Bir salgında köyü otlarla iyileştirdim; o günden beri buradayım."],
    "cook": ["Benim yemeğimi yemeyen bu köyden geçmemiştir.", "Ocağımın ateşi hiç sönmez."],
    "crafter": ["İplikle, deriyle, kille ne istersen yaparım.", "Ellerimle yaptığım her şeye küçük bir işaret koyarım."],
    "guard": ["Bu köyü korumaya söz verdim.", "Gece nöbetini severim; yıldızlar bana eşlik eder."],
    "ash_guide": ["Halkım küllerin arasında yol bulur. Biz Kül Gezginleriyiz; sıcağa alışığız.",
                  "Volkanın nefesini dinleyerek büyüdüm."],
    "glow_sage": ["Işık Halkı mantarların ışığıyla yaşar. Karanlık bize korku değil, dinlenmedir.",
                  "Mantarların arasında bir yol vardır; onu yalnızca sabırlı olanlar görür."],
}
WORK_LINES = {
    "farmer": "Tarlalar susadı yine. Yağmur gelmezse kovayla taşıyacağız.",
    "hunter": "Bugün iz sürdüm; bir geyik sürüsü kuzeye yöneldi.",
    "fisher": "Balıklar sabah erkenden daha çok vurur.",
    "smith": "Kömür bitmek üzere; madenciye söyleyeceğim.",
    "carpenter": "Bir çit daha onarmam lazım; kurtlar dayanmıyor.",
    "miner": "Mağara girişlerine dikkat et; içerisi sandığından derin.",
    "merchant": "Fiyatlar iyi; köy büyüdükçe daha nadir mallar getiriyorum.",
    "healer": "Zehirlendiysen panzehir yapabilirim; çiçek ve yosun getir.",
    "cook": "Çiğ et mideni bozar; ya pişir ya bana getir.",
    "crafter": "Lif getir, halat yapayım; deri getir, işleyeyim.",
    "guard": "Geceleri kurtlar çite yaklaşıyor. Gözümüz üzerlerinde.",
    "ash_guide": "Lavın yakınında serinletici iksir olmadan dolaşma.",
    "glow_sage": "Parlayan mantarlar insanı dinç tutar; ama aşırısı uykusuzluk yapar.",
}
GREET = {
    0: ["Merhaba yabancı. Ben {name}; burada {prof_l} olarak çalışıyorum.",
        "Seni ilk kez görüyorum. Adım {name}, köyün {prof_l}ıyım." if False else
        "Seni ilk kez görüyorum. Adım {name}; {prof_l} olarak çalışırım."],
    1: ["Yine sen! Hoş geldin.", "Merhaba, {player}. Nasıl gidiyor?"],
    2: ["Dostum! Seni görmek ne güzel.", "Gel bakalım, otur biraz."],
    3: ["En iyi dostum geldi! Bu köy sana çok şey borçlu."],
}
PERS_CHAT = {
    "neşeli": ["Hava bugün ne güzel, değil mi?", "Gülmek her derde deva!"],
    "huysuz": ["Hmm. Kısa kes, işim var.", "Yine mi sen? Peki, dinliyorum."],
    "utangaç": ["Ş-şey... merhaba.", "Fazla konuşmayı pek beceremem."],
    "bilge": ["Acele eden yolda kalır.", "Ormanı dinle; o sana ne yapacağını söyler."],
    "meraklı": ["Nereden geldin? Neler gördün? Anlat!", "Çantanda ne var? Yeni bir şey buldun mu?"],
    "çalışkan": ["İş bitmeden dinlenmem.", "Bir yardım eli her zaman iyi gelir."],
}
SLEEP_LINES = ["Mmh... gecenin bu saatinde mi? Sabah gel.", "Uyuyordum... Yarın konuşalım."]


def tier(friend):
    return 0 if friend < 20 else (1 if friend < 50 else (2 if friend < 80 else 3))


TIER_NAMES = ["Yabancı", "Tanıdık", "Dost", "Yakın dost"]


# ------------------------------------------------------------------------------------------ NPC
class NPC:
    """Hafif NPC: konum + rutin durumu çizim/güncelleme için; kalıcı veriler dict olarak kaydedilir."""
    radius = 10

    def __init__(self, d):
        self.d = d                          # kayıtlı veri (id, ad, meslek, ilişki ...)
        self.id = d["id"]
        self.x = float(d.get("x", 0))
        self.y = float(d.get("y", 0))
        self.vx = self.vy = 0.0
        self.dir = "down"
        self.moving = False
        self.anim = 0.0
        self.state = d.get("state", "idle")
        self.target = None
        self.timer = 0.0
        self.stuck = 0.0
        self.chat_with = None
        self.bubble = ""
        self.bubble_t = 0.0
        self.attack_cd = 0.0
        self.hurt = 0.0
        self.inside = False
        self.uid = "npc:" + self.id

    @property
    def name(self):
        return self.d["name"]

    @property
    def prof(self):
        return self.d["prof"]

    @property
    def hp(self):
        return self.d.get("hp", 60.0)

    def dump(self):
        self.d["x"] = round(self.x, 1)
        self.d["y"] = round(self.y, 1)
        self.d["state"] = self.state if self.state in ("sleep", "home", "ko") else "idle"
        return self.d


def new_npc(seed, vid, idx, prof, home, rng):
    female = rng.random() < 0.5
    name = rng.choice(NAMES_F if female else NAMES_M)
    pers = rng.choice(list(PERSONALITIES))
    return {"id": "%s#%d" % (vid, idx), "vid": vid, "name": name, "female": female, "prof": prof,
            "pers": pers, "story": rng.randrange(len(STORIES[prof])), "age": rng.choice(["genç", "orta yaşlı", "yaşlı"]),
            "home": idx_home(home), "friend": 0.0, "trust": 10.0, "met": False, "hist": {"q": 0, "t": 0, "g": 0},
            "family": [], "friends": [], "hp": 60.0, "x": 0, "y": 0, "stock": None, "purse": 0, "sold": {},
            "bday": -1, "quest": None, "qday": -1, "chat_day": -1, "barter": {}}


def idx_home(home):
    return home


# ------------------------------------------------------------------------------------------ ticaret
def buy_price(item, village_level, friend, k=1.0):
    base = PRICE.get(item, 0)
    disc = 0.05 * max(0, village_level - 2) + (0.05 if friend >= 50 else 0) + (0.05 if friend >= 80 else 0)
    return max(1, int(round(base * (1.0 - disc) * k)))


# v0.5.0 PDF: Hasat Şenliği gibi etkinliklerin satış çarpanı (seasonal_life.event_day_tick günceller)
EVENT_SELL = {"mult": 1.0, "items": frozenset()}


def sell_price(npc_d, item):
    base = PRICE.get(item, 0)
    if item in EVENT_SELL["items"]:
        base *= EVENT_SELL["mult"]
    n = npc_d.get("sold", {}).get(item, 0)
    v = base * SELL_RATE * max(0.4, 1.0 - SATURATE * n)
    return max(1, int(round(v))) if v >= 0.42 else 0


def will_buy(npc_d, item):
    buys = PROFS[npc_d["prof"]]["buys"]
    return item in PRICE and item != COIN and ("*" in buys or item in buys)


def restock(npc_d, day, village_level, rng):
    """Günlük stok ve kese yenilenir (birikmez → sınırsız para kazanılamaz)."""
    if npc_d.get("bday") == day and npc_d.get("stock") is not None:
        return
    npc_d["bday"] = day
    npc_d["stock"] = [[it, n + (village_level - 1)] for it, n, mn in PROFS[npc_d["prof"]]["sells"]
                      if mn <= village_level]
    npc_d["purse"] = 40 + 30 * village_level + (25 if npc_d["prof"] == "merchant" else 0)
    npc_d["sold"] = {}
    npc_d["barter"] = {}


# ------------------------------------------------------------------------------------------ görevler
QUEST_POOL = {
    "gather": [("Malzeme Toplama", "bring", ["wood", "stone", "fiber", "flower", "moss", "clay"], (8, 16)),
               ("Yiyecek Toplama", "bring", ["berry", "mushroom", "acorn"], (5, 10))],
    "farm": [("Tarlayı Sula", "water", None, (3, 4))],
    "hunt": [("Av Payı", "kill", ["rabbit", "deer", "boar"], (2, 3))],
    "fish": [("Taze Balık", "bring", ["raw_fish"], (3, 5))],
    "craft": [("Üretim Siparişi", "craft", ["rope", "copper_ingot", "iron_ingot", "bandage", "cloth"], (2, 3))],
    "build": [("Köye Katkı: Yapı", "build", ["campfire", "chest", "lamp", "wood_fence", "feeder"], (1, 2))],
    "explore": [("Keşif", "visit", None, (1, 1))],
    "explore_depth": [("Derinlere İn", "depth", [1, 2, 3], (1, 1))],
    "creature": [("Canlılarla Dostluk", "feed", None, (2, 3)), ("Bir Can Dostu", "tame", None, (1, 1))],
    "defeat": [("Tehdidi Savuştur", "kill", ["wolf", "snake", "scorpion", "crocodile", "jaguar", "cave_spider"],
                (2, 3))],
    "boss": [("Efsanevi Düşman", "boss", ["stone_golem", "spider_queen", "ember_wyrm"], (1, 1))],
    "special": [("Nadir Buluntu", "bring", ["ancient_coin", "amethyst", "crystal_shard", "relic"], (1, 2))],
}
BOSS_NAMES = {"stone_golem": "Taş Golemi", "spider_queen": "Örümcek Kraliçe", "ember_wyrm": "Kor Ejderi"}
BIOME_TARGETS = {"wood": "meadow", "farm": "green_forest", "tree": "autumn_forest", "autumn": "dense_forest",
                 "oasis": "rocky_mountains", "cabin": "snowy_mountains", "mountain": "snowy_forest",
                 "stilt": "tropical_forest", "stone": "desert", "jungle": "swamp", "ash": "volcanic",
                 "glow": "mushroom_forest"}


def _quest_scroll(q, cat, rng):
    """v1.0.0.3.8 (PDF v1.1.0 §3.3 Öğrenme: görev ödülleri): zor görevler her zaman, diğerleri bazen bir büyü
    parşömeni de verir. Boss görevi 2. kademeye kadar, diğerleri 1. kademe büyü öğretir."""
    try:
        from .v110 import spells as SP
        from .items import ITEMS as _IT
    except Exception:
        return
    hard = cat in ("boss", "special", "explore")
    if not hard and rng.random() >= 0.2:
        return
    top = 2 if cat == "boss" else 1
    pool = sorted(s for s, d in SP.SPELLS.items() if "quest" in d.get("src", ()) and d["tier"] <= top
                  and ("scroll_" + s) in _IT)
    if not pool:
        return
    sid = pool[rng.randrange(len(pool))]
    q["reward"].setdefault("items", {})["scroll_" + sid] = 1


def make_quest(g, npc, lay, rng):
    """Mesleğe uygun bir görev üretir. Görev: başlangıç koşulu (konuşma), hedef, ilerleme, tamamlanma, ödül."""
    from .items import ITEMS
    from .entities import SPECS
    prof = PROFS[npc.prof]
    from .regional_food import maybe_regional_quest         # v0.5.0 PDF: bölgesel yemek görevleri
    rq = maybe_regional_quest(npc, lay, rng)
    if rq is not None:
        return rq
    from .quests_v100 import maybe_v100_quest               # v1.0.0.3.5: kazı, koleksiyon, köy gelişimi, etkinlik
    vq = maybe_v100_quest(g, npc, lay, rng)
    if vq is not None:
        return vq
    cats = list(prof["quests"])
    rng.shuffle(cats)
    for cat in cats:
        title, typ, targets, (lo, hi) = rng.choice(QUEST_POOL[cat])
        n = rng.randint(lo, hi)
        q = {"id": "q%d" % int(rng.random() * 1e9), "npc": npc.id, "vid": npc.d["vid"], "cat": cat, "type": typ,
             "title": title, "n": n, "prog": 0, "target": None}
        v = lay["v"]
        if typ == "bring":
            t = rng.choice(targets)
            q["target"] = t
            q["desc"] = "%s için %d %s getir." % (npc.name, n, ITEMS[t]["name"])
        elif typ == "kill":
            t = rng.choice(targets)
            q["target"] = t
            q["desc"] = "%d %s avla." % (n, SPECS[t]["name"]) if cat == "hunt" else \
                "Köyü tehdit eden %d %s yen." % (n, SPECS[t]["name"])
        elif typ == "craft":
            t = rng.choice(targets)
            q["target"] = t
            q["desc"] = "%d %s üret ve getir." % (n, ITEMS[t]["name"])
            q["type"] = "craft"
        elif typ == "build":
            t = rng.choice(targets)
            q["target"] = t
            q["desc"] = "Köyün içine bir %s inşa et." % ITEMS[t]["name"]
            q["n"] = 1
        elif typ == "water":
            q["desc"] = "Köy tarlasındaki %d ekini su dolu kaseyle sula." % n
        elif typ == "visit":
            # yakındaki keşfedilmemiş bir noktayı haritada işaretle
            ang = rng.uniform(0, math.tau)
            dist = rng.randint(60, 110)
            q["x"] = v["cx"] + int(math.cos(ang) * dist)
            q["y"] = v["cy"] + int(math.sin(ang) * dist)
            q["desc"] = "Haritada işaretlenen noktayı keşfet (%d karo uzakta)." % dist
            q["n"] = 1
        elif typ == "depth":
            t = rng.choice(targets)
            q["target"] = t
            q["n"] = 1
            q["desc"] = "Yeraltında %d. katmana in ve sağ dön." % t
        elif typ == "feed":
            q["desc"] = "%d kez bir hayvanı ya da evcil hayvanını besle." % n
        elif typ == "tame":
            q["desc"] = "Bir canlıyı evcilleştir ya da güvenini kazan."
            q["n"] = 1
        elif typ == "boss":
            t = rng.choice(targets)
            if g.boss_beaten(t):
                continue
            q["target"] = t
            q["desc"] = "Efsanevi %s'i yen. (Zor bir görev!)" % BOSS_NAMES[t]
            q["n"] = 1
        else:
            continue
        base = {"bring": 3, "kill": 6, "craft": 5, "build": 12, "water": 4, "visit": 30, "depth": 25, "feed": 4,
                "tame": 30, "boss": 120}[q["type"]]
        coins = int(min(160, base * max(1, q["n"]) * (1.0 + 0.4 * (cat in ("special", "boss")))))
        if q["type"] == "bring" and q["target"] in PRICE:
            coins = max(coins, int(PRICE[q["target"]] * q["n"] * 0.8) + 4)
        q["reward"] = {"coin": coins, "friend": 12, "vp": 12 + (10 if cat in ("boss", "explore", "build") else 0)}
        if npc.prof in ("ash_guide", "glow_sage") or (cat == "creature" and q["type"] == "tame"):
            q["reward"]["items"] = {"bond_charm": 1} if q["type"] == "tame" or rng.random() < 0.5 else \
                {"pet_treat": 4}
        elif cat == "hunt" and rng.random() < 0.4:
            q["reward"]["items"] = {"pet_treat": 3}
        _quest_scroll(q, cat, rng)
        return q
    return None


# ------------------------------------------------------------------------------------------ diyalog
def greet_line(g, npc, rng):
    d = npc.d
    t = tier(d["friend"])
    line = rng.choice(GREET[t] if d["met"] else GREET[0])
    hour = g.time * 24
    pre = ""
    if npc.state == "sleep":
        return rng.choice(SLEEP_LINES)
    if hour < 9:
        pre = "Günaydın! "
    elif hour > 19:
        pre = "İyi akşamlar. "
    return pre + line.format(name=npc.name, prof_l=PROFS[npc.prof]["name"].lower(), player="gezgin")


def event_line(g, npc, vstate):
    """Önemli olaylara bağlı satır (köy saldırısı, seviye atlama, tamamlanan görev)."""
    ev = vstate.get("events", {})
    day = g.day
    if ev.get("attacked", -9) >= day - 1:
        if ev.get("helped", -9) >= day - 1:
            return "Köyü savunurken yanımızdaydın. Bunu unutmayacağız."
        return "Dün gece köye saldırı oldu. Herkes tedirgin."
    if ev.get("levelup", -9) >= day - 1:
        return "Köyümüz büyüyor! Yeni yapılar, yeni yüzler..."
    if npc.d.get("thanks", -9) >= day - 1:
        return "Yardımın için tekrar teşekkürler."
    return None


def news_line(g, npc, lay, vstate, rng):
    """Bağlama duyarlı söylenti / ipucu."""
    opts = [WORK_LINES[npc.prof]]
    am = g.animals
    k = am.region_of(g.player.x, g.player.y)
    if am.hunted.get(k, 0) >= 4:
        opts.append("Avcılar bu civarda av kalmadığını söylüyor. Biraz ara verelim, doğa toparlansın.")
    pets = [a for a in am.animals if a.pet and a.pet.get("cmd") == "follow"]
    if pets:
        opts.append("Yanındaki %s ne kadar sadık! Ona iyi bak." % pets[0].pet["name"])
    needs = vstate.get("needs") or []
    if needs:
        from .items import ITEMS
        it = needs[0]
        opts.append("Köyün %s ihtiyacı var. Depoya bağışlarsan köy gelişir." % ITEMS[it[0]]["name"].lower())
    if vstate.get("damage", 0) > 20:
        opts.append("Saldırıda yapılar hasar gördü. Odun ve taşla onarabiliriz.")
    if g.is_night():
        opts.append("Gece dışarıda dolaşma; ateşin yanında kurtlar yaklaşmaz.")
    opts.append(rng.choice(["Doğuda yüksek dağlar var; oradan kartalların sesi gelir.",
                            "Bazı mağaraların dibinde antik makineler varmış. Kurmalı böcekleri dişliyle onarmak mümkünmüş.",
                            "Atlar güvenmeden eyer takmana izin vermez. Önce elinden beslen.",
                            "Kurt yavrusu bulursan annesine dikkat et; ama yavruyu beslersen sana bağlanır.",
                            "Bir hayvanı çok avlarsan o bölgeden çekilir; birkaç gün bekle, geri döner."]))
    return rng.choice(opts)


def chat_line(g, npc, rng):
    return rng.choice(PERS_CHAT[npc.d["pers"]])


def self_line(g, npc, vsys):
    d = npc.d
    s = STORIES[npc.prof][d["story"] % len(STORIES[npc.prof])]
    extra = []
    if tier(d["friend"]) >= 1:
        for fid in d["family"]:
            o = vsys.npc_by_id(fid)
            if o:
                extra.append("%s benim eşim; köyün %s." % (o.name, PROFS[o.prof]["name"].lower()))
        for fid in d["friends"][:1]:
            o = vsys.npc_by_id(fid)
            if o:
                extra.append("%s ile akşamları sohbet ederiz." % o.name)
    else:
        extra.append("Seni daha iyi tanıdıkça daha çok anlatırım.")
    return "Ben %s, %s %s. %s %s" % (npc.name, d["age"], PROFS[npc.prof]["name"].lower(), s, " ".join(extra))
