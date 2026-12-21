"""v0.4.0 canlı ekosistemi: merkezî canlı veri modeli (ECO), yeni türler, ihtiyaçlar, beslenme, su içme,
uyku/dinlenme, sürü, saklanma, bölge, yavru koruma, besin zinciri (leş dahil), bölgesel popülasyon,
üreme/yavru büyümesi, göç kancaları ve nadir varyantlar.

Tasarım: SPECS (entities.py) hareket/savaş değerlerini, ECO ise ekolojik/evcilleştirme özelliklerini tutar.
Yeni bir canlı eklemek için SPECS + ECO kaydı yeterlidir; yapay zekâ yeniden yazılmaz.
Hesaplamalar hafiftir: ihtiyaçlar 0,5 sn'de bir işlenir, oyuncudan uzak canlılar seyrek güncellenir."""

import math

from .config import TILE, DAY_LENGTH
from .biomes import (GRASS, FOREST, MEADOW, LEAVES, MOSS, SNOW, JUNGLE, DRY, MYCEL, MUD, MARSH, SAND, DUNE,
                     ASH, BASALT, ROCKY, LAVA, WATER, DEEP, CAVE_FLOOR, DIRT_FLOOR, CRYSTAL_FLOOR, ANCIENT_FLOOR,
                     DEEP_FLOOR)

# ------------------------------------------------------------------------------------------ yeni türler
# (hareket/savaş alanları entities.SPECS ile aynı biçimde)
NEW_SPECS = {
    "horse": {"name": "Yaban Atı", "ai": "prey", "hp": 26, "speed": 58, "run": 185, "radius": 13,
              "flee_r": 150, "fears": [("wolf", 210)], "drops": {"raw_meat": 3}, "hide": 1.0},
    "camel": {"name": "Deve", "ai": "prey", "hp": 30, "speed": 42, "run": 130, "radius": 14,
              "flee_r": 90, "drops": {"raw_meat": 3}, "hide": 1.0},
    "hedgehog": {"name": "Kirpi", "ai": "prey", "hp": 4, "speed": 34, "run": 80, "radius": 6,
                 "flee_r": 55, "fears": [("fox", 70)], "drops": {"raw_meat": 1}, "armor": 1},
    "spore_toad": {"name": "Spor Kurbağası", "ai": "prey", "hp": 5, "speed": 36, "run": 110, "radius": 7,
                   "flee_r": 65, "drops": {"raw_meat": 1}, "bonus": {"glow_mushroom": 1}},
    "lava_crab": {"name": "Lav Yengeci", "ai": "defensive", "hp": 16, "speed": 34, "run": 110, "radius": 9,
                  "guard_r": 55, "damage": 6, "attack": "Lav yengeci kıskacı", "drops": {"raw_meat": 1},
                  "bonus": {"obsidian": 1}, "armor": 3, "weak": {"blunt": 1.4}},
    "crow": {"name": "Karga", "ai": "scavenger", "hp": 3, "speed": 55, "run": 150, "radius": 6,
             "flee_r": 85, "drops": {"raw_meat": 1}},
    "vulture": {"name": "Akbaba", "ai": "scavenger", "hp": 7, "speed": 48, "run": 140, "radius": 9,
                "flee_r": 100, "drops": {"raw_meat": 1}},
    "songbird": {"name": "Ötücü Kuş", "ai": "ambient", "habitat": "air", "hp": 1, "speed": 62, "radius": 4,
                 "night": 0.05, "drops": {}},
    "clockwork_beetle": {"name": "Kurmalı Böcek", "ai": "defensive", "hp": 30, "speed": 40, "run": 120,
                         "radius": 10, "guard_r": 40, "damage": 6, "attack": "Kurmalı böcek kıskacı",
                         "drops": {"gear": 1}, "armor": 4, "weak": {"blunt": 1.5}},
    # v0.5.0 çiftlik hayvanları (yabanî hâlleri doğada; evcilleştirilince ürün verir)
    "chicken": {"name": "Tavuk", "ai": "prey", "hp": 4, "speed": 34, "run": 105, "radius": 6, "flee_r": 60,
                "fears": [("fox", 120)], "drops": {"raw_meat": 1, "feather": 1}},
    "cow": {"name": "İnek", "ai": "prey", "hp": 24, "speed": 30, "run": 95, "radius": 13, "flee_r": 70,
            "fears": [("wolf", 160)], "drops": {"raw_meat": 3, "hide": 1}},
    "sheep": {"name": "Koyun", "ai": "prey", "hp": 12, "speed": 34, "run": 110, "radius": 11, "flee_r": 75,
              "fears": [("wolf", 170)], "drops": {"raw_meat": 2, "wool": 1}},
}
# Yeni türlerin biyom dağılımı (biyomlara özgü; başka biyomda kendiliğinden doğmazlar)
NEW_FAUNA = {
    "green_forest": [("songbird", 3), ("crow", 1.2), ("hedgehog", 1.5), ("horse", 0.8), ("chicken", 1.0)],
    "meadow": [("horse", 2.2), ("songbird", 2), ("crow", 0.8), ("cow", 1.6), ("sheep", 1.8), ("chicken", 1.2)],

    "dense_forest": [("hedgehog", 2), ("songbird", 1.5)],
    "autumn_forest": [("hedgehog", 2.5), ("crow", 1.5)],
    "desert": [("camel", 1.6), ("vulture", 1.2)],
    "snowy_forest": [("crow", 1.0)],
    "rocky_mountains": [("vulture", 0.8)],
    "volcanic": [("lava_crab", 2.4)],
    "mushroom_forest": [("spore_toad", 3.5)],
    "cave_4": [("clockwork_beetle", 1.0)],
}

