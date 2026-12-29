"""1.0.0.4.3 Marangoz Tezgâhı ve üç özel sandık (kullanıcı kararları 2026-12-24 03:42-04:05). Saf Python.

* Bütün ahşap işleri (yapı parçaları, kapı, mobilya, sandık, sal, tekne, ahşap araçlar) Marangoz Tezgâhı'nda yapılır.
* Bağ Sandığı: 24 yuva, her oyuncunun kendi ortak deposu; hangi Bağ Sandığı açılırsa aynı eşyalar.
* Heybe Sandığı: 24 yuva, sökülünce içindekilerle eşya olur; Heybe içine Heybe konmaz.
* Kilit Sandığı: 24 yuva, 4 haneli şifre; kuran şifresiz açar, yalnız kuran sökebilir."""

from ..items import ITEMS
from ..net import sync43

BOND, SADDLE, LOCK = "bond_chest", "saddle_chest", "lock_chest"
KINDS = (BOND, SADDLE, LOCK)
SLOTS = 24
CARP = "carpenter"
HOST = "@host"
WOODWORK = {"wood_wall", "wood_door", "chest", "wood_roof", "bed", "table", "chair", "shelf", "wood_fence", "feeder",
            "water_trough", "pet_bed", "display_shelf", "display_case", "raft", "boat", "hand_cart", "cargo_cart", "horse_cart",
            "caravan_wagon", "veh_sled", "veh_canoe", "support_beam", "ladder", "block_wall", "wood_window", "wood_pillar",
            "wood_step", "garden_gate", "minecart", "cargo_wagon", "wood_floor"}


def register():
    from .. import equipment as EQ, world as W
    from ..recipes import RECIPES, STATIONS
    if CARP in ITEMS:
        return
    nm, desc = "Marangoz Tezgâhı", "Bütün ahşap işleri: yapı parçaları, mobilyalar, sandıklar, sallar, tekneler ve arabalar."
    STATIONS[CARP] = {"name": nm, "object": CARP, "range": 2.5}
    EQ.STATION_DEFS.setdefault(CARP, (nm, desc))
    EQ._reg_item(CARP, {"name": nm, "cat": "placeable", "stack": 2, "place": CARP, "sub": "station", "desc": desc})
    if "explorer_compass" not in EQ.RECIPE_BY_ID:             # Kâşif'in başlangıç eşyası; artık herkes üretebilir
        EQ._reg_recipe("explorer_compass", "explorer_compass", {"iron_ingot": 2, "gold_ingot": 1, "glass": 1}, "workbench", 4.0)
    EQ._reg_recipe("st_" + CARP, CARP, {"wood": 8, "iron_ingot": 2, "rope": 1}, "workbench", 4.0)
    for r in RECIPES:
        o = r["out"]
        if r.get("station") == "workbench" and (o in WOODWORK or o.partition("__")[0] in WOODWORK):
            r["station"] = CARP
    for iid, name, desc, needs, extra in (
            (BOND, "Bağ Sandığı", "24 yuva. Hangi Bağ Sandığı'nı açarsan aç, içinde aynı eşyaların durur. Her oyuncu kendi "
             "deposunu görür. Sökülünce içindekiler kaybolmaz.", {"wood": 6, "obsidian": 2, "amethyst": 2}, {"stack": 5}),
            (SADDLE, "Heybe Sandığı", "24 yuva. Çekiçle sökünce içindekilerle birlikte çantana girer. Başka bir Heybe "
             "Sandığı'nın içine konmaz.", {"leather": 4, "rope": 2, "chest": 1, "amethyst": 1},
             {"stack": 1, "durability": 1, "nobar": True}),
            (LOCK, "Kilit Sandığı", "24 yuva, 4 haneli şifre. Kuran kişi şifresiz açar, başkaları şifreyi girer. Yalnız kuran "
             "kişi sökebilir.", {"chest": 1, "iron_ingot": 3, "amethyst": 1}, {"stack": 5})):
        EQ._reg_item(iid, dict({"name": name, "cat": "placeable", "place": iid, "desc": desc, "value": 40}, **extra))
        EQ._reg_recipe(iid, iid, needs, CARP, 4.0)
        W.OBJ_SPECS.setdefault(iid, {"hp": 12, "block": True})
        W.STORAGE[iid] = SLOTS
    W.OBJ_SPECS.setdefault(CARP, {"hp": 12, "block": True})
    for k in KINDS + (CARP,):
        W.STRUCTURES.add(k)
    if isinstance(W.FLIP_ROTATABLE, set):
        W.FLIP_ROTATABLE.update(KINDS + (CARP,))


