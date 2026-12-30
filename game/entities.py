"""Oyuncu ve canlılar (tavşan, geyik, tilki, kurt) + basit yapay zekâ."""

import math

from . import config as C
from .config import PLAYER_RADIUS, TILE, SIM_RADIUS, DESPAWN_DIST
from .biomes import LAND_WALK, WATER, DEEP, MARSH, MUD, LAVA

SWIM = {WATER, DEEP, MARSH}



# v1.0.0.3.8: sürekli (tik tik) hasar veren etkiler; ekran kızarması ve oyuncu rengi bunlarda hafif kalır
SOFT_FLASH_CAUSES = frozenset(("Kanama", "Yanma", "Zehir Etkisi", "Zehirlenme", "Enerji Emilimi",
                               "Elektrik Çarpması", "Enfeksiyon", "Enfekte Yara", "Üşüme", "Hipotermi",
                               "Açlık", "Susuzluk", "Kırmızı gaz", "Zehirli gaz"))

class Player:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.radius = PLAYER_RADIUS
        self.dir = "down"
        self.facing = (0.0, -1.0)
        self.moving = False
        self.anim = 0.0
        self.max_health = 100.0
        self.health = 100.0
        self.hunger = 100.0
        self.thirst = 100.0
        self.max_mana = C.MANA_BASE         # v1.0.0.3.4 mana: büyülü asa ve parşömenler harcar, kendiliğinden dolar
        self.mana = C.MANA_BASE
        self.action_cd = 0.0
        self.invuln = 0.0
        self.hurt_flash = 0.0
        self.last_damage = ""
        self.damage_log = []      # (miktar, sebep) — oyun döngüsünde işlenir

    def damage(self, amount, cause):
        if self.invuln > 0 or self.health <= 0:
            return False
        mit = getattr(self, "mitigate", None)
        if mit is not None:
            amount = mit(amount, cause)              # zırh, kalkan, kaçınma, dirençler (v0.3.0)
            if amount <= 0.01:
                return False
        self.health = max(0.0, self.health - amount)
        # v1.0.0.3.8 (cihaz notu): kanama, yanma gibi sürekli etkilerde ekran kızarması ve titreme hafif
        soft = cause in SOFT_FLASH_CAUSES
        self.hurt_soft = soft and (self.hurt_flash <= 0 or getattr(self, "hurt_soft", False))
        self.hurt_flash = 0.3
        self.last_damage = cause
        self.damage_log.append((amount, cause))
        return True

    def to_dict(self):
        return {"x": self.x, "y": self.y, "dir": self.dir, "health": self.health,
                "hunger": self.hunger, "thirst": self.thirst}

    def load(self, d):
        self.x = float(d["x"])
        self.y = float(d["y"])
        self.dir = d.get("dir", "down")
        self.facing = {"up": (0, 1), "down": (0, -1), "left": (-1, 0), "right": (1, 0)}.get(self.dir, (0, -1))
        self.health = float(d.get("health", 100))
        self.hunger = float(d.get("hunger", 100))
        self.thirst = float(d.get("thirst", 100))


