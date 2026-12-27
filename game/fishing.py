"""v0.5.0 balıkçılık: su ortamına, mevsime ve saate bağlı balık türleri; yem; oltaya gelme ve yakalama anı;
boy ve nadirlik; ortak koleksiyona kayıt; bölgesel av baskısı ile hafif popülasyon. (Game'e FishingMixin)

Akış: Olta seçiliyken suya yakın Kullan -> olta atılır (bekleme). Balık vurunca ekranda "Balık vurdu!" yazar ve
1,4 sn içinde Kullan'a dokunulursa yakalama denenir (nadir balık daha zor). Hareket edince balık kaçar.
Yem (Solucan Yemi / Balık Yemi) bekleme süresini kısaltır ve nadir balık olasılığını artırır."""

from .config import TILE
from .biomes import WATER, DEEP, MARSH

# su ortamları
ENV_NAMES = {"fresh": "Tatlı su (göl/dere)", "cold": "Soğuk su", "tropical": "Tropikal su", "swamp": "Bataklık suyu",
             "sea": "Derin su / kıyı", "cave": "Yeraltı suyu"}
# balıklar: ad, ortamlar, nadirlik (0 yaygın .. 3 efsanevi), boy aralığı (cm), mevsimler (None = hepsi), saat, değer
FISH = {
    "carp": {"name": "Sazan", "env": ("fresh", "swamp"), "r": 0, "size": (25, 70), "use": "Yemek, ticaret"},
    "perch": {"name": "Levrek", "env": ("fresh",), "r": 0, "size": (15, 40), "use": "Yemek"},
    "trout": {"name": "Alabalık", "env": ("fresh", "cold"), "r": 1, "size": (20, 55), "seasons": ("spring", "autumn", "summer"),
              "use": "Yemek (lezzetli)"},
    "pike": {"name": "Turna", "env": ("fresh",), "r": 1, "size": (40, 110), "use": "Yemek, ticaret"},
    "catfish": {"name": "Yayın Balığı", "env": ("swamp", "fresh"), "r": 1, "size": (50, 160), "night": True,
                "use": "Bol et"},
    "mudfish": {"name": "Çamur Balığı", "env": ("swamp",), "r": 0, "size": (15, 35), "use": "Yem, yemek"},
    "salmon": {"name": "Somon", "env": ("cold",), "r": 1, "size": (50, 100), "seasons": ("autumn", "summer"),
               "use": "Besleyici yemek"},
    "icefish": {"name": "Buz Balığı", "env": ("cold",), "r": 2, "size": (20, 45), "seasons": ("winter",),
                "use": "Koleksiyon, soğuğa dayanım yemeği"},
    "tilapia": {"name": "Tilapya", "env": ("tropical",), "r": 0, "size": (20, 45), "use": "Yemek"},
    "piranha": {"name": "Pirana", "env": ("tropical",), "r": 1, "size": (15, 35), "use": "Koleksiyon"},
    "sardine": {"name": "Sardalya", "env": ("sea",), "r": 0, "size": (10, 22), "use": "Yemek, yem"},
    "cod": {"name": "Morina", "env": ("sea",), "r": 1, "size": (40, 120), "use": "Yemek"},
    "clownfish": {"name": "Palyaço Balığı", "env": ("sea", "tropical"), "r": 2, "size": (6, 12), "use": "Koleksiyon"},
    "golden_carp": {"name": "Altın Sazan", "env": ("fresh",), "r": 2, "size": (30, 80), "use": "Nadir koleksiyon"},
    "ghost_koi": {"name": "Hayalet Koi", "env": ("fresh", "swamp"), "r": 3, "size": (40, 90), "night": True,
                  "biomes": ("mushroom_forest", "swamp"), "use": "Efsanevi koleksiyon"},
    "crystal_fish": {"name": "Kristal Balık", "env": ("cave",), "r": 2, "size": (15, 40), "use": "Koleksiyon, kristal"},
    "coelacanth": {"name": "Kadim Balık", "env": ("sea",), "r": 3, "size": (100, 190), "use": "Efsanevi koleksiyon"},
}
RARITY_NAMES = ("Yaygın", "Nadir", "Çok nadir", "Efsanevi")
RARITY_W = (1.0, 0.35, 0.09, 0.02)
CATCH_CHANCE = (0.92, 0.8, 0.65, 0.5)
BITE_WINDOW = 1.4


def water_env(game, tx, ty):
    w = game.world
    if getattr(game, "depth", 0) > 0:
        return "cave"
    t = w.tile_at(tx, ty)
    if t == DEEP:
        return "sea"
    if t == MARSH:
        return "swamp"
    b = w.biome_at(tx, ty)
    if b in ("snowy_forest", "snowy_mountains", "tundra"):
        return "cold"
    if b in ("tropical_forest", "coral_shores"):
        return "tropical"
    if b in ("swamp", "mushroom_forest", "deep_mire", "luminous_forest"):
        return "swamp"
    return "fresh"


def fish_table(game, env, biome, bait=False):
    out = []
    night = game.is_night()
    season = game.season
    rare_k = game.event_mult("rare_fish") * (1.6 if bait else 1.0)
    for fid, f in FISH.items():
        if env not in f["env"]:
            continue
        if f.get("seasons") and season not in f["seasons"]:
            continue
        if f.get("biomes") and biome not in f["biomes"]:
            continue
        w = RARITY_W[f["r"]] * (rare_k if f["r"] >= 1 else 1.0)
        if f.get("night") and not night:
            w *= 0.15
        out.append((fid, w))
    return out


