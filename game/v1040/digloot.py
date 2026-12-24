"""1.0.0.4 kazılan malzeme çantaya (kullanıcı 2026-12-24 22:59: "Kazılan toprakta kum vs şeyler envanterde
toplanacak").

Bulunanlar (1.0.0.3.9): kazı eşyayı çantaya koyuyordu ama yazısı küçük ve silikti; kazmayla kırılan duvar ve kaya
taşı yere düşürüyordu; madene delerken hiçbir şey çıkmıyordu; elle konan kum ya da çakıl geri kazılınca toprak
veriyordu; kum ve çamur dışındaki her zemin Toprak veriyordu.
* Her zemin kendi malzemesini verir (yalnız oyunda zaten olan eşyalar). Konan malzeme aynen geri alınır.
* Duvar, kaya ve delinen taban da doğrudan çantaya gider; çanta doluysa yere düşer ve uyarı çıkar.
* Alınan eşya simgesi ve sayısıyla belirgin görünür (pickup40; çizim ui/v1040_feel.py)."""

from ..config import TILE
from ..items import ITEMS

POP_T = 1.6
# kullanıcı 2026-12-24 23:11 "Evet, eklensin": kendi eşyası olmayan beş zemin
NEW = {"snow": ("Kar", "Karlı zemini kazınca çıkar."), "salt": ("Tuz", "Tuz zeminini kazınca çıkar."),
       "rust_dirt": ("Paslı Toprak", "Paslı zemini kazınca çıkar."),
       "shadow_dirt": ("Gölge Toprağı", "Gölge zeminini kazınca çıkar."),
       "stardust": ("Yıldız Tozu", "Yıldız tozu zeminini kazınca çıkar.")}


def register():
    """Yeni zemin eşyaları: elde tutup kullanınca zemini doldurur ya da yükseltir, yerine aynı zemini koyar."""
    from .. import equipment as EQ
    from ..v1039.ground import RAISE_ITEMS
    for k, (n, d) in NEW.items():
        if k not in ITEMS:
            EQ._reg_item(k, {"name": n, "cat": "resource", "stack": 50, "value": 1,
                             "desc": d + " Elde tutup önündeki zemine eylem düğmesi: zemini bir seviye yükseltir."})
        RAISE_ITEMS[k] = k
    if "dried_meat" not in ITEMS:                         # kullanıcı 2026-12-24 23:30: Tuz ile et kurutma
        EQ._reg_item("dried_meat", {"name": "Kurutulmuş Et", "cat": "food", "stack": 20, "value": 5, "food": 22,
                                    "water": -4, "nutr": 8, "desc": "Tuzlanıp kurutulmuş et. Hafiftir, ateş istemez."})
        EQ._reg_recipe("dried_meat", "dried_meat", {"raw_meat": 2, "salt": 1}, "workbench", 5.0, n=2)


def raise_tiles():
    from .. import biomes as B
    from ..v1039 import cavebiomes as CB
    return {"powder_snow": 57, "snow": B.SNOW, "salt": CB.SALT_FLOOR, "rust_dirt": CB.RUST_FLOOR, "shadow_dirt": CB.SHADOW_FLOOR,
            "stardust": CB.STAR_FLOOR}


def ground_items():
    """karo -> (kazı türü, eşya)."""
    from .. import biomes as B
    from ..v1039 import cavebiomes as CB
    d = {B.SAND: ("sand", "sand"), B.DUNE: ("sand", "sand"), B.MUD: ("clay", "clay"), CB.CLAY_FLOOR: ("clay", "clay"),
         B.ASH: ("sand", "ash"), B.MOSS: ("soil", "moss"), B.ROCKY: ("stone", "gravel"),
         B.CRYSTAL_FLOOR: ("stone", "crystal_shard"), CB.BONE_FLOOR: ("sand", "bone"), CB.ROOT_FLOOR: ("soil", "root"),
         CB.COAL_FLOOR: ("stone", "coal"), CB.OBSIDIAN_FLOOR: ("stone", "obsidian"),
         B.SNOW: ("sand", "snow"), 57: ("sand", "powder_snow"), CB.SALT_FLOOR: ("sand", "salt"), CB.RUST_FLOOR: ("soil", "rust_dirt"),
         CB.SHADOW_FLOOR: ("soil", "shadow_dirt"), CB.STAR_FLOOR: ("sand", "stardust")}
    for t in (B.BASALT, B.BASALT_PATH, B.CAVE_FLOOR, B.DEEP_FLOOR, B.GAS_FLOOR, B.CRACKED, B.ANCIENT_FLOOR,
              CB.MIST_FLOOR):
        d[t] = ("stone", "stone")
    return d


