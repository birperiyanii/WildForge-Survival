"""1.0.0.4.3 Tarım ve Doğa: eşya, tarif, canlı ve nesne kayıtları ile oyuna bağlanan yerler (kurallar ever43.py'de).

Kayıtlar her zaman yapılır; balık ve ekin tabloları, çantada görünme ve tarifler yalnız bu modda açıktır (mode_tables)."""

import math

from ..config import TILE
from ..items import ITEMS
from . import ever_data as D
from . import ever_people as P
from . import ever_map as M
from . import ever43 as E

STATIC = ("ev_bld", "ev_blk", "ev_sign", "ev_gate", "ev_gate2", "ev_bin", "ev_glass", "ev_lift")
FRUITS = ("strawberry", "blueberry", "grape", "watermelon", "melon", "raspberry", "pineapple", "apple", "lemon", "orange", "olive", "cherry",
          "banana", "tropical_fruit", "berry", "winter_berry", "star_melon")
WILDS = ("mushroom", "acorn", "moss", "glow_mushroom", "honey", "resin", "seashell", "leaves")
FISH_ROW, CROP_ROW = {}, {}
FINDS = {1: ("ev_fos_fern", "ancient_coin", "pottery_shard"), 2: ("ev_fos_fern", "ev_ant_mask", "relic"), 3: ("ev_fos_shell", "ancient_coin", "ev_ant_flute"),
         4: ("ev_fos_tooth", "relic"), 5: ("ev_ant_flute", "relic", "ev_sec_seed"),
         "ciftlik": ("ancient_coin", "pottery_shard", "ev_his_key"), "nehir": ("pottery_shard", "ancient_coin"), "orman": ("ev_ant_mask", "ev_his_letter", "ancient_coin"),
         "gol": ("ev_ant_flute", "ev_fos_shell"), "sahil": ("ev_fos_shell", "ev_his_bell"), "bahce": ("ev_his_letter", "relic"), "koru": ("ev_sec_eye", "ev_ant_mask")}