def who(g):
    if getattr(g, "is_client", False):
        return g.__dict__.get("_who43", "")
    a = g._cur_actor
    return HOST if a is g.host_actor else a.name


def full(slot):
    """Heybe eşyasının içi dolu mu?"""
    return bool(slot and len(slot) > 3 and isinstance(slot[3], dict) and any(slot[3].get("storage") or ()))


def accepts(kind, slot):
    return not (slot and kind == SADDLE and slot[0] == SADDLE)


def is_owner(g, obj):
    own = obj["data"].get("own")
    return own is None or own == who(g)


def _near(g, o, tiles=3.5):
    p = g.player
    return (o["tx"] * 32 + 16 - p.x) ** 2 + (o["ty"] * 32 + 16 - p.y) ** 2 <= (tiles * 32) ** 2


def _lock_obj(g, oid):
    o = g.world.objects.get(oid)
    return o if o is not None and o["kind"] == LOCK and _near(g, o) else None


@sync43.command("lock_try")
def lock_try(g, oid, code):
    """Şifreyi dener. 5 yanlış denemeden sonra 20 saniye beklenir."""
    o = _lock_obj(g, oid)
    if o is None or not sync43.allowed(g, "chest"):
        return False
    tr = g.__dict__.setdefault("_tries43", {}).setdefault((who(g), oid), [0, 0.0])
    if tr[1] > g.play_time:
        g.msg("Çok fazla yanlış deneme. %d saniye bekle." % (int(tr[1] - g.play_time) + 1), 2.2)
        return False
    want = g.codes43.get(oid)
    if want and str(code) == want:
        tr[0] = 0
        if any(a is not g._cur_actor and (g.actor_state(a, "open_chest") or {}).get("id") == oid
               for a in [g.host_actor] + list(g.guests.values())):
            g.msg("Bu sandığı şu an diğer oyuncu kullanıyor.", 2)
            return False
        g.open_chest = o
        g.sound("open")
        return True
    tr[0] += 1
    if tr[0] >= 5:
        tr[0], tr[1] = 0, g.play_time + 20.0
    g.msg("Şifre yanlış." if want else "Kuran kişi bu sandığa şifre koymadı.", 2)
    g.sound("denied")
    return False


@sync43.command("lock_set")
def lock_set(g, oid, code):
    o = _lock_obj(g, oid)
    code = str(code)
    if o is None or not is_owner(g, o) or len(code) != 4 or not code.isdigit():
        return False
    o["data"]["own"] = who(g)
    g.codes43[oid] = code
    g.world.mark_changed(o)
    g.msg("Kilit Sandığı'nın şifresi ayarlandı.", 2)
    g.sound("place")
    return True


sync43.window("lock43", lambda g, arg: isinstance(arg, list) and len(arg) == 2)
sync43.state("who", lambda g: who(g), lambda g, v: g.__dict__.__setitem__("_who43", v))
sync43.state("bond", lambda g: bond(g) if g.open_chest is not None and g.open_chest.get("kind") == BOND else None,
             lambda g, v: v is not None and g.__dict__.__setitem__("_bond43", v))


def bond(g):
    if getattr(g, "is_client", False):
        return g.__dict__.setdefault("_bond43", [None] * SLOTS)
    return g.bond43.setdefault(who(g), [None] * SLOTS)


