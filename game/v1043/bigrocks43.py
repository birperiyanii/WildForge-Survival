"""1.0.0.4.3 yeni taşların büyük kayaları (kullanıcı 2026-12-30 04:36).

Bugünkü Büyük Kaya gibidir: 16 vuruşluk, 8 taş verir, bir kez kırılınca yenilenmez, yorgunken kırmak can yakar.
Yalnız küçüğünün çıktığı biyomlarda ve maden katlarında, dört kayadan biri büyük olarak çıkar (yeni gezilen bölümler)."""

from .woods43 import STONES

SHARE = 0.24                           # bugünkü Büyük Kaya / Kaya oranı
HP, N = 16, 8
# büyük kaya: (küçüğü, verdiği)
BIG = {k[:-5] + "_boulder": (k, {v[0]: N}) for k, v in STONES.items()}
BIG["desert_boulder"] = ("desert_rock", {"stone": 5, "sand": 3})
BIG["obsidian_boulder"] = ("obsidian_rock", {"obsidian": 4})
OF = {small: big for big, (small, _d) in BIG.items()}


def register():
    from .. import creative as CR, world as WD
    from ..nature import NATURE
    if "granite_boulder" in NATURE:
        return
    for k, (small, drops) in BIG.items():
        nm = {"desert_rock": "Kumtaşı Kayası", "obsidian_rock": "Obsidyen Kayası"}.get(small) or NATURE[small]["name"]
        hp = max(HP, NATURE[small]["hp"] * 2 if small == "obsidian_rock" else HP)
        NATURE[k] = {"name": "Büyük " + nm, "type": "rock", "hp": hp, "block": True, "drops": dict(drops), "heavy": True}
        WD.OBJ_SPECS.setdefault(k, {"hp": hp, "block": True})
    CR.NATURE_KINDS = tuple(CR.NATURE_KINDS) + tuple(k for k in BIG if k not in CR.NATURE_KINDS)


def install(Game):
    register()
    from ..underground import CaveLayer
    from ..world import World, hash2
    _g, _c = World.gen_object_kind, CaveLayer.gen_object_kind

    def gen_object_kind(self, tx, ty, tile):
        k = _g(self, tx, ty, tile)
        b = OF.get(k)
        if b and getattr(self, "gen_version", 2) != 1 and self.rev_at(tx, ty) >= 15 and hash2(self.s_obj + 4501, tx, ty) < SHARE:
            return b
        return k
    World.gen_object_kind = gen_object_kind

    def cave_kind(self, tx, ty, tile):
        k = _c(self, tx, ty, tile)
        b = OF.get(k)
        if b and (tx >> 4, ty >> 4) not in getattr(self, "m43_old", ()) and hash2(self.c_obj + 4501, tx, ty) < SHARE:
            return b
        return k
    CaveLayer.gen_object_kind = cave_kind
