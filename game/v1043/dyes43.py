"""1.0.0.4.3 boyalar (kullanıcı 2026-12-30 04:29): boya sıvıdan değil, doğadan toplanan malzemeden Boya Kazanı'nda yapılır.
8 ana renk + 8 karışım. Eski sıvı boyaları kayıt açılınca en yakın renge döner; boyalı duran yapı ve eşya rengini korur."""
import math

from ..config import TILE
from ..items import ITEMS
from .dye_data import DYES, PLASTER, VAT

MAIN = tuple(DYES)[:8]
VAT_NEEDS = {"stone": 4, "iron_ingot": 2, "wood": 2}
# eski sıvı boyası -> en yakın yeni renk
OLD = {"mana": "purple", "energy": "yellow", "satiety": "pink", "shadow": "black", "vital": "red",
       "mix_me": "orange", "mix_ms": "pink", "mix_mh": "purple", "mix_es": "orange", "mix_eh": "lime", "mix_sh": "purple",
       "mix_mr": "maroon", "mix_er": "orange", "mix_sr": "pink", "mix_hr": "maroon"}


def rgb(grp):
    """Yeni boyanın rengi (0..1); eski sıvı boyasıysa None."""
    d = DYES.get(grp)
    return tuple(v / 255.0 for v in d[1]) if d else None


def register():
    from .. import equipment as EQ, world as W
    from ..recipes import STATIONS
    from .metals import SWAP, RECIPE_SWAP
    if VAT in ITEMS:
        return
    desc = "Çiçek, yosun, meyve ve kömür gibi malzemelerden boya yapar; iki boyayı karıştırıp yeni renk çıkarır."
    STATIONS[VAT] = {"name": "Boya Kazanı", "object": VAT, "range": 2.5}
    EQ.STATION_DEFS.setdefault(VAT, ("Boya Kazanı", desc))
    EQ._reg_item(VAT, {"name": "Boya Kazanı", "cat": "placeable", "sub": "station", "stack": 2, "place": VAT, "desc": desc, "value": 14})
    EQ._reg_recipe("st_" + VAT, VAT, dict(VAT_NEEDS), "workbench", 4.0)
    W.OBJ_SPECS.setdefault(VAT, {"hp": 8, "block": True})
    W.STRUCTURES.add(VAT)
    if isinstance(W.FLIP_ROTATABLE, set):
        W.FLIP_ROTATABLE.add(VAT)
    for k, (nm, _c, needs) in DYES.items():
        did = "dye_" + k
        EQ._reg_item(did, {"name": nm + " Boya", "cat": "tool", "stack": 20, "use": "dye", "dye": k, "value": 6,
                           "desc": "Sıva yapıları, araçları, tasmaları ve yatak örtüsünü boyar; sal, tekne ve kano boyanmaz. Önünde bunlar yoksa boyama "
                                   "penceresi açılır: Sıva Bloğu, deri zırh ve kumaş kıyafet."})
        EQ._reg_recipe(did, did, dict(needs), VAT, 2.0, n=2)
    for a, b in OLD.items():
        SWAP["dye_" + a] = ("dye_" + b, 1, 1)
        RECIPE_SWAP["lq_dye_" + a] = "dye_" + b


# ---------------------------------------------------------------------- neler boyanır
NO_DYE = ("raft", "boat", "veh_canoe")               # odununun renginde kalır (kullanıcı 2026-12-30 04:48)
WEAR_SLOTS = ("head", "chest", "hands", "legs", "feet", "cape")
SOFT = ("leather", "hide", "cloth", "wool")          # yalnız deri zırh ve kumaş kıyafet boyanır (04:47)
WORN = {"cloth_tunic", "cloth_trousers"}             # tarifi olmayan kumaş kıyafetler
VEHICLES = {"raft", "boat", "minecart", "cargo_wagon", "cargo_platform"}
BATCH = 8                                            # 1 boya çantada 8 Sıva Bloğu boyar


def plaster(mat):
    """Malzeme Sıva mı? (boyalı ya da boyasız)"""
    return bool(mat) and mat.startswith(PLASTER)


def color_of(mat):
    return mat[len(PLASTER) + 1:] or None if plaster(mat) else None


def mat_id(color):
    return PLASTER + ("_" + color if color else "")


