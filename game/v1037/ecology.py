"""v1.0.0.3.7 (3.4 cihaz testi hatası 3): gerçek dünyaya karşılık gelen biyomlara gerçek yapı, bitki ve canlı
ekosistemi.

Her doğal biyomun bir gerçek dünya karşılığı vardır (REAL_WORLD). O karşılıkta yaşayan canlılar (aslan, zebra,
zürafa, fil, ren geyiği, kutup ayısı...) biyomun canlı listesine, yetişen bitkiler ve tanınmış yapılar (akasya,
baobab, termit tepesi, saguaro, bambu, kerpiç harabesi, İnuksuk...) biyomun bitki tablosuna eklenir.

Bitki ve yapılar yalnızca bu sürümde (biyom revizyonu 13) ilk kez üretilen chunk'larda çıkar; keşfedilmiş eski
bölgeler ve üzerlerindeki yapılar bozulmaz. Canlılar dünyaya sonradan doğduğu için eski bölgelerde de görülür.
Fantastik biyomların (Mantar Ormanı, Işıltılı Orman, Kül Diyarı...) gerçek karşılığı yoktur, onlara dokunulmaz."""

from ..items import ITEMS
from ..recipes import RECIPES, RECIPE_BY_ID
from ..biomes import BIOMES, GRASS, FOREST, SAND, ROCKY, SNOW, DRY, DUNE, MUD, JUNGLE, MEADOW

ECO_REV = 13

# biyom -> (gerçek dünya karşılığı, kısa tanım)
REAL_WORLD = {
    "green_forest": ("Ilıman yaprak döken orman", "Avrupa ve Anadolu ormanları: meşe, kayın, geyik, tilki, kunduz."),
    "meadow": ("Ilıman çayır ve otlak", "Bozkır ve çayırlar: at, sığır, koyun, arı, ötücü kuşlar."),
    "dense_forest": ("Yaşlı ılıman orman", "Sık, nemli ormanlar: yaban domuzu, baykuş, sarmaşık."),
    "autumn_forest": ("Sonbahar akçaağaç ormanı", "Kuzey Amerika ve Japonya'nın akçaağaç ormanları."),
    "desert": ("Sıcak kum çölü", "Sahra ve Sonora: deve, çöl tilkisi, akrep, saguaro kaktüsü, kerpiç yapılar, kumtaşı kemerler."),
    "snowy_forest": ("Tayga (kuzey iğne yapraklı ormanı)", "Sibirya ve Kanada: Kanada geyiği, vaşak, ren geyiği, kurt."),
    "snowy_mountains": ("Yüksek karlı dağlar", "Alpler ve Himalayalar: dağ keçisi, kartal, dağ sıçanı."),
    "swamp": ("Ilıman bataklık", "Sazlıklar ve sulak alanlar: kunduz ve barajı, balıkçıl, kurbağa, timsah."),
    "rocky_mountains": ("Kayalık dağlar", "Rocky Dağları ve Toroslar: dağ sıçanı, kartal, ayı."),
    "tropical_forest": ("Tropikal yağmur ormanı", "Amazon ve Güneydoğu Asya: jaguar, maymun, tukan, bambu."),
    "savanna": ("Afrika savanı", "Serengeti: aslan, zebra, zürafa, fil, akasya ve baobab ağaçları, termit tepeleri."),
    "tundra": ("Arktik tundra", "Kuzey kutup çevresi: ren geyiği, kutup tilkisi, kutup ayısı, İnuksuk taş işaretleri."),
    "coral_shores": ("Tropikal mercan kıyısı", "Mercan resifleri ve kumsallar: yengeç, deniz kaplumbağası, martı, deniz kabuğu."),
    "waterfall_valley": ("Şelaleli dağ vadisi", "Nemli vadiler: balıkçıl, geyik, kunduz."),
    "red_canyon": ("Kızıl kumtaşı kanyonu", "Büyük Kanyon benzeri: akrep, akbaba, kumtaşı kemerler."),
    "blossom_valley": ("Çiçekli dağ vadisi", "Bahar vadileri: kelebek, arı, ötücü kuşlar."),
    "volcanic": ("Etkin volkan bölgesi", "İzlanda ve Hawaii lav alanları."),
}