# ====================================================================== kayıt
def register():
    from .. import equipment as EQ, npcs, world as W
    from ..entities import SPECS
    from ..farming import CROPS
    from ..nature import NATURE
    if "ev_hay" in ITEMS:
        return
    PR = npcs.PRICE
    for i, (nm, cat, st, val, food, water, desc) in D.ITEMS_EV.items():
        d = {"name": nm, "cat": cat, "stack": st, "value": val, "desc": desc, "ever": True, "hidden": True}
        if food:
            d.update({"food": food, "nutr": food})
        if water:
            d["water"] = water
        if i in ("ev_goat_milk",):
            d["returns"] = "wooden_bowl"
        if cat in ("resource", "material"):
            d["material"] = True
        if cat == "placeable":
            d["place"] = i
        if i == "ev_book":
            d["use"] = "ev_book"
        EQ._reg_item(i, d)
        if val:
            PR.setdefault(i, val)
            E.VALUE[i] = val
    for f, (nm, envs, r, size, seas, hrs, wx, val, desc) in D.FISH_EV.items():
        EQ._reg_item("fish_" + f, {"name": nm, "cat": "food", "stack": 10, "food": 8 + 4 * r, "harm": 2, "nutr": 6 + 3 * r, "contam": 15, "value": val,
                                   "fish": f, "desc": desc, "ever": True, "hidden": True})
        PR.setdefault("fish_" + f, val)
        E.VALUE["fish_" + f] = val
        FISH_ROW[f] = {"name": nm, "env": tuple("ev_" + e for e in envs), "r": r, "size": size, "use": desc}
        if seas:
            FISH_ROW[f]["seasons"] = seas
    any_f = ITEMS.get("any_fish", {}).get("group")
    if isinstance(any_f, list):
        any_f += ["fish_" + f for f in D.FISH_EV if f not in D.LEGEND]
    for k, (nm, food, water, needs, buff, val, _frm) in P.DISHES.items():
        d = {"name": nm, "cat": "food" if food >= 10 else "drink", "stack": 10, "food": food, "water": water, "nutr": max(4, food - 4), "value": val, "dish": True,
             "buff": buff, "ever": True, "hidden": True,
             "desc": "Çiftlik yemeği. Evindeki mutfakta pişer."}
        EQ._reg_item(k, d)
        PR.setdefault(k, val)
        E.VALUE[k] = val
    from .farm43 import SEASON_TR
    for k, (nm, typ, seas, clim, days, (lo, hi), regrow, food, water, val, look) in P.CROPS_EV.items():
        CROP_ROW[k] = {"name": nm, "seasons": seas, "climates": clim, "days": days, "yield": (k, lo, hi), "color": look[2]}
        if regrow:
            CROP_ROW[k]["regrow"] = regrow
        d = {"name": nm, "stack": 30, "value": val, "crop_item": True, "ever": True, "hidden": True, "desc": "Derebahçe'nin nadir bitkisi."}
        d.update({"cat": "food", "food": food, "water": water, "nutr": food} if food else {"cat": "resource", "material": True})
        EQ._reg_item(k, d)
        EQ._reg_item("seed_" + k, {"name": nm + " Tohumu", "cat": "resource", "stack": 50, "seed": k, "value": 8, "ever": True, "hidden": True,
                                   "desc": "Sürülmüş tarlaya ek. Mevsim: %s." % ", ".join(SEASON_TR[s] for s in seas)})
        PR.setdefault(k, val)
        E.VALUE[k] = val
    # makineler, fıskiyeler, süsler
    for k, (nm, needs, st, _io, desc) in D.MACH.items():
        EQ._reg_item(k, {"name": nm, "cat": "placeable", "stack": 5, "place": k, "value": 20, "desc": desc + " Malzemeyi eline alıp dokun.", "ever": True,
                         "hidden": True})
        EQ._reg_recipe(k, k, needs, st, 4.0)
        W.OBJ_SPECS.setdefault(k, {"hp": 8, "block": True})
        W.STRUCTURES.add(k)
    for k, (needs, _n) in D.SPRINK.items():
        EQ._reg_recipe(k, k, needs, "carpenter", 3.0)
        W.OBJ_SPECS.setdefault(k, {"hp": 3, "block": True})
        W.STRUCTURES.add(k)
    EQ._reg_recipe("ev_vet", "ev_vet", {"ev_drop": 2, "healing_herb": 1}, "cooking_pot", 2.0)
    for k in E.DECOR:
        W.OBJ_SPECS.setdefault(k, {"hp": 3, "block": k != "ev_d_garland"})
        if k == "ev_d_lamp":
            W.OBJ_SPECS[k]["light"] = 150
            W.GLOW_KINDS.add(k)
        W.STRUCTURES.add(k)
    for k in STATIC:
        W.OBJ_SPECS.setdefault(k, {"hp": 999, "block": True})
        W.STRUCTURES.add(k)
    W.OBJ_SPECS.setdefault("ev_token", {"hp": 1, "block": False})
    W.STRUCTURES.add("ev_token")
    for k, nm, it in (("ev_n_bell", "Çan Orkidesi", "ev_pl_bell"), ("ev_n_moon", "Ay Eğreltisi", "ev_pl_moon")):
        NATURE[k] = {"name": nm, "type": "pick", "hp": 1, "block": False, "regrow": 2200.0, "drops": {it: 1}}
        W.OBJ_SPECS.setdefault(k, {"hp": 1, "block": False})
        W.REGROW.setdefault(k, 2200.0)
    # canlılar
    big = {"cow": 13, "pig": 11, "goat": 10, "sheep": 11, "cloud_sheep": 12, "rabbit": 7, "chicken": 7, "duck": 7, "star_hen": 8}
    for k, r in D.LIVE.items():
        SPECS[E.LIVE_K + k] = {"name": r[0], "ai": "prey", "hp": 999, "speed": 26, "run": 34, "radius": big[k], "flee_r": 0, "fears": [], "drops": {},
                               "attacks": "never"}
    for k, (nm, ai, hp, sp, run, rad, dmg, see, drops, _d) in D.MOBS.items():
        s = {"name": nm, "ai": ai, "hp": hp, "speed": sp, "run": run, "radius": rad, "drops": dict(drops), "attacks": "never"}
        if ai in ("predator", "defensive"):
            s.update({"damage": dmg, "aggro_r": see, "night_aggro_r": see, "attack": nm, "guard_r": 40, "armor": 3 if k == "ev_shell" else 0, "attacks": "sight"
                      if ai == "predator" else "hurt"})
        if ai == "prey":
            s.update({"flee_r": 90, "fears": []})
        if ai == "ambient":
            s["habitat"] = "air"
        if k == "ev_strider":
            s["habitat"] = "waterside"
        SPECS[k] = s
    # satış öbekleri
    E.FRUIT.update(i for i in FRUITS if i in ITEMS)
    E.VEG.update(v["yield"][0] for v in CROPS.values())
    E.VEG.difference_update(E.FRUIT | E.FLOWER)
    E.WILD.update(i for i in WILDS if i in ITEMS)
    E.VALUE.update({"egg": 4, "bowl_milk": 8, "wool": 9, "feather": 2, "cheese": 24, "bread": 9, "cloth": 14, "plant_oil": 16, "dried_fruit": 8, "dried_mushroom": 7, "dried_tomato": 8, "honey": 10, "beeswax": 8})


