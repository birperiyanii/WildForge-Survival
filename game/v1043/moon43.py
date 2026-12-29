"""1.0.0.4.3 aylara özel, saldırmayan 4 canlı ve nadir kaynakları (kullanıcı 2026-12-24 23:29). Saf Python.

Ayında, yeryüzünde, günde en çok bir kez oyuncunun yakınında belirir. Sevdiği yiyeceği elinden yiyince kaynağını bırakıp gider;
vurulursa kaçar ve hiçbir şey bırakmaz."""

from ..config import DAY_LENGTH
from ..items import ITEMS

# tür: (ay 0-11, yalnız gece, yemler, kaynak, yem sözü)
MOON = {
    "bloom_deer": (2, False, ("flower", "berry", "strawberry", "apple", "carrot"), "spring_essence", "çiçek ya da meyve"),
    "ember_bird": (4, False, ("wheat", "corn", "berry", "sunflower", "ember_pepper"), "ember_feather", "tahıl ya da meyve"),
    "mist_fox": (8, False, ("raw_meat", "cooked_meat", "raw_fish", "cooked_fish", "egg"), "mist_pearl", "et ya da balık"),
    "night_owl": (11, True, ("raw_meat", "cooked_meat", "raw_fish", "cooked_fish"), "night_ice", "et ya da balık"),
}
RES = {
    "spring_essence": ("Bahar Özü", "Çiçek Geyiği'nden. Bir ekine ya da fidana Kullan: hemen olgunlaşır.", "moon43"),
    "ember_feather": ("Kor Tüyü", "Kor Kuşu'ndan. Kullan: 5 dakika üşümezsin ve çevreni aydınlatırsın.", "moon43"),
    "mist_pearl": ("Sis İncisi", "Sis Tilkisi'nden. Kullan: 60 saniye canlılar seni göremez; vurunca biter.", "moon43"),
    "night_ice": ("Gece Buzu", "Gece Baykuşu'ndan. Sandığa koy: içindeki yiyecekler hiç bozulmaz.", None),
}


def register():
    from .. import equipment as EQ, npcs
    from ..entities import SPECS
    from ..ecosystem import ECO
    from ..creature_voices import VOICE
    if "bloom_deer" in SPECS:
        return
    for k, base, nm, hp, sp, rad in (("bloom_deer", "deer", "Çiçek Geyiği", 14, 46, 12), ("ember_bird", "crow", "Kor Kuşu", 5, 50, 7),
                                     ("mist_fox", "fox", "Sis Tilkisi", 9, 60, 9), ("night_owl", "owl", "Gece Baykuşu", 6, 48, 7)):
        SPECS[k] = {"name": nm, "ai": "prey", "hp": hp, "speed": sp, "run": 165, "radius": rad, "flee_r": 46, "drops": {}, "rare43": True}
        ECO[k] = {"cat": "passive", "diet": "herb"}
        if base in VOICE:
            VOICE[k] = VOICE[base]
    for iid, (nm, desc, use) in RES.items():
        d = {"name": nm, "cat": "resource", "stack": 10, "value": 60, "material": True, "desc": desc}
        if use:
            d["use"] = use
        EQ._reg_item(iid, d)
        npcs.PRICE.setdefault(iid, 60)
    npcs.PROFS["merchant"]["buys"] += list(RES)


def month(g):
    return g.date()[1]


def spawn_tick(g):
    if getattr(g, "depth", 0) > 0 or g.rules.get("creative"):
        return
    m = month(g)
    kind = next((k for k, v in MOON.items() if v[0] == m), None)
    if kind is None or g.__dict__.get("moon43_day") == g.day or (MOON[kind][1] and not g.is_night()):
        return
    if any(a.kind in MOON for a in g.animals.animals) or g.rng.random() > 0.02:     # ortalama 100 sn içinde
        return
    a = g.animals.spawn(kind, 300)
    if a is not None:
        a.age = "adult"
        a.moon_t = g.play_time + DAY_LENGTH * 0.35
        g.moon43_day = g.day
        g.msg("%s yakınlarda! Yavaşça yaklaş, elinden %s ver." % (a.spec["name"], MOON[kind][4]), 5.0)
        g.sound("discover")


