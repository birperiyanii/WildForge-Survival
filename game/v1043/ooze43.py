"""1.0.0.4.3 balçık yaratıkları: Löpür, Tekgöz, Obur ve vurunca bölünen dördüncü tür (kullanıcı, 30 Aralık 2026).

Türün "varyantı" yaşadığı biyomdur: görünüş (tools/make_v1043_ooze.py), ad, can, vuruş ve Balçık sayısı ondan gelir. Gece gündüz
her biyomda çıkarlar; biyomdaki saldırganların payını bölüşürler, toplam artmaz. Beş biyomda yalnız vurulunca saldırırlar."""
import math

from ..config import TILE

DROP = "slime_gel"
CALM = ("mushroom_forest", "mushroom_caverns", "waterfall_valley", "underground_garden", "silent_lake")
EASY = ("green_forest", "meadow", "autumn_forest", "blossom_valley", "coral_shores", "mushroom_forest", "waterfall_valley")
HARD = ("snowy_mountains", "rocky_mountains", "volcanic", "ashlands", "red_canyon", "forgotten_ruins", "starfall_fields")
# (can, vuruş, Balçık): yüzey kolay / orta / zor, madende kat 1-5
TIER = {"easy": (10, 3, 1), "mid": (14, 5, 1), "hard": (18, 6, 2), 1: (16, 5, 1), 2: (20, 6, 2), 3: (26, 8, 2), 4: (32, 9, 3), 5: (40, 11, 3)}
# tür -> (ad, -(s)i hâli, can çarpanı, ek vuruş, hız, yarıçap, doğma payı)
KINDS = {"ooze_lopur": ("Löpür", "Löpürü", .8, 0, 100, 8, .30), "ooze_tekgoz": ("Tekgöz", "Tekgözü", 1.0, 0, 84, 9, .30),
         "ooze_obur": ("Obur", "Oburu", 1.25, 1, 66, 10, .25)}
# bölünen tür: boy -> (ad eki, can çarpanı, vuruş çarpanı, hız, yarıçap); can ve vuruş orta biyomdaki 18/6, 8/4, 3/2 oranında
SPLIT_NAME = ("Pelte", "Peltesi")
SPLIT = {"ooze_big": ("Büyük ", 1.29, 1.2, 60, 14), "ooze_mid": ("", .57, .8, 80, 9), "ooze_small": ("Küçük ", .22, .4, 96, 6)}
NEXT = {"ooze_big": "ooze_mid", "ooze_mid": "ooze_small"}
SPLIT_W, MAX_PIECES, GOO = .15, 14, 2                    # doğma payı, yakındaki parça sınırı, bir büyükten çıkacak en çok Balçık
ALL = tuple(KINDS) + tuple(SPLIT)
SHARE, CALM_SHARE, RARE = .5, .10, .05                   # saldırgan payından alınan, sakin biyomdaki pay, saldırgansız biyomdaki pay
HOP_HZ, AIR = 1.7, .62                                   # saniyede sıçrama, sıçramanın havadaki bölümü
SPEC = {}                                                # (tür, biyom) -> canlı kaydı


def tier(b):
    from ..biomes import BIOMES
    d = BIOMES[b].get("depth") if BIOMES[b].get("underground") else None
    return TIER[d or ("easy" if b in EASY else "hard" if b in HARD else "mid")]


def hop(a, t):
    """Sıçramanın neresinde: 0-1 havada, None yerde."""
    p = (t * HOP_HZ + a.uid * .37) % 1.0
    return p / AIR if p < AIR else None


def _spec(kind, b, bname):
    hp, dmg, goo = tier(b)
    if kind in KINDS:
        nm, of, kh, kd, run, rad, _w = KINDS[kind]
        name, hp, dmg, drops = "%s %s" % (bname, of), round(hp * kh), dmg + kd, {DROP: goo}
    else:
        pre, kh, kd, run, rad = SPLIT[kind]
        name, hp, dmg, drops = "%s%s %s" % (pre, bname, SPLIT_NAME[1]), max(2, round(hp * kh)), max(1, round(dmg * kd)), {}
    calm = b in CALM
    return {"name": name, "ai": "predator", "hp": hp, "speed": run * .45, "run": run, "run39": run, "speed39": run * .45, "radius": rad, "damage": dmg,
            "aggro_r": 0 if calm else 120, "night_aggro_r": 0 if calm else 130, "guard_r": 40, "attack": name, "drops": drops,
            "attacks": "hurt" if calm else "sight", "hop": True}


def register():
    from .. import creature_voices as CV
    from ..biomes import BIOMES
    from ..ecosystem import ECO
    from ..entities import SPECS
    from ..v1040 import temper
    if "ooze_lopur" in SPECS:
        return
    for k in ALL:
        for b, d in BIOMES.items():
            SPEC[k, b] = _spec(k, b, d["name"])
        SPECS[k] = dict(SPEC[k, "swamp"], name=KINDS[k][0] if k in KINDS else (SPLIT[k][0] + SPLIT_NAME[0]))
        ECO[k] = {"cat": "aggressive", "diet": "none", "active": "any", "breed": None, "herd": False,
                  "variants": [(b, SPEC[k, b]["name"], 1.0, {}) for b in BIOMES]}
        CV.VOICE[k] = "amb_slosh"
    temper.SIGHT += ALL