# ------------------------------------------------------------------------------------------ merkezî veri
# cat: passive / neutral / aggressive (yalnızca veri; tür AI'sından bağımsız ayarlanabilir)
# diet: herb / carn / omni / scav / insect   · active: day / night / any (uyku zamanı)
# herd: sürü üyelerinin bir arada kalma eğilimi · hide: tehlikede çalı/ot arasına saklanır
# protect: yavrusunu "attack" (saldırarak) ya da "shield" (önüne geçip kaçırarak) korur
# breed: üreme için uygun besin · grow: yavrunun yetişkinleşme süresi (oyun günü)
# tame: full / trust / None · by: yöntemler (feed, raise, trust, item, ritual, repair)
# foods: evcilleştirme/besleme yiyecekleri · need: gereken besleme sayısı · item: özel eşya
# cmds: verilebilen komutlar · helpers: yardımcı yetenekler · pack: taşıma yuvası · mount: binek değerleri
# variants: [(kimlik, ad, olasılık, bonus)] — nadirlik merkezi veriden ayarlanır
ECO = {
    "rabbit": {"cat": "passive", "diet": "herb", "hide": True, "breed": ["berry", "flower"], "grow": 0.6,
               "tame": "full", "by": ["feed", "raise"], "foods": ["berry", "flower", "winter_berry"], "need": 2,
               "cmds": ["follow", "stay", "come", "home"], "helpers": [],
               "variants": [("spotted", "Benekli Tavşan", 0.08, {}), ("snow", "Ak Tavşan", 0.03, {"hp": 1.1})]},
    "deer": {"cat": "passive", "diet": "herb", "herd": True, "protect": "shield", "breed": ["berry"], "grow": 1.0,
             "tame": "trust", "by": ["feed", "trust"], "foods": ["berry", "winter_berry", "acorn"], "need": 3,
             "variants": [("white", "Ak Geyik", 0.025, {"hp": 1.15}), ("dark", "Kızıl Geyik", 0.06, {})]},
    "fox": {"cat": "passive", "diet": "omni", "active": "night", "breed": ["raw_meat"], "grow": 0.8,
            "tame": "full", "by": ["feed", "raise"], "foods": ["raw_meat", "cooked_meat", "pet_treat", "raw_fish"],
            "need": 3, "cmds": ["follow", "stay", "come", "away", "attack", "home", "goto"],
            "helpers": ["track", "hunt"], "dmg": 3,
            "variants": [("silver", "Gümüş Tilki", 0.03, {"speed": 1.06})]},
    "wolf": {"cat": "aggressive", "diet": "carn", "herd": True, "active": "any", "protect": "attack",
             "breed": ["raw_meat"], "grow": 1.2, "tame": "full", "by": ["raise"],
             "foods": ["raw_meat", "cooked_meat", "pet_treat", "raw_fish"], "need": 3,
             "cmds": ["follow", "stay", "come", "away", "guard", "attack", "defend", "home", "goto"],
             "helpers": ["defend", "hunt", "track"], "dmg": 7,
             "variants": [("black", "Kara Kurt", 0.04, {"hp": 1.12}), ("white", "Ak Kurt", 0.02, {"speed": 1.05})]},
    "boar": {"cat": "neutral", "diet": "omni", "herd": True, "protect": "attack", "breed": ["acorn", "mushroom"],
             "grow": 0.9, "tame": "full", "by": ["feed", "raise"], "foods": ["acorn", "mushroom", "berry"], "need": 3,
             "cmds": ["follow", "stay", "come", "home"], "helpers": ["dig"], "dmg": 4,
             "variants": [("pale", "Ak Domuz", 0.03, {})]},
    "squirrel": {"cat": "passive", "diet": "herb", "hide": True, "breed": ["acorn"], "grow": 0.5,
                 "variants": [("black", "Kara Sincap", 0.05, {})]},
    "desert_fox": {"cat": "passive", "diet": "omni", "active": "night", "breed": ["raw_meat"]},
    "snake": {"cat": "aggressive", "diet": "carn", "hide": True, "active": "any"},
    "scorpion": {"cat": "aggressive", "diet": "carn", "active": "night"},
    "lizard": {"cat": "passive", "diet": "insect", "hide": True},
    "desert_hare": {"cat": "passive", "diet": "herb", "hide": True, "breed": ["cactus_flesh"]},
    "snow_hare": {"cat": "passive", "diet": "herb", "hide": True, "breed": ["winter_berry"],
                  "variants": [("grey", "Boz Kar Tavşanı", 0.05, {})]},
    "arctic_fox": {"cat": "passive", "diet": "omni", "active": "any", "breed": ["raw_meat"]},
    "mountain_goat": {"cat": "neutral", "diet": "herb", "herd": True, "protect": "attack",
                      "breed": ["fiber", "berry"], "grow": 0.9, "tame": "full", "by": ["feed", "raise"],
                      "foods": ["fiber", "berry", "winter_berry"], "need": 4,
                      "cmds": ["follow", "stay", "come", "home", "goto"], "helpers": ["carry"], "pack": 6, "dmg": 4},
    "bear": {"cat": "neutral", "diet": "omni", "protect": "attack", "breed": None,
             "tame": "trust", "by": ["feed", "trust"], "foods": ["berry", "cooked_fish", "raw_fish"], "need": 5,
             "variants": [("cinnamon", "Tarçın Ayı", 0.04, {})]},
    "frog": {"cat": "passive", "diet": "insect", "breed": None},
    "crocodile": {"cat": "aggressive", "diet": "carn", "active": "any"},
    "monkey": {"cat": "passive", "diet": "herb", "herd": True, "breed": ["banana"], "grow": 0.8,
               "tame": "trust", "by": ["feed", "trust"], "foods": ["banana", "tropical_fruit"], "need": 3},
    "parrot": {"cat": "passive", "diet": "herb", "tame": "full", "by": ["feed"],
               "foods": ["tropical_fruit", "banana", "berry"], "need": 2,
               "cmds": ["follow", "stay", "come", "home"], "helpers": ["find"],
               "variants": [("gold", "Altın Papağan", 0.03, {})]},
    "toucan": {"cat": "passive", "diet": "herb"},
    "jaguar": {"cat": "aggressive", "diet": "carn", "active": "night", "variants": [("black", "Kara Panter", 0.05, {})]},
    "ember_lizard": {"cat": "neutral", "diet": "insect", "active": "any"},
    "glow_bug": {"cat": "passive", "diet": "insect"},
    "butterfly": {"cat": "passive", "diet": "insect", "variants": [("glow", "Işıltılı Kelebek", 0.04, {"glow": True})]},
    "bee": {"cat": "passive", "diet": "insect"},
    "eagle": {"cat": "passive", "diet": "carn", "tame": "full", "by": ["ritual"], "item": "bond_charm",
              "cmds": ["follow", "stay", "home"], "helpers": ["scout", "fly"]},
    "owl": {"cat": "passive", "diet": "carn", "active": "night"},
    "mosquito": {"cat": "passive", "diet": "insect"},
    "heron": {"cat": "passive", "diet": "carn"},
    "swamp_fish": {"cat": "passive", "diet": "insect"},
    "bat": {"cat": "passive", "diet": "insect", "active": "night"},
    "cave_beetle": {"cat": "passive", "diet": "herb", "active": "any"},
    "cave_rat": {"cat": "passive", "diet": "omni", "active": "any", "hide": True, "breed": ["mushroom"]},
    "blind_salamander": {"cat": "passive", "diet": "insect", "active": "any"},
    "cave_spider": {"cat": "aggressive", "diet": "carn", "active": "any"},
    "cave_lurker": {"cat": "aggressive", "diet": "carn", "active": "any"},
    "crystal_crawler": {"cat": "neutral", "diet": "insect", "active": "any",
                        "variants": [("prism", "Prizma Sürüngen", 0.03, {"glow": True})]},
    "ice_beetle": {"cat": "neutral", "diet": "insect", "active": "any"},
    # v0.5.0 çiftlik hayvanları
    "chicken": {"cat": "passive", "diet": "herb", "herd": True, "protect": "shield", "breed": ["wheat", "corn"],
                "grow": 0.6, "tame": "full", "by": ["feed", "raise"], "foods": ["wheat", "corn", "berry", "seed_wheat"],
                "need": 3, "cmds": ["follow", "stay", "come", "home"], "helpers": []},
    "cow": {"cat": "passive", "diet": "herb", "herd": True, "protect": "shield", "breed": ["wheat", "fiber"],
            "grow": 1.2, "tame": "full", "by": ["feed", "raise"], "foods": ["wheat", "fiber", "carrot", "corn"],
            "need": 4, "cmds": ["follow", "stay", "come", "home", "goto"], "helpers": []},
    "sheep": {"cat": "passive", "diet": "herb", "herd": True, "protect": "shield", "breed": ["wheat", "fiber"],
              "grow": 1.0, "tame": "full", "by": ["feed", "raise"], "foods": ["wheat", "fiber", "carrot"],
              "need": 4, "cmds": ["follow", "stay", "come", "home", "goto"], "helpers": [],
              "variants": [("black", "Kara Koyun", 0.08, {})]},
    # v0.4.0 yeni türler
    "horse": {"cat": "passive", "diet": "herb", "herd": True, "protect": "shield", "breed": ["berry", "acorn"],
              "grow": 1.0, "tame": "full", "by": ["trust", "item", "raise"], "foods": ["berry", "acorn", "winter_berry"],
              "need": 4, "item": "saddle", "cmds": ["follow", "stay", "come", "home", "goto"],
              "helpers": ["mount", "carry", "swim"], "pack": 9,
              "mount": {"speed": 1.85, "stamina": 100, "swim": True},
              "variants": [("bay", "Doru At", 0.35, {}), ("grey", "Kır At", 0.2, {}),
                           ("wind", "Rüzgâr Atı", 0.02, {"speed": 1.1})]},
    "camel": {"cat": "passive", "diet": "herb", "herd": True, "protect": "shield", "breed": ["cactus_flesh"],
              "grow": 1.2, "tame": "full", "by": ["trust", "item"], "foods": ["cactus_flesh", "berry", "fiber"],
              "need": 3, "item": "saddle", "cmds": ["follow", "stay", "come", "home", "goto"],
              "helpers": ["mount", "carry"], "pack": 12, "mount": {"speed": 1.55, "stamina": 160, "swim": False},
              "variants": [("white", "Ak Deve", 0.03, {})]},
    "hedgehog": {"cat": "passive", "diet": "insect", "active": "night", "hide": True, "breed": ["berry"], "grow": 0.5,
                 "tame": "full", "by": ["feed"], "foods": ["berry", "mushroom", "pet_treat"], "need": 2,
                 "cmds": ["follow", "stay", "come", "home"], "helpers": []},
    "spore_toad": {"cat": "passive", "diet": "fungi", "breed": ["mushroom"], "grow": 0.5,
                   "variants": [("bright", "Parlak Spor Kurbağası", 0.06, {"glow": True})]},
    "lava_crab": {"cat": "neutral", "diet": "scav", "active": "any", "protect": "attack"},
    "crow": {"cat": "passive", "diet": "scav", "herd": True, "tame": "full", "by": ["feed"],
             "foods": ["raw_meat", "berry", "pet_treat"], "need": 2,
             "cmds": ["follow", "stay", "come", "home"], "helpers": ["find"],
             "variants": [("white", "Ak Karga", 0.02, {})]},
    "vulture": {"cat": "passive", "diet": "scav"},
    "songbird": {"cat": "passive", "diet": "insect",
                 "variants": [("blue", "Mavi Ötücü", 0.15, {}), ("red", "Kızıl Ötücü", 0.12, {})]},
    "clockwork_beetle": {"cat": "neutral", "diet": "none", "active": "any", "tame": "full", "by": ["repair"],
                         "repair": {"gear": 2, "spring": 1},
                         "cmds": ["follow", "stay", "come", "guard", "defend", "home", "goto"],
                         "helpers": ["carry", "find_ore", "defend"], "pack": 4, "dmg": 6},
}
DEFAULT_CAT = {"prey": "passive", "hunter": "passive", "ambient": "passive", "scavenger": "passive",
               "defensive": "neutral", "predator": "aggressive"}