# ai: prey (kaçar) · hunter (oyuncudan kaçar, küçük avları avlar) · predator (saldırır)
#     defensive (yaklaşılırsa/saldırılırsa saldırır) · ambient (uçuşan zararsız canlılar)
# habitat: land / air · night: gece ağırlık çarpanı · fears: [(tür, menzil)] · prey: av türleri
SPECS = {
    "rabbit": {"name": "Tavşan", "ai": "prey", "hp": 4, "speed": 60, "run": 170, "radius": 7,
               "flee_r": 115, "fears": [("fox", 100), ("wolf", 120)], "drops": {"raw_meat": 1}},
    "deer":   {"name": "Geyik", "ai": "prey", "hp": 12, "speed": 50, "run": 155, "radius": 12,
               "flee_r": 175, "fears": [("wolf", 200)], "drops": {"raw_meat": 3}, "hide": 0.6},
    "fox":    {"name": "Tilki", "ai": "hunter", "hp": 8, "speed": 70, "run": 150, "radius": 9,
               "flee_r": 75, "hunt_r": 190, "prey": ["rabbit", "squirrel"], "drops": {"raw_meat": 1}, "hide": 0.4},
    "wolf":   {"name": "Kurt", "ai": "predator", "hp": 22, "speed": 65, "run": 138, "radius": 11,
               "aggro_r": 165, "night_aggro_r": 290, "damage": 9, "prey": ["deer", "rabbit"], "night": 2.5,
               "attack": "Kurt saldırısı", "drops": {"raw_meat": 2}, "hide": 0.7, "style": "charge"},
    # v0.1.1
    "boar":   {"name": "Yaban Domuzu", "ai": "defensive", "hp": 18, "speed": 45, "run": 150, "radius": 11,
               "guard_r": 70, "damage": 7, "attack": "Yaban domuzu hücumu", "drops": {"raw_meat": 3}, "hide": 0.8, "style": "charge", "armor": 1},
    "squirrel": {"name": "Sincap", "ai": "prey", "hp": 2, "speed": 75, "run": 185, "radius": 6,
                 "flee_r": 100, "fears": [("fox", 110)], "drops": {"raw_meat": 1}, "bonus": {"acorn": 1}},
    "butterfly": {"name": "Kelebek", "ai": "ambient", "habitat": "air", "hp": 1, "speed": 38, "radius": 4,
                  "night": 0.0, "drops": {}},
    "bee":    {"name": "Arı", "ai": "ambient", "habitat": "air", "hp": 1, "speed": 55, "radius": 3,
               "night": 0.0, "drops": {}},
    # v0.1.2
    "desert_fox": {"name": "Çöl Tilkisi", "ai": "hunter", "hp": 7, "speed": 72, "run": 160, "radius": 8,
                   "flee_r": 80, "hunt_r": 180, "prey": ["desert_hare", "lizard"], "drops": {"raw_meat": 1}, "hide": 0.4},
    "snake":  {"name": "Yılan", "ai": "predator", "hp": 6, "speed": 30, "run": 95, "radius": 7,
               "aggro_r": 60, "night_aggro_r": 70, "damage": 5, "venom": 0.45, "night": 0.6,
               "attack": "Yılan ısırığı", "drops": {"raw_meat": 1}},
    "scorpion": {"name": "Akrep", "ai": "predator", "hp": 5, "speed": 28, "run": 80, "radius": 6,
                 "aggro_r": 45, "night_aggro_r": 70, "damage": 4, "venom": 0.55, "night": 1.6,
                 "attack": "Akrep sokması", "drops": {}, "armor": 1},
    "lizard": {"name": "Kertenkele", "ai": "prey", "hp": 2, "speed": 60, "run": 190, "radius": 6,
               "flee_r": 90, "fears": [("desert_fox", 110)], "drops": {"raw_meat": 1}},
    "desert_hare": {"name": "Çöl Tavşanı", "ai": "prey", "hp": 4, "speed": 62, "run": 180, "radius": 7,
                    "flee_r": 125, "fears": [("desert_fox", 110)], "drops": {"raw_meat": 1}},
    "snow_hare": {"name": "Kar Tavşanı", "ai": "prey", "hp": 4, "speed": 60, "run": 175, "radius": 7,
                  "flee_r": 120, "fears": [("arctic_fox", 110), ("wolf", 130)], "drops": {"raw_meat": 1}},
    "arctic_fox": {"name": "Kar Tilkisi", "ai": "hunter", "hp": 8, "speed": 70, "run": 150, "radius": 9,
                   "flee_r": 75, "hunt_r": 190, "prey": ["snow_hare"], "drops": {"raw_meat": 1}, "hide": 0.5},
    "mountain_goat": {"name": "Dağ Keçisi", "ai": "prey", "hp": 14, "speed": 55, "run": 165, "radius": 11,
                      "flee_r": 150, "fears": [("wolf", 200), ("bear", 160)], "drops": {"raw_meat": 3}, "hide": 0.7},
    "eagle":  {"name": "Kartal", "ai": "ambient", "habitat": "air", "hp": 1, "speed": 95, "radius": 7,
               "night": 0.0, "drops": {}},
    "bear":   {"name": "Ayı", "ai": "defensive", "hp": 40, "speed": 42, "run": 140, "radius": 15,
               "guard_r": 95, "damage": 14, "attack": "Ayı saldırısı", "drops": {"raw_meat": 5}, "hide": 1.0, "style": "heavy", "armor": 2, "weak": {"pierce": 1.2}},
    # v0.1.3
    "frog":   {"name": "Kurbağa", "ai": "prey", "hp": 2, "speed": 40, "run": 120, "radius": 6, "habitat": "waterside",
               "flee_r": 70, "drops": {"raw_meat": 1}},
    "crocodile": {"name": "Timsah", "ai": "predator", "hp": 34, "speed": 28, "run": 120, "radius": 14,
                  "habitat": "waterside", "aggro_r": 95, "night_aggro_r": 130, "damage": 16, "night": 1.3,
                  "attack": "Timsah saldırısı", "drops": {"raw_meat": 4}, "hide": 0.9, "style": "heavy", "armor": 3, "weak": {"pierce": 1.3}},
    "mosquito": {"name": "Sivrisinek", "ai": "ambient", "habitat": "air", "hp": 1, "speed": 60, "radius": 2,
                 "bite": 3.0, "night": 2.0, "drops": {}},
    "heron":  {"name": "Balıkçıl", "ai": "ambient", "habitat": "air", "hp": 1, "speed": 50, "radius": 7,
               "night": 0.2, "drops": {}},
    "swamp_fish": {"name": "Bataklık Balığı", "ai": "ambient", "habitat": "water", "hp": 1, "speed": 30,
                   "radius": 5, "drops": {}},
    "monkey": {"name": "Maymun", "ai": "prey", "hp": 8, "speed": 65, "run": 175, "radius": 9,
               "flee_r": 110, "fears": [("jaguar", 220)], "drops": {"raw_meat": 2}},
    "parrot": {"name": "Papağan", "ai": "ambient", "habitat": "air", "hp": 1, "speed": 70, "radius": 5,
               "night": 0.1, "drops": {}},
    "toucan": {"name": "Tukan", "ai": "ambient", "habitat": "air", "hp": 1, "speed": 65, "radius": 5,
               "night": 0.1, "drops": {}},
    "jaguar": {"name": "Jaguar", "ai": "predator", "hp": 28, "speed": 60, "run": 165, "radius": 12,
               "aggro_r": 140, "night_aggro_r": 240, "damage": 12, "prey": ["monkey", "frog"], "night": 2.0,
               "attack": "Jaguar saldırısı", "drops": {"raw_meat": 3}, "hide": 0.8, "style": "charge"},
    # v0.1.4
    "ember_lizard": {"name": "Kor Kertenkelesi", "ai": "defensive", "hp": 10, "speed": 40, "run": 130, "radius": 8,
                     "guard_r": 55, "damage": 5, "attack": "Kor kertenkelesi ısırığı", "drops": {"raw_meat": 1}, "armor": 2, "weak": {"blunt": 1.2}},
    "glow_bug": {"name": "Işıl Böcek", "ai": "ambient", "habitat": "air", "hp": 1, "speed": 30, "radius": 3,
                 "night": 3.0, "day": 0.4, "glow": True, "drops": {}},
    # v0.2.0 yeraltı (pasif / nötr / agresif)
    "bat":    {"name": "Mağara Yarasası", "ai": "ambient", "habitat": "air", "hp": 1, "speed": 85, "radius": 5,
               "drops": {}},
    "cave_beetle": {"name": "Mağara Böceği", "ai": "prey", "hp": 3, "speed": 35, "run": 90, "radius": 6,
                    "flee_r": 60, "drops": {"raw_meat": 1}},
    "cave_rat": {"name": "Mağara Faresi", "ai": "prey", "hp": 3, "speed": 60, "run": 170, "radius": 6,
                 "flee_r": 100, "fears": [("cave_spider", 90)], "drops": {"raw_meat": 1}},
    "blind_salamander": {"name": "Kör Semender", "ai": "prey", "hp": 4, "speed": 30, "run": 80, "radius": 7,
                         "habitat": "waterside", "flee_r": 30, "drops": {"raw_meat": 1}},
    "cave_spider": {"name": "Mağara Örümceği", "ai": "predator", "hp": 12, "speed": 45, "run": 125, "radius": 9,
                    "aggro_r": 110, "night_aggro_r": 110, "damage": 6, "venom": 0.35, "prey": ["cave_rat", "cave_beetle"],
                    "attack": "Örümcek ısırığı", "drops": {"fiber": 2}, "style": "ranged"},
    "cave_lurker": {"name": "Derinlik Gezgini", "ai": "predator", "hp": 48, "speed": 40, "run": 135, "radius": 14,
                    "aggro_r": 150, "night_aggro_r": 150, "damage": 15, "attack": "Derinlik gezgini saldırısı",
                    "drops": {"raw_meat": 3}, "bonus": {"amethyst": 1}, "style": "heavy", "armor": 3, "weak": {"pierce": 1.3, "blunt": 0.9}},
    "crystal_crawler": {"name": "Kristal Sürüngen", "ai": "defensive", "hp": 18, "speed": 35, "run": 120, "radius": 10,
                        "guard_r": 60, "damage": 7, "attack": "Kristal sürüngen ısırığı", "drops": {"crystal_shard": 1}, "style": "area", "armor": 4, "weak": {"blunt": 1.5, "slash": 0.7}},
    "ice_beetle": {"name": "Buz Böceği", "ai": "defensive", "hp": 14, "speed": 32, "run": 110, "radius": 9,
                   "guard_r": 55, "damage": 6, "attack": "Buz böceği ısırığı", "drops": {"raw_meat": 1}, "armor": 3, "weak": {"blunt": 1.4}},
    "owl":    {"name": "Baykuş", "ai": "ambient", "habitat": "air", "hp": 1, "speed": 70, "radius": 6,
               "night": 3.0, "day": 0.25, "drops": {}},
}
HOSTILE_AI = ("predator", "defensive")