def is_vehicle(kind):
    from ..v1037.vehicles37 import VEH
    return kind in VEH or kind in VEHICLES


def paintable(o):
    """Konmuş nesne boyanır mı: Sıva parçası, araç, yatak (yalnız örtüsü)."""
    return o is not None and (plaster((o.get("data") or {}).get("wood")) or (is_vehicle(o["kind"]) and o["kind"] not in NO_DYE) or o["kind"] == "bed")


def dye_of(o):
    """Konmuş nesnenin bugünkü boyası (eski sıvı boyaları da)."""
    d = o.get("data") or {}
    return color_of(d.get("wood")) or d.get("dye")


def _set(self, o, color):
    d = o.setdefault("data", {})
    if plaster(d.get("wood")):
        d["wood"] = mat_id(color)
        d.pop("dye", None)
    elif color:
        d["dye"] = color
    else:
        d.pop("dye", None)
    self.world.mark_changed(o)
    self.burst((o["tx"] + 0.5) * TILE, (o["ty"] + 0.5) * TILE, tuple(v / 255.0 for v in DYES[color][1]) if color else (0.6, 0.8, 0.95), 8)


def target(self, want):
    """Bakılan karoda want(nesne) koşulunu sağlayan ilk parça: nesne, zemin, çatı."""
    tx, ty = self.front_tile()
    w = self.world
    for o in (w.obj_at(tx, ty), w.floor_at(tx, ty), w.roof_at(tx, ty)):
        if o is not None and want(o):
            return o
    o = self.find_target_object()
    return o if o is not None and want(o) else None


def pet_near(self, want):
    """Önündeki, tasması olan evcil hayvanın."""
    p = self.player
    fx, fy = p.x + p.facing[0] * TILE * 0.8, p.y + p.facing[1] * TILE * 0.8
    best = None
    for a in self.animals.animals:
        if a.pet and a.pet.get("gear") and a.pet["gear"].get("collar") and want(a.pet):
            d = math.hypot(a.x - fx, a.y - fy)
            if d < TILE * 1.3 and (best is None or d < best[0]):
                best = (d, a)
    return best[1] if best else None


def item_dye(s):
    """Çantadaki eşyanın boyası."""
    if not s:
        return None
    if plaster(s[0]):
        return color_of(s[0])
    return s[3].get("dye") if len(s) > 3 and isinstance(s[3], dict) else None