CAT_NAMES = {"passive": "Pasif", "neutral": "Nötr", "aggressive": "Agresif"}
DIET_NAMES = {"herb": "Otçul", "carn": "Etçil", "omni": "Hepçil", "scav": "Leşçil", "insect": "Böcekçil",
              "fungi": "Mantarcıl", "none": "Beslenmez (mekanik)"}
TAME_NAMES = {"full": "Evcilleştirilebilir", "trust": "Güven kazanılabilir", None: "Evcilleştirilemez"}
METHOD_NAMES = {"feed": "besleme", "raise": "yavruyken yetiştirme", "trust": "güven kazanma",
                "item": "özel eşya", "ritual": "ritüel", "repair": "onarım"}
CMD_NAMES = {"follow": "Takip et", "stay": "Bekle", "come": "Gel", "away": "Uzak dur", "guard": "Koru",
             "attack": "Saldır", "defend": "Savun", "home": "Eve dön", "goto": "Noktaya git"}
HELPER_NAMES = {"track": "İz sürme", "hunt": "Avcılık desteği", "defend": "Savunma", "carry": "Eşya taşıma",
                "find": "Kaynak bulma", "find_ore": "Cevher bulma", "mount": "Binek", "swim": "Suda taşıma",
                "scout": "Gözcülük", "fly": "Uçarak eve taşıma", "dig": "Toprağı eşeleme (mantar/palamut)"}