# v0.4.0: yeni türler, biyom dağılımları ve merkezî ekosistem verisi (game/ecosystem.py)
from .ecosystem import NEW_SPECS, NEW_FAUNA, EcoMixin, eco, LOD_DIST  # noqa: E402
SPECS.update(NEW_SPECS)


def _merge_fauna():
    from .biomes import BIOMES
    for bid, lst in NEW_FAUNA.items():
        fa = BIOMES[bid].setdefault("fauna", [])
        have = {k for k, _ in fa}
        fa.extend((k, w) for k, w in lst if k not in have)


_merge_fauna()


_UID = [0]


class Animal:
    def __init__(self, kind, x, y, rng):
        _UID[0] += 1
        self.uid = _UID[0]                 # çok oyunculu eşleme kimliği
        self.kind = kind
        self.spec = SPECS[kind]
        self.x = x
        self.y = y
        self.hp = float(self.spec["hp"])
        self.radius = self.spec["radius"]
        self.vx = 0.0
        self.vy = 0.0
        self.state = "idle"
        self.timer = rng.uniform(0.5, 3.0)
        self.attack_cd = 0.0
        self.hurt = 0.0
        self.angry = 0.0       # oyuncu saldırdığında artar
        self.flee_timer = 0.0
        # v0.3.2: bireysel mizaç — her hayvan aynı mesafede kaçmaz (bazıları sakin, bazıları ürkek)
        self.temper = 0.35 + 0.8 * (((self.uid * 2654435761) & 0xFFFF) / 65535.0)
        self.anim = rng.random()
        self.face_left = False
        self.alive = True
        self.ax, self.ay = x, y          # uçuşan canlıların dolaştığı merkez
        self.bob = rng.random() * 6.28
        self.windup = 0.0                # v0.3.0: ağır/alan saldırısı hazırlığı (uyarı)
        self.charge = 0.0
        self.charge_cd = 0.0
        self.recover = 0.0
        self.poison = 0.0
        # v0.4.0 ekosistem / evcilleştirme durumu
        self.hunger = self.thirst = self.energy = 100.0
        self.age = "adult"
        self.grow = 0.0
        self.variant = None
        self.genes = None             # v1.0.0 kalıtsal özellikler (game/genetics.py)
        self.size_k = SPECS[kind].get("mod_size", 1.0)     # 1.0.0.4.3: mod canlısının boyu
        self.speed_k = 1.0
        self.glow = False
        self.mother = None
        self.goal = None
        self.goal_t = 0.0
        self.sleep = False
        self.hidden = 0.0
        self.home = (x, y)
        self.no_food = 0
        self.mig = None
        self.love = 0.0
        self.breed_cd = 120.0
        self.tame = 0.0               # evcilleştirme/güven ilerlemesi
        self.trust = False            # güven kazanıldı (evcil değil)
        self.pet = None               # evcil hayvan verisi (game/pets.py)
        self.foe = None               # saldırdığı/saldıran evcil hayvan ya da NPC uid
        self.keep = False             # oyuncuyla bağı olan yabani canlı: uzaklaşınca silinmez
        self.layer = 0
        self._eco_t = rng.random() * 0.5
        self._think = rng.uniform(0.5, 2.0)
        self._herd_t = 0.0
        self._herd = None
        self._lod = 0.0

    @property
    def ambient(self):
        return self.spec["ai"] == "ambient"

    def to_dict(self):
        d = {"kind": self.kind, "x": round(self.x, 1), "y": round(self.y, 1), "hp": round(self.hp, 1)}
        if self.variant:
            d["v"] = self.variant
        if self.genes:
            d["gn"] = self.genes
        if self.age != "adult":
            d["age"] = self.age
            d["grow"] = round(self.grow, 1)
        if self.tame:
            d["tame"] = round(self.tame, 2)
        if self.trust:
            d["trust"] = True
        if self.keep:
            d["keep"] = True
        if self.pet:
            d["pet"] = self.pet_dump()
            d["layer"] = self.layer
        d["n"] = [round(self.hunger), round(self.thirst), round(self.energy)]
        return d

    def pet_dump(self):
        p = dict(self.pet)
        p["pack"] = [list(s) if s else None for s in p.get("pack", [])]
        return p


def _dist2(ax, ay, bx, by):
    return (ax - bx) ** 2 + (ay - by) ** 2