class DyeMixin:
    def use_dye(self, slot_idx):
        color = ITEMS[self.inventory.slots[slot_idx][0]]["dye"]
        o = target(self, lambda q: paintable(q) and dye_of(q) != color)
        if o is not None:
            _set(self, o, color)
            self.inventory.remove_from_slot(slot_idx, 1)
            self.floater((o["tx"] + 0.5) * TILE, o["ty"] * TILE + 30, "%s boyandı" % DYES[color][0])
            self.sound("splash")
            return True
        a = pet_near(self, lambda p: p.get("collar_dye") != color)
        if a is not None:
            a.pet["collar_dye"] = color
            self.inventory.remove_from_slot(slot_idx, 1)
            self.floater(a.x, a.y + 30, "Tasma %s boyandı" % DYES[color][0].lower())
            self.sound("splash")
            return True
        if getattr(self, "_cur_actor", None) is getattr(self, "host_actor", None):       # misafirin penceresini kendi ekranı açar
            self.__dict__["_dye_panel"] = slot_idx
        return True

    def _dye_stack(self, idx, color):
        """Çantadaki Sıva yığınından en çok 8 tanesi yeni renge geçer; sığmazsa hiçbiri değişmez."""
        inv = self.inventory
        s = inv.slots[idx]
        n, new = min(BATCH, s[1]), mat_id(color)
        if n < s[1] and inv.space_for(new) < n:
            self.msg("Çantanda boyalı bloklara yer yok.", 2)
            return 0
        inv.remove_from_slot(idx, n)
        inv.add(new, n)
        return n

    def dye_item(self, dye_slot, where):
        """where: ('inv', i) ya da ('eq', yuva). Eşya o renge boyanır, 1 boya harcanır; Sıva Bloğu'nun 8 tanesi birden."""
        s = self.inventory.slots[dye_slot]
        if not s or not ITEMS[s[0]].get("dye"):
            return False
        color = ITEMS[s[0]]["dye"]
        kind, key = where
        it = self.inventory.slots[key] if kind == "inv" else self.equipment.get(key)
        if not it or (kind == "inv" and key == dye_slot) or item_dye(it) == color:
            return False
        if plaster(it[0]):
            if not self._dye_stack(key, color):
                return False
            self.msg("Sıva Blokları %s renge boyandı." % DYES[color][0].lower(), 2)
        elif ITEMS[it[0]].get("stack", 1) > 1 or not dyeable_item(it[0]):
            self.msg("Bu eşya boyanmaz.", 2)
            return False
        else:
            _meta(it)["dye"] = color
            self.msg("%s %s renge boyandı." % (ITEMS[it[0]]["name"], DYES[color][0].lower()), 2)
        self.inventory.remove_from_slot(self._dye_slot(dye_slot, color), 1)
        self.inventory._changed()
        return True

    def _dye_slot(self, idx, color):
        s = self.inventory.slots[idx]
        if s and s[0] == "dye_" + color:
            return idx
        return next(i for i, q in enumerate(self.inventory.slots) if q and q[0] == "dye_" + color)

    # --------------------------------------------------------- su kovası boyayı çıkarır
    def wash_front(self, slot_idx):
        """Bakılan boyalı parçayı ya da tasmayı su kovasıyla temizler."""
        o = target(self, lambda q: bool(dye_of(q)))
        if o is not None:
            _set(self, o, None)
            self.floater((o["tx"] + 0.5) * TILE, o["ty"] * TILE + 30, "Boyası çıktı")
        else:
            a = pet_near(self, lambda p: p.get("collar_dye"))
            if a is None:
                return False
            a.pet.pop("collar_dye", None)
            self.floater(a.x, a.y + 30, "Tasmanın boyası çıktı")
        self._empty_bucket(slot_idx)
        self.sound("splash")
        return True

    def _empty_bucket(self, idx):
        self.inventory.slots[idx] = ["bucket", 1]
        self.inventory._changed()

    def wash_item(self, where):
        """Boyama penceresindeki Boyayı Çıkar: bir su kovası bir eşyayı ya da 8 Sıva Bloğu'nu temizler."""
        inv = self.inventory
        b = next((i for i, q in enumerate(inv.slots) if q and q[0] == "bucket_water"), None)
        if b is None:
            self.msg("Boyayı çıkarmak için bir kova su gerekir.", 2.2)
            return False
        kind, key = where
        it = inv.slots[key] if kind == "inv" else self.equipment.get(key)
        if not item_dye(it):
            return False
        if plaster(it[0]):
            if not self._dye_stack(key, None):
                return False
        else:
            it[3].pop("dye", None)
            if not it[3] and len(it) == 4:
                del it[3:]
        self._empty_bucket(b)
        self.msg("%s temizlendi, boyası çıktı." % ITEMS[it[0]]["name"].split(" (")[0], 2)
        return True


def dyeable_item(iid):
    """Tek duran eşyalardan boyananlar: deri zırh, kumaş kıyafet, tasma, araç (sal, tekne ve kano hariç)."""
    d = ITEMS[iid]
    if d.get("stack", 1) > 1:
        return False
    if d.get("pet_gear"):
        return d["pet_gear"] == "collar"
    return (is_vehicle(iid) and iid not in NO_DYE) or soft_wear(iid)


def soft_wear(iid):
    """Deri zırh ya da kumaş kıyafet: ana malzemesi deri, post, kumaş ya da yün; içinde maden ve taş yok."""
    if iid not in _SOFT:
        from ..recipes import RECIPES
        ok = iid in WORN
        if not ok and ITEMS[iid].get("slot") in WEAR_SLOTS:
            n = next((r["needs"] for r in RECIPES if r["out"] == iid), {})
            ok = (max(n, key=n.get, default=None) in SOFT or ITEMS[iid]["slot"] == "cape" and "cloth" in n) and not any("ingot" in i or "alloy" in i or "scale" in i for i in n)
        _SOFT[iid] = ok
    return _SOFT[iid]


_SOFT = {}


def _meta(it):
    while len(it) < 3:
        it.append(ITEMS[it[0]].get("durability") or 0)
    if len(it) < 4 or not isinstance(it[3], dict):
        it[3:] = [{}]
    return it[3]