GRAZE_TILES = {GRASS, FOREST, MEADOW, LEAVES, MOSS, SNOW, JUNGLE, DRY, MUD}
FUNGI_TILES = {MYCEL}
FORAGE = {"fruit_bush", "winter_bush", "bush", "tall_grass", "fern", "flower_red", "flower_yellow", "flower_blue",
          "leaf_pile", "mushroom", "reeds", "lily", "moss_patch"}
COVER = {"bush", "fruit_bush", "winter_bush", "tall_grass", "fern", "reeds", "dead_bush", "leaf_pile"}
REGION = 48                      # bölgesel popülasyon hücresi (karo)
NEED_STEP = 0.5                  # ihtiyaç ve hedef güncelleme aralığı (sn)
CARCASS_LIFE = 120.0
LOD_DIST = 640.0                 # bu mesafeden uzak canlılar seyrek güncellenir


def eco(kind):
    """Bir türün ekolojik verisi; eksik alanlar AI tipinden türetilir."""
    from .entities import SPECS
    d = ECO.get(kind)
    if d is None or "_ok" not in d:
        d = dict(d or {})
        ai = SPECS[kind]["ai"]
        d.setdefault("cat", DEFAULT_CAT.get(ai, "passive"))
        d.setdefault("diet", {"prey": "herb", "hunter": "omni", "predator": "carn", "defensive": "omni",
                              "scavenger": "scav"}.get(ai, "insect"))
        d.setdefault("active", "day")
        d.setdefault("herd", False)
        d.setdefault("hide", False)
        d.setdefault("protect", None)
        d.setdefault("breed", None)
        d.setdefault("grow", 0.8)
        d.setdefault("tame", None)
        d.setdefault("by", [])
        d.setdefault("foods", [])
        d.setdefault("need", 3)
        d.setdefault("cmds", [])
        d.setdefault("helpers", [])
        d.setdefault("pack", 0)
        d.setdefault("variants", [])
        d["_ok"] = True
        ECO[kind] = d
    return d


def variant_info(kind, vid):
    for v in eco(kind)["variants"]:
        if v[0] == vid:
            return v
    return None


def display_name(a):
    if a.pet:
        return a.pet["name"]
    v = variant_info(a.kind, a.variant) if a.variant else None
    base = v[1] if v and v[2] < 0.1 else a.spec["name"]
    return ("%s (yavru)" % base) if a.age == "baby" else base


def _dist2(ax, ay, bx, by):
    return (ax - bx) ** 2 + (ay - by) ** 2