# ------------------------------------------------------------------------------------------ canlılar
NEW_SPECS = {
    "lion": {"name": "Aslan", "ai": "predator", "hp": 34, "speed": 58, "run": 170, "radius": 13,
             "aggro_r": 150, "night_aggro_r": 260, "damage": 13, "prey": ["zebra", "giraffe", "deer"], "night": 1.6,
             "attack": "Aslan saldırısı", "drops": {"raw_meat": 4, "hide": 1}, "hide": 0.8, "style": "charge"},
    "zebra": {"name": "Zebra", "ai": "prey", "hp": 22, "speed": 56, "run": 180, "radius": 13, "flee_r": 160,
              "fears": [("lion", 230)], "drops": {"raw_meat": 3, "hide": 1}, "hide": 1.0},
    "giraffe": {"name": "Zürafa", "ai": "prey", "hp": 36, "speed": 46, "run": 150, "radius": 13, "flee_r": 140,
                "fears": [("lion", 210)], "drops": {"raw_meat": 5, "hide": 1}, "hide": 1.0},
    "elephant": {"name": "Fil", "ai": "defensive", "hp": 90, "speed": 34, "run": 110, "radius": 17, "guard_r": 85,
                 "damage": 18, "attack": "Fil hücumu", "drops": {"raw_meat": 7, "hide": 2}, "hide": 1.0,
                 "style": "heavy", "armor": 4, "weak": {"pierce": 1.1}},
    "reindeer": {"name": "Ren Geyiği", "ai": "prey", "hp": 18, "speed": 52, "run": 160, "radius": 12, "flee_r": 165,
                 "fears": [("wolf", 210), ("polar_bear", 180)], "drops": {"raw_meat": 3, "hide": 1, "antler": 1},
                 "hide": 0.7},
    "moose": {"name": "Kanada Geyiği", "ai": "defensive", "hp": 48, "speed": 44, "run": 140, "radius": 15,
              "guard_r": 70, "damage": 12, "attack": "Kanada geyiği hücumu",
              "drops": {"raw_meat": 6, "hide": 1, "antler": 2}, "hide": 1.0, "style": "charge", "armor": 2},
    "polar_bear": {"name": "Kutup Ayısı", "ai": "predator", "hp": 55, "speed": 44, "run": 140, "radius": 15,
                   "aggro_r": 140, "night_aggro_r": 220, "damage": 16, "prey": ["reindeer", "arctic_fox"],
                   "night": 1.2, "attack": "Kutup ayısı saldırısı", "drops": {"raw_meat": 6, "hide": 2}, "hide": 1.0,
                   "style": "heavy", "armor": 2},
    "lynx": {"name": "Vaşak", "ai": "hunter", "hp": 14, "speed": 66, "run": 160, "radius": 10, "flee_r": 90,
             "hunt_r": 200, "prey": ["snow_hare", "rabbit", "marmot"], "drops": {"raw_meat": 1, "hide": 1},
             "hide": 0.5},
    "beaver": {"name": "Kunduz", "ai": "prey", "hp": 8, "speed": 34, "run": 95, "radius": 8, "habitat": "waterside",
               "flee_r": 80, "drops": {"raw_meat": 1, "hide": 1}},
    "beach_crab": {"name": "Kum Yengeci", "ai": "prey", "hp": 4, "speed": 30, "run": 90, "radius": 6,
                   "habitat": "waterside", "flee_r": 60, "drops": {"raw_meat": 1}},
    "sea_turtle": {"name": "Deniz Kaplumbağası", "ai": "prey", "hp": 20, "speed": 18, "run": 40, "radius": 10,
                   "habitat": "waterside", "flee_r": 50, "drops": {"raw_meat": 2}, "armor": 3},
    "seagull": {"name": "Martı", "ai": "ambient", "habitat": "air", "hp": 1, "speed": 72, "radius": 6, "night": 0.1,
                "drops": {}},
    "marmot": {"name": "Dağ Sıçanı", "ai": "prey", "hp": 6, "speed": 38, "run": 110, "radius": 7, "flee_r": 110,
               "fears": [("eagle", 200), ("lynx", 160), ("wolf", 160)], "drops": {"raw_meat": 1}},
}
NEW_ECO = {
    "lion": {"cat": "aggressive", "diet": "carn", "active": "night",
             "variants": [("lioness", "Dişi Aslan", 0.45, {})]},
    "zebra": {"cat": "passive", "diet": "herb", "herd": True, "protect": "shield", "breed": ["wheat"], "grow": 1.0,
              "tame": "trust", "by": ["feed", "trust"], "foods": ["wheat", "carrot"], "need": 6},
    "giraffe": {"cat": "passive", "diet": "herb", "herd": True, "breed": None},
    "elephant": {"cat": "neutral", "diet": "herb", "herd": True, "protect": "attack", "breed": None},
    "reindeer": {"cat": "passive", "diet": "herb", "herd": True, "protect": "shield", "breed": ["winter_berry"],
                 "grow": 1.0, "tame": "trust", "by": ["feed", "trust"], "foods": ["winter_berry", "berry", "carrot"],
                 "need": 4},
    "moose": {"cat": "neutral", "diet": "herb", "protect": "attack", "breed": None},
    "polar_bear": {"cat": "aggressive", "diet": "carn", "active": "any"},
    "lynx": {"cat": "passive", "diet": "carn", "active": "night"},
    "beaver": {"cat": "passive", "diet": "herb", "breed": None},
    "beach_crab": {"cat": "passive", "diet": "scav"},
    "sea_turtle": {"cat": "passive", "diet": "herb"},
    "seagull": {"cat": "passive", "diet": "carn"},
    "marmot": {"cat": "passive", "diet": "herb", "hide": True},
}
VOICE = {"lion": "roar", "zebra": "amb_horse", "giraffe": "amb_deer", "elephant": "amb_bear", "reindeer": "amb_deer",
         "moose": "amb_deer", "polar_bear": "amb_bear", "lynx": "amb_fox", "beaver": "amb_squeak",
         "beach_crab": "amb_beetle", "sea_turtle": "amb_squeak", "seagull": "bird", "marmot": "amb_squeak"}