def mode_tables(farm):
    """Balık, ekin ve eşya listelerini moda göre açar ya da kapatır."""
    from ..farming import CROPS
    from ..fishing import FISH
    for t, rows in ((FISH, FISH_ROW), (CROPS, CROP_ROW)):
        for k, v in rows.items():
            if farm:
                t[k] = v
            else:
                t.pop(k, None)
    for v in ITEMS.values():
        if v.get("ever"):
            v["hidden"] = not farm


def ev_recipe(rid):
    return rid.startswith("ev_")


# ====================================================================== küçük işler
def zone_here(g):
    p = g.player
    return M.zone(int(p.x // TILE), int(p.y // TILE))


def find_piece(g, x, y, p):
    """Müze parçası bulma şansı (kaya kırınca, toprak kazınca)."""
    k = g.depth or M.zone(int(x // TILE), int(y // TILE))
    ls = [i for i in FINDS.get(k, ()) if i in ITEMS]
    if E.perk(g, "mine", 2):
        p *= 2
    if ls and g.rng.random() < p:
        new = [i for i in ls if i not in g.ever["mus"]] or ls
        i = g.rng.choice(new)
        E.give_q(g, i, 1, 0, x, y)
        g.msg("%s buldun! Müzeye bağışlayabilirsin." % ITEMS[i]["name"], 3.5)
        g.sound("victory")


def fish_fit(g, f, env):
    _nm, envs, r, _sz, seas, hrs, wx, _v, _d = D.FISH_EV[f]
    if env[3:] not in envs or seas and g.season not in seas or f == "ember_cat" and g.depth != 4:
        return 0
    h = g.time * 24
    if hrs and not (hrs[0] <= h < hrs[1] or hrs[0] <= h + 24 < hrs[1]):
        return 0
    rain = g.weather_id() in ("rain", "storm")
    if not g.depth and (wx == "rain" and not rain or wx == "clear" and rain):
        return 0
    if r == 3 and E.lv(g, "fish") < 2:                       # efsaneler ustalık ister
        return 0
    return (1.0, .45, .16, .05)[r] * (2 if r == 3 and E.perk(g, "fish", 3) else 1)


def live_near(g, r=26):
    fx, fy = g.front_point(16)
    best, bd = None, 1e9
    for a in g.animals.animals:
        if getattr(a, "ev", None) is None or not a.alive:
            continue
        d = min(math.hypot(a.x - fx, a.y - fy), math.hypot(a.x - g.player.x, a.y - g.player.y))
        if d < bd and d < r + a.radius:
            best, bd = a, d
    return best


def touch_live(g, an):
    a = E.by_id(g, an.ev)
    if a is None:
        return
    if a["r"] is not None:
        r = E.take_product(g, a, an.x, an.y)
        if r:
            g.msg(r, 2.2)
    elif a["l"] != g.day:
        g.msg(E.pet_live(g, a), 1.8)
        g.floater(an.x, an.y + 20, "♥")
    else:
        g.ui_request = ("ever", "hayvan:%d" % a["i"])


GATE_TXT = {"stage": "Çiftliğin '%s' aşamasına gelince açılır.", "bundle": "Topluluk Merkezi'nde %s tamamlanınca açılır.",
            "museum": "Müzede %d parça olunca açılır."}


def gate_text(a):
    nm, _w, (k, n) = D.AREAS[a]
    v = D.STAGES[n - 1] if k == "stage" else P.BUNDLES[n][0] if k == "bundle" else n
    return "%s: yol kapalı. %s" % (nm, GATE_TXT[k] % v)


def touch(g, o):
    """Moda özgü nesneye dokunma. Ele alındıysa True."""
    k, d = o["kind"], o["data"]
    if k == "ev_blk":
        o = g.world.obj_at(*d.get("of", (0, 0)))
        if o is None:
            return True
        k, d = o["kind"], o["data"]
    if k == "ev_bld":
        g.ui_request = ("ever", "yapi:" + d["b"])
    elif k == "ev_sign":
        g.ui_request = ("ever", "yapi:" + d["b"])
    elif k in ("ev_gate", "ev_gate2"):
        g.msg(gate_text(d["a"]), 3)
    elif k == "ev_bin":
        g.ui_request = ("ever", "satis")
    elif k == "ev_glass":
        g.msg("Sera camı. İçinde her mevsim her ürün yetişir.", 2)
    elif k == "ev_lift":
        g.ui_request = ("ever", "asansor")
    elif k == "ev_token":
        pass
    elif k in D.MACH and not g._demolish_tool():
        if E.m_ready(g, o):
            E.m_take(g, o)
        else:
            r = E.m_load(g, o)
            if r is None:
                g.ui_request = ("ever", "makine:" + o["id"])
            else:
                g.msg(r, 2.5)
    elif k in D.MACH and d.get("n"):
        g.msg("Önce içindekini al.", 2)
    elif k in D.SPRINK and not g._demolish_tool():
        g.msg("Fıskiye her sabah çevresini sular. Sökmek için çekicini eline al.", 2.2)
    elif k in E.DECOR and not g._demolish_tool():
        g.msg(ITEMS[k]["name"], 1.6)
    else:
        return False
    return True


def lifts(g):
    """Maden Odası açılınca her katın başında ve maden girişinde asansör durur."""
    if "maden" not in g.ever["open"]:
        return
    x, y = M.HOLES[max(0, g.depth - 1)]
    x += 2
    o = g.world.obj_at(x, y)
    if (o is None or o["kind"] != "ev_lift") and abs(g.player.x / TILE - x) < 14 and abs(g.player.y / TILE - y) < 14:
        if o is not None:
            g.world.remove_object(o)
        g.world.place("ev_lift", x, y)


# ====================================================================== bağlama
def install(Game):
    from .. import fishing as FI, npc_needs as NN, seasonal_life as SL, villages as V
    from ..entities import Animal, AnimalManager as AM, Player
    from ..npcs import NPC, new_npc
    from ..items import tool_base
    from ..net import sync43 as X
    register()
    M.install()
    Animal.ev = None
    Animal.ev_it = ""
    X.state("ever", lambda g: {"b": g.ever["b"], "stage": g.ever["stage"], "open": g.ever["open"], "goal": E.goal_line(g)} if on(g) else None,
            lambda g, v: g.__dict__.__setitem__("ever", v if isinstance(v, dict) else None))
    X.window("ever", lambda g, arg: isinstance(arg, str) and len(arg) < 60)
    Player.ev_def = 1.0
    on = E.on
    # ---------------------------------------------------------------- tarifler, kuruluş, kayıt
    _sm = Game._set_mods

    def _set_mods(self, raw, off=()):
        _sm(self, raw, off)
        farm = self.mode == E.MODE
        mode_tables(farm)
        if not farm:
            self.recipes = [r for r in self.recipes if not ev_recipe(r["id"])]
            self.recipe_by_id = {k: r for k, r in self.recipe_by_id.items() if not ev_recipe(k)}
    Game._set_mods = _set_mods
    _gi = Game.__init__

    def __init__(self, *a, **k):
        _gi(self, *a, **k)
        if self.mode != E.MODE or getattr(self, "is_client", False):
            return
        self.ever = E.new_state()
        self.time = 7.0 / 24.0
        w = self.world
        w.ensure_chunks(0, 0, 3, 5, budget=999)
        E.refresh_buildings(self)
        E._gates(self)
        E.me(self)["rec"].append("ev_f_corn")
        for i, n in (("hoe", 1), ("watering_can", 1), ("axe", 1), ("pickaxe", 1), ("sickle", 1), ("carpenter", 1), ("workbench", 1), ("seed_carrot", 8), ("seed_wheat", 8),
                     ("bread", 3), ("coin", 100)):
            if i in ITEMS:
                self.inventory.add(i, n)
        E.shop_day(self)
        E.orders_day(self)
        self.ever["day"] = self.day
    Game.__init__ = __init__
    _ts, _fs = Game._to_save, Game.from_save.__func__

    def _to_save(self):
        d = _ts(self)
        if getattr(self, "ever", None) is not None:
            d["ever"] = self.ever
        return d
    Game._to_save = _to_save

    def from_save(cls, data):
        g = _fs(cls, data)
        if g.mode == E.MODE:
            st = E.new_state()
            st.update(data.get("ever") or {})
            g.ever = st
            fe = st.get("fest")
            if fe:
                for i in (fe.get("run") or {}).get("ids", ()):
                    o = g.surface.objects.get(i)
                    if o is not None:
                        g.surface.remove_object(o)
                fe["run"] = None
        return g
    Game.from_save = classmethod(from_save)
    _up = Game.update

    def update(self, dt, *a, **k):
        r = _up(self, dt, *a, **k)
        if on(self) and not getattr(self, "is_client", False) and not self.dead:
            E.tick(self, dt)
            t = self.__dict__.get("_ev_l", 0) - dt
            if t <= 0:
                self._ev_l = 1.0
                for ac in self.all_actors():
                    with self.acting(ac):
                        lifts(self)
                        self.player.ev_def = (0.9 if E.perk(self, "fight", 1) else 1.0) * (0.8 if self.depth and E.perk(self, "mine", 1) else 1.0)
                        if E.perk(self, "forage", 3) and not self.depth and zone_here(self) in ("orman", "koru"):
                            self.buffs["move"] = [max(0.1, (self.buffs.get("move") or [0])[0]), 2.5]
                if self.ever["b"].get("house", 1) >= 4:            # kiler: çiftlikteki sandıklarda yiyecek bozulmaz
                    for o in self.surface.objects.values():
                        if isinstance(o["data"].get("items"), list) and E.on_farm(o["tx"], o["ty"]):
                            o["data"]["sp43"] = 10 ** 6
        return r
    Game.update = update

    # ---------------------------------------------------------------- dokunma
    _in = Game.interact

    def interact(self):
        if on(self) and not self.dead and self.player.action_cd <= 0 and not self.fishing and not self.ride and not getattr(self, "ghost", False) and \
                self.boat is None and not self.depth and self.npc_in_front() is None:
            an = live_near(self)
            if an is not None:
                self.player.action_cd = 0.4
                touch_live(self, an)
                return None
        return _in(self)
    Game.interact = interact
    _io = Game._interact_object

    def _interact_object(self, obj):
        k = obj["kind"]
        if k.startswith("ev_") and on(self) and touch(self, obj):
            return None
        if not on(self):
            return _io(self, obj)
        grass, x, y = k == "tall_grass", (obj["tx"] + .5) * TILE, (obj["ty"] + .5) * TILE
        oid, hp = obj["id"], obj.get("hp", 0)
        r = _io(self, obj)
        gone = self.world.objects.get(oid) is None or self.world.objects[oid]["kind"] != k
        if grass and gone and (tool_base(self.selected_item()) == "sickle" or self.equipment_has("sickle")):
            c = D.B_CAP["silo"][self.ever["b"].get("silo", 0)]
            if self.ever["b"].get("silo") and self.ever["hay"] < c:
                self.ever["hay"] += 1
                self.floater(x, y + 14, "Yem Deposu %d/%d" % (self.ever["hay"], c))
            else:
                self.give({"ev_hay": 1}, x, y)
        after(self, k, gone, hp, obj, x, y)
        return r
    Game._interact_object = _interact_object
    Game.equipment_has = lambda self, t: any(s and tool_base(s[0]) == t for s in getattr(self.inventory, "kit", None).slots) if getattr(
        self.inventory, "kit", None) is not None and hasattr(self.inventory.kit, "slots") else False

    def after(self, k, gone, hp, obj, x, y):
        from ..nature import NATURE
        from ..ores import KIND_ORE
        n = NATURE.get(k) or {}
        t = n.get("type")
        if not gone:
            return
        if k in KIND_ORE:
            E.xp(self, "mine", 5)
            o = KIND_ORE[k]
            if E.perk(self, "mine", 0) and self.rng.random() < .25 and o in ITEMS:
                self.give({o: 1}, x, y)
            find_piece(self, x, y, .03)
        elif t == "rock" or k in ("rock", "boulder", "pebble"):
            E.xp(self, "mine", 1.5)
            find_piece(self, x, y, .025 if self.depth else .012)
        elif t == "tree" or k == "tree":
            E.xp(self, "forage", 3)
            if E.perk(self, "forage", 1):
                self.drop_items({"wood": 2}, x, y)
        elif t == "pick" or k in ("mushroom", "flower_red", "flower_yellow", "flower_blue", "tall_grass"):
            E.xp(self, "forage", 2 if k != "tall_grass" else .4)
            if k != "tall_grass":
                E.count(self, "forage")
                it = next(iter(n.get("drops") or {}), None)
                if it and E.perk(self, "forage", 0) and self.rng.random() < .25:
                    E.give_q(self, it, 1, 1 if E.perk(self, "forage", 2) else 0, x, y)
    _iv = Game._interact_village

    def _interact_village(self, obj):
        if not on(self):
            return _iv(self, obj)
        if obj["kind"] == "v_block":
            obj = self.world.obj_at(*obj["data"]["of"]) or obj
        role = obj["data"].get("role") or ""
        if role.startswith("ev:"):
            r = role[3:]
            self.ui_request = ("ever", r if r in ("pano", "senlik", "satis", "topluluk", "muze") else "dukkan:" + r)
            return None
        return _iv(self, obj)
    Game._interact_village = _interact_village
    _dw = Game.dig_wall

    def dig_wall(self, tx, ty):
        from ..biomes import MOUNTAIN
        if on(self):
            if not self.depth and self.world.tile_at(tx, ty) == MOUNTAIN:
                self.msg("Sırt çok sarp, kazılmaz. Yolu izle.", 2)
                return True
            if self.depth and math.hypot(tx - M.MINE_C[0], ty - M.MINE_C[1]) > M.MINE_R - 1:
                self.msg("Buradan ötesi sağlam kaya.", 2)
                return True
        r = _dw(self, tx, ty)
        if r and on(self) and self.depth:
            E.xp(self, "mine", .4)
        return r
    Game.dig_wall = dig_wall
    _us = Game.use_selected

    def use_selected(self):
        if on(self) and self.selected_item() == "ev_book" and not self.dead:
            if E.read_book(self):
                self.inventory.remove_from_slot(self.hotbar_index, 1)
                self.sound("gather")
            return None
        return _us(self)
    Game.use_selected = use_selected

    # ---------------------------------------------------------------- kalite: hasat, yemek
    _gv = Game.give

    def give(self, items, *a, **k):
        q = self.__dict__.pop("_ev_q", None)
        if q and on(self):
            self._ev_n = sum(n for i, n in items.items() if not i.startswith("seed_"))
            good = {i: n for i, n in items.items() if not i.startswith("seed_")}
            rest = {i: n for i, n in items.items() if i.startswith("seed_")}
            x, y = (a + (None, None))[:2]
            for i, n in good.items():
                E.give_q(self, i, n, q - 1, x, y)
            return _gv(self, rest, *a, **k) if rest else True
        return _gv(self, items, *a, **k)
    Game.give = give
    _hv = Game.harvest

    def harvest(self, f, tool=None):
        d = f["data"] if f else {}
        if not on(self) or not d.get("crop") or d.get("g", 0) < 1:
            return _hv(self, f, tool)
        n0 = self.stats.get("harvested", 0)
        ex = (.15 if E.perk(self, "farm", 1) else 0) + (.12 if d.get("f", 0) > 0 else 0) + (.06 if E.in_green(self, f["tx"], f["ty"]) else 0)
        self._ev_q = 1 + E.roll_q(self, "farm", ex)
        q = self._ev_q
        crop = d["crop"]
        try:
            r = _hv(self, f, tool)
        finally:
            self.__dict__.pop("_ev_q", None)
        n = self.stats.get("harvested", 0) - n0
        if n > 0:
            from ..farming import CROPS
            if E.perk(self, "farm", 0) and self.rng.random() < .2:
                E.give_q(self, CROPS[crop]["yield"][0], 1, q - 1, (f["tx"] + .5) * TILE, (f["ty"] + .5) * TILE)
            E.count(self, "harvest", n)
            c = E.me(self)["cnt"]
            c["mh"] = c.get("mh", 0) + n
            E.xp(self, "farm", 4 + n)
            E.check(self)
        return r
    Game.harvest = harvest
    _cf = Game.crop_fit

    def crop_fit(self, crop, obj):
        k, why = _cf(self, crop, obj)
        if on(self):
            gr = E.in_green(self, obj["tx"], obj["ty"])
            if gr:
                k, why = max(1.0, k) * (1.25 if gr > 1 else 1.0), ""
            if E.perk(self, "farm", 3):
                k *= 1.15
        return k, why
    Game.crop_fit = crop_fit
    _eat = Game.eat

    def eat(self, idx):
        s = self.inventory.slots[idx] if 0 <= idx < self.inventory.size else None
        q, i = E.slot_q(s), s[0] if s else None
        r = _eat(self, idx)
        if r and q and on(self):
            p = self.player
            p.hunger = min(100.0, p.hunger + ITEMS[i].get("food", 0) * .15 * q)
            p.health = min(getattr(p, "max_health", 100.0), p.health + 2 * q)
        return r
    Game.eat = eat
    _sa = Game.stat_add

    def stat_add(self, key, n=1):
        r = _sa(self, key, n)
        if on(self) and not getattr(self, "is_client", False):
            if key in ("tilled", "planted", "watered"):
                E.xp(self, "farm", {"tilled": .5, "planted": 1.0, "watered": .4}[key])
            elif key == "digs":
                find_piece(self, self.player.x, self.player.y, .07)
            elif key == "crafted":
                E.xp(self, "craft", 1)
        return r
    Game.stat_add = stat_add

    # ---------------------------------------------------------------- balık
    _we, _ft = FI.water_env, FI.fish_table

    def water_env(game, tx, ty):
        if not on(game):
            return _we(game, tx, ty)
        if game.depth:
            return "ev_mine"
        z = M.zone(tx, ty)
        return "ev_lake" if z == "gol" else "ev_sea" if z == "sahil" else "ev_river"

    def fish_table(game, env, biome, bait=False):
        if not env.startswith("ev_"):
            return _ft(game, env, biome, bait)
        out = [(f, fish_fit(game, f, env) * (1.6 if bait and D.FISH_EV[f][2] else 1)) for f in D.FISH_EV]
        base = {"ev_river": ("trout", "perch"), "ev_lake": ("carp", "pike"), "ev_sea": ("sardine", "cod"), "ev_mine": ("crystal_fish",)}[env]
        return [t for t in out if t[1] > 0] + [(b, .4) for b in base]
    FI.water_env, FI.fish_table = water_env, fish_table
    _st, _rl, _rc = Game.start_fishing, Game.reel, Game.record_fish

    def start_fishing(self):
        r = _st(self)
        if r and on(self) and self.fishing and E.perk(self, "fish", 0):
            self.fishing["t"] *= .75
        return r

    def reel(self):
        f = self.fishing
        b = f.get("bait") if f and f.get("state") == "bite" else None
        r = _rl(self)
        if b and on(self) and E.perk(self, "fish", 1) and self.rng.random() < .5:
            self.inventory.add(b, 1)
        return r

    def record_fish(self, fid, size, biome):
        r = _rc(self, fid, size, biome)
        if on(self):
            q = E.me(self)
            if q["big"][0] != self.day or size > q["big"][1]:
                q["big"] = [self.day, size, FI.FISH[fid]["name"]]
            E.count(self, "fish")
            E.xp(self, "fish", 5 + 5 * FI.FISH[fid]["r"])
            if fid in D.LEGEND:
                E.news(self, "Efsane balık yakalandı: %s, %.0f cm!" % (FI.FISH[fid]["name"], size))
        return r
    Game.start_fishing, Game.reel, Game.record_fish = start_fishing, reel, record_fish

    # ---------------------------------------------------------------- canlılar
    _wt, _cw, _stp, _hit, _tl = AM._weights, AM._cave_weights, AM._step, AM.hit, AM.to_list
    DAY_OUT = {"chicken", "cow", "sheep", "boar", "mountain_goat", "wolf", "bear", "fox"}

    def _weights(self, biome, air):
        g = self.game
        if not on(g):
            return _wt(self, biome, air)
        from ..entities import SPECS
        if g.depth:
            if air:
                return []
            return [q for q in D.MINE_MOBS[min(5, g.depth)] if q[0] != "ev_shell" or self.count("ev_shell") < 2] + [("ev_jelly_gold", .07)]
        out = [(k, w) for k, w in _wt(self, biome, air) if k not in DAY_OUT and SPECS[k]["ai"] not in ("predator", "defensive", "hunter")]
        h, n = g.time * 24, g.is_night()
        ext = []
        if biome in ("green_forest", "ancient_forest"):
            ext += [("ev_shade", 1.3)] if n and g.rules["hostile"] else []
            ext += [("ev_spirit", 1.2)] if biome == "ancient_forest" or 5 <= h < 10 else []
            ext += [("ev_hopper", 1.2)] if g.season == "autumn" and not n else []
        elif biome == "waterfall_valley":
            ext.append(("ev_strider", 1.4))
        elif biome == "meadow" and n:
            ext.append(("ev_moth", 2.0))
        elif biome == "rocky_mountains" and n and g.rules["hostile"]:
            ext.append(("ev_jelly", 1.2))
        return out + [(k, w) for k, w in ext if (SPECS[k]["ai"] == "ambient") == air]
    AM._weights = _weights
    AM._cave_weights = lambda self, *a: [] if on(self.game) else _cw(self, *a)

    def _step(self, a, dt):
        if a.ev is not None:
            return E.step_live(self, a, dt)
        r = _stp(self, a, dt)
        if a.kind == "ev_spirit" and a.alive and abs(a.x - self.game.player.x) < 22 and abs(a.y - self.game.player.y) < 22:
            g = self.game
            a.alive = False
            E.give_q(g, g.rng.choice(("mushroom", "berry", "acorn", "flower", "healing_herb") + (("ev_pl_moon",) if g.rng.random() < .2 else ())), 1, 1)
            g.floater(a.x, a.y + 16, "Orman Ruhu sana hediye bıraktı")
            g.sound("gather")
        return r
    AM._step = _step

    def hit(self, a, dmg):
        if a.ev is not None:
            return False
        g = self.game
        if on(g) and E.perk(g, "fight", 0):
            dmg *= 1.1
        return _hit(self, a, dmg)
    AM.hit = hit

    def to_list(self):
        if not any(a.ev is not None for a in self.animals):
            return _tl(self)
        keep, self.animals = self.animals, [a for a in self.animals if a.ev is None]
        try:
            return _tl(self)
        finally:
            self.animals = keep
    AM.to_list = to_list
    _la = Game._loot_animal

    def _loot_animal(self, a):
        r = _la(self, a)
        if on(self) and a.kind in D.MOBS:
            hp = D.MOBS[a.kind][2]
            if D.MOBS[a.kind][1] in ("predator", "defensive") or a.kind == "ev_jelly_gold":
                E.count(self, "mob")
                E.xp(self, "fight", 3 + hp / 5.0)
                if E.perk(self, "fight", 3):
                    self.player.health = min(getattr(self.player, "max_health", 100.0), self.player.health + 5)
            if a.kind in D.JELLY and E.perk(self, "fight", 2):
                self.drop_items({"ev_drop": D.MOBS[a.kind][8].get("ev_drop", 0)}, a.x, a.y)
            if a.kind == "ev_queen":
                self.ever["queen"] = self.day + 7
                E.news(self, "Ana Damla yenildi! 7 gün sonra yeniden uyanır.")
        return r
    Game._loot_animal = _loot_animal
    _pd = Player.damage

    def damage(self, amount, cause):
        return _pd(self, amount * self.ev_def, cause)
    Player.damage = damage

    # ---------------------------------------------------------------- kasaba
    _ds, _dl, _nt = Game._discover, Game._village_daily, Game._npc_target

    def _discover(self, v):
        if not on(self):
            return _ds(self, v)
        vid = v["vid"]
        lay = self.lay_of(vid)
        st = {"level": min(4, self.ever["stage"]), "points": 0, "donated": {}, "project": {}, "needs": [], "damage": 0.0, "npcs": [], "events": {}, "watered": {},
              "nday": -1, "bday": -1, "built": 0, "alert": 0.0}
        self.vstates[vid] = st
        self.surface.__dict__.setdefault("vlevels", {})[vid] = st["level"]
        door = {k: it["data"]["door"] for it in lay["homes"] for k in M.HOME_OF[it["role"][3:]]}
        ids = {}
        for i, (key, p) in enumerate(P.PEOPLE.items()):
            d = new_npc(self.seed, vid, i, p["prof"], list(door[key]), self.rng)
            d.update({"name": p["name"], "female": bool(p["f"]), "pers": p["pers"], "age": p["age"], "ev": key})
            d["x"], d["y"] = (door[key][0] + .5) * TILE, (door[key][1] - .5) * TILE
            ids[key] = d["id"]
            self.npcs[d["id"]] = NPC(d)
            st["npcs"].append(d["id"])
        for key, (o, _r) in P.LINKS.items():
            self.npcs[ids[key]].d["friends"] = [ids[o]]
        self.msg("%s kasabasına geldin. Panoda siparişler var, herkesle tanış." % D.TOWN, 4)
        self.sound("village")
    Game._discover = _discover

    def _village_daily(self, vid, st):
        if not on(self):
            return _dl(self, vid, st)
        if st.get("nday") != self.day:
            st["nday"] = self.day
            for i in st["npcs"]:
                n = self.npcs.get(i)
                if n is not None:
                    n.d["hp"] = 60.0
                    n.d["quest"] = None
                    if n.state == "ko":
                        n.state = "idle"
        return None
    Game._village_daily = _village_daily

    def _npc_target(self, n, lay, st):
        r = _nt(self, n, lay, st) if not (on(self) and n.d.get("ev")) else ("ko", None) if n.state == "ko" else None
        return r if r is not None else E.npc_target(self, n, lay, r)
    Game._npc_target = _npc_target
    _ov, _sr = NN.override_target, SL.npc_season_routine
    NN.override_target = lambda n, hour, state, tile, lay, home: (state, tile) if n.d.get("ev") else _ov(n, hour, state, tile, lay, home)
    SL.npc_season_routine = lambda g, n, hour, state, tile, lay, home: (state, tile) if n.d.get("ev") else _sr(g, n, hour, state, tile, lay, home)
    _tk = Game.talk

    def talk(self, npc, topic="greet"):
        if not (on(self) and npc.d.get("ev")):
            return _tk(self, npc, topic)
        if topic == "bye":
            return "", []
        return E.talk(self, npc, topic)
    Game.talk = talk
    from . import ever_view                                  # noqa: F401  (pencereler kendini kaydeder)