class AnimalManager(EcoMixin):
    def __init__(self, game):
        self.game = game
        self.animals = []
        self.respawn_timer = 10.0
        self.eco_setup()

    # ----------------------------------------------------------- doğurma
    LAND_TARGET = 30
    AIR_TARGET = 8

    def populate(self):
        for _ in range(80):
            if self.count_group(False) >= self.LAND_TARGET:
                break
            self.spawn_random(False, min_dist=380)
        for _ in range(30):
            if self.count_group(True) >= self.AIR_TARGET:
                break
            self.spawn_random(True, min_dist=150)

    def count_group(self, air):
        return sum(1 for a in self.animals if a.alive and a.ambient == air and not a.pet and not a.keep)

    def _weights(self, biome, air):
        g = self.game
        night = g.is_night()
        out = []
        from .biomes import BIOMES
        beh = getattr(g, "mod_behavior", {})
        from .seasons import climate_of
        from .seasonal_life import spawn_factor          # v0.5.0 PDF: mevsim, kış uykusu, göç dönemi
        clim = climate_of(biome)
        for kind, wgt in list(BIOMES[biome]["fauna"]) + list(getattr(g, "mod_fauna", {}).get(biome, ())):
            wgt *= spawn_factor(g, kind, clim)
            spec = SPECS.get(kind)
            if spec is None or (spec["ai"] == "ambient") != air:
                continue
            if spec["ai"] == "predator" and (not g.rules["hostile"] or beh.get("passive")):
                continue
            wgt *= beh.get("spawn", 1.0)
            if night:
                wgt *= spec.get("night", 1.0)
            else:
                wgt *= spec.get("day", 1.0)
            if spec["ai"] == "predator":
                wgt *= 1.0 + g.rules["extra_wolves"] / 4.0
                wgt *= (1.0, 2.2, 4.0)[getattr(self, "_zone", 0)]       # v0.6.0 Kıyamet tehlike bölgesi
            if wgt > 0:
                out.append((kind, wgt))
        return out

    def spawn_random(self, air=False, min_dist=500):
        """Oyuncunun çevresinde, o noktanın biyomuna uygun bir canlı doğurur."""
        g = self.game
        w = g.world
        rng = g.rng
        px, py = g.player.x, g.player.y
        ptx, pty = int(px // TILE), int(py // TILE)
        for _ in range(12):
            ang = rng.uniform(0, 6.2832)
            dist = rng.uniform(max(min_dist / TILE, 6 if air else 12), 30)
            tx = ptx + int(math.cos(ang) * dist)
            ty = pty + int(math.sin(ang) * dist)
            if (tx >> 4, ty >> 4) not in w.chunks:
                continue
            tile = w.tile_at(tx, ty)
            wet = tile in SWIM
            if (not wet and tile not in LAND_WALK) or w.tile_blocked(tx, ty) and not wet:
                continue
            pf = 1.0 if air else self.pop_factor((tx + 0.5) * TILE, (ty + 0.5) * TILE)
            self._zone = w.zone_at(tx, ty) if hasattr(w, "zone_at") else 0
            wts = self._weights(w.biome_at(tx, ty), air)
            if getattr(g, "depth", 0) > 0 and hasattr(w, "cave_type"):     # v1.0.0.3.5 özel mağara canlıları
                wts = wts + self._cave_weights(w, tx, ty, tile, air)
            opts = [(o[0], o[1] * (pf if SPECS[o[0]]["ai"] in ("prey", "hunter", "scavenger") else 1.0))
                    for o in wts if self._habitat_ok(o[0], tile, w, tx, ty)]
            if not opts:
                continue
            total = sum(x[1] for x in opts)
            if air and rng.random() > total / 3.0:
                return None                 # az uçan canlısı olan yerde (ör. gündüz baykuş) daha seyrek
            r = rng.uniform(0, total)
            for kind, wgt in opts:
                r -= wgt
                if r <= 0:
                    break
            return self.spawn_at(kind, tx, ty, min_dist)
        return None

    def _cave_weights(self, w, tx, ty, tile, air):
        from .cave_fauna import spawn_table, habitat_ok
        g = self.game
        try:
            ctype = w.cave_type(tx, ty)
        except Exception:
            return []
        near = [w.tile_at(tx + dx, ty + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy]
        out = []
        for kind, wgt in spawn_table(ctype, g.depth):
            spec = SPECS.get(kind)
            if spec is None or (spec["ai"] == "ambient") != air or not habitat_ok(kind, tile, near):
                continue
            if spec["ai"] == "predator" and not g.rules["hostile"]:
                continue
            out.append((kind, wgt * 0.6))
        return out

    @staticmethod
    def _habitat_ok(kind, tile, w, tx, ty):
        hab = SPECS[kind].get("habitat", "land")
        if hab == "water":
            return tile in SWIM
        if tile in SWIM and tile != MARSH:
            return False                     # açık suda yalnızca balıklar
        if hab == "waterside":
            return tile in (MARSH, MUD) or any(w.tile_at(tx + dx, ty + dy) in SWIM
                                               for dx, dy in ((2, 0), (-2, 0), (0, 2), (0, -2)))
        return True

    def spawn(self, kind, min_dist=500):
        """Belirli bir türü yakında uygun bir kara karosuna doğurur."""
        g = self.game
        w = g.world
        rng = g.rng
        ptx, pty = int(g.player.x // TILE), int(g.player.y // TILE)
        for _ in range(60):
            ang = rng.uniform(0, 6.2832)
            dist = rng.uniform(max(min_dist / TILE, 12), 32)
            tx = ptx + int(math.cos(ang) * dist)
            ty = pty + int(math.sin(ang) * dist)
            if (tx >> 4, ty >> 4) not in w.chunks or w.tile_at(tx, ty) not in LAND_WALK or w.tile_blocked(tx, ty):
                continue
            a = self.spawn_at(kind, tx, ty, min_dist)
            if a:
                return a
        return None

    def spawn_at(self, kind, tx, ty, min_dist):
        g = self.game
        spec = SPECS[kind]
        x, y = (tx + 0.5) * TILE, (ty + 0.5) * TILE
        px, py = g.player.x, g.player.y
        if spec["ai"] == "predator":
            min_dist = max(min_dist, 750)
            sx, sy = g.world.spawn_px
            if _dist2(x, y, sx, sy) < 650 ** 2:
                return None                 # güvenli başlangıç alanı
        if _dist2(x, y, px, py) < min_dist ** 2:
            return None
        a = Animal(kind, x, y, g.rng)
        if spec["ai"] in HOSTILE_AI:
            a.hp *= g.rules["enemy_hp"] * self.power()
        self.eco_new(a, baby=bool(eco(kind)["breed"]) and g.rng.random() < 0.08)
        if kind == "clockwork_beetle":
            a.state = "broken"            # onarılmayı bekleyen mekanik canlı
        a.layer = getattr(g, "depth", 0)
        self.animals.append(a)
        if a.age == "baby":               # yavru yalnız doğmaz: yanında bir yetişkin olur
            m = Animal(kind, x + 20, y, g.rng)
            if spec["ai"] in HOSTILE_AI:
                m.hp *= g.rules["enemy_hp"] * self.power()
            self.eco_new(m)
            m.layer = a.layer
            m.home = a.home
            a.mother = m.uid
            self.animals.append(m)
        return a

    def power(self):
        """Kıyamet: düşmanlar her gün biraz güçlenir (en fazla 2 kat)."""
        g = self.game
        return min(2.0, 1.0 + g.rules["escalation"] * max(0, g.day - 1))

    def count(self, kind):
        return sum(1 for a in self.animals if a.kind == kind and a.alive)

    # ----------------------------------------------------------- güncelleme
    def update(self, dt):
        g = self.game
        sim2 = SIM_RADIUS ** 2
        lod2 = LOD_DIST ** 2
        multi = bool(getattr(g, "guests", None))
        actors = g.actors_here() if multi else None
        self.eco_manager_tick(dt)
        for a in self.animals:
            if not a.alive:
                continue
            if a.pet:
                g.pet_step(a, dt)
                continue
            if not multi and _dist2(a.x, a.y, g.player.x, g.player.y) > lod2:
                a._lod += dt                  # uzak ve görünmeyen canlı: 4 karede bir, birikmiş sürelerle
                if a._lod < 0.12:
                    continue
                dt_a, a._lod = a._lod, 0.0
                if _dist2(a.x, a.y, g.player.x, g.player.y) > sim2:
                    continue
                self._step(a, dt_a)
                continue
            if multi:                      # çok oyunculu: en yakın oyuncuya göre davran
                act = g.nearest_actor(a.x, a.y)
                q = g.actor_player(act)
                if _dist2(a.x, a.y, q.x, q.y) > sim2:
                    continue
                if act is not g._cur_actor:
                    with g.acting(act):
                        self._step(a, dt)
                    continue
            elif _dist2(a.x, a.y, g.player.x, g.player.y) > sim2:
                continue
            self._step(a, dt)
        far2 = DESPAWN_DIST ** 2
        pts = [g.actor_player(x) for x in actors] if multi else [g.player]
        self.animals = [a for a in self.animals if a.pet or (a.alive and (
                        a.keep or any(_dist2(a.x, a.y, q.x, q.y) < far2 for q in pts)))]
        self.respawn_timer -= dt
        if self.respawn_timer <= 0:
            self.respawn_timer = 4.0
            if self.count_group(False) < int(self.LAND_TARGET * self.game.rules.get("creature_mult", 1.0)):
                self.spawn_random(False)
            if self.count_group(True) < int(self.AIR_TARGET * self.game.rules.get("creature_mult", 1.0)):
                self.spawn_random(True, min_dist=300)

    def _step(self, a, dt):
            g = self.game
            p = g.player
            a.attack_cd = max(0.0, a.attack_cd - dt)
            a.hurt = max(0.0, a.hurt - dt)
            a.angry = max(0.0, a.angry - dt)
            a.flee_timer = max(0.0, a.flee_timer - dt)
            a.recover = max(0.0, a.recover - dt)
            a.charge = max(0.0, a.charge - dt)
            a.charge_cd = max(0.0, a.charge_cd - dt)
            if a.windup > 0:
                self._resolve_windup(a, dt)
            a.hurt = max(0.0, a.hurt)
            if not a.ambient:
                self.eco_needs(a, dt)
            if a.state == "broken":           # onarılmamış kurmalı böcek: hareketsiz
                a.vx = a.vy = 0.0
                return
            getattr(self, "_ai_" + a.spec["ai"])(a, dt)
            if getattr(g, "depth", 0) > 0 and a.kind in _LIGHT_KINDS:
                self._light_react(a, dt)          # v1.0.0.3.5: yeraltı canlılarının ışığa tepkisi
            if a.ambient:
                nx, ny = a.x + a.vx * dt, a.y + a.vy * dt
                if a.spec.get("habitat") == "water" and g.world.tile_at(int(nx // TILE), int(ny // TILE)) not in SWIM:
                    a.vx, a.vy = -a.vx, -a.vy        # balık sudan çıkmaz
                    a.timer = 0.3
                    nx, ny = a.x, a.y
                a.x, a.y = nx, ny
                if a.spec.get("bite") and g.rules["needs"] and _dist2(a.x, a.y, p.x, p.y) < 30 * 30 \
                        and g.rng.random() < dt * 0.4:
                    g.health.add_contamination(a.spec["bite"])     # sivrisinek: hastalık riski
                    g.floater(p.x, p.y + 30, "Sivrisinek ısırdı")
                a.bob += dt * 6
                if abs(a.vx) > 1:
                    a.face_left = a.vx < 0
                a.anim += dt * 8
            else:
                self._move(a, dt)

    def _move(self, a, dt):
        w = self.game.world
        if a.vx or a.vy:                  # çevresel tehlikeden uzak dur: lava ve yanan kamp ateşi
            ft = w.tile_at(int((a.x + a.vx * 0.4) // TILE), int((a.y + a.vy * 0.4) // TILE))
            if ft == LAVA and a.kind not in ("ember_lizard", "lava_crab"):
                a.vx, a.vy = -a.vx, -a.vy
                a.timer = min(a.timer, 0.3)
        nx = a.x + a.vx * dt
        if not w.collides(nx, a.y, a.radius):
            a.x = nx
        else:
            a.vx = -a.vx
            a.timer = min(a.timer, 0.3)
        ny = a.y + a.vy * dt
        if not w.collides(a.x, ny, a.radius):
            a.y = ny
        else:
            a.vy = -a.vy
            a.timer = min(a.timer, 0.3)
        if abs(a.vx) > 1:
            a.face_left = a.vx < 0
        if abs(a.vx) + abs(a.vy) > 1:
            a.anim += dt * (4 + math.hypot(a.vx, a.vy) / 30)

    def _set_vel(self, a, dx, dy, speed):
        d = math.hypot(dx, dy)
        if d < 0.001:
            a.vx = a.vy = 0.0
        else:
            a.vx = dx / d * speed
            a.vy = dy / d * speed

    def _wander(self, a, dt):
        a.timer -= dt
        if a.timer <= 0:
            rng = self.game.rng
            if a.state == "walk" or rng.random() < 0.4:
                a.state = "idle"
                a.vx = a.vy = 0.0
                a.timer = rng.uniform(1.0, 3.5)
            else:
                a.state = "walk"
                ang = rng.uniform(0, math.tau)
                a.vx = math.cos(ang) * a.spec["speed"]
                a.vy = math.sin(ang) * a.spec["speed"]
                a.timer = rng.uniform(1.5, 4.0)

    def _light_react(self, a, dt):
        """v1.0.0.3.5 (v1.0.0 Final §3.4): ışıktan kaçma, kamaşma, ışığa çekilme ve ışığa yönelme."""
        from .cave_fauna import decide, light_level
        g = self.game
        p = g.player
        mem = a.__dict__.setdefault("_lm", {})
        now = g.play_time
        if now < mem.get("stun_until", -1e9):
            a.vx = a.vy = 0.0
            return
        mem["t"] = mem.get("t", 0.0) - dt
        if mem["t"] > 0:
            if mem.get("act") in ("approach_light", "circle", "flee_light"):
                return
            k = mem.get("speed", 1.0)
            if k != 1.0:
                a.vx *= k
                a.vy *= k
            return
        mem["t"] = 0.25
        dist = math.hypot(a.x - p.x, a.y - p.y)
        pl = float(g.player_light()) if hasattr(g, "player_light") else 0.0
        light = light_level(dist, pl * 1.4)
        d = decide(a.kind, light, dist, pl, provoked=a.angry > 0, hp_frac=a.hp / max(1.0, float(a.spec["hp"])),
                   mem=mem, now=now, bold=getattr(g, "cave_fx", {}).get("creature_bold", 1.0))
        act = d["action"]
        mem["act"], mem["speed"] = act, d["speed"]
        if act == "stunned":
            a.vx = a.vy = 0.0
            a.attack_cd = max(a.attack_cd, d["stun"])
        elif act == "flee_light":
            self._flee_from(a, p.x, p.y)
            a.attack_cd = max(a.attack_cd, 0.5)
        elif act == "approach_light":
            self._set_vel(a, p.x - a.x, p.y - a.y, a.spec["speed"] * d["speed"])
        elif act == "circle":
            self._set_vel(a, -(p.y - a.y), p.x - a.x, a.spec["speed"] * d["speed"])
        if d.get("msg") and dist < 260:
            seen = g.__dict__.setdefault("_fauna_msg", {})
            if now - seen.get(a.kind, -1e9) > 25.0:
                seen[a.kind] = now
                g.msg(d["msg"], 2.2)
        if dist < 220 and hasattr(g, "fauna_seen"):
            g.fauna_seen(a.kind)

    def _flee_from(self, a, x, y):
        if a.state != "flee":
            self.alarm_herd(a, x, y)          # sürü birlikte kaçar
        a.state = "flee"
        a.sleep = False
        a.goal = None
        a.hidden = 0.0
        self._set_vel(a, a.x - x, a.y - y, a.spec.get("run", a.spec.get("speed", 50) * 1.8) * a.speed_k)
        a.timer = 0.6

    def _nearest(self, a, kind, r):
        best, bd = None, r * r
        for o in self.animals:
            if o is a or o.kind != kind or not o.alive or o.hidden > 0 or o.pet:
                continue
            d = _dist2(a.x, a.y, o.x, o.y)
            if d < bd:
                best, bd = o, d
        return best

    CALM = {"deer": 0.75, "mountain_goat": 0.8, "frog": 0.6, "monkey": 0.7, "cave_beetle": 0.5,
            "blind_salamander": 0.55, "squirrel": 0.85}

    def _player_threat(self, a, r):
        """Oyuncu ne kadar yakında ürkütür: hayvanın mizacına ve oyuncunun hızına bağlı."""
        g = self.game
        p = g.player
        if p.health <= 0 or a.trust:
            return False                   # güven kazanılmış canlı oyuncudan kaçmaz
        k = getattr(a, "temper", 1.0) * self.CALM.get(a.kind, 1.0)
        from .genetics import behavior as _bh
        r = r * (2.0 - _bh(a, "calm"))      # v1.0.0.3.8: sakin genli canlı daha yakında ürker, ürkek olan uzakta
        if a.tame > 0:
            k *= max(0.3, 1.0 - 0.22 * a.tame)     # beslendikçe sakinleşir
        if a.sleep or a.hidden > 0:
            k *= 0.5
        if getattr(g, "running", False):
            k *= 1.6                   # koşarak gelen oyuncu daha uzaktan ürkütür
        elif not p.moving:
            k *= 0.45                  # duran oyuncu: hayvan yaklaşabilir
        if getattr(a, "angry", 0) > 0:
            k = max(k, 1.4)            # saldırıya uğramış hayvan
        d2 = _dist2(a.x, a.y, p.x, p.y)
        rr = r * k
        if d2 < rr * rr:
            return True
        if d2 < (rr * 1.7) ** 2 and a.state != "flee":
            a.state = "alert"          # fark etti: durup bakar, henüz kaçmaz
            a.vx = a.vy = 0.0
            a.face_left = p.x < a.x
            a.alert_t = 0.6
        return False

    # --- davranış türleri (SPECS["ai"])
    def _ai_prey(self, a, dt):
        p = self.game.player
        if a.hidden > 0 and a.flee_timer <= 0 and not self._player_threat(a, a.spec["flee_r"] * 0.5):
            self._calm(a, dt)
            return
        if self.protect_young(a):
            return
        if self._player_threat(a, a.spec["flee_r"] * getattr(self.game, "mod_behavior", {}).get("flee", 1.0)) \
                or a.flee_timer > 0:
            self._flee_from(a, p.x, p.y)
            if _dist2(a.x, a.y, p.x, p.y) > 70 * 70 and self.try_hide(a):
                return
            return
        if getattr(a, "alert_t", 0) > 0:
            a.alert_t -= dt
            return
        for kind, r in a.spec.get("fears", ()):
            o = self._nearest(a, kind, r)
            if o:
                self._flee_from(a, o.x, o.y)
                self.try_hide(a)
                return
        self._calm(a, dt)

    def _ai_scavenger(self, a, dt):
        """Leşçil (karga, akbaba): oyuncudan kaçar, leş bulursa beslenir."""
        p = self.game.player
        if self._player_threat(a, a.spec["flee_r"] * getattr(self.game, "mod_behavior", {}).get("flee", 1.0)) \
                or a.flee_timer > 0:
            self._flee_from(a, p.x, p.y)
            return
        if a.hunger < 80 and a.goal is None:
            c = self.carcass_near(a.x, a.y, 500)
            if c is not None:
                a.goal = ("carcass", c)
        self._calm(a, dt)

    def _kill_prey(self, a, prey):
        prey.alive = False
        self.leave_carcass(prey)
        self.note_kill(prey, by_player=False)
        a.hunger = min(100.0, a.hunger + 60)
        a.state = "eat"
        a.vx = a.vy = 0
        a.timer = 4.0

    def _ai_hunter(self, a, dt):
        p = self.game.player
        if self._player_threat(a, a.spec["flee_r"] * getattr(self.game, "mod_behavior", {}).get("flee", 1.0)) \
                or a.flee_timer > 0:
            self._flee_from(a, p.x, p.y)
            return
        if a.hunger < 70 and not a.sleep:              # tok avcı avlanmaz (besin zinciri dengesi)
            for kind in a.spec.get("prey", ()):
                prey = self._nearest(a, kind, a.spec["hunt_r"])
                if prey:
                    a.state = "hunt"
                    self._set_vel(a, prey.x - a.x, prey.y - a.y, a.spec["run"])
                    if _dist2(a.x, a.y, prey.x, prey.y) < (a.radius + prey.radius + 3) ** 2:
                        self._kill_prey(a, prey)        # av yakalandı; geride leş kalır
                    return
        self._calm(a, dt)

    def _bite(self, a):
        g = self.game
        p = g.player
        a.state = "chase"
        if self._styled(a, p):
            return
        self._set_vel(a, p.x - a.x, p.y - a.y, a.spec["run"])
        reach = a.radius + p.radius + 6
        if _dist2(a.x, a.y, p.x, p.y) < reach * reach:
            a.vx *= 0.2
            a.vy *= 0.2
            if a.attack_cd <= 0:
                hit = p.damage(a.spec["damage"] * g.rules["enemy_dmg"] * self.power(), a.spec.get("attack", "Hayvan saldırısı"))
                if hit:
                    g.last_attacker = a.uid       # "Savun" komutundaki evcil hayvanlar için
                a.attack_cd = 1.3
                a.recover = 0.35                    # vuruştan sonra kısa toparlanma (geri çekilir)
                if hit and a.spec.get("venom") and g.rules["needs"] and g.rng.random() < a.spec["venom"]:
                    g.health.add("poison")          # zehirli ısırık / sokma
                    g.msg("Zehirlendin! Panzehir gerekli.", 3)

    def _styled(self, a, p):
        """v0.3.0 savaş davranışları: heavy (uyarılı ağır darbe), charge (hücum), ranged (uzaktan ağ),
        area (alan saldırısı). True dönerse hareket/saldırı bu kare burada çözüldü."""
        g = self.game
        style = a.spec.get("style")
        dist = math.sqrt(_dist2(a.x, a.y, p.x, p.y))
        dmg = a.spec["damage"] * g.rules["enemy_dmg"] * self.power()
        cause = a.spec.get("attack", "Hayvan saldırısı")
        if a.recover > 0:
            self._set_vel(a, a.x - p.x, a.y - p.y, a.spec["speed"])
            return True
        if style in ("heavy", "area"):
            reach = (a.radius + p.radius + 10) if style == "heavy" else 70
            if a.windup > 0:
                a.vx = a.vy = 0.0
                return True
            if a.attack_cd <= 0 and dist < reach + (6 if style == "heavy" else 0):
                a.windup = 0.65                     # uyarı: kırmızı halka; oyuncu kaçabilir
                a.attack_cd = 2.2
                a.vx = a.vy = 0.0
                g.sound("warn")
                return True
            return False
        if style == "charge":
            if a.charge > 0:
                return True
            if a.charge_cd <= 0 and 60 < dist < 160:
                a.charge = 0.45
                a.charge_cd = 3.0
                self._set_vel(a, p.x - a.x, p.y - a.y, a.spec["run"] * 1.9)
                return True
            return False
        if style == "ranged":
            if dist < 130:
                self._set_vel(a, a.x - p.x, a.y - p.y, a.spec["run"] * 0.8)
            elif dist > 240:
                self._set_vel(a, p.x - a.x, p.y - a.y, a.spec["run"])
            else:
                a.vx = a.vy = 0.0
            if a.attack_cd <= 0 and dist < 280:
                g.enemy_projectile(a.x, a.y, p.x, p.y, dmg * 0.6, "web", cause, speed=240, effect="slow")
                a.attack_cd = 2.2
            return True
        return False

    def _resolve_windup(self, a, dt):
        a.windup -= dt
        if a.windup > 0:
            return
        g = self.game
        p = g.player
        style = a.spec.get("style")
        reach = (a.radius + p.radius + 12) if style == "heavy" else 72
        if _dist2(a.x, a.y, p.x, p.y) < reach * reach and p.health > 0:
            mult = 1.6 if style == "heavy" else 1.0
            if p.damage(a.spec["damage"] * mult * g.rules["enemy_dmg"] * self.power(), a.spec.get("attack", "Saldırı")):
                if style == "heavy":
                    g.health.add("bruise")
        g.burst(a.x, a.y, (0.9, 0.6, 0.3), 6)
        a.recover = 0.5

    def _ai_predator(self, a, dt):
        g = self.game
        p = g.player
        if a.flee_timer > 0:
            self._flee_from(a, p.x, p.y)
            return
        if self._fight_foe(a, dt):
            return
        r = (a.spec["night_aggro_r"] if g.is_night() else a.spec["aggro_r"]) * g.rules["detect"] * \
            getattr(g, "mod_behavior", {}).get("aggro", 1.0)
        if getattr(g, "hidden_t", 0.0) > 0:
            r = 0                         # v1.0.0.3.6 siyah sıvı: canlılar oyuncuyu görmez
        if a.sleep:
            r *= 0.35                     # uyuyan yırtıcı ancak çok yaklaşınca uyanır
        elif a.hunger < 30:
            r *= 1.25                     # aç yırtıcı daha uzaktan saldırır
        elif a.hunger > 85:
            r *= 0.8
        if a.age == "baby":
            r = 0                         # yavrular saldırmaz
        if a.angry > 0:
            r = max(r, 420)
        if getattr(g, "hidden_t", 0.0) > 0:
            r = 0                         # siyah sıvının içindeyken kızgın canlı da seni göremez
        if not g.rules["hostile"] or a.trust:
            r = 0                         # Barışçıl / Yaratıcı ya da güven kazanılmış canlı
        if p.health > 0 and p.invuln <= 0 and _dist2(a.x, a.y, p.x, p.y) < r * r:
            a.sleep = False
            self._bite(a)
            return
        if self.protect_young(a):
            return
        if a.hunger < 70 and not a.sleep:
            for kind, rr in zip(a.spec.get("prey", ()), (160, 120, 120)):
                prey = self._nearest(a, kind, rr)
                if prey:
                    a.state = "hunt"
                    self._set_vel(a, prey.x - a.x, prey.y - a.y, a.spec["run"] * 0.9)
                    if _dist2(a.x, a.y, prey.x, prey.y) < (a.radius + prey.radius + 4) ** 2 and a.attack_cd <= 0:
                        prey.hp -= 6
                        prey.flee_timer = 2.0
                        prey.hurt = 0.25
                        a.attack_cd = 1.2
                        if prey.hp <= 0:
                            self._kill_prey(a, prey)
                    return
        self._calm(a, dt)

    def _fight_foe(self, a, dt):
        """Kendisine saldıran evcil hayvan ya da köy bekçisiyle dövüşür (oyuncu dışı hedef)."""
        if a.foe is None:
            return False
        g = self.game
        t = g.entity_by_uid(a.foe)
        if t is None or not g.entity_alive(t) or _dist2(a.x, a.y, t.x, t.y) > 320 * 320:
            a.foe = None
            return False
        a.state = "chase"
        self._set_vel(a, t.x - a.x, t.y - a.y, a.spec["run"])
        reach = a.radius + 14
        if _dist2(a.x, a.y, t.x, t.y) < reach * reach:
            a.vx *= 0.2
            a.vy *= 0.2
            if a.attack_cd <= 0:
                a.attack_cd = 1.3
                g.entity_damage(t, a.spec.get("damage", 3) * 0.8, a)
        return True

    def _ai_defensive(self, a, dt):
        g = self.game
        p = g.player
        if a.flee_timer > 0:
            self._flee_from(a, p.x, p.y)
            return
        if self._fight_foe(a, dt):
            return
        if self.protect_young(a):
            return
        if g.rules["hostile"] and p.health > 0 and p.invuln <= 0 and not a.trust and a.age == "adult":
            r = a.spec["guard_r"] * g.rules["detect"] * (0.0 if getattr(g, "hidden_t", 0.0) > 0 else 1.0)
            if a.angry > 0:
                r = max(r, 300)
            if _dist2(a.x, a.y, p.x, p.y) < r * r:
                self._bite(a)
                return
        elif a.angry > 0:
            self._flee_from(a, p.x, p.y)
            return
        self._calm(a, dt)

    def _ai_ambient(self, a, dt):
        """Kelebek, arı, baykuş: merkez çevresinde süzülür; oyuncu yaklaşınca uzaklaşır."""
        a.timer -= dt
        p = self.game.player
        if a.spec.get("bite") and _dist2(a.x, a.y, p.x, p.y) < 160 * 160:
            ang = a.anim * 2.3                  # sivrisinek: oyuncunun çevresinde vızıldar
            self._set_vel(a, p.x + math.cos(ang) * 14 - a.x, p.y + 10 + math.sin(ang) * 10 - a.y, a.spec["speed"])
            return
        if _dist2(a.x, a.y, p.x, p.y) < 40 * 40:
            self._set_vel(a, a.x - p.x, a.y - p.y, a.spec["speed"] * 1.8)
            a.timer = 0.5
            return
        if a.timer <= 0:
            rng = self.game.rng
            a.timer = rng.uniform(0.4, 1.6)
            ang = rng.uniform(0, math.tau)
            tx, ty = a.ax + math.cos(ang) * 70, a.ay + math.sin(ang) * 50
            self._set_vel(a, tx - a.x, ty - a.y, a.spec["speed"] * rng.uniform(0.6, 1.0))

    # ----------------------------------------------------------- oyuncu etkileşimi
    def nearest_to_point(self, x, y, r, pets=False):
        best, bd = None, r * r
        for a in self.animals:
            if not a.alive or a.ambient or (a.pet and not pets):
                continue
            d = _dist2(a.x, a.y, x, y) - a.radius * a.radius
            if d < bd:
                best, bd = a, d
        return best

    def hit(self, a, dmg):
        a.hp -= dmg
        a.hurt = 0.25
        from .creature_voices import on_hurt          # v0.4.0 PDF: türe özgü yaralanma sesi
        on_hurt(self.game, a)
        a.sleep = False
        a.hidden = 0.0
        p = self.game.player
        if a.trust:
            a.trust = False               # güven sarsıldı
            a.tame = 0.0
            self.game.msg("%s artık sana güvenmiyor." % a.spec["name"], 2.5)
        if a.age == "baby" and a.mother is not None:
            m = self._by_uid(a.mother)
            if m is not None:
                m.angry = max(m.angry, 8.0)
        from .genetics import behavior as _bh
        brave = _bh(a, "brave")             # v1.0.0.3.8: cesaret geni kaçma eşiğini ve süresini değiştirir
        if a.spec["ai"] in HOSTILE_AI:
            a.angry = 15.0
            if a.hp < a.spec["hp"] * 0.3 * (2.0 - brave):
                a.flee_timer = 4.0 / brave
        else:
            a.flee_timer = 3.0 / brave
            self._flee_from(a, p.x, p.y)
        if a.hp <= 0:
            a.alive = False
            self.note_kill(a, by_player=True)
            return True
        return False

    def to_list(self):
        return [a.to_dict() for a in self.animals if a.alive and not a.pet]

    @staticmethod
    def animal_from(d, rng):
        a = Animal(d["kind"], float(d["x"]), float(d["y"]), rng)
        a.hp = float(d.get("hp", a.hp))
        a.variant = d.get("v")
        if a.variant:
            from .ecosystem import variant_info
            v = variant_info(a.kind, a.variant)
            if v:
                a.speed_k = v[3].get("speed", 1.0)
                a.glow = bool(v[3].get("glow"))
            else:
                a.variant = None
        gn = d.get("gn")
        if isinstance(gn, dict):                       # v1.0.0: genler (can kayıtlı olduğu için yalnızca hız/boyut)
            from .genetics import _clamp
            a.genes = {k: _clamp(float(v)) for k, v in gn.items() if isinstance(v, (int, float))}
            a.speed_k *= a.genes.get("speed", 1.0)
            a.size_k = (0.85 + 0.15 * a.genes.get("size", 1.0)) * a.spec.get("mod_size", 1.0)
        a.age = d.get("age", "adult")
        a.grow = float(d.get("grow", 0))
        a.tame = float(d.get("tame", 0))
        a.trust = bool(d.get("trust"))
        a.keep = bool(d.get("keep"))
        a.layer = int(d.get("layer", 0))
        n = d.get("n")
        if isinstance(n, list) and len(n) == 3:
            a.hunger, a.thirst, a.energy = (float(x) for x in n)
        if a.kind == "clockwork_beetle" and not d.get("pet") and not a.tame:
            a.state = "broken"
        return a

    def load_list(self, data):
        self.animals = []
        for d in data:
            if d.get("kind") in SPECS and not d.get("pet"):
                self.animals.append(self.animal_from(d, self.game.rng))


# v1.0.0.3.5 (v1.0.0 Final §3.4): yeni yeraltı canlıları ve ışık tepkileri
from . import cave_fauna as _cave_fauna  # noqa: E402
_cave_fauna.register()
_LIGHT_KINDS = frozenset(k for k, v in _cave_fauna.LIGHT_PROFILE.items() if v["react"] != "indifferent")