class FishingMixin:
    def start_fishing(self):
        p = self.player
        if self.fishing:
            return False
        tile = self._fishing_water()
        if tile is None:
            self.msg("Balık tutmak için suya yaklaş ve suya dön.", 2)
            return False
        if self.frozen_water() and self.world.tile_at(*tile) != DEEP:
            self.msg("Su donmuş; burada balık tutulamaz. Derin suya git ya da baharı bekle.", 3)
            return False
        env = water_env(self, *tile)
        region = ("w",) + self.animals.region_of(p.x, p.y)
        press = self.animals.hunted.get(region, 0.0)
        bait = None
        for b in ("fish_bait", "worm_bait"):
            if self.inventory.count(b):
                bait = b
                break
        wait = self.rng.uniform(3.0, 7.5) * (0.6 if bait else 1.0) * (1.0 + 0.12 * press)
        self.fishing = {"t": wait, "env": env, "tile": tile, "bait": bait, "state": "wait",
                        "biome": self.world.biome_at(*tile)}
        self.msg("Olta atıldı%s... Kıpırdama." % (" (yemli)" if bait else ""), 2)
        self.sound("splash")
        if hasattr(self, "fx"):
            self.fx("splash", (tile[0] + 0.5) * TILE, (tile[1] + 0.3) * TILE, 0.9)
        return True

    def _fishing_water(self):
        p = self.player
        tx, ty = self.front_tile()
        cands = [(tx, ty)] + [(int(p.x // TILE) + dx, int(p.y // TILE) + dy) for dy in (-1, 0, 1)
                              for dx in (-1, 0, 1)]
        for t in cands:
            if self.world.tile_at(*t) in (WATER, DEEP, MARSH):
                return t
        return None

    def _update_fishing(self, dt):
        f = self.fishing
        f["t"] -= dt
        if f["state"] == "wait":
            if f["t"] <= 0:
                f["state"] = "bite"
                f["t"] = BITE_WINDOW
                self.msg("Balık vurdu! Hemen Kullan'a dokun!", BITE_WINDOW)
                self.sound("bite")
            return
        if f["t"] <= 0:
            self.fishing = None
            self.msg("Balık yemi alıp kaçtı. Vurunca hemen Kullan'a dokun.", 2.5)
            if f.get("bait"):
                self.inventory.remove(f["bait"], 1)

    def reel(self):
        """Balık vurduğunda Kullan: yakalamayı dener."""
        f = self.fishing
        if not f:
            return False
        if f["state"] != "bite":
            self.fishing = None
            self.msg("Erken çektin; balık kaçtı.", 1.8)
            return True
        self.fishing = None
        table = fish_table(self, f["env"], f["biome"], bool(f.get("bait")))
        if f.get("bait"):
            self.inventory.remove(f["bait"], 1)
        idx = next((i for i, s in enumerate(self.inventory.slots) if s and s[0] in ("fishing_rod", "fine_rod", "simple_rod")), None)
        rod = self.inventory.slots[idx][0] if idx is not None else "fishing_rod"
        if idx is not None:
            self._wear(idx)
        if not table:
            self.msg("Bu suda bu mevsimde balık yok gibi.", 2)
            return True
        tot = sum(w for _, w in table)
        r = self.rng.uniform(0, tot)
        fid = table[-1][0]
        for k, w in table:
            r -= w
            if r <= 0:
                fid = k
                break
        fd = FISH[fid]
        chance = CATCH_CHANCE[fd["r"]] + (0.1 if rod == "fine_rod" else 0.0)
        if self.rng.random() > chance:
            self.msg("%s oltadan kurtuldu!" % fd["name"], 2.2)
            return True
        lo, hi = fd["size"]
        size = round(lo + (hi - lo) * (self.rng.random() ** 1.6), 1)
        p = self.player
        self.give({"fish_" + fid: 1}, p.x, p.y)
        self.record_fish(fid, size, f["biome"])
        region = ("w",) + self.animals.region_of(p.x, p.y)
        self.animals.hunted[region] = self.animals.hunted.get(region, 0.0) + 0.5
        self.quest_event("fish")
        self.stat_add("fish", 1)
        if fd["r"] >= 1 and self.event_id() == "fish_season":
            self.event_participate("fish")
        self.floater(p.x, p.y + 26, "%s yakaladın! %.1f cm (%s)" % (fd["name"], size, RARITY_NAMES[fd["r"]]))
        self.sound("pickup" if fd["r"] < 2 else "victory")
        return True

    def record_fish(self, fid, size, biome):
        book = self.journal.setdefault("fish", {})
        e = book.get(fid)
        new = e is None
        if new:
            from .biomes import BIOMES
            e = {"day": self.day, "biome": BIOMES.get(biome, {}).get("name", "?"), "n": 0, "max": 0.0}
            book[fid] = e
            self.journal_event("Yeni balık: %s" % FISH[fid]["name"])
            self.msg("Koleksiyona eklendi: %s" % FISH[fid]["name"], 3)
        e["n"] += 1
        if size > e["max"]:
            if not new:
                self.msg("Yeni rekor boy: %.1f cm" % size, 2.5)
            e["max"] = size