def install(Game):
    register()
    G = ground_items()
    RT = raise_tiles()
    _mat = Game._layer_mat

    def _layer_mat(self, tx, ty, level):
        ex = self._g39()
        key = "%d,%d" % (tx, ty)
        fill = ex.setdefault("fill", {}).get(key)
        if fill and level > self.terrain().natural(tx, ty) and fill[-1] in ITEMS:
            it = fill[-1]
            return {"sand": "sand", "clay": "clay", "stone": "stone", "gravel": "clay", "snow": "sand", "powder_snow": "sand", "salt": "sand",
                    "stardust": "sand"}.get(it, "soil"), it
        if level >= 0:
            orig = ex["orig"].get(key)
            t = orig if orig is not None else self.world.tile_at(tx, ty)
            return G.get(t, ("soil", "dirt"))
        return _mat(self, tx, ty, level)
    Game._layer_mat = _layer_mat

    _raise = Game._raise

    def raise_(self, tx, ty, it):
        t = self.terrain()
        h = t.h(tx, ty)
        r = _raise(self, tx, ty, it)
        if t.h(tx, ty) > h:
            fl = self._g39().setdefault("fill", {})
            if t.h(tx, ty) > t.natural(tx, ty):
                fl.setdefault("%d,%d" % (tx, ty), []).append(it)
                if it in RT and "%d,%d" % (tx, ty) not in self._g39()["water"]:
                    self.world.set_tile(tx, ty, RT[it])
        return r
    Game._raise = raise_
    _dig = Game._dig

    def _dig_(self, tx, ty, tool):
        t = self.terrain()
        h = t.h(tx, ty)
        r = _dig(self, tx, ty, tool)
        if t.h(tx, ty) < h:
            fl = self._g39().get("fill", {})
            key = "%d,%d" % (tx, ty)
            if fl.get(key):
                fl[key].pop()
                if not fl[key]:
                    del fl[key]
        return r
    Game._dig = _dig_

    def _give_or_drop(self, items, x, y):
        items = {k: n for k, n in items.items() if n > 0}
        if self.inventory.can_add_all(items):
            for k, n in items.items():
                self.inventory.add(k, n)
                self.pickup_pop(k, n, x, y)
        else:
            self.drop_items(items, x, y)
            self.msg("Çanta dolu: kazılan malzeme yere düştü.", 2)
    Game._give_or_drop = _give_or_drop

    def pickup_pop(self, item, n, x, y):
        if getattr(self, "is_guest_turn", False):            # misafirin kazısı: yazı ağdaki yolundan gider
            self.floater(x, y, "+%d %s" % (n, ITEMS[item]["name"]))
            return
        lst = self.__dict__.setdefault("pickup40", [])
        for e in lst:                                       # aynı eşya üst üste: sayısı artar
            if e[0] == item and e[4] < 0.5:
                e[1] += n
                e[4] = 0.0
                return
        lst.append([item, n, x, y, 0.0])
        del lst[:-6]
        self.sound("pickup")
    Game.pickup_pop = pickup_pop
    _up = Game.update

    def update(self, dt, mx=0.0, my=0.0, run=False):
        lst = self.__dict__.get("pickup40")
        if lst:
            for e in lst:
                e[4] += min(dt, 0.1)
            lst[:] = [e for e in lst if e[4] < POP_T]
        return _up(self, dt, mx, my, run)
    Game.update = update

    _wall = Game.dig_wall

    def dig_wall(self, tx, ty):
        """Kırılan duvarın / kayanın taşı yere değil çantaya."""
        self.drop_items = lambda items, x, y: (self.__dict__.pop("drop_items", None),
                                               self._give_or_drop(dict(items), x, y))
        try:
            return _wall(self, tx, ty)
        finally:
            self.__dict__.pop("drop_items", None)
    Game.dig_wall = dig_wall
    _brk = Game._break_through

    def _break_through(self, tx, ty):
        d = self.depth
        r = _brk(self, tx, ty)
        if self.depth != d:
            self._give_or_drop({"stone": 2}, self.player.x, self.player.y)
        return r
    Game._break_through = _break_through
    return TILE