class EcoMixin:
    """AnimalManager'a eklenen ekosistem davranışları."""

    def eco_setup(self):
        self.carcasses = []                 # [x, y, kalan et, ömür, tür]
        self.hunted = {}                    # bölge -> av baskısı (oyuncu); balık için ("w", x, y)
        self.pressure = {}                  # bölge -> doğal av baskısı (avcılar)
        self.eco_day = getattr(self.game, "day", 1)
        self._breed_t = 15.0
        self._seen_rare = set()

    # -------------------------------------------------------------- doğum
    def eco_new(self, a, baby=False, variant=None, genes=None):
        g = self.game
        rng = g.rng
        e = eco(a.kind)
        if variant is None and e["variants"]:
            r = rng.random()
            from .seasonal_life import variant_mult      # v0.5.0 PDF: Nadir Canlı Gözlemi
            vm = variant_mult(g)
            for vid, _n, ch, _b in e["variants"]:
                ch = min(0.5, ch * vm)
                if r < ch:
                    variant = vid
                    break
                r -= ch
        a.variant = variant
        if variant:
            b = variant_info(a.kind, variant)[3]
            a.hp *= b.get("hp", 1.0)
            a.speed_k = b.get("speed", 1.0)
            a.glow = bool(b.get("glow"))
        from .genetics import wild_genes, apply_animal        # v1.0.0 kalıtsal özellikler
        a.genes = genes or wild_genes(rng, self._climate_at(a.x, a.y))
        apply_animal(a)
        if baby:
            a.age = "baby"
            a.grow = e["grow"] * DAY_LENGTH
            a.hp *= 0.4
        a.hunger = rng.uniform(55, 100)
        a.thirst = rng.uniform(55, 100)
        a.energy = rng.uniform(60, 100)

    # -------------------------------------------------------------- bölgesel popülasyon
    @staticmethod
    def region_of(x, y):
        return (int(x // (TILE * REGION)), int(y // (TILE * REGION)))

    def pop_factor(self, x, y, kind=None):
        """Aşırı avlanan bölgede doğma olasılığı düşer (en az %15)."""
        k = self.region_of(x, y)
        h = self.hunted.get(k, 0.0)
        return max(0.15, 1.0 - 0.11 * h)

    def note_kill(self, a, by_player=True):
        if a.ambient or a.pet:
            return
        k = self.region_of(a.x, a.y)
        g = self.game
        if by_player:
            before = self.hunted.get(k, 0.0)
            self.hunted[k] = before + (1.0 if a.spec["ai"] in ("prey", "hunter", "scavenger") else 0.6)
            if before < 6 <= self.hunted[k]:
                g.msg("Bu bölgede av hayvanları azaldı. Doğa toparlanana kadar başka yerde avlan.", 4)
                g.journal_event("Aşırı avlanma: bir bölgedeki canlı sayısı azaldı")
        else:
            self.pressure[k] = self.pressure.get(k, 0.0) + 0.3

    def eco_daily(self):
        """Doğal yenilenme ve göç: her oyun gününde av baskısı azalır; komşusu sağlıklı bölgeler daha hızlı
        toparlanır (komşu bölgelerden canlı göçü)."""
        new = {}
        for k, h in self.hunted.items():
            # bölge anahtarı (x, y) ya da balık baskısı için ("w", x, y)
            pre, (kx, ky) = k[:-2], k[-2:]
            nb = [self.hunted.get(pre + (kx + dx, ky + dy), 0.0) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]
            healthy = sum(1 for x in nb if x < 3)
            h *= 0.6 - 0.04 * healthy
            if h > 0.3:
                new[k] = round(h, 2)
        self.hunted = new
        self.pressure = {k: v * 0.5 for k, v in self.pressure.items() if v * 0.5 > 0.2}

    # -------------------------------------------------------------- göç kancaları (mevsim sistemine hazır)
    def migration_bias(self, a):
        """Göç yönü: (dx, dy) birim vektör ya da None. Şimdilik: besin bulamayan ve av baskısı yüksek bölgedeki
        otçullar komşu sağlıklı bölgeye yönelir. Mevsim sistemi geldiğinde season_pref burada değerlendirilir."""
        from .seasonal_life import season_migration     # v0.5.0 PDF: mevsimsel göç
        sm = season_migration(self, a)
        if sm is not None:
            return sm
        if a.mig is not None:
            return a.mig
        k = self.region_of(a.x, a.y)
        if self.hunted.get(k, 0) < 4 and a.no_food < 3:
            return None
        best, bv = None, 99
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            v = self.hunted.get((k[0] + dx, k[1] + dy), 0.0)
            if v < bv:
                best, bv = (dx, dy), v
        a.mig = best
        return best

    @staticmethod
    def season_pref(kind, season):
        """Mevsimsel yaşam alanı tercihi: 'warm' / 'cold' / None (v0.5.0 PDF: seasonal_life)."""
        from .seasonal_life import season_pref as _sp
        return _sp(kind, season)

    # -------------------------------------------------------------- leş
    def leave_carcass(self, a):
        if len(self.carcasses) > 24:
            self.carcasses.pop(0)
        meat = max(1, int(a.spec.get("drops", {}).get("raw_meat", 1)))
        self.carcasses.append([a.x, a.y, meat + 1, CARCASS_LIFE, a.kind])

    def carcass_near(self, x, y, r):
        best, bd = None, r * r
        for c in self.carcasses:
            d = _dist2(x, y, c[0], c[1])
            if d < bd:
                best, bd = c, d
        return best

    # -------------------------------------------------------------- sürü uyarısı
    def alarm_herd(self, a, x, y):
        if not eco(a.kind)["herd"] or a.pet:
            return
        for o in self.animals:
            if o is not a and o.alive and o.kind == a.kind and not o.pet and o.flee_timer <= 0 \
                    and _dist2(a.x, a.y, o.x, o.y) < 200 * 200:
                o.flee_timer = 1.2
                o.goal = None
                o.sleep = False

    # -------------------------------------------------------------- ihtiyaçlar ve hedefler
    def eco_needs(self, a, dt):
        """Her NEED_STEP saniyede bir: açlık/susuzluk/enerji, büyüme, uyku. Hedef seçimi _calm'da."""
        a._eco_t += dt
        if a._eco_t < NEED_STEP:
            return
        step = a._eco_t
        a._eco_t = 0.0
        g = self.game
        e = eco(a.kind)
        if e["diet"] != "none":
            from .seasonal_life import hunger_mult      # v0.5.0 PDF: kışın otçullar çabuk acıkır
            hm = hunger_mult(g, e["diet"], self._climate_at(a.x, a.y)) if not a.pet else 1.0
            a.hunger = max(0.0, a.hunger - step * 100.0 / (DAY_LENGTH * 0.7) * hm)
            a.thirst = max(0.0, a.thirst - step * 100.0 / (DAY_LENGTH * 0.55))
        moving = abs(a.vx) + abs(a.vy) > 1
        if a.sleep or a.state == "rest":
            a.energy = min(100.0, a.energy + step * 3.0)
        else:
            a.energy = max(0.0, a.energy - step * (0.35 if moving else 0.08))
        a.love = max(0.0, a.love - step)
        a.breed_cd = max(0.0, a.breed_cd - step)
        if a.age == "baby":
            a.grow -= step * (1.5 if a.hunger > 50 else 1.0)
            if a.grow <= 0:
                a.age = "adult"
                a.hp = max(a.hp, float(a.spec["hp"]) * 0.8)
                if a.pet:
                    g.msg("%s büyüdü ve yetişkin oldu!" % a.pet["name"], 3)
        # uyku: gündüz canlıları gece, gece canlıları gündüz uyur (dinç olanlar uyanık kalabilir)
        night = g.is_night()
        sleepy = (e["active"] == "day" and night) or (e["active"] == "night" and not night)
        if not a.pet:
            from .seasonal_life import hibernating      # v0.5.0 PDF: kış uykusu
            if hibernating(g, a.kind, self._climate_at(a.x, a.y)):
                sleepy = True
        if a.sleep:
            if not sleepy or a.energy >= 100 or a.hurt > 0 or a.flee_timer > 0:
                a.sleep = False
        elif sleepy and a.state in ("idle", "walk", "graze") and not a.pet and a.goal is None \
                and a.energy < 75 and g.rng.random() < 0.12:
            a.sleep = True
            a.vx = a.vy = 0.0
            a.state = "sleep"
        # oyuncu yakınken (görünürken) nadir varyantı günlüğe yaz
        if a.variant and a.kind not in self._seen_rare:
            v = variant_info(a.kind, a.variant)
            if v and v[2] < 0.1 and _dist2(a.x, a.y, g.player.x, g.player.y) < 260 * 260:
                self._seen_rare.add(a.kind)
                if g._journal_mark("rare", "%s@%s" % (a.kind, a.variant), "Nadir canlı gördün: %s" % v[1]):
                    g.msg("Nadir bir canlı: %s!" % v[1], 3)

    def _calm(self, a, dt):
        """Tehlike yokken: beslen, su iç, dinlen, sürüne katıl, yavrunu izle, bölgende kal; yoksa dolaş."""
        g = self.game
        if a.sleep:
            a.vx = a.vy = 0.0
            a.state = "sleep"
            return
        if a.hidden > 0:
            a.hidden -= dt
            a.vx = a.vy = 0.0
            a.state = "hide"
            return
        if a.ambient:
            return self._wander(a, dt)
        # yavru annesini izler
        if a.age == "baby" and a.mother is not None and not a.pet:
            m = self._by_uid(a.mother)
            if m is not None:
                d2 = _dist2(a.x, a.y, m.x, m.y)
                if d2 > 50 * 50:
                    a.state = "walk"
                    self._set_vel(a, m.x - a.x, m.y - a.y, a.spec["speed"] * (1.6 if d2 > 140 * 140 else 1.0))
                    return
            else:
                a.mother = None
        gl = a.goal
        if gl is not None:
            if self._pursue(a, dt, gl):
                return
            a.goal = None
        # yeni hedef seç (seyrek)
        a._think -= dt
        if a._think <= 0:
            a._think = g.rng.uniform(1.2, 2.4)
            if self._choose_goal(a):
                return
        if a.state in ("graze", "drink", "rest", "eat") and a.timer > 0:
            a.timer -= dt
            a.vx = a.vy = 0.0
            return
        self._wander(a, dt)
        self._steer_social(a, dt)

    def _by_uid(self, uid):
        for o in self.animals:
            if o.uid == uid and o.alive:
                return o
        return None

    def _choose_goal(self, a):
        g = self.game
        e = eco(a.kind)
        w = g.world
        tx, ty = int(a.x // TILE), int(a.y // TILE)
        if a.energy < 22:
            a.state = "rest"
            a.timer = g.rng.uniform(4, 8)
            a.vx = a.vy = 0.0
            return True
        if a.thirst < 35 and e["diet"] != "none":
            spot = self._find_water(tx, ty)
            if spot:
                a.goal = ("drink", (spot[0] + 0.5) * TILE, (spot[1] + 0.5) * TILE)
                return True
            a.no_food += 1
        if a.hunger < 45:
            diet = e["diet"]
            if diet == "scav" or (diet in ("carn", "omni") and a.spec["ai"] in ("scavenger", "defensive")):
                c = self.carcass_near(a.x, a.y, 420)
                if c is not None:
                    a.goal = ("carcass", c)
                    return True
            if diet in ("herb", "omni", "fungi", "insect"):
                tile = w.tile_at(tx, ty)
                ok = (tile in FUNGI_TILES) if diet == "fungi" else (tile in GRAZE_TILES or diet == "insect")
                if ok:
                    a.state = "graze"
                    a.timer = g.rng.uniform(2.5, 4.5)
                    a.vx = a.vy = 0.0
                    a.hunger = min(100.0, a.hunger + 35)
                    a.no_food = 0
                    return True
                spot = self._find_forage(tx, ty, diet)
                if spot:
                    a.goal = ("eat", (spot[0] + 0.5) * TILE, (spot[1] + 0.5) * TILE)
                    return True
                a.no_food += 1
        return False

    def _find_water(self, tx, ty, r=10):
        w = self.game.world
        best, bd = None, 10 ** 9
        for dy in range(-r, r + 1, 2):
            for dx in range(-r, r + 1, 2):
                t = w.tile_at(tx + dx, ty + dy)
                if t in (WATER, MARSH) or (t == DEEP and abs(dx) + abs(dy) < 4):
                    d = dx * dx + dy * dy
                    if d < bd:
                        best, bd = (tx + dx, ty + dy), d
        return best

    def _find_forage(self, tx, ty, diet, r=6):
        w = self.game.world
        want = FORAGE if diet != "fungi" else {"mushroom", "glow_mushroom", "mushroom_purple", "giant_mushroom"}
        tiles = FUNGI_TILES if diet == "fungi" else GRAZE_TILES
        best, bd = None, 10 ** 9
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                o = w.obj_at(tx + dx, ty + dy)
                ok = o is not None and o["kind"] in want
                if not ok and (dx + dy) % 3 == 0:
                    ok = w.tile_at(tx + dx, ty + dy) in tiles
                if ok:
                    d = dx * dx + dy * dy
                    if d < bd:
                        best, bd = (tx + dx, ty + dy), d
        return best

    def _pursue(self, a, dt, gl):
        g = self.game
        kind = gl[0]
        if kind == "carcass":
            c = gl[1]
            if c not in self.carcasses:
                return False
            tx_, ty_ = c[0], c[1]
        else:
            tx_, ty_ = gl[1], gl[2]
        d2 = _dist2(a.x, a.y, tx_, ty_)
        reach = a.radius + (26 if kind == "drink" else 14)
        if d2 > reach * reach:
            a.state = "walk"
            self._set_vel(a, tx_ - a.x, ty_ - a.y, a.spec["speed"] * getattr(a, "speed_k", 1.0))
            a.goal_t += dt
            if a.goal_t > 12:                 # ulaşılamıyor: vazgeç
                a.goal_t = 0.0
                return False
            return True
        a.goal_t = 0.0
        a.vx = a.vy = 0.0
        if kind == "drink":
            a.state = "drink"
            a.timer = 2.5
            a.thirst = 100.0
            pass
        elif kind == "eat":
            a.state = "graze"
            a.timer = 3.0
            a.hunger = min(100.0, a.hunger + 45)
            a.no_food = 0
            a.mig = None
        elif kind == "carcass":
            c = gl[1]
            a.state = "eat"
            a.timer = 3.0
            a.hunger = min(100.0, a.hunger + 50)
            c[2] -= 1
            if c[2] <= 0 and c in self.carcasses:
                self.carcasses.remove(c)
        return False

    def _steer_social(self, a, dt):
        """Sürü bütünlüğü, bölge sınırı ve göç eğilimi (dolaşma hızına küçük bir yön ekler)."""
        if a.state != "walk":
            return
        e = eco(a.kind)
        bias = None
        if e["herd"]:
            a._herd_t -= dt
            if a._herd_t <= 0:
                a._herd_t = 1.5
                sx = sy = n = 0
                for o in self.animals:
                    if o is not a and o.alive and o.kind == a.kind and not o.pet \
                            and _dist2(a.x, a.y, o.x, o.y) < 260 * 260:
                        sx += o.x
                        sy += o.y
                        n += 1
                a._herd = (sx / n, sy / n) if n else None
            if a._herd and _dist2(a.x, a.y, *a._herd) > 90 * 90:
                bias = (a._herd[0] - a.x, a._herd[1] - a.y)
        if bias is None and e["cat"] != "passive":
            hx, hy = a.home
            if _dist2(a.x, a.y, hx, hy) > (18 * TILE) ** 2:          # bölgesine döner
                bias = (hx - a.x, hy - a.y)
        if bias is None:
            m = self.migration_bias(a)
            if m:
                bias = m
        if bias:
            d = math.hypot(*bias) or 1.0
            sp = a.spec["speed"]
            a.vx = a.vx * 0.4 + bias[0] / d * sp * 0.6
            a.vy = a.vy * 0.4 + bias[1] / d * sp * 0.6

    def try_hide(self, a):
        """Kaçan küçük canlı yakındaki çalı/ot arasına saklanır (avcılar ve oyuncu daha zor fark eder)."""
        if not eco(a.kind)["hide"] or a.hidden > 0:
            return False
        w = self.game.world
        tx, ty = int(a.x // TILE), int(a.y // TILE)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                o = w.obj_at(tx + dx, ty + dy)
                if o is not None and o["kind"] in COVER:
                    a.hidden = 5.0
                    a.x, a.y = (tx + dx + 0.5) * TILE, (ty + dy + 0.5) * TILE
                    a.vx = a.vy = 0.0
                    return True
        return False

    # -------------------------------------------------------------- yöneticinin seyrek işleri
    def eco_manager_tick(self, dt):
        g = self.game
        for c in self.carcasses:
            c[3] -= dt
        if self.carcasses:
            self.carcasses = [c for c in self.carcasses if c[3] > 0 and c[2] > 0]
        if g.day != self.eco_day:
            self.eco_day = g.day
            self.eco_daily()
        self._amb_t = getattr(self, "_amb_t", 6.0) - dt
        if self._amb_t <= 0:                       # v0.4.0 PDF: türe özgü canlı ve böcek sesleri
            self._amb_t = g.rng.uniform(6, 14)
            from .creature_voices import ambient_tick, insect_tick
            if not ambient_tick(g, self):
                insect_tick(g)
        self._breed_t -= dt
        if self._breed_t <= 0:
            self._breed_t = 20.0
            self._wild_breeding()

    def _wild_breeding(self):
        """Uygun türler: tok, yetişkin iki birey yakınsa ve bölge aşırı avlanmamışsa yavru doğabilir."""
        g = self.game
        land = [a for a in self.animals if a.alive and not a.ambient and not a.pet]
        if len(land) >= self.LAND_TARGET + 6:
            return
        from .seasonal_life import breed_chance          # v0.5.0 PDF: ilkbaharda üreme artar, kışın azalır
        if g.rng.random() > breed_chance(g):
            return
        g.rng.shuffle(land)
        for a in land[:10]:
            e = eco(a.kind)
            if not e["breed"] or a.age != "adult" or a.breed_cd > 0 or a.hunger < 60 or a.sleep:
                continue
            if self.pop_factor(a.x, a.y) < 0.6:
                continue
            mate = None
            for o in land:
                if o is not a and o.kind == a.kind and o.age == "adult" and o.breed_cd <= 0 \
                        and _dist2(a.x, a.y, o.x, o.y) < 150 * 150:
                    mate = o
                    break
            if mate is None:
                continue
            if sum(1 for o in land if o.kind == a.kind) >= 6:
                continue
            self.birth(a, mate)
            return

    def _climate_at(self, x, y):
        from .seasons import climate_of
        from .config import TILE as _T
        try:
            return climate_of(self.game.world.biome_at(int(x // _T), int(y // _T)))
        except Exception:
            return None

    def birth(self, mother, father=None, tamed_owner=None):
        """Yavru doğar. v1.0.0: ebeveynlerin özelliklerini (boyut, hız, dayanıklılık, verim, iklim uyumu) ve
        birinin renk/kürk varyantını alır; küçük sapmalar ve nadiren belirgin bir değişim olur."""
        from .entities import Animal
        from .genetics import inherit
        g = self.game
        b = Animal(mother.kind, mother.x + g.rng.uniform(-12, 12), mother.y + g.rng.uniform(-12, 12), g.rng)
        genes, rare = inherit(getattr(mother, "genes", None), getattr(father, "genes", None) if father else None,
                              g.rng, climate=self._climate_at(mother.x, mother.y))
        parents = [p for p in (mother, father) if p is not None]
        r = g.rng.random()
        variant = parents[0].variant if r < 0.45 else (parents[-1].variant if r < 0.9 else None)
        self.eco_new(b, baby=True, variant=variant, genes=genes)
        b.rare_gene = rare
        if rare and _dist2(b.x, b.y, g.player.x, g.player.y) < 600 * 600:
            g.msg("Yavru ebeveynlerinden belirgin biçimde farklı görünüyor (nadir özellik)!", 3)
        b.mother = mother.uid
        b.home = mother.home
        mother.breed_cd = 360.0
        if father is not None:
            father.breed_cd = 360.0
        self.animals.append(b)
        if _dist2(b.x, b.y, g.player.x, g.player.y) < 400 * 400 and not tamed_owner:
            g.msg("Yakında bir %s yavrusu doğdu." % mother.spec["name"].lower(), 2.5)
        return b

    def protect_young(self, a):
        """Yavrusu tehlikedeyse: 'attack' türleri saldırır, 'shield' türleri araya girip uzaklaşır."""
        mode = eco(a.kind)["protect"]
        if not mode:
            return False
        g = self.game
        p = g.player
        for o in self.animals:
            if o.mother == a.uid and o.alive and o.age == "baby" and not o.pet:
                close = _dist2(o.x, o.y, p.x, p.y) < 85 * 85
                if close or o.hurt > 0:
                    if mode == "attack" and g.rules["hostile"] and p.health > 0 and p.invuln <= 0:
                        a.angry = max(a.angry, 6.0)
                        a.state = "protect"
                        if "damage" in a.spec:
                            self._bite(a)
                            return True
                    mx, my = (o.x + p.x) / 2.0, (o.y + p.y) / 2.0
                    a.state = "protect"
                    self._set_vel(a, mx - a.x, my - a.y, a.spec["run"] * 0.8)
                    o.flee_timer = 1.5
                    return True
        return False


def hunted_dump(hunted):
    """v1.0.0.3.4: av baskısı kaydı. Anahtar (x, y) ya da ("w", x, y) olabilir (balıkçılık); eskiden ikinci tür
    kayıtta çöküyordu."""
    return [list(k) + [v] for k, v in hunted.items()]


def hunted_load(rows):
    out = {}
    for row in rows or ():
        try:
            *key, v = row
            if len(key) == 2:
                k = (int(key[0]), int(key[1]))
            elif len(key) == 3 and key[0] == "w":
                k = ("w", int(key[1]), int(key[2]))
            else:
                continue
            out[k] = float(v)
        except (TypeError, ValueError):
            continue
    return out