FAUNA_ADD = {
    "savanna": [("zebra", 2.4), ("giraffe", 1.3), ("elephant", 0.8), ("lion", 0.9)],
    "tundra": [("reindeer", 2.4), ("polar_bear", 0.5)],
    "snowy_forest": [("moose", 1.0), ("lynx", 0.8), ("reindeer", 1.0)],
    "snowy_mountains": [("marmot", 1.2), ("lynx", 0.4)],
    "rocky_mountains": [("marmot", 1.8)],
    "swamp": [("beaver", 1.4)],
    "green_forest": [("beaver", 0.5)],
    "waterfall_valley": [("beaver", 1.2)],
    "coral_shores": [("beach_crab", 2.6), ("sea_turtle", 1.1), ("seagull", 2.2)],
}

# ------------------------------------------------------------------------------------------ bitkiler ve yapılar
NEW_NATURE = {
    "acacia": {"name": "Akasya", "type": "tree", "hp": 7, "block": True, "regrow": 800.0,
               "drops": {"acacia_wood": 5, "leaves": 1}},
    "baobab": {"name": "Baobab", "type": "tree", "hp": 14, "block": True, "regrow": 1600.0,
               "drops": {"baobab_wood": 7, "leaves": 1}, "bonus": {"baobab_fruit": (0.6, 2)}},
    "termite_mound": {"name": "Termit Tepesi", "type": "rock", "hp": 6, "block": True, "drops": {"clay": 3},
                      "bonus": {"sand": (0.5, 1)}},
    "saguaro": {"name": "Saguaro Kaktüsü", "type": "cactus", "hp": 5, "block": True, "regrow": 1100.0,
                "drops": {"cactus_flesh": 3}},
    "bamboo": {"name": "Bambu", "type": "tree", "hp": 3, "block": True, "regrow": 300.0, "drops": {"bamboo": 3}},
    "shell_pile": {"name": "Deniz Kabukları", "type": "pick", "hp": 1, "regrow": 600.0, "drops": {"seashell": 2}},
    "coral": {"name": "Mercan", "type": "pick", "hp": 2, "regrow": 1200.0, "drops": {"coral": 1}},
    "beaver_dam": {"name": "Kunduz Barajı", "type": "rock", "hp": 5, "block": True, "drops": {"dry_wood": 4},
                   "bonus": {"fiber": (0.6, 2)}},
    "inuksuk": {"name": "İnuksuk Taş İşareti", "type": "rock", "hp": 12, "block": True, "drops": {"stone": 5},
                "landmark": True},
    "adobe_ruin": {"name": "Kerpiç Harabesi", "type": "rock", "hp": 16, "block": True,
                   "drops": {"clay": 4, "stone": 2}, "bonus": {"brick": (0.5, 3)}, "landmark": True},
    "sandstone_arch": {"name": "Kumtaşı Kemer", "type": "rock", "hp": 22, "block": True, "drops": {"stone": 6},
                       "bonus": {"sand": (0.7, 3)}, "landmark": True},
}
FLORA_ADD13 = {
    "savanna": {DRY: [("acacia", 0.012), ("termite_mound", 0.006), ("baobab", 0.002)],
                GRASS: [("acacia", 0.02), ("baobab", 0.003), ("termite_mound", 0.004)]},
    "desert": {SAND: [("saguaro", 0.006), ("adobe_ruin", 0.0004)], DUNE: [("saguaro", 0.003)],
               ROCKY: [("sandstone_arch", 0.002)]},
    "red_canyon": {DRY: [("saguaro", 0.006)], ROCKY: [("sandstone_arch", 0.003)]},
    "tropical_forest": {JUNGLE: [("bamboo", 0.03)], GRASS: [("bamboo", 0.02)]},
    "tundra": {SNOW: [("inuksuk", 0.0012)], GRASS: [("inuksuk", 0.0012)]},
    "coral_shores": {SAND: [("shell_pile", 0.03), ("coral", 0.012)]},
    "swamp": {MUD: [("beaver_dam", 0.004)]},
    "waterfall_valley": {GRASS: [("beaver_dam", 0.002)], FOREST: [("beaver_dam", 0.002)]},
    "green_forest": {FOREST: [("beaver_dam", 0.0006)]},
    "meadow": {MEADOW: [("termite_mound", 0.0)]},
}
NEW_WOODS = {
    "acacia_wood": ("Akasya Odunu", "Savan akasyasının sert, turuncumsu odunu.", 2, "#b06a3a"),
    "baobab_wood": ("Baobab Odunu", "Yumuşak ve süngerimsi; çok su tutar.", 2, "#a8886c"),
    "bamboo": ("Bambu", "Hızlı büyüyen, içi boş sağlam kamış. İnşada odun yerine geçer.", 1, "#74b03c"),
}
NEW_ITEMS = {
    "seashell": {"name": "Deniz Kabuğu", "cat": "resource", "stack": 50, "material": True, "price": 2,
                 "desc": "Kumsaldan toplanan kabuk. Süs, kireç ve takı yapımında kullanılır."},
    "coral": {"name": "Mercan", "cat": "resource", "stack": 30, "material": True, "price": 4,
              "desc": "Sığ kıyı sularında yetişen mercan parçası. Takı ve boya için değerli."},
    "antler": {"name": "Boynuz", "cat": "resource", "stack": 20, "material": True, "price": 4,
               "desc": "Geyik boynuzu. Alet sapı ve süs eşyası olarak işlenir."},
    "baobab_fruit": {"name": "Baobab Meyvesi", "cat": "food", "stack": 20, "food": 8, "nutr": 6, "price": 3,
                     "desc": "Ekşimsi, besleyici kuru meyve. 'Maymun ekmeği' de denir."},
}
NEW_RECIPES = (
    ("seashell_lime", "clay", {"seashell": 4}, "furnace", 3.0, 2),
    ("antler_arrows", "arrow", {"antler": 1, "wood": 2, "fiber": 2}, "weapon_bench", 2.0, 8),
    ("antler_charm", "bone_charm", {"antler": 2, "rope": 1}, "jewelry", 2.5, 1),
    ("coral_brooch", "copper_brooch", {"coral": 2, "seashell": 2, "copper_ingot": 1}, "jewelry", 3.0, 1),
    ("bamboo_rope", "rope", {"bamboo": 2}, None, 1.0, 1),
)
STRUCT_TEXT = {"savanna": ["Termit tepesi", "Baobab"], "desert": ["Kerpiç harabesi", "Kumtaşı kemer"],
               "tundra": ["İnuksuk taş işareti"], "swamp": ["Kunduz barajı"], "red_canyon": ["Kumtaşı kemer"],
               "coral_shores": ["Mercan resifi"]}

