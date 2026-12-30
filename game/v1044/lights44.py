"""1.0.0.4.4 ışıklar (kullanıcı 2026-12-30).

* Sonsuz Fener: elde ya da Alet ve İhtiyaç'ın Aydınlatma yuvasında; hiç sönmez, yalnız karanlıkta ve siste yanar.
  Yüzeyde 9 kare, madende ve kapalı alanda 5,5 kare.
* Madenci Feneri: miğferin yerine başa takılır; hiç sönmez, yalnız madenlerde ve kapalı alanlarda yanar (10 kare).
* Meşale bugünkü gibi yanıp biter. Yoğun Sis'te ışıklar sisi tümden açmaz, çevreyi belli bir kareye kadar açar."""

TILE = 32
TORCH_R, HEAD_R, HAND_R = 175, 320, 288               # 5,5 · 10 · 9 kare
HAND_IN = 175                                         # Sonsuz Fener madende ve kapalı alanda yalnız 5,5 kare:
#                                                       "Madenci kaskı madende geniş alan aydınlatsın sonsuz fener o kadar
#                                                       aydınlatmasın birbirilerine muhtaç olmalılar" (kullanıcı 23:41)
FOG_SEE = {"": 4.5, "torch": 6.5, "endless_lantern": 9.0}
HAND, HEAD = "endless_lantern", "miner_lantern"


def register():
    from ..items import ITEMS
    from .. import equipment as EQ
    from .. import v1038_kit as K
    EQ._reg_item(HAND, {"name": "Sonsuz Fener", "cat": "tool", "stack": 1, "tool": "light", "hold": True, "light": HAND_R, "rarity": 2,
                        "desc": "Hiç sönmez. Elde ya da Aydınlatma yuvasında, karanlıkta ve siste yanar. Yüzeyde geniş, madende dar alan aydınlatır."})
    EQ._reg_recipe(HAND, HAND, {"starstone": 1, "gold_ingot": 2, "glass": 2}, "workbench", 4.0)
    d = ITEMS[HEAD]
    for k in ("tool", "hold", "light", "power", "damage", "durability", "burn"):
        d.pop(k, None)
    d.update({"cat": "armor", "sub": "headlamp", "slot": "head", "defense": 0, "stack": 1, "head_light": HEAD_R,
              "desc": "Miğferin yerine başa takılır, hiç sönmez. Madenlerde ve kapalı alanlarda geniş alan aydınlatır, açıkta yanmaz."})
    K.KIT = tuple((k, "Aydınlatma" if k == "light" else n) for k, n in K.KIT)
    K.KIT_NAMES["light"] = "Aydınlatma"


def closed_in(g):
    """Oyuncu madende ya da çatı altında mı (kendi evi, tapınak ve öbür çatılı yapılar)."""
    if getattr(g, "depth", 0) > 0:
        return True
    w, p = g.world, g.player
    tx, ty = int(p.x // TILE), int(p.y // TILE)
    if w.roof_at(tx, ty) is not None:
        return True
    from ..v1042.sites import plans_in
    try:
        return any((tx, ty) in (q.get("roof") or ()) for q in plans_in(w, tx, ty, tx, ty))
    except Exception:
        from ..guard import oops
        oops("kapalı alan")
        return False


def foggy(g):
    return not getattr(g, "depth", 0) and hasattr(g, "zone39") and g.zone39() == "fog"


def carried(g):
    """Elde ya da Aydınlatma yuvasında duran ışık: [eşya, ...]."""
    from ..items import ITEMS
    out = []
    s = g.inventory.slots[g.hotbar_index]
    kit = getattr(g, "kit", None)
    from ..v1038_kit import KIT_INDEX
    for q in (s, kit.slots[KIT_INDEX["light"]] if kit is not None else None):
        d = ITEMS.get(q[0]) if q else None
        if d and d.get("tool") == "light" and (not d.get("durability") or (len(q) > 2 and q[2] > 0)):
            out.append(q[0])
    return out


def lit(g, it):
    """Bu ışık şu an yanıyor mu."""
    if it == HEAD:
        return closed_in(g)
    if it == HAND:
        return getattr(g, "depth", 0) > 0 or g.darkness() >= 0.3 or foggy(g)
    return True


def fog_tiles(g):
    """Yoğun Sis'te çevrenin kaç karesi açık."""
    r = FOG_SEE["torch"] if g.stat("light") > 0 else FOG_SEE[""]          # ışık veren takı da meşale kadar açar
    for it in carried(g):
        r = max(r, FOG_SEE.get(it, FOG_SEE["torch"]))
    return r


def head_on(g):
    q = getattr(g, "equipment", {}).get("head")
    return bool(q and q[0] == HEAD) and lit(g, HEAD)


def install(Game):
    from ..items import ITEMS
    from ..v1038_creative import TORCH_LIGHT, creative
    register()

    def player_light(self):
        r = 75.0 if self.depth > 0 else 70.0
        for it in carried(self):
            if lit(self, it):
                r = max(r, HAND_IN if it == HAND and closed_in(self) else ITEMS[it].get("light", 0))
        if head_on(self):
            r = max(r, HEAD_R)
        return max(r, TORCH_LIGHT) if creative(self) else r
    Game.player_light = player_light

    def _fog_cleared(self):
        return bool(self.buffs.get("light"))              # yalnız Görüş İksiri sisi açar
    Game._fog_cleared = _fog_cleared

    _ki = Game._kit_init

    def _kit_init(self, data=None):
        """Eski kayıtta Aydınlatma yuvasında duran Madenci Feneri çantaya döner (yer yoksa yere)."""
        _ki(self, data)
        from ..v1038_kit import KIT_INDEX
        i = KIT_INDEX["light"]
        s = self.kit.slots[i]
        if s and s[0] == HEAD:
            self.kit.slots[i] = None
            self._kit_spill = list(getattr(self, "_kit_spill", None) or []) + [[HEAD, 1]]
            self._kit_link()
    Game._kit_init = _kit_init
