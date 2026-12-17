"""v1.0.0 Evcil hayvan aksesuarları — mevcut evcil hayvan sistemine eklenir (ikinci bir sistem değildir).

Yuvalar: tasma (collar), kayış (leash), sırt (body: koşum ya da heybe), kozmetik (cosmetic).
- Tasma: sadakat yarı hızla düşer ve 30'un altına inmez; evcil hayvan kaybolmaz (adı haritada görünür).
- Kayış: "Takip et" komutundayken 6 karodan fazla uzaklaşınca yanına gelir (aynı katmanda).
- Koşum: çantaya +2 yuva, binekte %8 hız.
- Heybe: yalnızca binekler (at, deve); çantaya +4 yuva.
- Fular (renkli): yalnızca görünüş.
Aksesuar çıkarılınca envantere döner; çanta yuvaları doluysa çıkarılamaz (eşya kaybolmaz)."""

from .items import ITEMS
from .recipes import RECIPES, RECIPE_BY_ID

GEAR = {
    "pet_collar": {"slot": "collar", "name": "Tasma", "desc": "Sadakat yavaş düşer ve 30'un altına inmez."},
    "pet_leash": {"slot": "leash", "name": "Kayış", "desc": "Takip ederken çok uzaklaşan evcil hayvan yanına gelir."},
    "pet_harness": {"slot": "body", "name": "Koşum", "pack": 2, "mount": 1.08,
                    "desc": "Çantaya +2 yuva; binekte %8 daha hızlı."},
    "pet_saddlebag": {"slot": "body", "name": "Heybe", "pack": 4, "mount_only": True,
                      "desc": "Yalnızca at ve deve: çantaya +4 yuva."},
    "pet_bandana_red": {"slot": "cosmetic", "name": "Kırmızı Fular", "color": (0.85, 0.2, 0.2), "desc": "Süs."},
    "pet_bandana_blue": {"slot": "cosmetic", "name": "Mavi Fular", "color": (0.25, 0.45, 0.9), "desc": "Süs."},
    "pet_bandana_gold": {"slot": "cosmetic", "name": "Altın Fular", "color": (0.95, 0.75, 0.2), "desc": "Süs."},
}
SLOT_NAMES = {"collar": "Tasma", "leash": "Kayış", "body": "Sırt", "cosmetic": "Kozmetik"}
LEASH_DIST = 6 * 32


def _register_revive():
    """v1.1.1 Canlandırma İksiri: ölmek üzere olan (baygın) evcil hayvanı kurtarır."""
    from .items import ITEMS
    from .recipes import RECIPES, RECIPE_BY_ID
    if "revive_potion" not in ITEMS:
        ITEMS["revive_potion"] = {"name": "Canlandırma İksiri", "cat": "potion", "stack": 5, "price": 60,
                                  "desc": "Ağır yaralanıp bayılan evcil hayvanına kullan: ölümden kurtarır."}
    if "revive_potion" not in RECIPE_BY_ID:
        r = {"id": "revive_potion", "out": "revive_potion", "n": 1,
             "needs": {"health_potion": 1, "crystal_shard": 1, "flower": 2}, "station": "alchemy", "time": 5.0}
        RECIPES.append(r)
        RECIPE_BY_ID["revive_potion"] = r