def home(g, x, y):
    """Bu noktanın biyomu (kaydı yoksa yüzeyde Bataklık, madende katın ana biyomu)."""
    b = g.world.biome_at(int(x // TILE), int(y // TILE))
    d = getattr(g, "depth", 0)
    return b if ("ooze_lopur", b) in SPEC else "cave_%d" % max(1, min(5, d)) if d else "swamp"


def share(g, biome, out):
    """Doğma listesine balçıkları katar: saldırganların toplam payı aynı kalır."""
    from ..entities import SPECS, HOSTILE_AI
    if ("ooze_lopur", biome) not in SPEC or not out:
        return out
    tot = sum(w for _k, w in out)
    bad = {k for k, _w in out if SPECS[k]["ai"] in HOSTILE_AI}
    h = sum(w for k, w in out if k in bad)
    if biome in CALM:
        pool, cut = tot * CALM_SHARE, None
    elif not g.rules["hostile"] or getattr(g, "mod_behavior", {}).get("passive"):
        return out
    else:
        pool, cut = (h * SHARE, bad) if h > tot * RARE else (tot * RARE, None)
    k_ = 1.0 - pool / (h if cut else tot)
    out = [(k, w * k_ if cut is None or k in cut else w) for k, w in out]
    return out + [(k, pool * v[6]) for k, v in KINDS.items()] + [("ooze_big", pool * SPLIT_W)]


def split(am, a):
    """Vurulan büyük ya da orta boy ikiye ayrılır; kalan can parçalara bölünür, her parça en az yarı canla başlar."""
    from ..entities import Animal
    g = am.game
    k = NEXT.get(a.kind)
    if k is None or sum(1 for q in am.animals if q.alive and q.kind in SPLIT) >= MAX_PIECES:
        return False
    full = SPEC[k, a.variant or "swamp"]["hp"] * g.rules.get("enemy_hp", 1.0)
    goo = a.__dict__.get("goo", GOO if a.kind == "ooze_big" else 1)
    lead = a.hp > 0 and not a.part43                      # ganimeti ve deneyimi zincirde yalnız biri verir
    a.alive = False
    for i, s in enumerate((-1, 1)):
        p = Animal(k, a.x + s * 9, a.y + (3 if i else -3), g.rng)
        if g.world.collides(p.x, p.y, p.radius):
            p.x, p.y = a.x, a.y
        am.eco_new(p, variant=a.variant)
        p.hp = max(full * .5, min(full, a.hp / 2.0))
        p.layer, p.angry, p.age = a.layer, 15.0, "adult"
        p.__dict__["grudge"] = a.__dict__.get("grudge", 0.0)
        p.part43 = not (lead and i == 0)
        p.goo = goo // 2 + (goo % 2 if i == 0 else 0)
        p.vx, p.vy, p.hurt = s * 90.0, 0.0, .2
        am.animals.append(p)
    if hasattr(g, "burst"):
        g.burst(a.x, a.y, (.6, .75, .3), 8)
    return True


def install(Game):
    from ..entities import Animal, AnimalManager as AM
    register()
    Animal.part43 = False

    def _get(self):
        return self.__dict__.get("_variant")

    def _set(self, v):
        self.__dict__["_variant"] = v
        s = SPEC.get((self.kind, v))
        if s is not None:
            self.spec = s
    Animal.variant = property(_get, _set)
    _en, _wt, _mv, _ht = AM.eco_new, AM._weights, AM._move, AM.hit

    def eco_new(self, a, baby=False, variant=None, genes=None):
        if a.kind in ALL:
            old = float(a.spec["hp"])
            a.variant = variant = variant if (a.kind, variant) in SPEC else home(self.game, a.x, a.y)
            a.hp *= a.spec["hp"] / old
        return _en(self, a, baby, variant, genes)
    AM.eco_new = eco_new

    def _weights(self, biome, air):
        out = _wt(self, biome, air)
        return out if air or self.game.mode == "farm" else share(self.game, biome, out)
    AM._weights = _weights

    def _move(self, a, dt):
        if a.kind not in ALL or not (a.vx or a.vy):
            return _mv(self, a, dt)
        k = 1.5 if hop(a, self.game.play_time) is not None else .1             # yerdeyken toparlanır, havada ilerler
        vx, vy = a.vx, a.vy
        a.vx, a.vy = vx * k, vy * k
        cx, cy = a.vx, a.vy
        try:
            return _mv(self, a, dt)
        finally:
            a.vx = vx if a.vx == cx else -vx if a.vx == -cx else a.vx
            a.vy = vy if a.vy == cy else -vy if a.vy == -cy else a.vy
    AM._move = _move

    def hit(self, a, dmg):
        r = _ht(self, a, dmg)
        if a.kind in NEXT and not a.pet and (r or dmg >= .5):
            split(self, a)
        return r
    AM.hit = hit
    _la = Game._loot_animal

    def _loot_animal(self, a):
        r = _la(self, a)
        if a.kind in SPLIT and self.rules.get("mob_loot", True):
            n = a.__dict__.get("goo", GOO if a.kind == "ooze_big" else 0) if a.kind not in NEXT else 0
            if n:
                self.drop_items({DROP: n}, a.x, a.y)
        return r
    Game._loot_animal = _loot_animal