_DONE = []


def _cum(rows_by_tile):
    out = {}
    for tile, rows in rows_by_tile.items():
        acc, lst = 0.0, []
        for k, p in rows:
            if p <= 0:
                continue
            acc += p
            lst.append((acc, k))
        out[tile] = lst
    return out


def register():
    if _DONE:
        return
    _DONE.append(True)
    from .. import woods as W
    from ..nature import NATURE
    from .. import world as WD
    from .. import entities as E
    from .. import ecosystem as ECO
    # odun türleri ve eşyalar
    for iid, (name, desc, price, col) in NEW_WOODS.items():
        W.WOODS.setdefault(iid, (name, desc, price, col))
        if iid not in ITEMS:
            ITEMS[iid] = {"name": name, "cat": "resource", "stack": 50, "material": True, "price": price,
                          "desc": desc + " Tariflerde Odun yerine kullanılabilir.", "wood": True}
        if iid not in W.WOOD_GROUP:
            W.WOOD_GROUP.append(iid)
    ITEMS["wood"]["group"] = list(W.WOOD_GROUP)
    W.TREE_WOOD.setdefault("acacia", "acacia_wood")
    W.TREE_WOOD.setdefault("baobab", "baobab_wood")
    for iid, spec in NEW_ITEMS.items():
        if iid not in ITEMS:
            ITEMS[iid] = dict(spec)
    for rid, out, needs, st, tm, n in NEW_RECIPES:
        if rid in RECIPE_BY_ID or out not in ITEMS or not all(k in ITEMS for k in needs):
            continue
        r = {"id": rid, "out": out, "n": n, "needs": needs, "station": st, "time": tm}
        RECIPES.append(r)
        RECIPE_BY_ID[rid] = r
    # doğal nesneler
    for k, spec in NEW_NATURE.items():
        if k not in NATURE:
            NATURE[k] = dict(spec)
        n = NATURE[k]
        WD.OBJ_SPECS.setdefault(k, {"hp": n["hp"], "block": n.get("block", False)})
        if n.get("regrow"):
            WD.REGROW.setdefault(k, n["regrow"])
        if n["type"] == "tree":
            WD.TREE_KINDS.add(k)
    # biyom bitki tablosu (revizyon 13)
    for bid, b in BIOMES.items():
        base = b.get("flora11") or b["flora"]
        f13 = {t: list(rows) for t, rows in base.items()}
        for tile, rows in FLORA_ADD13.get(bid, {}).items():
            f13[tile] = f13.get(tile, []) + list(rows)
        b["flora13"] = f13
        b["_flora_cum13"] = _cum(f13)
        for s in STRUCT_TEXT.get(bid, ()):
            if s not in b.setdefault("structures", []):
                b["structures"].append(s)
    # canlılar
    for k, spec in NEW_SPECS.items():
        E.SPECS.setdefault(k, dict(spec))
        ECO.ECO.setdefault(k, dict(NEW_ECO.get(k, {"cat": "passive", "diet": "herb"})))
    for bid, lst in FAUNA_ADD.items():
        if bid not in BIOMES:
            continue
        fa = BIOMES[bid].setdefault("fauna", [])
        have = {k for k, _ in fa}
        fa.extend((k, w) for k, w in lst if k not in have and k in E.SPECS)
    try:
        from .. import creature_voices as CV
        for k, v in VOICE.items():
            CV.VOICE.setdefault(k, v)
    except ImportError:
        pass


def real_world(biome):
    """(karşılık, tanım) ya da None (fantastik biyom)."""
    return REAL_WORLD.get(biome)


class EcologyMixin:
    def _eco_v1037_tick(self):
        """Gerçek dünya karşılığı olan bir biyoma ilk kez girildiğinde kısa bir not (kayıt başına bir kez)."""
        st = self.__dict__.setdefault("eco_seen", [])
        bid = getattr(self, "biome", None)
        if not bid or bid in st or getattr(self, "ever", None):     # Tarım ve Doğa: tek harita, bölge adları kendi yazar
            return
        st.append(bid)
        rw = REAL_WORLD.get(bid)
        if rw:
            self.msg("%s: gerçek dünyadaki %s gibi. %s" % (BIOMES[bid]["name"], rw[0].lower(), rw[1]), 6)