def register():
    _register_revive()
    def reg_item(iid, d):
        if iid not in ITEMS:
            d.setdefault("price", 10)
            ITEMS[iid] = d

    def reg_recipe(rid, out, needs, station, t):
        if rid in RECIPE_BY_ID:
            return
        r = {"id": rid, "out": out, "n": 1, "needs": needs, "station": station, "time": t}
        RECIPES.append(r)
        RECIPE_BY_ID[rid] = r
    for iid, g in GEAR.items():
        reg_item(iid, {"name": g["name"], "cat": "other", "stack": 1, "pet_gear": g["slot"],
                       "desc": "Evcil hayvan aksesuarı (%s). %s Evcil Hayvanlar > Aksesuar." % (
                           SLOT_NAMES[g["slot"]], g["desc"])})
    reg_recipe("pet_collar", "pet_collar", {"leather": 2, "rope": 1}, "leather_bench", 2.0)
    reg_recipe("pet_leash", "pet_leash", {"rope": 3, "leather": 1}, "leather_bench", 2.0)
    reg_recipe("pet_harness", "pet_harness", {"leather": 4, "rope": 2, "iron_ingot": 1}, "leather_bench", 4.0)
    reg_recipe("pet_saddlebag", "pet_saddlebag", {"leather": 3, "cloth": 2, "rope": 2}, "leather_bench", 4.0)
    reg_recipe("pet_bandana_red", "pet_bandana_red", {"cloth": 1, "berry": 2}, "loom", 1.5)
    reg_recipe("pet_bandana_blue", "pet_bandana_blue", {"cloth": 1, "blueberry": 2}, "loom", 1.5)
    reg_recipe("pet_bandana_gold", "pet_bandana_gold", {"cloth": 1, "gold_ingot": 1}, "loom", 2.0)


def gear_of(a):
    return (a.pet or {}).setdefault("gear", {}) if a.pet is not None else {}


def has(a, iid):
    return iid in gear_of(a).values()


class PetGearMixin:
    def pet_gear_items(self):
        """Envanterdeki aksesuarlar: [(yuva indeksi, eşya)]."""
        return [(i, s[0]) for i, s in enumerate(self.inventory.slots) if s and s[0] in GEAR]

    def pet_equip_gear(self, a, slot_idx):
        from .ecosystem import eco
        s = self.inventory.slots[slot_idx] if 0 <= slot_idx < len(self.inventory.slots) else None
        if a is None or a.pet is None or not s or s[0] not in GEAR:
            return False
        iid = s[0]
        g = GEAR[iid]
        if g.get("mount_only") and not eco(a.kind).get("mount"):
            self.msg("%s yalnızca binek hayvanlara takılır." % g["name"], 2.5)
            return False
        gear = gear_of(a)
        if gear.get(g["slot"]):
            if not self.pet_unequip_gear(a, g["slot"]):
                return False
        self.inventory.remove_from_slot(slot_idx, 1)
        gear[g["slot"]] = iid
        extra = g.get("pack", 0)
        if extra:
            a.pet.setdefault("pack", []).extend([None] * extra)
        self.msg("%s takıldı: %s" % (g["name"], a.pet["name"]), 2)
        self.sound("place")
        return True

    def pet_unequip_gear(self, a, slot):
        gear = gear_of(a)
        iid = gear.get(slot)
        if not iid:
            return False
        extra = GEAR[iid].get("pack", 0)
        if extra:
            pack = a.pet.get("pack", [])
            tail = pack[len(pack) - extra:] if extra <= len(pack) else pack
            if any(tail):
                self.msg("Önce %s çantasındaki son %d yuvayı boşalt." % (a.pet["name"], extra), 2.5)
                return False
            del pack[len(pack) - extra:]
        left = self.inventory.add(iid, 1)
        if left:
            if extra:
                a.pet["pack"].extend([None] * extra)
            self.msg("Envanter dolu.", 2)
            return False
        del gear[slot]
        self.msg("%s çıkarıldı." % GEAR[iid]["name"], 1.5)
        return True

    def pet_gear_tick(self, a, dt):
        """Kayış: takipte çok uzaklaşan evcil hayvan yanına gelir."""
        if a.pet is None or a.pet.get("cmd") != "follow" or a.uid == getattr(self, "mount", None):
            return
        if not has(a, "pet_leash") or getattr(a, "layer", 0) != getattr(self, "depth", 0):
            return
        p = self.player
        dx, dy = a.x - p.x, a.y - p.y
        if dx * dx + dy * dy > LEASH_DIST * LEASH_DIST:
            d = max(1.0, (dx * dx + dy * dy) ** 0.5)
            a.x, a.y = p.x + dx / d * 48, p.y + dy / d * 48

    @staticmethod
    def gear_loyalty_floor(a):
        return 30.0 if has(a, "pet_collar") else 0.0

    @staticmethod
    def gear_mount_k(a):
        k = 1.0
        for iid in gear_of(a).values():
            k *= GEAR.get(iid, {}).get("mount", 1.0)
        return k


register()