def near_moon(g, r=54):
    p = g.player
    best, bd = None, r * r
    for a in g.animals.animals:
        if a.kind in MOON and a.alive:
            q = (a.x - p.x) ** 2 + (a.y - p.y) ** 2
            if q < bd:
                best, bd = a, q
    return best


def feed(g, a, slot):
    s = g.inventory.slots[slot]
    foods = MOON[a.kind][2]
    if not s or (s[0] not in foods and not (s[0].startswith("fish_") and "raw_fish" in foods)):
        return False
    g.inventory.remove_from_slot(slot, 1)
    iid = MOON[a.kind][3]
    g.give({iid: 1}, a.x, a.y)
    g.fx("heal", a.x, a.y + 8, 1.2)
    g.sound("eat")
    g.msg("%s elinden yedi, %s bırakıp gözden kayboldu." % (a.spec["name"], ITEMS[iid]["name"]), 4.0)
    a.alive = False
    if a in g.animals.animals:
        g.animals.animals.remove(a)
    return True


def use(g, it):
    """Kaynağın Kullan etkisi → True: harcandı."""
    if it == "spring_essence":
        f = g.front_farmland()
        if f is not None and f["data"].get("crop") and f["data"]["g"] < 1.0:
            f["data"]["g"], f["data"]["sick"] = 1.0, False
            g.world.mark_changed(f)
        else:
            from .woods43 import SAP_TREE
            o = g.find_target_object()
            e = next((e for e in g.world.regrow if o is not None and e[1] == o["id"] and e[2] in ("sap43", "fruit43")), None)
            if e is None or not (o["kind"] in SAP_TREE or e[2] == "fruit43"):
                g.msg("Bahar Özü'nü bir ekinin ya da fidanın önünde kullan.", 2.2)
                return False
            e[0] = g.play_time
        g.msg("Bahar Özü işe yaradı: hemen olgunlaştı!", 2.5)
        return True
    if it == "ember_feather":
        g.buffs["res_cold"] = [1.0, 300.0]
        g.buffs["light"] = [110, 300.0]
        g.msg("Kor Tüyü seni ısıtıyor: 5 dakika üşümezsin.", 2.5)
        return True
    if it == "mist_pearl":
        g.stealth24(60.0)
        g.msg("Sis seni sardı: 60 saniye canlılar seni göremez.", 2.5)
        return True
    return False


def install(Game):
    register()
    from ..entities import AnimalManager as AM
    _uf = Game.update_farming

    def update_farming(self, dt):
        due = self._farm_t + dt >= 2.0
        r = _uf(self, dt)
        if due:
            spawn_tick(self)
            for a in list(self.animals.animals):
                if a.kind in MOON and self.play_time > getattr(a, "moon_t", self.play_time + 1):
                    self.animals.animals.remove(a)
        return r
    Game.update_farming = update_farming
    _pt = AM._player_threat

    def _player_threat(self, a, r):
        if a.kind in MOON and a.flee_timer <= 0:
            if near_moon(self.game, 200) is a and _holds(self.game, a):       # elinde sevdiği yiyecek varken kaçmaz
                return False
        return _pt(self, a, r)
    AM._player_threat = _player_threat
    _us = Game.use_selected

    def use_selected(self):
        it = self.selected_item()
        if it and not getattr(self, "ghost", False):
            a = near_moon(self)
            if a is not None and feed(self, a, self.hotbar_index):
                return
            if ITEMS[it].get("use") == "moon43":
                if use(self, it):
                    self.inventory.remove_from_slot(self.hotbar_index, 1)
                    self.sound("discover")
                return
        return _us(self)
    Game.use_selected = use_selected
    _wu = Game.would_use_now

    def would_use_now(self, it, info=None):
        if (info or ITEMS.get(it) or {}).get("use") == "moon43":
            return True
        a = near_moon(self)
        if a is not None and _holds(self, a):
            return True
        return _wu(self, it, info)
    Game.would_use_now = would_use_now
    _ca = Game.context_action

    def context_action(self):
        a = near_moon(self) if not self.dead and self.player is not None else None
        if a is not None and _holds(self, a):
            return "use"
        return _ca(self)
    Game.context_action = context_action


def _holds(g, a):
    it = g.selected_item() or ""
    foods = MOON[a.kind][2]
    return it in foods or (it.startswith("fish_") and "raw_fish" in foods)