def install(Game):
    register()
    from ..inventory import Inventory
    from ..net.client_game import ClientGame
    from ..net import session as S

    _new = Game.__init__

    def __init__(self, *a, **kw):
        self.bond43, self.codes43 = {}, {}
        _new(self, *a, **kw)
    Game.__init__ = __init__
    _ts = Game._to_save

    def _to_save(self):
        d = _ts(self)
        d["chests43"] = {"bond": self.bond43, "codes": self.codes43}
        return d
    Game._to_save = _to_save
    _fs = Game.from_save.__func__

    def from_save(cls, data):
        g = _fs(cls, data)
        c = data.get("chests43") or {}
        ok = lambda s: s if isinstance(s, list) and s and s[0] in ITEMS else None
        g.bond43 = {str(k): ([ok(s) for s in v] + [None] * SLOTS)[:SLOTS] for k, v in (c.get("bond") or {}).items()}
        g.codes43 = {str(k): str(v) for k, v in (c.get("codes") or {}).items()}
        return g
    Game.from_save = classmethod(from_save)

    # ------------------------------------------------------------ Bağ Sandığı: içerik oyuncunun kendi deposunda
    _ci = Game.chest_inventory

    def chest_inventory(self, obj):
        if obj["kind"] != BOND:
            return _ci(self, obj)
        inv = Inventory(SLOTS)
        inv.load_list([list(s) if s else None for s in bond(self)])
        return inv
    Game.chest_inventory = chest_inventory
    _sc = Game.store_chest

    def store_chest(self, obj, inv):
        if obj["kind"] == BOND:
            self.bond43[who(self)] = inv.to_list()
            return
        _sc(self, obj, inv)
    Game.store_chest = store_chest
    _csc = ClientGame.store_chest

    def c_store(self, obj, inv):
        if obj["kind"] == BOND:
            self.__dict__["_bond43"] = inv.to_list()
        _csc(self, obj, inv)
        if obj["kind"] == BOND:
            obj["data"]["items"] = []
    ClientGame.store_chest = c_store

    # ------------------------------------------------------------ açma
    _io = Game._interact_object

    def _interact_object(self, obj):
        if obj["kind"] == LOCK and not self._demolish_hammer43():
            self.interact_held = False
            if obj["data"].get("own") is None:
                obj["data"]["own"] = who(self)
                self.world.mark_changed(obj)
            if not is_owner(self, obj):
                self.ui_request = ("lock43", [obj["id"], "ask"])
                return None
        return _io(self, obj)
    Game._interact_object = _interact_object

    def _demolish_hammer43(self):
        it = self._demolish_tool()
        return bool(it and ITEMS[it].get("sub") == "hammer")
    Game._demolish_hammer43 = _demolish_hammer43

    # ------------------------------------------------------------ kurma
    _ps = Game.place_selected

    def place_selected(self):
        s = self.inventory.slots[self.hotbar_index]
        st = s[3].get("storage") if s and s[0] == SADDLE and full(s) else None
        prev = self.placement_preview() if st else None
        r = _ps(self)
        if r and st and prev:
            o = self.world.obj_at(prev[1], prev[2])
            if o is not None and o["kind"] == SADDLE:
                o["data"]["items"] = ([list(q) if q else None for q in st] + [None] * SLOTS)[:SLOTS]
                self.world.mark_changed(o)
        return r
    Game.place_selected = place_selected
    _nb = Game.note_build

    def note_build(self, kind, tx, ty):
        if kind == LOCK:
            o = self.world.obj_at(tx, ty)
            if o is not None and o["kind"] == LOCK:
                o["data"]["own"] = who(self)
                self.world.mark_changed(o)
                self.ui_request = ("lock43", [o["id"], "set"])
        return _nb(self, kind, tx, ty)
    Game.note_build = note_build

    # ------------------------------------------------------------ sökme
    def may_break(self, obj):
        if obj["kind"] == LOCK and not is_owner(self, obj):
            self.msg("Kilit Sandığı'nı yalnız kuran kişi sökebilir.", 2)
            return False
        return True
    _td = Game._try_demolish

    def _try_demolish(self, obj):
        if obj["kind"] == LOCK and self._demolish_hammer43() and not may_break(self, obj):
            return True
        return _td(self, obj)
    Game._try_demolish = _try_demolish
    _dm = Game._demolish

    def _demolish(self, obj):
        k = obj["kind"]
        if k not in KINDS:
            return _dm(self, obj)
        if not may_break(self, obj):
            return False
        if k == LOCK:
            self.codes43.pop(obj["id"], None)
        if k != SADDLE or not any(obj["data"].get("items") or ()):
            return _dm(self, obj)
        st = obj["data"]["items"]
        obj["data"]["items"] = []
        self.world.remove_object(obj)
        cx, cy = (obj["tx"] + 0.5) * 32, (obj["ty"] + 0.5) * 32
        s = [SADDLE, 1, 1, {"storage": st}]
        if self.inventory.add_slot(s):
            self.world.spawn_drop(s, cx, cy, delay=0.4)
        if self.open_chest is obj:
            self.open_chest = None
        self.burst(cx, cy, (0.6, 0.45, 0.3), 6)
        self.msg("Heybe Sandığı içindekilerle birlikte toplandı.", 2)
        self.sound("pickup")
        return True
    Game._demolish = _demolish

    # ------------------------------------------------------------ Host denetimi
    cls = next(c for c in vars(S).values() if isinstance(c, type) and "_chest_set" in c.__dict__)
    _cs = cls._chest_set

    def _chest_set(self, m):
        o = self.g.world.objects.get(m.get("id"))
        if o is not None and o["kind"] == SADDLE and any(q and q[0] == SADDLE for q in m.get("items") or ()):
            self._last_inv = None
            return
        return _cs(self, m)
    cls._chest_set = _chest_set