def install(Game):
    register()
    from ..net.sync43 import command

    @command("dye43")
    def _dye(g, slot, kind, key):
        """Boyama penceresinden boya (slot >= 0) ya da yıka (slot < 0)."""
        where = ("eq", str(key)) if kind == "eq" else ("inv", int(key))
        if kind != "eq" and not 0 <= where[1] < len(g.inventory.slots):
            return False
        return g.dye_item(int(slot), where) if int(slot) >= 0 else g.wash_item(where)
    for k, v in DyeMixin.__dict__.items():
        if callable(v) and not k.startswith("__"):
            setattr(Game, k, v)
    _pour = Game.bucket_pour

    def bucket_pour(self, slot_idx):
        if self.inventory.slots[slot_idx][0] == "bucket_water" and self.wash_front(slot_idx):
            return True
        return _pour(self, slot_idx)
    Game.bucket_pour = bucket_pour

    # --- araçlar: renk konunca, toplanınca korunur
    _place, _boat, _pick = Game.place_vehicle, Game.place_boat, Game.pick_up_vehicle

    def _keep(fn):
        def place(self, slot_idx):
            c = item_dye(self.inventory.slots[slot_idx])
            tx, ty = self.front_tile()
            r = fn(self, slot_idx)
            o = self.world.obj_at(tx, ty) if r and c else None
            if o is not None:
                o.setdefault("data", {})["dye"] = c
                self.world.mark_changed(o)
            return r
        return place
    Game.place_vehicle, Game.place_boat = _keep(_place), _keep(_boat)

    def _tag(self, iid, had, color):
        """Yeni gelen aracın yuvasına rengini yazar."""
        for s in self.inventory.slots:
            if s and s[0] == iid and s[1] == 1 and id(s) not in had and item_dye(s) is None:
                _meta(s)["dye"] = color
                return
        for d in self.world.drops[::-1]:
            if d["item"] == iid:
                return

    def pick_up_vehicle(self):
        o = self.veh
        c = (o["data"].get("dye") if o else None)
        had = {id(s) for s in self.inventory.slots if s}
        r = _pick(self)
        if r and c:
            _tag(self, o["kind"], had, c)
        return r
    Game.pick_up_vehicle = pick_up_vehicle

    _dem = Game._demolish

    def _demolish(self, obj):
        c = (obj.get("data") or {}).get("dye") if is_vehicle(obj["kind"]) else None
        had = {id(s): s[1] for s in self.inventory.slots if s}
        r = _dem(self, obj)
        if r and c in DYES:                          # Sal, Tekne, Maden Arabası rengiyle geri gelir
            inv = self.inventory
            for i, s in enumerate(inv.slots):
                if s and len(s) < 4 and is_vehicle(s[0].split("__")[0]) and s[1] > had.get(id(s), 0):
                    free = i if s[1] == 1 else next((j for j, q in enumerate(inv.slots) if q is None), None)
                    if free is not None:
                        s[1] -= 1
                        inv.slots[free] = [s[0], 1, 0, {"dye": c}]
                        inv._changed()
                    break
        return r
    Game._demolish = _demolish

    # --- tasma: takınca ve çıkarınca rengi eşyayla gider
    _eq, _un = Game.pet_equip_gear, Game.pet_unequip_gear

    def pet_equip_gear(self, a, slot_idx):
        sl = self.inventory.slots
        s = sl[slot_idx] if 0 <= slot_idx < len(sl) else None
        c, iid = item_dye(s), s and s[0]
        r = _eq(self, a, slot_idx)
        if r and ITEMS.get(iid, {}).get("pet_gear") == "collar":
            a.pet.pop("collar_dye", None)
            if c:
                a.pet["collar_dye"] = c
        return r
    Game.pet_equip_gear = pet_equip_gear

    def pet_unequip_gear(self, a, slot):
        iid = (a.pet.get("gear") or {}).get(slot)
        had = {id(s) for s in self.inventory.slots if s}
        r = _un(self, a, slot)
        c = a.pet.pop("collar_dye", None) if r and slot == "collar" else None
        if c:
            _tag(self, iid, had, c)
        return r
    Game.pet_unequip_gear = pet_unequip_gear
